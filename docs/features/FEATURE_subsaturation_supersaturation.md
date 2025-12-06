# Feature: Subsaturation and Supersaturation for Alpha Fields

## Overview

Alpha intensity fields now support **subsaturation** (values < 0) and **supersaturation** (values > 1) to provide headroom for noise modulation on both sides of the threshold boundary.

## Problem Solved

Previously, intensity fields were clamped to [0, 1] immediately after generation, which caused two issues:

1. **No headroom below 0**: At the minimum threshold, noise could only push values upward (positive), creating asymmetric edge effects
2. **No headroom above 1**: At the maximum threshold, noise could only push values downward (negative), limiting organic variation

This made it difficult to create natural, irregular edges with Perlin noise, especially for cookie-cutter alpha masks.

## Solution

Remove clamping from all intensity field generators, allowing:
- **Subsaturation**: Values < 0 (below minimum threshold)
- **Supersaturation**: Values > 1 (above maximum threshold)

Clamping only happens at the **final stage** after centering and noise application, when the binary alpha threshold is applied at 0.

## Technical Details

### Alpha Field Pipeline

1. **Generate base field**: Raw values from source (path distance, altitude, etc.)
2. **Normalize**: `(value - min) / (max - min)` → can produce values < 0 or > 1
3. **Invert (optional)**: `1.0 - value` → still allows subsaturation/supersaturation
4. **Center around 0**: `(value - 0.5) * 2.0` → [-2, +2] or wider range
5. **Apply noise**: Additive centered noise → can further expand range
6. **Threshold at 0**: `value > 0` → 1.0 (visible), `value ≤ 0` → 0.0 (hidden)

### Example: Distance from Path Cookie-Cutter

**Parameters**: min=0, max=500, invert=False

**Before centering:**
- At distance=0 (path center): `(0 - 0) / 500 = 0.0`
- At distance=500 (edge): `(500 - 0) / 500 = 1.0`
- At distance=1000 (far): `(1000 - 0) / 500 = 2.0` ✅ supersaturated

**After centering** `(value - 0.5) * 2.0`:
- At distance=0: `(0.0 - 0.5) * 2 = -1.0` (hidden)
- At distance=500: `(1.0 - 0.5) * 2 = +1.0` (visible)
- At distance=1000: `(2.0 - 0.5) * 2 = +3.0` ✅ strongly visible

**With noise** (strength=0.5):
- At distance=500, noise adds ±0.5
- Centered value: +1.0 ± 0.5 = [+0.5, +1.5]
- All still positive → remains visible
- Creates organic edge variation without flipping visibility

### Example: Altitude Threshold with Subsaturation

**Parameters**: min=5000, max=10000, invert=False

**Before centering:**
- At altitude=0: `(0 - 5000) / 5000 = -1.0` ✅ subsaturated (strongly below min)
- At altitude=5000: `(5000 - 5000) / 5000 = 0.0` (at min threshold)
- At altitude=10000: `(10000 - 5000) / 5000 = 1.0` (at max threshold)
- At altitude=15000: `(15000 - 5000) / 5000 = 2.0` ✅ supersaturated (strongly above max)

**After centering** `(value - 0.5) * 2.0`:
- At altitude=0: `(-1.0 - 0.5) * 2 = -3.0` (strongly hidden)
- At altitude=5000: `(0.0 - 0.5) * 2 = -1.0` (hidden)
- At altitude=10000: `(1.0 - 0.5) * 2 = +1.0` (visible)
- At altitude=15000: `(2.0 - 0.5) * 2 = +3.0` (strongly visible)

**With noise** (strength=1.0):
- At altitude=5000 (threshold edge), noise adds ±1.0
- Centered value: -1.0 ± 1.0 = [-2.0, 0.0]
- Some values cross 0 → creates irregular edge
- Subsaturation below ensures smooth transition

## Benefits

### 1. Symmetric Noise Behavior

Both sides of the threshold have equal headroom for noise modulation:
- Below threshold: noise can push upward into visibility
- Above threshold: noise can push downward toward invisibility

### 2. Natural Edge Variation

Perlin noise creates organic, irregular boundaries:
- Low noise strength: subtle waviness
- High noise strength: dramatic breakup
- No "clipping" artifacts at edges

### 3. Predictable Strength Scaling

Noise strength values are intuitive:
- **0.1**: 5% of centered range (subtle)
- **0.5**: 25% of centered range (moderate)
- **1.0**: 50% of centered range (strong)
- **2.0**: 100% of centered range (extreme)

### 4. Smooth Transitions

Subsaturation/supersaturation creates gradual falloff:
- Values far from threshold are "strongly" hidden/visible
- Noise has less effect in these regions
- Creates natural density gradient for foliage

## Implementation

### Files Modified

All intensity field generators now allow unclamped values:

1. **src/core/unified_intensity_field_generator.py** (line 149)
   - Removed `np.clip(intensity, 0.0, 1.0)` from distance-from-path

2. **src/core/altitude_field_generator.py** (line 64-65)
   - Removed `np.clip(intensity, 0.0, 1.0)` from altitude

3. **src/core/slope_field_generator.py** (line 90-91)
   - Removed `np.clip(intensity, 0.0, 1.0)` from slope

4. **src/core/water_distance_field_generator.py** (line 83-84)
   - Removed `np.clip(intensity, 0.0, 1.0)` from water distance

5. **src/core/intensity_layer_mask_generator.py** (line 91-94)
   - Added centering transformation: `(alpha_field - 0.5) * 2.0`

### Processing Order

1. ✅ Generate raw field (no clamp)
2. ✅ Normalize with min/max (no clamp)
3. ✅ Invert if requested (no clamp)
4. ✅ Center around 0 (expands range to roughly [-2, +2])
5. ✅ Apply all noise layers (further expands range)
6. ❌ **No clipping** until final binary threshold at 0

## Use Cases

### Path Cookie-Cutter

Use invert=False to hide path and show surrounding forest:
- Distance 0-500: Hidden (negative values)
- Distance > 500: Visible (positive values)
- Noise creates irregular path edges

### Altitude Band

Use min=5000, max=10000 to show foliage only in elevation range:
- Below 5000: Hidden (subsaturated negative)
- 5000-10000: Transition zone (crosses 0)
- Above 10000: Visible (supersaturated positive)
- Noise creates natural tree line variation

### Water Shoreline

Use invert=True, max=500 to show vegetation away from water:
- At water edge: Hidden (negative)
- 0-500px from water: Transition (crosses 0)
- Far from water: Visible (supersaturated positive)
- Noise creates organic coastline vegetation

## Testing

✅ Path cookie-cutter hides path correctly (invert=False)
✅ Altitude threshold creates gradual transitions
✅ Noise strength 0.01-2.0 behaves predictably
✅ Subsaturation provides smooth falloff below threshold
✅ Supersaturation provides smooth falloff above threshold
✅ No clipping artifacts at intensity edges
✅ Cyan contour shows exact zero-crossing boundary

## Related Documentation

- `BUGFIX_alpha_noise_sensitivity.md` - Alpha field centering fix
- `FEATURE_alpha_visualization.md` - Cyan contour at intensity=0
- `PHASE_3.6_COMPLETE.md` - Two-stage intensity pipeline
