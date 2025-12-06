# Bugfix: Alpha Noise Sensitivity

## Problem

Alpha noise strength was having an exaggerated effect, even at very low values like 0.01. The alpha field appeared highly sensitive to noise, making it difficult to achieve subtle modulation.

## Root Cause

The alpha field was generated in the [0, 1] range by `UnifiedIntensityFieldGenerator.generate_from_source()`, but then directly had noise applied without centering around 0.

**Example scenario:**
- Distance from path with min=0, max=500
- At distance=500 (edge): normalized to 1.0
- With invert=True: becomes 0.0 (should be hidden)
- Noise adds: +0.01 (even at "low" strength)
- Result: 0.01 (now positive, becomes visible!)

The problem is that the binary threshold at exactly 0 made **every pixel near the edge extremely sensitive** to noise, because values like 0.0, 0.001, -0.001 all flip the visibility binary decision.

## Solution

**Center the alpha field around 0** before applying noise: [0, 1] → [-1, +1]

```python
# In intensity_layer_mask_generator.py, line 91-94
# Center alpha field around 0: [0, 1] -> [-1, +1]
# This makes the threshold at 0 meaningful for cookie-cutting
# and reduces sensitivity to small noise values
alpha_field = (alpha_field - 0.5) * 2.0
```

Now the intensity range is:
- **-1.0**: Strongly hidden (far from effect)
- **0.0**: Threshold boundary (exactly at edge)
- **+1.0**: Strongly visible (inside effect)

With centered values:
- At distance=500 (edge): normalized to 1.0 → centered to **+1.0** (strongly visible)
- With invert=True: becomes **-1.0** (strongly hidden)
- Noise adds: +0.01 at strength 0.01
- Result: -0.99 (still strongly negative, remains hidden)

Now noise strength of 0.01 means the boundary can shift by only **0.5%** of the total range (±1.0), making it truly subtle.

## Impact

### Before Fix
- Noise strength 0.01: Massive boundary shift
- Hard to achieve subtle alpha modulation
- Noise appeared "binary" (either huge effect or none)
- Difficult to control alpha edge breakup

### After Fix
- Noise strength 0.01: 0.5% boundary shift
- Smooth control over alpha modulation
- Predictable noise behavior
- Precise control over edge irregularity

## Technical Details

### Alpha Field Pipeline (After Fix)

1. **Generate base field**: [0, 1] from source (path/water/altitude/slope)
2. **Center around 0**: (field - 0.5) * 2.0 → [-1, +1]
3. **Apply noise layers**: additive noise centered at 0 with configurable strength
4. **Threshold at 0**: field > 0 becomes 1.0 (visible), field ≤ 0 becomes 0.0 (hidden)
5. **Visualize**: Store raw field with intensity for cyan contour rendering

### Noise Strength Interpretation

With centered field [-1, +1]:
- **Strength 0.1**: Noise ranges ±0.1 (5% of total range, subtle)
- **Strength 0.5**: Noise ranges ±0.5 (25% of range, moderate)
- **Strength 1.0**: Noise ranges ±1.0 (50% of range, strong)
- **Strength 2.0**: Noise ranges ±2.0 (100% of range, extreme)

The centered range makes strength values intuitive: 1.0 means noise can shift the boundary by the full half-range.

## Files Modified

- `src/core/intensity_layer_mask_generator.py` (lines 91-94): Added centering transformation

## Testing

✅ Noise strength 0.01 now produces subtle edge variations
✅ Noise strength 0.5 produces moderate breakup
✅ Noise strength 1.0 produces strong organic edges
✅ Alpha visualization shows correct boundary with cyan contour
✅ Cookie-cutting still works correctly with threshold at 0

## Related

- See `FEATURE_alpha_visualization.md` for alpha channel visualization
- See `PHASE_3.6_COMPLETE.md` for two-stage intensity pipeline architecture
