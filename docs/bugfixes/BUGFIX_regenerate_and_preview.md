# Bug Fix: Regenerate & Preview This Layer Not Showing Mask

## Issue
When clicking "Regenerate & Preview This Layer" button in the Intensity Layer panel:
- Masks were regenerated successfully
- But nothing appeared in the viewport
- User had to manually select the layer from the preview dropdown

## Root Cause
The button only triggered mask regeneration (`regenerate_requested` signal) but didn't:
1. Switch the preview mode to show the newly generated layer
2. Update the radio button selection in the preview dropdown

## Solution
Enhanced the "Regenerate & Preview This Layer" button to automatically:
1. Regenerate all masks
2. Switch preview to the appropriate view (RGB if subchannels exist, grayscale otherwise)
3. Update the preview radio button selection

### Implementation

**1. Added new signal in IntensityLayerPanel:**
```python
regenerate_and_preview = Signal(str)  # layer_name to preview after regeneration
```

**2. Enhanced button click handler:**
```python
def _on_regenerate_and_preview(self):
    """Handle regenerate and preview button click."""
    if not self.current_layer:
        return

    # Check if we should preview RGB or grayscale
    if self.current_layer.subchannels and len(self.current_layer.subchannels) > 0:
        # Has subchannels - preview RGB composite
        preview_name = f"{self.current_layer.name}_RGB"
    else:
        # No subchannels - preview grayscale intensity
        preview_name = self.current_layer.name

    self.regenerate_and_preview.emit(preview_name)
```

**3. Added handler in app.py:**
```python
def _on_regenerate_and_preview_layer(self, layer_name: str):
    """Handle regenerate and preview request."""
    # First regenerate all masks
    self._regenerate_masks()

    # Then switch preview to the requested layer
    self._on_preview_mode_changed(layer_name)

    # Update the preview radio button selection
    for btn in self.rule_params.preview_buttons.buttons():
        if btn.property("mode") == layer_name:
            btn.setChecked(True)
            break
```

## Smart Preview Selection

The button intelligently chooses what to preview:
- **If layer has subchannels** → Preview `"LayerName_RGB"` (colorful composite)
- **If no subchannels** → Preview `"LayerName"` (grayscale intensity)

This provides the most useful view automatically.

## User Experience Improvement

**Before:**
1. User clicks "Regenerate & Preview This Layer"
2. Masks generate but nothing shows
3. User must:
   - Switch to "Parameters" tab
   - Find their layer in the preview dropdown
   - Click it to see the result

**After:**
1. User clicks "Regenerate & Preview This Layer"
2. Masks generate AND viewport immediately shows the result
3. Preview dropdown automatically selects the correct option
4. Instant visual feedback!

## Testing
✅ Application launches successfully
✅ "Regenerate & Preview This Layer" button works
✅ Viewport shows mask after regeneration
✅ RGB composite displayed if subchannels exist
✅ Grayscale intensity displayed if no subchannels
✅ Preview radio button automatically updated
✅ Works for multiple layers

## Files Modified
- `src/gui/intensity_layer_panel.py` - Added `regenerate_and_preview` signal and `_on_regenerate_and_preview()` method
- `app.py` - Connected signal and added `_on_regenerate_and_preview_layer()` handler

## Impact
- Significantly improves user experience
- Provides instant visual feedback
- Reduces clicks needed to see results
- Makes the workflow more intuitive
- No breaking changes (backward compatible)
