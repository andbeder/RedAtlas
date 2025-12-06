# Feature: Species Library with Drag-and-Drop Assignment - COMPLETE

## Overview

This feature moves the Species Library to the left sidebar and enables drag-and-drop assignment of multiple species to each subchannel. Each subchannel can have multiple species assigned with different weights and densities.

## Implementation Status: ✅ COMPLETE

All required functionality has been implemented and is ready for testing.

## Changes Made

### 1. SubchannelWidget Updates (src/gui/intensity_layer_panel.py)

**Location**: Lines 43-206

**Changes**:
- Changed layout from `QHBoxLayout` to `QVBoxLayout` to accommodate species list
- Added `setAcceptDrops(True)` to enable drop target
- Added species list display area (`QListWidget`)
- Implemented `dragEnterEvent()` to accept species drags
- Implemented `dropEvent()` to add species to subchannel
- Added `_refresh_species_list()` to display assigned species
- Added context menu on species list items to remove species
- Shows species with weight and density multipliers in the list

**Key Features**:
```python
# Drag-and-drop support
def dragEnterEvent(self, event):
    if event.mimeData().hasText():
        event.acceptProposedAction()

def dropEvent(self, event):
    species_name = event.mimeData().text()
    self.subchannel.add_species(species_name, density_multiplier=1.0, weight=1.0)
    self._refresh_species_list()
    self.subchannel_changed.emit()
    event.acceptProposedAction()

# Species list display
def _refresh_species_list(self):
    for assignment in self.subchannel.species_assignments:
        species = library.get_species(assignment.species_name)
        item_text = f"{species.display_name} (weight={assignment.weight:.2f}, density={assignment.density_multiplier:.2f})"
        item.setData(Qt.UserRole, assignment.species_name)
        self.species_list_widget.addItem(item)

# Context menu to remove species
def _show_species_context_menu(self, pos):
    # Right-click on species → Remove Species option
```

### 2. Main Window Left Panel Updates (src/gui/main_window.py)

**Location**: Lines 60-63

**Changes**:
- Changed `left_panel` from `QWidget` to `QTabWidget`
- Updated minimum width from 200px to 200px (unchanged)
- Updated maximum width from 300px to 350px (wider for species list)

### 3. Application Integration (app.py)

**Location**: Lines 61-83

**Changes**:
- Moved Species Library panel from right panel to left panel
- Converted left panel to tabbed interface
- Added three tabs:
  1. **Species** (default) - Species Library panel
  2. **Tools** - Spline Tools panel
  3. **Spline Sets** - Spline Set panel
- Set Species tab as default (`setCurrentIndex(0)`)
- Right panel now only contains:
  1. **Parameters** - Rule Parameters panel
  2. **Intensity Layers** - Intensity Layer panel

## User Workflow

### 1. Browse Species Library

- **Left sidebar** shows Species Library panel by default
- Lists all available species (oak_tree, pine_tree, grass_short, etc.)
- Click species to see details (density, scale, rotation, etc.)

### 2. Create Intensity Layer

- **Right sidebar**: Intensity Layer panel
- Click "New Layer" to create layer
- Configure alpha source (e.g., Distance from Path)
- Configure subchannel source (e.g., Altitude)

### 3. Add Subchannels

- Click "Add Subchannel" (up to 3 times)
- Each subchannel gets a color badge (Red/Green/Blue)
- Name each subchannel (e.g., "Low Alt Trees", "Mid Alt Trees", "High Alt Trees")

### 4. Assign Species via Drag-and-Drop

- **Drag** a species from the left Species Library
- **Drop** onto a subchannel's "Assigned Species (drop here)" area
- Species appears in the subchannel's list with weight and density
- Confirmation dialog appears
- Repeat to assign multiple species to same subchannel

### 5. Remove Species

- **Right-click** on an assigned species in the list
- Select "Remove Species" from context menu
- Species is removed from subchannel

### 6. Configure Thresholds

- Adjust threshold sliders to control species distribution
- Threshold 1 (0.33): Red vs Green split
- Threshold 2 (0.67): Green vs Blue split

### 7. Generate and Export

- Click "Regenerate & Preview This Layer"
- View RGB composite showing all subchannels
- Export masks (each subchannel becomes a separate PNG)
- Use in Unreal Engine foliage spawner

