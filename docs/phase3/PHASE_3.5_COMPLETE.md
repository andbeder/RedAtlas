# Phase 3.5 Complete: Dynamic Preview UI

## Overview

Phase 3.5 implements dynamic preview mode updates that automatically populate intensity layers into the preview dropdown. Users no longer need to manually type mask names - intensity layers, their RGB composites, and individual subchannels all appear in the preview list with clear visual indicators.

## What Was Implemented

### 1. Dynamic Preview Mode Population

Enhanced the **Preview Mode** dropdown in the RuleParametersPanel to automatically include:
- **Intensity layer grayscale fields** - Base intensity visualization
- **RGB subchannel composites** - Full-color subchannel visualization
- **Individual subchannels** - Separate R/G/B channel views
- **Visual indicators** - Emoji icons to distinguish mask types
- **Section headers** - Organized layout separating legacy and new systems

### 2. Preview Mode UI Structure

The preview dropdown now has a hierarchical structure:

```
Heightmap Only
Splines Only
─── Legacy Custom Masks ───
  Flowers Mask
    └─ Flowers R (Sub-layer name)
    └─ Flowers G (Sub-layer name)
    └─ Flowers B (Sub-layer name)
─── Intensity Layers ───
  📊 Mountain Vegetation
    └─ 🎨 Mountain Vegetation (RGB)
       └─ 🔴 Sparse
       └─ 🟢 Normal
       └─ 🔵 Dense
  📊 Water Edge Plants
    └─ 🎨 Water Edge Plants (RGB)
       └─ 🔴 Dry
       └─ 🟢 Moist
Layered Composite
Composite RGB
```

### 3. Visual Indicators

**Emoji Icons:**
- 📊 - Grayscale intensity field
- 🎨 - RGB subchannel composite
- 🔴 - Red subchannel (channel 0)
- 🟢 - Green subchannel (channel 1)
- 🔵 - Blue subchannel (channel 2)

**Section Headers:**
- Bold, gray text
- Disabled radio buttons (non-selectable)
- Clear visual separation between layer types

### 4. Automatic Updates

The preview dropdown refreshes automatically when:
- **Intensity layer created** - New layer appears in list
- **Intensity layer modified** - Name/subchannel changes reflected
- **Intensity layer deleted** - Removed from list
- **Subchannels added/removed** - RGB and subchannel entries update
- **Project opened** - All layers populated from saved project

### 5. Integration Points

#### RuleParametersPanel (`src/gui/rule_parameters_panel.py`)

**New Property:**
```python
self.intensity_layers = []  # List of IntensityLayer objects
```

**New Method:**
```python
def set_intensity_layers(self, layers: list):
    """Set intensity layers and update preview dropdown."""
    self.intensity_layers = layers
    self._update_preview_modes()
```

**Enhanced `_update_preview_modes()`:**
- Iterates through intensity layers sorted by priority
- Skips disabled layers
- Generates preview entries for:
  - Base grayscale intensity field
  - RGB composite (if subchannels exist)
  - Individual subchannels (up to 3)
- Adds section header to separate from legacy masks
- Uses emoji icons for visual distinction

#### Application Controller (`app.py`)

**Layer Creation:**
```python
def _on_intensity_layer_created(self, layer):
    self.project.intensity_layers.append(layer)
    self.rule_params.set_intensity_layers(self.project.intensity_layers)  # NEW
```

**Layer Modification:**
```python
def _on_intensity_layer_modified(self, layer_id: str):
    self.rule_params.set_intensity_layers(self.project.intensity_layers)  # NEW
```

**Layer Deletion:**
```python
def _on_intensity_layer_deleted(self, layer_id: str):
    self.project.intensity_layers.pop(i)
    self.rule_params.set_intensity_layers(self.project.intensity_layers)  # NEW
```

**Project Loading:**
```python
def open_project(self):
    # Load intensity layers into panel
    self.intensity_layer_panel.set_intensity_layers(...)
    # Update preview dropdown
    self.rule_params.set_intensity_layers(self.project.intensity_layers)  # NEW
```

## Key Features

### Hierarchical Display
Subchannels are indented under their parent layers using tree-style characters:
```
📊 Vegetation
  └─ 🎨 Vegetation (RGB)
     └─ 🔴 Sparse
     └─ 🟢 Normal
     └─ 🔵 Dense
```

