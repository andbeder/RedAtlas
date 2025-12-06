# Phase 2.4 UI Implementation Plan

**Status**: Planning
**Scope**: Implement GUI for Phase 2 features (species library, sub-layers, biome zones)

---

## Overview

Phase 2.4 adds UI components for all Phase 2 backend features:
- **Phase 2.1**: Sub-layer system with environmental influences
- **Phase 2.2**: Species library and assignments
- **Phase 2.3**: Biome zones with polygon drawing

---

## UI Components to Implement

### 1. Species Library Browser Panel

**Location**: New dockable panel (right side)

**Features:**
- List view of all species in global library
- Search/filter by name
- Species details view:
  - Display name, description
  - Mesh assets list
  - Spawning parameters (density, scale, rotation, etc.)
- Buttons:
  - "New Species" - Create new species
  - "Edit Species" - Edit selected species
  - "Delete Species" - Remove species
  - "Duplicate Species" - Copy species
- Drag-and-drop to sub-layers for assignment

**Implementation:**
```python
class SpeciesLibraryPanel(QWidget):
    species_selected = Signal(str)  # species_name
    species_dragged = Signal(str)   # For drag-and-drop

    def __init__(self, parent=None):
        # List view of species
        self.species_list = QListWidget()
        # Details panel
        self.details_panel = SpeciesDetailsWidget()
        # Toolbar with buttons
```

---

### 2. Species Editor Dialog

**Type**: Modal dialog

**Features:**
- Form for editing species properties:
  - Name (unique ID)
  - Display name
  - Description (optional)
  - Mesh assets (list, add/remove)
  - Base density slider (0-2.0)
  - Density std dev slider (0-1.0)
  - Minimum distance slider (0-1000cm)
  - Scale range (min/max sliders)
  - Rotation range (min/max sliders)
  - Surface alignment slider (0-1)
  - Cast shadows checkbox
  - Cull distance slider (0-20000cm)
- Validation
- OK/Cancel buttons

**Implementation:**
```python
class SpeciesEditorDialog(QDialog):
    def __init__(self, species=None, parent=None):
        # species=None for new, or existing FoliageSpecies for edit
        # Form with all fields
        # Validation on accept()
```

---

### 3. Sub-Layer Editor Panel

**Location**: Within RuleParametersPanel, per mask tab

**Features:**
- "Add Sub-Layer" button (max 3)
- For each sub-layer:
  - Name text field
  - Environmental influence sliders:
    - Hydrology strength (0-1)
    - Slope strength (0-1)
    - Noise modulation (0-1)
  - Species assignment section:
    - List of assigned species
    - Drag-and-drop from species library
    - Density multiplier slider per species (0-2.0)
    - Weight slider per species (0-1.0)
    - Remove button per species
  - "Remove Sub-Layer" button
  - Enabled checkbox
- RGB channel preview (R/G/B badges)

**Implementation:**
```python
class SubLayerWidget(QWidget):
    sub_layer_changed = Signal()

    def __init__(self, sub_layer, channel_color, parent=None):
        # channel_color = "R", "G", or "B"
        # Environmental influence sliders
        # Species assignment list
        # Drag-and-drop target
```

---

### 4. Biome Zone Tool (Viewport)

**Location**: Add to SplineToolsPanel

**New tool**: "Biome Zone" tool

**Features:**
- Polygon drawing mode:
  - Click to add vertices
  - Double-click or press Enter to close polygon
  - Escape to cancel
- Edit mode:
  - Click to select zone
  - Drag vertices to move
  - Delete key to remove vertex
  - Insert vertex on edge (Ctrl+click)
- Zone visualization:
  - Draw polygon outline
  - Fill with semi-transparent zone color
  - Show zone name label
  - Priority badge

**Implementation:**
```python
class BiomeZoneTool:
    def __init__(self, viewport):
        self.mode = "draw"  # or "edit"
        self.current_zone = None
        self.drawing_vertices = []

    def on_mouse_press(self, event):
        # Add vertex in draw mode
        # Select/drag in edit mode

    def on_mouse_move(self, event):
        # Preview vertex
        # Drag vertex in edit mode

    def on_key_press(self, event):
        # Enter/Double-click: finish polygon
        # Escape: cancel
        # Delete: remove vertex
```

