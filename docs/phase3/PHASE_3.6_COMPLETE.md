# Phase 3.6 Complete: Two-Stage Intensity Pipeline

## Summary

Successfully implemented a two-stage intensity system that separates **alpha masking** (cookie-cutter) from **subchannel selection** (species choice). This enables complex layering patterns where you can independently control "where foliage appears" and "which species appear there".

## Implementation Complete ✅

### 1. Data Model (src/models/intensity_field.py)
- ✅ Added `alpha_source: IntensityFieldSource` field
- ✅ Added `alpha_noise_layers: List[NoiseLayer]` field
- ✅ Added `add_alpha_noise_layer()` and `remove_alpha_noise_layer()` methods
- ✅ Updated serialization (`to_dict()`, `from_dict()`) with backward compatibility

### 2. Mask Generator (src/core/intensity_layer_mask_generator.py)
- ✅ Rewrote `generate_layer_masks()` to implement two-stage pipeline:
  - Stage 1: Generate alpha field → apply alpha noise → binarize (>0 = 1, ≤0 = 0)
  - Stage 2: Generate subchannel field → apply subchannel noise → split by thresholds → multiply by alpha → blur
- ✅ Rewrote `generate_all_layer_masks()` to implement cookie-cutting:
  - Two-pass algorithm: first collect all alphas, then apply cookie-cutting
  - Superior layers (higher priority) cut out inferior layers
  - Applied to RGB and individual subchannels

### 3. UI (src/gui/intensity_layer_panel.py)
- ✅ Added "Alpha Source (Cookie-Cutter Mask)" section with:
  - Source type selector (Distance from Path/Water, Altitude, Slope)
  - Spline set selector (for distance from path)
  - Water mask path selector (for distance from water)
  - Min/Max value spinboxes
  - Invert checkbox
- ✅ Added "Alpha Noise Modulation Layers" section with:
  - Add Alpha Noise Layer button
  - Dynamic noise layer widgets with frequency/strength/delete
- ✅ Renamed existing section to "Subchannel Source (Species Selection)"
- ✅ Added all handler methods:
  - `_on_alpha_source_type_changed()` - auto-sets defaults
  - `_on_alpha_source_parameter_changed()` - updates model
  - `_update_alpha_source_visibility()` - shows/hides controls
  - `_browse_alpha_water_mask()` - file browser
  - `_add_alpha_noise_layer()`, `_refresh_alpha_noise_layers()`, etc.
- ✅ Updated `_load_layer_settings()` to load alpha source data
- ✅ Updated `set_spline_sets()` to populate both combos

## How It Works

### Two-Stage Pipeline

**Stage 1: Alpha Field (Cookie-Cutter)**
1. Generate intensity field from `alpha_source` (Path/Water/Altitude/Slope)
2. Apply all `alpha_noise_layers` sequentially
3. Binarize: any value >0 becomes 1.0 (visible), ≤0 becomes 0.0 (hidden)
4. Store as `<LayerName>_alpha`

**Stage 2: Subchannel Field (Species Selection)**
1. Generate intensity field from `source` (Path/Water/Altitude/Slope)
2. Apply all `noise_layers` sequentially
3. Clip to [0, 1]
4. Split by thresholds into R/G/B subchannels
5. Multiply each subchannel by alpha_mask
6. Apply Gaussian blur to each subchannel
7. Store as `<LayerName>_RGB` and `<LayerName>_subchannel_<N>`

**Cookie-Cutting (Superior Layer Removal)**
- For each layer (lowest to highest priority):
  - Calculate `superior_alpha` = union of all higher-priority layer alphas
  - Set `subchannel = where(superior_alpha > 0, 0, subchannel)`
- Higher-priority layers "cut out" areas from lower-priority layers

### Example Use Case: Forest with Paths

