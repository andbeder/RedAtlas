"""Biome mask generator - rasterizes biome zones into density modifier masks.

Converts polygon-based biome zones into raster masks that control foliage density.
Each zone is rasterized with its modifiers, and overlapping zones are resolved by priority.
"""

import numpy as np
import cv2
from typing import Dict, Tuple, Optional
from pathlib import Path

from models.biome_zone import BiomeZone, BiomeZoneLayer


class BiomeMaskGenerator:
    """Generates raster masks from biome zones.

    Rasterizes polygon zones into masks where each pixel contains:
    - Zone ID (which zone wins at this pixel)
    - Density multiplier (from winning zone)
    - Layer-specific overrides (per-layer multipliers)

    For overlapping zones, higher priority zones override lower priority zones.
    """

    @staticmethod
    def rasterize_zones(
        biome_layer: BiomeZoneLayer,
        resolution: Tuple[int, int]
    ) -> Dict[str, np.ndarray]:
        """Rasterize all biome zones into masks.

        Args:
            biome_layer: BiomeZoneLayer containing zones to rasterize
            resolution: (width, height) of output masks

        Returns:
            Dictionary with keys:
            - "zone_id_mask": Integer mask with zone IDs (0 = no zone)
            - "density_mask": Float mask with density multipliers (1.0 = default)
            - "zone_lookup": Dict mapping zone_id -> zone index (for lookup)
        """
        width, height = resolution
        shape = (height, width)

        # Initialize masks
        zone_id_mask = np.zeros(shape, dtype=np.int32)  # 0 = no zone
        density_mask = np.ones(shape, dtype=np.float32)  # 1.0 = default (no modifier)
        priority_mask = np.full(shape, -1, dtype=np.int32)  # Track highest priority

        # Get enabled zones sorted by priority (lowest to highest)
        zones = [z for z in biome_layer.get_sorted_zones() if z.enabled and z.is_valid()]

        if not zones:
            # No zones, return default masks
            return {
                "zone_id_mask": zone_id_mask,
                "density_mask": density_mask,
                "zone_lookup": {}
            }

        # Create zone lookup (zone_id -> index)
        zone_lookup = {zone.id: i + 1 for i, zone in enumerate(zones)}

        # Rasterize each zone (lowest priority first)
        for zone in zones:
            zone_index = zone_lookup[zone.id]

            # Convert vertices to numpy array format for cv2
            vertices = np.array(zone.vertices, dtype=np.int32)

            if len(vertices) < 3:
                continue  # Skip invalid polygons

            # Create temporary mask for this zone
            zone_mask = np.zeros(shape, dtype=np.uint8)

            # Fill polygon
            cv2.fillPoly(zone_mask, [vertices], 255)

            # Where this zone is active and has higher priority, update masks
            active_pixels = (zone_mask == 255)
            higher_priority = (zone.priority > priority_mask) | (priority_mask == -1)
            update_pixels = active_pixels & higher_priority

            # Update zone ID mask
            zone_id_mask[update_pixels] = zone_index

            # Update density mask
            density_mask[update_pixels] = zone.modifiers.density_multiplier

            # Update priority mask
            priority_mask[update_pixels] = zone.priority

        return {
            "zone_id_mask": zone_id_mask,
            "density_mask": density_mask,
            "zone_lookup": zone_lookup
        }

    @staticmethod
    def apply_zone_modifiers_to_layer(
        layer_mask: np.ndarray,
        layer_name: str,
        zone_id_mask: np.ndarray,
        biome_layer: BiomeZoneLayer,
        zone_lookup: Dict[str, int]
    ) -> np.ndarray:
        """Apply biome zone modifiers to a specific mask layer.

        Args:
            layer_mask: Original layer mask (0-1 float)
            layer_name: Name of the layer
            zone_id_mask: Integer mask with zone IDs
            biome_layer: BiomeZoneLayer with zone definitions
            zone_lookup: Mapping of zone_id -> zone index

        Returns:
            Modified layer mask with zone modifiers applied
        """
        result = layer_mask.copy()

        # Build reverse lookup (zone index -> zone object)
        index_to_zone = {}
        for zone_id, zone_index in zone_lookup.items():
            zone = biome_layer.get_zone(zone_id)
            if zone:
                index_to_zone[zone_index] = zone

        # Apply modifiers for each zone
        for zone_index, zone in index_to_zone.items():
            # Find pixels belonging to this zone
            zone_pixels = (zone_id_mask == zone_index)

            if not zone_pixels.any():
                continue

            # Check if layer is disabled in this zone
            if layer_name in zone.modifiers.disabled_layers:
                result[zone_pixels] = 0.0
                continue

            # Apply layer-specific override if present
            if layer_name in zone.modifiers.layer_overrides:
                multiplier = zone.modifiers.layer_overrides[layer_name]
            else:
                # Use global density multiplier
                multiplier = zone.modifiers.density_multiplier

            # Apply multiplier
            result[zone_pixels] *= multiplier

        return np.clip(result, 0.0, 1.0).astype(np.float32)

    @staticmethod
    def get_zone_at_position(
        x: int,
        y: int,
        zone_id_mask: np.ndarray,
        biome_layer: BiomeZoneLayer,
        zone_lookup: Dict[str, int]
    ) -> Optional[BiomeZone]:
        """Get the biome zone at a specific pixel position.

        Args:
            x: X coordinate (pixel)
            y: Y coordinate (pixel)
            zone_id_mask: Integer mask with zone IDs
            biome_layer: BiomeZoneLayer with zone definitions
            zone_lookup: Mapping of zone_id -> zone index

        Returns:
            BiomeZone at position, or None if no zone
        """
        if y < 0 or y >= zone_id_mask.shape[0] or x < 0 or x >= zone_id_mask.shape[1]:
            return None

        zone_index = zone_id_mask[y, x]

        if zone_index == 0:
            return None

        # Find zone by index
        for zone_id, idx in zone_lookup.items():
            if idx == zone_index:
                return biome_layer.get_zone(zone_id)

        return None

    @staticmethod
    def visualize_zone_mask(
        zone_id_mask: np.ndarray,
        biome_layer: BiomeZoneLayer,
        zone_lookup: Dict[str, int]
    ) -> np.ndarray:
        """Create a color visualization of zone mask.

        Args:
            zone_id_mask: Integer mask with zone IDs
            biome_layer: BiomeZoneLayer with zone definitions
            zone_lookup: Mapping of zone_id -> zone index

        Returns:
            RGB image (uint8) with zones colored by their display colors
        """
        height, width = zone_id_mask.shape
        rgb_image = np.zeros((height, width, 3), dtype=np.uint8)

        # Build reverse lookup (zone index -> zone)
        index_to_zone = {}
        for zone_id, zone_index in zone_lookup.items():
            zone = biome_layer.get_zone(zone_id)
            if zone:
                index_to_zone[zone_index] = zone

        # Color each zone
        for zone_index, zone in index_to_zone.items():
            zone_pixels = (zone_id_mask == zone_index)
            rgb_image[zone_pixels] = zone.color

        return rgb_image

    @staticmethod
    def export_zone_mask_png(
        zone_id_mask: np.ndarray,
        file_path: Path,
        biome_layer: BiomeZoneLayer,
        zone_lookup: Dict[str, int]
    ):
        """Export zone mask as color PNG for debugging/preview.

        Args:
            zone_id_mask: Integer mask with zone IDs
            file_path: Path to save PNG
            biome_layer: BiomeZoneLayer with zone definitions
            zone_lookup: Mapping of zone_id -> zone index

        Raises:
            IOError: If save fails
        """
        try:
            from PIL import Image

            # Create color visualization
            rgb_image = BiomeMaskGenerator.visualize_zone_mask(
                zone_id_mask, biome_layer, zone_lookup
            )

            # Save as PNG
            img = Image.fromarray(rgb_image, mode="RGB")
            img.save(file_path)

            print(f"Exported zone mask visualization: {file_path}")

        except Exception as e:
            raise IOError(f"Failed to export zone mask: {e}")

    @staticmethod
    def get_zone_statistics(
        zone_id_mask: np.ndarray,
        biome_layer: BiomeZoneLayer,
        zone_lookup: Dict[str, int]
    ) -> Dict[str, Dict]:
        """Calculate coverage statistics for each zone.

        Args:
            zone_id_mask: Integer mask with zone IDs
            biome_layer: BiomeZoneLayer with zone definitions
            zone_lookup: Mapping of zone_id -> zone index

        Returns:
            Dictionary mapping zone_name -> statistics dict with:
            - pixel_count: Number of pixels covered
            - coverage_percent: Percentage of total area
            - density_multiplier: Zone's density multiplier
        """
        total_pixels = zone_id_mask.size
        stats = {}

        # Build reverse lookup
        index_to_zone = {}
        for zone_id, zone_index in zone_lookup.items():
            zone = biome_layer.get_zone(zone_id)
            if zone:
                index_to_zone[zone_index] = zone

        # Calculate stats for each zone
        for zone_index, zone in index_to_zone.items():
            zone_pixels = (zone_id_mask == zone_index)
            pixel_count = zone_pixels.sum()
            coverage_percent = (pixel_count / total_pixels) * 100.0

            stats[zone.name] = {
                "pixel_count": int(pixel_count),
                "coverage_percent": float(coverage_percent),
                "density_multiplier": zone.modifiers.density_multiplier,
                "priority": zone.priority,
                "layer_overrides": zone.modifiers.layer_overrides.copy(),
                "disabled_layers": zone.modifiers.disabled_layers.copy(),
            }

        return stats