---

### 5. Biome Zone Properties Panel

**Location**: New dockable panel (right side) or in RuleParametersPanel

**Features:**
- Zone list view (all zones in project)
- For selected zone:
  - Name text field
  - Priority spinner (integer)
  - Color picker button
  - Enabled checkbox
  - Density modifiers:
    - Global density multiplier slider (0-5.0)
    - Per-layer overrides:
      - Layer dropdown
      - Multiplier slider (0-5.0)
      - "Add Override" / "Remove Override" buttons
    - Disabled layers:
      - Checkboxes for each layer
- Buttons:
  - "New Zone" - Create new zone (enter draw mode)
  - "Delete Zone" - Remove zone
  - "Duplicate Zone" - Copy zone

**Implementation:**
```python
class BiomeZonePanel(QWidget):
    zone_selected = Signal(str)  # zone_id
    zone_changed = Signal()

    def __init__(self, parent=None):
        self.zone_list = QListWidget()
        self.properties_widget = BiomeZonePropertiesWidget()
```

---

### 6. Update RuleParametersPanel

**Changes to existing panel:**

For each mask tab:
- Add "Sub-Layers" section after mask settings
- Show SubLayerWidget for each sub-layer (up to 3)
- "Add Sub-Layer" button (disabled if 3 exist)
- RGB channel badges (R, G, B)

**Layout:**
```
[Mask Tab: "Flowers"]
├─ Band Settings
│  ├─ Start Distance slider
│  ├─ End Distance slider
│  └─ ...
├─ Mask Settings
│  ├─ Enabled checkbox
│  ├─ Strength slider
│  └─ ...
├─ Sub-Layers Section ← NEW
│  ├─ [Add Sub-Layer] button
│  ├─ Sub-Layer 1 (R channel)
│  │  ├─ Name: "Lush Plants"
│  │  ├─ Environmental Influences
│  │  │  ├─ Hydrology: ██████░░░░ 0.9
│  │  │  ├─ Slope: ██░░░░░░░░ 0.1
│  │  │  └─ Noise: ██░░░░░░░░ 0.2
│  │  └─ Species Assignments
│  │     ├─ wildflower (density×1.5, weight=1.0) [Remove]
│  │     ├─ fern (density×0.8, weight=0.5) [Remove]
│  │     └─ [Drag species here]
│  ├─ Sub-Layer 2 (G channel)
│  └─ Sub-Layer 3 (B channel)
└─ [Regenerate & Preview] button
```

---

### 7. Preview Mode Updates

**New preview modes in viewport:**

Existing:
- Heightmap
- Splines
- Individual masks
- Composite

**Add:**
- Sub-layer RGB (show RGB mask for layer)
- Sub-layer R/G/B (show individual channels)
- Slope map (grayscale visualization)
- Hydrology distance (grayscale, blue gradient)
- Biome zones (colored visualization)
- Biome density (grayscale multipliers)

**Implementation:**
Update `_create_preview_tab()` in RuleParametersPanel:
```python
self.preview_combo.addItems([
    "Heightmap",
    "Splines",
    "Composite",
    "--- Sub-Layers ---",
    "Flowers RGB",
    "Flowers R",
    "Flowers G",
    "Flowers B",
    "--- Environmental ---",
    "Slope Map",
    "Hydrology Distance",
    "--- Biomes ---",
    "Biome Zones",
    "Biome Density"
])
```

---

## Implementation Priority

### Phase 2.4.1: Core UI Components (High Priority)

1. **SubLayerWidget** - Edit sub-layers in mask tabs
   - Environmental influence sliders
   - Basic structure (no species assignment yet)
   - Integration with RuleParametersPanel

2. **Update RuleParametersPanel** - Add sub-layer section
   - "Add Sub-Layer" button
   - RGB channel display
   - Integration with existing mask generation

3. **Preview Modes** - Add new visualization modes
   - Slope map
   - Hydrology distance
   - RGB mask preview

### Phase 2.4.2: Species Library (Medium Priority)

4. **SpeciesLibraryPanel** - Browse species
   - List view
   - Details panel
   - Basic CRUD buttons

5. **SpeciesEditorDialog** - Edit species properties
   - Form with all fields
   - Validation

