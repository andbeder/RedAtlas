# Phase 2.2 Implementation Summary: Species Library System

**Date**: December 2, 2025
**Status**: ✅ COMPLETE - All tests passing
**Test Results**: 6/6 tests passed

---

## What Was Implemented

Phase 2.2 adds a **global species library** system with full integration into the sub-layer architecture. This allows users to:

1. Define foliage species with UE5 spawning parameters
2. Store species in a global JSON library (shared across projects)
3. Assign multiple species to each sub-layer
4. Export complete foliage manifests for UE5 import

---

## Architecture

### Data Models

#### **FoliageSpecies** (`src/models/species.py`)

Defines a single foliage species with all Unreal Engine spawning parameters:

```python
@dataclass
class FoliageSpecies:
    # Identification
    name: str                        # Unique ID (e.g., "oak_tree")
    display_name: str                # Human-readable name
    description: str                 # Optional description

    # UE Asset References
    mesh_assets: List[str]           # UE asset paths (e.g., "/Game/Foliage/Oak_01")

    # Spawning Parameters
    base_density: float              # Instances per 100 sq meters (0-2.0)
    density_std_dev: float           # Gaussian variation (0-1.0)

    # Spatial Distribution
    minimum_distance: float          # Poisson disk sampling distance (cm)

    # Transform Randomization
    scale_min: float                 # Min random scale
    scale_max: float                 # Max random scale
    rotation_min: float              # Min yaw rotation (degrees)
    rotation_max: float              # Max yaw rotation (degrees)
    surface_alignment: float         # Terrain alignment (0=upright, 1=aligned)

    # Rendering
    cast_shadows: bool               # Shadow casting
    cull_distance: float             # Distance culling (cm, 0=no culling)
```

**Features:**
- Full validation in `__post_init__`
- Auto-generates `display_name` from `name` (e.g., "oak_tree" → "Oak Tree")
- Serialization via `to_dict()` / `from_dict()`

#### **SpeciesLibrary** (`src/models/species.py`)

Global library for managing species definitions:

```python
class SpeciesLibrary:
    def __init__(self, library_path: Optional[Path] = None):
        # Default: <user_appdata>/red_atlas/species_library.json
        self.species: Dict[str, FoliageSpecies] = {}
        self.load()

    def add_species(self, species: FoliageSpecies)
    def remove_species(self, name: str)
    def get_species(self, name: str) -> Optional[FoliageSpecies]
    def list_species() -> List[FoliageSpecies]
    def list_species_names() -> List[str]
```

**Features:**
- JSON storage in user config directory (Windows: `%APPDATA%/red_atlas/species_library.json`)
- Automatic persistence on changes
- Creates default library with 7 example species:
  - `oak_tree`: Large deciduous tree
  - `pine_tree`: Evergreen conifer
  - `grass_short`: Ground cover grass
  - `grass_tall`: Tall grass for slopes
  - `wildflower`: Small flowering plants
  - `fern`: Shade-loving plants
  - `bush_small`: Low shrubs

**Singleton Pattern:**
```python
from models.species import get_global_library

library = get_global_library()  # Returns global singleton
```

#### **SpeciesAssignment** (`src/models/species.py`)

Represents assignment of a species to a sub-layer:

```python
@dataclass
class SpeciesAssignment:
    species_name: str              # Reference to FoliageSpecies.name
    density_multiplier: float      # Layer-specific density modifier (0-2.0)
    weight: float                  # Distribution weight (0-1.0)
```

**Purpose:**
- Links sub-layers to species in global library (by name reference)
- Allows layer-specific density overrides
- Supports weighted distribution when multiple species assigned to one sub-layer

---

### SubLayer Integration

Updated `SubLayer` class (`src/models/rule_parameters.py`) to support species assignments:

```python
@dataclass
class SubLayer:
    name: str
    hydrology_strength: float
    slope_strength: float
    noise_modulation: float
    species_assignments: List[SpeciesAssignment] = field(default_factory=list)  # NEW
    enabled: bool = True

    # NEW METHODS
    def add_species(self, species_name: str,
                    density_multiplier: float = 1.0,
                    weight: float = 1.0) -> SpeciesAssignment

    def remove_species(self, species_name: str)

    def get_species_names(self) -> List[str]
```

**Example Usage:**
```python
# Create sub-layer
lush_plants = layer.add_sub_layer("Lush Plants", hydrology_strength=0.9)

# Assign species
lush_plants.add_species("wildflower", density_multiplier=1.5, weight=1.0)
lush_plants.add_species("fern", density_multiplier=0.8, weight=0.5)

# Query assignments
species_names = lush_plants.get_species_names()  # ["wildflower", "fern"]
```

