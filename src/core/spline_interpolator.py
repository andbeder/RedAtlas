"""Spline interpolation algorithms for dense polyline sampling."""

from typing import List, Tuple
import numpy as np

from models.spline import Spline, SplinePoint


class SplineInterpolator:
    """Handles spline interpolation for converting control points to dense polylines."""

    @staticmethod
    def interpolate_catmull_rom(
        points: List[SplinePoint], samples_per_segment: int = 20, closed: bool = False
    ) -> List[Tuple[float, float]]:
        """Interpolate spline using Catmull-Rom algorithm.

        Args:
            points: List of control points
            samples_per_segment: Number of samples between each pair of control points
            closed: Whether spline forms a closed loop

        Returns:
            List of (x, y) tuples forming dense polyline
        """
        if len(points) < 2:
            return [(p.x, p.y) for p in points]

        # Convert points to numpy array for easier math
        control_points = np.array([(p.x, p.y) for p in points])

        result = []

        # For Catmull-Rom, we need 4 points for each segment
        # p0, p1, p2, p3 where we interpolate between p1 and p2
        num_segments = len(points) - 1
        if closed:
            num_segments = len(points)

        for i in range(num_segments):
            # Get the 4 control points for this segment
            if closed:
                p0 = control_points[(i - 1) % len(points)]
                p1 = control_points[i % len(points)]
                p2 = control_points[(i + 1) % len(points)]
                p3 = control_points[(i + 2) % len(points)]
            else:
                # For open splines, duplicate end points
                if i == 0:
                    p0 = control_points[0]  # Duplicate first point
                else:
                    p0 = control_points[i - 1]

                p1 = control_points[i]
                p2 = control_points[i + 1]

                if i == num_segments - 1:
                    p3 = control_points[-1]  # Duplicate last point
                else:
                    p3 = control_points[i + 2] if i + 2 < len(points) else control_points[-1]

            # Interpolate between p1 and p2
            for j in range(samples_per_segment):
                t = j / samples_per_segment

                # Catmull-Rom basis matrix calculation
                t2 = t * t
                t3 = t2 * t

                # Catmull-Rom spline formula
                point = (
                    0.5
                    * (
                        (2 * p1)
                        + (-p0 + p2) * t
                        + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                        + (-p0 + 3 * p1 - 3 * p2 + p3) * t3
                    )
                )

                result.append((float(point[0]), float(point[1])))

        # Add final point (unless closed, where it wraps around)
        if not closed:
            result.append((float(control_points[-1][0]), float(control_points[-1][1])))

        return result

    @staticmethod
    def interpolate_linear(
        points: List[SplinePoint], samples_per_segment: int = 20, closed: bool = False
    ) -> List[Tuple[float, float]]:
        """Interpolate spline using linear interpolation (simple polyline).

        Args:
            points: List of control points
            samples_per_segment: Number of samples between each pair of control points
            closed: Whether spline forms a closed loop

        Returns:
            List of (x, y) tuples forming dense polyline
        """
        if len(points) < 2:
            return [(p.x, p.y) for p in points]

        result = []
        num_segments = len(points) - 1
        if closed:
            num_segments = len(points)

        for i in range(num_segments):
            p1 = points[i]
            p2 = points[(i + 1) % len(points)] if closed else points[i + 1]

            for j in range(samples_per_segment):
                t = j / samples_per_segment
                x = p1.x + (p2.x - p1.x) * t
                y = p1.y + (p2.y - p1.y) * t
                result.append((x, y))

        # Add final point
        if not closed:
            result.append((points[-1].x, points[-1].y))

        return result

    @staticmethod
    def interpolate_bezier(
        points: List[SplinePoint], samples_per_segment: int = 20, closed: bool = False
    ) -> List[Tuple[float, float]]:
        """Interpolate spline using quadratic Bezier curves.

        Uses control points as anchors with automatic tangent generation.

        Args:
            points: List of control points
            samples_per_segment: Number of samples between each pair of control points
            closed: Whether spline forms a closed loop

        Returns:
            List of (x, y) tuples forming dense polyline
        """
        if len(points) < 2:
            return [(p.x, p.y) for p in points]

        if len(points) == 2:
            # Just linear interpolation for 2 points
            return SplineInterpolator.interpolate_linear(points, samples_per_segment, closed)

        result = []
        control_points = [(p.x, p.y) for p in points]

        num_segments = len(points) - 1
        if closed:
            num_segments = len(points)

        for i in range(num_segments):
            p0 = control_points[i]
            p1 = control_points[(i + 1) % len(points)] if closed else control_points[i + 1]

            # Generate control point for quadratic Bezier
            # Use midpoint of the line as control point for smooth curve
            if i < num_segments - 1 or closed:
                p_next = control_points[(i + 2) % len(points)] if closed else (
                    control_points[i + 2] if i + 2 < len(points) else p1
                )
                # Control point is weighted towards p1
                ctrl_x = (p0[0] + p1[0] * 2 + p_next[0]) / 4
                ctrl_y = (p0[1] + p1[1] * 2 + p_next[1]) / 4
            else:
                # Last segment, use midpoint
                ctrl_x = (p0[0] + p1[0]) / 2
                ctrl_y = (p0[1] + p1[1]) / 2

            # Quadratic Bezier interpolation
            for j in range(samples_per_segment):
                t = j / samples_per_segment
                t_inv = 1 - t

                # B(t) = (1-t)^2 * P0 + 2(1-t)t * PC + t^2 * P1
                x = t_inv * t_inv * p0[0] + 2 * t_inv * t * ctrl_x + t * t * p1[0]
                y = t_inv * t_inv * p0[1] + 2 * t_inv * t * ctrl_y + t * t * p1[1]

                result.append((x, y))

        # Add final point
        if not closed:
            result.append((control_points[-1][0], control_points[-1][1]))

        return result

    @staticmethod
    def interpolate_spline(
        spline: Spline, samples_per_segment: int = 20
    ) -> List[Tuple[float, float]]:
        """Interpolate a spline based on its interpolation type.

        Args:
            spline: Spline to interpolate
            samples_per_segment: Number of samples between control points

        Returns:
            List of (x, y) tuples forming dense polyline
        """
        if spline.interpolation_type == "catmull-rom":
            return SplineInterpolator.interpolate_catmull_rom(
                spline.points, samples_per_segment, spline.closed
            )
        elif spline.interpolation_type == "bezier":
            return SplineInterpolator.interpolate_bezier(
                spline.points, samples_per_segment, spline.closed
            )
        elif spline.interpolation_type == "linear":
            return SplineInterpolator.interpolate_linear(
                spline.points, samples_per_segment, spline.closed
            )
        else:
            # Default to Catmull-Rom
            return SplineInterpolator.interpolate_catmull_rom(
                spline.points, samples_per_segment, spline.closed
            )

    @staticmethod
    def calculate_total_length(interpolated_points: List[Tuple[float, float]]) -> float:
        """Calculate total length of interpolated polyline.

        Args:
            interpolated_points: List of (x, y) points

        Returns:
            Total length in pixels
        """
        if len(interpolated_points) < 2:
            return 0.0

        total = 0.0
        for i in range(len(interpolated_points) - 1):
            dx = interpolated_points[i + 1][0] - interpolated_points[i][0]
            dy = interpolated_points[i + 1][1] - interpolated_points[i][1]
            total += np.sqrt(dx * dx + dy * dy)

        return total