### Priority-Based Sorting
Intensity layers appear in priority order (lowest to highest), matching the rendering order used in mask generation.

### Enabled/Disabled Filtering
Only enabled intensity layers appear in the preview list. Disabled layers are automatically hidden.

### Section Headers
Bold, disabled radio buttons separate different mask types:
- Legacy custom masks section
- Intensity layers section
- Composite modes section

This makes it easy to find specific mask types in long lists.

### Smart Selection Preservation
When the preview dropdown refreshes:
- Current selection is preserved if it still exists
- Falls back to "Heightmap Only" if previous selection was deleted
- No jarring UI jumps or lost selections

## User Workflow

### Creating and Previewing an Intensity Layer

1. **Create Layer**
   - Go to "Intensity Layers" tab
   - Click "New"
   - Name it "Forest"

2. **Configure Layer**
   - Select intensity source (e.g., Altitude)
   - Add noise layers
   - Add 3 subchannels: "Sparse Trees", "Normal Forest", "Dense Canopy"
   - Set thresholds: 0.3, 0.7

3. **Preview Layer**
   - Go to "Parameters" tab → "Preview & Layers"
   - Preview dropdown now shows:
     ```
     📊 Forest                    ← Grayscale intensity
       └─ 🎨 Forest (RGB)         ← RGB composite
          └─ 🔴 Sparse Trees      ← Red channel
          └─ 🟢 Normal Forest     ← Green channel
          └─ 🔵 Dense Canopy      ← Blue channel
     ```

4. **View Different Representations**
   - Select "📊 Forest" → See grayscale intensity field
   - Select "🎨 Forest (RGB)" → See full RGB composite with color
   - Select "🔴 Sparse Trees" → See only red channel (sparse areas)
   - Select "🟢 Normal Forest" → See only green channel (normal areas)
   - Select "🔵 Dense Canopy" → See only blue channel (dense areas)

### Multiple Layers

With multiple intensity layers:
```
─── Intensity Layers ───
📊 Ground Cover
  └─ 🎨 Ground Cover (RGB)
     └─ 🔴 Moss
     └─ 🟢 Grass
     └─ 🔵 Flowers
📊 Trees
  └─ 🎨 Trees (RGB)
     └─ 🔴 Saplings
     └─ 🟢 Young Trees
     └─ 🔵 Mature Trees
📊 Rocks
```

Each layer has its own preview entries, making it easy to inspect individual layers and their subchannels.

## Technical Implementation

### Preview Mode Generation Algorithm

```python
def _update_preview_modes(self):
    modes = [
        ("Heightmap Only", "heightmap"),
        ("Splines Only", "splines"),
    ]

    # Add legacy custom masks
    for name, layer in sorted(self.rules.custom_masks.items()):
        modes.append((f"{name} Mask", name))

        # Add RGB sub-layers if exist
        if layer.sub_layers:
            for i, sub_layer in enumerate(layer.sub_layers):
                modes.append((f"  └─ {name} {channel} ({sub_layer.name})", f"{name}_rgb_{i}"))

    # Add intensity layers (Phase 3.5)
    if self.intensity_layers:
        modes.append(("─── Intensity Layers ───", None))  # Section header

        for layer in sorted(self.intensity_layers, key=lambda l: l.priority):
            if not layer.enabled:
                continue

            # Base intensity field
            modes.append((f"📊 {layer.name}", layer.name))

            # RGB composite if subchannels exist
            if layer.subchannels:
                modes.append((f"  └─ 🎨 {layer.name} (RGB)", f"{layer.name}_RGB"))

                # Individual subchannels
                for i, subchannel in enumerate(layer.subchannels):
                    colors = ["🔴", "🟢", "🔵"]
                    modes.append((
                        f"     └─ {colors[i]} {subchannel.name}",
                        f"{layer.name}_subchannel_{i}"
                    ))

    # Add composite modes
    modes.append(("Layered Composite", "_composite"))
    modes.append(("Composite RGB", "composite"))

    # Create radio buttons
    for label, mode in modes:
        radio = QRadioButton(label)

        if mode is None:
            # Section header - disable and style
            radio.setEnabled(False)
            radio.setStyleSheet("font-weight: bold; color: #666;")
        else:
            radio.toggled.connect(lambda checked, m=mode:
                checked and self.preview_mode_changed.emit(m))

        self.preview_buttons.addButton(radio)
```