6. **Species Assignment UI** - Assign to sub-layers
   - Drag-and-drop from library to sub-layer
   - Species list in sub-layer widget
   - Density/weight controls

### Phase 2.4.3: Biome Zones (Lower Priority)

7. **BiomeZoneTool** - Draw polygons in viewport
   - Drawing mode
   - Edit mode
   - Visualization

8. **BiomeZonePanel** - Manage zones
   - Zone list
   - Properties editor
   - Density modifiers

---

## Technical Considerations

### Drag-and-Drop

Species assignment uses drag-and-drop:

```python
# Species Library (source)
class SpeciesLibraryPanel(QWidget):
    def __init__(self):
        self.species_list.setDragEnabled(True)
        self.species_list.setDragDropMode(QAbstractItemView.DragOnly)

    def mimeData(self, indexes):
        # Encode species name
        data = QMimeData()
        data.setText(species_name)
        return data

# Sub-Layer Widget (target)
class SubLayerWidget(QWidget):
    def __init__(self):
        self.setAcceptDrops(True)

    def dragEnterEvent(self, event):
        if event.mimeData().hasText():
            event.acceptProposedAction()

    def dropEvent(self, event):
        species_name = event.mimeData().text()
        self.add_species(species_name)
```

### Signal Flow

```
User Action → UI Widget → Signal → App Controller → Model Update → Regenerate Masks → Update Viewport
```

**Example: Add Sub-Layer**
```
[Add Sub-Layer] → SubLayerWidget.sub_layer_changed →
App._on_parameters_changed → project.rules update →
App.regenerate_masks → Viewport.update_overlay
```

### State Management

All state stored in data models:
- `Project.rules.custom_masks[name].sub_layers`
- `Project.biome_zones.zones`
- Global species library (singleton)

UI widgets read from and write to models, never maintain own state.

### Undo/Redo (Future)

Not in Phase 2.4, but design with undo in mind:
- All model changes as commands
- Command pattern for future undo stack

---

## UI Mockups

### Species Library Panel

```
┌─ Species Library ──────────────┐
│ [Search: ___________] [New]    │
│                                 │
│ ┌─────────────────────────┐   │
│ │ • oak_tree              │   │
│ │ • pine_tree             │   │
│ │ • grass_short           │   │
│ │ • grass_tall            │   │
│ │ • wildflower      ◄─────┼─┐ │
│ │ • fern                  │ │ │
│ │ • bush_small            │ │ │
│ └─────────────────────────┘ │ │
│                              │ │
│ ┌─ Details ────────────────┐ │ │
│ │ Name: wildflower         │ │ │
│ │ Display: Wildflower Mix  │ │ │
│ │                          │ │ │
│ │ Base Density: 1.0        │ │ │
│ │ Min Distance: 80cm       │ │ │
│ │ Scale: 0.7 - 1.3         │ │ │
│ └──────────────────────────┘ │ │
│                              │ │
│ [Edit] [Delete] [Duplicate]  │ │
└──────────────────────────────┘ │
                                  │
         Drag to sub-layer ──────┘
```

### Sub-Layer Widget (in Mask Tab)

```
┌─ Sub-Layers ────────────────────────────┐
│ [Add Sub-Layer]                         │
│                                          │
│ ┌─ Sub-Layer 1 (R) ────────────────┐   │
│ │ Name: [Lush Plants____] [Remove] │   │
│ │                                   │   │
│ │ Environmental Influences:         │   │
│ │ Hydrology: ██████████░ 0.9        │   │
│ │ Slope:     ██░░░░░░░░░ 0.1        │   │
│ │ Noise:     ████░░░░░░░ 0.2        │   │
│ │                                   │   │
│ │ Species Assignments:              │   │
│ │ • wildflower                      │   │
│ │   Density×1.5  Weight=1.0 [×]     │   │
│ │ • fern                            │   │
│ │   Density×0.8  Weight=0.5 [×]     │   │
│ │ [Drop species here]               │   │
│ └───────────────────────────────────┘   │
│                                          │
│ ┌─ Sub-Layer 2 (G) ────────────────┐   │
│ │ ...                               │   │
│ └───────────────────────────────────┘   │
└──────────────────────────────────────────┘
```

### Biome Zone Panel

