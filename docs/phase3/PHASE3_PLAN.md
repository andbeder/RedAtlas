# Phase 3 Implementation Plan: Unified Intensity Field Editor

## Overview

Phase 3 transforms Red Atlas from a distance-based mask generator into a flexible layer-based intensity field editor with advanced environmental influences, subchannel partitioning, and visual foliage assignment workflows.

**Current State (Phase 2.3):**
- Heightmap + spline-based distance fields
- Band-based mask layers with priority compositing
- Sub-layers partition masks by environmental influences (hydrology/slope/noise)
- Species library with per-sub-layer assignments
- Biome zones for regional species overrides

**Phase 3 Goals:**
1. Spline sets for grouping paths
2. Multiple intensity field sources (distance from paths, water, altitude, slope)
3. Layer-based compositing with priority hierarchy and cookie-cutting
4. Visual subchannel editor with intensity threshold partitioning
5. Interactive foliage palette with drag-and-drop assignments
6. Enhanced export for UE integration

---

## Architecture Changes

### New Data Models (`src/models/`)

#### 1. Spline Set Model
```python
@dataclass
class SplineSet:
    """Named group of splines for reuse across layers.

    Attributes:
        id: Unique identifier
        name: Display name (e.g., "Main Roads", "River Paths")
        spline_ids: List of spline IDs in this set
        color: Display color for visualization (RGB tuple)
    """
    id: str
    name: str
    spline_ids: List[str]
    color: Tuple[int, int, int] = (255, 255, 0)
```

#### 2. Intensity Field Source Model
```python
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
        water_mask_path: Required if type=DISTANCE_FROM_WATER
        min_value: Minimum value for normalization (altitude/slope)
        max_value: Maximum value for normalization (altitude/slope)
        invert: Invert the field (e.g., high altitude → low intensity)
    """
    type: IntensityFieldType
    spline_set_id: Optional[str] = None
    water_mask_path: Optional[str] = None
    min_value: float = 0.0
    max_value: float = 1.0
    invert: bool = False
```

#### 3. Enhanced Layer Model
```python
@dataclass
class IntensityLayer:
    """Unified intensity field layer with multiple sources.

    Replaces old MaskLayer. Supports:
    - Primary intensity source (distance/water/altitude/slope)
    - Multiple Perlin noise layers for modulation
    - Cookie-cut compositing by superior layers
    - Subchannel partitioning (0-3 subchannels)

    Attributes:
        id: Unique identifier
        name: Display name
        priority: Compositing order (higher = cuts through lower)
        source: Primary intensity field source
        noise_layers: List of noise modulation layers
        blur_amount: Gaussian blur for edge softening
        enabled: Whether layer is active
        subchannels: List of 0-3 subchannel definitions
    """
    id: str
    name: str
    priority: int
    source: IntensityFieldSource
    noise_layers: List[NoiseLayer] = field(default_factory=list)
    blur_amount: float = 1.0
    enabled: bool = True
    subchannels: List['Subchannel'] = field(default_factory=list)
```

#### 4. Subchannel Model
```python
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
        color: Visualization color for UI (RGB tuple)
        species_assignments: Foliage species assigned to this subchannel
    """
    name: str
    color: Tuple[int, int, int]
    species_assignments: List[SpeciesAssignment] = field(default_factory=list)
```

#### 5. Updated Project Model
```python
@dataclass
class Project:
    # ... existing fields ...
    spline_sets: List[SplineSet] = field(default_factory=list)
    intensity_layers: List[IntensityLayer] = field(default_factory=list)

    # Deprecated fields (kept for migration)
    # rules: RuleParameters (migrate to intensity_layers)
```

---

## Core Engine Changes (`src/core/`)

### New Generators

#### 1. Altitude Field Generator
```python
class AltitudeFieldGenerator:
    """Generate intensity fields from heightmap altitude.

    Methods:
        generate(heightmap, min_alt, max_alt, invert) -> np.ndarray
            Returns normalized float32 field [0-1]
    """
```

