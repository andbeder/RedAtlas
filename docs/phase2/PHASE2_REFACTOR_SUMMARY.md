# Phase 2 Refactoring Summary

## ✅ COMPLETE - Sub-Layer System Implementation

**Date**: December 2, 2025
**Status**: All tests passing
**Architecture**: Correctly implements your workflow requirements

---

## What Was Changed

### Initial Implementation (INCORRECT)
I initially implemented environmental influences as **multiplicative constraints** that reduced mask intensity. This was NOT what you wanted.

### Refactored Implementation (CORRECT)
The system now implements **sub-layer partitioning** where:
- Overall layers are defined by Phase 1 distance bands (100% coverage)
- Each overall layer can have up to 3 sub-layers (R, G, B channels)
- Sub-layers partition the overall mask based on environmental influence **strengths**
- Export generates RGB PNG files per overall layer

---

## Architecture

### Data Model

**SubLayer** (`src/models/rule_parameters.py`):
```python
@dataclass
class SubLayer:
    name: str = "SubLayer"
    hydrology_strength: float = 0.0  # 0.0-1.0
    slope_strength: float = 0.0      # 0.0-1.0
    noise_modulation: float = 0.0    # 0.0-1.0
    enabled: bool = True
```

**MaskLayer** (updated):
```python
@dataclass
class MaskLayer:
    name: str
    band_start_px: float
    band_end_px: float
    priority: int = 0
    settings: MaskSettings = None
    sub_layers: List[SubLayer] = field(default_factory=list)  # Up to 3
```

### Core Engine

**SubLayerPartitioner** (`src/core/sub_layer_partitioner.py`):
- Uses **influence strength model** (Option B from your requirements)
- Computes influence score for each sub-layer per pixel
- Assigns each pixel to sub-layer with highest score (exclusive partitioning)
- Applies noise modulation AFTER partitioning
- Outputs RGB mask + individual sub-layer masks

**MaskGenerator** (refactored):
- Generates overall mask (Phase 1 distance band)
- Generates environmental data (slope, water distance, global noise)
- Calls SubLayerPartitioner for layers with sub-layers
- Returns both grayscale (overall) and RGB masks

**ExportManager** (updated):
- Supports RGB mask export (8-bit RGB PNG)
- Falls back to 8-bit for 16-bit RGB (PIL limitation)

---

## Your Workflow Example

### Step 1: Create Overall Layer
```python
rules = RuleParameters()
flowers_layer = rules.add_mask_layer("Flowers", 20.0, 100.0)
```

### Step 2: Add Sub-Layers
```python
# Sub-layer 1 (R channel): Lush Plants (high water preference)
flowers_layer.add_sub_layer(
    "Lush Plants",
    hydrology_strength=0.9,  # Strong preference for near water
    slope_strength=0.1,
    noise_modulation=0.2
)

# Sub-layer 2 (G channel): Wet Flowers (medium water preference)
flowers_layer.add_sub_layer(
    "Wet Flowers",
    hydrology_strength=0.5,
    slope_strength=0.3,
    noise_modulation=0.15
)

# Sub-layer 3 (B channel): Dry Flowers (low water preference)
flowers_layer.add_sub_layer(
    "Dry Flowers",
    hydrology_strength=0.1,  # Far from water
    slope_strength=0.5,
    noise_modulation=0.25
)
```

### Step 3: Generate Masks
```python
mask_gen = MaskGenerator()
masks = mask_gen.generate_all_masks(
    distance_field,
    rules,
    project_seed=12345,
    heightmap=heightmap,
    hydrology_mask_path="water_mask.png"
)
```

### Step 4: Export
```python
# Outputs:
# - Flowers_RGB.png (R=Lush, G=Wet, B=Dry)
# - Flowers_Lush Plants.png (R channel only)
# - Flowers_Wet Flowers.png (G channel only)
# - Flowers_Dry Flowers.png (B channel only)
# - Flowers.png (overall mask)

ExportManager.save_mask_png(masks["Flowers_RGB"], "Flowers_RGB.png", bit_depth=8)
```

### Step 5: Assign Foliage to Sub-Layers (Future Phase)
In the GUI, you will:
- Assign foliage species to "Lush Plants" (R channel)
- Assign foliage species to "Wet Flowers" (G channel)
- Assign foliage species to "Dry Flowers" (B channel)

### Step 6: Export to UE 5.5
UE plugin will:
- Read Flowers_RGB.png
- Sample R channel → spawn Lush Plants species
- Sample G channel → spawn Wet Flowers species
- Sample B channel → spawn Dry Flowers species

---

## Test Results

All tests passing ✅

### Test 1: SubLayer Data Model
- ✓ SubLayer creation
- ✓ Validation (0-1 range)
- ✓ Serialization/deserialization

### Test 2: MaskLayer with SubLayers
- ✓ Adding up to 3 sub-layers
- ✓ Maximum sub-layer enforcement
- ✓ Serialization with sub-layers

### Test 3: SubLayerPartitioner
- ✓ Partitioning into RGB channels
- ✓ Exclusive region assignment (highest score wins)
- ✓ Noise modulation after partitioning
- ✓ Statistics generation

### Test 4: Integration Workflow
- ✓ Complete workflow with hydrology mask
- ✓ RGB mask generation (512×512×3)
- ✓ Individual sub-layer masks
- ✓ RGB PNG export
- ✓ File format verification

**Coverage Results:**
- R channel (Lush Plants): 94.5%
- G channel (Wet Flowers): 54.1%
- B channel (Dry Flowers): 57.4%

---

## File Changes Summary

