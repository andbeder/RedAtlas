"""Foliage species definitions and library management."""

from dataclasses import dataclass, field
from typing import List, Dict, Optional
from pathlib import Path
import json
import os


@dataclass
class SpeciesAssignment:
    """Assignment of a foliage species to a sub-layer.

    Multiple species can be assigned to a single sub-layer with different weights.

    Attributes:
        species_name: Reference to FoliageSpecies.name in global library
        density_multiplier: Layer-specific density modifier (0.0-30.0)
        weight: Distribution weight when multiple species assigned (0.0-1.0)
    """
    species_name: str
    density_multiplier: float = 1.0
    weight: float = 1.0

    def __post_init__(self):
        """Validate species assignment parameters."""
        if not self.species_name:
            raise ValueError("species_name cannot be empty")

        if not 0.0 <= self.density_multiplier <= 30.0:
            raise ValueError(f"density_multiplier must be 0-30.0, got {self.density_multiplier}")

        if not 0.0 <= self.weight <= 1.0:
            raise ValueError(f"weight must be 0-1.0, got {self.weight}")

    def to_dict(self) -> Dict:
        """Serialize to dictionary."""
        return {
            "species_name": self.species_name,
            "density_multiplier": self.density_multiplier,
            "weight": self.weight,
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "SpeciesAssignment":
        """Deserialize from dictionary."""
        return cls(
            species_name=data.get("species_name", ""),
            density_multiplier=data.get("density_multiplier", 1.0),
            weight=data.get("weight", 1.0),
        )


@dataclass
class FoliageSpecies:
    """Defines a foliage species with UE mesh assets and spawning parameters.

    Species are stored in a global library and assigned to sub-layers.
    Each species defines how foliage should be spawned in Unreal Engine.

    Attributes:
        # Identification
        name: Unique identifier (e.g., "oak_tree", "wildflower_mix")
        display_name: Human-readable name
        description: Optional description

        # UE Asset References
        mesh_assets: List of UE asset paths (e.g., "/Game/Foliage/Oak_01")

        # Spawning Parameters
        base_density: Instances per 1 square meter (0-30.0)
        density_std_dev: Gaussian variation (0-1.0)

        # Spatial Distribution
        minimum_distance: Poisson disk sampling distance in cm (default 200cm)

        # Transform Randomization
        scale_min: Minimum random scale multiplier
        scale_max: Maximum random scale multiplier
        rotation_min: Minimum yaw rotation in degrees
        rotation_max: Maximum yaw rotation in degrees
        surface_alignment: How much to tilt with terrain (0=upright, 1=fully aligned)

        # Rendering
        cast_shadows: Whether instances cast shadows
        cull_distance: Distance culling in cm (0 = no culling)
    """

    # Identification
    name: str
    display_name: str = ""
    description: str = ""

    # UE Asset References
    mesh_assets: List[str] = field(default_factory=list)

    # Spawning Parameters
    base_density: float = 0.5  # Instances per 1 sq meter
    density_std_dev: float = 0.1

    # Spatial Distribution
    minimum_distance: float = 200.0  # cm

    # Transform Randomization
    scale_min: float = 0.8
    scale_max: float = 1.2
    rotation_min: float = 0.0
    rotation_max: float = 360.0
    surface_alignment: float = 0.1

    # Rendering
    cast_shadows: bool = True
    cull_distance: float = 0.0  # 0 = no culling

    def __post_init__(self):
        """Validate species parameters."""
        if not self.name:
            raise ValueError("Species name cannot be empty")

        if not 0.0 <= self.base_density <= 30.0:
            raise ValueError(f"base_density must be 0-30.0, got {self.base_density}")

        if not 0.0 <= self.density_std_dev <= 1.0:
            raise ValueError(f"density_std_dev must be 0-1.0, got {self.density_std_dev}")

        if self.minimum_distance < 0.0:
            raise ValueError(f"minimum_distance must be >= 0, got {self.minimum_distance}")

        if self.scale_min > self.scale_max:
            raise ValueError(f"scale_min ({self.scale_min}) > scale_max ({self.scale_max})")

        if self.rotation_min > self.rotation_max:
            raise ValueError(f"rotation_min ({self.rotation_min}) > rotation_max ({self.rotation_max})")

        if not 0.0 <= self.surface_alignment <= 1.0:
            raise ValueError(f"surface_alignment must be 0-1, got {self.surface_alignment}")

        # Auto-generate display_name if not provided
        if not self.display_name:
            self.display_name = self.name.replace("_", " ").title()

    def to_dict(self) -> Dict:
        """Serialize to dictionary."""
        return {
            "name": self.name,
            "display_name": self.display_name,
            "description": self.description,
            "mesh_assets": self.mesh_assets,
            "base_density": self.base_density,
            "density_std_dev": self.density_std_dev,
            "minimum_distance": self.minimum_distance,
            "scale_min": self.scale_min,
            "scale_max": self.scale_max,
            "rotation_min": self.rotation_min,
            "rotation_max": self.rotation_max,
            "surface_alignment": self.surface_alignment,
            "cast_shadows": self.cast_shadows,
            "cull_distance": self.cull_distance,
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "FoliageSpecies":
        """Deserialize from dictionary."""
        return cls(
            name=data.get("name", ""),
            display_name=data.get("display_name", ""),
            description=data.get("description", ""),
            mesh_assets=data.get("mesh_assets", []),
            base_density=data.get("base_density", 0.5),
            density_std_dev=data.get("density_std_dev", 0.1),
            minimum_distance=data.get("minimum_distance", 200.0),
            scale_min=data.get("scale_min", 0.8),
            scale_max=data.get("scale_max", 1.2),
            rotation_min=data.get("rotation_min", 0.0),
            rotation_max=data.get("rotation_max", 360.0),
            surface_alignment=data.get("surface_alignment", 0.1),
            cast_shadows=data.get("cast_shadows", True),
            cull_distance=data.get("cull_distance", 0.0),
        )


class SpeciesLibrary:
    """Global species library with JSON storage.

    Stores foliage species definitions in a global JSON file.
    Species are shared across all projects.

    Default location: <user_config>/red_atlas/species_library.json
    """

    def __init__(self, library_path: Optional[Path] = None):
        """Initialize species library.

        Args:
            library_path: Path to JSON file. If None, uses default location.
        """
        if library_path is None:
            # Use default location in user config directory
            config_dir = self._get_config_dir()
            library_path = config_dir / "species_library.json"

        self.library_path = Path(library_path)
        self.species: Dict[str, FoliageSpecies] = {}
        self.load()

    def _get_config_dir(self) -> Path:
        """Get user configuration directory.

        Returns:
            Path to config directory (creates if needed)
        """
        if os.name == 'nt':  # Windows
            base = Path(os.environ.get('APPDATA', Path.home()))
        else:  # Unix/Mac
            base = Path.home() / '.config'

        config_dir = base / 'red_atlas'
        config_dir.mkdir(parents=True, exist_ok=True)
        return config_dir

    def load(self):
        """Load species from JSON file.

        Creates default library if file doesn't exist.
        """
        if not self.library_path.exists():
            self._create_default_library()
            return

        try:
            with open(self.library_path, 'r') as f:
                data = json.load(f)
                self.species = {
                    name: FoliageSpecies.from_dict(spec_data)
                    for name, spec_data in data.items()
                }
            print(f"Loaded {len(self.species)} species from {self.library_path}")
        except Exception as e:
            print(f"Warning: Failed to load species library: {e}")
            print("Creating new library...")
            self._create_default_library()

    def save(self):
        """Save species to JSON file."""
        try:
            # Ensure directory exists
            self.library_path.parent.mkdir(parents=True, exist_ok=True)

            data = {
                name: species.to_dict()
                for name, species in self.species.items()
            }

            with open(self.library_path, 'w') as f:
                json.dump(data, f, indent=2)

            print(f"Saved {len(self.species)} species to {self.library_path}")
        except Exception as e:
            raise IOError(f"Failed to save species library: {e}")

    def add_species(self, species: FoliageSpecies):
        """Add or update a species.

        Args:
            species: Species to add

        Raises:
            ValueError: If species name conflicts with existing species
        """
        if species.name in self.species:
            # Update existing
            print(f"Updating existing species: {species.name}")

        self.species[species.name] = species
        self.save()

    def remove_species(self, name: str):
        """Remove a species.

        Args:
            name: Species name to remove

        Raises:
            KeyError: If species doesn't exist
        """
        if name not in self.species:
            raise KeyError(f"Species '{name}' not found in library")

        del self.species[name]
        self.save()

    def get_species(self, name: str) -> Optional[FoliageSpecies]:
        """Get species by name.

        Args:
            name: Species name

        Returns:
            FoliageSpecies if found, None otherwise
        """
        return self.species.get(name)

    def list_species(self) -> List[FoliageSpecies]:
        """Get all species.

        Returns:
            List of all species in library
        """
        return list(self.species.values())

    def list_species_names(self) -> List[str]:
        """Get all species names.

        Returns:
            List of species names
        """
        return list(self.species.keys())

    def clear(self):
        """Remove all species from library."""
        self.species.clear()
        self.save()

    def _create_default_library(self):
        """Create default species library with examples."""
        defaults = [
            FoliageSpecies(
                name="oak_tree",
                display_name="Oak Tree",
                description="Large deciduous tree for temperate forests",
                mesh_assets=[],
                base_density=0.05,
                minimum_distance=500.0,
                scale_min=0.9,
                scale_max=1.1,
                surface_alignment=0.05
            ),
            FoliageSpecies(
                name="pine_tree",
                display_name="Pine Tree",
                description="Evergreen conifer for slopes and mountains",
                mesh_assets=[],
                base_density=0.08,
                minimum_distance=400.0,
                scale_min=0.85,
                scale_max=1.15,
                surface_alignment=0.1
            ),
            FoliageSpecies(
                name="grass_short",
                display_name="Short Grass",
                description="Ground cover grass for open areas",
                mesh_assets=[],
                base_density=2.0,
                minimum_distance=50.0,
                scale_min=0.8,
                scale_max=1.2,
                surface_alignment=0.3
            ),
            FoliageSpecies(
                name="grass_tall",
                display_name="Tall Grass",
                description="Tall grass for slopes and edges",
                mesh_assets=[],
                base_density=1.5,
                minimum_distance=70.0,
                scale_min=0.9,
                scale_max=1.3,
                surface_alignment=0.2
            ),
            FoliageSpecies(
                name="wildflower",
                display_name="Wildflower Mix",
                description="Small flowering plants for meadows",
                mesh_assets=[],
                base_density=1.0,
                minimum_distance=80.0,
                scale_min=0.7,
                scale_max=1.3,
                surface_alignment=0.15
            ),
            FoliageSpecies(
                name="fern",
                display_name="Fern",
                description="Shade-loving plants for wet areas",
                mesh_assets=[],
                base_density=0.8,
                minimum_distance=100.0,
                scale_min=0.75,
                scale_max=1.25,
                surface_alignment=0.2
            ),
            FoliageSpecies(
                name="bush_small",
                display_name="Small Bush",
                description="Low shrubs for undergrowth",
                mesh_assets=[],
                base_density=0.3,
                minimum_distance=150.0,
                scale_min=0.8,
                scale_max=1.2,
                surface_alignment=0.1
            ),
        ]

        for species in defaults:
            self.species[species.name] = species

        self.save()
        print(f"Created default library with {len(defaults)} species")


# Singleton instance for global access
_global_library: Optional[SpeciesLibrary] = None


def get_global_library() -> SpeciesLibrary:
    """Get the global species library singleton.

    Returns:
        Global SpeciesLibrary instance
    """
    global _global_library
    if _global_library is None:
        _global_library = SpeciesLibrary()
    return _global_library


def set_global_library(library: SpeciesLibrary):
    """Set the global species library.

    Args:
        library: SpeciesLibrary to use as global
    """
    global _global_library
    _global_library = library
