"""Species group definitions for reusable foliage mixes."""

from dataclasses import dataclass, field
from typing import List, Dict
import uuid

from .species import SpeciesAssignment


@dataclass
class SpeciesGroup:
    """Reusable collection of species assignments.

    Species groups act as templates/mixes that can be applied to multiple
    subchannels. This allows you to define foliage combinations once
    (like "Forest Mix", "Meadow Flowers") and reuse them across layers.

    Example: A "Forest Mix" might contain:
    - Oak Tree (50% weight, 0.8x density)
    - Pine Tree (30% weight, 1.0x density)
    - Bush (20% weight, 1.2x density)

    This mix can then be assigned to any subchannel, and all three species
    will be spawned with their configured ratios.

    Attributes:
        id: Unique identifier
        name: Display name (e.g., "Forest Mix", "Meadow Flowers")
        description: Optional description
        species_assignments: List of species with weights and density multipliers
        color: Visualization color for UI (RGB tuple, 0-255)
    """

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = "New Species Group"
    description: str = ""
    species_assignments: List[SpeciesAssignment] = field(default_factory=list)
    color: tuple = (128, 128, 128)  # Gray default

    def __post_init__(self):
        """Validate species group."""
        if not self.name:
            raise ValueError("Species group name cannot be empty")

        if len(self.color) != 3:
            raise ValueError(f"Color must be RGB tuple with 3 values, got {len(self.color)}")

        for c in self.color:
            if not 0 <= c <= 255:
                raise ValueError(f"Color values must be 0-255, got {c}")

    def add_species(self, species_name: str, density_multiplier: float = 1.0, weight: float = 1.0) -> SpeciesAssignment:
        """Add a species to this group.

        Args:
            species_name: Name of species from global SpeciesLibrary
            density_multiplier: Layer-specific density modifier (0-30.0)
            weight: Distribution weight (0-1.0)

        Returns:
            The created SpeciesAssignment

        Raises:
            ValueError: If species already exists in group
        """
        # Check if species already in group
        for assignment in self.species_assignments:
            if assignment.species_name == species_name:
                raise ValueError(f"Species '{species_name}' already in group '{self.name}'")

        assignment = SpeciesAssignment(
            species_name=species_name,
            density_multiplier=density_multiplier,
            weight=weight
        )
        self.species_assignments.append(assignment)
        return assignment

    def remove_species(self, species_name: str):
        """Remove a species from this group.

        Args:
            species_name: Name of species to remove

        Raises:
            ValueError: If species not found in group
        """
        for i, assignment in enumerate(self.species_assignments):
            if assignment.species_name == species_name:
                self.species_assignments.pop(i)
                return

        raise ValueError(f"Species '{species_name}' not in group '{self.name}'")

    def get_species_names(self) -> List[str]:
        """Get list of species names in this group."""
        return [assignment.species_name for assignment in self.species_assignments]

    def get_total_weight(self) -> float:
        """Calculate total weight of all species."""
        return sum(assignment.weight for assignment in self.species_assignments)

    def normalize_weights(self):
        """Normalize all weights to sum to 1.0."""
        total_weight = self.get_total_weight()
        if total_weight > 0:
            for assignment in self.species_assignments:
                assignment.weight /= total_weight

    def copy_assignments(self) -> List[SpeciesAssignment]:
        """Create a deep copy of all species assignments.

        Returns:
            List of new SpeciesAssignment instances with same values
        """
        return [
            SpeciesAssignment(
                species_name=assignment.species_name,
                density_multiplier=assignment.density_multiplier,
                weight=assignment.weight
            )
            for assignment in self.species_assignments
        ]

    def to_dict(self) -> Dict:
        """Serialize to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "species_assignments": [assignment.to_dict() for assignment in self.species_assignments],
            "color": list(self.color),
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "SpeciesGroup":
        """Deserialize from dictionary."""
        # Deserialize species assignments
        assignments_data = data.get("species_assignments", [])
        assignments = [SpeciesAssignment.from_dict(a) for a in assignments_data]

        return cls(
            id=data.get("id", str(uuid.uuid4())),
            name=data.get("name", "New Species Group"),
            description=data.get("description", ""),
            species_assignments=assignments,
            color=tuple(data.get("color", [128, 128, 128])),
        )


class SpeciesGroupLibrary:
    """Global manager for species groups (singleton).

    Similar to SpeciesLibrary, species groups are stored globally
    and shared across all projects. This allows reusing mixes
    like "Forest Mix" or "Meadow Flowers" across different landscapes.

    Storage location: <user_config>/red_atlas/species_groups.json
    """

    def __init__(self, library_path=None):
        """Initialize species group library.

        Args:
            library_path: Path to JSON file. If None, uses default location.
        """
        if library_path is None:
            # Use default location in user config directory
            config_dir = self._get_config_dir()
            library_path = config_dir / "species_groups.json"

        self.library_path = library_path
        self.groups: Dict[str, SpeciesGroup] = {}
        self.load()

    def _get_config_dir(self):
        """Get user configuration directory.

        Returns:
            Path to config directory (creates if needed)
        """
        import os
        from pathlib import Path

        if os.name == 'nt':  # Windows
            base = Path(os.environ.get('APPDATA', Path.home()))
        else:  # Unix/Mac
            base = Path.home() / '.config'

        config_dir = base / 'red_atlas'
        config_dir.mkdir(parents=True, exist_ok=True)
        return config_dir

    def load(self):
        """Load species groups from JSON file.

        Creates empty library if file doesn't exist.
        """
        from pathlib import Path
        import json

        if not Path(self.library_path).exists():
            print(f"Species groups library not found, creating new at {self.library_path}")
            self.save()
            return

        try:
            with open(self.library_path, 'r') as f:
                data = json.load(f)
                self.groups = {
                    group_id: SpeciesGroup.from_dict(group_data)
                    for group_id, group_data in data.items()
                }
            print(f"Loaded {len(self.groups)} species groups from {self.library_path}")
        except Exception as e:
            print(f"Warning: Failed to load species groups: {e}")
            print("Creating new library...")
            self.save()

    def save(self):
        """Save species groups to JSON file."""
        import json
        from pathlib import Path

        try:
            # Ensure directory exists
            Path(self.library_path).parent.mkdir(parents=True, exist_ok=True)

            data = {
                group_id: group.to_dict()
                for group_id, group in self.groups.items()
            }

            with open(self.library_path, 'w') as f:
                json.dump(data, f, indent=2)

            print(f"Saved {len(self.groups)} species groups to {self.library_path}")
        except Exception as e:
            raise IOError(f"Failed to save species groups: {e}")

    def add_group(self, group: SpeciesGroup):
        """Add or update a species group.

        Args:
            group: SpeciesGroup to add
        """
        self.groups[group.id] = group
        self.save()

    def remove_group(self, group_id: str):
        """Remove a species group.

        Args:
            group_id: ID of group to remove

        Raises:
            KeyError: If group doesn't exist
        """
        if group_id not in self.groups:
            raise KeyError(f"Species group '{group_id}' not found")

        del self.groups[group_id]
        self.save()

    def get_group(self, group_id: str) -> SpeciesGroup:
        """Get a species group by ID.

        Args:
            group_id: ID of group to retrieve

        Returns:
            SpeciesGroup if found

        Raises:
            KeyError: If group doesn't exist
        """
        if group_id not in self.groups:
            raise KeyError(f"Species group '{group_id}' not found")

        return self.groups[group_id]

    def get_group_by_name(self, name: str) -> SpeciesGroup:
        """Get a species group by name.

        Args:
            name: Name of group to find

        Returns:
            SpeciesGroup if found

        Raises:
            KeyError: If group doesn't exist
        """
        for group in self.groups.values():
            if group.name == name:
                return group

        raise KeyError(f"Species group '{name}' not found")

    def list_groups(self) -> List[SpeciesGroup]:
        """Get all species groups.

        Returns:
            List of all species groups
        """
        return list(self.groups.values())

    def list_group_names(self) -> List[str]:
        """Get all species group names.

        Returns:
            List of group names
        """
        return [group.name for group in self.groups.values()]

    def clear(self):
        """Remove all species groups."""
        self.groups.clear()
        self.save()


# Singleton instance for global access
_global_group_library = None


def get_global_group_library() -> SpeciesGroupLibrary:
    """Get the global species group library singleton.

    Returns:
        Global SpeciesGroupLibrary instance
    """
    global _global_group_library
    if _global_group_library is None:
        _global_group_library = SpeciesGroupLibrary()
    return _global_group_library


def set_global_group_library(library: SpeciesGroupLibrary):
    """Set the global species group library.

    Args:
        library: SpeciesGroupLibrary to use as global
    """
    global _global_group_library
    _global_group_library = library
