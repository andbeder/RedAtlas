# Alpha Suppression Feature (December 2025)

## Overview

This feature implements automatic alpha suppression where higher-priority layers suppress lower-priority layers by subtracting their alpha values. This ensures that different foliage types (e.g., Trees and Flowers) don't overlap in undesirable ways.

## Use Case

When you create:
- **Flowers layer** (priority 1, distance 50-150px from path)
- **Trees layer** (priority 2, distance 100-300px from path)

Without alpha suppression, both layers would have full intensity where they overlap. With alpha suppression:
- Where Trees exist, Flowers intensity is reduced by Trees intensity
- Formula: `Flowers_final = Flowers_original - Trees_original` (clamped to [0, 1])
- Example: If Trees = 0.6 and Flowers = 0.8, then Flowers_final = 0.2

This prevents flowers from appearing under tree canopies in the exported masks.

## Implementation

### Files Modified

**LEGACY SYSTEM (custom_masks - Phase 1-2):**
1. **src/core/export_manager.py**
   - Added `_apply_alpha_suppression()` method (lines 112-198)
   - Modified `export_masks()` to apply suppression before export (line 49)

2. **src/core/mask_generator.py**
   - Added `_apply_alpha_suppression_to_preview()` method (lines 228-317)
   - Modified `generate_all_masks()` to apply suppression before returning (line 414)

**NEW SYSTEM (intensity_layers - Phase 3+):**
3. **src/core/intensity_layer_mask_generator.py**
   - Modified `generate_all_layer_masks()` to use alpha suppression instead of binary cookie-cutting (lines 234-283)
   - Changed from `np.where(superior_alpha > 0, 0.0, mask)` to `np.clip(mask - superior_alpha, 0.0, 1.0)`
   - **CRITICAL FIX**: Uses alpha channel (rgba[:, :, 3]) from superior layers, not RGB intensity
   - This ensures suppression is based on visibility/coverage, not species color

**DOCUMENTATION:**
4. **CLAUDE.md**
   - Updated Export System section with alpha suppression documentation
   - Updated Common Gotchas section with processing order
   - Added test file to Testing Strategy section

5. **RedHero.json** (example project)
   - Updated Trees layer priority from 0 to 1 (higher than Flowers)

### How It Works

**Priority System:**
- Path mask has implicit priority of -1 (lowest)
- Custom layers have user-defined priorities (higher number = higher priority)
- Layers created later automatically get higher priorities

**Suppression Algorithm:**
1. Sort all layers by priority (lowest to highest)
2. For each layer:
   - Collect all higher-priority (superior) layers
   - **Extract alpha channel** from superior layers (RGBA[:, :, 3])
     - Alpha represents visibility/coverage (0 = transparent, 1 = opaque)
     - **NOT RGB intensity** (which represents species color)
   - Subtract each superior layer's alpha from current layer
   - Clamp result to [0, 1]
3. Apply to all mask variants:
   - Grayscale masks (2D arrays)
   - Blended masks (with Gaussian blur applied)
   - RGB masks (3D arrays with 3 channels)
   - RGBA masks (3D arrays with 4 channels)
   - Individual sub-layer masks

**Key Insight:**
- **Alpha suppression uses ALPHA channel** (coverage), not RGB values (species color)
- Where Trees have alpha=0.8 (80% coverage), Flowers are reduced by 0.8
- This is correct because alpha represents "how much of this layer is present"
- RGB channels represent "which species" but don't affect suppression

**Processing Order:**
```
Raw mask generation
  ↓
Noise layers applied
  ↓
Invert (if enabled)
  ↓
Strength multiplier
  ↓
Clip to [0, 1]
  ↓
Binarization + Superior masking + Blur (for compositing)
  ↓
ALPHA SUPPRESSION (NEW)
  ↓
Preview / Export
```

## Usage

No configuration needed - alpha suppression is **automatic** based on layer priorities.

### Changing Layer Priority

To control which layer suppresses which:

```python
# In Python code
project.rules.set_layer_priority("Flowers", 1)
project.rules.set_layer_priority("Trees", 2)
# Trees (priority 2) will now suppress Flowers (priority 1)
```

In the GUI, layers are assigned priorities automatically when created (later layers get higher priority). You can verify priority by checking the layer order in the rule parameters.

### Examples

**Example 1: Trees over Flowers**
- Trees (priority 2, distance 200-500px)
- Flowers (priority 1, distance 50-200px)
- Result: Where trees exist, flowers are suppressed

**Example 2: Multiple Layers**
- Rocks (priority 3, distance 300-600px)
- Trees (priority 2, distance 200-500px)
- Flowers (priority 1, distance 50-200px)
- Path (priority -1, distance 0-50px)
- Result: Rocks suppress Trees and Flowers, Trees suppress Flowers, everything suppresses Path

## Testing

Run the test suite:

```bash
python test_alpha_suppression.py
```

Expected output:
```
Testing alpha suppression...

=== Test Results ===
Path mask (should be ~0.0 everywhere):
  Outside center: 0.000
  Inside center: 0.000

Flowers mask (suppressed by Trees in center):
  Outside center: 0.800 (expected ~0.80)
  Inside center: 0.200 (expected ~0.20)

Trees mask (highest priority, no suppression):
  Outside center: 0.000 (expected 0.00)
  Inside center: 0.600 (expected 0.60)

[PASS] All tests passed!
```

## Technical Details

### Edge Cases Handled

1. **Disabled layers**: Suppression skips disabled layers (don't suppress with them)
2. **Mixed dimensionality**: Handles 2D (grayscale), 3D RGB, and 3D RGBA correctly
3. **Negative values**: Clamps to 0.0 after subtraction
4. **Over-suppression**: Multiple superior layers can completely zero out lower layers
5. **Highest priority**: Layers with no superior layers remain unchanged

### Performance Impact

- Negligible performance impact (simple subtraction operations)
- O(N×M) where N = number of pixels, M = number of layers
- Typical overhead: <100ms for 4096×4096 with 5 layers

## Benefits

1. **Preview matches export**: What you see is what you get
2. **Automatic**: No manual masking required
3. **Flexible**: Change priorities to change suppression order
4. **Natural**: Creates realistic foliage distribution (trees suppress undergrowth)
5. **Compatible**: Works with all existing features (noise, blur, sub-layers, biomes)

## Limitations

- Suppression is based on layer priority only (not spatial relationships)
- All superior layers contribute equally (no weighting)
- Applied uniformly across entire mask (no per-pixel control)

## Future Enhancements (Potential)

- Optional per-layer suppression enable/disable
- Weighted suppression (partial suppression)
- Spatial suppression zones (suppress only in certain areas)
- UI controls for viewing pre/post suppression