#### 2. Slope Field Generator
```python
class SlopeFieldGenerator:
    """Generate intensity fields from heightmap slope.

    Uses gradient computation (cv2.Sobel) to calculate slope in degrees.

    Methods:
        generate(heightmap, min_slope, max_slope, invert) -> np.ndarray
            Returns normalized float32 field [0-1]
    """
```

#### 3. Water Distance Field Generator
```python
class WaterDistanceFieldGenerator:
    """Generate intensity fields from water mask proximity.

    Methods:
        generate(water_mask_path, resolution, max_distance) -> np.ndarray
            Loads water mask, computes distance transform
            Returns normalized float32 field [0-1]
    """
```

#### 4. Unified Intensity Field Generator
```python
class IntensityFieldGenerator:
    """Unified generator dispatching to specific field types.

    Methods:
        generate_from_source(source: IntensityFieldSource,
                           heightmap,
                           spline_sets) -> np.ndarray
            Dispatches to appropriate generator based on source.type
    """
```

#### 5. Layer Compositor
```python
class LayerCompositor:
    """Composites intensity layers with priority-based cookie-cutting.

    Algorithm:
    1. Sort layers by priority (lowest to highest)
    2. For each layer:
        a. Generate base intensity field from source
        b. Apply noise modulation layers
        c. Apply Gaussian blur
        d. Binarize: intensity > 0 → mask=1, else mask=0
        e. Mask out regions where superior layers exist (cookie-cut)
    3. Return dict of layer_id -> intensity field

    Methods:
        composite(layers: List[IntensityLayer], ...) -> Dict[str, np.ndarray]
    """
```

#### 6. Subchannel Partitioner
```python
class SubchannelPartitioner:
    """Splits layer intensity into RGB subchannels by thresholds.

    Methods:
        partition(intensity_field: np.ndarray,
                  thresholds: List[float]) -> np.ndarray
            Returns RGB uint8 image where:
            - R = subchannel 0 (intensity < thresh[0])
            - G = subchannel 1 (thresh[0] <= intensity < thresh[1])
            - B = subchannel 2 (intensity >= thresh[1])

        visualize_subchannels(rgb_field, colors) -> np.ndarray
            Overlays subchannels with specified colors for preview
    """
```

---

## GUI Changes (`src/gui/`)

### 1. Spline Set Manager Panel
**New Widget:** `SplineSetPanel`

**Features:**
- List of spline sets with color chips
- "New Set" button → dialog to name and pick color
- Drag-and-drop splines from viewport into sets
- Visual overlay: splines colored by their set membership
- Rename/delete sets

**Signals:**
- `spline_set_created(SplineSet)`
- `spline_set_deleted(str)`
- `spline_assigned(str, str)` - (spline_id, set_id)
- `spline_unassigned(str, str)`

### 2. Intensity Layer Editor Panel
**Replaces:** `RuleParametersPanel`

**Layout:**
- Vertical list of layers (drag to reorder priority)
- Each layer shows:
  - Name, priority number, enabled checkbox
  - Expand/collapse for details
  - "Edit Layer" button → opens Layer Settings Dialog

**Layer Settings Dialog:**
- **Source Tab:**
  - Dropdown: Distance from Path / Water / Altitude / Slope
  - Conditional fields:
    - Path: Spline set dropdown
    - Water: File picker for mask PNG
    - Altitude/Slope: Min/max value sliders, invert checkbox
- **Noise Tab:**
  - List of noise layers (frequency/strength sliders)
  - "Add Noise Layer" / "Delete" buttons
- **Compositing Tab:**
  - Blur amount slider
  - Priority spinner (for manual reordering)
- **Subchannels Tab:**
  - Opens Subchannel Editor (see below)

**Signals:**
- `layer_created(IntensityLayer)`
- `layer_deleted(str)`
- `layer_modified(str)`
- `layer_priority_changed(str, int)`

### 3. Subchannel Editor Dialog
**New Dialog:** `SubchannelEditorDialog`

**Features:**
- **Left Panel: Threshold Controls**
  - 2 sliders for splitting into 3 subchannels (0.0-1.0)
  - Example: [0.3, 0.7] creates 3 ranges
  - "2 Subchannels" / "3 Subchannels" radio buttons
