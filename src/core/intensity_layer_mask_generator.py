"""Mask generation from intensity layers (Phase 3.3+).

This module generates masks from IntensityLayer definitions instead of
distance-based rules. It supports:
- 4 intensity sources (path/water/altitude/slope)
- Multiple Simplex noise layers per field
- Subchannel threshold splitting (2-3 channels)
- RGB visualization
"""

import numpy as np
import cv2
from typing import Dict, List, Optional, Tuple

from models.intensity_field import IntensityLayer, Subchannel
from models.heightmap import Heightmap
from models.spline import Spline
from models.spline_set import SplineSet
from .unified_intensity_field_generator import UnifiedIntensityFieldGenerator
from .noise_generator import PerlinNoise


class IntensityLayerMaskGenerator:
    """Generates masks from IntensityLayer definitions.

    This is the Phase 3 mask generation system that replaces the legacy
    distance-based approach with a more flexible intensity field system.
    """

    def __init__(self, heightmap: Heightmap):
        """Initialize generator.

        Args:
            heightmap: Heightmap for altitude/slope sources and resolution
        """
        self.heightmap = heightmap
        self.field_generator = UnifiedIntensityFieldGenerator(heightmap)

    def generate_layer_masks(
        self,
        layer: IntensityLayer,
        spline_sets: List[SplineSet],
        splines: List[Spline],
        project_seed: int = 0,
    ) -> Dict[str, np.ndarray]:
        """Generate masks for a single intensity layer using two-stage pipeline.

        Two-Stage Pipeline:
        1. Alpha Field: Cookie-cutter mask (controls visibility)
           - Generate from alpha_source
           - Apply alpha_noise_layers
           - Binarize: >0 = visible, ≤0 = hidden

        2. Subchannel Field: Species selection (within alpha mask)
           - Generate from source
           - Apply noise_layers
           - Split by thresholds into R/G/B
           - Multiply by alpha mask
           - Apply Gaussian blur

        Args:
            layer: IntensityLayer definition
            spline_sets: Available spline sets (for distance from path)
            splines: All splines (for resolving spline set members)
            project_seed: Random seed for noise generation

        Returns:
            Dictionary with keys:
            - "<LayerName>_alpha": Binary alpha mask (0 or 1)
            - "<LayerName>": Grayscale subchannel intensity (before splitting)
            - "<LayerName>_RGB": RGB mask with subchannels (if subchannels defined)
            - "<LayerName>_subchannel_<N>": Individual subchannel masks (blurred)
        """
        if not layer.enabled:
            return {}

        masks = {}
        resolution = self.heightmap.data.shape

        # ===== STAGE 1: Generate Alpha Field (Cookie-Cutter) =====
        try:
            alpha_field = self.field_generator.generate_from_source(
                layer.alpha_source,
                spline_sets,
                splines
            )
        except Exception as e:
            print(f"Warning: Failed to generate alpha field for '{layer.name}': {e}")
            alpha_field = np.zeros(resolution, dtype=np.float32)

        # Center alpha field around 0: [0, 1] -> [-1, +1]
        # This makes the threshold at 0 meaningful for cookie-cutting
        # and reduces sensitivity to small noise values
        alpha_field = (alpha_field - 0.5) * 2.0

        # Apply noise to alpha field
        alpha_field = self._apply_noise_layers(
            alpha_field,
            layer.alpha_noise_layers,
            f"{layer.name}_alpha",
            project_seed
        )

        # Store RAW alpha field (with intensity, for visualization)
        masks[f"{layer.name}_alpha"] = alpha_field.copy()

        # Binarize alpha for actual masking: >0 = visible (1.0), ≤0 = hidden (0.0)
        alpha_mask = (alpha_field > 0).astype(np.float32)

        # ===== STAGE 2: Generate Subchannel Field (Species Selection) =====
        try:
            subchannel_field = self.field_generator.generate_from_source(
                layer.source,
                spline_sets,
                splines
            )
        except Exception as e:
            print(f"Warning: Failed to generate subchannel field for '{layer.name}': {e}")
            subchannel_field = np.zeros(resolution, dtype=np.float32)

        # Apply noise to subchannel field
        subchannel_field = self._apply_noise_layers(
            subchannel_field,
            layer.noise_layers,
            layer.name,
            project_seed
        )

        # Clip to [0, 1]
        subchannel_field = np.clip(subchannel_field, 0.0, 1.0)

        # Store grayscale subchannel field (before alpha masking)
        masks[layer.name] = subchannel_field

        # ===== Split into Subchannels and Apply Alpha =====
        if layer.subchannels and len(layer.subchannels) > 0:
            subchannel_masks, rgb_mask = self._split_into_subchannels(
                subchannel_field,
                layer.subchannels,
                layer.subchannel_thresholds
            )

            # Apply alpha mask to each subchannel BEFORE blur
            for i in range(len(subchannel_masks)):
                subchannel_masks[i] = subchannel_masks[i] * alpha_mask

            # Apply Gaussian blur to each subchannel
            if layer.blur_amount > 0:
                for i in range(len(subchannel_masks)):
                    subchannel_masks[i] = self._apply_gaussian_blur(
                        subchannel_masks[i],
                        layer.blur_amount
                    )

            # Reconstruct RGBA from blurred subchannels + alpha mask
            rgba_mask = np.stack([
                subchannel_masks[0] if len(subchannel_masks) > 0 else np.zeros(resolution, dtype=np.float32),
                subchannel_masks[1] if len(subchannel_masks) > 1 else np.zeros(resolution, dtype=np.float32),
                subchannel_masks[2] if len(subchannel_masks) > 2 else np.zeros(resolution, dtype=np.float32),
                alpha_mask,  # Add alpha as 4th channel
            ], axis=-1)

            # Convert RGBA to uint8 for visualization
            rgba_mask = (np.clip(rgba_mask, 0.0, 1.0) * 255).astype(np.uint8)

            # Store individual subchannel masks
            for i, subchannel in enumerate(layer.subchannels):
                masks[f"{layer.name}_subchannel_{i}"] = subchannel_masks[i]

            # Store RGBA composite (replaces RGB composite)
            masks[f"{layer.name}_RGBA"] = rgba_mask

        return masks

    def generate_all_layer_masks(
        self,
        layers: List[IntensityLayer],
        spline_sets: List[SplineSet],
        splines: List[Spline],
        project_seed: int = 0,
    ) -> Dict[str, np.ndarray]:
        """Generate masks for all intensity layers with alpha suppression.

        NEW (December 2025): Changed from binary cookie-cutting to gradual alpha suppression.
        Higher-priority layers suppress lower-priority layers by subtracting their alpha values.
        Layers are processed from lowest to highest priority.

        Args:
            layers: List of IntensityLayer definitions
            spline_sets: Available spline sets
            splines: All splines
            project_seed: Random seed for noise generation

        Returns:
            Dictionary with all layer masks, including:
            - Individual layer alphas: "<LayerName>_alpha"
            - Individual layer RGBs: "<LayerName>_RGB"
            - Individual subchannels: "<LayerName>_subchannel_<N>"
        """
        all_masks = {}
        resolution = self.heightmap.data.shape

        # Sort layers by priority (lowest to highest)
        sorted_layers = sorted(layers, key=lambda l: l.priority)

        # Track superior layer intensities for alpha suppression
        # We need the actual RGB/subchannel intensity, not just binary alpha
        all_layer_results = {}

        # First pass: Generate all layer masks
        for layer in sorted_layers:
            if not layer.enabled:
                continue

            # Generate this layer's masks
            layer_masks = self.generate_layer_masks(
                layer,
                spline_sets,
                splines,
                project_seed
            )

            # Store for later use
            all_layer_results[layer.name] = layer_masks

        # Second pass: Apply alpha suppression using actual superior layer intensities
        for layer in sorted_layers:
            if not layer.enabled:
                continue

            # Get this layer's pre-generated masks
            layer_masks = all_layer_results[layer.name].copy()

            # Calculate maximum alpha from all higher-priority layers
            # We use the alpha channel (visibility), not RGB intensity (species color)
            superior_alpha = np.zeros(resolution, dtype=np.float32)

            for other_layer in sorted_layers:
                if other_layer.enabled and other_layer.priority > layer.priority:
                    if other_layer.name in all_layer_results:
                        other_masks = all_layer_results[other_layer.name]

                        # Get the alpha channel from this superior layer
                        # RGBA format stores alpha in channel 3
                        if f"{other_layer.name}_RGBA" in other_masks:
                            # Use alpha channel (channel 3)
                            rgba = other_masks[f"{other_layer.name}_RGBA"]
                            if rgba.dtype == np.uint8:
                                rgba = rgba.astype(np.float32) / 255.0
                            layer_alpha = rgba[:, :, 3]  # Alpha is channel 3
                            superior_alpha = np.maximum(superior_alpha, layer_alpha)
                        elif f"{other_layer.name}_alpha" in other_masks:
                            # Use stored alpha field (binarize it: >0 = 1, else 0)
                            raw_alpha = other_masks[f"{other_layer.name}_alpha"]
                            binary_alpha = (raw_alpha > 0).astype(np.float32)
                            superior_alpha = np.maximum(superior_alpha, binary_alpha)

            # Apply alpha suppression to subchannels
            # Subtract the superior alpha from each subchannel
            for key in list(layer_masks.keys()):
                if "_subchannel_" in key or "_RGB" in key or "_RGBA" in key:
                    if key.endswith("_RGBA") and layer_masks[key].ndim == 3:
                        # RGBA: suppress RGB channels based on superior alpha, leave alpha alone
                        rgba = layer_masks[key]
                        if rgba.dtype == np.uint8:
                            rgba = rgba.astype(np.float32) / 255.0

                        for c in range(3):  # Only RGB, not A
                            rgba[:, :, c] = np.clip(rgba[:, :, c] - superior_alpha, 0.0, 1.0)

                        # Convert back to uint8
                        layer_masks[key] = (rgba * 255).astype(np.uint8)

                    elif layer_masks[key].ndim == 2:  # Grayscale subchannel
                        layer_masks[key] = np.clip(layer_masks[key] - superior_alpha, 0.0, 1.0)

                    elif layer_masks[key].ndim == 3:  # RGB composite
                        for c in range(3):
                            layer_masks[key][:, :, c] = np.clip(
                                layer_masks[key][:, :, c] - superior_alpha,
                                0.0,
                                1.0
                            )

            # Merge into all_masks
            all_masks.update(layer_masks)

        return all_masks

    def _apply_noise_layers(
        self,
        intensity: np.ndarray,
        noise_layers: list,
        layer_name: str,
        project_seed: int
    ) -> np.ndarray:
        """Apply multiple Simplex noise layers to intensity field.

        Args:
            intensity: Base intensity field (0-1)
            noise_layers: List of NoiseLayer objects
            layer_name: Layer name for seed variation
            project_seed: Random seed from project

        Returns:
            Intensity field with noise applied
        """
        result = intensity.copy()

        # Generate deterministic but varied seed per layer
        layer_hash = hash(layer_name) % 1000
        base_seed = project_seed + layer_hash

        for noise_layer in noise_layers:
            if noise_layer.strength > 0.0:
                # Apply Simplex noise (PerlinNoise is now an alias for SimplexNoise)
                result = PerlinNoise.apply_to_mask(
                    result,
                    frequency=noise_layer.frequency,
                    scale=noise_layer.strength,
                    seed=base_seed + noise_layer.seed_offset
                )

        return result

    def _apply_gaussian_blur(
        self,
        mask: np.ndarray,
        blur_amount: float
    ) -> np.ndarray:
        """Apply Gaussian blur to mask.

        Args:
            mask: Input mask (0-1)
            blur_amount: Blur radius in pixels

        Returns:
            Blurred mask
        """
        if blur_amount <= 0:
            return mask

        # Convert blur_amount to kernel size (must be odd)
        kernel_size = int(blur_amount * 2) * 2 + 1
        kernel_size = max(3, kernel_size)  # Minimum size 3

        # Apply Gaussian blur
        blurred = cv2.GaussianBlur(
            mask,
            (kernel_size, kernel_size),
            blur_amount
        )

        return blurred

    def _split_into_subchannels(
        self,
        intensity: np.ndarray,
        subchannels: List[Subchannel],
        thresholds: List[float]
    ) -> Tuple[List[np.ndarray], np.ndarray]:
        """Split intensity field into subchannels based on thresholds.

        Example with 3 subchannels and 2 thresholds [0.3, 0.6]:
        - Subchannel 0 (Red): intensity < 0.3
        - Subchannel 1 (Green): 0.3 <= intensity < 0.6
        - Subchannel 2 (Blue): intensity >= 0.6

        Args:
            intensity: Grayscale intensity field (0-1)
            subchannels: List of Subchannel definitions (up to 3)
            thresholds: List of threshold values (up to 2)

        Returns:
            Tuple of:
            - List of individual subchannel masks (grayscale, 0-1)
            - RGB composite mask (H x W x 3, 0-255 uint8)
        """
        num_subchannels = len(subchannels)
        if num_subchannels == 0:
            # No subchannels, return empty
            return [], np.zeros((*intensity.shape, 3), dtype=np.uint8)

        # Create subchannel masks based on thresholds
        subchannel_masks = []

        if num_subchannels == 1:
            # Single subchannel gets all intensity
            subchannel_masks.append(intensity.copy())

        elif num_subchannels == 2:
            # Two subchannels split at first threshold
            threshold = thresholds[0] if thresholds else 0.5

            # Subchannel 0: intensity < threshold
            mask0 = np.where(intensity < threshold, intensity, 0.0).astype(np.float32)
            subchannel_masks.append(mask0)

            # Subchannel 1: intensity >= threshold
            mask1 = np.where(intensity >= threshold, intensity, 0.0).astype(np.float32)
            subchannel_masks.append(mask1)

        elif num_subchannels == 3:
            # Three subchannels split at two thresholds
            threshold1 = thresholds[0] if len(thresholds) > 0 else 0.33
            threshold2 = thresholds[1] if len(thresholds) > 1 else 0.67

            # Subchannel 0: intensity < threshold1
            mask0 = np.where(intensity < threshold1, intensity, 0.0).astype(np.float32)
            subchannel_masks.append(mask0)

            # Subchannel 1: threshold1 <= intensity < threshold2
            mask1 = np.where(
                (intensity >= threshold1) & (intensity < threshold2),
                intensity,
                0.0
            ).astype(np.float32)
            subchannel_masks.append(mask1)

            # Subchannel 2: intensity >= threshold2
            mask2 = np.where(intensity >= threshold2, intensity, 0.0).astype(np.float32)
            subchannel_masks.append(mask2)

        # Create RGB composite
        # Pad to 3 channels if needed
        while len(subchannel_masks) < 3:
            subchannel_masks.append(np.zeros_like(intensity))

        # Stack into RGB (R, G, B)
        rgb_mask = np.stack([
            subchannel_masks[0],  # Red channel
            subchannel_masks[1],  # Green channel
            subchannel_masks[2],  # Blue channel
        ], axis=-1)

        # Convert to uint8 (0-255)
        rgb_mask = (rgb_mask * 255).astype(np.uint8)

        # Return only the actual subchannel masks (not the padding)
        return subchannel_masks[:num_subchannels], rgb_mask

    @staticmethod
    def create_composite_preview(
        layer_masks: Dict[str, np.ndarray],
        layers: List[IntensityLayer]
    ) -> np.ndarray:
        """Create a composite preview showing all layers.

        Layers are composited in priority order (highest priority on top).

        Args:
            layer_masks: Dictionary of generated masks
            layers: List of IntensityLayer definitions

        Returns:
            Grayscale composite mask (0-255 uint8)
        """
        if not layer_masks or not layers:
            return np.zeros((512, 512), dtype=np.uint8)

        # Sort layers by priority (highest first for rendering)
        sorted_layers = sorted(layers, key=lambda l: l.priority, reverse=True)

        # Start with zeros
        first_layer = sorted_layers[0]
        if first_layer.name in layer_masks:
            composite = np.zeros_like(layer_masks[first_layer.name])
        else:
            return np.zeros((512, 512), dtype=np.uint8)

        # Composite from highest to lowest priority
        for layer in sorted_layers:
            if not layer.enabled:
                continue

            layer_name = layer.name
            if layer_name not in layer_masks:
                continue

            layer_mask = layer_masks[layer_name]

            # Simple alpha blend (highest priority wins)
            # Where layer has intensity > 0, use that layer
            composite = np.where(layer_mask > 0, layer_mask, composite)

        # Convert to uint8
        composite_uint8 = (np.clip(composite, 0, 1) * 255).astype(np.uint8)

        return composite_uint8
