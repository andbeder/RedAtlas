"""Distance field generation using OpenCV."""

from typing import List, Tuple
import numpy as np
import cv2
import time

from models.spline import Spline
from .spline_interpolator import SplineInterpolator


class DistanceFieldGenerator:
    """Generates distance fields from splines using OpenCV's distance transform."""

    @staticmethod
    def rasterize_splines(
        splines: List[Spline],
        resolution: Tuple[int, int],
        samples_per_segment: int = 20,
    ) -> np.ndarray:
        """Rasterize splines to a binary image.

        Args:
            splines: List of splines to rasterize
            resolution: (width, height) of output image
            samples_per_segment: Sampling density for spline interpolation

        Returns:
            Binary image (uint8) with splines drawn as white pixels
        """
        width, height = resolution

        # Create blank binary image
        binary_img = np.zeros((height, width), dtype=np.uint8)

        for spline in splines:
            if not spline.visible:
                continue

            # Interpolate spline to dense polyline
            interpolated = SplineInterpolator.interpolate_spline(
                spline, samples_per_segment
            )

            if len(interpolated) < 2:
                continue

            # Convert to integer pixel coordinates
            # OpenCV expects (x, y) tuples, but we need to handle array indexing carefully
            points = np.array(interpolated, dtype=np.float32)

            # Clip to image bounds
            points[:, 0] = np.clip(points[:, 0], 0, width - 1)
            points[:, 1] = np.clip(points[:, 1], 0, height - 1)

            # Convert to integer
            points = points.astype(np.int32)

            # Reshape for OpenCV polylines format: [num_polylines, num_points, 2]
            points_reshaped = points.reshape((-1, 1, 2))

            # Draw polyline with thickness to ensure continuous line
            cv2.polylines(
                binary_img,
                [points_reshaped],
                isClosed=spline.closed,
                color=255,
                thickness=2,  # Thickness ensures no gaps
                lineType=cv2.LINE_AA,  # Anti-aliased for smoother curves
            )

        return binary_img

    @staticmethod
    def compute_distance_field(
        binary_mask: np.ndarray, distance_type: int = cv2.DIST_L2
    ) -> np.ndarray:
        """Compute distance field from binary mask.

        Args:
            binary_mask: Binary image (uint8) with white pixels on splines
            distance_type: OpenCV distance type (DIST_L2, DIST_L1, etc.)

        Returns:
            Distance field (float32) where each pixel contains distance to nearest spline
        """
        # Ensure binary mask is uint8
        if binary_mask.dtype != np.uint8:
            binary_mask = binary_mask.astype(np.uint8)

        # Invert mask: distance transform computes distance from zero pixels
        # We want distance FROM spline pixels, so we need to invert
        inverted = cv2.bitwise_not(binary_mask)

        # Compute distance transform
        # DIST_MASK_PRECISE provides best accuracy
        distance_field = cv2.distanceTransform(
            inverted, distance_type, cv2.DIST_MASK_PRECISE
        )

        return distance_field.astype(np.float32)

    @staticmethod
    def generate_from_splines(
        splines: List[Spline],
        resolution: Tuple[int, int],
        samples_per_segment: int = 20,
        distance_type: int = cv2.DIST_L2,
    ) -> Tuple[np.ndarray, float]:
        """Generate distance field from splines.

        Args:
            splines: List of splines
            resolution: (width, height) of output
            samples_per_segment: Sampling density for spline interpolation
            distance_type: OpenCV distance type

        Returns:
            Tuple of (distance_field, generation_time_seconds)
        """
        start_time = time.time()

        # Rasterize splines to binary image
        binary_mask = DistanceFieldGenerator.rasterize_splines(
            splines, resolution, samples_per_segment
        )

        # Compute distance field
        distance_field = DistanceFieldGenerator.compute_distance_field(
            binary_mask, distance_type
        )

        elapsed_time = time.time() - start_time

        return distance_field, elapsed_time

    @staticmethod
    def get_distance_at_point(
        distance_field: np.ndarray, x: float, y: float
    ) -> float:
        """Get distance value at a specific point using bilinear interpolation.

        Args:
            distance_field: Distance field array
            x: X coordinate (can be fractional)
            y: Y coordinate (can be fractional)

        Returns:
            Interpolated distance value
        """
        height, width = distance_field.shape

        # Bounds check
        if x < 0 or x >= width - 1 or y < 0 or y >= height - 1:
            # Return edge value
            x_int = int(np.clip(x, 0, width - 1))
            y_int = int(np.clip(y, 0, height - 1))
            return float(distance_field[y_int, x_int])

        # Bilinear interpolation
        x0 = int(np.floor(x))
        x1 = x0 + 1
        y0 = int(np.floor(y))
        y1 = y0 + 1

        fx = x - x0
        fy = y - y0

        # Get four corner values
        c00 = distance_field[y0, x0]
        c10 = distance_field[y0, x1]
        c01 = distance_field[y1, x0]
        c11 = distance_field[y1, x1]

        # Interpolate
        c0 = c00 * (1 - fx) + c10 * fx
        c1 = c01 * (1 - fx) + c11 * fx
        result = c0 * (1 - fy) + c1 * fy

        return float(result)

    @staticmethod
    def normalize_distance_field(
        distance_field: np.ndarray, max_distance: float = None
    ) -> np.ndarray:
        """Normalize distance field to 0-1 range.

        Args:
            distance_field: Distance field to normalize
            max_distance: Maximum distance value (auto-computed if None)

        Returns:
            Normalized distance field (float32, 0-1 range)
        """
        if max_distance is None:
            max_distance = np.max(distance_field)

        if max_distance == 0:
            return np.zeros_like(distance_field, dtype=np.float32)

        normalized = distance_field / max_distance
        return np.clip(normalized, 0.0, 1.0).astype(np.float32)

    @staticmethod
    def visualize_distance_field(distance_field: np.ndarray) -> np.ndarray:
        """Convert distance field to grayscale visualization.

        Args:
            distance_field: Distance field to visualize

        Returns:
            Grayscale image (uint8) suitable for display
        """
        # Normalize to 0-1
        normalized = DistanceFieldGenerator.normalize_distance_field(distance_field)

        # Convert to 8-bit grayscale
        vis = (normalized * 255).astype(np.uint8)

        return vis