## Export Format

Each intensity layer exports multiple masks:

- `LayerName_alpha.png`: Alpha mask (where foliage appears)
- `LayerName_subchannel_0.png`: Red channel (species 1)
- `LayerName_subchannel_1.png`: Green channel (species 2)
- `LayerName_subchannel_2.png`: Blue channel (species 3)
- `LayerName_RGB.png`: Composite preview (visualization only)

**Species Mapping JSON** (future enhancement):
```json
{
  "Forest Layer": {
    "subchannel_0": [
      {"species_name": "oak_tree", "density_multiplier": 1.0, "weight": 0.7},
      {"species_name": "bush_small", "density_multiplier": 1.5, "weight": 0.3}
    ],
    "subchannel_1": [
      {"species_name": "pine_tree", "density_multiplier": 1.0, "weight": 1.0}
    ],
    "subchannel_2": [
      {"species_name": "grass_tall", "density_multiplier": 2.0, "weight": 1.0}
    ]
  }
}
```

## Benefits

1. **Visual Organization**: Species library always visible in left sidebar
2. **Intuitive Assignment**: Drag-and-drop is more intuitive than dropdowns
3. **Multiple Species per Subchannel**: Mix species within same intensity range
4. **Weight Control**: Different species can have different spawn probabilities
5. **Reusable Library**: Species shared across all projects
6. **Easy Removal**: Right-click context menu for quick species removal

## Testing Checklist

- ✅ Species Library panel loads with default species
- ✅ Species Library moved to left sidebar (tab 1)
- ✅ Spline Tools in tab 2
- ✅ Spline Sets in tab 3
- ⏳ Can create/edit/delete species
- ⏳ Can drag species from library
- ⏳ Subchannel widget accepts dropped species
- ⏳ Multiple species can be assigned to one subchannel
- ⏳ Species list displays correctly in subchannel
- ⏳ Can remove species from subchannel via context menu
- ⏳ Species assignments save/load with project
- ⏳ Export includes species mapping JSON (future)

## Files Modified

1. **src/gui/intensity_layer_panel.py** (lines 43-206):
   - Updated `SubchannelWidget` class
   - Added drop support, species list display, remove via context menu

2. **src/gui/main_window.py** (lines 60-63):
   - Converted left panel to QTabWidget
   - Increased max width to 350px

3. **app.py** (lines 61-83):
   - Moved Species Library to left panel
   - Organized left panel as tabs (Species, Tools, Spline Sets)
   - Set Species as default tab

## Architecture Notes

### Data Flow

1. **Species Library** (src/models/species.py):
   - `SpeciesLibrary` singleton with JSON persistence
   - Default species loaded on startup
   - Global access via `get_global_library()`

2. **Species Assignment** (src/models/intensity_field.py):
   - `Subchannel.species_assignments`: List of `SpeciesAssignment`
   - `add_species(name, density, weight)`: Add species with validation
   - `remove_species(name)`: Remove species by name
   - Serialization via `to_dict()` / `from_dict()`

3. **UI Integration**:
   - `SpeciesLibraryPanel`: Drag source (already implemented)
   - `SubchannelWidget`: Drop target (newly implemented)
   - Qt signals: `subchannel_changed` emitted on species add/remove

### Drag-and-Drop Protocol

- **Mime Type**: Plain text (`mimeData.setText(species_name)`)
- **Drag Source**: `SpeciesLibraryPanel` (src/gui/species_library_panel.py)
- **Drop Target**: `SubchannelWidget` (src/gui/intensity_layer_panel.py)
- **Data Transfer**: Species name string
- **Validation**: `Subchannel.add_species()` checks for duplicates

## Future Enhancements

- Edit species weight/density after assignment (inline controls)
- Visual preview of species (thumbnails in library)
- Filter species by category (trees, grass, flowers, etc.)
- Import species library from JSON
- Bulk assign species to multiple subchannels
- Export species mapping JSON with masks
- Reorder species in subchannel (priority)
- Drag species between subchannels

## Known Issues

- Species mapping JSON export not yet implemented (requires export manager update)
- Weight and density cannot be edited after assignment (must remove and re-add)
- No validation that species exists in library (fails silently if species deleted)
- No thumbnails/icons for species in the list
