"""Unified intensity field generator dispatcher for Phase 3.2."""

import numpy as np
from typing import List, Optional, Dict

try:
    from ..models.heightmap import Heightmap
    from ..models.intensity_field import IntensityFieldSource, IntensityFieldType, IntensityLayer
    from ..models.spline_set import SplineSet
    from ..models.spline import Spline
except ImportError:
    from models.heightmap import Heightmap
    from models.intensity_field import IntensityFieldSource, IntensityFieldType, IntensityLayer
    from models.spline_set import SplineSet
    from models.spline import Spline

from .altitude_field_generator import AltitudeFieldGenerator
from .slope_field_generator import SlopeFieldGenerator
from .water_distance_field_generator import WaterDistanceFieldGenerator
from .distance_field_generator import DistanceFieldGenerator
from .spline_interpolator import SplineInterpolator


class UnifiedIntensityFieldGenerator:
    """Unified dispatcher for generating intensity fields from various sources.

    This class routes intensity field generation to the appropriate specialized
    generator based on the IntensityFieldSource type.

    Supported Sources:
        - DISTANCE_FROM_PATH: Uses DistanceFieldGenerator + SplineInterpolator
        - DISTANCE_FROM_WATER: Uses WaterDistanceFieldGenerator
        - ALTITUDE: Uses AltitudeFieldGenerator
        - SLOPE: Uses SlopeFieldGenerator
    """

    def __init__(self, heightmap: Heightmap):
        """Initialize unified generator.

        Args:
            heightmap: Source heightmap for altitude/slope calculations and resolution
        """
        self.heightmap = heightmap
        self.resolution = heightmap.data.shape  # (height, width)

    def generate_from_source(
        self,
        source: IntensityFieldSource,
        spline_sets: List[SplineSet],
        splines: List[Spline]
    ) -> np.ndarray:
        """Generate intensity field from source configuration.

        Args:
            source: Intensity field source specification
            spline_sets: List of available spline sets (for DISTANCE_FROM_PATH)
            splines: List of all splines (for resolving spline set members)

        Returns:
            Normalized float32 intensity field [0-1]

        Raises:
            ValueError: If source configuration is invalid or missing required data
        """
        if source.type == IntensityFieldType.DISTANCE_FROM_PATH:
            return self._generate_distance_from_path(source, spline_sets, splines)

        elif source.type == IntensityFieldType.DISTANCE_FROM_WATER:
            return self._generate_distance_from_water(source)

        elif source.type == IntensityFieldType.ALTITUDE:
            return self._generate_altitude(source)

        elif source.type == IntensityFieldType.SLOPE:
            return self._generate_slope(source)

        else:
            raise ValueError(f"Unknown intensity field type: {source.type}")

    def _generate_distance_from_path(
        self,
        source: IntensityFieldSource,
        spline_sets: List[SplineSet],
        splines: List[Spline]
    ) -> np.ndarray:
        """Generate distance from path intensity field.

        Args:
            source: Source with spline_set_id
            spline_sets: Available spline sets
            splines: All splines

        Returns:
            Normalized float32 distance field [0-1]
        """
        if not source.spline_set_id:
            raise ValueError("DISTANCE_FROM_PATH requires spline_set_id")

        # Find spline set
        spline_set = None
        for ss in spline_sets:
            if ss.id == source.spline_set_id:
                spline_set = ss
                break

        if not spline_set:
            raise ValueError(f"Spline set not found: {source.spline_set_id}")

        # Collect splines in this set
        selected_splines = []
        for spline in splines:
            if spline_set.has_spline(spline.id):
                selected_splines.append(spline)

        print(f"[DISTANCE_FROM_PATH] Spline set '{spline_set.name}' (id: {spline_set.id})")
        print(f"[DISTANCE_FROM_PATH] Total splines in project: {len(splines)}")
        print(f"[DISTANCE_FROM_PATH] Splines in this set: {len(selected_splines)}")

        if not selected_splines:
            # No splines in set, return zero field
            print(f"[DISTANCE_FROM_PATH] WARNING: No splines found in set, returning zero field")
            return np.zeros(self.resolution, dtype=np.float32)

        # Generate distance field
        # resolution is (height, width), but generate_from_splines expects (width, height)
        # Returns tuple of (field, time), we only need the field
        distance_field, _ = DistanceFieldGenerator.generate_from_splines(
            selected_splines,
            (self.resolution[1], self.resolution[0])  # (width, height)
        )

        # Normalize to [0-1] based on min/max values, allowing subsaturation and supersaturation
        # min_value and max_value are in pixels for distance fields
        # Values below min_value will be < 0, values above max_value will be > 1
        distance_range = source.max_value - source.min_value
        if distance_range <= 0:
            distance_range = 1.0  # Avoid division by zero

        print(f"[DISTANCE_FROM_PATH] Distance field stats: min={distance_field.min():.2f}, max={distance_field.max():.2f}")
        print(f"[DISTANCE_FROM_PATH] Normalization: min_value={source.min_value}, max_value={source.max_value}, range={distance_range}")

        # Map: min_value -> 0, max_value -> 1, but don't clamp (allow subsaturation/supersaturation)
        intensity = (distance_field - source.min_value) / distance_range

        # Invert if requested
        if source.invert:
            intensity = 1.0 - intensity

        # DO NOT clamp here - allow subsaturation (<0) and supersaturation (>1)
        # This gives noise headroom on both sides before final alpha thresholding at 0

        print(f"[DISTANCE_FROM_PATH] Intensity field stats: min={intensity.min():.2f}, max={intensity.max():.2f}, mean={intensity.mean():.2f}")

        return intensity

    def _generate_distance_from_water(self, source: IntensityFieldSource) -> np.ndarray:
        """Generate distance from water intensity field.

        Args:
            source: Source with water_mask_path

        Returns:
            Normalized float32 distance field [0-1]
        """
        if not source.water_mask_path:
            raise ValueError("DISTANCE_FROM_WATER requires water_mask_path")

        print(f"[DISTANCE_FROM_WATER] Water mask path: {source.water_mask_path}")
        print(f"[DISTANCE_FROM_WATER] Min value: {source.min_value}, Max value: {source.max_value}")
        print(f"[DISTANCE_FROM_WATER] Invert: {source.invert}")

        # Use max_value as max_distance parameter
        max_distance = source.max_value if source.max_value > 0 else 1000.0

        print(f"[DISTANCE_FROM_WATER] Max distance for normalization: {max_distance}")

        intensity = WaterDistanceFieldGenerator.generate(
            water_mask_path=source.water_mask_path,
            target_resolution=self.resolution,
            max_distance=max_distance,
            invert=source.invert,
            water_threshold=128  # Could make this configurable
        )

        print(f"[DISTANCE_FROM_WATER] Intensity field stats: min={intensity.min():.2f}, max={intensity.max():.2f}, mean={intensity.mean():.2f}")

        return intensity

    def _generate_altitude(self, source: IntensityFieldSource) -> np.ndarray:
        """Generate altitude-based intensity field.

        Args:
            source: Source with min_value/max_value/invert

        Returns:
            Normalized float32 altitude field [0-1]
        """
        intensity = AltitudeFieldGenerator.generate(
            heightmap=self.heightmap,
            min_altitude=source.min_value,
            max_altitude=source.max_value,
            invert=source.invert
        )

        return intensity

    def _generate_slope(self, source: IntensityFieldSource) -> np.ndarray:
        """Generate slope-based intensity field.

        Args:
            source: Source with min_value/max_value/invert

        Returns:
            Normalized float32 slope field [0-1]
        """
        intensity = SlopeFieldGenerator.generate(
            heightmap=self.heightmap,
            min_slope=source.min_value,
            max_slope=source.max_value,
            invert=source.invert,
            use_degrees=True  # Interpret min/max as degrees
        )

        return intensity

    def generate_layer_field(
        self,
        layer: IntensityLayer,
        spline_sets: List[SplineSet],
        splines: List[Spline]
    ) -> np.ndarray:
        """Generate complete intensity field for a layer (source + noise + modifiers).

        This is a convenience method that generates the base field and applies
        layer settings (noise will be applied later in compositing).

        Args:
            layer: IntensityLayer with source and settings
            spline_sets: Available spline sets
            splines: All splines

        Returns:
            Normalized float32 intensity field [0-1] with layer modifiers applied
        """
        # Generate base field from source
        intensity = self.generate_from_source(layer.source, spline_sets, splines)

        # Note: Noise layers will be applied during compositing in Phase 3.3
        # For now, we return just the base field

        return intensity

    @staticmethod
    def validate_source(
        source: IntensityFieldSource,
        heightmap: Optional[Heightmap] = None,
        spline_sets: Optional[List[SplineSet]] = None
    ) -> tuple:
        """Validate an intensity field source configuration.

        Args:
            source: Source to validate
            heightmap: Optional heightmap (for altitude/slope validation)
            spline_sets: Optional spline sets (for path validation)

        Returns:
            Tuple of (is_valid: bool, error_message: str)
        """
        try:
            # Type-specific validation
            if source.type == IntensityFieldType.DISTANCE_FROM_PATH:
                if not source.spline_set_id:
                    return False, "Distance from path requires a spline set"

                if spline_sets:
                    # Check if spline set exists
                    found = any(ss.id == source.spline_set_id for ss in spline_sets)
                    if not found:
                        return False, f"Spline set not found: {source.spline_set_id}"

            elif source.type == IntensityFieldType.DISTANCE_FROM_WATER:
                if not source.water_mask_path:
                    return False, "Distance from water requires a water mask path"

                # Check if file exists
                from pathlib import Path
                if not Path(source.water_mask_path).exists():
                    return False, f"Water mask file not found: {source.water_mask_path}"

            elif source.type == IntensityFieldType.ALTITUDE:
                if heightmap:
                    min_alt, max_alt = AltitudeFieldGenerator.get_altitude_range(heightmap)
                    if source.min_value < 0 or source.max_value > 65535:
                        return False, f"Altitude range must be 0-65535 (heightmap range: {min_alt:.0f}-{max_alt:.0f})"

            elif source.type == IntensityFieldType.SLOPE:
                if source.min_value < 0 or source.max_value > 90:
                    return False, "Slope range must be 0-90 degrees"

            # General validation
            if source.min_value >= source.max_value:
                return False, f"min_value must be < max_value ({source.min_value} >= {source.max_value})"

            return True, ""

        except Exception as e:
            return False, f"Validation error: {str(e)}"
