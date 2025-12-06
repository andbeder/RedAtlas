"""Falloff curve implementations for mask generation."""

import numpy as np
from models.rule_parameters import FalloffCurve


class FalloffCurves:
    """Implements various falloff curve functions."""

    @staticmethod
    def linear(distance: np.ndarray, start: float, end: float) -> np.ndarray:
        """Linear falloff from 1.0 to 0.0.

        Args:
            distance: Distance values
            start: Distance where falloff starts (value = 1.0)
            end: Distance where falloff ends (value = 0.0)

        Returns:
            Falloff values (0.0 - 1.0)
        """
        if end <= start:
            # No falloff range
            return np.where(distance <= start, 1.0, 0.0).astype(np.float32)

        # Linear interpolation
        t = (distance - start) / (end - start)
        result = 1.0 - t
        return np.clip(result, 0.0, 1.0).astype(np.float32)

    @staticmethod
    def smoothstep(distance: np.ndarray, start: float, end: float) -> np.ndarray:
        """Smoothstep falloff (cubic Hermite interpolation).

        Provides smooth, natural-looking falloff.

        Args:
            distance: Distance values
            start: Distance where falloff starts (value = 1.0)
            end: Distance where falloff ends (value = 0.0)

        Returns:
            Falloff values (0.0 - 1.0)
        """
        if end <= start:
            return np.where(distance <= start, 1.0, 0.0).astype(np.float32)

        # Normalize to 0-1 range
        t = (distance - start) / (end - start)
        t = np.clip(t, 0.0, 1.0)

        # Smoothstep formula: 3t^2 - 2t^3
        result = 1.0 - (t * t * (3.0 - 2.0 * t))
        return result.astype(np.float32)

    @staticmethod
    def gaussian(
        distance: np.ndarray, center: float, sigma: float = None
    ) -> np.ndarray:
        """Gaussian falloff centered at a distance.

        Args:
            distance: Distance values
            center: Center of gaussian (peak value = 1.0)
            sigma: Standard deviation (if None, auto-computed from center)

        Returns:
            Falloff values (0.0 - 1.0)
        """
        if sigma is None:
            # Auto-compute sigma: 3-sigma should reach near-zero at 2*center
            sigma = center / 2.0

        if sigma == 0:
            sigma = 1.0  # Prevent division by zero

        # Gaussian formula: exp(-((x - center)^2) / (2 * sigma^2))
        result = np.exp(-((distance - center) ** 2) / (2 * sigma * sigma))
        return result.astype(np.float32)

    @staticmethod
    def inverse_linear(distance: np.ndarray, start: float, end: float) -> np.ndarray:
        """Inverse linear falloff (0.0 to 1.0 instead of 1.0 to 0.0).

        Args:
            distance: Distance values
            start: Distance where falloff starts (value = 0.0)
            end: Distance where falloff ends (value = 1.0)

        Returns:
            Falloff values (0.0 - 1.0)
        """
        if end <= start:
            return np.where(distance >= end, 1.0, 0.0).astype(np.float32)

        t = (distance - start) / (end - start)
        result = t
        return np.clip(result, 0.0, 1.0).astype(np.float32)

    @staticmethod
    def apply_curve(
        distance: np.ndarray,
        curve_type: FalloffCurve,
        start: float,
        end: float,
        invert: bool = False,
    ) -> np.ndarray:
        """Apply a falloff curve to distance values.

        Args:
            distance: Distance field
            curve_type: Type of falloff curve
            start: Start distance
            end: End distance
            invert: Whether to invert the result (0->1, 1->0)

        Returns:
            Falloff values (0.0 - 1.0)
        """
        if curve_type == FalloffCurve.LINEAR:
            result = FalloffCurves.linear(distance, start, end)
        elif curve_type == FalloffCurve.SMOOTHSTEP:
            result = FalloffCurves.smoothstep(distance, start, end)
        elif curve_type == FalloffCurve.GAUSSIAN:
            # For Gaussian, use midpoint as center
            center = (start + end) / 2.0
            sigma = (end - start) / 4.0  # 4-sigma covers the range
            result = FalloffCurves.gaussian(distance, center, sigma)
        else:
            # Default to linear
            result = FalloffCurves.linear(distance, start, end)

        if invert:
            result = 1.0 - result

        return result

    @staticmethod
    def band_mask(
        distance: np.ndarray,
        inner_start: float,
        inner_end: float,
        outer_start: float,
        outer_end: float,
        curve_type: FalloffCurve = FalloffCurve.SMOOTHSTEP,
    ) -> np.ndarray:
        """Create a band mask with inner and outer falloff.

        Useful for the flowers/near-path mask.

        Args:
            distance: Distance field
            inner_start: Inner edge start (falloff from 0 to 1)
            inner_end: Inner edge end (reaches 1.0)
            outer_start: Outer edge start (stays at 1.0)
            outer_end: Outer edge end (falloff to 0)
            curve_type: Type of falloff curve

        Returns:
            Band mask (0.0 - 1.0)
        """
        # Inner falloff (0 -> 1)
        inner_falloff = FalloffCurves.apply_curve(
            distance, curve_type, inner_start, inner_end, invert=True
        )

        # Outer falloff (1 -> 0)
        outer_falloff = FalloffCurves.apply_curve(
            distance, curve_type, outer_start, outer_end, invert=False
        )

        # Combine: min of both (where both are active)
        result = np.minimum(inner_falloff, outer_falloff)

        return result.astype(np.float32)

    @staticmethod
    def growing_mask(
        distance: np.ndarray,
        start: float,
        end: float,
        curve_type: FalloffCurve = FalloffCurve.SMOOTHSTEP,
    ) -> np.ndarray:
        """Create a growing mask with subsaturation and supersaturation on both sides of the band.

        This is the correct behavior for layer masks where:
        - distance < start: value continues decreasing below 0 (subsaturated, allows noise headroom)
        - start <= distance <= end: value grows from 0 to 1 with falloff curve (within band)
        - distance > end: value continues to grow beyond 1 (supersaturated, allows noise headroom)

        The subsaturation/supersaturation allows noise modulation to have room to work with on both sides.

        Args:
            distance: Distance field
            start: Distance where band starts (value = 0)
            end: Distance where band ends (value = 1.0)
            curve_type: Type of falloff curve

        Returns:
            Growing mask (can be negative or exceed 1.0, will be clipped after noise application)
        """
        if end <= start:
            # No growth range, step function at start
            return np.where(distance >= start, 1.0, 0.0).astype(np.float32)

        # Calculate normalized distance within and beyond the band
        # t < 0 before start, t = 0 at start, t = 1 at end, t > 1 beyond end
        t = (distance - start) / (end - start)

        # Initialize result with linear values (allows subsaturation and supersaturation)
        result = t.copy()

        # Apply falloff curve only to the band region (0 <= t <= 1)
        # Before and after the band, values continue linearly
        mask_in_band = (distance >= start) & (distance <= end)

        if curve_type == FalloffCurve.SMOOTHSTEP:
            # Smoothstep interpolation for band region
            t_clamped = np.clip(t, 0.0, 1.0)
            curved = t_clamped * t_clamped * (3.0 - 2.0 * t_clamped)
            result = np.where(mask_in_band, curved, result)
        elif curve_type == FalloffCurve.GAUSSIAN:
            # Gaussian growth for band region
            # For t in [0, 1], create smooth growth
            t_clamped = np.clip(t, 0.0, 1.0)
            # Use error function for smooth S-curve
            from scipy.special import erf
            # Map [0, 1] to [-2, 2] for good sigmoid shape
            x = (t_clamped - 0.5) * 4
            curved = (erf(x) + 1) / 2  # Maps to [0, 1]
            result = np.where(mask_in_band, curved, result)
        else:  # Linear or default
            # Linear is already handled by t
            pass

        return result.astype(np.float32)
