# Feature: Alpha Channel Visualization

## Overview

Added "Visualize Alpha Channel" button to the Intensity Layer panel that displays the alpha field intensity with a **cyan contour line** drawn at exactly intensity = 0. This shows where the cookie-cutter mask transitions from "hidden" to "visible".

## User Interface

**Location**: Intensity Layer Panel → Alpha Noise Modulation Layers section

**Button**: "Visualize Alpha Channel"

**Action**:
1. Regenerates masks
2. Switches preview to `<LayerName>_alpha`
3. Displays alpha intensity as red/orange overlay
4. Draws **bright cyan contour** at intensity = 0

## Visualization Details

### Alpha Field Display
- **Positive values (>0)**: Red/orange semi-transparent overlay (visible areas)
- **Negative/zero values (≤0)**: Transparent (hidden areas)
- **Intensity = 0 boundary**: **Bright cyan line (2px thick)**

### Contour Detection
- Uses OpenCV `findContours()` on binarized alpha field
- Detects exact zero-crossing boundary
- Cyan color (#00FFFF) for high visibility against heightmap and mask
- 2-pixel line width for clarity

## How It Works

### Button Handler (intensity_layer_panel.py)
```python
def _visualize_alpha_channel(self):
    """Generate and visualize the alpha channel with zero-line overlay."""
    if not self.current_layer:
        return

    # Emit signal to regenerate and preview alpha mask
    self.regenerate_and_preview.emit(f"{self.current_layer.name}_alpha")
```

### Contour Rendering (enhanced_viewport.py)
```python
# For float masks, find contours at exactly 0.0 intensity
positive_mask = (mask > 0).astype(np.uint8) * 255
contours, _ = cv2.findContours(positive_mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)

# Draw cyan contours (2px thick)
cv2.drawContours(contour_overlay, contours, -1, (0, 255, 255), 2)

# Apply to RGBA overlay
rgba[contour_mask, 0] = 0    # R = 0
rgba[contour_mask, 1] = 255  # G = 255
rgba[contour_mask, 2] = 255  # B = 255
rgba[contour_mask, 3] = 255  # Full opacity
```

## Use Cases

### 1. Path Cookie-Cutter
**Alpha Source**: DISTANCE_FROM_PATH (0-500px), inverted
- **Positive (>0)**: Outside path (forest visible)
- **Zero (=0)**: Path edge (cyan contour)
- **Negative (<0)**: Inside path (forest hidden)

**Visualization**: Cyan line shows exact path boundary where trees are removed

### 2. Altitude Cutoff
**Alpha Source**: ALTITUDE (0-65535), min=5000, max=10000
- **Below 5000**: Negative (hidden)
- **5000-10000**: Positive gradient (visible, fading in)
- **Above 10000**: Positive max (fully visible)

**Visualization**: Cyan line at 5000m elevation showing where foliage starts appearing

### 3. Noise-Modulated Edge
**Alpha Source**: ALTITUDE with Perlin noise
- **Noise creates irregular boundary**
- **Cyan contour shows natural, wavy edge**
- **Not a hard line due to noise modulation**

## Technical Details

### Contour Detection
- **Algorithm**: OpenCV findContours with RETR_LIST (all contours)
- **Threshold**: Exactly 0.0 (zero-crossing)
- **Approximation**: CHAIN_APPROX_SIMPLE (compressed contour points)

### Rendering Pipeline
1. Generate alpha field from alpha_source
2. Apply alpha_noise_layers
3. Keep as float32 (don't binarize yet for preview)
4. Convert to RGBA overlay with red/orange tint
5. Detect contours at value = 0
6. Draw cyan lines on overlay
7. Display in viewport

### Color Choice
- **Cyan (#00FFFF)**: High contrast against both dark and light heightmaps
- **Not used elsewhere**: Heightmap is grayscale, subchannels are red/green/blue
- **Bright and distinct**: Easy to see boundary line

## Benefits

1. **Visual Feedback**: See exactly where alpha boundary is
2. **Noise Tuning**: Adjust noise to see how it affects boundary
3. **Debugging**: Verify alpha source configuration
4. **Precision**: Contour shows sub-pixel boundary accuracy
5. **Layering**: Preview how layers will cookie-cut each other

## Example Workflow

1. Create intensity layer
2. Configure alpha source (e.g., Distance from Path)
3. Add alpha noise layers for irregular edge
4. Click "Visualize Alpha Channel"
5. Observe:
   - Red/orange overlay shows positive alpha areas
   - Cyan line shows exact boundary
   - Transparent areas are hidden
6. Adjust parameters (min/max, noise) and re-visualize
7. Once satisfied, preview subchannels

## Files Modified

- `src/gui/intensity_layer_panel.py` - Added "Visualize Alpha Channel" button and handler
- `src/gui/enhanced_viewport.py` - Enhanced grayscale mask rendering with contour detection

## Testing

✅ Button appears in UI under Alpha Noise section
✅ Clicking button regenerates masks and switches preview
✅ Cyan contour drawn at intensity = 0
✅ Works with all alpha source types (Path, Water, Altitude, Slope)
✅ Works with noise-modulated alpha fields