```
┌─ Biome Zones ──────────────────┐
│ [New Zone] [Delete]            │
│                                 │
│ ┌─────────────────────────┐   │
│ │ ► Dense Forest (P:1)    │   │
│ │   Sparse Desert (P:2)   │   │
│ │   Rocky Mountains (P:3) │   │
│ └─────────────────────────┘   │
│                                 │
│ ┌─ Properties ────────────────┐│
│ │ Name: [Dense Forest_____]  ││
│ │ Priority: [1_] Color: [■]  ││
│ │ ☑ Enabled                  ││
│ │                            ││
│ │ Density Modifiers:         ││
│ │ Global: ████████░░ 2.0     ││
│ │                            ││
│ │ Layer Overrides:           ││
│ │ • Flowers → 3.0x      [×]  ││
│ │ • Grass → 0.5x        [×]  ││
│ │ [Add Override...]          ││
│ │                            ││
│ │ Disabled Layers:           ││
│ │ ☐ Flowers                  ││
│ │ ☐ Grass                    ││
│ │ ☑ Trees                    ││
│ └────────────────────────────┘│
└─────────────────────────────────┘
```

---

## Testing Strategy

### Unit Tests
- Individual widget creation
- Signal emission
- State synchronization

### Integration Tests
- Full workflow: create sub-layer → assign species → generate masks
- Biome zone: draw polygon → set modifiers → generate masks
- Species library: create species → assign to sub-layer → export manifest

### Manual Testing
- UI responsiveness
- Drag-and-drop functionality
- Preview modes
- Edge cases (max sub-layers, zone overlap, etc.)

---

## Implementation Phases

### Week 1: Core Sub-Layer UI
- SubLayerWidget
- Update RuleParametersPanel
- Preview modes
- Basic integration test

### Week 2: Species Library
- SpeciesLibraryPanel
- SpeciesEditorDialog
- Drag-and-drop assignment
- Integration test

### Week 3: Biome Zones
- BiomeZoneTool
- BiomeZonePanel
- Zone drawing/editing
- Integration test

### Week 4: Polish & Testing
- Bug fixes
- Performance optimization
- Documentation
- Full workflow testing

---

## Known Challenges

1. **Complex Widget Hierarchy**
   - Many nested widgets with signal propagation
   - Solution: Careful signal routing, avoid loops

2. **Drag-and-Drop**
   - Cross-panel drag-and-drop can be tricky
   - Solution: Use QMimeData with species names

3. **Polygon Editing**
   - Viewport already handles spline editing
   - Solution: Separate tool mode, reuse patterns

4. **Performance**
   - Many sliders triggering regeneration
   - Solution: Debounce signals, manual regenerate button

5. **State Synchronization**
   - UI must stay in sync with models
   - Solution: Single source of truth (data models), UI reads on update

---

## Dependencies

**Required PySide6 widgets:**
- QListWidget (species list, zone list)
- QDialog (species editor)
- QDockWidget (species library panel, biome panel)
- QSlider (all numerical inputs)
- QComboBox (dropdowns)
- QPushButton (actions)
- QColorDialog (color picker)
- QMimeData (drag-and-drop)
- QGraphicsScene/View (viewport drawing)

**No new external dependencies** - all PySide6 built-in.

---

## Success Criteria

Phase 2.4 is complete when:

1. ✓ User can create/edit sub-layers with environmental influences
2. ✓ User can browse/create/edit species in global library
3. ✓ User can drag-and-drop species to sub-layers
4. ✓ User can draw/edit biome zone polygons
5. ✓ User can set zone modifiers (density, per-layer overrides)
6. ✓ All preview modes work (RGB, slope, hydrology, biomes)
7. ✓ Full workflow test passes: create project → add layers → assign species → draw zones → export
8. ✓ No crashes, no data loss, responsive UI

---

## Next Steps

After planning approval:
1. Start with **Phase 2.4.1: Core UI Components**
2. Implement SubLayerWidget first (isolated, testable)
3. Integrate with RuleParametersPanel
4. Add preview modes
5. Test sub-layer workflow end-to-end
6. Move to Phase 2.4.2 (Species Library)
7. Move to Phase 2.4.3 (Biome Zones)

---

**Status**: Plan complete, awaiting implementation approval.
