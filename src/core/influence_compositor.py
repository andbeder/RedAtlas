"""Environmental influence compositor for mask generation."""

import numpy as np
from typing import Optional
from models.rule_parameters import InfluenceSettings, FalloffCurve
from .falloff_curves import FalloffCurves


class InfluenceCompositor:
    """Applies environmental influences to raw masks before compositing.

    Environmental influences (height, slope, hydrology) are applied multiplicatively
    to modify mask intensity based on terrain characteristics. This happens BEFORE
    noise application and final compositing.
    """

    def __init__(self):
        """Initialize the influence compositor."""
        self.falloff_curves = FalloffCurves()

    def apply_influences(
        self,
        raw_mask: np.ndarray,
        influence_settings: InfluenceSettings,
        heightmap: Optional[np.ndarray] = None,
        slope_map: Optional[np.ndarray] = None,
        water_distance: Optional[np.ndarray] = None
    ) -> np.ndarray:
        """Apply environmental influences to a raw mask before compositing.

        Each enabled influence multiplies the mask values, creating a combined
        environmental constraint. Influences use falloff curves for smooth transitions.

        Args:
            raw_mask: Input mask to modify (float32, 0-1 range)
            influence_settings: Environmental influence configuration
            heightmap: Normalized heightmap (0-1), required if height influence enabled
            slope_map: Slope map in degrees (0-90), required if slope influence enabled
            water_distance: Water distance field in pixels, required if hydrology enabled

        Returns:
            Modified mask with environmental influences applied (float32)

        Raises:
            ValueError: If required data is missing for enabled influences
        """
        # Validate inputs
        if influence_settings.height_enabled and heightmap is None:
            raise ValueError("Height influence enabled but no heightmap provided")
        if influence_settings.slope_enabled and slope_map is None:
            raise ValueError("Slope influence enabled but no slope_map provided")
        if influence_settings.hydrology_enabled and water_distance is None:
            raise ValueError("Hydrology influence enabled but no water_distance provided")

        # Start with a copy of the raw mask
        result = raw_mask.copy()

        # Apply height influence
        if influence_settings.height_enabled and heightmap is not None:
            height_mask = self._compute_height_influence(
                heightmap,
                influence_settings.min_height,
                influence_settings.max_height,
                influence_settings.height_falloff
            )
            result *= height_mask

        # Apply slope influence
        if influence_settings.slope_enabled and slope_map is not None:
            slope_mask = self._compute_slope_influence(
                slope_map,
                influence_settings.min_slope,
                influence_settings.max_slope,
                influence_settings.slope_falloff
            )
            result *= slope_mask

        # Apply hydrology influence
        if influence_settings.hydrology_enabled and water_distance is not None:
            hydro_mask = self._compute_hydrology_influence(
                water_distance,
                influence_settings.min_water_distance,
                influence_settings.max_water_distance,
                influence_settings.hydrology_falloff
            )
            result *= hydro_mask

        return result

    def _compute_height_influence(
        self,
        heightmap: np.ndarray,
        min_height: float,
        max_height: float,
        curve: FalloffCurve
    ) -> np.ndarray:
        """Compute height influence mask (1.0 within range, falloff outside).

        Creates a mask where:
        - height < min_height: fades to 0 with falloff
        - min_height <= height <= max_height: full strength (1.0)
        - height > max_height: fades to 0 with falloff

        Args:
            heightmap: Normalized heightmap (0-1)
            min_height: Minimum height threshold (0-1)
            max_height: Maximum height threshold (0-1)
            curve: Falloff curve type

        Returns:
            Height influence mask (0-1)
        """
        # Initialize with full strength everywhere
        mask = np.ones_like(heightmap, dtype=np.float32)

        # Falloff range: 10% of total height range on each side
        falloff_range = 0.1

        # Below minimum: fade out
        below_min = heightmap < min_height
        if np.any(below_min):
            # Distance below minimum (normalized to falloff_range)
            distance_below = (min_height - heightmap[below_min]) / falloff_range
            distance_below = np.clip(distance_below, 0.0, 1.0)

            # Apply falloff curve (inverted: 0 dist = 1.0, 1 dist = 0.0)
            if curve == FalloffCurve.SMOOTHSTEP:
                falloff = 1.0 - (distance_below * distance_below * (3.0 - 2.0 * distance_below))
            elif curve == FalloffCurve.GAUSSIAN:
                # Gaussian with sigma tuned for falloff
                sigma = 0.5
                falloff = np.exp(-(distance_below ** 2) / (2 * sigma * sigma))
            else:  # Linear
                falloff = 1.0 - distance_below

            mask[below_min] = falloff

        # Above maximum: fade out
        above_max = heightmap > max_height
        if np.any(above_max):
            distance_above = (heightmap[above_max] - max_height) / falloff_range
            distance_above = np.clip(distance_above, 0.0, 1.0)

            if curve == FalloffCurve.SMOOTHSTEP:
                falloff = 1.0 - (distance_above * distance_above * (3.0 - 2.0 * distance_above))
            elif curve == FalloffCurve.GAUSSIAN:
                sigma = 0.5
                falloff = np.exp(-(distance_above ** 2) / (2 * sigma * sigma))
            else:  # Linear
                falloff = 1.0 - distance_above

            mask[above_max] = falloff

        return mask

    def _compute_slope_influence(
        self,
        slope_map: np.ndarray,
        min_slope: float,
        max_slope: float,
        curve: FalloffCurve
    ) -> np.ndarray:
        """Compute slope influence mask (1.0 within range, falloff outside).

        Creates a mask where:
        - slope < min_slope: fades to 0 with falloff
        - min_slope <= slope <= max_slope: full strength (1.0)
        - slope > max_slope: fades to 0 with falloff

        Args:
            slope_map: Slope angles in degrees (0-90)
            min_slope: Minimum slope threshold (degrees)
            max_slope: Maximum slope threshold (degrees)
            curve: Falloff curve type

        Returns:
            Slope influence mask (0-1)
        """
        mask = np.ones_like(slope_map, dtype=np.float32)

        # Falloff range: 5 degrees on each side
        falloff_range = 5.0

        # Below minimum slope
        below_min = slope_map < min_slope
        if np.any(below_min):
            distance_below = (min_slope - slope_map[below_min]) / falloff_range
            distance_below = np.clip(distance_below, 0.0, 1.0)

            if curve == FalloffCurve.SMOOTHSTEP:
                falloff = 1.0 - (distance_below * distance_below * (3.0 - 2.0 * distance_below))
            elif curve == FalloffCurve.GAUSSIAN:
                sigma = 0.5
                falloff = np.exp(-(distance_below ** 2) / (2 * sigma * sigma))
            else:  # Linear
                falloff = 1.0 - distance_below

            mask[below_min] = falloff

        # Above maximum slope
        above_max = slope_map > max_slope
        if np.any(above_max):
            distance_above = (slope_map[above_max] - max_slope) / falloff_range
            distance_above = np.clip(distance_above, 0.0, 1.0)

            if curve == FalloffCurve.SMOOTHSTEP:
                falloff = 1.0 - (distance_above * distance_above * (3.0 - 2.0 * distance_above))
            elif curve == FalloffCurve.GAUSSIAN:
                sigma = 0.5
                falloff = np.exp(-(distance_above ** 2) / (2 * sigma * sigma))
            else:  # Linear
                falloff = 1.0 - distance_above

            mask[above_max] = falloff

        return mask

    def _compute_hydrology_influence(
        self,
        water_distance: np.ndarray,
        min_distance: float,
        max_distance: float,
        curve: FalloffCurve
    ) -> np.ndarray:
        """Compute hydrology influence based on distance to water.

        Creates a mask where:
        - distance < min_distance: fades to 0 (too close to water)
        - min_distance <= distance <= max_distance: full strength (1.0)
        - distance > max_distance: fades to 0 (too far from water)

        Args:
            water_distance: Distance to water in pixels
            min_distance: Minimum distance threshold (pixels)
            max_distance: Maximum distance threshold (pixels)
            curve: Falloff curve type

        Returns:
            Hydrology influence mask (0-1)
        """
        mask = np.ones_like(water_distance, dtype=np.float32)

        # Falloff ranges
        inner_falloff_range = 50.0  # 50px falloff on inner edge
        outer_falloff_range = 100.0  # 100px falloff on outer edge

        # Too close to water
        too_close = water_distance < min_distance
        if np.any(too_close):
            distance_inside = (min_distance - water_distance[too_close]) / inner_falloff_range
            distance_inside = np.clip(distance_inside, 0.0, 1.0)

            if curve == FalloffCurve.SMOOTHSTEP:
                falloff = 1.0 - (distance_inside * distance_inside * (3.0 - 2.0 * distance_inside))
            elif curve == FalloffCurve.GAUSSIAN:
                sigma = 0.5
                falloff = np.exp(-(distance_inside ** 2) / (2 * sigma * sigma))
            else:  # Linear
                falloff = 1.0 - distance_inside

            mask[too_close] = falloff

        # Too far from water
        too_far = water_distance > max_distance
        if np.any(too_far):
            distance_outside = (water_distance[too_far] - max_distance) / outer_falloff_range
            distance_outside = np.clip(distance_outside, 0.0, 1.0)

            if curve == FalloffCurve.SMOOTHSTEP:
                falloff = 1.0 - (distance_outside * distance_outside * (3.0 - 2.0 * distance_outside))
            elif curve == FalloffCurve.GAUSSIAN:
                sigma = 0.5
                falloff = np.exp(-(distance_outside ** 2) / (2 * sigma * sigma))
            else:  # Linear
                falloff = 1.0 - distance_outside

            mask[too_far] = falloff

        return mask
