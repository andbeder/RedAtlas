"""Slope map generator from heightmap data."""

import numpy as np
import cv2
from typing import Tuple, Optional


class SlopeGenerator:
    """Generates slope maps from heightmap data using gradient computation.

    Uses OpenCV's Sobel filter to compute heightmap gradients and converts
    them to slope angles in degrees (0-90°).

    The slope map is cached until the heightmap changes to avoid redundant computation.
    """

    def __init__(self):
        """Initialize the slope generator with empty cache."""
        self._slope_cache: Optional[np.ndarray] = None
        self._heightmap_hash: Optional[int] = None

    def generate_slope_map(
        self,
        heightmap: np.ndarray,
        world_scale: float = 1.0
    ) -> np.ndarray:
        """Compute slope map from heightmap using Sobel filter.

        Args:
            heightmap: 2D float32 array (normalized 0-1 or uint16)
            world_scale: Pixel-to-world ratio (currently unused for normalized heights)

        Returns:
            2D float32 array of slope angles in degrees (0-90)

        Raises:
            ValueError: If heightmap is not 2D
        """
        if heightmap.ndim != 2:
            raise ValueError(f"Heightmap must be 2D, got shape {heightmap.shape}")

        # Check cache
        current_hash = hash(heightmap.tobytes())
        if self._heightmap_hash == current_hash and self._slope_cache is not None:
            return self._slope_cache

        # Ensure heightmap is float32 and normalized
        if heightmap.dtype == np.uint16:
            heightmap_float = heightmap.astype(np.float32) / 65535.0
        elif heightmap.dtype == np.uint8:
            heightmap_float = heightmap.astype(np.float32) / 255.0
        else:
            heightmap_float = heightmap.astype(np.float32)

        # Compute gradients using Sobel operator (3x3 kernel)
        # Sobel computes discrete derivative using:
        # Gx = [-1  0  1]       Gy = [-1 -2 -1]
        #      [-2  0  2]            [ 0  0  0]
        #      [-1  0  1]            [ 1  2  1]
        grad_x = cv2.Sobel(heightmap_float, cv2.CV_64F, 1, 0, ksize=3)
        grad_y = cv2.Sobel(heightmap_float, cv2.CV_64F, 0, 1, ksize=3)

        # Compute gradient magnitude: sqrt(gx^2 + gy^2)
        gradient_magnitude = np.sqrt(grad_x**2 + grad_y**2)

        # Convert gradient magnitude to slope angle
        # slope = arctan(gradient_magnitude) where gradient is rise/run
        # For normalized heightmap (0-1) and pixel spacing, gradient magnitude
        # directly represents the tangent of slope angle
        slope_radians = np.arctan(gradient_magnitude)
        slope_degrees = np.degrees(slope_radians)

        # Clamp to valid range [0, 90]
        slope_degrees = np.clip(slope_degrees, 0.0, 90.0)

        # Cache result
        self._slope_cache = slope_degrees.astype(np.float32)
        self._heightmap_hash = current_hash

        return self._slope_cache

    def clear_cache(self):
        """Clear the cached slope map.

        Useful when forcing regeneration or freeing memory.
        """
        self._slope_cache = None
        self._heightmap_hash = None

    @property
    def has_cache(self) -> bool:
        """Check if a slope map is currently cached.

        Returns:
            True if cache is valid
        """
        return self._slope_cache is not None
