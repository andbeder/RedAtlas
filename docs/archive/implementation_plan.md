# Implementation Plan for Path-Based Procedural Foliage Mask Generator

**Project Name:** Path-Based Procedural Foliage Mask Generator
**Target Engine:** Unreal Editor 5.5
**Date:** 2025-11-22
**Status:** Planning Phase

---

## Overview
Building a standalone Python application with PySide6 GUI that generates procedural foliage masks from heightmaps and user-drawn path splines for Unreal Engine 5.5.

---

## Phase 1: Core Foundation

### 1. Project Setup
**Dependencies:**
- Python 3.11+
- PySide6 (Qt GUI framework)
- Pillow (16-bit PNG I/O)
- NumPy (array operations)
- OpenCV (distance transforms, rasterization)
- SciPy (falloff curves)
- Shapely (optional geometry operations)

**Directory Structure:**
```
red-atlas/
├── src/
│   ├── core/          # Core engine logic
│   ├── gui/           # PySide6 UI components
│   ├── models/        # Data models
│   └── utils/         # Helper utilities
├── tests/             # Unit and integration tests
├── assets/            # Sample heightmaps, icons
├── exports/           # Default export directory
├── requirements.txt
└── main.py
```

**Configuration Management:**
- Project settings persistence
- User preferences (default export paths, UI layout)

---

### 2. Data Models
*References: requirements.md:38-49, 87-98*

**Heightmap Class:**
- Store PNG data as NumPy array
- Track resolution (width, height)
- Pixel coordinate system management
- Validate 16-bit grayscale format

**Spline Class:**
- Control points list (x, y in pixel coordinates)
- Interpolation type (Catmull-Rom or Bezier)
- Closed/open flag
- Unique ID for multi-spline support

**RuleParameters Class:**
- Global parameters:
  - `PathWidthPx` (default 8)
  - `NearBandStartPx` (default 8)
  - `NearBandEndPx` (default 40)
  - `FarBandStartPx` (default 80)
  - `FalloffCurve` (Linear, Smoothstep, Gaussian)
- Per-mask settings:
  - `Enabled` toggle
  - `Invert` toggle
  - `Strength` multiplier (0–1)

**Project Class:**
- Aggregate all project data
- Heightmap reference
- Spline collection
- Rule parameters
- Metadata (name, creation date, etc.)
- JSON serialization/deserialization

---

## Phase 2: Core Logic Engine

### 3. Heightmap Processing
*Requirements: FR-1, FR-2, AC-1*

**HeightmapLoader Module:**
- Import 16-bit grayscale PNG validation
- Pillow-based loading with bit-depth verification
- Memory-efficient handling for up to 8192×8192
- Error handling for corrupt/invalid files
- Coordinate system mapping (pixel space → world space)

**Key Functions:**
```python
load_heightmap(file_path: str) -> Heightmap
validate_png_format(file_path: str) -> bool
get_pixel_value(x: int, y: int) -> int
```

---

### 4. Spline Geometry System
*Requirements: FR-4, FR-5, FR-6, FR-7, AC-2*

**SplineManager Module:**
- Control point management (add/move/delete operations)
- Spline interpolation algorithms:
  - Catmull-Rom for smooth curves
  - Bezier for precise control
- Dense polyline sampling (for rasterization)
- Multi-spline support with IDs

**JSON Serialization Format:**
*Per requirements.md:138-152*
```json
{
  "splines": [
    {
      "id": "path_01",
      "closed": false,
      "points": [
        {"x": 120.5, "y": 430.2},
        {"x": 200.0, "y": 460.0}
      ]
    }
  ]
}
```

**Key Functions:**
```python
create_spline(points: List[Point]) -> Spline
interpolate_spline(spline: Spline, samples: int) -> List[Point]
save_splines_json(splines: List[Spline], path: str)
load_splines_json(path: str) -> List[Spline]
```

---

### 5. Distance Field Generator
*Requirements: FR-8, FR-9, TR-2, TR-3, AC-7*

