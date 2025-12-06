"""Altitude-based intensity field generator for Phase 3.2."""

import numpy as np
from typing import Optional

try:
    from ..models.heightmap import Heightmap
except ImportError:
    from models.heightmap import Heightmap


class AltitudeFieldGenerator:
    """Generate intensity fields from heightmap altitude.

    The altitude field maps heightmap elevation values to normalized [0-1] intensities
    based on specified min/max altitude thresholds.

    Algorithm:
        1. Extract heightmap elevation data (16-bit uint, 0-65535)
        2. Normalize to [0-1] based on min_altitude and max_altitude
        3. Optionally invert (high altitude → low intensity)
        4. Clamp to [0-1] range
    """

    @staticmethod
    def generate(
        heightmap: Heightmap,
        min_altitude: float = 0.0,
        max_altitude: float = 65535.0,
        invert: bool = False
    ) -> np.ndarray:
        """Generate altitude-based intensity field.

        Args:
            heightmap: Source heightmap with elevation data
            min_altitude: Minimum altitude value (maps to intensity 0.0)
            max_altitude: Maximum altitude value (maps to intensity 1.0)
            invert: If True, high altitude → low intensity

        Returns:
            Normalized float32 intensity field [0-1]

        Raises:
            ValueError: If min_altitude >= max_altitude
        """
        if min_altitude >= max_altitude:
            raise ValueError(
                f"min_altitude must be < max_altitude, got {min_altitude} >= {max_altitude}"
            )

        # Get heightmap data as float for calculations
        elevation = heightmap.data.astype(np.float32)

        # Normalize to [0-1] based on altitude range, allowing subsaturation/supersaturation
        # Formula: (value - min) / (max - min)
        # Values below min_altitude will be < 0, values above max_altitude will be > 1
        altitude_range = max_altitude - min_altitude
        intensity = (elevation - min_altitude) / altitude_range

        # Invert if requested (high altitude → low intensity)
        if invert:
            intensity = 1.0 - intensity

        # DO NOT clamp here - allow subsaturation (<0) and supersaturation (>1)
        # This gives noise headroom on both sides before final alpha thresholding at 0

        return intensity

    @staticmethod
    def get_altitude_range(heightmap: Heightmap) -> tuple:
        """Get the min and max altitude values in the heightmap.

        Useful for UI widgets to set default slider ranges.

        Args:
            heightmap: Source heightmap

        Returns:
            Tuple of (min_altitude, max_altitude)
        """
        return float(heightmap.data.min()), float(heightmap.data.max())

    @staticmethod
    def preview_altitude_distribution(heightmap: Heightmap, bins: int = 100) -> np.ndarray:
        """Generate histogram of altitude distribution.

        Useful for visualizing altitude distribution in UI.

        Args:
            heightmap: Source heightmap
            bins: Number of histogram bins

        Returns:
            Histogram counts array of shape (bins,)
        """
        hist, _ = np.histogram(heightmap.data, bins=bins, range=(0, 65535))
        return hist
