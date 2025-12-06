# Red Atlas Phase 2 Implementation Plan

## Overview

Phase 2 expands Red Atlas into a **biome-aware, environment-driven vegetation system** by adding height, slope, hydrology, global noise, biome zones, and a species library. This plan builds on the existing Phase 1 architecture (splines, distance fields, mask generation, per-mask noise).

**Key Architectural Decisions:**
- Environmental influences (height/slope/hydrology) applied **before compositing** (multiplicative per-layer)
- **Dual noise system**: Keep existing per-mask noise layers + add new global noise with blending modes
- Height values in **normalized 0-1 range** (matching heightmap normalization)
- Species library stored in **global JSON file** (shared across projects)
- Biome zones as **separate polygon geometry type** (distinct from path splines)
- Slope calculation via **OpenCV Sobel filter**
- Multi-species density uses **weighted distribution**

---

## Implementation Phases

### Phase 2.1: Core Environmental Influences (Data Model + Engine)

**Goal:** Add height, slope, and hydrology computation to the core engine without UI.

#### 2.1.1 Data Model Extensions

**Files to modify:**
- `src/models/rule_parameters.py`
- `src/models/project.py`

**Changes:**
1. **InfluenceSettings** class (new):
   ```python
   class InfluenceSettings:
       # Height influence
       min_height: float = 0.0  # 0-1 range
       max_height: float = 1.0
       height_falloff: FalloffCurve = FalloffCurve.SMOOTHSTEP
       height_enabled: bool = False

       # Slope influence
       min_slope: float = 0.0  # 0-90 degrees
       max_slope: float = 90.0
       slope_falloff: FalloffCurve = FalloffCurve.SMOOTHSTEP
       slope_enabled: bool = False

       # Hydrology influence
       min_water_distance: float = 0.0  # pixels
       max_water_distance: float = 1000.0
       water_falloff: FalloffCurve = FalloffCurve.SMOOTHSTEP
       hydrology_enabled: bool = False
   ```

2. **MaskLayer** extension:
   - Add `influence_settings: InfluenceSettings` field
   - Each custom mask layer can have independent environmental constraints

3. **Project** extension:
   - Add `hydrology_mask_path: Optional[str]` for imported water bodies/wetness
   - Add serialization/deserialization for new fields

#### 2.1.2 Core Engine: Slope Map Generator

**New file:** `src/core/slope_generator.py`

**Responsibilities:**
- Compute slope from heightmap using OpenCV Sobel filter
- Convert gradients to angle in degrees (0-90°)
- Cache slope map until heightmap changes

**Implementation:**
```python
class SlopeGenerator:
    def __init__(self):
        self._slope_cache = None
        self._heightmap_hash = None

    def generate_slope_map(self, heightmap: np.ndarray, world_scale: float = 1.0) -> np.ndarray:
        """
        Compute slope map from heightmap using Sobel filter.

        Args:
            heightmap: 2D float32 array (normalized 0-1)
            world_scale: Pixel-to-world ratio (currently unused, normalized heights)

        Returns:
            2D float32 array of slope angles in degrees (0-90)
        """
        # Check cache
        current_hash = hash(heightmap.tobytes())
        if self._heightmap_hash == current_hash and self._slope_cache is not None:
            return self._slope_cache

        # Compute gradients using Sobel
        grad_x = cv2.Sobel(heightmap, cv2.CV_64F, 1, 0, ksize=3)
        grad_y = cv2.Sobel(heightmap, cv2.CV_64F, 0, 1, ksize=3)

        # Magnitude of gradient
        gradient_magnitude = np.sqrt(grad_x**2 + grad_y**2)

        # Convert to slope angle (degrees)
        slope_radians = np.arctan(gradient_magnitude)
        slope_degrees = np.degrees(slope_radians)

        # Cache result
        self._slope_cache = slope_degrees.astype(np.float32)
        self._heightmap_hash = current_hash

        return self._slope_cache
```

#### 2.1.3 Core Engine: Hydrology Processor

**New file:** `src/core/hydrology_processor.py`

**Responsibilities:**
- Load hydrology mask (water bodies, wetness)
- Compute distance-to-water field using OpenCV distance transform
- Support multiple hydrology sources (lakes, rivers, wetness accumulation)

**Implementation:**
```python
class HydrologyProcessor:
    def __init__(self):
        self._water_distance_cache = None
        self._hydrology_hash = None

    def load_hydrology_mask(self, path: str, heightmap_shape: Tuple[int, int]) -> np.ndarray:
        """
        Load hydrology mask and resize to match heightmap.

        Returns:
            Binary mask (1.0 = water, 0.0 = land)
        """
        img = Image.open(path).convert('L')
        img = img.resize((heightmap_shape[1], heightmap_shape[0]), Image.BILINEAR)
        mask = np.array(img, dtype=np.float32) / 255.0
        return mask

    def generate_water_distance_field(self, hydrology_mask: np.ndarray) -> np.ndarray:
        """
        Compute distance-to-water field.

        Args:
            hydrology_mask: Binary mask (1.0 = water, 0.0 = land)

        Returns:
            Float32 array of Euclidean distances to nearest water (in pixels)
        """
        # Check cache
        current_hash = hash(hydrology_mask.tobytes())
        if self._hydrology_hash == current_hash and self._water_distance_cache is not None:
            return self._water_distance_cache

        # Convert to binary (threshold at 0.5)
        binary_water = (hydrology_mask > 0.5).astype(np.uint8)

        # Invert for distance transform (0 = water, 1 = land)
        binary_land = 1 - binary_water

        # Compute distance field
        distance_field = cv2.distanceTransform(binary_land, cv2.DIST_L2, cv2.DIST_MASK_PRECISE)

        # Cache result
        self._water_distance_cache = distance_field.astype(np.float32)
        self._hydrology_hash = current_hash

        return self._water_distance_cache
```

#### 2.1.4 Core Engine: Influence Compositor

**New file:** `src/core/influence_compositor.py`

**Responsibilities:**
- Apply environmental influences to raw masks before final compositing
- Use falloff curves for smooth transitions
- Combine height/slope/hydrology multiplicatively