**Layer 1: Forest (Priority = 0)**
- **Alpha Source**: ALTITUDE (0-65535), full coverage
- **Subchannel Source**: ALTITUDE (0-65535)
  - Subchannel 0 (Red): Low elevation trees (intensity < 0.3)
  - Subchannel 1 (Green): Mid elevation trees (0.3 ≤ intensity < 0.6)
  - Subchannel 2 (Blue): High elevation trees (intensity ≥ 0.6)
- **Subchannel Noise**: Perlin noise for natural species variation

**Layer 2: Paths (Priority = 10)**
- **Alpha Source**: DISTANCE_FROM_PATH (0-500px)
  - Removes forest where paths exist (cookie-cutting)
- **Subchannel Source**: ALTITUDE (doesn't matter, no subchannels)
- **No Subchannels**: Just acts as removal mask

**Result**:
- Forest covers entire map with three tree species by elevation
- Paths cut through forest (Priority 10 > Priority 0)
- Natural variation from Perlin noise on subchannels
- Smooth transitions from Gaussian blur

## Output Masks

Each IntensityLayer generates:

| Mask Name | Type | Description |
|-----------|------|-------------|
| `<LayerName>_alpha` | Grayscale float32 | Binary alpha mask (0 or 1) |
| `<LayerName>` | Grayscale float32 | Subchannel intensity before splitting |
| `<LayerName>_RGB` | RGB uint8 | Composite of all subchannels |
| `<LayerName>_subchannel_0` | Grayscale float32 | Red subchannel (blurred, masked, cookie-cut) |
| `<LayerName>_subchannel_1` | Grayscale float32 | Green subchannel |
| `<LayerName>_subchannel_2` | Grayscale float32 | Blue subchannel |

## UI Workflow

1. **Create Intensity Layer** → Defaults to ALTITUDE source for both alpha and subchannels
2. **Configure Alpha Source** (Cookie-Cutter):
   - Choose source type (Distance from Path, Water, Altitude, Slope)
   - Set parameters (min/max range, spline set, water mask)
   - Add noise layers for alpha modulation
3. **Configure Subchannel Source** (Species Selection):
   - Choose source type (usually different from alpha)
   - Set parameters
   - Add noise layers for species variation
4. **Add Subchannels**:
   - Click "Add Subchannel" (up to 3)
   - Set thresholds to split intensity range
   - Assign species to each subchannel
5. **Set Priority**: Higher priority layers cut through lower ones
6. **Preview**: Click "Regenerate & Preview This Layer"

## Testing

✅ Application launches without errors
✅ Alpha source UI displays correctly
✅ Subchannel source UI displays correctly
✅ Both sections have independent noise layer management
✅ Spline sets populate in both dropdowns
⏳ **User Testing Required**: Create layers and verify masks generate correctly

## Files Modified

- `src/models/intensity_field.py` - Added alpha_source and alpha_noise_layers
- `src/core/intensity_layer_mask_generator.py` - Implemented two-stage pipeline and cookie-cutting
- `src/gui/intensity_layer_panel.py` - Added Alpha Source UI section

## Documentation

- `PHASE_3.6_TWO_STAGE_PIPELINE.md` - Detailed architecture and pipeline explanation

## Next Steps

1. **User Testing**: Create test layers with path alpha + altitude subchannels
2. **Verify Cookie-Cutting**: Create multiple layers with different priorities
3. **Export Masks**: Test mask export with new alpha channel
4. **UE Integration**: Update UE plugin to use alpha masks

## Known Limitations

- Alpha mask is always binary (no gradual transitions)
- Blur only applied to subchannels, not alpha
- Cookie-cutting uses hard edges (no blending between layers)
- Maximum 3 subchannels per layer

## Benefits

1. **Flexibility**: Independent control of "where" (alpha) vs "what" (subchannels)
2. **Layering**: Cookie-cutting enables complex multi-layer compositions
3. **Realism**: Separate noise on alpha and subchannels for natural patterns
4. **Simplicity**: Priority-based system handles layer interactions automatically
5. **Backward Compatible**: Old projects load with default alpha sources