---

### Export System

#### **Foliage Manifest Export**

New method in `ExportManager` (`src/core/export_manager.py`):

```python
@staticmethod
def export_foliage_manifest(project: Project, file_path: Path):
    """Export foliage_manifest.json for Unreal Engine import."""
```

**Manifest Structure:**
```json
{
  "version": "2.2",
  "project_name": "MyProject",
  "layers": [
    {
      "name": "Flowers",
      "mask_file": "MyProject_Mask_Flowers_rgb.png",
      "sub_layers": [
        {
          "name": "Lush Plants",
          "channel": "R",
          "species": [
            {
              "name": "wildflower",
              "density_multiplier": 1.5,
              "weight": 1.0
            },
            {
              "name": "fern",
              "density_multiplier": 0.8,
              "weight": 0.5
            }
          ]
        },
        {
          "name": "Wet Flowers",
          "channel": "G",
          "species": [...]
        },
        {
          "name": "Dry Flowers",
          "channel": "B",
          "species": [...]
        }
      ]
    }
  ],
  "species_library": {
    "wildflower": {
      "name": "wildflower",
      "display_name": "Wildflower Mix",
      "description": "Small flowering plants for meadows",
      "mesh_assets": [],
      "base_density": 1.0,
      "density_std_dev": 0.1,
      "minimum_distance": 80.0,
      "scale_min": 0.7,
      "scale_max": 1.3,
      "rotation_min": 0.0,
      "rotation_max": 360.0,
      "surface_alignment": 0.15,
      "cast_shadows": true,
      "cull_distance": 0.0
    },
    "fern": {...}
  }
}
```

**Key Features:**
- **Layer definitions**: Maps overall layers to RGB mask files
- **Sub-layer mappings**: Associates R/G/B channels with sub-layer names
- **Species assignments**: Lists species per sub-layer with density/weight
- **Species library**: Includes full definitions for all referenced species
- **Version tracking**: "2.2" for Phase 2.2 manifest format

**Auto-generated on export:**
- Called automatically by `ExportManager.export_masks()`
- Filename: `<ProjectName>_foliage_manifest.json`
- Only includes layers with sub-layers (no species in grayscale-only layers)

---

## User Workflow

### Step 1: Browse/Edit Species Library

```python
from models.species import get_global_library, FoliageSpecies

# Get global library
library = get_global_library()

# List available species
species_names = library.list_species_names()
# ['oak_tree', 'pine_tree', 'grass_short', 'grass_tall', 'wildflower', 'fern', 'bush_small']

# Add custom species
custom_oak = FoliageSpecies(
    name="custom_oak",
    display_name="Custom Oak Variant",
    description="Oak tree with wider spread",
    mesh_assets=["/Game/Foliage/Oak_Custom_01", "/Game/Foliage/Oak_Custom_02"],
    base_density=0.05,
    minimum_distance=600.0,
    scale_min=1.0,
    scale_max=1.3
)
library.add_species(custom_oak)
```

### Step 2: Create Overall Layer

```python
from models.rule_parameters import RuleParameters

rules = RuleParameters()
flowers_layer = rules.add_mask_layer("Flowers", 20.0, 100.0)
```

### Step 3: Add Sub-Layers with Environmental Influences

```python
# Sub-layer 1: Near water
lush = flowers_layer.add_sub_layer(
    "Lush Plants",
    hydrology_strength=0.9,
    slope_strength=0.1,
    noise_modulation=0.2
)

# Sub-layer 2: Medium distance from water
wet = flowers_layer.add_sub_layer(
    "Wet Flowers",
    hydrology_strength=0.5,
    slope_strength=0.3,
    noise_modulation=0.15
)

# Sub-layer 3: Far from water
dry = flowers_layer.add_sub_layer(
    "Dry Flowers",
    hydrology_strength=0.1,
    slope_strength=0.5,
    noise_modulation=0.25
)
```

### Step 4: Assign Species to Sub-Layers

```python
# Lush Plants (R channel): High density, multiple species
lush.add_species("wildflower", density_multiplier=1.5, weight=1.0)
lush.add_species("fern", density_multiplier=0.8, weight=0.5)

# Wet Flowers (G channel): Medium density
wet.add_species("grass_short", density_multiplier=1.0, weight=1.0)

# Dry Flowers (B channel): Low density
dry.add_species("bush_small", density_multiplier=0.7, weight=1.0)
```

### Step 5: Generate Masks

