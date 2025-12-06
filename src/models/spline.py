"""Spline data model."""

from dataclasses import dataclass, field
from typing import List, Tuple
import uuid


@dataclass
class SplinePoint:
    """Represents a single control point in a spline.

    Attributes:
        x: X coordinate in pixel space
        y: Y coordinate in pixel space
    """

    x: float
    y: float

    def to_dict(self) -> dict:
        """Serialize point to dictionary."""
        return {"x": self.x, "y": self.y}

    @classmethod
    def from_dict(cls, data: dict) -> "SplinePoint":
        """Deserialize point from dictionary."""
        return cls(x=data["x"], y=data["y"])

    def as_tuple(self) -> Tuple[float, float]:
        """Get point as (x, y) tuple."""
        return (self.x, self.y)

    def distance_to(self, other: "SplinePoint") -> float:
        """Calculate Euclidean distance to another point."""
        dx = self.x - other.x
        dy = self.y - other.y
        return (dx * dx + dy * dy) ** 0.5


@dataclass
class Spline:
    """Represents a path spline with control points.

    Attributes:
        id: Unique identifier for the spline
        points: List of control points
        closed: Whether spline forms a closed loop
        interpolation_type: Type of interpolation ('catmull-rom' or 'bezier')
        visible: Whether spline is visible in viewport
    """

    points: List[SplinePoint]
    closed: bool = False
    interpolation_type: str = "catmull-rom"
    visible: bool = True
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def __post_init__(self):
        """Validate spline after initialization."""
        if len(self.points) < 2:
            raise ValueError("Spline must have at least 2 control points")

        if self.interpolation_type not in ["catmull-rom", "bezier", "linear"]:
            raise ValueError(
                f"Invalid interpolation type: {self.interpolation_type}. "
                "Must be 'catmull-rom', 'bezier', or 'linear'"
            )

    @property
    def num_points(self) -> int:
        """Get number of control points."""
        return len(self.points)

    def add_point(self, point: SplinePoint, index: int = -1):
        """Add a control point to the spline.

        Args:
            point: Point to add
            index: Position to insert at (-1 for append)
        """
        if index == -1:
            self.points.append(point)
        else:
            self.points.insert(index, point)

    def remove_point(self, index: int):
        """Remove a control point by index.

        Args:
            index: Index of point to remove

        Raises:
            ValueError: If removing would leave < 2 points
        """
        if len(self.points) <= 2:
            raise ValueError("Cannot remove point: spline must have at least 2 points")
        self.points.pop(index)

    def move_point(self, index: int, new_x: float, new_y: float):
        """Move a control point to new coordinates.

        Args:
            index: Index of point to move
            new_x: New X coordinate
            new_y: New Y coordinate
        """
        if 0 <= index < len(self.points):
            self.points[index].x = new_x
            self.points[index].y = new_y

    def get_point(self, index: int) -> SplinePoint:
        """Get control point by index.

        Args:
            index: Index of point to retrieve

        Returns:
            SplinePoint at index
        """
        return self.points[index]

    def get_bounds(self) -> Tuple[float, float, float, float]:
        """Get bounding box of spline.

        Returns:
            Tuple of (min_x, min_y, max_x, max_y)
        """
        if not self.points:
            return (0, 0, 0, 0)

        xs = [p.x for p in self.points]
        ys = [p.y for p in self.points]
        return (min(xs), min(ys), max(xs), max(ys))

    def length_estimate(self) -> float:
        """Estimate total length by summing segment distances.

        Returns:
            Approximate length in pixels
        """
        if len(self.points) < 2:
            return 0.0

        total = 0.0
        for i in range(len(self.points) - 1):
            total += self.points[i].distance_to(self.points[i + 1])

        if self.closed and len(self.points) > 0:
            total += self.points[-1].distance_to(self.points[0])

        return total

    def to_dict(self) -> dict:
        """Serialize spline to dictionary."""
        return {
            "id": self.id,
            "closed": self.closed,
            "interpolation_type": self.interpolation_type,
            "visible": self.visible,
            "points": [p.to_dict() for p in self.points],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Spline":
        """Deserialize spline from dictionary.

        Args:
            data: Dictionary containing spline data

        Returns:
            Spline instance
        """
        points = [SplinePoint.from_dict(p) for p in data["points"]]
        return cls(
            id=data.get("id", str(uuid.uuid4())),
            points=points,
            closed=data.get("closed", False),
            interpolation_type=data.get("interpolation_type", "catmull-rom"),
            visible=data.get("visible", True),
        )
