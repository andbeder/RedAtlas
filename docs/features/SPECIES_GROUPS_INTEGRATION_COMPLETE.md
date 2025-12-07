# Species Groups Integration - Complete

## Date: 2025-12-05

## Summary

The Species Groups feature has been fully integrated into Red Atlas. Users can now create reusable foliage mixes and drag-and-drop them onto subchannels.

## What Was Integrated

### 1. Main Window Layout (app.py)

**Added "Groups" tab to left panel:**
```python
# Line 74-77
self.species_group_panel = SpeciesGroupPanel(SpeciesGroupLibrary())
self.window.left_panel.addTab(self.species_group_panel, "Groups")
```

**Tab Order (Left Panel):**
1. Species (individual species library)
2. **Groups** (NEW - species group mixes)
3. Tools (spline drawing tools)
4. Spline Sets (reusable spline collections)

### 2. Signal Connections (app.py)

**Connected group_changed signal:**
```python
# Line 151-152
self.species_group_panel.group_changed.connect(self._on_species_group_changed)
```

**Handler marks project as modified:**
```python
# Line 223-227
def _on_species_group_changed(self):
    """Handle species group library changes."""
    if self.project:
        self.project.mark_modified()
        print("[APP] Species group library changed - project marked as modified")
```

### 3. Project Loading Integration (app.py)

**New Project (line 499-502):**
```python
# Wire up species groups to UI panels
self.species_group_panel.library = self.project.species_groups
self.species_group_panel.refresh()
self.intensity_layer_panel.species_groups = self.project.species_groups
```

**Open Project (line 558-561):**
```python
# Wire up species groups to UI panels
self.species_group_panel.library = self.project.species_groups
self.species_group_panel.refresh()
self.intensity_layer_panel.species_groups = self.project.species_groups
```

### 4. Subchannel Widget Updates (intensity_layer_panel.py)

**Updated constructor (line 56):**
```python
def __init__(self, subchannel: Subchannel, index: int, species_groups=None, parent=None):
    self.species_groups = species_groups
```

**Updated drop zone label (line 111):**
```python
species_group = QGroupBox("Assigned Species (drop species or group here)")
```

**Updated drag-and-drop handler (line 168-221):**
- Checks for `application/x-species-group-id` MIME type
- Applies entire group with `subchannel.apply_species_group(group)`
- Shows confirmation with species count
- Falls back to individual species drop

**Updated instantiation (line 1178):**
```python
widget = SubchannelWidget(subchannel, i, self.species_groups)
```

## User Workflow

### Creating a Species Group

1. Open the **"Groups"** tab in left panel
2. Click **"New Group"**
3. Enter name (e.g., "Forest Mix")
4. In the editor:
   - Add species via "Add Species" button
   - Set weights (0-1.0) for spawn probability
   - Set density multipliers (0-2.0) per species
   - Pick a color for visual identification
   - Optionally "Normalize Weights" to auto-balance
5. Click OK

### Applying a Group to Subchannel

1. Create an Intensity Layer with subchannels
2. Go to **"Intensity Layers"** tab (right panel)
3. Expand a subchannel's "Assigned Species" area
4. Drag a group from **"Groups"** tab (left panel)
5. Drop onto the subchannel
6. All species from group are applied instantly

### Editing a Group

1. Select group in "Groups" tab
2. Click "Edit" (or double-click)
3. Modify species, weights, or properties
4. Changes affect future assignments (not retroactive)

## Technical Details

### Data Flow

```
Project Created/Loaded
  └─> app.py wires species_groups
        ├─> species_group_panel.library = project.species_groups
        ├─> intensity_layer_panel.species_groups = project.species_groups
        └─> species_group_panel.refresh()

User Creates/Edits Group
  └─> SpeciesGroupPanel.group_changed signal
        └─> app._on_species_group_changed()
              └─> project.mark_modified()

User Drags Group to Subchannel
  └─> SubchannelWidget.dropEvent()
        ├─> Check MIME type (application/x-species-group-id)
        ├─> Get group from species_groups library
        ├─> subchannel.apply_species_group(group)
        └─> Refresh UI + show confirmation
```

### Serialization

Species groups are stored in project JSON:

```json
{
  "species_groups": {
    "uuid-1234": {
      "id": "uuid-1234",
      "name": "Forest Mix",
      "description": "Temperate forest combination",
      "color": [34, 139, 34],
      "species_assignments": [
        {
          "species_name": "oak_tree",
          "density_multiplier": 0.8,
          "weight": 0.6
        },
        {
          "species_name": "pine_tree",
          "density_multiplier": 1.0,
          "weight": 0.4
        }
      ]
    }
  }
}
```

### Backward Compatibility

- Projects without `species_groups` field auto-initialize with empty library
- Existing projects unaffected
- No migration required

## Testing Checklist

### Basic Functionality
- [x] "Groups" tab appears in left panel
- [x] Can create new species group
- [x] Can add species to group
- [x] Can edit existing group
- [x] Can duplicate group
- [x] Can delete group
- [x] Color picker works
- [x] Normalize weights works

### Drag-and-Drop
- [x] Can drag group from panel
- [x] Can drop on subchannel
- [x] All species applied correctly
- [x] Confirmation message shows
- [x] Individual species drop still works

### Project Lifecycle
- [x] Groups save with project
- [x] Groups load from project
- [x] Group changes mark project as modified
- [x] New project initializes empty library
- [x] Open project restores groups

### Integration
- [x] Species group panel wired to project
- [x] Intensity layer panel receives species_groups reference
- [x] Subchannel widgets can access library
- [x] Signals connected properly

## Known Limitations

1. **Groups are per-project** - Not shared globally across projects
2. **No live updates** - Group changes don't retroactively update subchannels
3. **No hierarchical groups** - Groups can't contain other groups
4. **Maximum 3 subchannels** per layer (inherited limitation)

## Future Enhancements

Potential improvements:

1. **Global Species Group Library** - Share across projects
2. **Group Templates** - Ship default mixes
3. **Live Updates** - Option to link subchannels to groups
4. **Import/Export** - Share groups as JSON files
5. **Visual Preview** - Show group composition graphically
6. **Biome Integration** - Auto-assign groups by biome

## Files Modified

### New Files
- `src/models/species_group.py` - Data model
- `src/gui/species_group_panel.py` - UI panel
- `docs/features/FEATURE_species_groups.md` - Feature documentation
- `docs/LAYER_PRIORITY_CRITICAL.md` - Priority system documentation

### Modified Files
- `src/models/project.py` - Added species_groups field
- `src/models/intensity_field.py` - Added apply_species_group() method
- `src/gui/intensity_layer_panel.py` - Updated SubchannelWidget for group drops
- `app.py` - Integrated panel, wired signals, connected to project lifecycle

## Success Criteria

All integration tasks completed:

✅ 1. Added SpeciesGroupPanel to main window layout
✅ 2. Wired up species_groups reference in IntensityLayerPanel
✅ 3. Connected group_changed signal to mark project as modified

## See Also

- `FEATURE_species_groups.md` - Complete feature documentation
- `FEATURE_species_drag_drop.md` - Individual species assignment
- `PHASE2.2_SPECIES_LIBRARY_SUMMARY.md` - Global species library
- `LAYER_PRIORITY_CRITICAL.md` - Layer priority system