```python
from core.mask_generator import MaskGenerator

mask_gen = MaskGenerator()
masks = mask_gen.generate_all_masks(
    distance_field,
    rules,
    project_seed=12345,
    heightmap=heightmap,
    hydrology_mask_path="water_mask.png"
)

# Generated masks:
# - Flowers_RGB.png (R=Lush, G=Wet, B=Dry)
# - Flowers_Lush Plants.png (R channel only)
# - Flowers_Wet Flowers.png (G channel only)
# - Flowers_Dry Flowers.png (B channel only)
# - Flowers.png (overall grayscale)
```

### Step 6: Export to UE5

```python
from core.export_manager import ExportManager

exported_files, metadata_path = ExportManager.export_masks(
    project,
    masks,
    export_dir=Path("exports"),
    bit_depth=8
)

# Exported files:
# - MyProject_Mask_Flowers_rgb.png
# - MyProject_Mask_Flowers_Lush Plants.png
# - MyProject_Mask_Flowers_Wet Flowers.png
# - MyProject_Mask_Flowers_Dry Flowers.png
# - MyProject_Mask_Flowers.png
# - MyProject_Splines.json
# - MyProject_foliage_manifest.json  ← NEW
# - MyProject_metadata.json
```

---

## Test Results

All 6 test suites passed ✅

### Test 1: FoliageSpecies Data Model
- ✓ Species creation with all parameters
- ✓ Serialization/deserialization
- ✓ Validation (density, scale, rotation ranges)
- ✓ Auto-generated display_name

### Test 2: SpeciesAssignment Data Model
- ✓ Assignment creation
- ✓ Serialization/deserialization
- ✓ Validation (density_multiplier, weight ranges)

### Test 3: SpeciesLibrary CRUD Operations
- ✓ Library creation with default species (7 species)
- ✓ Add custom species
- ✓ Get species by name
- ✓ List all species / species names
- ✓ Update existing species
- ✓ Remove species
- ✓ JSON persistence (reload from disk)