**Implementation:**
```python
class InfluenceCompositor:
    def __init__(self, falloff_module):
        self.falloff = falloff_module

    def apply_influences(
        self,
        raw_mask: np.ndarray,
        influence_settings: InfluenceSettings,
        heightmap: Optional[np.ndarray] = None,
        slope_map: Optional[np.ndarray] = None,
        water_distance: Optional[np.ndarray] = None
    ) -> np.ndarray:
        """
        Apply environmental influences to a raw mask before compositing.

        Returns:
            Modified mask (multiplicatively combined influences)
        """
        result = raw_mask.copy()

        # Height influence
        if influence_settings.height_enabled and heightmap is not None:
            height_mask = self._compute_height_influence(
                heightmap,
                influence_settings.min_height,
                influence_settings.max_height,
                influence_settings.height_falloff
            )
            result *= height_mask

        # Slope influence
        if influence_settings.slope_enabled and slope_map is not None:
            slope_mask = self._compute_slope_influence(
                slope_map,
                influence_settings.min_slope,
                influence_settings.max_slope,
                influence_settings.slope_falloff
            )
            result *= slope_mask

        # Hydrology influence
        if influence_settings.hydrology_enabled and water_distance is not None:
            hydro_mask = self._compute_hydrology_influence(
                water_distance,
                influence_settings.min_water_distance,
                influence_settings.max_water_distance,
                influence_settings.water_falloff
            )
            result *= hydro_mask

        return result

    def _compute_height_influence(
        self, heightmap: np.ndarray, min_h: float, max_h: float, curve: FalloffCurve
    ) -> np.ndarray:
        """
        Compute height influence mask (1.0 within range, falloff outside).
        """
        # Clamp to min/max with falloff
        mask = np.ones_like(heightmap)

        # Below min: fade to 0
        below_min = heightmap < min_h
        if np.any(below_min):
            # Use falloff curve (inverted)
            distance_below = min_h - heightmap[below_min]
            falloff_range = 0.1  # 10% of range for falloff
            normalized_dist = np.clip(distance_below / falloff_range, 0, 1)
            mask[below_min] = 1.0 - self.falloff.apply_curve(normalized_dist, curve)

        # Above max: fade to 0
        above_max = heightmap > max_h
        if np.any(above_max):
            distance_above = heightmap[above_max] - max_h
            falloff_range = 0.1
            normalized_dist = np.clip(distance_above / falloff_range, 0, 1)
            mask[above_max] = 1.0 - self.falloff.apply_curve(normalized_dist, curve)

        return mask

    def _compute_slope_influence(
        self, slope_map: np.ndarray, min_slope: float, max_slope: float, curve: FalloffCurve
    ) -> np.ndarray:
        """
        Compute slope influence mask (similar to height).
        """
        # Same logic as height but with slope degrees
        mask = np.ones_like(slope_map)

        below_min = slope_map < min_slope
        if np.any(below_min):
            distance_below = min_slope - slope_map[below_min]
            falloff_range = 5.0  # 5 degrees falloff
            normalized_dist = np.clip(distance_below / falloff_range, 0, 1)
            mask[below_min] = 1.0 - self.falloff.apply_curve(normalized_dist, curve)

        above_max = slope_map > max_slope
        if np.any(above_max):
            distance_above = slope_map[above_max] - max_slope
            falloff_range = 5.0
            normalized_dist = np.clip(distance_above / falloff_range, 0, 1)
            mask[above_max] = 1.0 - self.falloff.apply_curve(normalized_dist, curve)

        return mask

    def _compute_hydrology_influence(
        self, water_dist: np.ndarray, min_dist: float, max_dist: float, curve: FalloffCurve
    ) -> np.ndarray:
        """
        Compute hydrology influence based on distance to water.
        """
        # Within min_dist to max_dist: full strength
        # Outside: falloff to 0
        mask = np.ones_like(water_dist)

        too_close = water_dist < min_dist
        if np.any(too_close):
            distance_inside = min_dist - water_dist[too_close]
            falloff_range = 50.0  # 50px falloff
            normalized_dist = np.clip(distance_inside / falloff_range, 0, 1)
            mask[too_close] = 1.0 - self.falloff.apply_curve(normalized_dist, curve)

        too_far = water_dist > max_dist
        if np.any(too_far):
            distance_outside = water_dist[too_far] - max_dist
            falloff_range = 100.0  # 100px falloff
            normalized_dist = np.clip(distance_outside / falloff_range, 0, 1)
            mask[too_far] = 1.0 - self.falloff.apply_curve(normalized_dist, curve)

        return mask
```

#### 2.1.5 Modify MaskGenerator Integration

**File to modify:** `src/core/mask_generator.py`

**Changes:**
1. Add dependency injection for new processors:
   ```python
   def __init__(self):
       self.slope_generator = SlopeGenerator()
       self.hydrology_processor = HydrologyProcessor()
       self.influence_compositor = InfluenceCompositor(falloff_curves)
   ```

2. Modify `generate_all_masks()` to:
   - Generate slope map from heightmap
   - Load/generate hydrology distance field (if hydrology mask provided)
   - Apply influences to each layer's raw mask BEFORE noise application
   - Existing noise → invert → strength → clip → binarize → composite flow remains

3. Update processing order:
   ```
   OLD: raw_mask → noise → invert → strength → clip → binarize → composite → blur
   NEW: raw_mask → influences → noise → invert → strength → clip → binarize → composite → blur
   ```

**Testing:** Add unit tests in `test_phase2.py` for slope generation, hydrology distance fields, and influence application.

---

### Phase 2.2: Global Noise System

**Goal:** Add global Perlin/fBM noise with per-layer blending modes, separate from existing per-mask noise.

#### 2.2.1 Data Model: Global Noise Settings

**File to modify:** `src/models/rule_parameters.py`

**Changes:**
1. **GlobalNoiseSettings** class (new):
   ```python
   class NoiseBlendMode(Enum):
       MULTIPLY = "multiply"
       ADD = "add"
       SUBTRACT = "subtract"
       MAX = "max"
       MIN = "min"

   class GlobalNoiseSettings:
       enabled: bool = False
       seed: int = 12345
       frequency: float = 100.0  # Base frequency (px)
       octaves: int = 4  # fBM octaves
       lacunarity: float = 2.0  # Frequency multiplier per octave
       persistence: float = 0.5  # Amplitude decay per octave
       gain: float = 1.0  # Overall amplitude multiplier
       contrast: float = 1.0  # Contrast adjustment (1.0 = neutral)
   ```

2. **MaskSettings** extension:
   - Add `global_noise_blend_mode: NoiseBlendMode = NoiseBlendMode.MULTIPLY`
   - Add `global_noise_strength: float = 0.5` (0-1 range)

#### 2.2.2 Core Engine: fBM Noise Generator

**File to modify:** `src/core/noise_generator.py`

