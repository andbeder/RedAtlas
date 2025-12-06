# Feature: Species Library with Drag-and-Drop Assignment

## Overview

This feature moves the Species Library to the left sidebar and enables drag-and-drop assignment of multiple species to each subchannel. Each subchannel can have multiple species assigned with different weights and densities.

## Current Implementation Status

### ✅ Already Implemented

1. **Data Models** (`src/models/species.py`):
   - `FoliageSpecies`: Full species definition with UE parameters
   - `SpeciesAssignment`: Species-to-subchannel assignment with weight/density
   - `SpeciesLibrary`: Global library with JSON persistence
   - Default species library with 7 example species

2. **Species Library Panel** (`src/gui/species_library_panel.py`):
   - List view of all species
   - Drag-enabled species items
   - CRUD operations (Create, Read, Update, Delete, Duplicate)
   - Details panel showing species properties
   - Already has drag support implemented

3. **Subchannel Model** (`src/models/intensity_field.py`):
   - `Subchannel.species_assignments`: List of SpeciesAssignment
   - `add_species()` / `remove_species()` methods
   - Serialization support (to_dict/from_dict)

### ⏳ Needs Implementation

1. **SubchannelWidget Drop Target** (`src/gui/intensity_layer_panel.py` line 43-114):
   - Add `setAcceptDrops(True)` to enable drop target
   - Implement `dragEnterEvent()` to accept species drags
   - Implement `dropEvent()` to add species to subchannel
   - Add species list display area (QListWidget or labels)
   - Add remove button for each assigned species

2. **Main Window Integration** (`src/gui/main_window.py`):
   - Add Species Library panel to left sidebar
   - Currently only has Spline Tools and Spline Sets panels
   - Use QTabWidget or vertical splitter to accommodate all panels

3. **Project Serialization** (`src/models/project.py`):
   - Species assignments already serialized via Subchannel.to_dict()
   - Verify species names resolve correctly when loading project

## Implementation Details

### SubchannelWidget with Drop Support

**Location**: `src/gui/intensity_layer_panel.py` (SubchannelWidget class, lines 43-114)

**Changes needed**:

```python
class SubchannelWidget(QWidget):
    def __init__(self, subchannel: Subchannel, index: int, parent=None):
        super().__init__(parent)
        self.subchannel = subchannel
        self.index = index

        # Enable drop
        self.setAcceptDrops(True)

        self._setup_ui()
        self._load_from_model()

    def _setup_ui(self):
        layout = QVBoxLayout(self)  # Changed from QHBoxLayout

        # Header row (color badge + name + remove button)
        header_layout = QHBoxLayout()
        # ... existing badge and name field ...
        layout.addLayout(header_layout)

        # Species list area
        species_group = QGroupBox("Assigned Species (drop here)")
        species_group.setAcceptDrops(True)  # Also enable on group
        species_layout = QVBoxLayout(species_group)

        self.species_list_widget = QListWidget()
        self.species_list_widget.setMaximumHeight(100)
        species_layout.addWidget(self.species_list_widget)

        layout.addWidget(species_group)

        # Refresh species list
        self._refresh_species_list()

    def _refresh_species_list(self):
        """Display assigned species."""
        self.species_list_widget.clear()

        from models.species import get_global_library
        library = get_global_library()

        for assignment in self.subchannel.species_assignments:
            species = library.get_species(assignment.species_name)
            if species:
                item_text = f"{species.display_name} (weight={assignment.weight:.2f})"
                item = QListWidgetItem(item_text)
                item.setData(Qt.UserRole, assignment.species_name)
                self.species_list_widget.addItem(item)

    def dragEnterEvent(self, event):
        """Accept species drags."""
        if event.mimeData().hasText():
            # Check if it's a species drag (mime data contains species name)
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event):
        """Handle species drop."""
        species_name = event.mimeData().text()

        try:
            # Add species to subchannel
            self.subchannel.add_species(species_name, density_multiplier=1.0, weight=1.0)
            self._refresh_species_list()
            self.subchannel_changed.emit()
            event.acceptProposedAction()

            QMessageBox.information(
                self,
                "Species Added",
                f"Added species '{species_name}' to subchannel '{self.subchannel.name}'"
            )
        except ValueError as e:
            # Species already assigned
            QMessageBox.warning(self, "Cannot Add Species", str(e))
            event.ignore()
```