- **Center Panel: Preview**
  - Displays layer intensity with subchannel boundaries
  - Overlays primary colors (R/G/B) with Gaussian blur visualization
  - Shows white outline where layer is not cookie-cut
- **Right Panel: Subchannel List**
  - Name fields for each subchannel
  - Color picker for visualization (not export)
  - "Assign Foliage" button → opens Foliage Palette

**Workflow:**
1. User adjusts threshold sliders
2. Preview updates in real-time showing color splits
3. User names subchannels ("Sparse", "Medium", "Dense")
4. User clicks "Assign Foliage" to drag species into subchannels

### 4. Foliage Palette Panel
**New Panel:** `FoliagePalettePanel`

**Layout:**
- **Left: Species Library**
  - Scrollable list of all species with thumbnails
  - "New Species" / "Edit Species" buttons
  - Properties: name, mesh path, density, scale, rotation
- **Right: Assignment Target**
  - Shows current subchannel being edited
  - Drag species from library → drop here
  - Assigned species list with weight/density sliders
  - "Remove" buttons

**Signals:**
- `species_assigned(str, str, str)` - (layer_id, subchannel_index, species_name)
- `species_unassigned(str, str, str)`
- `assignment_modified(str, str, str)` - weight/density changed

### 5. Enhanced Viewport
**Updates to:** `EnhancedMapViewport`

**New Visualization Modes:**
- **Spline Sets Mode:** Color splines by their set membership
- **Layer Intensity Mode:** Show raw intensity field for selected layer
- **Subchannel Preview Mode:** Show RGB subchannel partitioning
- **Cookie-Cut Outline Mode:** White lines where layers are not masked
- **Composite RGB Mode:** Final composited layers as RGB overlay

**Interactions:**
- Assign selected spline to set via context menu
- Hover layer name in list → highlight in viewport
- Click layer in viewport → select in layer editor

---

## Export Changes (`src/core/export_manager.py`)

### Enhanced Export Manager

**New Export Types:**

#### 1. Intensity Layer Export (Grayscale PNG)
- One PNG per layer: `<ProjectName>_Layer_<LayerName>.png`
- 8-bit or 16-bit grayscale
- Full intensity field (0-255 or 0-65535)

#### 2. Subchannel RGB Export (RGB PNG)
- One RGB PNG per layer with subchannels: `<ProjectName>_Layer_<LayerName>_RGB.png`
- R/G/B channels = subchannels 0/1/2
- 8-bit RGB

#### 3. Foliage Assignment JSON
```json
{
  "version": "3.0",
  "project_name": "MyProject",
  "layers": [
    {
      "layer_id": "uuid-123",
      "layer_name": "Flowers",
      "priority": 5,
      "mask_file": "MyProject_Layer_Flowers.png",
      "rgb_file": "MyProject_Layer_Flowers_RGB.png",
      "subchannels": [
        {
          "index": 0,
          "name": "Sparse Flowers",
          "channel": "R",
          "species": [
            {
              "name": "Daisy_SM",
              "density_multiplier": 0.5,
              "weight": 1.0
            }
          ]
        },
        {
          "index": 1,
          "name": "Dense Flowers",
          "channel": "G",
          "species": [...]
        }
      ]
    }
  ]
}
```

#### 4. Spline Sets JSON
```json
{
  "version": "3.0",
  "spline_sets": [
    {
      "id": "uuid-456",
      "name": "Main Roads",
      "splines": [
        {
          "id": "uuid-789",
          "points": [[x1, y1], [x2, y2], ...],
          "interpolation": "catmull_rom"
        }
      ]
    }
  ]
}
```

---

## UE Plugin Changes (`UE_Plugin/RedAtlasFoliage/`)

### Phase 3 UE Integration

#### 1. RGB Subchannel Sampler
**New Class:** `URedAtlasRGBSampler`

**Functionality:**
- Samples RGB mask texture
- Extracts R/G/B channels as separate probabilities
- Returns subchannel index (0/1/2) based on winning channel