**Changes:**
1. Add fBM (Fractional Brownian Motion) noise generation:
   ```python
   def generate_fbm_noise(
       self,
       shape: Tuple[int, int],
       frequency: float,
       octaves: int,
       lacunarity: float,
       persistence: float,
       seed: int
   ) -> np.ndarray:
       """
       Generate fBM Perlin noise with multiple octaves.

       Returns:
           Float32 array centered at 0 (range approximately -1 to 1)
       """
       result = np.zeros(shape, dtype=np.float32)
       amplitude = 1.0
       freq = frequency

       for i in range(octaves):
           octave_seed = seed + i * 1000
           noise = self.generate_perlin_noise(shape, freq, octave_seed)
           result += noise * amplitude

           freq *= lacunarity
           amplitude *= persistence

       # Normalize to approximately -1 to 1 range
       # (Perlin noise sum with persistence=0.5 converges to ~2.0 max)
       max_amplitude = (1.0 - persistence**octaves) / (1.0 - persistence)
       result /= max_amplitude

       return result
   ```

2. Add noise blending function:
   ```python
   def blend_noise(
       self,
       base_mask: np.ndarray,
       noise: np.ndarray,
       blend_mode: NoiseBlendMode,
       strength: float
   ) -> np.ndarray:
       """
       Blend global noise into mask using specified mode.
       """
       # Scale noise by strength
       scaled_noise = noise * strength

       if blend_mode == NoiseBlendMode.MULTIPLY:
           # Shift noise to 0-1 range for multiplication
           noise_01 = (scaled_noise + 1.0) / 2.0
           return base_mask * noise_01
       elif blend_mode == NoiseBlendMode.ADD:
           return base_mask + scaled_noise
       elif blend_mode == NoiseBlendMode.SUBTRACT:
           return base_mask - scaled_noise
       elif blend_mode == NoiseBlendMode.MAX:
           noise_01 = (scaled_noise + 1.0) / 2.0
           return np.maximum(base_mask, noise_01)
       elif blend_mode == NoiseBlendMode.MIN:
           noise_01 = (scaled_noise + 1.0) / 2.0
           return np.minimum(base_mask, noise_01)
       else:
           return base_mask
   ```

#### 2.2.3 Modify MaskGenerator Integration

**File to modify:** `src/core/mask_generator.py`

**Changes:**
1. Generate global noise once per mask generation cycle
2. Apply global noise AFTER per-mask noise layers but BEFORE clipping
3. Update processing order:
   ```
   raw_mask → influences → per-mask noise layers → global noise → invert → strength → clip → binarize → composite → blur
   ```

**Testing:** Add tests for fBM noise generation, blend modes, and interaction with per-mask noise.

---

### Phase 2.3: Species Library System

**Goal:** Create global species library with JSON storage and in-tool editor.

#### 2.3.1 Data Model: Species Definitions

**New file:** `src/models/species.py`

**Implementation:**
```python
from dataclasses import dataclass, field
from typing import List, Dict, Optional
import json

@dataclass
class FoliageSpecies:
    """
    Defines a foliage species with UE mesh assets and spawning parameters.
    """
    # Identification
    name: str  # Unique identifier (e.g., "oak_tree", "wildflower_mix")
    display_name: str  # Human-readable name
    description: str = ""

    # UE Asset References
    mesh_assets: List[str] = field(default_factory=list)  # UE asset paths

    # Spawning Parameters
    base_density: float = 0.5  # Instances per 100 sq meters (0-2.0)
    density_std_dev: float = 0.1  # Gaussian variation (0-1.0)

    # Spatial Distribution
    minimum_distance: float = 200.0  # cm, Poisson disk sampling

    # Transform Randomization
    scale_min: float = 0.8
    scale_max: float = 1.2
    rotation_min: float = 0.0  # degrees
    rotation_max: float = 360.0
    surface_alignment: float = 0.1  # 0=upright, 1=follow terrain

    # Rendering
    cast_shadows: bool = True
    cull_distance: float = 0.0  # 0 = no culling

    def to_dict(self) -> Dict:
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
            "cull_distance": self.cull_distance
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'FoliageSpecies':
        return cls(**data)


@dataclass
class SpeciesAssignment:
    """
    Assigns a species to a mask layer with layer-specific overrides.
    """
    species_name: str  # Reference to FoliageSpecies.name
    density_multiplier: float = 1.0  # Layer-specific density modifier
    weight: float = 1.0  # Probability weight for multi-species layers

    # Optional per-species influence overrides
    height_override: Optional[InfluenceSettings] = None
    slope_override: Optional[InfluenceSettings] = None
    hydrology_override: Optional[InfluenceSettings] = None

    def to_dict(self) -> Dict:
        result = {
            "species_name": self.species_name,
            "density_multiplier": self.density_multiplier,
            "weight": self.weight
        }
        if self.height_override:
            result["height_override"] = self.height_override.to_dict()
        if self.slope_override:
            result["slope_override"] = self.slope_override.to_dict()
        if self.hydrology_override:
            result["hydrology_override"] = self.hydrology_override.to_dict()
        return result

    @classmethod
    def from_dict(cls, data: Dict) -> 'SpeciesAssignment':
        height_override = InfluenceSettings.from_dict(data["height_override"]) if "height_override" in data else None
        slope_override = InfluenceSettings.from_dict(data["slope_override"]) if "slope_override" in data else None
        hydrology_override = InfluenceSettings.from_dict(data["hydrology_override"]) if "hydrology_override" in data else None

        return cls(
            species_name=data["species_name"],
            density_multiplier=data.get("density_multiplier", 1.0),
            weight=data.get("weight", 1.0),
            height_override=height_override,
            slope_override=slope_override,
            hydrology_override=hydrology_override
        )


class SpeciesLibrary:
    """
    Global species library (singleton pattern).
    Stored in species_library.json in app config directory.
    """
    def __init__(self, library_path: str):
        self.library_path = library_path
        self.species: Dict[str, FoliageSpecies] = {}
        self.load()

    def load(self):
        """Load species from JSON file."""
        if not os.path.exists(self.library_path):
            self._create_default_library()
            return

        with open(self.library_path, 'r') as f:
            data = json.load(f)
            self.species = {
                name: FoliageSpecies.from_dict(spec_data)
                for name, spec_data in data.items()
            }

    def save(self):
        """Save species to JSON file."""
        data = {
            name: species.to_dict()
            for name, species in self.species.items()
        }
        with open(self.library_path, 'w') as f:
            json.dump(data, f, indent=2)

    def add_species(self, species: FoliageSpecies):
        """Add or update a species."""
        self.species[species.name] = species
        self.save()

    def remove_species(self, name: str):
        """Remove a species."""
        if name in self.species:
            del self.species[name]
            self.save()

    def get_species(self, name: str) -> Optional[FoliageSpecies]:
        """Get species by name."""
        return self.species.get(name)

    def list_species(self) -> List[FoliageSpecies]:
        """Get all species."""
        return list(self.species.values())

    def _create_default_library(self):
        """Create default species library with examples."""
        defaults = [
            FoliageSpecies(
                name="oak_tree",
                display_name="Oak Tree",
                description="Large deciduous tree",
                mesh_assets=[],
                base_density=0.05,
                minimum_distance=500.0,
                scale_min=0.9,
                scale_max=1.1
            ),
            FoliageSpecies(
                name="grass_short",
                display_name="Short Grass",
                description="Ground cover grass",
                mesh_assets=[],
                base_density=2.0,
                minimum_distance=50.0,
                scale_min=0.8,
                scale_max=1.2
            ),
            FoliageSpecies(
                name="wildflower",
                display_name="Wildflower Mix",
                description="Small flowering plants",
                mesh_assets=[],
                base_density=1.0,
                minimum_distance=80.0,
                scale_min=0.7,
                scale_max=1.3
            )
        ]

        for species in defaults:
            self.add_species(species)
```

