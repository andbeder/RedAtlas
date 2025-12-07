# Species Groups - Global Singleton Implementation

## Date: 2025-12-05

## Change Summary

Species groups have been converted from **per-project** storage to a **global singleton** (like the species library). This allows groups to be shared and reused across all projects.

## Rationale

Species groups represent reusable foliage mixes (e.g., "Forest Mix", "Meadow Flowers", "Desert Vegetation") that should be available across all landscapes and projects. Storing them globally makes more sense than duplicating them in every project file.

## Architecture Changes

### Before (Per-Project)
```python
# Project model had species_groups field
class Project:
    species_groups: SpeciesGroupLibrary  # Per-project instance

# Saved in project JSON
{
  "species_groups": {
    "uuid-1": {"name": "Forest Mix", ...},
    "uuid-2": {"name": "Meadow Flowers", ...}
  }
}
```

### After (Global Singleton)
```python
# Global singleton instance
_global_group_library = None

def get_global_group_library() -> SpeciesGroupLibrary:
    """Get the global species group library singleton."""
    global _global_group_library
    if _global_group_library is None:
        _global_group_library = SpeciesGroupLibrary()
    return _global_group_library

# NOT saved in project JSON anymore
```

## Storage Location

Species groups are now stored globally at:

**Windows:**
```
C:\Users\<username>\AppData\Roaming\red_atlas\species_groups.json
```

**macOS/Linux:**
```
~/.config/red_atlas/species_groups.json
```

Same location as the species library, ensuring consistency.

## File Format

`species_groups.json`:
```json
{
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
  },
  "uuid-5678": {
    "id": "uuid-5678",
    "name": "Meadow Flowers",
    "description": "Wildflower mix for open areas",
    "color": [255, 192, 203],
    "species_assignments": [
      {
        "species_name": "wildflower",
        "density_multiplier": 1.5,
        "weight": 0.7
      },
      {
        "species_name": "grass_short",
        "density_multiplier": 2.0,
        "weight": 0.3
      }
    ]
  }
}
```

## Code Changes

### 1. SpeciesGroupLibrary Class (`species_group.py`)

**Added:**
- `__init__(library_path=None)` - Accepts optional path, defaults to user config
- `_get_config_dir()` - Returns user config directory
- `load()` - Loads groups from JSON file
- `save()` - Saves groups to JSON file
- Auto-save on `add_group()` and `remove_group()`

**Added Singleton Functions:**
```python
def get_global_group_library() -> SpeciesGroupLibrary
def set_global_group_library(library: SpeciesGroupLibrary)
```

**Removed:**
- `to_dict()` / `from_dict()` - No longer needed for project serialization

### 2. Project Model (`project.py`)

**Removed:**
- `species_groups: SpeciesGroupLibrary` field
- `species_groups` from `__post_init__()`
- `species_groups.to_dict()` from serialization
- `SpeciesGroupLibrary.from_dict()` from deserialization

### 3. Application Controller (`app.py`)

**Added Import:**
```python
from models.species_group import get_global_group_library
```

**Updated Initialization:**
```python
# Uses global singleton library (shared across all projects)
self.species_group_panel = SpeciesGroupPanel(get_global_group_library())

# Set reference for intensity layer panel
self.intensity_layer_panel.species_groups = get_global_group_library()
```

**Removed:**
- Project-specific library wiring in `new_project()`
- Project-specific library wiring in `open_project()`
- `_on_species_group_changed()` handler (no longer marks project as modified)
- Signal connection `species_group_panel.group_changed.connect(...)`

## Behavior Changes

### Before
- Creating/editing groups marked project as modified
- Groups saved with project JSON
- Each project had its own groups
- Opening different projects showed different groups

### After
- Creating/editing groups auto-saves to global file
- Groups **NOT** saved with project JSON
- All projects share the same groups
- Opening any project shows all global groups

## Benefits

1. **Reusability**: Define "Forest Mix" once, use in all projects
2. **Consistency**: Same groups available everywhere
3. **Simplicity**: No need to export/import groups between projects
4. **Smaller project files**: Groups no longer bloat project JSON
5. **Matches species library pattern**: Consistent architecture

## Migration

### Backward Compatibility

**Old projects with `species_groups` in JSON:**
- Field is ignored when loading
- No errors or warnings
- Groups are **not** imported to global library
- User must recreate groups manually (one-time)

**New projects:**
- No `species_groups` field in JSON
- Uses global library automatically

### Manual Migration (if needed)

If you have important groups in old project files:

1. Open old project JSON in text editor
2. Copy `species_groups` section
3. Paste into `species_groups.json` in user config directory
4. Merge with existing groups (avoid ID conflicts)

## User-Facing Changes

### Visible Changes
- Groups persist across projects automatically
- Creating a group in one project makes it available in all projects
- No "project modified" when editing groups

### Invisible Changes
- Groups saved immediately on creation/edit
- Groups stored in user config directory
- Project files no longer contain groups

## Testing

### Manual Tests

1. **Create group in Project A**:
   - Create new group "Test Mix"
   - Close project
   - Verify `species_groups.json` contains group

2. **Open Project B**:
   - Group "Test Mix" should appear
   - Should be usable immediately

3. **Edit group**:
   - Modify "Test Mix"
   - Changes saved immediately
   - Other projects see changes when opened

4. **Delete group**:
   - Delete "Test Mix"
   - Verify removed from file
   - Not available in other projects

5. **Old project compatibility**:
   - Open project with `species_groups` in JSON
   - Should load without errors
   - Groups not imported automatically

### Edge Cases

- Empty global library (new installation)
- Corrupted `species_groups.json` file
- Missing config directory
- Duplicate group IDs (shouldn't happen, but handled by dict)
- Concurrent access from multiple Red Atlas instances (last write wins)

## Files Modified

### Modified Files
- `src/models/species_group.py` - Added load/save, singleton pattern
- `src/models/project.py` - Removed species_groups field
- `app.py` - Updated to use global singleton

### New Files
- `docs/features/SPECIES_GROUPS_GLOBAL_SINGLETON.md` - This document

## Future Improvements

1. **Import/Export**: Allow exporting groups to share with others
2. **Backup**: Auto-backup groups before saving
3. **Conflict Resolution**: Handle concurrent edits better
4. **Versioning**: Track group changes over time
5. **Templates**: Ship default groups with application

## See Also

- `FEATURE_species_groups.md` - Original feature documentation
- `SPECIES_GROUPS_INTEGRATION_COMPLETE.md` - Integration guide
- `PHASE2.2_SPECIES_LIBRARY_SUMMARY.md` - Species library (also global singleton)
