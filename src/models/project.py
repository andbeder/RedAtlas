"""Project data model."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Dict, Any
from pathlib import Path

from .heightmap import Heightmap
from .spline import Spline
from .rule_parameters import RuleParameters
from .biome_zone import BiomeZoneLayer
from .spline_set import SplineSet
from .intensity_field import IntensityLayer


@dataclass
class UIState:
    """Stores UI state for restoration.

    Attributes:
        viewport_zoom: Zoom level in viewport
        viewport_center_x: X coordinate of viewport center
        viewport_center_y: Y coordinate of viewport center
    """

    viewport_zoom: float = 1.0
    viewport_center_x: float = 0.0
    viewport_center_y: float = 0.0

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "viewport_zoom": self.viewport_zoom,
            "viewport_center_x": self.viewport_center_x,
            "viewport_center_y": self.viewport_center_y,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "UIState":
        """Deserialize from dictionary."""
        return cls(
            viewport_zoom=data.get("viewport_zoom", 1.0),
            viewport_center_x=data.get("viewport_center_x", 0.0),
            viewport_center_y=data.get("viewport_center_y", 0.0),
        )


@dataclass
class Project:
    """Main project data container.

    Attributes:
        name: Project name
        heightmap: Heightmap data (optional until loaded)
        splines: List of path splines
        rules: Rule parameters for mask generation (DEPRECATED in Phase 3)
        ui_state: UI state for restoration
        hydrology_mask_path: Path to hydrology mask PNG (optional)
        biome_zones: Biome zone layer with polygonal zones (Phase 2.3)
        spline_sets: Named groups of splines for reuse (Phase 3.1)
        intensity_layers: Intensity field layers (Phase 3.1)
        noise_seed: Random seed for Perlin noise generation
        created_at: Timestamp of project creation
        modified_at: Timestamp of last modification
        file_path: Path to saved project file (None if not saved)
        version: Project file format version
    """

    name: str
    heightmap: Optional[Heightmap] = None
    splines: List[Spline] = field(default_factory=list)
    rules: RuleParameters = field(default_factory=RuleParameters)  # Deprecated in Phase 3
    ui_state: UIState = field(default_factory=UIState)
    hydrology_mask_path: Optional[str] = None  # Path to water/wetness mask
    biome_zones: BiomeZoneLayer = field(default_factory=BiomeZoneLayer)  # Phase 2.3
    spline_sets: List[SplineSet] = field(default_factory=list)  # NEW: Phase 3.1
    intensity_layers: List[IntensityLayer] = field(default_factory=list)  # NEW: Phase 3.1
    noise_seed: int = 0  # Random seed for Perlin noise generation
    created_at: datetime = field(default_factory=datetime.now)
    modified_at: datetime = field(default_factory=datetime.now)
    file_path: Optional[Path] = None
    version: str = "3.0"  # Updated to v3.0 for Phase 3 features

    def __post_init__(self):
        """Ensure rules, ui_state, biome_zones, spline_sets, and intensity_layers are initialized."""
        if self.rules is None:
            self.rules = RuleParameters()
        if self.ui_state is None:
            self.ui_state = UIState()
        if self.biome_zones is None:
            self.biome_zones = BiomeZoneLayer()
        if self.spline_sets is None:
            self.spline_sets = []
        if self.intensity_layers is None:
            self.intensity_layers = []

    @property
    def has_heightmap(self) -> bool:
        """Check if project has a heightmap loaded."""
        return self.heightmap is not None

    @property
    def has_splines(self) -> bool:
        """Check if project has any splines."""
        return len(self.splines) > 0

    @property
    def is_saved(self) -> bool:
        """Check if project has been saved to disk."""
        return self.file_path is not None

    def add_spline(self, spline: Spline):
        """Add a spline to the project.

        Args:
            spline: Spline to add
        """
        self.splines.append(spline)
        self.mark_modified()

    def remove_spline(self, spline_id: str) -> bool:
        """Remove a spline by ID.

        Args:
            spline_id: ID of spline to remove

        Returns:
            True if spline was found and removed
        """
        for i, spline in enumerate(self.splines):
            if spline.id == spline_id:
                self.splines.pop(i)
                self.mark_modified()
                return True
        return False

    def get_spline_by_id(self, spline_id: str) -> Optional[Spline]:
        """Get a spline by its ID.

        Args:
            spline_id: ID of spline to find

        Returns:
            Spline if found, None otherwise
        """
        for spline in self.splines:
            if spline.id == spline_id:
                return spline
        return None

    def clear_splines(self):
        """Remove all splines from project."""
        self.splines.clear()
        self.mark_modified()

    # Spline Set Management (Phase 3.1)

    def add_spline_set(self, spline_set: SplineSet):
        """Add a spline set to the project.

        Args:
            spline_set: SplineSet to add
        """
        self.spline_sets.append(spline_set)
        self.mark_modified()

    def remove_spline_set(self, spline_set_id: str) -> bool:
        """Remove a spline set by ID.

        Args:
            spline_set_id: ID of spline set to remove

        Returns:
            True if spline set was found and removed
        """
        for i, spline_set in enumerate(self.spline_sets):
            if spline_set.id == spline_set_id:
                self.spline_sets.pop(i)
                self.mark_modified()
                return True
        return False

    def get_spline_set_by_id(self, spline_set_id: str) -> Optional[SplineSet]:
        """Get a spline set by its ID.

        Args:
            spline_set_id: ID of spline set to find

        Returns:
            SplineSet if found, None otherwise
        """
        for spline_set in self.spline_sets:
            if spline_set.id == spline_set_id:
                return spline_set
        return None

    def get_spline_set_by_name(self, name: str) -> Optional[SplineSet]:
        """Get a spline set by its name.

        Args:
            name: Name of spline set to find

        Returns:
            SplineSet if found, None otherwise
        """
        for spline_set in self.spline_sets:
            if spline_set.name == name:
                return spline_set
        return None

    # Intensity Layer Management (Phase 3.1)

    def add_intensity_layer(self, layer: IntensityLayer):
        """Add an intensity layer to the project.

        Args:
            layer: IntensityLayer to add
        """
        self.intensity_layers.append(layer)
        self.mark_modified()

    def remove_intensity_layer(self, layer_id: str) -> bool:
        """Remove an intensity layer by ID.

        Args:
            layer_id: ID of layer to remove

        Returns:
            True if layer was found and removed
        """
        for i, layer in enumerate(self.intensity_layers):
            if layer.id == layer_id:
                self.intensity_layers.pop(i)
                self.mark_modified()
                return True
        return False

    def get_intensity_layer_by_id(self, layer_id: str) -> Optional[IntensityLayer]:
        """Get an intensity layer by its ID.

        Args:
            layer_id: ID of layer to find

        Returns:
            IntensityLayer if found, None otherwise
        """
        for layer in self.intensity_layers:
            if layer.id == layer_id:
                return layer
        return None

    def get_sorted_intensity_layers(self) -> List[IntensityLayer]:
        """Get intensity layers sorted by priority (lowest to highest).

        Returns:
            List of IntensityLayer objects sorted by priority
        """
        return sorted(self.intensity_layers, key=lambda layer: layer.priority)

    def set_heightmap(self, heightmap: Heightmap):
        """Set project heightmap.

        Args:
            heightmap: Heightmap to set
        """
        self.heightmap = heightmap
        self.mark_modified()

    def mark_modified(self):
        """Update the modified timestamp."""
        self.modified_at = datetime.now()

    def to_dict(self, include_heightmap_data: bool = False) -> dict:
        """Serialize project to dictionary.

        Args:
            include_heightmap_data: Whether to include actual heightmap array data

        Returns:
            Dictionary representation of project
        """
        data = {
            "project_name": self.name,
            "version": self.version,
            "noise_seed": self.noise_seed,
            "hydrology_mask_path": self.hydrology_mask_path,
            "biome_zones": self.biome_zones.to_dict(),  # Phase 2.3
            "spline_sets": [ss.to_dict() for ss in self.spline_sets],  # NEW: Phase 3.1
            "intensity_layers": [layer.to_dict() for layer in self.intensity_layers],  # NEW: Phase 3.1
            "created_at": self.created_at.isoformat(),
            "modified_at": self.modified_at.isoformat(),
            "splines": [s.to_dict() for s in self.splines],
            "rules": self.rules.to_dict(),  # Deprecated in Phase 3, kept for backward compatibility
            "ui_state": self.ui_state.to_dict(),
        }

        # Add heightmap metadata (not the full data array)
        if self.heightmap:
            data["heightmap"] = self.heightmap.to_dict()

        if self.file_path:
            data["file_path"] = str(self.file_path)

        return data

    @classmethod
    def from_dict(cls, data: dict, heightmap: Optional[Heightmap] = None) -> "Project":
        """Deserialize project from dictionary.

        Args:
            data: Dictionary containing project data
            heightmap: Optional heightmap to attach (loaded separately)

        Returns:
            Project instance
        """
        # Parse timestamps
        created_at = datetime.fromisoformat(data.get("created_at", datetime.now().isoformat()))
        modified_at = datetime.fromisoformat(data.get("modified_at", datetime.now().isoformat()))

        # Deserialize splines
        splines = [Spline.from_dict(s) for s in data.get("splines", [])]

        # Deserialize rules
        rules = RuleParameters.from_dict(data.get("rules", {}))

        # Deserialize UI state
        ui_state = UIState.from_dict(data.get("ui_state", {}))

        # Deserialize biome zones (Phase 2.3)
        biome_zones_data = data.get("biome_zones", {})
        biome_zones = BiomeZoneLayer.from_dict(biome_zones_data)

        # Deserialize spline sets (NEW: Phase 3.1)
        spline_sets_data = data.get("spline_sets", [])
        spline_sets = [SplineSet.from_dict(ss) for ss in spline_sets_data]

        # Deserialize intensity layers (NEW: Phase 3.1)
        intensity_layers_data = data.get("intensity_layers", [])
        intensity_layers = [IntensityLayer.from_dict(layer) for layer in intensity_layers_data]

        # Get file path if available
        file_path = Path(data["file_path"]) if "file_path" in data else None

        return cls(
            name=data.get("project_name", "Untitled"),
            heightmap=heightmap,
            splines=splines,
            rules=rules,
            ui_state=ui_state,
            hydrology_mask_path=data.get("hydrology_mask_path"),
            biome_zones=biome_zones,  # Phase 2.3
            spline_sets=spline_sets,  # NEW: Phase 3.1
            intensity_layers=intensity_layers,  # NEW: Phase 3.1
            noise_seed=data.get("noise_seed", 0),
            created_at=created_at,
            modified_at=modified_at,
            file_path=file_path,
            version=data.get("version", "1.0"),  # Support v1, v2, v2.3, v3.0
        )

    @classmethod
    def create_new(cls, name: str, heightmap: Optional[Heightmap] = None) -> "Project":
        """Create a new project with default settings.

        Args:
            name: Project name
            heightmap: Optional heightmap to include

        Returns:
            New Project instance
        """
        return cls(name=name, heightmap=heightmap)
