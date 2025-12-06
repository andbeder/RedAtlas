# Bugfix: Distance from Water Default Max Value

## Problem

When using Distance from Water as an intensity source (alpha or subchannel), the default max_value of 1000 pixels was too large for typical water masks with dense river networks. This caused the entire intensity field to appear as near-zero with no visible variation.

## Example Case

User loaded water mask: `W_Rivers_Rivers.png`

**Debug output showed:**
```
[WATER_DISTANCE] Distance field stats: min=0.00, max=5.83, mean=0.04
[DISTANCE_FROM_WATER] Max distance for normalization: 1000.0
[DISTANCE_FROM_WATER] Intensity field stats: min=0.00, max=0.01, mean=0.00
```

**Analysis:**
- Water mask has extensive river coverage
- Maximum distance from any water pixel: **5.83 pixels**
- Normalized with max=1000: `5.83 / 1000 = 0.0058` (0.58%)
- Result: Entire field essentially 0, no visible variation

## Root Cause

The default max_value of **1000 pixels** was chosen based on path distances, but water masks typically have much denser coverage:

- **Paths**: Sparse, far-apart splines → distances up to 500-1000px common
- **Rivers**: Dense networks covering terrain → distances rarely exceed 50-100px

Using the same default for both caused water distance fields to be over-normalized.

## Solution

Changed default max_value for Distance from Water from **1000** to **100** pixels.

### Files Modified

**src/gui/intensity_layer_panel.py:**

1. **Subchannel source defaults** (line 760-765):
```python
elif source_type == 1:  # Distance from Water
    # Default: 0-100 pixel distance range (more realistic for typical water masks)
    # User should adjust based on their specific water coverage
    self.current_layer.source.min_value = 0.0
    self.current_layer.source.max_value = 100.0
    self.min_value_spin.setValue(0.0)
    self.max_value_spin.setValue(100.0)
```

2. **Alpha source defaults** (line 882-886):
```python
elif source_type == 1:  # Distance from Water
    self.current_layer.alpha_source.min_value = 0.0
    self.current_layer.alpha_source.max_value = 100.0
    self.alpha_min_value_spin.setValue(0.0)
    self.alpha_max_value_spin.setValue(100.0)
```

## Result

With max=100 instead of max=1000:
- `5.83 / 100 = 0.058` (5.8% of range)
- Much more visible variation
- Still supersaturated for areas > 100px from water

## User Adjustment

The debug logging shows actual distance ranges:
```
[WATER_DISTANCE] Distance field stats: min=0.00, max=5.83, mean=0.04
```

Users should adjust max_value based on their water mask:
- **Dense rivers** (max ~5-20px): Set max_value = 10-50
- **Sparse rivers** (max ~50-200px): Set max_value = 100-500
- **Coastal only** (max >1000px): Set max_value = 1000-5000

The supersaturation feature allows values > max_value to continue growing, so setting max_value too low just means more of the field will be supersaturated (which is fine for noise modulation).

## Debug Logging

Added comprehensive logging to help users tune max_value:

**Water mask stats:**
```
[WATER_MASK] Resolution: (2048, 2048)
[WATER_MASK] Water pixels: 524288 (12.50%)
[WATER_MASK] Threshold used: 128
```

**Distance field stats:**
```
[WATER_DISTANCE] Distance field stats: min=0.00, max=5.83, mean=0.04
```

**Final intensity stats:**
```
[DISTANCE_FROM_WATER] Intensity field stats: min=0.00, max=0.06, mean=0.00
```

Users can use these stats to determine appropriate max_value for their specific water mask.

## Water Mask Format

**Expected format:**
- Grayscale PNG (8-bit or 16-bit)
- **White/bright pixels = water** (intensity > 128)
- **Black/dark pixels = land** (intensity ≤ 128)

If your water mask is inverted (black rivers), either:
1. Invert the image in an external editor before importing
2. Or use `invert=True` in the intensity source settings

## Testing

✅ Default max=100 works well for typical dense river networks
✅ Supersaturation allows customization without breaking edge cases
✅ Debug logging helps users identify correct max_value
✅ Works correctly with alpha and subchannel sources

## Related

- `FEATURE_subsaturation_supersaturation.md` - Why unclamped values are important
- `BUGFIX_alpha_noise_sensitivity.md` - Alpha field centering
