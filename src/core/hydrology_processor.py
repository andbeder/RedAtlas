"""Hydrology processor for water distance field computation."""

import numpy as np
import cv2
from PIL import Image
from typing import Tuple, Optional
import os


class HydrologyProcessor:
    """Processes hydrology masks and computes distance-to-water fields.

    Handles loading of water body/wetness masks and computes Euclidean distance
    fields using OpenCV's distance transform.

    The water distance field is cached until the hydrology mask changes.
    """

    def __init__(self):
        """Initialize the hydrology processor with empty cache."""
        self._water_distance_cache: Optional[np.ndarray] = None
        self._hydrology_hash: Optional[int] = None

    def load_hydrology_mask(
        self,
        path: str,
        target_shape: Tuple[int, int]
    ) -> np.ndarray:
        """Load hydrology mask from file and resize to match heightmap.

        Args:
            path: Path to hydrology mask PNG (grayscale)
            target_shape: Target shape (height, width) to resize to

        Returns:
            Binary mask where 1.0 = water, 0.0 = land (float32)

        Raises:
            FileNotFoundError: If mask file doesn't exist
            ValueError: If image cannot be loaded
        """
        if not os.path.exists(path):
            raise FileNotFoundError(f"Hydrology mask not found: {path}")

        try:
            # Load image in grayscale mode
            img = Image.open(path).convert('L')

            # Resize to match heightmap using bilinear interpolation
            img = img.resize((target_shape[1], target_shape[0]), Image.BILINEAR)

            # Convert to numpy array and normalize to 0-1
            mask = np.array(img, dtype=np.float32) / 255.0

            return mask

        except Exception as e:
            raise ValueError(f"Failed to load hydrology mask from {path}: {e}")

    def generate_water_distance_field(
        self,
        hydrology_mask: np.ndarray,
        threshold: float = 0.5
    ) -> np.ndarray:
        """Compute distance-to-water field from hydrology mask.

        Uses OpenCV's distance transform (Euclidean L2 distance) to compute
        the shortest distance from each pixel to the nearest water pixel.

        Args:
            hydrology_mask: Float32 array (0-1) where high values indicate water
            threshold: Threshold for binarizing water mask (default 0.5)

        Returns:
            Float32 array of Euclidean distances to nearest water (in pixels)

        Raises:
            ValueError: If mask is not 2D
        """
        if hydrology_mask.ndim != 2:
            raise ValueError(f"Hydrology mask must be 2D, got shape {hydrology_mask.shape}")

        # Check cache
        current_hash = hash(hydrology_mask.tobytes())
        if self._hydrology_hash == current_hash and self._water_distance_cache is not None:
            return self._water_distance_cache

        # Binarize mask: values >= threshold become water (1), else land (0)
        binary_water = (hydrology_mask >= threshold).astype(np.uint8)

        # Invert for distance transform (0 = water/target, 1 = land/source)
        # Distance transform computes distance from 1 pixels to nearest 0 pixel
        binary_land = 1 - binary_water

        # Compute Euclidean distance field
        # DIST_L2: Euclidean distance
        # DIST_MASK_PRECISE: 5x5 mask for more accurate distances
        distance_field = cv2.distanceTransform(
            binary_land,
            cv2.DIST_L2,
            cv2.DIST_MASK_PRECISE
        )

        # Cache result
        self._water_distance_cache = distance_field.astype(np.float32)
        self._hydrology_hash = current_hash

        return self._water_distance_cache

    def generate_water_distance_field_from_file(
        self,
        path: str,
        target_shape: Tuple[int, int],
        threshold: float = 0.5
    ) -> np.ndarray:
        """Load hydrology mask and generate distance field in one step.

        Args:
            path: Path to hydrology mask PNG
            target_shape: Target shape (height, width)
            threshold: Water binarization threshold

        Returns:
            Float32 array of distances to water

        Raises:
            FileNotFoundError: If mask file doesn't exist
            ValueError: If image cannot be loaded or processed
        """
        mask = self.load_hydrology_mask(path, target_shape)
        return self.generate_water_distance_field(mask, threshold)

    def clear_cache(self):
        """Clear the cached water distance field.

        Useful when forcing regeneration or freeing memory.
        """
        self._water_distance_cache = None
        self._hydrology_hash = None

    @property
    def has_cache(self) -> bool:
        """Check if a water distance field is currently cached.

        Returns:
            True if cache is valid
        """
        return self._water_distance_cache is not None

    def get_water_coverage(self, hydrology_mask: np.ndarray, threshold: float = 0.5) -> float:
        """Calculate percentage of pixels covered by water.

        Args:
            hydrology_mask: Float32 array (0-1)
            threshold: Water binarization threshold

        Returns:
            Percentage of water coverage (0-100)
        """
        if hydrology_mask.size == 0:
            return 0.0

        water_pixels = np.sum(hydrology_mask >= threshold)
        total_pixels = hydrology_mask.size
        return (water_pixels / total_pixels) * 100.0
