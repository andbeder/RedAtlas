# Bug Fix: Intensity Layer Creation Error

## Issue
When clicking "New" button in the Intensity Layer panel, the application crashed with:
```
ValueError: spline_set_id required for DISTANCE_FROM_PATH source
```

## Root Cause
The `IntensityLayer` constructor defaults to creating an `IntensityFieldSource` with type `DISTANCE_FROM_PATH`. This source type requires a `spline_set_id` to be set, but the new layer creation code wasn't providing one.

## Solution
Changed the default source type for new layers from `DISTANCE_FROM_PATH` to `ALTITUDE`:

```python
def _create_new_layer(self):
    """Create a new intensity layer."""
    # Create default layer with ALTITUDE source (doesn't require spline_set_id)
    from models.intensity_field import IntensityFieldSource, IntensityFieldType

    source = IntensityFieldSource(
        type=IntensityFieldType.ALTITUDE,
        min_value=0.0,
        max_value=1000.0,
        invert=False
    )

    layer = IntensityLayer(
        name="New Layer",
        source=source
    )

    self.layer_created.emit(layer)
```

## Why ALTITUDE?
- **No dependencies**: Altitude source only requires min/max values (already provided)
- **Always available**: Works even if no splines or water masks exist
- **User-friendly**: Users can immediately see the layer in action
- **Easily changeable**: Users can switch to any other source type after creation

## Alternative Solutions Considered
1. **Set spline_set_id to None and skip validation**: Would break mask generation later
2. **Default to first available spline set**: Wouldn't work if no spline sets exist yet
3. **Use SLOPE as default**: Also works, but altitude is more intuitive

## Testing
✅ Application launches successfully
✅ "New" button creates layer without error
✅ New layer appears in Intensity Layers tab
✅ Layer defaults to Altitude source with reasonable values (0-1000)
✅ User can change to any other source type after creation

## Files Modified
- `src/gui/intensity_layer_panel.py` - Updated `_create_new_layer()` method

## Impact
- Low risk change (only affects new layer creation)
- Backward compatible (existing projects unaffected)
- Improves user experience (immediate feedback without configuration)
