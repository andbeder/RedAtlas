# Phase 3.6: Two-Stage Intensity Pipeline

## Overview

Implemented a two-stage intensity system that separates alpha masking (cookie-cutter) from subchannel selection (species choice). This allows complex patterns like:
- **Forest with paths**: Alpha = inverted distance from path, Subchannel = altitude
- **Coastal vegetation**: Alpha = distance from water, Subchannel = slope
- **Elevation zones**: Alpha = altitude range, Subchannel = perlin noise variation

## Architecture

### Two-Stage Pipeline

```
For each IntensityLayer (sorted by priority):

  STAGE 1: Alpha Field (Cookie-Cutter)
  ├─ Generate from alpha_source (Distance/Water/Altitude/Slope)
  ├─ Apply alpha_noise_layers
  ├─ Binarize: >0 = visible (1.0), ≤0 = hidden (0.0)
  └─ Store as "<LayerName>_alpha"

  STAGE 2: Subchannel Field (Species Selection)
  ├─ Generate from source (Distance/Water/Altitude/Slope)
  ├─ Apply noise_layers
  ├─ Split by thresholds into R/G/B subchannels
  ├─ Multiply each subchannel × alpha_mask
  ├─ Apply Gaussian blur to each subchannel
  └─ Store as "<LayerName>_RGB" and "<LayerName>_subchannel_<N>"

  COOKIE-CUTTING (Superior Layer Removal)
  └─ For each higher-priority layer with alpha > 0:
      Set current layer's subchannels = 0 at those pixels
```

### Data Model Changes

**IntensityLayer** (src/models/intensity_field.py):
```python
@dataclass
class IntensityLayer:
    # Alpha field (cookie-cutter)
    alpha_source: IntensityFieldSource  # NEW
    alpha_noise_layers: List[NoiseLayer]  # NEW

    # Subchannel field (species selection)
    source: IntensityFieldSource  # Existing
    noise_layers: List[NoiseLayer]  # Existing

    # Subchannel configuration
    subchannels: List[Subchannel]
    subchannel_thresholds: List[float]
    blur_amount: float  # Applied to subchannels only

    # Layer settings
    priority: int
    enabled: bool
```

**New Methods**:
- `add_alpha_noise_layer()` - Add noise to alpha field
- `remove_alpha_noise_layer(index)` - Remove alpha noise layer

**Serialization**:
- Added `alpha_source` and `alpha_noise_layers` to `to_dict()`
- Added backward compatibility in `from_dict()` (defaults to ALTITUDE source)

### Mask Generator Changes

**intensity_layer_mask_generator.py**:

**generate_layer_masks()** - Rewrote to implement two-stage pipeline:
1. Generate alpha field from `alpha_source`
2. Apply `alpha_noise_layers`
3. Binarize alpha (>0 = 1.0, ≤0 = 0.0)
4. Generate subchannel field from `source`
5. Apply `noise_layers`
6. Split into R/G/B subchannels
7. Multiply each subchannel by alpha_mask
8. Apply Gaussian blur to subchannels
9. Return grayscale, RGB, and individual subchannel masks

**generate_all_layer_masks()** - Implements cookie-cutting:
1. Process layers twice:
   - **First pass** (highest→lowest): Extract all alpha masks
   - **Second pass** (lowest→highest): Apply cookie-cutting
2. For each layer:
   - Calculate `superior_alpha` = union of all higher-priority alphas
   - Generate layer masks
   - Apply cookie-cutting: `subchannel = where(superior_alpha > 0, 0, subchannel)`
3. Return combined dictionary of all masks

**Cookie-Cutting Logic**:
```python
# Calculate superior alpha (layers with priority > current)
superior_alpha = np.zeros(resolution)
for other_layer in sorted_layers:
    if other_layer.priority > layer.priority:
        superior_alpha = np.maximum(superior_alpha, other_layer.alpha_mask)

# Apply to subchannels
subchannel_masked = np.where(superior_alpha > 0, 0.0, subchannel)
```

## Output Masks

Each IntensityLayer generates:

| Mask Name | Format | Description |
|-----------|--------|-------------|
| `<LayerName>_alpha` | Grayscale float32 | Binary alpha mask (0 or 1) |
| `<LayerName>` | Grayscale float32 | Subchannel intensity before splitting |
| `<LayerName>_RGB` | RGB uint8 | Composite of all subchannels (if subchannels exist) |
| `<LayerName>_subchannel_0` | Grayscale float32 | Red subchannel (blurred, alpha-masked, cookie-cut) |
| `<LayerName>_subchannel_1` | Grayscale float32 | Green subchannel (blurred, alpha-masked, cookie-cut) |
| `<LayerName>_subchannel_2` | Grayscale float32 | Blue subchannel (blurred, alpha-masked, cookie-cut) |

## Example Use Case: Forest with Paths

**Layer 1: Forest (Priority = 0)**
- **Alpha Source**: ALTITUDE (0-65535), inverted
  - Result: Full coverage except where altitude-based removal occurs
- **Subchannel Source**: ALTITUDE (0-65535)
  - Threshold 1: 0.3 (low elevation trees)
  - Threshold 2: 0.6 (mid elevation trees)
  - Threshold 3: >0.6 (high elevation trees)
- **Noise**: Perlin noise on subchannels for natural variation

**Layer 2: Paths (Priority = 10)**
- **Alpha Source**: DISTANCE_FROM_PATH (0-500px)
  - Result: Removes forest where paths exist
- **Subchannel Source**: ALTITUDE (doesn't matter, no subchannels)
- **No Subchannels**: Just removes coverage

**Result**:
- Forest covers entire map with altitude-based species
- Paths cookie-cut through forest (Priority 10 > Priority 0)
- Three tree types based on elevation thresholds
- Natural variation from Perlin noise

## Files Modified

### Backend
- `src/models/intensity_field.py` - Added `alpha_source` and `alpha_noise_layers` fields
- `src/core/intensity_layer_mask_generator.py` - Implemented two-stage pipeline and cookie-cutting

### UI (TODO - Next Step)
- `src/gui/intensity_layer_panel.py` - Add Alpha Source section with:
  - Source type dropdown
  - Source parameters (spline set, water mask, min/max, invert)
  - Add/Remove Alpha Noise Layer buttons
  - Frequency/Strength sliders for each alpha noise layer

## Testing Checklist

- [ ] Create intensity layer with altitude alpha and altitude subchannels
- [ ] Add noise to alpha field - verify binary masking works
- [ ] Add noise to subchannel field - verify species variation
- [ ] Create second layer with higher priority - verify cookie-cutting
- [ ] Export masks - verify alpha, RGB, and subchannel files
- [ ] Load project - verify backward compatibility with old projects

## Benefits

1. **Flexibility**: Separate control of "where" (alpha) vs "what" (subchannels)
2. **Layering**: Cookie-cutting allows complex multi-layer compositions
3. **Realism**: Independent noise on alpha and subchannels creates natural patterns
4. **Simplicity**: No need for complex masking logic - just set priorities
5. **Backward Compatible**: Old projects load with default alpha source

## Next Steps

1. Update `intensity_layer_panel.py` UI to add Alpha Source section
2. Test with real heightmap and multiple layers
3. Export and verify in Unreal Engine plugin
4. Document workflow in CLAUDE.md