### Main Window Integration

**Location**: `src/gui/main_window.py` (lines 61-63, left panel setup)

**Changes needed**:

```python
# In _setup_ui() method:

# Left panel - Add tabbed interface
self.left_panel = QTabWidget()
self.left_panel.setMinimumWidth(200)
self.left_panel.setMaximumWidth(350)

# Create panels
from gui.spline_tools_panel import SplineToolsPanel
from gui.spline_set_panel import SplineSetPanel
from gui.species_library_panel import SpeciesLibraryPanel

self.spline_tools_panel = SplineToolsPanel()
self.spline_set_panel = SplineSetPanel()
self.species_library_panel = SpeciesLibraryPanel()

# Add tabs
self.left_panel.addTab(self.species_library_panel, "Species")
self.left_panel.addTab(self.spline_tools_panel, "Tools")
self.left_panel.addTab(self.spline_set_panel, "Spline Sets")

# Set Species tab as default
self.left_panel.setCurrentIndex(0)
```

## User Workflow

### 1. Browse Species Library

- Left sidebar shows Species Library panel by default
- Lists all available species (oak_tree, pine_tree, grass_short, etc.)
- Click species to see details (density, scale, rotation, etc.)

### 2. Create Intensity Layer

- Right sidebar: Intensity Layer panel
- Click "New" to create layer
- Configure alpha source (e.g., Distance from Water)
- Configure subchannel source (e.g., Altitude)

### 3. Add Subchannels

- Click "Add Subchannel" (up to 3 times)
- Each subchannel gets a color badge (Red/Green/Blue)
- Name each subchannel (e.g., "Low Alt Trees", "Mid Alt Trees", "High Alt Trees")

### 4. Assign Species via Drag-and-Drop

- **Drag** a species from the left Species Library
- **Drop** onto a subchannel widget (the "Assigned Species" area)
- Species appears in the subchannel's list
- Repeat to assign multiple species to same subchannel

### 5. Configure Thresholds

- Adjust threshold sliders to control species distribution
- Threshold 1 (0.33): Red vs Green split
- Threshold 2 (0.67): Green vs Blue split

### 6. Generate and Export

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

**Species Mapping JSON** (new file):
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

## Unreal Engine Integration

In UE, use the Red Atlas Foliage plugin:

1. **Import masks** as textures (sRGB OFF)
2. **Import species mapping JSON** (or manually configure)
3. **RedAtlasFoliageComponent** reads masks and spawns species:
   - Subchannel 0 (Red) → spawn oak_tree (70%) + bush_small (30%)
   - Subchannel 1 (Green) → spawn pine_tree (100%)
   - Subchannel 2 (Blue) → spawn grass_tall (100%)

## Benefits

1. **Visual Organization**: Species library always visible in left sidebar
2. **Intuitive Assignment**: Drag-and-drop is more intuitive than dropdowns
3. **Multiple Species per Subchannel**: Mix species within same intensity range
4. **Weight Control**: Different species can have different spawn probabilities
5. **Reusable Library**: Species shared across all projects

## Files to Modify

1. **`src/gui/intensity_layer_panel.py`**:
   - Update `SubchannelWidget` class (lines 43-114)
   - Add drop support, species list display, remove buttons

2. **`src/gui/main_window.py`**:
   - Add Species Library panel to left sidebar (lines 61-85)
   - Convert left panel to QTabWidget with 3 tabs

3. **`app.py`** (if needed):
   - Wire up species library signals (species_added, species_removed, etc.)
   - Ensure species library is initialized on app startup

## Testing Checklist

- ✅ Species Library panel loads with default species
- ⏳ Can create/edit/delete species
- ⏳ Can drag species from library
- ⏳ Subchannel widget accepts dropped species
- ⏳ Multiple species can be assigned to one subchannel
- ⏳ Species list displays correctly in subchannel
- ⏳ Can remove species from subchannel
- ⏳ Species assignments save/load with project
- ⏳ Export includes species mapping JSON

## Future Enhancements

- Edit species weight/density after assignment (inline controls)
- Visual preview of species (thumbnails in library)
- Filter species by category (trees, grass, flowers, etc.)
- Import species library from JSON
- Bulk assign species to multiple subchannels