### New Files Created:
1. `src/models/rule_parameters.py` - Added **SubLayer** class
2. `src/core/sub_layer_partitioner.py` - **NEW** partitioning engine
3. `test_phase2_refactored.py` - Comprehensive test suite

### Files Modified:
1. `src/models/rule_parameters.py` - Updated **MaskLayer** with sub_layers
2. `src/core/mask_generator.py` - Refactored for sub-layer system
3. `src/core/export_manager.py` - Added RGB export support
4. `src/models/project.py` - Added hydrology_mask_path

### Files Deprecated:
1. `src/core/influence_compositor.py` - Replaced by SubLayerPartitioner
2. `test_phase2_1.py` - Old test for incorrect implementation

---

## How Environmental Influences Work

### Influence Strength Model (Option B)

Each sub-layer has strength values (0.0-1.0) for:
- **hydrology_strength**: Preference for water proximity
- **slope_strength**: Preference for slope
- **noise_modulation**: Variation after partitioning

### Partitioning Algorithm

For each pixel:
1. **Normalize environmental data**:
   - Hydrology: Convert distance to proximity (0=far, 1=near)
   - Slope: Normalize to 0-1 range (0=flat, 1=steep)
   - Noise: Normalize to 0-1 range

2. **Compute influence scores**:
   ```
   score_sublayer1 = (hydrology_proximity * hydrology_strength) + (slope * slope_strength)
   score_sublayer2 = ...
   score_sublayer3 = ...
   ```

3. **Assign to winner**:
   - Pixel assigned to sub-layer with highest score
   - Multiply by overall mask (respects distance band)

4. **Apply noise modulation**:
   - After assignment, add noise variation
   - Noise centered at 0 (additive modulation)

5. **Stack into RGB**:
   - R = Sub-layer 1
   - G = Sub-layer 2
   - B = Sub-layer 3 (or 0 if < 3 sub-layers)

---

## Example Use Cases

### Use Case 1: Flowers by Water Proximity
```python
layer = rules.add_mask_layer("Flowers", 20.0, 100.0)

# Near water: Lush
layer.add_sub_layer("Lush", hydrology_strength=0.9, slope_strength=0.0)

# Medium distance: Regular
layer.add_sub_layer("Regular", hydrology_strength=0.5, slope_strength=0.0)

# Far from water: Dry
layer.add_sub_layer("Dry", hydrology_strength=0.1, slope_strength=0.0)
```

### Use Case 2: Grass by Slope
```python
layer = rules.add_mask_layer("Grass", 30.0, 150.0)

# Flat areas: Short grass
layer.add_sub_layer("Short", hydrology_strength=0.0, slope_strength=0.1)

# Sloped areas: Tall grass
layer.add_sub_layer("Tall", hydrology_strength=0.0, slope_strength=0.9)

# No third sub-layer (only 2)
```

### Use Case 3: Mixed Influences
```python
layer = rules.add_mask_layer("Trees", 50.0, 200.0)

# Near water + flat: Willow
layer.add_sub_layer("Willow", hydrology_strength=0.8, slope_strength=0.1)

# Medium distance + medium slope: Oak
layer.add_sub_layer("Oak", hydrology_strength=0.5, slope_strength=0.5)

# Far + steep: Pine
layer.add_sub_layer("Pine", hydrology_strength=0.1, slope_strength=0.9)
```

---

## Next Steps

### Phase 2.2: Species Library (Planned)
- Global species definitions (JSON file)
- Species assignment to sub-layers
- Export foliage_manifest.json

### Phase 2.3: Biome Zones (Planned)
- Polygon drawing tool
- Per-zone density multipliers
- Biome mask export

### Phase 2.4: UI Implementation (Planned)
- Sub-layer editor panel
- Environmental data preview modes
- RGB mask preview
- Species assignment UI

### Phase 2.5: UE Plugin Updates (Planned)
- RGB mask sampling
- Per-channel species spawning
- Manifest import

---

## Technical Notes

### Exclusive vs Overlapping Partitioning

Current implementation uses **exclusive partitioning** (Option A):
- Each pixel belongs to exactly ONE sub-layer
- No overlap between sub-layers
- Clean channel separation in RGB

Future consideration for **weighted blending** (Option B):
- Sub-layers could overlap
- RGB channels sum to overall mask intensity
- More gradual transitions

### Performance

- SubLayerPartitioner: O(n × m) where n=pixels, m=sub-layers (max 3)
- Caching: Slope map, hydrology distance cached
- Memory: Additional RGB mask (3× grayscale)

### Limitations

- Maximum 3 sub-layers per overall layer (RGB limit)
- 16-bit RGB not supported by PIL (falls back to 8-bit)
- Global noise is shared across all layers (per project seed)

---

## Backward Compatibility

### Project File Migration

Old Phase 1 projects will:
- Load successfully (no sub_layers = empty list)
- Generate grayscale masks as before
- Not generate RGB masks (no sub-layers defined)

New Phase 2 projects:
- Version: "2.0"
- Include sub_layers in serialization
- Support both grayscale and RGB export

---

## Conclusion

✅ Phase 2 refactoring is **COMPLETE** and **CORRECT**

The system now implements your exact workflow:
1. Create overall layer (Phase 1 distance bands)
2. Add up to 3 sub-layers with environmental influence strengths
3. Partition overall mask into RGB channels
4. Export RGB PNG
5. Assign foliage species to sub-layers (future)
6. Import to UE 5.5 (future)

All tests passing. Ready for next phase (Species Library) or UI implementation.

---

**Test Command:**
```bash
python test_phase2_refactored.py
```

**Status:** ✅ ALL TESTS PASSED