#### 2.3.2 Modify MaskLayer to Support Species

**File to modify:** `src/models/rule_parameters.py`

**Changes:**
1. Add `species_assignments: List[SpeciesAssignment]` to MaskLayer
2. Update serialization to include species data

#### 2.3.3 Export Manager: Species Manifest

**File to modify:** `src/core/export_manager.py`

**Changes:**
1. Add method to export `foliage_manifest.json`:
   ```python
   def export_species_manifest(self, project: Project, output_dir: str):
       """
       Export species manifest for UE import.

       Manifest contains:
       - All species definitions used in the project
       - Layer-to-species mappings
       - Density calculations
       """
       manifest = {
           "version": "2.0",
           "species": {},
           "layer_assignments": {}
       }

       # Collect all unique species used in project
       used_species = set()
       for layer_name, layer in project.rules.custom_masks.items():
           for assignment in layer.species_assignments:
               used_species.add(assignment.species_name)

       # Get species definitions from global library
       species_lib = SpeciesLibrary(...)  # Inject via constructor
       for species_name in used_species:
           species = species_lib.get_species(species_name)
           if species:
               manifest["species"][species_name] = species.to_dict()

       # Export layer assignments
       for layer_name, layer in project.rules.custom_masks.items():
           manifest["layer_assignments"][layer_name] = [
               assignment.to_dict() for assignment in layer.species_assignments
           ]

       # Write manifest
       manifest_path = os.path.join(output_dir, "foliage_manifest.json")
       with open(manifest_path, 'w') as f:
           json.dump(manifest, f, indent=2)
   ```

**Testing:** Add tests for species library CRUD operations and manifest export.

---

### Phase 2.4: Biome Zones (Polygon System)

**Goal:** Add polygon geometry type for biome zones with per-zone rule modifiers.

#### 2.4.1 Data Model: Biome Zones

**New file:** `src/models/biome.py`

**Implementation:**
```python
from dataclasses import dataclass, field
from typing import List, Tuple, Dict, Optional
import uuid

@dataclass
class BiomeZone:
    """
    Polygon-based biome zone with layer modifiers.
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = "Biome Zone"

    # Geometry (closed polygon)
    points: List[Tuple[float, float]] = field(default_factory=list)

    # Layer modifiers (applied to all layers within zone)
    density_multipliers: Dict[str, float] = field(default_factory=dict)  # layer_name -> multiplier
    disabled_layers: List[str] = field(default_factory=list)  # layer names to disable

    # Global noise overrides for this zone
    noise_frequency_override: Optional[float] = None
    noise_strength_override: Optional[float] = None

    def contains_point(self, x: float, y: float) -> bool:
        """
        Check if point is inside polygon using ray casting algorithm.
        """
        if len(self.points) < 3:
            return False

        inside = False
        p1x, p1y = self.points[0]
        for i in range(1, len(self.points) + 1):
            p2x, p2y = self.points[i % len(self.points)]
            if y > min(p1y, p2y):
                if y <= max(p1y, p2y):
                    if x <= max(p1x, p2x):
                        if p1y != p2y:
                            xinters = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                        if p1x == p2x or x <= xinters:
                            inside = not inside
            p1x, p1y = p2x, p2y
        return inside

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "name": self.name,
            "points": self.points,
            "density_multipliers": self.density_multipliers,
            "disabled_layers": self.disabled_layers,
            "noise_frequency_override": self.noise_frequency_override,
            "noise_strength_override": self.noise_strength_override
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'BiomeZone':
        return cls(**data)


@dataclass
class BiomeManager:
    """
    Manages biome zones for a project.
    """
    zones: List[BiomeZone] = field(default_factory=list)

    def add_zone(self, zone: BiomeZone):
        self.zones.append(zone)

    def remove_zone(self, zone_id: str):
        self.zones = [z for z in self.zones if z.id != zone_id]

    def get_zone_at_point(self, x: float, y: float) -> Optional[BiomeZone]:
        """
        Get biome zone containing the point (highest priority if overlapping).
        Returns last added zone (painter's algorithm).
        """
        for zone in reversed(self.zones):
            if zone.contains_point(x, y):
                return zone
        return None

    def generate_biome_mask(self, shape: Tuple[int, int]) -> np.ndarray:
        """
        Generate a biome ID mask (integer array where each zone has unique ID).
        0 = no zone (default biome).
        """
        biome_mask = np.zeros(shape, dtype=np.int32)

        for zone_idx, zone in enumerate(self.zones, start=1):
            # Rasterize polygon
            if len(zone.points) < 3:
                continue

            # Convert points to integer pixel coordinates
            points_array = np.array(zone.points, dtype=np.int32)

            # Fill polygon using OpenCV
            cv2.fillPoly(biome_mask, [points_array], zone_idx)

        return biome_mask

    def to_dict(self) -> Dict:
        return {
            "zones": [zone.to_dict() for zone in self.zones]
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'BiomeManager':
        zones = [BiomeZone.from_dict(z) for z in data.get("zones", [])]
        return cls(zones=zones)
```

#### 2.4.2 Modify Project Model

**File to modify:** `src/models/project.py`

**Changes:**
1. Add `biome_manager: BiomeManager = BiomeManager()`
2. Update serialization to include biome data

#### 2.4.3 Core Engine: Biome-Aware Mask Generation

**File to modify:** `src/core/mask_generator.py`

**Changes:**
1. Generate biome mask at start of mask generation
2. Apply biome modifiers during mask composition:
   ```python
   def apply_biome_modifiers(
       self,
       mask: np.ndarray,
       layer_name: str,
       biome_mask: np.ndarray,
       biome_manager: BiomeManager
   ) -> np.ndarray:
       """
       Apply biome zone modifiers to a layer mask.
       """
       result = mask.copy()

       # For each biome zone
       for zone_idx, zone in enumerate(biome_manager.zones, start=1):
           # Get pixels in this zone
           in_zone = (biome_mask == zone_idx)

           # Apply density multiplier
           if layer_name in zone.density_multipliers:
               result[in_zone] *= zone.density_multipliers[layer_name]

           # Disable layer if specified
           if layer_name in zone.disabled_layers:
               result[in_zone] = 0.0

       return result
   ```

