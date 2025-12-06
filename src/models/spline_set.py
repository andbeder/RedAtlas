"""Spline set data model for grouping splines."""

from dataclasses import dataclass, field
from typing import List, Tuple
import uuid


@dataclass
class SplineSet:
    """Named group of splines for reuse across intensity layers.

    Attributes:
        id: Unique identifier
        name: Display name (e.g., "Main Roads", "River Paths")
        spline_ids: List of spline IDs in this set
        color: Display color for visualization (RGB tuple, 0-255)
    """

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = "Spline Set"
    spline_ids: List[str] = field(default_factory=list)
    color: Tuple[int, int, int] = (255, 255, 0)  # Yellow default

    def __post_init__(self):
        """Validate color values."""
        if len(self.color) != 3:
            raise ValueError(f"Color must be RGB tuple with 3 values, got {len(self.color)}")
        for c in self.color:
            if not 0 <= c <= 255:
                raise ValueError(f"Color values must be 0-255, got {c}")

    def add_spline(self, spline_id: str):
        """Add a spline to this set.

        Args:
            spline_id: ID of spline to add

        Raises:
            ValueError: If spline already in set
        """
        if spline_id in self.spline_ids:
            raise ValueError(f"Spline '{spline_id}' already in set '{self.name}'")
        self.spline_ids.append(spline_id)

    def remove_spline(self, spline_id: str) -> bool:
        """Remove a spline from this set.

        Args:
            spline_id: ID of spline to remove

        Returns:
            True if spline was found and removed, False otherwise
        """
        if spline_id in self.spline_ids:
            self.spline_ids.remove(spline_id)
            return True
        return False

    def has_spline(self, spline_id: str) -> bool:
        """Check if spline is in this set.

        Args:
            spline_id: ID of spline to check

        Returns:
            True if spline is in this set
        """
        return spline_id in self.spline_ids

    @property
    def spline_count(self) -> int:
        """Get number of splines in this set."""
        return len(self.spline_ids)

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "spline_ids": self.spline_ids.copy(),
            "color": list(self.color),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "SplineSet":
        """Deserialize from dictionary.

        Args:
            data: Dictionary containing spline set data

        Returns:
            SplineSet instance
        """
        return cls(
            id=data.get("id", str(uuid.uuid4())),
            name=data.get("name", "Spline Set"),
            spline_ids=data.get("spline_ids", []),
            color=tuple(data.get("color", [255, 255, 0])),
        )