**DistanceFieldGenerator Module:**
- Rasterize all splines to binary image
- Use `cv2.distanceTransform` for efficient computation
- Per-pixel shortest distance to any spline
- Distance units: pixels (with optional meter conversion)

**Performance Targets:**
- ≤ 5 seconds for 2k × 2k maps
- ≤ 20 seconds for 8k × 8k maps
- Deterministic output for repeatability

**Algorithm:**
1. Create blank binary image (heightmap resolution)
2. Rasterize all spline polylines using `cv2.polylines`
3. Apply `cv2.distanceTransform(binary_img, cv2.DIST_L2, cv2.DIST_MASK_PRECISE)`
4. Return distance field as float32 NumPy array

**Key Functions:**
```python
rasterize_splines(splines: List[Spline], resolution: Tuple[int, int]) -> np.ndarray
compute_distance_field(binary_mask: np.ndarray) -> np.ndarray
```

---

### 6. Mask Generation Engine
*Requirements: FR-10, FR-11, FR-12, FR-14, AC-3, AC-4, AC-5*

**MaskGenerator Module:**
- Generate three primary masks from distance field
- Apply distance-based rules with falloff curves
- Support per-mask modifiers (invert, strength)

**Mask Types:**

1. **Path/Dirt Mask**
   - Logic: `distance ≤ PathWidthPx` → 1.0, else falloff to 0
   - Use case: Dirt material on spline paths

2. **Near-Path Flowers/Small Plants Mask**
   - Logic: `NearBandStartPx ≤ distance ≤ NearBandEndPx` → 1.0 with edge falloff
   - Use case: Spawn flowers near trails

3. **Far-From-Path Long Grass Mask**
   - Logic: `distance ≥ FarBandStartPx` → 1.0, smooth ramp from NearBandEnd
   - Use case: Dense grass away from paths

**Falloff Curve Implementations:**
- **Linear:** `1.0 - (distance - start) / (end - start)`
- **Smoothstep:** `smoothstep(start, end, distance)`
- **Gaussian:** `exp(-((distance - center)^2) / (2 * sigma^2))`

**Key Functions:**
```python
generate_path_mask(distance_field: np.ndarray, rules: RuleParameters) -> np.ndarray
generate_flowers_mask(distance_field: np.ndarray, rules: RuleParameters) -> np.ndarray
generate_grass_mask(distance_field: np.ndarray, rules: RuleParameters) -> np.ndarray
apply_falloff_curve(values: np.ndarray, curve_type: str) -> np.ndarray
apply_mask_modifiers(mask: np.ndarray, invert: bool, strength: float) -> np.ndarray
```

---

## Phase 3: GUI Implementation

### 7. Main Window Architecture
*Requirements: UR-1 to UR-5*

**MainWindow (PySide6 QMainWindow):**
- Menu bar:
  - File: New Project, Open, Save, Save As, Export
  - View: Toggle panels, zoom controls
  - Help: Documentation, About
- Toolbar: Quick access to common tools
- Status bar: Resolution info, cursor coordinates, generation time

**Layout (QSplitter-based):**
```
┌─────────────────────────────────────────────────┐
│              Menu Bar & Toolbar                 │
├──────────┬──────────────────────┬───────────────┤
│          │                      │               │
│  Spline  │                      │     Rule      │
│  Tools   │    Map Viewport      │  Parameters   │
│  Panel   │   (QGraphicsView)    │     Panel     │
│  (Left)  │                      │    (Right)    │
│          │                      │               │
├──────────┴──────────────────────┴───────────────┤
│                 Status Bar                      │
└─────────────────────────────────────────────────┘
```

**Key Components:**
```python
class MainWindow(QMainWindow):
    def __init__(self):
        self.viewport = MapViewport()
        self.spline_tools = SplineToolsPanel()
        self.rules_panel = RuleParametersPanel()
        self.project = Project()
```

---

### 8. Interactive Map Viewport
*Requirements: FR-2, FR-6, UR-1, UR-4*

