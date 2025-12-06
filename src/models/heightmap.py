"""Heightmap data model."""

from dataclasses import dataclass
from typing import Optional, Tuple
import numpy as np
from pathlib import Path


@dataclass
class Heightmap:
    """Represents a 16-bit grayscale heightmap.

    Attributes:
        file_path: Path to the original PNG file
        data: NumPy array containing height values (uint16)
        width: Width in pixels
        height: Height in pixels
    """

    file_path: Path
    data: np.ndarray
    width: int
    height: int

    def __post_init__(self):
        """Validate heightmap data after initialization."""
        if self.data.shape != (self.height, self.width):
            raise ValueError(
                f"Data shape {self.data.shape} doesn't match dimensions "
                f"({self.height}, {self.width})"
            )

        if self.data.dtype != np.uint16:
            raise ValueError(f"Data must be uint16, got {self.data.dtype}")

    @property
    def resolution(self) -> Tuple[int, int]:
        """Get heightmap resolution as (width, height)."""
        return (self.width, self.height)

    def get_pixel_value(self, x: int, y: int) -> Optional[int]:
        """Get height value at pixel coordinates.

        Args:
            x: X coordinate (0 to width-1)
            y: Y coordinate (0 to height-1)

        Returns:
            Height value (0-65535) or None if out of bounds
        """
        if 0 <= x < self.width and 0 <= y < self.height:
            return int(self.data[y, x])
        return None

    def is_valid_coordinate(self, x: float, y: float) -> bool:
        """Check if coordinate is within heightmap bounds.

        Args:
            x: X coordinate in pixels
            y: Y coordinate in pixels

        Returns:
            True if coordinate is within bounds
        """
        return 0 <= x < self.width and 0 <= y < self.height

    def to_dict(self) -> dict:
        """Serialize heightmap metadata to dictionary.

        Note: Does not include actual data array, only metadata.
        """
        return {
            "file_path": str(self.file_path),
            "width": self.width,
            "height": self.height,
        }

    @classmethod
    def from_dict(cls, data: dict, heightmap_data: np.ndarray) -> "Heightmap":
        """Deserialize heightmap from dictionary.

        Args:
            data: Dictionary with metadata
            heightmap_data: NumPy array with actual height data

        Returns:
            Heightmap instance
        """
        return cls(
            file_path=Path(data["file_path"]),
            data=heightmap_data,
            width=data["width"],
            height=data["height"],
        )
