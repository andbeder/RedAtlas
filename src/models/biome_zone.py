"""Biome zone definitions for large-scale foliage variation.

Biome zones allow users to define polygonal regions with density modifiers,
layer enable/disable, and other overrides. Zones are rasterized to a biome mask
and exported to Unreal Engine.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
from pathlib import Path
import json


@dataclass
class BiomeZoneModifier:
    """Modifiers applied by a biome zone to mask layers.

    Each biome zone can modify foliage density and enable/disable layers
    within its boundaries.

    Attributes:
        density_multiplier: Global density multiplier for all layers (0-5.0)
        layer_overrides: Per-layer density multipliers (layer_name -> multiplier)
        disabled_layers: List of layer names to disable in this zone
    """
    density_multiplier: float = 1.0  # Global multiplier (0-5.0)
    layer_overrides: Dict[str, float] = field(default_factory=dict)  # Per-layer multipliers
    disabled_layers: List[str] = field(default_factory=list)  # Disabled layer names

    def __post_init__(self):
        """Validate modifier parameters."""
        if not 0.0 <= self.density_multiplier <= 5.0:
            raise ValueError(f"density_multiplier must be 0-5.0, got {self.density_multiplier}")

        # Validate layer overrides
        for layer_name, multiplier in self.layer_overrides.items():
            if not 0.0 <= multiplier <= 5.0:
                raise ValueError(f"Layer override multiplier for '{layer_name}' must be 0-5.0, got {multiplier}")

    def to_dict(self) -> Dict:
        """Serialize to dictionary."""
        return {
            "density_multiplier": self.density_multiplier,
            "layer_overrides": self.layer_overrides.copy(),
            "disabled_layers": self.disabled_layers.copy(),
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "BiomeZoneModifier":
        """Deserialize from dictionary."""
        return cls(
            density_multiplier=data.get("density_multiplier", 1.0),
            layer_overrides=data.get("layer_overrides", {}).copy(),
            disabled_layers=data.get("disabled_layers", []).copy(),
        )


@dataclass
class BiomeZone:
    """Defines a biome zone as a polygon with modifiers.

    Biome zones are drawn by users as polygons. Each zone has a unique ID,
    a set of vertex points, and modifiers that affect foliage within the zone.

    Attributes:
        id: Unique identifier (UUID string)
        name: Display name (e.g., "Dense Forest", "Rocky Desert")
        vertices: List of (x, y) coordinates defining polygon boundary (pixel space)
        modifiers: Density and layer modifiers applied in this zone
        priority: Zone priority for overlapping zones (higher = higher priority)
        color: Display color for preview (R, G, B, 0-255)
        enabled: Whether this zone is active
    """
    id: str
    name: str = "Biome Zone"
    vertices: List[Tuple[float, float]] = field(default_factory=list)
    modifiers: BiomeZoneModifier = None
    priority: int = 0
    color: Tuple[int, int, int] = (128, 200, 128)  # Light green
    enabled: bool = True

    def __post_init__(self):
        """Initialize default modifiers if not provided."""
        if self.modifiers is None:
            self.modifiers = BiomeZoneModifier()

        # Validate vertices
        if len(self.vertices) < 3:
            if len(self.vertices) > 0:  # Only warn if vertices exist but < 3
                print(f"Warning: BiomeZone '{self.name}' has < 3 vertices, will not be rasterized")

        # Validate color
        if len(self.color) != 3 or not all(0 <= c <= 255 for c in self.color):
            raise ValueError(f"Color must be (R, G, B) with values 0-255, got {self.color}")

    def add_vertex(self, x: float, y: float):
        """Add a vertex to the polygon.

        Args:
            x: X coordinate in pixel space
            y: Y coordinate in pixel space
        """
        self.vertices.append((x, y))

    def remove_vertex(self, index: int):
        """Remove a vertex by index.

        Args:
            index: Index of vertex to remove
        """
        if 0 <= index < len(self.vertices):
            self.vertices.pop(index)

    def move_vertex(self, index: int, x: float, y: float):
        """Move a vertex to a new position.

        Args:
            index: Index of vertex to move
            x: New X coordinate
            y: New Y coordinate
        """
        if 0 <= index < len(self.vertices):
            self.vertices[index] = (x, y)

    def is_valid(self) -> bool:
        """Check if zone has valid polygon (at least 3 vertices).

        Returns:
            True if zone has valid polygon
        """
        return len(self.vertices) >= 3

    def get_bounds(self) -> Optional[Tuple[float, float, float, float]]:
        """Get bounding box of polygon.

        Returns:
            (min_x, min_y, max_x, max_y) or None if no vertices
        """
        if not self.vertices:
            return None

        xs = [v[0] for v in self.vertices]
        ys = [v[1] for v in self.vertices]
        return (min(xs), min(ys), max(xs), max(ys))

    def to_dict(self) -> Dict:
        """Serialize to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "vertices": [(float(x), float(y)) for x, y in self.vertices],
            "modifiers": self.modifiers.to_dict(),
            "priority": self.priority,
            "color": list(self.color),
            "enabled": self.enabled,
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "BiomeZone":
        """Deserialize from dictionary."""
        # Deserialize modifiers
        modifiers_data = data.get("modifiers", {})
        modifiers = BiomeZoneModifier.from_dict(modifiers_data)

        # Convert color list to tuple
        color_list = data.get("color", [128, 200, 128])
        color = tuple(color_list)

        # Convert vertices
        vertices = [tuple(v) for v in data.get("vertices", [])]

        return cls(
            id=data.get("id", ""),
            name=data.get("name", "Biome Zone"),
            vertices=vertices,
            modifiers=modifiers,
            priority=data.get("priority", 0),
            color=color,
            enabled=data.get("enabled", True),
        )