**MapViewport (QGraphicsView/QGraphicsScene):**
- 2D orthographic view with zoom/pan
- Mouse wheel zoom (centered on cursor)
- Middle mouse drag for panning
- Keyboard shortcuts (Ctrl+0 for fit-to-view)

**Rendering Layers (Z-order from back to front):**
1. Heightmap base layer (grayscale visualization)
2. Mask preview overlay (colored/transparent)
3. Spline curves (bright contrasting color)
4. Control point handles (when in edit mode)
5. Cursor feedback (distance markers, etc.)

**Preview Modes:**
- Heightmap only
- Splines only
- Individual mask preview (Path/Flowers/Grass)
- Composite false-color overlay (R=Path, G=Flowers, B=Grass)

**Key Methods:**
```python
class MapViewport(QGraphicsView):
    def set_heightmap(self, heightmap: Heightmap)
    def add_spline(self, spline: Spline)
    def set_preview_mode(self, mode: PreviewMode)
    def update_mask_overlay(self, mask: np.ndarray)
    def wheelEvent(self, event: QWheelEvent)  # Zoom
    def mousePressEvent(self, event: QMouseEvent)  # Pan/draw
```

---

### 9. Spline Editing Tools
*Requirements: FR-4, FR-5, FR-6*

**SplineToolsPanel (QWidget):**
- Tool buttons:
  - Draw new spline
  - Edit existing spline (move control points)
  - Delete control points
  - Delete entire spline
  - Select spline
- Active spline indicator
- Spline list view (with visibility toggles)

**Interaction Modes:**

**Draw Mode:**
- Click to add control points sequentially
- Double-click or press Enter to finish
- ESC to cancel
- Visual feedback: temporary line from last point to cursor

**Edit Mode:**
- Click and drag control point handles
- Delete key to remove selected point
- Ctrl+Z for undo
- Visual feedback: highlighted control points, tangent handles

**Visual Design:**
- Control points: Large circular handles (8-10px radius)
- Spline curves: Anti-aliased lines (2-3px width)
- Contrast color: Bright cyan/magenta on dark heightmap
- Selected state: Yellow highlight

**Key Methods:**
```python
class SplineToolsPanel(QWidget):
    def set_tool_mode(self, mode: ToolMode)
    def on_spline_created(self, spline: Spline)
    def on_point_moved(self, spline_id: str, point_index: int, new_pos: Point)
    def delete_selected_point()
```

---

### 10. Rule Parameters Panel
*Requirements: FR-13, UR-3*

**RuleParametersPanel (QWidget):**

**Global Parameters Section:**
- Path Width (slider, 1-100 px, default 8)
- Near Band Start (slider, linked to Path Width)
- Near Band End (slider, 1-200 px, default 40)
- Far Band Start (slider, 1-500 px, default 80)
- Falloff Curve (dropdown: Linear, Smoothstep, Gaussian)

**Per-Mask Controls (Collapsible groups):**

**Path/Dirt Mask:**
- Enabled checkbox
- Invert checkbox
- Strength slider (0.0-1.0)

**Flowers Mask:**
- Enabled checkbox
- Invert checkbox
- Strength slider (0.0-1.0)

**Grass Mask:**
- Enabled checkbox
- Invert checkbox
- Strength slider (0.0-1.0)

**Preview Section:**
- Preview mode radio buttons (see UR-4)
- Regenerate button (manual trigger)
- Auto-update checkbox (live preview)

**UI/UX Details:**
- Value labels show current numeric value
- Sliders emit signals on value change
- Debounce updates (300ms delay for smooth dragging)
- Visual separator between sections

**Key Methods:**
```python
class RuleParametersPanel(QWidget):
    def get_rule_parameters(self) -> RuleParameters
    def set_rule_parameters(self, rules: RuleParameters)
    def on_parameter_changed(self)  # Signal emission
```

---

### 11. Preview System
*Requirements: FR-12, UR-4*