**Algorithm:**
```cpp
// Sample RGB texture at position
FLinearColor RGBSample = SampleTexture(RGBMask, UV);

// Normalize R/G/B as probabilities
float Total = RGBSample.R + RGBSample.G + RGBSample.B;
if (Total == 0) return -1; // No foliage

// Random selection weighted by channel values
float RandValue = FMath::FRand() * Total;
if (RandValue < RGBSample.R) return 0; // Red subchannel
if (RandValue < RGBSample.R + RGBSample.G) return 1; // Green subchannel
return 2; // Blue subchannel
```

#### 2. Layer Configuration
**Updated Struct:** `FRedAtlasLayerConfig`

```cpp
USTRUCT()
struct FRedAtlasLayerConfig
{
    // Grayscale intensity mask (overall layer presence)
    UPROPERTY(EditAnywhere)
    UTexture2D* IntensityMask;

    // RGB subchannel mask (R/G/B = subchannels 0/1/2)
    UPROPERTY(EditAnywhere)
    UTexture2D* SubchannelMask;

    // Per-subchannel foliage types
    UPROPERTY(EditAnywhere)
    TArray<FRedAtlasFoliageType> SubchannelFoliage[3]; // R, G, B

    // Layer priority (for debugging/validation)
    UPROPERTY(VisibleAnywhere)
    int32 Priority;
};
```

#### 3. Spawning Logic
**Updated:** `URedAtlasFoliageSpawner::SpawnFoliageForCell()`

**Algorithm:**
```cpp
1. Sample intensity mask at cell center
2. If intensity == 0, skip cell
3. Sample RGB subchannel mask at cell center
4. Determine winning subchannel (0/1/2) via weighted random
5. Get foliage types for that subchannel
6. For each foliage type:
    a. Calculate density from type + intensity
    b. Generate instances via Poisson disk sampling
    c. Spawn HISM instances
```

---

## Migration Strategy

### Backward Compatibility

**Phase 2.x → Phase 3 Migration:**

1. **Auto-Migration on Project Load:**
   - Detect `version < "3.0"` in JSON
   - Convert old `RuleParameters.custom_masks` to `IntensityLayer` list
   - Map old `SubLayer` to new `Subchannel` model
   - Create default spline set "All Paths" with all splines

2. **Legacy Field Mapping:**
   - `MaskLayer.band_start_px` → `IntensityFieldSource.min_value`
   - `MaskLayer.band_end_px` → `IntensityFieldSource.max_value`
   - `MaskLayer.priority` → `IntensityLayer.priority`
   - `SubLayer` → `Subchannel` (1:1 mapping)

3. **Deprecation Warnings:**
   - Show migration dialog on first load: "Project upgraded to Phase 3"
   - Optionally save backup as `<project>_v2.json`

### Data Integrity