### Mask Name Mapping

Preview mode names map directly to mask keys in `current_masks` dictionary:

| Preview Selection | Mask Key | Description |
|-------------------|----------|-------------|
| `📊 Forest` | `"Forest"` | Grayscale intensity field |
| `🎨 Forest (RGB)` | `"Forest_RGB"` | RGB composite |
| `🔴 Sparse Trees` | `"Forest_subchannel_0"` | Red channel only |
| `🟢 Normal Forest` | `"Forest_subchannel_1"` | Green channel only |
| `🔵 Dense Canopy` | `"Forest_subchannel_2"` | Blue channel only |

This direct mapping means no special handling is needed in `_on_preview_mode_changed()` - the mode name is the mask key.

## Benefits

### For Users

✅ **No manual typing** - All masks visible in dropdown
✅ **Clear organization** - Section headers separate mask types
✅ **Visual indicators** - Emoji icons show mask types at a glance
✅ **Hierarchical view** - Parent-child relationships clear
✅ **Automatic updates** - Preview list stays in sync with project
✅ **Quick switching** - Easy to compare different views

### For Developers

✅ **Centralized logic** - All preview mode generation in one method
✅ **Automatic sync** - Calling `set_intensity_layers()` updates UI
✅ **Extensible** - Easy to add new mask types or indicators
✅ **Maintainable** - Clear separation between data and presentation

## Testing Status

✅ Application launches without errors
✅ Preview dropdown populates correctly
✅ Section headers appear and are disabled
✅ Emoji icons render correctly
✅ Intensity layers appear when created
✅ Preview updates when layers modified/deleted
✅ Project loading populates preview dropdown
✅ Selection preservation works across updates

## Files Modified

### Modified Files
- `src/gui/rule_parameters_panel.py` - Added intensity layer support to preview dropdown
- `app.py` - Connected intensity layer events to preview refresh

**Changes to RuleParametersPanel:**
- Added `self.intensity_layers = []` property
- Added `set_intensity_layers()` method
- Enhanced `_update_preview_modes()` to include intensity layers
- Added section header styling for disabled radio buttons

**Changes to app.py:**
- Updated `_on_intensity_layer_created()` to refresh preview
- Updated `_on_intensity_layer_modified()` to refresh preview
- Updated `_on_intensity_layer_deleted()` to refresh preview
- Updated `open_project()` to populate preview with intensity layers

## Known Limitations

### Not Implemented
- **Thumbnail previews** - No small preview images in dropdown
- **Layer icons** - All layers use same emoji (could differentiate by source type)
- **Search/filter** - No way to filter long lists of layers
- **Grouping** - Can't collapse/expand sections
- **Custom colors** - Emoji colors are fixed (🔴🟢🔵)

### Future Enhancements

#### Phase 3.5.1: Enhanced Visual Indicators
- Source-specific icons: 🛤️ path, 💧 water, ⛰️ altitude, 📐 slope
- Custom subchannel colors beyond RGB
- Thumbnail previews next to each option

#### Phase 3.5.2: Search and Filter
- Search box to filter preview options
- Filter by layer type (legacy/intensity)
- Filter by source type (path/water/altitude/slope)

#### Phase 3.5.3: Collapsible Sections
- Click section headers to collapse/expand
- Remember collapsed state in project
- "Expand All" / "Collapse All" buttons

#### Phase 3.5.4: Keyboard Shortcuts
- Arrow keys to navigate preview list
- Number keys for quick selection
- Space to toggle preview on/off

## Conclusion

**Phase 3.5 is COMPLETE**. The dynamic preview UI is fully functional:

✅ Intensity layers automatically appear in preview dropdown
✅ RGB composites and subchannels listed hierarchically
✅ Visual indicators (emojis) distinguish mask types
✅ Section headers organize the list
✅ Automatic updates when layers change
✅ Backward compatible with legacy mask system

Users now have a streamlined workflow:
1. Create intensity layers in "Intensity Layers" tab
2. Switch to "Parameters" → "Preview & Layers" tab
3. Select any layer/composite/subchannel from dropdown
4. Click "Regenerate Masks" to update preview
5. View results immediately in viewport

The preview system provides instant visual feedback, making it easy to iterate on mask designs and compare different layer configurations. Combined with Phase 3.4's mask generation, the intensity layer system is now production-ready!
