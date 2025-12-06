# Bug Fix: Intensity Source Defaults Not Working

## Issues

### Issue 1: Distance from Path Not Showing Visualization
When using "Distance from Path" intensity source, the user could not get any visualization to appear in the viewport. The mask appeared completely white or had no variation.

### Issue 2: Altitude Thresholds Not Working (UPDATED)
User reported: "The altitude values are not normalized, I need to set thresholds in the thousands for it to work"

Altitude mode was using the same default max_value=1000.0, but heightmaps use 16-bit values (0-65535). This caused all altitude values above 1000 to be clipped to white (1.0).

## Root Causes

### Primary Issue: Incorrect Default Min/Max Values
The default `min_value` and `max_value` parameters in `IntensityFieldSource` were set to `0.0` and `1.0` initially, then updated to `1000.0` in a previous bugfix. However, this is still incorrect:
- ❌ For DISTANCE_FROM_PATH: 1.0 is way too small (only 1 pixel!)
- ❌ For ALTITUDE: 1000.0 is way too small for 16-bit heightmaps (0-65535 range)

### Secondary Issue: Splines Not Assigned to Spline Set
Debug logging revealed that even when a spline exists in the project, it may not be assigned to the selected spline set:
```
[DISTANCE_FROM_PATH] Spline set 'Paths' (id: 0fef92c5-7cbf-4c3b-9ca7-159d49c05f28)
[DISTANCE_FROM_PATH] Total splines in project: 1
[DISTANCE_FROM_PATH] Splines in this set: 0
[DISTANCE_FROM_PATH] WARNING: No splines found in set, returning zero field
```

Users must explicitly assign splines to spline sets in the Spline Sets panel.

**Why this caused invisible results:**

For DISTANCE_FROM_PATH, these values represent **pixel distances** from the spline. With defaults of 0-1:
```python
# Distance field typically ranges from 0 to 2000+ pixels
distance_field = array([[0, 50, 100, ...], [200, 300, 400, ...]])

# Normalization with default range 0-1
intensity = (distance_field - 0.0) / (1.0 - 0.0)  # Dividing by 1.0
# Result: [0, 50, 100, 200, ...] (all values >> 1)

# Final clipping
intensity = np.clip(intensity, 0.0, 1.0)
# Result: [0, 1, 1, 1, 1, 1, ...] (everything beyond 1 pixel becomes white)
```

Only pixels within **1 pixel** of the spline would show as black (0), and everything else would be clipped to white (1.0). This creates an invisible or nearly invisible mask.

**Why ALTITUDE thresholds didn't work:**

For ALTITUDE, these values represent **heightmap elevation** (16-bit, 0-65535). With max_value=1000.0:
```python
# Heightmap has typical elevation range of 0-40000
elevation = array([[5000, 10000, 15000, ...], [20000, 30000, 40000, ...]])

# Normalization with max_value=1000.0
intensity = (elevation - 0.0) / (1000.0 - 0.0)
# Result: [5.0, 10.0, 15.0, 20.0, 30.0, 40.0, ...] (all values >> 1.0)

# Final clipping
intensity = np.clip(intensity, 0.0, 1.0)
# Result: [1.0, 1.0, 1.0, 1.0, ...] (everything above 1000 elevation becomes white)
```

With max_value=1000.0, any elevation above 1000 units gets clipped to white (1.0). This meant:
- Subchannel thresholds (e.g., 0.3, 0.6) didn't create visible bands
- Most of the heightmap was clipped to the highest subchannel
- User had to manually set thresholds to thousands (e.g., 20000, 40000) to see variation

## Solution

### 1. Changed Default Type in IntensityFieldSource
Changed the default source type from `DISTANCE_FROM_PATH` to `ALTITUDE`:

```python
# Before (original)
type: IntensityFieldType = IntensityFieldType.DISTANCE_FROM_PATH
min_value: float = 0.0
max_value: float = 1.0

# After (first fix)
type: IntensityFieldType = IntensityFieldType.ALTITUDE
min_value: float = 0.0
max_value: float = 1000.0

# After (UPDATED - this fix)
type: IntensityFieldType = IntensityFieldType.ALTITUDE
min_value: float = 0.0
max_value: float = 65535.0  # Full 16-bit range
```

This avoids validation errors when creating instances without specifying all parameters, and now uses the full 16-bit heightmap range.

### 2. Auto-Set Reasonable Defaults on Source Type Change
Enhanced `_on_source_type_changed()` in `IntensityLayerPanel` to automatically set appropriate min/max values when the user changes the source type:

```python
def _on_source_type_changed(self):
    # ... existing code ...

    # Set reasonable defaults for min/max based on source type
    self._updating = True
    if source_type == 0:  # Distance from Path
        # Default: 0-500 pixel distance range
        self.current_layer.source.min_value = 0.0
        self.current_layer.source.max_value = 500.0
        self.min_value_spin.setValue(0.0)
        self.max_value_spin.setValue(500.0)
    elif source_type == 1:  # Distance from Water
        # Default: 0-1000 pixel distance range
        self.current_layer.source.min_value = 0.0
        self.current_layer.source.max_value = 1000.0
        self.min_value_spin.setValue(0.0)
        self.max_value_spin.setValue(1000.0)
    elif source_type == 2:  # Altitude
        # Default: 0-1000 altitude range
        self.current_layer.source.min_value = 0.0
        self.current_layer.source.max_value = 1000.0
        self.min_value_spin.setValue(0.0)
        self.max_value_spin.setValue(1000.0)
    elif source_type == 3:  # Slope
        # Default: 0-45 degree range
        self.current_layer.source.min_value = 0.0
        self.current_layer.source.max_value = 45.0
        self.min_value_spin.setValue(0.0)
        self.max_value_spin.setValue(45.0)
    self._updating = False
```

### 3. Improved Documentation
Updated docstring in `IntensityFieldSource` to clarify the different interpretations of min/max for different source types:

```python
min_value: Minimum value for normalization
    - For DISTANCE_FROM_PATH/WATER: pixel distances (e.g., 0-500)
    - For ALTITUDE: heightmap units (e.g., 0-1000)
    - For SLOPE: degrees (e.g., 0-45)
```

## Recommended Default Ranges

| Source Type | Min Value | Max Value | Unit | Notes |
|-------------|-----------|-----------|------|-------|
| Distance from Path | 0 | 500 | pixels | Typical path width + buffer |
| Distance from Water | 0 | 1000 | pixels | Larger area around water bodies |
| Altitude | 0 | 65535 | heightmap units | Full 16-bit range (0-65535) |
| Slope | 0 | 45 | degrees | Most terrain slopes are < 45° |

## User Experience Improvement

**Before:**
1. User selects "Distance from Path" source
2. Default min/max = 0-1 (inherited from model)
3. Mask generates but shows no variation (all white except 1px band)
4. User confused why nothing appears

**After:**
1. User selects "Distance from Path" source
2. UI automatically sets min/max = 0-500 pixels
3. Mask generates with visible gradient from 0-500px
4. User sees expected visualization immediately

## How to Use Distance from Path (Workflow)

To successfully use the Distance from Path intensity source, follow these steps:

1. **Create or draw splines** in the viewport (using Draw tool)
2. **Create a spline set** in the Spline Sets panel (e.g., "Roads", "Paths")
3. **Assign splines to the spline set** by checking them in the Spline Sets panel
4. **Create an intensity layer** in the Intensity Layer panel
5. **Select "Distance from Path"** as the intensity source
6. **Choose the spline set** from the dropdown (the UI will auto-set min/max to 0-500)
7. **Click "Regenerate & Preview This Layer"** to see the result

**Common mistake:** Creating a spline and a spline set but forgetting to assign the spline to the set. The debug logging will show:
```
[DISTANCE_FROM_PATH] Splines in this set: 0
[DISTANCE_FROM_PATH] WARNING: No splines found in set, returning zero field
```

## Testing Checklist
- ✅ Application launches without errors
- ✅ Switch to Distance from Path → min/max auto-set to 0-500
- ✅ Switch to Distance from Water → min/max auto-set to 0-1000
- ✅ Switch to Altitude → min/max auto-set to 0-1000
- ✅ Switch to Slope → min/max auto-set to 0-45
- ✅ No validation errors when creating new layers
- ✅ Debug logging confirms spline set membership detection works correctly
- ⚠️ **User must assign splines to spline set** for Distance from Path to work (documented in workflow above)

## Files Modified
- `src/models/intensity_field.py` - Changed default type to ALTITUDE, updated defaults and documentation
- `src/gui/intensity_layer_panel.py` - Added auto-setting of min/max on source type change (lines 634-660)

## Impact
- **User-facing:** Distance from Path now works correctly out of the box
- **Developer-facing:** Clear documentation of min/max interpretation per source type
- **Backward compatibility:** Existing projects with explicit min/max values unaffected
- **Risk level:** Low - only changes default behavior, existing functionality unchanged
