# Species Groups Feature

## Overview

Species Groups allow you to create reusable foliage mixes that can be easily assigned to subchannels. Instead of manually adding species one by one to each subchannel, you can define mixtures like "Forest Mix", "Meadow Flowers", or "Desert Vegetation" and apply them with a single drag-and-drop action.

## Architecture

### Data Model

**New Files:**
- `src/models/species_group.py` - SpeciesGroup and SpeciesGroupLibrary classes

**Updated Files:**
- `src/models/project.py` - Added `species_groups` field (SpeciesGroupLibrary)
- `src/models/intensity_field.py` - Added `apply_species_group()` method to Subchannel

### UI Components

**New Files:**
- `src/gui/species_group_panel.py` - Species Group Manager panel

**Updated Files:**
- `src/gui/intensity_layer_panel.py` - Updated SubchannelWidget to accept species group drops

## Key Classes

### SpeciesGroup

Represents a reusable collection of species assignments.

```python
@dataclass
class SpeciesGroup:
    id: str  # Unique identifier
    name: str  # Display name (e.g., "Forest Mix")
    description: str  # Optional description
    species_assignments: List[SpeciesAssignment]  # Species with weights/densities
    color: tuple  # RGB color for UI visualization
```

**Methods:**
- `add_species(species_name, density_multiplier, weight)` - Add species to group
- `remove_species(species_name)` - Remove species from group
- `normalize_weights()` - Normalize all weights to sum to 1.0
- `copy_assignments()` - Deep copy all assignments for applying to subchannels

### SpeciesGroupLibrary

Manages species groups within a project (stored per-project, not global).

```python
class SpeciesGroupLibrary:
    groups: Dict[str, SpeciesGroup]
```

**Methods:**
- `add_group(group)` - Add/update a species group
- `remove_group(group_id)` - Remove a species group
- `get_group(group_id)` - Get group by ID
- `get_group_by_name(name)` - Get group by name
- `list_groups()` - Get all groups
- `to_dict() / from_dict()` - Serialization

## User Workflow

### Creating a Species Group

1. Open the Species Groups panel (in main window)
2. Click "New Group"
3. Enter group name (e.g., "Forest Mix")
4. In the editor dialog:
   - Set description
   - Pick a color for visual identification
   - Click "Add Species" to add foliage species
   - For each species, set:
     - Weight (0-1.0): Relative probability of spawning
     - Density Multiplier (0-2.0): Layer-specific density adjustment
5. Optionally click "Normalize Weights" to auto-balance weights to sum to 1.0
6. Click OK to save

### Applying a Species Group to a Subchannel

1. Create an Intensity Layer with subchannels
2. Drag a species group from the Species Groups panel
3. Drop it onto a subchannel's "Assigned Species" area
4. All species from the group are applied to the subchannel
5. Existing species assignments are **replaced** by the group

### Editing a Species Group

1. Select a group in the Species Groups panel
2. Click "Edit" (or double-click the group)
3. Modify species, weights, or properties
4. Changes affect all future assignments (not retroactive to existing subchannels)

### Duplicating a Species Group

1. Select a group
2. Click "Duplicate"
3. A copy is created with " (Copy)" suffix
4. Edit the copy to create variations

## Example Use Cases

### Example 1: Temperate Forest Layers

**Species Group: "Oak Forest"**
- Oak Tree (weight=0.6, density=0.8x)
- Pine Tree (weight=0.2, density=1.0x)
- Small Bush (weight=0.2, density=1.2x)

**Species Group: "Forest Undergrowth"**
- Fern (weight=0.5, density=1.5x)
- Short Grass (weight=0.3, density=2.0x)
- Wildflower (weight=0.2, density=1.0x)

**Application:**
- Layer 1 (Trees): Subchannel 0 → "Oak Forest"
- Layer 2 (Undergrowth): Subchannel 0 → "Forest Undergrowth"

### Example 2: Desert Biome with Density Gradients

**Species Group: "Sparse Desert"**
- Cactus (weight=0.7, density=0.3x)
- Desert Shrub (weight=0.3, density=0.5x)

**Species Group: "Dense Desert"**
- Cactus (weight=0.4, density=1.0x)
- Desert Shrub (weight=0.4, density=1.5x)
- Desert Grass (weight=0.2, density=2.0x)

**Application:**
- Layer 1 (Altitude-based):
  - Subchannel 0 (low alt) → "Dense Desert"
  - Subchannel 1 (mid alt) → "Sparse Desert"
  - Subchannel 2 (high alt) → Empty (no vegetation)

### Example 3: Path Edge Blending

**Species Group: "Path Edge Plants"**
- Wildflower (weight=0.5, density=1.5x)
- Short Grass (weight=0.5, density=2.0x)

**Application:**
- Layer 1 (Distance from Path):
  - Subchannel 0 (near path) → "Path Edge Plants"
  - Subchannel 1 (far from path) → "Oak Forest"

## Technical Details

### Drag-and-Drop Implementation

Species groups use a custom MIME type for drag-and-drop:

```python
# In SpeciesGroupPanel._start_drag()
mime_data = QMimeData()
mime_data.setText(group_id)
mime_data.setData("application/x-species-group-id", group_id.encode())
```

SubchannelWidget checks for this MIME type:

```python
# In SubchannelWidget.dropEvent()
if mime_data.hasFormat("application/x-species-group-id"):
    group_id = mime_data.data("application/x-species-group-id").data().decode()
    group = self.species_groups.get_group(group_id)
    self.subchannel.apply_species_group(group)
```

### Serialization

Species groups are stored in the project JSON:

```json
{
  "species_groups": {
    "uuid-1234": {
      "id": "uuid-1234",
      "name": "Forest Mix",
      "description": "Mixed temperate forest",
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

### Applying Groups to Subchannels

When a group is applied to a subchannel:

1. All existing species assignments are **cleared**
2. Each species from the group is **copied** (not referenced)
3. Weights and density multipliers are preserved
4. Subchannel can still be manually edited after group application

**Important:** Changes to the group do **not** retroactively update subchannels. The group acts as a template that creates a snapshot when applied.

## Integration Points

### Main Window Integration

The Species Groups panel should be added to the main window:

```python
# In main_window.py setup
self.species_group_panel = SpeciesGroupPanel(self.project.species_groups)

# Connect to project changes
self.species_group_panel.group_changed.connect(self._on_project_modified)

# Update panel when project loads
def _on_project_loaded(self, project):
    self.species_group_panel.library = project.species_groups
    self.species_group_panel.refresh()

# Pass to intensity layer panel
self.intensity_layer_panel.species_groups = project.species_groups
```

### Export System

Species groups themselves are **not exported** to UE. Only the final species assignments on subchannels are exported. The export manifest includes the resolved species list per subchannel.

## UI Features

### SpeciesGroupPanel

- **List view** with group names and species counts
- **Color indicators** for visual identification
- **Drag-and-drop** to subchannels
- **CRUD buttons**: New, Edit, Duplicate, Delete
- **Double-click** to edit

### SpeciesGroupEditorDialog

- **Group properties**: Name, description, color picker
- **Species list** with weight and density multipliers
- **Add Species** button (shows available species from global library)
- **Remove Selected** button
- **Normalize Weights** button (auto-balance to sum=1.0)

### SubchannelWidget (Updated)

- **Drop zone** now accepts both:
  - Individual species (from Species Library panel)
  - Species groups (from Species Groups panel)
- **Visual feedback** on drop with confirmation message
- **Group name shown** in drop confirmation

## Benefits

1. **Reusability**: Define once, use many times
2. **Consistency**: Same mix across multiple subchannels
3. **Rapid Iteration**: Change the group, create variants
4. **Organization**: Name and categorize foliage combinations
5. **Visual Identification**: Color-coded groups
6. **Workflow Speed**: Single drag-and-drop vs. multiple species additions

## Limitations

- Groups are **per-project** (not global like species library)
- Group changes do **not** retroactively update subchannels
- Maximum 3 subchannels per layer (inherited limitation)
- No hierarchical groups (groups cannot contain other groups)

## Future Enhancements

Potential future improvements:

1. **Global Species Group Library**: Share groups across projects
2. **Group Templates**: Ship default groups (e.g., "Temperate Forest", "Desert", "Tundra")
3. **Live Updates**: Option to link subchannels to groups for live updates
4. **Group Preview**: Visual preview of group composition
5. **Import/Export**: Share groups as JSON files
6. **Hierarchical Groups**: Groups that reference other groups
7. **Biome Integration**: Auto-assign groups based on biome zones

## Migration Notes

### Backward Compatibility

- Projects without `species_groups` field will auto-initialize with empty library
- Existing projects with manual species assignments are unaffected
- No migration needed for existing subchannels

### Forward Compatibility

- New projects save species groups in JSON
- Old versions of Red Atlas will ignore the `species_groups` field

## Testing

### Manual Test Cases

1. **Create Group**: New group with 3 species, verify serialization
2. **Apply Group**: Drag group to subchannel, verify all species applied
3. **Edit Group**: Modify group, apply to new subchannel, verify changes
4. **Duplicate Group**: Create copy, verify independence
5. **Delete Group**: Remove group, verify subchannels unaffected
6. **Normalize Weights**: Add species with random weights, normalize, verify sum=1.0
7. **Color Picker**: Set group color, verify visualization
8. **Drag Individual Species**: Verify still works alongside group drops
9. **Project Save/Load**: Create groups, save project, reload, verify persistence
10. **Export**: Apply group to subchannel, export, verify species in manifest

### Edge Cases

- Empty group (0 species)
- Single species group
- Duplicate species names (should be prevented)
- Very long group names
- Special characters in descriptions
- Group deletion while drag in progress

## See Also

- `FEATURE_species_drag_drop.md` - Individual species assignment
- `PHASE2.2_SPECIES_LIBRARY_SUMMARY.md` - Global species library
- `UE_PLUGIN_SPECIES_JSON_WORKFLOW.md` - Species export to UE
