"""Slope-based intensity field generator for Phase 3.2."""

import numpy as np
import cv2
from typing import Optional

try:
    from ..models.heightmap import Heightmap
except ImportError:
    from models.heightmap import Heightmap


class SlopeFieldGenerator:
    """Generate intensity fields from heightmap slope.

    The slope field calculates terrain gradient (steepness) at each pixel
    and maps it to normalized [0-1] intensities.

    Algorithm:
        1. Calculate X and Y gradients using Sobel operator
        2. Compute gradient magnitude (slope strength)
        3. Convert to degrees (optional, for intuitive min/max values)
        4. Normalize to [0-1] based on min_slope and max_slope
        5. Optionally invert (steep slope → low intensity)
        6. Clamp to [0-1] range

    Slope Calculation:
        - Uses cv2.Sobel for gradient computation (efficient, handles edges well)
        - Slope = arctan(sqrt(dx^2 + dy^2)) converted to degrees
        - Typical range: 0° (flat) to 90° (vertical cliff)
    """

    @staticmethod
    def generate(
        heightmap: Heightmap,
        min_slope: float = 0.0,
        max_slope: float = 45.0,
        invert: bool = False,
        use_degrees: bool = True
    ) -> np.ndarray:
        """Generate slope-based intensity field.

        Args:
            heightmap: Source heightmap with elevation data
            min_slope: Minimum slope value (maps to intensity 0.0)
            max_slope: Maximum slope value (maps to intensity 1.0)
            invert: If True, steep slope → low intensity
            use_degrees: If True, interpret min/max as degrees (0-90), else as gradient magnitude

        Returns:
            Normalized float32 intensity field [0-1]

        Raises:
            ValueError: If min_slope >= max_slope
        """
        if min_slope >= max_slope:
            raise ValueError(
                f"min_slope must be < max_slope, got {min_slope} >= {max_slope}"
            )

        # Convert heightmap to float32 for gradient calculation
        elevation = heightmap.data.astype(np.float32)

        # Calculate gradients using Sobel operator (3x3 kernel)
        # Sobel is preferred over simple finite differences for better noise handling
        grad_x = cv2.Sobel(elevation, cv2.CV_32F, 1, 0, ksize=3)
        grad_y = cv2.Sobel(elevation, cv2.CV_32F, 0, 1, ksize=3)

        # Compute gradient magnitude
        gradient_magnitude = np.sqrt(grad_x**2 + grad_y**2)

        if use_degrees:
            # Convert gradient magnitude to slope in degrees
            # slope = arctan(gradient_magnitude) * 180/π
            # Range: 0° (flat) to 90° (vertical)
            slope = np.degrees(np.arctan(gradient_magnitude))
        else:
            # Use raw gradient magnitude (unitless)
            slope = gradient_magnitude

        # Normalize to [0-1] based on slope range, allowing subsaturation/supersaturation
        # Values below min_slope will be < 0, values above max_slope will be > 1
        slope_range = max_slope - min_slope
        intensity = (slope - min_slope) / slope_range

        # Invert if requested (steep → low intensity)
        if invert:
            intensity = 1.0 - intensity

        # DO NOT clamp here - allow subsaturation (<0) and supersaturation (>1)
        # This gives noise headroom on both sides before final alpha thresholding at 0

        return intensity

    @staticmethod
    def get_slope_range(heightmap: Heightmap, use_degrees: bool = True) -> tuple:
        """Get the min and max slope values in the heightmap.

        Useful for UI widgets to set default slider ranges.

        Args:
            heightmap: Source heightmap
            use_degrees: If True, return values in degrees (0-90)

        Returns:
            Tuple of (min_slope, max_slope)
        """
        # Calculate slopes
        elevation = heightmap.data.astype(np.float32)
        grad_x = cv2.Sobel(elevation, cv2.CV_32F, 1, 0, ksize=3)
        grad_y = cv2.Sobel(elevation, cv2.CV_32F, 0, 1, ksize=3)
        gradient_magnitude = np.sqrt(grad_x**2 + grad_y**2)

        if use_degrees:
            slope = np.degrees(np.arctan(gradient_magnitude))
        else:
            slope = gradient_magnitude

        return float(slope.min()), float(slope.max())

    @staticmethod
    def preview_slope_distribution(
        heightmap: Heightmap,
        bins: int = 100,
        use_degrees: bool = True
    ) -> np.ndarray:
        """Generate histogram of slope distribution.

        Useful for visualizing slope distribution in UI.

        Args:
            heightmap: Source heightmap
            bins: Number of histogram bins
            use_degrees: If True, histogram uses degrees (0-90)

        Returns:
            Histogram counts array of shape (bins,)
        """
        elevation = heightmap.data.astype(np.float32)
        grad_x = cv2.Sobel(elevation, cv2.CV_32F, 1, 0, ksize=3)
        grad_y = cv2.Sobel(elevation, cv2.CV_32F, 0, 1, ksize=3)
        gradient_magnitude = np.sqrt(grad_x**2 + grad_y**2)

        if use_degrees:
            slope = np.degrees(np.arctan(gradient_magnitude))
            range_max = 90.0
        else:
            slope = gradient_magnitude
            range_max = slope.max()

        hist, _ = np.histogram(slope, bins=bins, range=(0, range_max))
        return hist

    @staticmethod
    def visualize_slope_direction(heightmap: Heightmap) -> np.ndarray:
        """Generate slope direction (aspect) as RGB visualization.

        Useful for debugging and visualizing terrain orientation.

        Args:
            heightmap: Source heightmap

        Returns:
            RGB uint8 image where hue = aspect direction (0-360°)
        """
        elevation = heightmap.data.astype(np.float32)
        grad_x = cv2.Sobel(elevation, cv2.CV_32F, 1, 0, ksize=3)
        grad_y = cv2.Sobel(elevation, cv2.CV_32F, 0, 1, ksize=3)

        # Calculate aspect (slope direction) in degrees
        # arctan2(dy, dx) gives direction from -180 to 180
        aspect = np.degrees(np.arctan2(grad_y, grad_x))
        aspect = (aspect + 360) % 360  # Convert to 0-360

        # Convert to HSV (hue = aspect, saturation = 1, value = gradient magnitude normalized)
        gradient_magnitude = np.sqrt(grad_x**2 + grad_y**2)
        gradient_normalized = np.clip(gradient_magnitude / gradient_magnitude.max(), 0, 1)

        # Create HSV image
        h, w = elevation.shape
        hsv = np.zeros((h, w, 3), dtype=np.uint8)
        hsv[:, :, 0] = (aspect / 2).astype(np.uint8)  # Hue (0-180 in OpenCV)
        hsv[:, :, 1] = 255  # Full saturation
        hsv[:, :, 2] = (gradient_normalized * 255).astype(np.uint8)  # Value = slope magnitude

        # Convert to RGB
        rgb = cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB)
        return rgb