- All existing projects must load and render identically after migration
- Export format remains compatible with UE plugin (extend, don't break)
- Test suite: `test_phase2_to_phase3_migration.py`

---

## Implementation Phases

### Phase 3.1: Core Data Models & Spline Sets (Week 1-2)

**Tasks:**
1. Create new data models:
   - `SplineSet`
   - `IntensityFieldSource`
   - `IntensityLayer`
   - `Subchannel`
2. Update `Project` model with new fields
3. Implement serialization for all new models
4. Create `SplineSetPanel` GUI widget
5. Add spline set visualization to viewport
6. Write unit tests for spline set management

**Deliverable:** Users can group splines into named sets

### Phase 3.2: Intensity Field Sources (Week 3-4)

**Tasks:**
1. Implement field generators:
   - `AltitudeFieldGenerator`
   - `SlopeFieldGenerator`
   - `WaterDistanceFieldGenerator`
2. Create `UnifiedIntensityFieldGenerator` dispatcher
3. Build `IntensityLayerEditorPanel` GUI
4. Add layer creation dialog with source selection
5. Implement layer preview in viewport
6. Write tests for each generator

**Deliverable:** Users can create layers from 4 intensity sources

### Phase 3.3: Layer Compositing & Cookie-Cutting (Week 5-6)

**Tasks:**
1. Implement `LayerCompositor` with priority-based masking
2. Add noise modulation to layers (reuse existing `NoiseGenerator`)
3. Implement Gaussian blur for layer edges
4. Create "Cookie-Cut Outline" viewport mode
5. Add layer reordering UI (drag-and-drop priority)
6. Write compositing tests

**Deliverable:** Layers composite correctly with priority hierarchy

### Phase 3.4: Subchannel Editor (Week 7-8)

**Tasks:**
1. Implement `SubchannelPartitioner`
2. Create `SubchannelEditorDialog` GUI
3. Add threshold sliders with real-time preview
4. Implement primary color overlay visualization
5. Add subchannel naming and color picking
6. Write partitioning tests

**Deliverable:** Users can split layers into 2-3 subchannels visually

### Phase 3.5: Foliage Palette & Assignment (Week 9-10)

**Tasks:**
1. Create `FoliagePalettePanel` GUI
2. Implement drag-and-drop species assignment
3. Add species library editor dialog
4. Update `SpeciesLibrary` for global management
5. Connect assignments to subchannel model
6. Write species assignment tests

**Deliverable:** Users can drag foliage species onto subchannels

### Phase 3.6: Enhanced Export (Week 11-12)

**Tasks:**
1. Update `ExportManager` for new formats:
   - Grayscale intensity PNGs
   - RGB subchannel PNGs
   - Foliage assignment JSON v3.0
2. Add export validation and error reporting
3. Create export preview dialog
4. Write export tests
5. Update documentation

**Deliverable:** All layer/subchannel data exports correctly

### Phase 3.7: UE Plugin Integration (Week 13-14)

**Tasks:**
1. Implement `URedAtlasRGBSampler` in C++
2. Update `FRedAtlasLayerConfig` struct
3. Modify spawning logic for subchannel support
4. Test RGB mask sampling in UE editor
5. Create example UE project with Phase 3 masks
6. Update plugin documentation

**Deliverable:** UE plugin spawns foliage from RGB subchannels

### Phase 3.8: Migration & Polish (Week 15-16)

**Tasks:**
1. Implement Phase 2 → Phase 3 project migration
2. Write migration tests with legacy projects
3. Add migration dialog UI
4. Polish all GUI panels (tooltips, icons, layouts)
5. Create user guide with screenshots
6. Final QA and bug fixes

**Deliverable:** Stable Phase 3 release with full migration support

---

## Testing Strategy

### Unit Tests
- `test_spline_sets.py`: Spline set creation/deletion/assignment
- `test_intensity_fields.py`: All 4 field generators
- `test_layer_compositor.py`: Priority-based compositing
- `test_subchannel_partitioner.py`: Threshold splitting
- `test_phase3_serialization.py`: JSON save/load
- `test_phase2_to_phase3_migration.py`: Backward compatibility

### Integration Tests
- `test_phase3_full_workflow.py`: End-to-end layer creation → export
- `test_phase3_gui.py`: GUI interactions and signals
- `test_ue_integration.py`: Export format → UE plugin import

### Manual Testing Checklist
- [ ] Create layer from each of 4 sources
- [ ] Verify cookie-cutting with overlapping layers
- [ ] Adjust subchannel thresholds and see preview update
- [ ] Drag-and-drop species assignments
- [ ] Export and import into UE plugin
- [ ] Migrate old Phase 2 project and verify identical rendering

---

## Performance Considerations

### Optimization Targets
- **Field generation**: <1s for 4K heightmap
- **Layer compositing**: <2s for 5 layers at 4K
- **Subchannel partitioning**: <0.5s for RGB split
- **Viewport preview**: 60 FPS for real-time updates

### Caching Strategy
- Cache intensity fields until source changes
- Cache composited layers until priority changes
- Cache subchannel RGB until thresholds change
- Invalidation via dirty flags

### Memory Management
- Store fields as float32 (not float64)
- Lazy-load water masks (don't keep in RAM)
- Use NumPy views instead of copies where possible

---

## Known Limitations & Future Work

### Phase 3 Limitations
- Maximum 3 subchannels per layer (RGB constraint)
- No gradient-based intensity sources (e.g., curvature)
- No custom intensity painting tools
- No animation/time-based intensity fields

### Future Enhancements (Phase 4+)
- **Phase 4.1:** Custom intensity painting with brush tools
- **Phase 4.2:** Procedural intensity sources (Voronoi, cellular, etc.)
- **Phase 4.3:** Time-based intensity (seasonal variation)
- **Phase 4.4:** GPU acceleration for real-time preview
- **Phase 4.5:** Multi-heightmap support (tiled landscapes)

---

## Risk Assessment

### High-Risk Areas
1. **Migration complexity**: Phase 2 → Phase 3 data model changes
   - Mitigation: Extensive migration tests, backup original files
2. **Performance**: Real-time preview with multiple layers
   - Mitigation: Aggressive caching, delayed regeneration
3. **UE plugin compatibility**: RGB sampling vs. current system
   - Mitigation: Maintain grayscale export option, plugin feature flag

### Medium-Risk Areas
1. **GUI complexity**: Many new panels and dialogs
   - Mitigation: Incremental UI development, user testing
2. **Export format versioning**: Backward compatibility
   - Mitigation: Version field in JSON, format validators

### Low-Risk Areas
- Spline set management (isolated feature)
- Altitude/slope generators (well-defined algorithms)
- Subchannel partitioning (simple threshold logic)

---

## Success Criteria

Phase 3 is complete when:
1. ✅ All 4 intensity sources work correctly
2. ✅ Layer compositing respects priority and cookie-cuts
3. ✅ Subchannel editor visualizes splits with primary colors
4. ✅ Foliage palette allows drag-and-drop assignments
5. ✅ Export generates RGB PNGs and JSON correctly
6. ✅ UE plugin spawns foliage from RGB subchannels
7. ✅ All Phase 2 projects migrate without errors
8. ✅ All tests pass (unit, integration, manual)
9. ✅ Documentation updated (README, CLAUDE.md, user guide)
10. ✅ Performance meets targets (<2s for 4K compositing)

---

## Documentation Updates

### Files to Update
- `README.md`: Phase 3 features overview
- `CLAUDE.md`: Architecture changes, new data models
- `LANDSCAPE_MATERIAL_SETUP.md`: RGB subchannel usage in UE materials
- `UE_Plugin/README.md`: Phase 3 plugin configuration
- New file: `PHASE3_USER_GUIDE.md` with screenshots

### Example Workflows to Document
1. "Creating a flowers layer from altitude"
2. "Splitting a layer into wet/dry subchannels"
3. "Assigning species to subchannels"
4. "Importing RGB masks into UE landscape material"

---

## Appendix: Data Model Diagram

```
Project
├── name: str
├── heightmap: Heightmap
├── splines: List[Spline]
├── spline_sets: List[SplineSet]
│   └── SplineSet
│       ├── id: str
│       ├── name: str
│       ├── spline_ids: List[str]
│       └── color: Tuple[int, int, int]
├── intensity_layers: List[IntensityLayer]
│   └── IntensityLayer
│       ├── id: str
│       ├── name: str
│       ├── priority: int
│       ├── source: IntensityFieldSource
│       │   ├── type: IntensityFieldType (path/water/altitude/slope)
│       │   ├── spline_set_id: Optional[str]
│       │   ├── water_mask_path: Optional[str]
│       │   ├── min_value: float
│       │   ├── max_value: float
│       │   └── invert: bool
│       ├── noise_layers: List[NoiseLayer]
│       ├── blur_amount: float
│       ├── enabled: bool
│       └── subchannels: List[Subchannel]
│           └── Subchannel
│               ├── name: str
│               ├── color: Tuple[int, int, int]
│               └── species_assignments: List[SpeciesAssignment]
└── species_library: SpeciesLibrary (global)
    └── Species
        ├── name: str
        ├── mesh_path: str
        ├── base_density: float
        ├── scale_range: Tuple[float, float]
        └── rotation_range: Tuple[float, float]
```

---

## Appendix: GUI Layout Mockup

```
┌─────────────────────────────────────────────────────────────────┐
│ File  Edit  View  Tools  Help                          [_][□][X]│
├─────────────────────────────────────────────────────────────────┤
│ ┌─────────────┐ ┌──────────────────────────────┐ ┌─────────────┐
│ │ Spline Sets │ │    Enhanced Map Viewport     │ │   Foliage   │
│ │             │ │                              │ │   Palette   │
│ │ ○ Main Roads│ │   [Heightmap with splines]   │ │             │
│ │ ○ Rivers    │ │                              │ │ Species:    │
│ │ ○ Trails    │ │   [Layer overlay visible]    │ │ • Oak Tree  │
│ │             │ │                              │ │ • Pine Tree │
│ │ [+ New Set] │ │   [Subchannel RGB colors]    │ │ • Grass_SM  │
│ │             │ │                              │ │ • Daisy_SM  │
│ │             │ │   Zoom: 100%  Pos: (512,512) │ │             │
│ └─────────────┘ └──────────────────────────────┘ │ [+ New]     │
│                                                   │ [Edit]      │
│ ┌─────────────────────────────────────────────────┤             │
│ │ Intensity Layers                                │ Assigned:   │
│ │                                                 │ → Oak Tree  │
│ │ ☑ Layer 1: Flowers (Priority: 5)               │   Density:  │
│ │   ├─ Source: Altitude (500m - 1500m)           │   [■■■■□]   │
│ │   ├─ Noise: 2 layers                           │   Weight:   │
│ │   └─ Subchannels: 3 (R/G/B)                    │   [■■■□□]   │
│ │       [Edit Layer] [Edit Subchannels]          └─────────────┘
│ │                                                               │
│ │ ☑ Layer 2: Grass (Priority: 3)                               │
│ │   ├─ Source: Distance from "Main Roads"                      │
│ │   └─ Subchannels: 2 (R/G)                                    │
│ │       [Edit Layer] [Edit Subchannels]                        │
│ │                                                               │
│ │ [+ New Layer]                                                 │
│ └───────────────────────────────────────────────────────────────┤
│ Status: Layer "Flowers" composited (1.2s) | Subchannels: R/G/B │
└─────────────────────────────────────────────────────────────────┘
```

---

## Appendix: Export File Structure

```
exports/
├── MyProject_Layer_Flowers.png           # Grayscale intensity (8/16-bit)
├── MyProject_Layer_Flowers_RGB.png       # RGB subchannels (8-bit)
├── MyProject_Layer_Grass.png
├── MyProject_Layer_Grass_RGB.png
├── MyProject_FoliageAssignments.json     # Phase 3 format
├── MyProject_SplineSets.json             # Spline set export
└── MyProject_Metadata.json               # Generation parameters
```

**FoliageAssignments.json Example:**
```json
{
  "version": "3.0",
  "project_name": "MyProject",
  "layers": [
    {
      "layer_id": "uuid-abc123",
      "layer_name": "Flowers",
      "priority": 5,
      "mask_file": "MyProject_Layer_Flowers.png",
      "rgb_file": "MyProject_Layer_Flowers_RGB.png",
      "source": {
        "type": "altitude",
        "min_value": 500.0,
        "max_value": 1500.0,
        "invert": false
      },
      "subchannels": [
        {
          "index": 0,
          "name": "Sparse Flowers",
          "channel": "R",
          "species": [
            {
              "name": "Daisy_SM",
              "density_multiplier": 0.5,
              "weight": 1.0
            }
          ]
        },
        {
          "index": 1,
          "name": "Medium Flowers",
          "channel": "G",
          "species": [
            {
              "name": "Wildflower_SM",
              "density_multiplier": 1.0,
              "weight": 0.8
            }
          ]
        },
        {
          "index": 2,
          "name": "Dense Flowers",
          "channel": "B",
          "species": [
            {
              "name": "Tulip_SM",
              "density_multiplier": 1.5,
              "weight": 1.0
            }
          ]
        }
      ]
    }
  ]
}
```

---

## End of Phase 3 Plan

**Total Estimated Timeline:** 16 weeks (4 months)

**Dependencies:**
- Phase 2.3 complete ✅
- PySide6 GUI framework
- OpenCV for image processing
- Unreal Engine 5.5+ for plugin

**Next Steps:**
1. Review plan with stakeholders
2. Set up Phase 3 development branch
3. Begin Phase 3.1 implementation (Spline Sets)

**Contact:** For questions or clarifications, refer to CLAUDE.md or project documentation.