#### 2.4.4 Export Manager: Biome Manifest

**File to modify:** `src/core/export_manager.py`

**Changes:**
1. Export biome mask as `biome_mask.png` (8-bit indexed color)
2. Export `biomes.json` with zone definitions:
   ```python
   def export_biome_data(self, project: Project, output_dir: str):
       # Export biome mask raster
       biome_mask = project.biome_manager.generate_biome_mask(project.heightmap.shape)
       biome_img = Image.fromarray(biome_mask.astype(np.uint8), mode='L')
       biome_img.save(os.path.join(output_dir, "biome_mask.png"))

       # Export biome definitions JSON
       biome_data = project.biome_manager.to_dict()
       with open(os.path.join(output_dir, "biomes.json"), 'w') as f:
           json.dump(biome_data, f, indent=2)
   ```

**Testing:** Add tests for polygon containment, biome mask rasterization, and modifier application.

---

### Phase 2.5: UI Implementation (Environmental Influences)

**Goal:** Add UI panels for height, slope, hydrology, and global noise controls.

#### 2.5.1 Height/Slope Panel

**New file:** `src/gui/environmental_panel.py`

**Implementation:**
- QGroupBox for Height Influence:
  - Min/Max height sliders (0.0-1.0)
  - Falloff curve dropdown
  - Enable checkbox
- QGroupBox for Slope Influence:
  - Min/Max slope sliders (0-90 degrees)
  - Falloff curve dropdown
  - Enable checkbox
  - "Preview Slope Map" button → switches viewport to slope visualization

**Signals:**
- `height_settings_changed(InfluenceSettings)`
- `slope_settings_changed(InfluenceSettings)`

#### 2.5.2 Hydrology Panel

**New file:** `src/gui/hydrology_panel.py`

**Implementation:**
- "Import Hydrology Mask" button
- Display current hydrology mask path
- Min/Max water distance sliders (pixels)
- Falloff curve dropdown
- Enable checkbox
- "Preview Water Distance" button

**Signals:**
- `hydrology_mask_imported(str)`  # file path
- `hydrology_settings_changed(InfluenceSettings)`

#### 2.5.3 Global Noise Panel

**New file:** `src/gui/global_noise_panel.py`

**Implementation:**
- Enable checkbox
- Seed spinner (integer)
- Frequency slider (10-1000px)
- Octaves slider (1-8)
- Lacunarity slider (1.0-4.0)
- Persistence slider (0.0-1.0)
- Gain slider (0.0-2.0)
- Contrast slider (0.0-2.0)
- "Preview Global Noise" button

**Signals:**
- `global_noise_settings_changed(GlobalNoiseSettings)`

#### 2.5.4 Modify RuleParametersPanel

**File to modify:** `src/gui/rule_parameters_panel.py`

**Changes:**
1. Add per-mask global noise blending controls to each custom mask tab:
   - Blend mode dropdown (Multiply/Add/Subtract/Max/Min)
   - Strength slider (0.0-1.0)
2. Keep existing per-mask noise layer controls (dual noise system)

#### 2.5.5 Update MainWindow Layout

**File to modify:** `src/gui/main_window.py`

**Changes:**
1. Add new panels to left sidebar or create tabbed interface:
   - Environmental tab (height/slope/hydrology)
   - Global Noise tab
   - Biomes tab (Phase 2.6)
2. Wire signals to project model updates
3. Trigger mask regeneration on parameter changes

**Testing:** Manual UI testing for all new panels and controls.

---

### Phase 2.6: UI Implementation (Species & Biomes)

**Goal:** Add species editor and biome polygon drawing tools.

#### 2.6.1 Species Library Panel

**New file:** `src/gui/species_library_panel.py`

**Implementation:**
- QListWidget showing all species in library
- "Add Species" button → opens species editor dialog
- "Edit Species" button → opens editor with selected species
- "Remove Species" button
- "Import Species Library" / "Export Species Library" buttons

**Species Editor Dialog:**
- Name field (read-only after creation)
- Display name field
- Description text area
- Mesh assets list (add/remove UE asset paths)
- Parameter sliders for all FoliageSpecies fields
- OK/Cancel buttons

**Signals:**
- `species_added(FoliageSpecies)`
- `species_removed(str)`  # species name
- `species_updated(FoliageSpecies)`

#### 2.6.2 Species Assignment Panel (per Mask Tab)

**File to modify:** `src/gui/rule_parameters_panel.py`

**Changes:**
1. Add "Species" section to each custom mask tab:
   - QListWidget showing assigned species
   - "Add Species" button → dropdown of available species
   - "Remove Species" button
   - Per-species controls (when selected):
     - Density multiplier slider
     - Weight slider
     - "Override Influences" expander → per-species height/slope/hydrology overrides

**Signals:**
- `species_assigned(layer_name: str, assignment: SpeciesAssignment)`
- `species_removed_from_layer(layer_name: str, species_name: str)`

#### 2.6.3 Biome Zones Panel

**New file:** `src/gui/biome_panel.py`

**Implementation:**
- QListWidget showing all biome zones
- "New Biome Zone" button
- "Delete Biome Zone" button
- Per-zone controls (when selected):
  - Name field
  - Layer density multipliers (list of layer → multiplier)
  - Disabled layers checklist
  - Noise frequency/strength overrides

**Signals:**
- `biome_zone_added(BiomeZone)`
- `biome_zone_removed(str)`  # zone id
- `biome_zone_updated(BiomeZone)`

#### 2.6.4 Modify EnhancedMapViewport for Polygon Drawing

**File to modify:** `src/gui/enhanced_viewport.py`

**Changes:**
1. Add new tool mode: `ToolMode.DRAW_BIOME`
2. Polygon drawing behavior:
   - Click to add vertices
   - Double-click to close polygon
   - Automatic closure line drawn
   - Display existing biome zones with semi-transparent fill
3. Biome zone rendering:
   - Draw polygons with colored outlines
   - Fill with semi-transparent color (unique per zone)
   - Show zone names as labels

**Signals:**
- `biome_zone_created(List[Tuple[float, float]])`  # polygon points

#### 2.6.5 Modify SplineToolsPanel

**File to modify:** `src/gui/spline_tools_panel.py`

**Changes:**
1. Add "Draw Biome Zone" button alongside existing spline tools
2. Tool becomes exclusive with spline drawing

