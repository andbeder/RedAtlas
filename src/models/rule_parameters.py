"""Rule parameters for mask generation."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional


class FalloffCurve(Enum):
    """Types of falloff curves for mask generation."""

    LINEAR = "linear"
    SMOOTHSTEP = "smoothstep"
    GAUSSIAN = "gaussian"


@dataclass
class SubLayer:
    """Sub-layer within an overall mask layer (exported as RGB channel).

    Sub-layers partition the overall layer based on environmental influence strengths.
    Up to 3 sub-layers per overall layer (R, G, B channels).

    Uses INFLUENCE STRENGTH model (Option B):
    - Each sub-layer has strength values (0.0-1.0) for hydrology, slope, noise
    - Higher strength = stronger preference for that environmental condition
    - Partitioning: Pixel assigned to sub-layer with highest combined score
    - Noise acts as modulation AFTER environmental assignment

    NEW (Phase 2.2): Species Assignment Support
    - Each sub-layer can have multiple foliage species assigned
    - Species are referenced from global SpeciesLibrary by name
    - Each assignment has density_multiplier and weight for distribution

    Attributes:
        name: Sub-layer name (e.g., "Lush Plants", "Wet Flowers", "Dry Flowers")
        hydrology_strength: Preference strength for water proximity (0-1, 0=disabled)
        slope_strength: Preference strength for slope (0-1, 0=disabled)
        noise_modulation: Noise modulation strength (0-1, applied after assignment)
        species_assignments: List of foliage species assigned to this sub-layer
        enabled: Whether this sub-layer is active
    """

    name: str = "SubLayer"
    hydrology_strength: float = 0.0  # 0.0 = disabled, 1.0 = maximum preference
    slope_strength: float = 0.0
    noise_modulation: float = 0.0  # Applied as variation after partitioning
    species_assignments: List = field(default_factory=list)  # List[SpeciesAssignment]
    enabled: bool = True

    def __post_init__(self):
        """Validate settings."""
        if not 0.0 <= self.hydrology_strength <= 1.0:
            raise ValueError(f"hydrology_strength must be 0-1, got {self.hydrology_strength}")
        if not 0.0 <= self.slope_strength <= 1.0:
            raise ValueError(f"slope_strength must be 0-1, got {self.slope_strength}")
        if not 0.0 <= self.noise_modulation <= 1.0:
            raise ValueError(f"noise_modulation must be 0-1, got {self.noise_modulation}")

    def add_species(self, species_name: str, density_multiplier: float = 1.0, weight: float = 1.0):
        """Add a foliage species to this sub-layer.

        Args:
            species_name: Name of species from global SpeciesLibrary
            density_multiplier: Layer-specific density modifier (0-30.0)
            weight: Distribution weight (0-1.0)

        Returns:
            The created SpeciesAssignment

        Raises:
            ValueError: If species already assigned to this sub-layer
        """
        # Import here to avoid circular dependency
        from .species import SpeciesAssignment

        # Check if species already assigned
        for assignment in self.species_assignments:
            if assignment.species_name == species_name:
                raise ValueError(f"Species '{species_name}' already assigned to sub-layer '{self.name}'")

        assignment = SpeciesAssignment(
            species_name=species_name,
            density_multiplier=density_multiplier,
            weight=weight
        )
        self.species_assignments.append(assignment)
        return assignment

    def remove_species(self, species_name: str):
        """Remove a foliage species from this sub-layer.

        Args:
            species_name: Name of species to remove

        Raises:
            ValueError: If species not found
        """
        for i, assignment in enumerate(self.species_assignments):
            if assignment.species_name == species_name:
                self.species_assignments.pop(i)
                return

        raise ValueError(f"Species '{species_name}' not assigned to sub-layer '{self.name}'")

    def get_species_names(self) -> List[str]:
        """Get list of assigned species names.

        Returns:
            List of species names
        """
        return [assignment.species_name for assignment in self.species_assignments]

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "name": self.name,
            "hydrology_strength": self.hydrology_strength,
            "slope_strength": self.slope_strength,
            "noise_modulation": self.noise_modulation,
            "species_assignments": [assignment.to_dict() for assignment in self.species_assignments],
            "enabled": self.enabled,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "SubLayer":
        """Deserialize from dictionary."""
        # Import here to avoid circular dependency
        from .species import SpeciesAssignment

        # Deserialize species assignments
        species_data = data.get("species_assignments", [])
        species_assignments = [SpeciesAssignment.from_dict(sa) for sa in species_data]

        return cls(
            name=data.get("name", "SubLayer"),
            hydrology_strength=data.get("hydrology_strength", 0.0),
            slope_strength=data.get("slope_strength", 0.0),
            noise_modulation=data.get("noise_modulation", 0.0),
            species_assignments=species_assignments,
            enabled=data.get("enabled", True),
        )


@dataclass
class NoiseLayer:
    """Single Perlin noise layer configuration.

    Attributes:
        frequency: Noise frequency in pixels (wavelength of noise pattern)
        strength: Intensity of this noise layer (0.0-10.0, can exceed 1.0 for strong modulation)
        seed_offset: Offset added to base seed for variation between layers
    """

    frequency: float = 100.0
    strength: float = 0.5
    seed_offset: int = 0

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "frequency": self.frequency,
            "strength": self.strength,
            "seed_offset": self.seed_offset,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "NoiseLayer":
        """Deserialize from dictionary."""
        return cls(
            frequency=data.get("frequency", 100.0),
            strength=data.get("strength", 0.5),
            seed_offset=data.get("seed_offset", 0),
        )


@dataclass
class MaskSettings:
    """Settings for individual mask generation.

    Attributes:
        enabled: Whether this mask should be generated
        invert: Whether to invert the mask values
        strength: Multiplier for mask values (0.0-1.0)
        noise_layers: List of Perlin noise layers to apply (empty = no noise)
        blur_amount: Gaussian blur radius in pixels (default 1.0)

        # Legacy single-noise fields (kept for backward compatibility, deprecated)
        noise_enabled: Whether to apply Perlin noise modulation (deprecated)
        noise_frequency: Perlin noise frequency in pixels (deprecated)
        noise_scale: Intensity of noise modulation (deprecated)
    """

    enabled: bool = True
    invert: bool = False
    strength: float = 1.0
    noise_layers: List[NoiseLayer] = field(default_factory=list)
    blur_amount: float = 1.0

    # Legacy fields (deprecated but kept for backward compatibility)
    noise_enabled: bool = False
    noise_frequency: float = 100.0
    noise_scale: float = 0.0

    def __post_init__(self):
        """Validate settings and handle legacy noise migration."""
        if not 0.0 <= self.strength <= 1.0:
            raise ValueError(f"Strength must be between 0.0 and 1.0, got {self.strength}")

        if self.blur_amount < 0.0:
            raise ValueError(f"Blur amount must be >= 0.0, got {self.blur_amount}")

        # Migrate legacy single-noise settings to noise_layers if enabled
        if self.noise_enabled and self.noise_scale > 0 and not self.noise_layers:
            self.noise_layers.append(
                NoiseLayer(
                    frequency=self.noise_frequency,
                    strength=self.noise_scale,
                    seed_offset=0
                )
            )

    def add_noise_layer(self, frequency: float = 100.0, strength: float = 0.5, seed_offset: int = None) -> NoiseLayer:
        """Add a new noise layer.

        Args:
            frequency: Pixel wavelength of noise
            strength: Intensity (0.0-10.0)
            seed_offset: Seed offset (randomly generated if None)

        Returns:
            The created NoiseLayer
        """
        if seed_offset is None:
            # Randomly generate seed offset for variation
            import random
            seed_offset = random.randint(0, 9999)

        layer = NoiseLayer(frequency=frequency, strength=strength, seed_offset=seed_offset)
        self.noise_layers.append(layer)
        return layer

    def remove_noise_layer(self, index: int):
        """Remove a noise layer by index."""
        if 0 <= index < len(self.noise_layers):
            self.noise_layers.pop(index)

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "enabled": self.enabled,
            "invert": self.invert,
            "strength": self.strength,
            "noise_layers": [layer.to_dict() for layer in self.noise_layers],
            "blur_amount": self.blur_amount,
            # Keep legacy fields for backward compatibility
            "noise_enabled": self.noise_enabled,
            "noise_frequency": self.noise_frequency,
            "noise_scale": self.noise_scale,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "MaskSettings":
        """Deserialize from dictionary."""
        # Deserialize noise layers
        noise_layers_data = data.get("noise_layers", [])
        noise_layers = [NoiseLayer.from_dict(layer) for layer in noise_layers_data]

        return cls(
            enabled=data.get("enabled", True),
            invert=data.get("invert", False),
            strength=data.get("strength", 1.0),
            noise_layers=noise_layers,
            blur_amount=data.get("blur_amount", 1.0),
            # Legacy fields
            noise_enabled=data.get("noise_enabled", False),
            noise_frequency=data.get("noise_frequency", 100.0),
            noise_scale=data.get("noise_scale", 0.0),
        )


@dataclass
class MaskLayer:
    """Represents a single overall mask layer with optional sub-layers.

    NEW ARCHITECTURE (Phase 2):
    - Overall layer defined by Phase 1 distance band (band_start_px, band_end_px)
    - Can contain up to 3 sub-layers that partition the overall mask into RGB channels
    - Each sub-layer has environmental influence strengths (hydrology, slope, noise)
    - Export: RGB PNG where R/G/B = sub-layers 0/1/2

    Attributes:
        name: Display name for the overall layer (e.g., "Flowers")
        band_start_px: Start distance for this band in pixels
        band_end_px: End distance for this band in pixels
        priority: Layer priority (higher = rendered on top, 0 = lowest)
        settings: Mask generation settings (applied to overall layer)
        sub_layers: List of up to 3 sub-layers (R, G, B channels)
    """

    name: str
    band_start_px: float
    band_end_px: float
    priority: int = 0
    settings: MaskSettings = None
    sub_layers: List['SubLayer'] = field(default_factory=list)  # Up to 3 sub-layers

    def __post_init__(self):
        """Initialize default settings if not provided."""
        if self.settings is None:
            self.settings = MaskSettings()

        # Validate sub-layer count
        if len(self.sub_layers) > 3:
            raise ValueError(f"Maximum 3 sub-layers allowed, got {len(self.sub_layers)}")

    def add_sub_layer(self, name: str, hydrology_strength: float = 0.0,
                      slope_strength: float = 0.0, noise_modulation: float = 0.0) -> 'SubLayer':
        """Add a sub-layer to this overall layer.

        Args:
            name: Sub-layer name
            hydrology_strength: Hydrology influence strength (0-1)
            slope_strength: Slope influence strength (0-1)
            noise_modulation: Noise modulation strength (0-1)

        Returns:
            The created SubLayer

        Raises:
            ValueError: If already have 3 sub-layers
        """
        if len(self.sub_layers) >= 3:
            raise ValueError("Cannot add more than 3 sub-layers")

        sub_layer = SubLayer(
            name=name,
            hydrology_strength=hydrology_strength,
            slope_strength=slope_strength,
            noise_modulation=noise_modulation
        )
        self.sub_layers.append(sub_layer)
        return sub_layer

    def remove_sub_layer(self, index: int):
        """Remove a sub-layer by index."""
        if 0 <= index < len(self.sub_layers):
            self.sub_layers.pop(index)

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "name": self.name,
            "band_start_px": self.band_start_px,
            "band_end_px": self.band_end_px,
            "priority": self.priority,
            "settings": self.settings.to_dict(),
            "sub_layers": [sl.to_dict() for sl in self.sub_layers],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "MaskLayer":
        """Deserialize from dictionary."""
        # Deserialize sub-layers
        sub_layers_data = data.get("sub_layers", [])
        sub_layers = [SubLayer.from_dict(sl) for sl in sub_layers_data]

        return cls(
            name=data.get("name", "Unnamed"),
            band_start_px=data.get("band_start_px", 0.0),
            band_end_px=data.get("band_end_px", 100.0),
            priority=data.get("priority", 0),
            settings=MaskSettings.from_dict(data.get("settings", {})),
            sub_layers=sub_layers,
        )


@dataclass
class RuleParameters:
    """Global rule parameters for mask generation.

    Attributes:
        path_width_px: Width of the path/dirt mask in pixels
        falloff_curve: Type of falloff curve to use
        path_mask: Settings for path/dirt mask (always present)
        custom_masks: Dictionary of custom mask layers by name
    """

    # Global parameters (in pixels)
    path_width_px: float = 8.0
    falloff_curve: FalloffCurve = FalloffCurve.SMOOTHSTEP

    # Path mask (always present, hard-coded)
    path_mask: MaskSettings = None

    # Dynamic custom masks (user-created)
    custom_masks: Dict[str, MaskLayer] = None

    def __post_init__(self):
        """Initialize default mask settings if not provided."""
        if self.path_mask is None:
            self.path_mask = MaskSettings()
        if self.custom_masks is None:
            self.custom_masks = {}

    def add_mask_layer(self, name: str, band_start_px: float, band_end_px: float) -> MaskLayer:
        """Add a new custom mask layer.

        Args:
            name: Name for the mask layer
            band_start_px: Start distance for the band
            band_end_px: End distance for the band

        Returns:
            The created MaskLayer
        """
        if name in self.custom_masks:
            raise ValueError(f"Mask layer '{name}' already exists")

        # Assign priority: new layers get higher priority than existing ones
        # (they render on top)
        max_priority = max([layer.priority for layer in self.custom_masks.values()], default=-1)
        priority = max_priority + 1

        layer = MaskLayer(
            name=name,
            band_start_px=band_start_px,
            band_end_px=band_end_px,
            priority=priority
        )
        self.custom_masks[name] = layer
        return layer

    def remove_mask_layer(self, name: str):
        """Remove a custom mask layer.

        Args:
            name: Name of the mask layer to remove
        """
        if name not in self.custom_masks:
            raise ValueError(f"Mask layer '{name}' does not exist")
        del self.custom_masks[name]

    def get_mask_layer(self, name: str) -> MaskLayer:
        """Get a custom mask layer by name.

        Args:
            name: Name of the mask layer

        Returns:
            The MaskLayer instance
        """
        if name not in self.custom_masks:
            raise ValueError(f"Mask layer '{name}' does not exist")
        return self.custom_masks[name]

    def set_layer_priority(self, name: str, new_priority: int):
        """Set the priority of a custom mask layer.

        Args:
            name: Name of the mask layer
            new_priority: New priority value (higher = higher priority)
        """
        if name not in self.custom_masks:
            raise ValueError(f"Mask layer '{name}' does not exist")
        self.custom_masks[name].priority = new_priority

    def get_sorted_layers(self) -> list:
        """Get custom mask layers sorted by priority (lowest to highest).

        Returns:
            List of (name, MaskLayer) tuples sorted by priority
        """
        return sorted(self.custom_masks.items(), key=lambda x: x[1].priority)

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "path_width_px": self.path_width_px,
            "falloff_curve": self.falloff_curve.value,
            "path_mask": self.path_mask.to_dict(),
            "custom_masks": {name: layer.to_dict() for name, layer in self.custom_masks.items()},
        }

    @classmethod
    def from_dict(cls, data: dict) -> "RuleParameters":
        """Deserialize from dictionary.

        Args:
            data: Dictionary containing rule parameters

        Returns:
            RuleParameters instance
        """
        # Handle falloff curve enum
        falloff_str = data.get("falloff_curve", "smoothstep")
        falloff_curve = FalloffCurve(falloff_str)

        # Deserialize path mask settings
        path_mask = MaskSettings.from_dict(data.get("path_mask", {}))

        # Deserialize custom masks
        custom_masks_data = data.get("custom_masks", {})
        custom_masks = {name: MaskLayer.from_dict(layer_data) for name, layer_data in custom_masks_data.items()}

        return cls(
            path_width_px=data.get("path_width_px", 8.0),
            falloff_curve=falloff_curve,
            path_mask=path_mask,
            custom_masks=custom_masks,
        )

    @classmethod
    def get_defaults(cls) -> "RuleParameters":
        """Get default rule parameters.

        Returns:
            RuleParameters with default values
        """
        return cls()