@dataclass
class BiomeZoneLayer:
    """Collection of biome zones for a project.

    Manages all biome zones and provides zone lookup/query operations.

    Attributes:
        zones: Dictionary of zone_id -> BiomeZone
    """
    zones: Dict[str, BiomeZone] = field(default_factory=dict)

    def add_zone(self, zone: BiomeZone):
        """Add a biome zone.

        Args:
            zone: BiomeZone to add

        Raises:
            ValueError: If zone with same ID already exists
        """
        if zone.id in self.zones:
            raise ValueError(f"Biome zone with ID '{zone.id}' already exists")

        self.zones[zone.id] = zone

    def remove_zone(self, zone_id: str):
        """Remove a biome zone.

        Args:
            zone_id: ID of zone to remove

        Raises:
            KeyError: If zone doesn't exist
        """
        if zone_id not in self.zones:
            raise KeyError(f"Biome zone '{zone_id}' not found")

        del self.zones[zone_id]

    def get_zone(self, zone_id: str) -> Optional[BiomeZone]:
        """Get zone by ID.

        Args:
            zone_id: Zone ID

        Returns:
            BiomeZone if found, None otherwise
        """
        return self.zones.get(zone_id)

    def list_zones(self) -> List[BiomeZone]:
        """Get all zones.

        Returns:
            List of all biome zones
        """
        return list(self.zones.values())

    def list_enabled_zones(self) -> List[BiomeZone]:
        """Get all enabled zones.

        Returns:
            List of enabled biome zones
        """
        return [z for z in self.zones.values() if z.enabled]

    def get_sorted_zones(self) -> List[BiomeZone]:
        """Get zones sorted by priority (lowest to highest).

        For overlapping zones, higher priority zones override lower ones.

        Returns:
            List of zones sorted by priority
        """
        return sorted(self.zones.values(), key=lambda z: z.priority)

    def clear(self):
        """Remove all zones."""
        self.zones.clear()

    def to_dict(self) -> Dict:
        """Serialize to dictionary."""
        return {
            "zones": {zone_id: zone.to_dict() for zone_id, zone in self.zones.items()}
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "BiomeZoneLayer":
        """Deserialize from dictionary."""
        zones_data = data.get("zones", {})
        zones = {zone_id: BiomeZone.from_dict(zone_data) for zone_id, zone_data in zones_data.items()}

        return cls(zones=zones)

    def save_json(self, file_path: Path):
        """Save biome zones to JSON file.

        Args:
            file_path: Path to save to

        Raises:
            IOError: If save fails
        """
        try:
            file_path.parent.mkdir(parents=True, exist_ok=True)

            with open(file_path, 'w') as f:
                json.dump(self.to_dict(), f, indent=2)

            print(f"Saved {len(self.zones)} biome zones to {file_path}")

        except Exception as e:
            raise IOError(f"Failed to save biome zones: {e}")

    @classmethod
    def load_json(cls, file_path: Path) -> "BiomeZoneLayer":
        """Load biome zones from JSON file.

        Args:
            file_path: Path to load from

        Returns:
            BiomeZoneLayer instance

        Raises:
            IOError: If load fails
        """
        try:
            with open(file_path, 'r') as f:
                data = json.load(f)

            return cls.from_dict(data)

        except Exception as e:
            raise IOError(f"Failed to load biome zones: {e}")