**Testing:** Manual UI testing for species editor, species assignment, and polygon drawing.

---

### Phase 2.7: Preview System Enhancements

**Goal:** Add new preview modes for environmental influences and biome data.

#### 2.7.1 New Preview Modes

**File to modify:** `src/gui/enhanced_viewport.py`

**Add preview modes:**
1. **Height Map**: Grayscale visualization of normalized heightmap
2. **Slope Map**: Gradient visualization (0° = flat/blue, 90° = steep/red)
3. **Water Distance Map**: Heatmap of distance to water
4. **Global Noise Map**: Grayscale visualization of fBM noise
5. **Biome Zones**: Color-coded biome mask overlay
6. **Layer Influence Heatmap**: Combined environmental influences per layer (height × slope × hydrology)
7. **Composite Biome Heatmap**: Final layer intensities with biome modifiers applied

#### 2.7.2 Modify RuleParametersPanel Preview Tab

**File to modify:** `src/gui/rule_parameters_panel.py`

**Changes:**
1. Add dropdown for new preview modes
2. Add "Show Influences" checkbox → toggles influence visualization overlay
3. Add histogram widget showing intensity distribution for current preview

#### 2.7.3 Viewport Rendering

**Implementation:**
- Use false-color gradients for slope/water distance (matplotlib colormaps)
- Add legend overlay showing color scale
- Support toggling between grayscale and false-color modes

**Testing:** Verify all preview modes render correctly with various project configurations.

---

### Phase 2.8: Export System Updates

**Goal:** Export complete v2 data bundle for UE import.

#### 2.8.1 Export Bundle Structure

**File to modify:** `src/core/export_manager.py`

**Export directory structure:**
```
<ProjectName>_Export/
├── masks/
│   ├── Path_Mask.png
│   ├── Flowers_Mask.png
│   ├── LongGrass_Mask.png
│   └── (custom masks...)
├── influences/
│   ├── height_map.png
│   ├── slope_map.png
│   └── water_distance.png
├── manifest/
│   ├── foliage_manifest.json
│   ├── biomes.json
│   └── rules.json
├── biome_mask.png
└── project_snapshot.json
```

#### 2.8.2 Rules Manifest

**New export:** `rules.json`

**Contents:**
- All RuleParameters (path width, falloff curves)
- Per-layer InfluenceSettings
- GlobalNoiseSettings
- Export metadata (timestamp, version, heightmap resolution)

**Implementation:**
```python
def export_rules_manifest(self, project: Project, output_dir: str):
    rules_data = {
        "version": "2.0",
        "path_width_px": project.rules.path_width_px,
        "falloff_curve": project.rules.falloff_curve.value,
        "global_noise": project.rules.global_noise.to_dict(),
        "layers": {}
    }

    for layer_name, layer in project.rules.custom_masks.items():
        rules_data["layers"][layer_name] = {
            "band_start_px": layer.band_start_px,
            "band_end_px": layer.band_end_px,
            "priority": layer.priority,
            "settings": layer.settings.to_dict(),
            "influences": layer.influence_settings.to_dict(),
            "species_assignments": [a.to_dict() for a in layer.species_assignments]
        }

    manifest_path = os.path.join(output_dir, "manifest", "rules.json")
    os.makedirs(os.path.dirname(manifest_path), exist_ok=True)
    with open(manifest_path, 'w') as f:
        json.dump(rules_data, f, indent=2)
```

#### 2.8.3 Project Snapshot

**New export:** `project_snapshot.json`

**Contents:**
- Complete project state (reproducible export)
- Heightmap path, all splines, all rules, all biomes, all species assignments
- Can be imported to recreate project exactly

**Testing:** Export various projects and verify bundle completeness.

---

### Phase 2.9: UE5 Plugin Updates

**Goal:** Update UE5 plugin to consume v2 export data and apply environmental influences.

#### 2.9.1 Manifest Importer

**New file:** `UE_Plugin/RedAtlasFoliage/Source/RedAtlasFoliage/Private/RedAtlasManifestImporter.cpp`

**Responsibilities:**
- Parse `foliage_manifest.json`
- Parse `biomes.json`
- Parse `rules.json`
- Map species names to UStaticMesh assets via UE asset registry
- Create URedAtlasMaskLayer instances with species data

**Implementation:**
```cpp
class URedAtlasManifestImporter
{
public:
    struct FSpeciesData
    {
        FString Name;
        TArray<FString> MeshAssetPaths;
        float BaseDensity;
        float MinimumDistance;
        // ... other fields
    };

    struct FLayerAssignment
    {
        FString LayerName;
        TArray<FSpeciesAssignment> Species;
    };

    static bool ImportManifest(const FString& ManifestPath, TArray<FSpeciesData>& OutSpecies, TArray<FLayerAssignment>& OutAssignments);
};
```

#### 2.9.2 Mask Processor Enhancements

**File to modify:** `UE_Plugin/RedAtlasFoliage/Source/RedAtlasFoliage/Private/RedAtlasMaskProcessor.cpp`

**Changes:**
1. Add support for sampling influence textures (height, slope, hydrology)
2. Multiply layer intensity by influence values before probability calculation
3. Apply biome zone modifiers (density multipliers, layer disabling)

**Implementation:**
```cpp
float URedAtlasMaskProcessor::ComputeLayerIntensity(
    const FVector& WorldPosition,
    URedAtlasMaskLayer* Layer,
    UTexture2D* HeightInfluence,
    UTexture2D* SlopeInfluence,
    UTexture2D* HydroInfluence,
    int32 BiomeZoneID
)
{
    // Sample base mask
    float BaseIntensity = SampleMaskTexture(Layer->MaskTexture, WorldPosition);

    // Apply environmental influences
    if (Layer->bEnableHeightInfluence && HeightInfluence)
    {
        float HeightValue = SampleMaskTexture(HeightInfluence, WorldPosition);
        BaseIntensity *= HeightValue;
    }

    if (Layer->bEnableSlopeInfluence && SlopeInfluence)
    {
        float SlopeValue = SampleMaskTexture(SlopeInfluence, WorldPosition);
        BaseIntensity *= SlopeValue;
    }

    if (Layer->bEnableHydroInfluence && HydroInfluence)
    {
        float HydroValue = SampleMaskTexture(HydroInfluence, WorldPosition);
        BaseIntensity *= HydroValue;
    }

    // Apply biome modifiers
    if (BiomeZoneID > 0)
    {
        FBiomeZone* Zone = GetBiomeZone(BiomeZoneID);
        if (Zone)
        {
            // Check if layer disabled in this zone
            if (Zone->DisabledLayers.Contains(Layer->LayerName))
            {
                return 0.0f;
            }

            // Apply density multiplier
            if (Zone->DensityMultipliers.Contains(Layer->LayerName))
            {
                BaseIntensity *= Zone->DensityMultipliers[Layer->LayerName];
            }
        }
    }

    return BaseIntensity;
}
```

