"""Mask generation engine using distance-based rules."""

from typing import Tuple, Dict, Optional
import numpy as np
import cv2

from models.rule_parameters import RuleParameters
from .falloff_curves import FalloffCurves
from .noise_generator import PerlinNoise
from .slope_generator import SlopeGenerator
from .hydrology_processor import HydrologyProcessor
from .sub_layer_partitioner import SubLayerPartitioner
from .biome_mask_generator import BiomeMaskGenerator
from models.biome_zone import BiomeZoneLayer


class MaskGenerator:
    """Generates foliage masks from distance fields using rule parameters.

    NEW: Phase 2 Architecture - Sub-Layer System:
    - Overall layers defined by Phase 1 distance bands
    - Each overall layer can have up to 3 sub-layers (RGB channels)
    - Sub-layers partition the overall mask based on environmental influence strengths
    - Export: RGB PNG per overall layer
    """

    def __init__(self):
        """Initialize the mask generator with environmental processors."""
        self.slope_generator = SlopeGenerator()
        self.hydrology_processor = HydrologyProcessor()
        self.sub_layer_partitioner = SubLayerPartitioner()

    @staticmethod
    def generate_path_mask(
        distance_field: np.ndarray, rules: RuleParameters, project_seed: int = 0
    ) -> np.ndarray:
        """Generate path/dirt mask.

        White on the spline, falloff to black outside path width.

        Args:
            distance_field: Distance field from splines
            rules: Rule parameters
            project_seed: Random seed for noise generation

        Returns:
            Mask values (0.0 - 1.0)
        """
        if not rules.path_mask.enabled:
            return np.zeros_like(distance_field, dtype=np.float32)

        # Path mask: 1.0 at distance 0, falloff to 0.0 at path_width_px
        mask = FalloffCurves.apply_curve(
            distance_field,
            rules.falloff_curve,
            start=0.0,
            end=rules.path_width_px,
            invert=False,
        )

        # Apply mask settings
        mask = MaskGenerator._apply_mask_settings(mask, rules.path_mask, "path", project_seed)

        return mask

    def generate_band_mask(
        self,
        distance_field: np.ndarray,
        layer,
        falloff_curve,
        project_seed: int = 0,
        mask_name: str = "",
    ) -> np.ndarray:
        """Generate overall growing mask for a custom layer (without sub-layer partitioning).

        NEW: Phase 2 - This generates the OVERALL mask (100% coverage).
        Sub-layer partitioning happens separately via partition_layer_into_sublayers().

        Args:
            distance_field: Distance field from splines
            layer: MaskLayer with band parameters
            falloff_curve: FalloffCurve type
            project_seed: Random seed for noise generation
            mask_name: Name of the mask for seed variation

        Returns:
            Overall mask values (0.0 - 1.0) before sub-layer partitioning
        """
        if not layer.settings.enabled:
            return np.zeros_like(distance_field, dtype=np.float32)

        # Generate overall mask from distance field
        mask = FalloffCurves.growing_mask(
            distance_field,
            start=layer.band_start_px,
            end=layer.band_end_px,
            curve_type=falloff_curve,
        )

        # Apply mask settings (noise, invert, strength, clip)
        # Note: Per-mask noise layers are still applied to the overall mask
        mask = self._apply_mask_settings(mask, layer.settings, mask_name, project_seed)

        return mask

    @staticmethod
    def _apply_mask_settings(mask: np.ndarray, settings, mask_name: str = "", project_seed: int = 0) -> np.ndarray:
        """Apply mask-specific settings (noise layers, invert, strength, binarization).

        NEW Processing order (blending moved to Python):
        1. Start with mask (can be supersaturated > 1.0)
        2. Apply noise layers (additive, centered around 0)
        3. Apply invert (if enabled)
        4. Apply strength multiplier
        5. Clip to [0, 1]
        6. Return for further compositing (binarization happens in generate_all_masks)

        Args:
            mask: Original mask (can exceed 1.0 for supersaturation)
            settings: MaskSettings with invert, strength, noise layers, blur_amount
            mask_name: Name of mask for seed generation (optional)
            project_seed: Random seed from project

        Returns:
            Modified mask with noise applied, clipped to [0, 1]
        """
        result = mask.copy()

        # Apply multiple Perlin noise layers (before any other processing)
        # Noise is additive and centered around 0 (ranges from -strength to +strength)
        # Combine project seed with mask name for deterministic but varied results
        mask_hash = hash(mask_name) % 1000 if mask_name else 0
        base_seed = project_seed + mask_hash

        # First handle legacy single-noise (if enabled and no layers defined)
        if settings.noise_enabled and settings.noise_scale > 0.0 and not settings.noise_layers:
            result = PerlinNoise.apply_to_mask(
                result,
                frequency=settings.noise_frequency,
                scale=settings.noise_scale,
                seed=base_seed,
            )

        # Apply all noise layers
        for layer in settings.noise_layers:
            if layer.strength > 0.0:
                result = PerlinNoise.apply_to_mask(
                    result,
                    frequency=layer.frequency,
                    scale=layer.strength,
                    seed=base_seed + layer.seed_offset,
                )

        # Apply invert (after noise but before strength)
        if settings.invert:
            result = 1.0 - result

        # Apply strength multiplier
        result = result * settings.strength

        # Clip to [0, 1] (binarization, masking, and blur happen later)
        return np.clip(result, 0.0, 1.0).astype(np.float32)

    @staticmethod
    def _apply_mask_blending(raw_masks: Dict[str, np.ndarray], rules: RuleParameters) -> Dict[str, np.ndarray]:
        """Apply new mask blending algorithm: binarization + superior mask masking + blur.

        Processing for each mask (in priority order, lowest to highest):
        1. Binarize: intensity > 0 → 1.0, else 0
        2. Mask out areas where higher-priority (superior) masks have intensity > 0
        3. Apply Gaussian blur with blur_amount

        Args:
            raw_masks: Dictionary of raw masks with noise applied (0.0-1.0 values)
            rules: Rule parameters with layer priorities and blur settings

        Returns:
            Dictionary of final processed masks
        """
        final_masks = {}

        # Get all layers sorted by priority (lowest to highest)
        # Path mask has implicit priority of -1 (lowest)
        all_layers = [("path", -1, rules.path_mask)]
        for name, layer in rules.custom_masks.items():
            all_layers.append((name, layer.priority, layer.settings))

        # Sort by priority
        all_layers.sort(key=lambda x: x[1])

        # Process each mask in order
        for i, (name, priority, settings) in enumerate(all_layers):
            if name not in raw_masks or not settings.enabled:
                continue

            mask = raw_masks[name].copy()

            # Step 1: Binarize (intensity > 0 → 1.0, else 0)
            binarized = np.where(mask > 0, 1.0, 0.0).astype(np.float32)

            # Step 2: Mask out areas where higher-priority masks have intensity > 0
            # Check all masks with higher priority (created after this one)
            for j in range(i + 1, len(all_layers)):
                superior_name, _, superior_settings = all_layers[j]
                if superior_name in raw_masks and superior_settings.enabled:
                    superior_mask = raw_masks[superior_name]
                    # Where superior mask has intensity > 0, set current mask to 0
                    binarized = np.where(superior_mask > 0, 0.0, binarized)

            # Step 3: Apply Gaussian blur with blur_amount
            if settings.blur_amount > 0:
                # Convert blur_amount to kernel size (must be odd)
                # Use blur_amount as sigma, calculate appropriate kernel size
                sigma = settings.blur_amount
                # Kernel size: typically 6*sigma + 1, but keep it odd
                ksize = int(6 * sigma + 1)
                if ksize % 2 == 0:
                    ksize += 1
                ksize = max(3, ksize)  # Minimum kernel size of 3

                blurred = cv2.GaussianBlur(binarized, (ksize, ksize), sigma)
                final_masks[name] = blurred.astype(np.float32)
            else:
                final_masks[name] = binarized

        return final_masks

    @staticmethod
    def _apply_alpha_suppression_to_preview(all_masks: Dict[str, np.ndarray], rules: RuleParameters) -> Dict[str, np.ndarray]:
        """Apply alpha suppression to preview masks to match export behavior.

        Higher-priority layers suppress lower-priority layers by subtracting their alpha.
        This is applied to all mask variants (grayscale, _blended, RGB, sub-layers).

        Args:
            all_masks: Dictionary of all generated masks
            rules: Rule parameters with layer priorities

        Returns:
            Dictionary with alpha suppression applied to relevant masks
        """
        # Build list of all layers with their priorities
        all_layers = []
        if "path" in all_masks:
            all_layers.append(("path", -1, rules.path_mask))

        for name, layer in rules.custom_masks.items():
            if name in all_masks:
                all_layers.append((name, layer.priority, layer.settings))

        # Sort by priority (lowest to highest)
        all_layers.sort(key=lambda x: x[1])

        # Apply alpha suppression to each layer variant
        for i, (name, priority, settings) in enumerate(all_layers):
            if not settings.enabled:
                continue

            # Collect all superior (higher-priority) masks
            superior_masks = []
            for j in range(i + 1, len(all_layers)):
                superior_name, _, superior_settings = all_layers[j]
                if superior_name in all_masks and superior_settings.enabled:
                    superior_masks.append(all_masks[superior_name])

            if not superior_masks:
                # No suppression needed (highest priority layer)
                continue

            # Apply suppression to all variants of this layer
            mask_keys_to_suppress = [name, f"{name}_blended"]

            # Also suppress RGB and sub-layer masks if they exist
            if f"{name}_RGB" in all_masks:
                mask_keys_to_suppress.append(f"{name}_RGB")

            if name in rules.custom_masks:
                layer_obj = rules.custom_masks[name]
                for sub_layer in layer_obj.sub_layers:
                    sub_key = f"{name}_{sub_layer.name}"
                    if sub_key in all_masks:
                        mask_keys_to_suppress.append(sub_key)

            # Suppress each variant
            for mask_key in mask_keys_to_suppress:
                if mask_key not in all_masks:
                    continue

                mask = all_masks[mask_key].copy()

                # Subtract all superior masks
                for superior_mask in superior_masks:
                    if mask.ndim == 2:
                        # Grayscale: direct subtraction
                        mask = mask - superior_mask
                    elif mask.ndim == 3 and mask.shape[2] == 4:
                        # RGBA: suppress alpha channel
                        if superior_mask.ndim == 2:
                            mask[:, :, 3] = mask[:, :, 3] - superior_mask
                        elif superior_mask.ndim == 3 and superior_mask.shape[2] == 4:
                            mask[:, :, 3] = mask[:, :, 3] - superior_mask[:, :, 3]
                        else:
                            mask[:, :, 3] = mask[:, :, 3] - np.max(superior_mask[:, :, :3], axis=2)
                    elif mask.ndim == 3 and mask.shape[2] == 3:
                        # RGB: suppress all channels
                        if superior_mask.ndim == 2:
                            for c in range(3):
                                mask[:, :, c] = mask[:, :, c] - superior_mask
                        elif superior_mask.ndim == 3:
                            superior_intensity = np.max(superior_mask[:, :, :3], axis=2)
                            for c in range(3):
                                mask[:, :, c] = mask[:, :, c] - superior_intensity

                # Clamp and store
                all_masks[mask_key] = np.clip(mask, 0.0, 1.0).astype(np.float32)

        return all_masks

    def generate_all_masks(
        self,
        distance_field: np.ndarray,
        rules: RuleParameters,
        project_seed: int = 0,
        heightmap: Optional[np.ndarray] = None,
        hydrology_mask_path: Optional[str] = None,
        biome_zones: Optional[BiomeZoneLayer] = None,
    ) -> Dict[str, np.ndarray]:
        """Generate all masks with sub-layer partitioning and biome zones (Phase 2.3).

        NEW Phase 2.3 Architecture:
        1. Generate overall masks (Phase 1 distance bands with noise)
        2. Generate environmental data (slope, water distance, noise)
        3. For each layer with sub-layers: partition into RGB channels
        4. Rasterize biome zones and apply density modifiers
        5. Return both grayscale (overall) and RGB masks

        Args:
            distance_field: Distance field from splines
            rules: Rule parameters
            project_seed: Random seed from project for noise generation
            heightmap: Normalized heightmap (0-1), optional
            hydrology_mask_path: Path to hydrology mask, optional
            biome_zones: Biome zone layer with polygonal zones, optional (Phase 2.3)

        Returns:
            Dictionary with keys:
            - "<LayerName>": Grayscale overall mask (if no sub-layers)
            - "<LayerName>_RGB": RGB mask (if has sub-layers)
            - "<LayerName>_<SubLayerName>": Individual sub-layer masks
            - "path": Path mask (grayscale)
            - "_composite": Layered composite respecting priority
            - "_biome_zone_id": Zone ID mask (if biome zones present)
            - "_biome_density": Global density modifier mask (if biome zones present)
        """
        all_masks = {}

        # Step 1: Generate environmental data
        slope_map = None
        water_distance = None
        global_noise = None

        if heightmap is not None:
            # Generate slope map
            slope_map = self.slope_generator.generate_slope_map(heightmap)

        if hydrology_mask_path:
            # Load and process hydrology mask
            try:
                target_shape = distance_field.shape
                water_distance = self.hydrology_processor.generate_water_distance_field_from_file(
                    hydrology_mask_path,
                    target_shape
                )
            except Exception as e:
                print(f"Warning: Failed to load hydrology mask: {e}")
                water_distance = None

        # Generate global Perlin noise for sub-layer partitioning
        # TODO: Make this configurable (frequency, octaves, etc.)
        shape = distance_field.shape
        global_noise = PerlinNoise.generate(
            width=shape[1],
            height=shape[0],
            frequency=100.0,
            seed=project_seed
        )
        # Convert from [0, 1] to [-1, 1] for modulation
        global_noise = (global_noise * 2.0) - 1.0

        # Step 2: Generate path mask (no sub-layers)
        all_masks["path"] = self.generate_path_mask(distance_field, rules, project_seed)

        # Step 3: Generate custom masks with sub-layer partitioning
        for name, layer in rules.custom_masks.items():
            # Generate overall mask (100% coverage within distance band)
            overall_mask = self.generate_band_mask(
                distance_field,
                layer,
                rules.falloff_curve,
                project_seed,
                name,
            )

            # Check if layer has sub-layers
            if len(layer.sub_layers) > 0:
                # Partition into sub-layers
                sub_layer_results = self.sub_layer_partitioner.partition_mask(
                    overall_mask,
                    layer.sub_layers,
                    hydrology_data=water_distance,
                    slope_data=slope_map,
                    noise_data=global_noise,
                )

                # Store RGB composite
                all_masks[f"{name}_RGB"] = sub_layer_results["_rgb"]

                # Store individual sub-layer masks
                for sub_layer in layer.sub_layers:
                    if sub_layer.name in sub_layer_results:
                        all_masks[f"{name}_{sub_layer.name}"] = sub_layer_results[sub_layer.name]

                # Also store overall mask for reference
                all_masks[name] = overall_mask
            else:
                # No sub-layers: store as grayscale
                all_masks[name] = overall_mask

        # Step 4: Apply blending algorithm for grayscale masks (binarization + masking + blur)
        # Note: RGB masks are already partitioned and don't need blending
        grayscale_masks = {k: v for k, v in all_masks.items()
                          if not k.endswith("_RGB") and not "_" in k[k.find(list(rules.custom_masks.keys())[0] if rules.custom_masks else ""):]}

        # Only blend grayscale overall masks
        masks_to_blend = {"path": all_masks["path"]}
        for name in rules.custom_masks.keys():
            if name in all_masks:
                masks_to_blend[name] = all_masks[name]

        final_blended = self._apply_mask_blending(masks_to_blend, rules)

        # Update with blended versions
        for name, mask in final_blended.items():
            if name != "_composite":
                all_masks[f"{name}_blended"] = mask

        # Generate composite mask that respects layer hierarchy
        all_masks["_composite"] = self.create_layered_composite(final_blended, rules)

        # Step 5: Apply biome zone modifiers (NEW: Phase 2.3)
        if biome_zones and len(biome_zones.list_enabled_zones()) > 0:
            # Rasterize biome zones
            resolution = (distance_field.shape[1], distance_field.shape[0])  # (width, height)
            biome_result = BiomeMaskGenerator.rasterize_zones(biome_zones, resolution)

            # Store biome masks for export/debugging
            all_masks["_biome_zone_id"] = biome_result["zone_id_mask"]
            all_masks["_biome_density"] = biome_result["density_mask"]

            zone_id_mask = biome_result["zone_id_mask"]
            zone_lookup = biome_result["zone_lookup"]

            # Apply zone modifiers to each custom layer
            for name in rules.custom_masks.keys():
                if name in all_masks:
                    # Apply to overall grayscale mask
                    all_masks[name] = BiomeMaskGenerator.apply_zone_modifiers_to_layer(
                        all_masks[name],
                        name,
                        zone_id_mask,
                        biome_zones,
                        zone_lookup
                    )

                # Apply to RGB mask if present
                rgb_key = f"{name}_RGB"
                if rgb_key in all_masks:
                    # Apply zone modifiers to each RGB channel
                    rgb_mask = all_masks[rgb_key]
                    for channel in range(3):
                        rgb_mask[:, :, channel] = BiomeMaskGenerator.apply_zone_modifiers_to_layer(
                            rgb_mask[:, :, channel],
                            name,
                            zone_id_mask,
                            biome_zones,
                            zone_lookup
                        )
                    all_masks[rgb_key] = rgb_mask

                # Apply to individual sub-layer masks
                layer = rules.custom_masks[name]
                for sub_layer in layer.sub_layers:
                    sub_key = f"{name}_{sub_layer.name}"
                    if sub_key in all_masks:
                        all_masks[sub_key] = BiomeMaskGenerator.apply_zone_modifiers_to_layer(
                            all_masks[sub_key],
                            name,
                            zone_id_mask,
                            biome_zones,
                            zone_lookup
                        )

        # Step 6: Apply alpha suppression to preview masks (NEW: December 2025)
        # This ensures preview matches exported output
        all_masks = self._apply_alpha_suppression_to_preview(all_masks, rules)

        return all_masks

    @staticmethod
    def create_layered_composite(
        masks: Dict[str, np.ndarray], rules: RuleParameters
    ) -> np.ndarray:
        """Create a composite mask respecting layer hierarchy.

        INVERTED HIERARCHY: Path mask has LOWEST priority (only appears where other layers are 0).
        Custom masks are applied by their priority value (higher priority overrides lower).

        Args:
            masks: Dictionary of individual masks
            rules: Rule parameters with layer priorities

        Returns:
            Composite mask where each pixel contains the value from the highest-priority
            non-zero mask at that location
        """
        if not masks:
            return None

        # Get shape from first mask
        shape = next(iter(masks.values())).shape
        composite = np.zeros(shape, dtype=np.float32)

        # Path mask has LOWEST priority - apply it first (only where nothing else exists)
        if "path" in masks and rules.path_mask.enabled:
            path_mask = masks["path"]
            composite = path_mask.copy()

        # Sort custom layers by priority (lowest first, so higher priority overrides)
        sorted_layers = sorted(
            rules.custom_masks.items(),
            key=lambda x: x[1].priority
        )

        # Apply masks from lowest to highest priority
        # Higher priority masks override lower ones (including path)
        for name, layer in sorted_layers:
            if name in masks and layer.settings.enabled:
                mask = masks[name]
                # Where mask has values, override composite
                composite = np.where(mask > 0, mask, composite)

        return composite

    @staticmethod
    def masks_to_8bit(mask: np.ndarray) -> np.ndarray:
        """Convert float mask (0-1) to 8-bit grayscale (0-255).

        Args:
            mask: Float mask (0.0 - 1.0), can be 2D or 3D (RGB)

        Returns:
            8-bit image (uint8), same dimensions as input
        """
        return (np.clip(mask, 0.0, 1.0) * 255).astype(np.uint8)

    @staticmethod
    def masks_to_16bit(mask: np.ndarray) -> np.ndarray:
        """Convert float mask (0-1) to 16-bit grayscale (0-65535).

        Args:
            mask: Float mask (0.0 - 1.0), can be 2D or 3D (RGB)

        Returns:
            16-bit image (uint16), same dimensions as input
        """
        return (np.clip(mask, 0.0, 1.0) * 65535).astype(np.uint16)

    @staticmethod
    def create_composite_rgb(masks: Dict[str, np.ndarray]) -> np.ndarray:
        """Create false-color RGB composite for preview.

        Combines up to 3 masks into RGB channels (first 3 masks found).

        Args:
            masks: Dictionary of mask name -> mask array

        Returns:
            RGB image (uint8) with shape (height, width, 3)
        """
        if not masks:
            raise ValueError("No masks provided for composite")

        # Get first mask to determine shape
        first_mask = next(iter(masks.values()))
        height, width = first_mask.shape

        # Get up to 3 masks for RGB channels
        mask_list = list(masks.values())[:3]

        # Convert to 8-bit and pad if needed
        channels = []
        for mask in mask_list:
            channels.append(MaskGenerator.masks_to_8bit(mask))

        # Pad with zeros if less than 3 masks
        while len(channels) < 3:
            channels.append(np.zeros((height, width), dtype=np.uint8))

        # Stack into RGB
        rgb = np.stack(channels, axis=2)

        return rgb
