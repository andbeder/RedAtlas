"""Sub-layer partitioning system for RGB mask generation."""

import numpy as np
from typing import List, Dict, Tuple, Optional
from models.rule_parameters import SubLayer


class SubLayerPartitioner:
    """Partitions an overall mask into up to 3 sub-layers (RGB channels).

    Uses INFLUENCE STRENGTH model:
    - Each sub-layer has strength values (0.0-1.0) for hydrology, slope, noise
    - Higher strength = stronger preference for that environmental condition
    - Each pixel assigned to sub-layer with highest combined influence score
    - Noise modulation applied AFTER partitioning

    Partitioning Algorithm (Option A: Exclusive Regions):
    1. For each pixel, compute influence score for each sub-layer
    2. Assign pixel to sub-layer with highest score
    3. Apply noise modulation to assigned sub-layer
    4. Result: RGB mask where each channel contains one sub-layer
    """

    def __init__(self):
        """Initialize the sub-layer partitioner."""
        pass

    def partition_mask(
        self,
        overall_mask: np.ndarray,
        sub_layers: List[SubLayer],
        hydrology_data: Optional[np.ndarray] = None,
        slope_data: Optional[np.ndarray] = None,
        noise_data: Optional[np.ndarray] = None,
    ) -> Dict[str, np.ndarray]:
        """Partition an overall mask into sub-layers based on environmental influences.

        Args:
            overall_mask: Overall layer mask (0-1 range, float32)
            sub_layers: List of 1-3 sub-layers to partition into
            hydrology_data: Normalized water distance (0-1, where 0=water, 1=far)
            slope_data: Normalized slope (0-1, where 0=flat, 1=steep)
            noise_data: Perlin noise field (-1 to 1, centered at 0)

        Returns:
            Dictionary with sub-layer names as keys, masks as values
            Also includes "_rgb" key with stacked RGB array (height, width, 3)

        Raises:
            ValueError: If more than 3 sub-layers provided
        """
        if len(sub_layers) > 3:
            raise ValueError(f"Maximum 3 sub-layers allowed, got {len(sub_layers)}")

        if len(sub_layers) == 0:
            # No sub-layers: return overall mask as grayscale
            return {"overall": overall_mask}

        shape = overall_mask.shape
        enabled_sub_layers = [sl for sl in sub_layers if sl.enabled]

        if len(enabled_sub_layers) == 0:
            # No enabled sub-layers: return overall mask
            return {"overall": overall_mask}

        # Normalize environmental data to 0-1 range
        if hydrology_data is not None:
            # Convert distance to proximity (0=far, 1=near water)
            max_distance = hydrology_data.max() if hydrology_data.max() > 0 else 1.0
            hydrology_normalized = 1.0 - (hydrology_data / max_distance)
        else:
            hydrology_normalized = np.zeros(shape, dtype=np.float32)

        if slope_data is not None:
            # Normalize slope to 0-1 (assuming input is 0-90 degrees)
            slope_normalized = slope_data / 90.0
        else:
            slope_normalized = np.zeros(shape, dtype=np.float32)

        if noise_data is not None:
            # Normalize noise from [-1, 1] to [0, 1]
            noise_normalized = (noise_data + 1.0) / 2.0
        else:
            noise_normalized = np.zeros(shape, dtype=np.float32)

        # Step 1: Compute influence scores for each sub-layer
        scores = []
        for sub_layer in enabled_sub_layers:
            # Combined score = weighted sum of environmental influences
            score = np.zeros(shape, dtype=np.float32)

            # Add hydrology influence
            if sub_layer.hydrology_strength > 0.0:
                score += hydrology_normalized * sub_layer.hydrology_strength

            # Add slope influence
            if sub_layer.slope_strength > 0.0:
                score += slope_normalized * sub_layer.slope_strength

            # Don't include noise_modulation in scoring (applied after partitioning)
            scores.append(score)

        # Step 2: Partition - assign each pixel to sub-layer with highest score
        # If all scores are 0, default to first sub-layer
        scores_array = np.stack(scores, axis=0)  # Shape: (num_sub_layers, height, width)

        # Find winner for each pixel
        winner_indices = np.argmax(scores_array, axis=0)  # Shape: (height, width)

        # Handle case where all scores are 0 (no influences enabled)
        all_zero_mask = np.all(scores_array == 0, axis=0)
        winner_indices[all_zero_mask] = 0  # Default to first sub-layer

        # Step 3: Create individual sub-layer masks
        sub_layer_masks = {}
        for i, sub_layer in enumerate(enabled_sub_layers):
            # Mask for pixels assigned to this sub-layer
            assigned = (winner_indices == i).astype(np.float32)

            # Multiply by overall mask to respect distance band
            sub_mask = assigned * overall_mask

            # Apply noise modulation if enabled
            if sub_layer.noise_modulation > 0.0 and noise_data is not None:
                # Noise as additive modulation (centered at 0)
                noise_contribution = noise_data * sub_layer.noise_modulation
                sub_mask = sub_mask + noise_contribution

            # Clip to valid range
            sub_mask = np.clip(sub_mask, 0.0, 1.0)

            sub_layer_masks[sub_layer.name] = sub_mask

        # Step 4: Create RGB composite
        # Pad to 3 channels if fewer sub-layers
        rgb_channels = []
        for i in range(3):
            if i < len(enabled_sub_layers):
                rgb_channels.append(sub_layer_masks[enabled_sub_layers[i].name])
            else:
                # Fill unused channels with 0
                rgb_channels.append(np.zeros(shape, dtype=np.float32))

        rgb_mask = np.stack(rgb_channels, axis=2)  # Shape: (height, width, 3)
        sub_layer_masks["_rgb"] = rgb_mask

        return sub_layer_masks

    def visualize_partitioning(
        self,
        sub_layer_masks: Dict[str, np.ndarray]
    ) -> Dict[str, any]:
        """Generate statistics about sub-layer partitioning.

        Args:
            sub_layer_masks: Dictionary of sub-layer masks

        Returns:
            Dictionary with statistics:
            - coverage: Percentage coverage per sub-layer
            - mean_intensity: Mean intensity per sub-layer
            - overlap: Overlap percentage (should be 0 for exclusive partitioning)
        """
        stats = {}

        # Filter out RGB composite
        layer_names = [k for k in sub_layer_masks.keys() if k != "_rgb" and k != "overall"]

        for name in layer_names:
            mask = sub_layer_masks[name]
            total_pixels = mask.size

            # Coverage: percentage of non-zero pixels
            non_zero = np.count_nonzero(mask)
            coverage = (non_zero / total_pixels) * 100.0

            # Mean intensity of non-zero pixels
            mean_intensity = np.mean(mask[mask > 0]) if non_zero > 0 else 0.0

            stats[name] = {
                "coverage": coverage,
                "mean_intensity": mean_intensity,
                "non_zero_pixels": non_zero
            }

        # Check overlap (should be minimal for exclusive partitioning)
        if len(layer_names) >= 2:
            total_assigned = sum(np.count_nonzero(sub_layer_masks[name]) for name in layer_names)
            total_pixels = sub_layer_masks[layer_names[0]].size
            # Overlap = pixels assigned to multiple layers / total pixels
            # For exclusive partitioning, this should be close to 0
            stats["_overlap_percentage"] = (total_assigned - total_pixels) / total_pixels * 100.0 if total_pixels > 0 else 0.0

        return stats