#### 2.9.3 Foliage Spawner: Multi-Species Support

**File to modify:** `UE_Plugin/RedAtlasFoliage/Source/RedAtlasFoliage/Private/RedAtlasFoliageSpawner.cpp`

**Changes:**
1. Support multiple species per layer
2. Weighted distribution using SpeciesAssignment weights
3. Per-species density calculations

**Implementation:**
```cpp
void URedAtlasFoliageSpawner::SpawnFoliageForLayer(
    URedAtlasMaskLayer* Layer,
    const FVector& CellCenter,
    float MaskIntensity
)
{
    if (Layer->SpeciesAssignments.Num() == 0)
    {
        return;  // No species assigned
    }

    // Calculate total weight
    float TotalWeight = 0.0f;
    for (const FSpeciesAssignment& Assignment : Layer->SpeciesAssignments)
    {
        TotalWeight += Assignment.Weight;
    }

    // For each species, determine spawn count based on weight
    for (const FSpeciesAssignment& Assignment : Layer->SpeciesAssignments)
    {
        float SpeciesProbability = Assignment.Weight / TotalWeight;
        float SpeciesDensity = Assignment.Species->BaseDensity * Assignment.DensityMultiplier * MaskIntensity;

        int32 SpawnCount = CalculateSpawnCount(SpeciesDensity, CellArea, Assignment.Species->DensityStdDev);

        // Probabilistic culling based on weight
        if (FMath::FRand() > SpeciesProbability)
        {
            continue;
        }

        // Spawn instances for this species
        SpawnInstances(Assignment.Species, CellCenter, SpawnCount, Assignment.Species->MinimumDistance);
    }
}
```

#### 2.9.4 Component Properties Update

**File to modify:** `UE_Plugin/RedAtlasFoliage/Source/RedAtlasFoliage/Public/RedAtlasFoliageComponent.h`

**Add properties:**
```cpp
UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Environmental Influences")
UTexture2D* HeightInfluenceMap;

UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Environmental Influences")
UTexture2D* SlopeInfluenceMap;

UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Environmental Influences")
UTexture2D* HydroInfluenceMap;

UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Biomes")
UTexture2D* BiomeMaskTexture;

UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Biomes")
TArray<FBiomeZone> BiomeZones;
```

#### 2.9.5 Auto-Import Workflow

**New feature:** "Import Red Atlas Export" button on URedAtlasFoliageComponent

**Implementation:**
- File picker to select export directory
- Automatically load all masks, influence maps, biome data
- Parse manifests and create species assignments
- Populate component properties

**Testing:** Import various v2 exports and verify foliage spawning with all influences.

---

### Phase 2.10: Debugging & Visualization

**Goal:** Add debugging tools for both Python app and UE plugin.

#### 2.10.1 Python App: Influence Histograms

**File to modify:** `src/gui/rule_parameters_panel.py`

**Add widget:** Histogram panel showing intensity distribution

**Implementation:**
- Use matplotlib to generate histogram of current preview layer
- Show distribution of environmental influences (height/slope/hydrology)
- Update in real-time when parameters change

#### 2.10.2 Python App: Layer Intensity Report

**New feature:** "Generate Report" button in export dialog

**Implementation:**
- Analyze all layer masks and compute statistics:
  - Coverage percentage
  - Mean/median intensity
  - Environmental influence effectiveness
  - Species density estimates
- Export as `analysis_report.txt`

#### 2.10.3 UE Plugin: Debug Visualization

**File to modify:** `UE_Plugin/RedAtlasFoliage/Source/RedAtlasFoliage/Private/RedAtlasFoliageComponent.cpp`

**Add debug draw mode:**
```cpp
UPROPERTY(EditAnywhere, Category = "Debug")
bool bShowDebugVisualization = false;

UPROPERTY(EditAnywhere, Category = "Debug")
EDebugVisualizationMode DebugMode = EDebugVisualizationMode::GridCells;

enum class EDebugVisualizationMode
{
    GridCells,          // Draw grid cells with layer color
    MaskIntensity,      // Draw intensity as text
    SpeciesDensity,     // Show spawn count per cell
    EnvironmentalData   // Show height/slope/hydrology values
};
```

**Implementation:**
- Draw colored squares for grid cells (winning layer color)
- Render debug text with mask intensity, species name, density values
- Toggle via component property

#### 2.10.4 UE Plugin: Console Commands

**Add debug console commands:**
```cpp
// Show mask intensity at cursor position
UFUNCTION(Exec)
void RedAtlasDebugSampleMask(FVector WorldLocation);

// Regenerate foliage for specific layer
UFUNCTION(Exec)
void RedAtlasRegenerateLayer(FString LayerName);

// Print species distribution statistics
UFUNCTION(Exec)
void RedAtlasPrintStats();
```

**Testing:** Use debug visualization to verify mask sampling, species distribution, and environmental influences.

---

## Migration & Compatibility

### Backward Compatibility

**Phase 1 projects must load in Phase 2:**

1. **Automatic migration on project load:**
   - Detect missing v2 fields (influence_settings, species_assignments, etc.)
   - Initialize with default/disabled values
   - Add migration log to project metadata

2. **Serialization version field:**
   - Add `"version": "2.0"` to project JSON
   - Phase 2 can read v1 projects (migration)
   - v1 cannot read v2 projects (error message)

3. **Export compatibility:**
   - v2 exports can still be used with v1 UE plugin (ignore new fields)
   - v1 exports cannot use v2 UE features (graceful degradation)

### Testing Migration

**Test projects:**
1. Create Phase 1 project (splines, basic masks, per-mask noise)
2. Open in Phase 2 app → verify migration
3. Add v2 features (height influence, species)
4. Export and verify both v1 and v2 UE plugins can load

---

## Performance Optimization

### Caching Strategy

**Cached data:**
1. Slope map (invalidate on heightmap change)
2. Hydrology distance field (invalidate on hydrology mask change)
3. Biome mask (invalidate on biome zone changes)
4. Global noise (invalidate on seed/frequency change)
5. Influence masks per layer (invalidate on influence settings change)

**Implementation:**
- Each generator class maintains cache with hash-based validation
- Cache keys: hash of input data (heightmap bytes, settings JSON)
- Clear all caches on project load

### Async Processing

**Heavy operations to run async:**
1. Distance field generation (splines + hydrology)
2. Slope map computation
3. Mask composition (when multiple layers)

