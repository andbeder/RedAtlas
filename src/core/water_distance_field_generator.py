"""Water distance-based intensity field generator for Phase 3.2."""

import numpy as np
import cv2
from pathlib import Path
from PIL import Image
from typing import Tuple

try:
    from ..models.heightmap import Heightmap
except ImportError:
    from models.heightmap import Heightmap


class WaterDistanceFieldGenerator:
    """Generate intensity fields from distance to water mask.

    The water distance field computes the shortest Euclidean distance from each
    pixel to the nearest water pixel, based on an imported water mask PNG.

    Algorithm:
        1. Load water mask PNG (grayscale, any bit depth)
        2. Binarize: intensity > threshold → water (1), else land (0)
        3. Compute distance transform using cv2.distanceTransform (Euclidean L2)
        4. Normalize to [0-1] based on max_distance
        5. Optionally invert (near water → low intensity)
        6. Clamp to [0-1] range

    Water Mask Format:
        - Grayscale PNG (8-bit, 16-bit, or RGB converted to grayscale)
        - White/bright pixels = water, black/dark pixels = land
        - Default threshold: 128 (for 8-bit) or 32768 (for 16-bit)
    """

    @staticmethod
    def generate(
        water_mask_path: str,
        target_resolution: Tuple[int, int],
        max_distance: float = 1000.0,
        invert: bool = False,
        water_threshold: int = 128
    ) -> np.ndarray:
        """Generate water distance-based intensity field.

        Args:
            water_mask_path: Path to water mask PNG file
            target_resolution: Target resolution (height, width) to match heightmap
            max_distance: Maximum distance in pixels (maps to intensity 1.0)
            invert: If True, near water → low intensity
            water_threshold: Binarization threshold (0-255 for 8-bit, 0-65535 for 16-bit)

        Returns:
            Normalized float32 intensity field [0-1]

        Raises:
            FileNotFoundError: If water mask file not found
            ValueError: If water mask cannot be loaded or has invalid format
        """
        # Load water mask
        water_mask = WaterDistanceFieldGenerator._load_water_mask(
            water_mask_path,
            target_resolution,
            water_threshold
        )

        # Debug: Check water mask stats
        water_pixels = np.sum(water_mask)
        total_pixels = water_mask.size
        water_percent = (water_pixels / total_pixels) * 100
        print(f"[WATER_MASK] Resolution: {water_mask.shape}")
        print(f"[WATER_MASK] Water pixels: {water_pixels:.0f} ({water_percent:.2f}%)")
        print(f"[WATER_MASK] Threshold used: {water_threshold}")

        # Compute distance transform
        # cv2.distanceTransform requires 8-bit binary mask (0 or 255)
        # Returns float32 distance field with Euclidean distances
        distance_field = cv2.distanceTransform(
            (water_mask * 255).astype(np.uint8),
            cv2.DIST_L2,
            cv2.DIST_MASK_PRECISE
        )

        print(f"[WATER_DISTANCE] Distance field stats: min={distance_field.min():.2f}, max={distance_field.max():.2f}, mean={distance_field.mean():.2f}")

        # Normalize to [0-1] based on max_distance, allowing supersaturation
        # Values > max_distance will be > 1 (supersaturated)
        intensity = distance_field / max_distance

        # Invert if requested (near water → low intensity)
        if invert:
            intensity = 1.0 - intensity

        # DO NOT clamp here - allow subsaturation (<0) and supersaturation (>1)
        # This gives noise headroom on both sides before final alpha thresholding at 0

        return intensity

    @staticmethod
    def _load_water_mask(
        water_mask_path: str,
        target_resolution: Tuple[int, int],
        water_threshold: int
    ) -> np.ndarray:
        """Load and preprocess water mask.

        Args:
            water_mask_path: Path to water mask PNG
            target_resolution: (height, width) to resize to
            water_threshold: Binarization threshold

        Returns:
            Binary float32 array (0.0 = land, 1.0 = water)

        Raises:
            FileNotFoundError: If file not found
            ValueError: If file cannot be loaded
        """
        path = Path(water_mask_path)
        if not path.exists():
            raise FileNotFoundError(f"Water mask not found: {water_mask_path}")

        try:
            # Load with Pillow
            img = Image.open(path)

            # Convert to grayscale if RGB
            if img.mode == "RGB" or img.mode == "RGBA":
                img = img.convert("L")  # 8-bit grayscale
            elif img.mode == "I;16":
                # 16-bit grayscale, keep as-is
                pass
            elif img.mode != "L":
                # Other modes, try to convert
                img = img.convert("L")

            # Convert to numpy array
            water_data = np.array(img)

            # Auto-detect bit depth and adjust threshold
            # 16-bit images have range 0-65535, need different threshold than 8-bit (0-255)
            if water_data.dtype == np.uint16:
                # Check if this looks like a distance field mask (lots of zeros, sparse non-zero)
                zero_percent = np.sum(water_data == 0) / water_data.size * 100
                if zero_percent > 90:
                    # Likely a distance field or anti-aliased mask from Gaea
                    # Use very low threshold to catch any non-zero pixels
                    actual_threshold = 100
                    print(f"[WATER_MASK] Detected 16-bit distance field ({zero_percent:.1f}% zeros), using low threshold: {actual_threshold}")
                else:
                    # Regular 16-bit mask: scale threshold from 8-bit range to 16-bit range
                    # 128/255 * 65535 = 32896
                    actual_threshold = int(water_threshold * (65535 / 255))
                    print(f"[WATER_MASK] Detected 16-bit image, adjusted threshold: {water_threshold} → {actual_threshold}")
            else:
                actual_threshold = water_threshold

            # Resize to target resolution if needed
            target_h, target_w = target_resolution
            if water_data.shape != (target_h, target_w):
                # Use INTER_NEAREST for binary masks to preserve sharp edges
                water_data = cv2.resize(
                    water_data,
                    (target_w, target_h),
                    interpolation=cv2.INTER_NEAREST
                )

            # Binarize: intensity > threshold → water (1.0), else land (0.0)
            water_mask = (water_data > actual_threshold).astype(np.float32)

            # Auto-detect if mask is inverted (common for Gaea distance field exports)
            # If >90% of pixels are water, the mask is likely inverted
            water_percent = np.mean(water_mask) * 100
            if water_percent > 90:
                print(f"[WATER_MASK] Detected inverted mask ({water_percent:.1f}% water), inverting...")
                water_mask = 1.0 - water_mask
                water_percent = np.mean(water_mask) * 100

            print(f"[WATER_MASK] Final water coverage: {water_percent:.2f}%")

            return water_mask

        except Exception as e:
            raise ValueError(f"Failed to load water mask: {str(e)}")

    @staticmethod
    def get_distance_range(
        water_mask_path: str,
        target_resolution: Tuple[int, int],
        water_threshold: int = 128
    ) -> tuple:
        """Get the min and max distance values in the water distance field.

        Useful for UI widgets to set default max_distance slider.

        Args:
            water_mask_path: Path to water mask PNG
            target_resolution: (height, width)
            water_threshold: Binarization threshold

        Returns:
            Tuple of (min_distance, max_distance) in pixels
        """
        try:
            water_mask = WaterDistanceFieldGenerator._load_water_mask(
                water_mask_path,
                target_resolution,
                water_threshold
            )

            distance_field = cv2.distanceTransform(
                (water_mask * 255).astype(np.uint8),
                cv2.DIST_L2,
                cv2.DIST_MASK_PRECISE
            )

            return float(distance_field.min()), float(distance_field.max())

        except Exception:
            # Return defaults if unable to compute
            return 0.0, 1000.0

    @staticmethod
    def preview_water_coverage(
        water_mask_path: str,
        target_resolution: Tuple[int, int],
        water_threshold: int = 128
    ) -> float:
        """Calculate percentage of water coverage in the mask.

        Useful for UI feedback.

        Args:
            water_mask_path: Path to water mask PNG
            target_resolution: (height, width)
            water_threshold: Binarization threshold

        Returns:
            Water coverage percentage (0.0-100.0)
        """
        try:
            water_mask = WaterDistanceFieldGenerator._load_water_mask(
                water_mask_path,
                target_resolution,
                water_threshold
            )

            water_pixels = np.sum(water_mask > 0.5)
            total_pixels = water_mask.size
            coverage = (water_pixels / total_pixels) * 100.0

            return float(coverage)

        except Exception:
            return 0.0

    @staticmethod
    def visualize_distance_field(
        water_mask_path: str,
        target_resolution: Tuple[int, int],
        max_distance: float = 1000.0,
        water_threshold: int = 128
    ) -> np.ndarray:
        """Generate RGB visualization of water distance field.

        Useful for debugging and previewing.

        Args:
            water_mask_path: Path to water mask PNG
            target_resolution: (height, width)
            max_distance: Maximum distance for normalization
            water_threshold: Binarization threshold

        Returns:
            RGB uint8 image with blue=water, gradient to green=far from water
        """
        try:
            water_mask = WaterDistanceFieldGenerator._load_water_mask(
                water_mask_path,
                target_resolution,
                water_threshold
            )

            distance_field = cv2.distanceTransform(
                (water_mask * 255).astype(np.uint8),
                cv2.DIST_L2,
                cv2.DIST_MASK_PRECISE
            )

            # Normalize to [0-1]
            distance_normalized = np.clip(distance_field / max_distance, 0, 1)

            # Create colormap: blue (water) → cyan → green (far from water)
            h, w = distance_normalized.shape
            rgb = np.zeros((h, w, 3), dtype=np.uint8)

            # Water pixels: pure blue
            rgb[water_mask > 0.5] = [0, 0, 255]

            # Land pixels: gradient from cyan to green
            land_mask = water_mask < 0.5
            rgb[land_mask, 0] = 0  # R
            rgb[land_mask, 1] = (distance_normalized[land_mask] * 255).astype(np.uint8)  # G
            rgb[land_mask, 2] = ((1.0 - distance_normalized[land_mask]) * 255).astype(np.uint8)  # B

            return rgb

        except Exception:
            # Return black image on error
            h, w = target_resolution
            return np.zeros((h, w, 3), dtype=np.uint8)