### Test 4: SubLayer Species Assignment
- ✓ Add species to sub-layer
- ✓ Duplicate prevention (same species can't be added twice)
- ✓ Remove species
- ✓ Get species names
- ✓ Serialization with species assignments

### Test 5: Foliage Manifest Export
- ✓ Manifest creation with 2 layers, 5 sub-layers
- ✓ RGB channel mapping (R/G/B)
- ✓ Species assignments per sub-layer
- ✓ Species library inclusion (5 unique species)
- ✓ Full species definitions exported
- ✓ Manifest structure validation

### Test 6: Integration Workflow
- ✓ Complete workflow: library → species → sub-layers → manifest
- ✓ Custom species creation and library addition
- ✓ Project serialization with species assignments
- ✓ Manifest export with custom species included

**Test Command:**
```bash
python test_species_library.py
```

---

## File Changes Summary

### New Files Created:

1. **`src/models/species.py`** (443 lines)
   - `SpeciesAssignment` class
   - `FoliageSpecies` class
   - `SpeciesLibrary` class
   - Global library singleton pattern
   - Default species definitions (7 species)

2. **`test_species_library.py`** (6 comprehensive test suites)

### Files Modified:

1. **`src/models/rule_parameters.py`**
   - Added `species_assignments` field to `SubLayer`
   - Added `add_species()`, `remove_species()`, `get_species_names()` methods
   - Updated serialization to include species assignments

2. **`src/core/export_manager.py`**
   - Added `export_foliage_manifest()` method
   - Updated `export_masks()` to call manifest export automatically
   - Manifest includes layer definitions, RGB mappings, species assignments, species library

---

## Manifest Export Details

### What Gets Exported

The foliage manifest (`<ProjectName>_foliage_manifest.json`) contains:

1. **Version**: Manifest format version ("2.2")
2. **Project name**: Reference for UE import
3. **Layers**: Array of overall layers with sub-layers
   - Only includes layers with sub-layers (RGB masks)
   - Skips grayscale-only layers (no species assignments)
4. **Sub-layers**: For each layer
   - Name (e.g., "Lush Plants")
   - RGB channel (R, G, or B)
   - Species assignments (array)
5. **Species**: For each assignment
   - Species name (reference to library)
   - Density multiplier (layer-specific override)
   - Weight (for multi-species distribution)
6. **Species Library**: Full definitions
   - Only includes species referenced in project
   - Complete UE spawning parameters

### UE5 Import Workflow (Future)

The manifest is designed for UE5.5 plugin import:

1. **Read manifest JSON**
2. **Load RGB mask textures**
3. **For each layer:**
   - Sample RGB mask at world position
   - Determine active channel (R/G/B with highest intensity)
   - Look up sub-layer for that channel
4. **For active sub-layer:**
   - Get species assignments
   - Apply weighted distribution if multiple species
   - Spawn foliage with species parameters × density_multiplier
5. **Apply base species parameters:**
   - base_density (instances per 100 sq m)
   - minimum_distance (Poisson disk sampling)
   - scale_min/max, rotation_min/max
   - surface_alignment, cast_shadows, cull_distance

---

## Default Species Library

The default library includes 7 species:

### Trees
- **oak_tree**: Large deciduous tree
  - Density: 0.05 instances/100m²
  - Min distance: 500cm (wide spacing)
  - Scale: 0.9-1.1 (minimal variation)

- **pine_tree**: Evergreen conifer
  - Density: 0.08 instances/100m²
  - Min distance: 400cm
  - Scale: 0.85-1.15

### Grasses
- **grass_short**: Ground cover grass
  - Density: 2.0 instances/100m² (maximum)
  - Min distance: 50cm (tight packing)
  - Scale: 0.8-1.2

- **grass_tall**: Tall grass for slopes
  - Density: 1.5 instances/100m²
  - Min distance: 70cm
  - Scale: 0.9-1.3

### Plants
- **wildflower**: Small flowering plants
  - Density: 1.0 instances/100m²
  - Min distance: 80cm
  - Scale: 0.7-1.3 (wide variation)

- **fern**: Shade-loving plants
  - Density: 0.8 instances/100m²
  - Min distance: 100cm
  - Scale: 0.75-1.25

### Shrubs
- **bush_small**: Low shrubs
  - Density: 0.3 instances/100m²
  - Min distance: 150cm
  - Scale: 0.8-1.2

---

## Serialization Format

### SubLayer with Species
```json
{
  "name": "Lush Plants",
  "hydrology_strength": 0.9,
  "slope_strength": 0.1,
  "noise_modulation": 0.2,
  "species_assignments": [
    {
      "species_name": "wildflower",
      "density_multiplier": 1.5,
      "weight": 1.0
    },
    {
      "species_name": "fern",
      "density_multiplier": 0.8,
      "weight": 0.5
    }
  ],
  "enabled": true
}
```

### Species Library JSON
Stored in: `%APPDATA%/red_atlas/species_library.json` (Windows)

```json
{
  "wildflower": {
    "name": "wildflower",
    "display_name": "Wildflower Mix",
    "description": "Small flowering plants for meadows",
    "mesh_assets": [],
    "base_density": 1.0,
    "density_std_dev": 0.1,
    "minimum_distance": 80.0,
    "scale_min": 0.7,
    "scale_max": 1.3,
    "rotation_min": 0.0,
    "rotation_max": 360.0,
    "surface_alignment": 0.15,
    "cast_shadows": true,
    "cull_distance": 0.0
  },
  "oak_tree": {...},
  "pine_tree": {...}
}
```

---

## Backward Compatibility

### Phase 2.1 Projects
Projects created in Phase 2.1 (without species assignments):
- Load successfully (species_assignments defaults to empty list)
- Sub-layers work as before (partitioning only)
- Manifest export creates empty species arrays

### Phase 1 Projects
Projects created in Phase 1 (no sub-layers):
- Load successfully (sub_layers defaults to empty list)
- No manifest export (requires sub-layers)
- Grayscale export works as before

---

## Next Steps

### Phase 2.3: Biome Zones (Planned)
- Polygon drawing tool for biome zones
- Per-zone density multipliers
- Biome mask export
- Manifest integration

### Phase 2.4: UI Implementation (Planned)
- Species library browser panel
- Species assignment UI per sub-layer
- Drag-and-drop species to sub-layers
- Preview species parameters
- Edit species definitions

### Phase 2.5: UE5 Plugin Updates (Planned)
- Manifest JSON import
- RGB mask sampling per channel
- Weighted species distribution
- Species parameter application
- Runtime foliage spawning

---

## Summary

✅ **Phase 2.2 is COMPLETE**

Phase 2.2 implements a complete species library system:

1. **Global species library** with JSON storage
2. **Species assignments** to sub-layers with density/weight controls
3. **Foliage manifest export** for UE5 import
4. **Full serialization** support across the board
5. **7 default species** ready to use
6. **Comprehensive test coverage** (6/6 tests passing)

The system is now ready for biome zone implementation (Phase 2.3) and full UI integration (Phase 2.4).

**Manifest export automatically includes:**
- Layer and sub-layer definitions
- RGB channel mappings
- Species assignments per sub-layer
- Complete species library for referenced species

Users can now define species once in the global library and reuse them across all projects with layer-specific density overrides.

---

**Test Command:**
```bash
python test_species_library.py
```

**Status:** ✅ ALL TESTS PASSED