**PreviewManager Module:**
- Cache distance field until splines change
- Generate masks on-demand based on preview mode
- Convert NumPy arrays to QImage for display
- Apply false-coloring for composite view

**Caching Strategy:**
- Distance field: Regenerate only when splines modified
- Individual masks: Regenerate when rules change
- Composite: Regenerate when any mask changes

**False-Color Mapping:**
```python
# Composite RGB preview
red_channel = path_mask * 255
green_channel = flowers_mask * 255
blue_channel = grass_mask * 255
composite_image = np.stack([red_channel, green_channel, blue_channel], axis=2)
```

**Performance Optimization:**
- Use Qt's image format conversion efficiently
- Downsample preview for large maps (optional)
- Background thread for mask generation (QThread)
- Progress feedback for slow operations

**Key Methods:**
```python
class PreviewManager:
    def update_distance_field(self, splines: List[Spline])
    def generate_preview(self, mode: PreviewMode, rules: RuleParameters) -> QImage
    def get_cached_distance_field(self) -> np.ndarray
```

---

## Phase 4: Export & Persistence

### 12. Export Functionality
*Requirements: FR-15, FR-16, AC-6*

**ExportManager Module:**
- Generate three 8-bit grayscale PNGs (16-bit optional)
- Metadata JSON generation
- Batch export with progress feedback
- Export validation (resolution matching)

**File Naming Convention:**
```
<ProjectName>_Mask_Path.png
<ProjectName>_Mask_Flowers.png
<ProjectName>_Mask_Grass.png
<ProjectName>_Splines.json
<ProjectName>_Metadata.json
```

**Metadata JSON Format:**
*Per requirements.md:156-177*
```json
{
  "heightmap": {
    "file": "MyMap.png",
    "width": 4033,
    "height": 4033
  },
  "rules": {
    "PathWidthPx": 8,
    "NearBandStartPx": 8,
    "NearBandEndPx": 40,
    "FarBandStartPx": 80,
    "FalloffCurve": "Smoothstep"
  },
  "exports": [
    "MyProject_Mask_Path.png",
    "MyProject_Mask_Flowers.png",
    "MyProject_Mask_Grass.png"
  ],
  "generated_at": "2025-11-22T09:00:00-05:00"
}
```

**Export Workflow:**
1. User clicks "Export" button
2. Folder selection dialog (QFileDialog)
3. Generate all masks in background thread
4. Save PNGs with Pillow (ensure 8-bit grayscale)
5. Export splines JSON
6. Export metadata JSON
7. Show completion dialog with file paths

**Validation:**
- Verify all masks match heightmap resolution
- Check write permissions on export folder
- Warn if overwriting existing files

**Key Methods:**
```python
class ExportManager:
    def export_project(self, project: Project, export_dir: str, bit_depth: int = 8)
    def save_mask_png(self, mask: np.ndarray, file_path: str, bit_depth: int)
    def generate_metadata_json(self, project: Project) -> dict
    def validate_export_resolution(self, masks: List[np.ndarray]) -> bool
```

---

### 13. Project Serialization
*Requirements: FR-3, AC-2*

**Project File Format (.json):**
```json
{
  "project_name": "MyTerrainProject",
  "version": "1.0",
  "heightmap": {
    "file_path": "C:/Maps/MyMap.png",
    "width": 4033,
    "height": 4033
  },
  "splines": [ /* see spline JSON format */ ],
  "rules": { /* see rule parameters */ },
  "ui_state": {
    "viewport_zoom": 1.0,
    "viewport_center": {"x": 2016, "y": 2016}
  },
  "created_at": "2025-11-22T08:00:00-05:00",
  "modified_at": "2025-11-22T09:30:00-05:00"
}
```

**Save/Load Workflow:**

**Save Project:**
1. Serialize all project data to JSON
2. Write to .json file (QFileDialog for "Save As")
3. Update recent projects list
4. Mark project as "saved" (no unsaved changes indicator)

