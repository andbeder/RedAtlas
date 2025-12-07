"""Intensity field data models for Phase 3."""

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Tuple
import uuid

from .rule_parameters import NoiseLayer


class IntensityFieldType(Enum):
    """Types of intensity field sources."""
    DISTANCE_FROM_PATH = "distance_from_path"
    DISTANCE_FROM_WATER = "distance_from_water"
    ALTITUDE = "altitude"
    SLOPE = "slope"


@dataclass
class IntensityFieldSource:
    """Defines how to generate a base intensity field.

    Attributes:
        type: One of 4 source types
        spline_set_id: Required if type=DISTANCE_FROM_PATH
        water_mask_path: Required if type=DISTANCE_FROM_WATER (path to PNG)
        min_value: Minimum value for normalization
            - For DISTANCE_FROM_PATH/WATER: pixel distances (e.g., 0-500)
            - For ALTITUDE: heightmap units (e.g., 0-65535 for 16-bit)
            - For SLOPE: degrees (e.g., 0-45)
        max_value: Maximum value for normalization
        invert: Invert the field (e.g., high altitude → low intensity)
    """

    type: IntensityFieldType = IntensityFieldType.ALTITUDE
    spline_set_id: Optional[str] = None
    water_mask_path: Optional[str] = None
    min_value: float = 0.0
    max_value: float = 65535.0
    invert: bool = False

    def __post_init__(self):
        """Validate source configuration."""
        if self.type == IntensityFieldType.DISTANCE_FROM_PATH and not self.spline_set_id:
            raise ValueError("spline_set_id required for DISTANCE_FROM_PATH source")
        if self.type == IntensityFieldType.DISTANCE_FROM_WATER and not self.water_mask_path:
            raise ValueError("water_mask_path required for DISTANCE_FROM_WATER source")
        if self.min_value >= self.max_value:
            raise ValueError(f"min_value must be < max_value, got {self.min_value} >= {self.max_value}")

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "type": self.type.value,
            "spline_set_id": self.spline_set_id,
            "water_mask_path": self.water_mask_path,
            "min_value": self.min_value,
            "max_value": self.max_value,
            "invert": self.invert,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "IntensityFieldSource":
        """Deserialize from dictionary."""
        field_type = IntensityFieldType(data.get("type", "distance_from_path"))
        return cls(
            type=field_type,
            spline_set_id=data.get("spline_set_id"),
            water_mask_path=data.get("water_mask_path"),
            min_value=data.get("min_value", 0.0),
            max_value=data.get("max_value", 1.0),
            invert=data.get("invert", False),
        )


@dataclass
class Subchannel:
    """Partition of an intensity layer by threshold.

    Intensity values split into 2-3 subchannels for RGB export.
    Example: Layer intensity 0-1 split at 0.3 and 0.7:
    - Subchannel 0 (Red): intensity < 0.3
    - Subchannel 1 (Green): 0.3 <= intensity < 0.7
    - Subchannel 2 (Blue): intensity >= 0.7

    Attributes:
        name: Display name (e.g., "Sparse Flowers", "Dense Flowers")
        color: Visualization color for UI (RGB tuple, 0-255)
        species_assignments: Foliage species assigned to this subchannel
    """

    name: str = "Subchannel"
    color: Tuple[int, int, int] = (255, 0, 0)  # Red default
    species_assignments: List = field(default_factory=list)  # List[SpeciesAssignment]

    def __post_init__(self):
        """Validate color values."""
        if len(self.color) != 3:
            raise ValueError(f"Color must be RGB tuple with 3 values, got {len(self.color)}")
        for c in self.color:
            if not 0 <= c <= 255:
                raise ValueError(f"Color values must be 0-255, got {c}")

    def add_species(self, species_name: str, density_multiplier: float = 1.0, weight: float = 1.0):
        """Add a foliage species to this subchannel.

        Args:
            species_name: Name of species from global SpeciesLibrary
            density_multiplier: Layer-specific density modifier (0-30.0)
            weight: Distribution weight (0-1.0)

        Returns:
            The created SpeciesAssignment

        Raises:
            ValueError: If species already assigned to this subchannel
        """
        # Import here to avoid circular dependency
        from .species import SpeciesAssignment

        # Check if species already assigned
        for assignment in self.species_assignments:
            if assignment.species_name == species_name:
                raise ValueError(f"Species '{species_name}' already assigned to subchannel '{self.name}'")

        assignment = SpeciesAssignment(
            species_name=species_name,
            density_multiplier=density_multiplier,
            weight=weight
        )
        self.species_assignments.append(assignment)
        return assignment

    def remove_species(self, species_name: str):
        """Remove a foliage species from this subchannel.

        Args:
            species_name: Name of species to remove

        Raises:
            ValueError: If species not found
        """
        for i, assignment in enumerate(self.species_assignments):
            if assignment.species_name == species_name:
                self.species_assignments.pop(i)
                return

        raise ValueError(f"Species '{species_name}' not assigned to subchannel '{self.name}'")

    def get_species_names(self) -> List[str]:
        """Get list of assigned species names."""
        return [assignment.species_name for assignment in self.species_assignments]

    def apply_species_group(self, group):
        """Apply a species group to this subchannel.

        This replaces all existing species assignments with the group's assignments.

        Args:
            group: SpeciesGroup to apply (from species_group module)
        """
        # Import here to avoid circular dependency
        from .species import SpeciesAssignment

        # Clear existing assignments
        self.species_assignments.clear()

        # Copy all assignments from group
        for assignment in group.species_assignments:
            new_assignment = SpeciesAssignment(
                species_name=assignment.species_name,
                density_multiplier=assignment.density_multiplier,
                weight=assignment.weight
            )
            self.species_assignments.append(new_assignment)

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "name": self.name,
            "color": list(self.color),
            "species_assignments": [assignment.to_dict() for assignment in self.species_assignments],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Subchannel":
        """Deserialize from dictionary."""
        # Import here to avoid circular dependency
        from .species import SpeciesAssignment

        # Deserialize species assignments
        species_data = data.get("species_assignments", [])
        species_assignments = [SpeciesAssignment.from_dict(sa) for sa in species_data]

        return cls(
            name=data.get("name", "Subchannel"),
            color=tuple(data.get("color", [255, 0, 0])),
            species_assignments=species_assignments,
        )