**Implementation (Qt threads):**
```python
class AsyncMaskGenerator(QThread):
    finished = Signal(dict)  # layer_name -> np.ndarray

    def run(self):
        # Generate all masks on background thread
        masks = self.mask_generator.generate_all_masks(...)
        self.finished.emit(masks)
```

**UI behavior:**
- Show progress bar during generation
- Disable parameter controls while generating
- Cancel button to abort operation

### UE Streaming Improvements

**Biome-aware streaming:**
- Prioritize loading biome boundaries first
- Preload adjacent biome chunks
- Reduce density in distant chunks (LOD)

**Implementation:**
```cpp
void URedAtlasFoliageComponent::UpdateStreamingPriority()
{
    // Sort chunks by:
    // 1. Distance to player
    // 2. Biome transition zones (higher priority)
    // 3. Layer density (high-density chunks first)
}
```

---

## Testing Strategy

### Unit Tests

**New test files:**
1. `test_slope_generator.py` - Slope computation, edge cases
2. `test_hydrology_processor.py` - Water distance fields
3. `test_influence_compositor.py` - Environmental influence math
4. `test_fbm_noise.py` - fBM noise generation, blend modes
5. `test_species_library.py` - CRUD operations, serialization
6. `test_biome_zones.py` - Polygon containment, rasterization
7. `test_manifest_export.py` - JSON manifest generation

### Integration Tests

**New test files:**
1. `test_phase2_full_workflow.py` - End-to-end v2 workflow:
   - Create project, import heightmap
   - Add splines, custom masks, species assignments
   - Apply environmental influences
   - Create biome zones
   - Export complete bundle
   - Verify all files generated

### UI Tests

**Manual testing checklist:**
- [ ] Environmental panels (height/slope/hydrology) update project
- [ ] Global noise controls affect all layers correctly
- [ ] Species library CRUD operations
- [ ] Species assignment to layers
- [ ] Biome polygon drawing tool
- [ ] All new preview modes render correctly
- [ ] Export bundle contains all expected files
- [ ] UE import auto-detects and loads v2 exports

### Performance Tests

**Benchmarks:**
- 4096×4096 heightmap mask generation with all influences: ≤ 2 seconds
- Slope map computation: ≤ 0.5 seconds
- Hydrology distance field: ≤ 1 second
- Biome mask rasterization: ≤ 0.1 seconds

---

## Documentation Updates

### User-Facing Docs

**New/updated files:**
1. `PHASE2_FEATURES.md` - Overview of v2 features
2. `ENVIRONMENTAL_INFLUENCES_GUIDE.md` - Height/slope/hydrology tutorial
3. `SPECIES_LIBRARY_GUIDE.md` - Species editor and assignment
4. `BIOME_ZONES_GUIDE.md` - Polygon drawing and zone modifiers
5. `UE_PLUGIN_V2_GUIDE.md` - Updated UE integration guide
6. Update `QUICK_START.md` with v2 workflow

### Developer Docs

**Update `CLAUDE.md` with:**
- Phase 2 architecture overview
- New data models (InfluenceSettings, FoliageSpecies, BiomeZone)
- Updated mask generation pipeline
- Dual noise system explanation
- Export bundle structure
- UE plugin v2 API

---

## Deliverables Checklist

### Python Application

- [ ] Environmental influences (height, slope, hydrology) - Data models & engine
- [ ] Global fBM noise system with blend modes
- [ ] Species library with JSON storage
- [ ] Species editor UI
- [ ] Species assignment per layer
- [ ] Biome zone polygon system - Data models & engine
- [ ] Biome polygon drawing tool
- [ ] Environmental influence UI panels
- [ ] Global noise UI panel
- [ ] Biome zones UI panel
- [ ] New preview modes (height, slope, water distance, noise, biomes)
- [ ] Influence histograms
- [ ] Updated export system (v2 bundle)
- [ ] Manifests export (species, biomes, rules)
- [ ] Project snapshot export
- [ ] Backward compatibility migration

### UE5 Plugin

- [ ] Manifest importer (foliage_manifest.json, biomes.json, rules.json)
- [ ] Mask processor environmental influences support
- [ ] Multi-species foliage spawner
- [ ] Weighted species distribution
- [ ] Biome zone modifier application
- [ ] Auto-import workflow
- [ ] Debug visualization modes
- [ ] Console commands for debugging

### Testing

- [ ] Unit tests for all new core modules
- [ ] Integration test for full v2 workflow
- [ ] Manual UI testing checklist completed
- [ ] Performance benchmarks meet requirements
- [ ] Migration tests (v1 → v2 projects)

### Documentation

- [ ] Phase 2 feature guides
- [ ] Updated CLAUDE.md
- [ ] Updated QUICK_START.md
- [ ] UE plugin v2 guide
- [ ] Code comments and docstrings

---

## Implementation Timeline Estimate

**Phase 2.1 (Core Influences):** 3-4 days
**Phase 2.2 (Global Noise):** 1-2 days
**Phase 2.3 (Species Library):** 2-3 days
**Phase 2.4 (Biome Zones):** 2-3 days
**Phase 2.5 (Environmental UI):** 2-3 days
**Phase 2.6 (Species/Biome UI):** 3-4 days
**Phase 2.7 (Preview Enhancements):** 1-2 days
**Phase 2.8 (Export Updates):** 1-2 days
**Phase 2.9 (UE Plugin Updates):** 4-5 days
**Phase 2.10 (Debugging/Visualization):** 2-3 days
**Testing & Documentation:** 3-4 days

**Total:** ~25-35 days (5-7 weeks)

---

## Risk Assessment

### Technical Risks

1. **Performance degradation** with multiple environmental influences
   - Mitigation: Aggressive caching, async processing

2. **UI complexity** with dual noise system and per-species overrides
   - Mitigation: Collapsible panels, clear visual hierarchy

3. **Polygon rasterization edge cases** (self-intersecting, degenerate)
   - Mitigation: Input validation, OpenCV fillPoly robustness

4. **UE manifest parsing** incompatibility with asset paths
   - Mitigation: Fuzzy asset name matching, manual override UI

### Schedule Risks

1. **Scope creep** from extensive feature set
   - Mitigation: Strict adherence to requirements doc, defer "nice-to-haves"

2. **UE plugin testing** requires large landscapes
   - Mitigation: Create test maps early, automate spawn verification

---

## Next Steps

1. **Review this plan** - Confirm architectural decisions and scope
2. **Set up development branch** - `feature/phase2` branch
3. **Start with Phase 2.1** - Core environmental influences (foundation for all other features)
4. **Incremental testing** - Test each phase before moving to next
5. **Documentation as you go** - Update CLAUDE.md after each phase

---

**End of Phase 2 Implementation Plan**