**Load Project:**
1. Parse JSON file
2. Validate heightmap path (prompt if missing)
3. Reconstruct splines from control points
4. Apply rule parameters
5. Restore UI state (viewport position, zoom)
6. Regenerate distance field and previews

**Auto-Save:**
- Optional auto-save every 5 minutes
- Temporary backup file (.autosave.json)
- Prompt to recover on crash

**Key Methods:**
```python
class ProjectSerializer:
    def save_project(self, project: Project, file_path: str)
    def load_project(self, file_path: str) -> Project
    def validate_project_file(self, file_path: str) -> bool
```

---

### 14. Validation & Testing
*Requirements: AC-1 to AC-7, TR-1, TR-2, TR-3*

**Unit Tests:**
- Distance field accuracy (compare against known results)
- Spline interpolation correctness
- Mask generation rule logic
- Falloff curve implementations
- JSON serialization round-trip

**Integration Tests:**
- Full export workflow (load heightmap → draw spline → generate masks → export)
- Project save/load integrity
- Mask resolution alignment with heightmap
- Parameter change propagation through UI

**Performance Benchmarks:**
- 2048×2048 heightmap: distance field < 5 seconds
- 4096×4096 heightmap: distance field < 12 seconds
- 8192×8192 heightmap: distance field < 20 seconds
- Memory usage validation (no crashes on 8k maps)

**Determinism Testing:**
- Generate masks twice with identical inputs
- Pixel-by-pixel comparison (should be identical)
- Hash comparison of exported PNGs

**Unreal Engine Integration Testing:**
- Import exported masks into UE 5.5
- Overlay on landscape with same heightmap
- Verify pixel-perfect alignment (AC-6)
- Test with landscape material layer blending
- Test with procedural foliage spawner

**Test Cases:**
```python
def test_distance_field_determinism():
    # Generate twice, compare hashes

def test_mask_alignment():
    # Verify mask resolution matches heightmap

def test_export_format():
    # Validate PNG bit-depth, grayscale mode

def test_performance_2k():
    # Assert distance field generation < 5 seconds
```

---

## Phase 5: Packaging & Documentation

### 15. PyInstaller Build

**Build Configuration:**
```python
# build.spec
a = Analysis(['main.py'],
             pathex=['C:/Users/andbe/git/red-atlas'],
             binaries=[],
             datas=[('assets', 'assets')],
             hiddenimports=['cv2', 'scipy', 'shapely'],
             hookspath=[],
             runtime_hooks=[],
             excludes=[],
             win_no_prefer_redirects=False,
             win_private_assemblies=False,
             cipher=None,
             noarchive=False)
```

**Build Targets:**
- Single-file executable (slower startup, portable)
- Folder distribution (faster startup, more files)

**Windows Installer:**
- NSIS or Inno Setup script
- Desktop shortcut creation
- .json file association (optional)
- Start menu entry

**Testing Distribution:**
- Test on clean Windows machine (no Python installed)
- Verify all dependencies bundled
- Check file size (target < 100 MB)

---

### 16. User Documentation

**Quick Start Guide (README.md):**
1. Installation instructions
2. Creating your first project
3. Drawing splines
4. Adjusting parameters
5. Exporting masks
6. Importing into Unreal Engine

**User Manual (docs/user_manual.md):**
- Detailed UI walkthrough
- Spline editing techniques
- Rule parameter explanations (with visual examples)
- Preview mode descriptions
- Export options and settings
- Troubleshooting common issues

**Unreal Engine Integration Guide (docs/ue_integration.md):**
- Importing heightmaps into UE
- Landscape creation workflow
- Importing mask textures (correct settings)
- Setting up landscape material layers
- Configuring procedural foliage spawners
- Testing and iteration workflow

**Developer Documentation (docs/developer.md):**
- Architecture overview
- Code structure
- Adding new mask types
- Custom falloff curves
- Extending the spline system

**Video Tutorials (future):**
- 5-minute quick start
- Advanced spline techniques
- UE integration walkthrough

---

## Technical Architecture Summary