@dataclass
class IntensityLayer:
    """Unified intensity field layer with two-stage system.

    Two-Stage Pipeline:
    1. Alpha Field: Cookie-cutter mask (binarized, controls visibility)
    2. Subchannel Field: Species selection (thresholded into R/G/B)

    Supports:
    - Alpha source with noise (cookie-cutter for visibility)
    - Subchannel source with noise (species selection within alpha)
    - Cookie-cut compositing by superior layers (higher priority cuts lower)
    - Subchannel partitioning (0-3 subchannels)

    Attributes:
        id: Unique identifier
        name: Display name
        priority: Compositing order (higher = cuts through lower)
        alpha_source: Intensity source for alpha mask (cookie-cutter)
        alpha_noise_layers: Noise layers for alpha field
        source: Intensity source for subchannel selection
        noise_layers: Noise layers for subchannel field
        blur_amount: Gaussian blur for subchannels only (pixels)
        enabled: Whether layer is active
        subchannels: List of 0-3 subchannel definitions
        subchannel_thresholds: Threshold values for splitting (e.g., [0.3, 0.7])
    """

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = "Layer"
    priority: int = 0
    alpha_source: IntensityFieldSource = field(default_factory=IntensityFieldSource)
    alpha_noise_layers: List[NoiseLayer] = field(default_factory=list)
    source: IntensityFieldSource = field(default_factory=IntensityFieldSource)
    noise_layers: List[NoiseLayer] = field(default_factory=list)
    blur_amount: float = 1.0
    enabled: bool = True
    subchannels: List[Subchannel] = field(default_factory=list)
    subchannel_thresholds: List[float] = field(default_factory=list)

    def __post_init__(self):
        """Validate layer settings."""
        if self.blur_amount < 0.0:
            raise ValueError(f"blur_amount must be >= 0.0, got {self.blur_amount}")
        if len(self.subchannels) > 3:
            raise ValueError(f"Maximum 3 subchannels allowed, got {len(self.subchannels)}")
        if len(self.subchannel_thresholds) > 2:
            raise ValueError(f"Maximum 2 thresholds allowed (for 3 subchannels), got {len(self.subchannel_thresholds)}")

        # Validate thresholds are sorted and in range
        for i, thresh in enumerate(self.subchannel_thresholds):
            if not 0.0 <= thresh <= 1.0:
                raise ValueError(f"Threshold must be 0.0-1.0, got {thresh}")
            if i > 0 and thresh <= self.subchannel_thresholds[i - 1]:
                raise ValueError(f"Thresholds must be sorted, got {self.subchannel_thresholds}")

    def add_alpha_noise_layer(self, frequency: float = 100.0, strength: float = 0.5, seed_offset: int = None) -> NoiseLayer:
        """Add a noise layer to the alpha field.

        Args:
            frequency: Pixel wavelength of noise
            strength: Intensity (0.0-10.0)
            seed_offset: Seed offset (randomly generated if None)

        Returns:
            The created NoiseLayer
        """
        if seed_offset is None:
            import random
            seed_offset = random.randint(0, 9999)

        layer = NoiseLayer(frequency=frequency, strength=strength, seed_offset=seed_offset)
        self.alpha_noise_layers.append(layer)
        return layer

    def remove_alpha_noise_layer(self, index: int):
        """Remove an alpha noise layer by index."""
        if 0 <= index < len(self.alpha_noise_layers):
            self.alpha_noise_layers.pop(index)

    def add_noise_layer(self, frequency: float = 100.0, strength: float = 0.5, seed_offset: int = None) -> NoiseLayer:
        """Add a noise layer to the subchannel field.

        Args:
            frequency: Pixel wavelength of noise
            strength: Intensity (0.0-10.0)
            seed_offset: Seed offset (randomly generated if None)

        Returns:
            The created NoiseLayer
        """
        if seed_offset is None:
            import random
            seed_offset = random.randint(0, 9999)

        layer = NoiseLayer(frequency=frequency, strength=strength, seed_offset=seed_offset)
        self.noise_layers.append(layer)
        return layer

    def remove_noise_layer(self, index: int):
        """Remove a subchannel noise layer by index."""
        if 0 <= index < len(self.noise_layers):
            self.noise_layers.pop(index)

    def add_subchannel(self, name: str, color: Tuple[int, int, int] = (255, 0, 0)) -> Subchannel:
        """Add a subchannel to this layer.

        Args:
            name: Subchannel name
            color: Visualization color (RGB tuple)

        Returns:
            The created Subchannel

        Raises:
            ValueError: If already have 3 subchannels
        """
        if len(self.subchannels) >= 3:
            raise ValueError("Cannot add more than 3 subchannels")

        subchannel = Subchannel(name=name, color=color)
        self.subchannels.append(subchannel)
        return subchannel

    def remove_subchannel(self, index: int):
        """Remove a subchannel by index."""
        if 0 <= index < len(self.subchannels):
            self.subchannels.pop(index)

    def set_subchannel_thresholds(self, thresholds: List[float]):
        """Set subchannel split thresholds.

        Args:
            thresholds: List of 0-2 threshold values (0.0-1.0)

        Raises:
            ValueError: If invalid thresholds
        """
        if len(thresholds) > 2:
            raise ValueError(f"Maximum 2 thresholds allowed, got {len(thresholds)}")

        # Validate sorted and in range
        for i, thresh in enumerate(thresholds):
            if not 0.0 <= thresh <= 1.0:
                raise ValueError(f"Threshold must be 0.0-1.0, got {thresh}")
            if i > 0 and thresh <= thresholds[i - 1]:
                raise ValueError(f"Thresholds must be sorted, got {thresholds}")

        self.subchannel_thresholds = thresholds.copy()

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "priority": self.priority,
            "alpha_source": self.alpha_source.to_dict(),
            "alpha_noise_layers": [layer.to_dict() for layer in self.alpha_noise_layers],
            "source": self.source.to_dict(),
            "noise_layers": [layer.to_dict() for layer in self.noise_layers],
            "blur_amount": self.blur_amount,
            "enabled": self.enabled,
            "subchannels": [sc.to_dict() for sc in self.subchannels],
            "subchannel_thresholds": self.subchannel_thresholds.copy(),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "IntensityLayer":
        """Deserialize from dictionary."""
        # Deserialize alpha source (with backward compatibility)
        alpha_source_data = data.get("alpha_source")
        if alpha_source_data:
            alpha_source = IntensityFieldSource.from_dict(alpha_source_data)
        else:
            # Backward compatibility: default to altitude source
            alpha_source = IntensityFieldSource()

        # Deserialize alpha noise layers
        alpha_noise_layers_data = data.get("alpha_noise_layers", [])
        alpha_noise_layers = [NoiseLayer.from_dict(layer) for layer in alpha_noise_layers_data]

        # Deserialize subchannel source
        source = IntensityFieldSource.from_dict(data.get("source", {}))

        # Deserialize subchannel noise layers
        noise_layers_data = data.get("noise_layers", [])
        noise_layers = [NoiseLayer.from_dict(layer) for layer in noise_layers_data]

        # Deserialize subchannels
        subchannels_data = data.get("subchannels", [])
        subchannels = [Subchannel.from_dict(sc) for sc in subchannels_data]

        return cls(
            id=data.get("id", str(uuid.uuid4())),
            name=data.get("name", "Layer"),
            priority=data.get("priority", 0),
            alpha_source=alpha_source,
            alpha_noise_layers=alpha_noise_layers,
            source=source,
            noise_layers=noise_layers,
            blur_amount=data.get("blur_amount", 1.0),
            enabled=data.get("enabled", True),
            subchannels=subchannels,
            subchannel_thresholds=data.get("subchannel_thresholds", []),
        )