```
┌─────────────────────────────────────────────────────────┐
│                  PySide6 GUI Layer                      │
│  ┌──────────────┬────────────────┬──────────────────┐   │
│  │ MainWindow   │  MapViewport   │  Panels          │   │
│  │              │ (QGraphicsView)│ (Tools, Rules)   │   │
│  └──────────────┴────────────────┴──────────────────┘   │
└─────────────────────┬───────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────┐
│           Application Controller Layer                  │
│  ┌──────────────────────────────────────────────────┐   │
│  │  Event Handlers, State Management, Signals       │   │
│  └──────────────────────────────────────────────────┘   │
└─────────────────────┬───────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────┐
│              Core Engine Layer                          │
│  ┌─────────────────┬──────────────────┬──────────────┐  │
│  │ HeightmapLoader │ SplineManager    │ PreviewMgr   │  │
│  ├─────────────────┼──────────────────┼──────────────┤  │
│  │ DistanceField   │ MaskGenerator    │ ExportMgr    │  │
│  │ Generator       │                  │              │  │
│  └─────────────────┴──────────────────┴──────────────┘  │
│         (NumPy, OpenCV, Pillow, SciPy)                  │
└─────────────────────┬───────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────┐
│              Data Model Layer                           │
│  ┌──────────────────────────────────────────────────┐   │
│  │  Project, Heightmap, Spline, RuleParameters      │   │
│  │  ProjectSerializer (JSON I/O)                    │   │
│  └──────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
```

---

## Implementation Priorities

### Must-Have (v1.0):
- ✅ All FR-1 through FR-16 requirements
- ✅ Three core masks (Path, Flowers, Grass)
- ✅ Spline draw/edit functionality
- ✅ Export to PNG + metadata JSON
- ✅ Save/load projects
- ✅ Performance targets met (TR-2)

### Should-Have (v1.1):
- Multi-threaded mask generation
- Undo/redo system
- Spline snapping/grid
- Keyboard shortcuts
- Detailed error messages

### Nice-to-Have (v1.5):
- Additional falloff curve types (exponential, custom)
- Noise modulation on masks
- Multi-channel packed exports (RGB)
- Batch processing multiple heightmaps
- Import UE spline actors

### Future Enhancements (v2.0+):
*Per requirements.md:252-259*
- Multi-biome rules (slope + height + distance)
- GPU-accelerated distance fields (CUDA/OpenCL)
- Terrain erosion awareness
- Direct UE plugin integration
- Real-time collaboration features

---

## Development Timeline Estimate

**Phase 1: Core Foundation** - Foundation setup
**Phase 2: Core Logic Engine** - Algorithm implementation
**Phase 3: GUI Implementation** - User interface development
**Phase 4: Export & Persistence** - File I/O and validation
**Phase 5: Packaging & Documentation** - Distribution preparation

---

## Key Success Metrics

1. **Performance:** Distance field generation meets TR-2 targets
2. **Accuracy:** Masks align pixel-perfect with UE landscape (AC-6)
3. **Determinism:** Identical inputs produce identical outputs (AC-7)
4. **Usability:** User can create usable masks in < 5 minutes
5. **Stability:** No crashes on 8k heightmaps (TR-1)

---

## Risk Mitigation

**Performance Risks:**
- Mitigation: Early benchmarking, optimize with Cython if needed
- Fallback: Downsample preview, full-res export only

**UE Alignment Risks:**
- Mitigation: Early integration testing, coordinate system validation
- Fallback: Manual offset/scale parameters

**UI Complexity:**
- Mitigation: Iterative prototyping, user feedback
- Fallback: Simplified preset-based interface

---

## Next Steps

1. Set up Python environment with all dependencies
2. Implement core data models
3. Build heightmap loader with validation
4. Create basic spline system
5. Implement distance field generator
6. Verify performance on test heightmaps
7. Build minimal GUI with viewport
8. Iterate on full feature set

---

**Document Version:** 1.0
**Last Updated:** 2025-11-22
