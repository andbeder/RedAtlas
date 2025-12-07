# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Red Atlas is a standalone Python application for generating procedural foliage masks from heightmaps and user-drawn path splines for use in Unreal Engine 5.5. The application uses PySide6 for the GUI and generates three types of masks (Path/Dirt, Flowers/Small Plants, Long Grass) based on distance from user-drawn splines.

**Current Status:** Phase 4 Complete - Fully functional application

## Common Commands

### Running the Application
```bash
# Main application
python app.py

# Legacy test applications (may need updates for new architecture)
python test_gui.py          # GUI test
python test_full_workflow.py # Complete workflow test
python test_phase2.py       # Core logic tests
python test_noise_feature.py # Noise generation tests
```

### Development
```bash
# Install dependencies
pip install -r requirements.txt

# Required Python version
# Python 3.11+
```

### Testing
```bash
# Test heightmap loading
python test_heightmap_load.py

# Test complete workflow (creates test_output/ directory)
python test_full_workflow.py

# Test core mask generation
python test_phase2.py
```

## Architecture Overview

### Layer Structure

The application follows a four-layer architecture:

1. **GUI Layer** (`src/gui/`)
   - MainWindow: Menu bar, toolbar, status bar
   - EnhancedMapViewport: Interactive 2D map view with zoom/pan and spline editing
   - SplineToolsPanel: Tool selection (Select/Edit, Draw, Delete)
   - RuleParametersPanel: Dynamic mask tabs with per-mask noise layer management
     - Global tab: Path width, falloff curves, random seed
     - Custom mask tabs: Band distances, mask settings, dynamic noise layers
     - Preview tab: Mask selection and layer management

2. **Application Controller Layer** (`app.py`)
   - RedAtlasApp: Central controller that wires all components together
   - Signal/slot connections between GUI components
   - Handles project lifecycle (new, open, save, export)

3. **Core Engine Layer** (`src/core/`)
   - HeightmapLoader: 16-bit PNG loading with validation
   - SplineInterpolator: Catmull-Rom, Bezier, and Linear interpolation
   - DistanceFieldGenerator: OpenCV-based distance field computation
   - MaskGenerator: Distance-based mask generation with falloff curves
   - ProjectSerializer: JSON project save/load
   - ExportManager: PNG and metadata export
   - NoiseGenerator: Simplex noise for mask modulation (OpenSimplex implementation)

4. **Data Model Layer** (`src/models/`)
   - Project: Main container (heightmap, splines, rules, UI state, noise_seed)
   - Heightmap: 16-bit grayscale PNG data storage
   - Spline/SplinePoint: Path splines with control points
   - RuleParameters: Global parameters (path_width, falloff_curve, custom_masks)
   - MaskSettings: Per-mask settings (enabled, invert, strength, noise_layers list)
   - NoiseLayer: Individual noise layer (frequency, strength, seed_offset)
   - MaskLayer: Custom mask definition (band distances, priority, settings)

### Key Workflows

#### Mask Generation Pipeline
1. User draws splines → Spline objects created
2. Splines interpolated to dense polylines (SplineInterpolator)
3. Polylines rasterized to binary image
4. Distance field computed via cv2.distanceTransform (DistanceFieldGenerator)
5. Distance field + RuleParameters → Three masks generated (MaskGenerator)
6. Masks displayed in viewport as semi-transparent overlay

#### Project Serialization
- Projects saved as JSON files containing:
  - Heightmap file path (referenced, not embedded)
  - All spline control points and interpolation settings
  - Rule parameters (path width, band distances, falloff curves)
  - UI state (viewport zoom, position)
- Heightmap automatically reloaded when project opened

#### Export System
- Generates 8-bit or 16-bit grayscale PNG masks
- Exports all enabled masks (path + custom masks)
- Creates splines JSON (for UE import)
- Creates metadata JSON with generation parameters
- File naming: `<ProjectName>_Mask_<MaskName>.png`
- **Alpha Suppression (NEW - December 2025)**:
  - Higher-priority layers suppress lower-priority layers in both preview and export
  - For each layer, alpha values from all higher-priority layers are subtracted
  - Example: If Trees (priority 1) and Flowers (priority 0), Flowers mask = Flowers_alpha - Trees_alpha
  - Ensures that higher-priority foliage (trees) masks out lower-priority foliage (flowers)
  - Works for BOTH systems:
    - **Legacy custom_masks** (distance-based, Phase 1-2)
    - **IntensityLayers** (unified intensity fields, Phase 3+)
  - Applied to all mask variants: grayscale, _blended, RGB, and sub-layer masks
  - Particularly useful for preventing overlap between different foliage types
  - Preview now matches exported output exactly

### Signal Flow

The application uses Qt's signal/slot mechanism extensively:

```
ViewportMouseMove → MainWindow.update_status()
ViewportZoomChange → MainWindow.update_status()
ViewportSplineCreated → Project.add_spline() → Regenerate masks
SplineToolsPanel.tool_changed → Viewport.set_tool()
RuleParametersPanel.parameters_changed → Project.rules update
RuleParametersPanel.preview_mode_changed → Viewport mask overlay update
```

### Distance Field and Mask Generation

- **Distance Field**: Represents shortest distance from each pixel to any spline, computed using OpenCV's distance transform (Euclidean L2 distance)
- **Performance**: ~0.03s for 2048×2048, <5s for 8192×8192
- **Masks**: Generated by applying distance-based rules with falloff curves:
  - Path Mask: distance ≤ path_width_px
  - Band Masks (flowers, etc.): inner_distance ≤ distance ≤ outer_distance with edge falloff
  - Custom Masks: User-defined distance bands with priority-based compositing

### Spline System

- **Three interpolation methods**:
  - Catmull-Rom: Smooth curves through all control points (default)
  - Bezier: Quadratic bezier with auto-generated control points
  - Linear: Simple polylines
- **Interactive editing**: Click to add points, drag to move, double-click to finish
- **Serialization**: Control points stored in JSON, interpolated at runtime
- **Multi-spline support**: Each spline has UUID, stored in project

### Custom Mask Layers

Red Atlas supports arbitrary custom mask layers beyond the default Path mask:

- Defined in `RuleParameters.custom_masks` dictionary
- Each layer has:
  - **band_start_px**: Distance where mask starts (value = 0)
  - **band_end_px**: Distance where band ends (value = 1, continues growing beyond)
  - **MaskSettings**: enabled, invert, strength, noise_layers (list of NoiseLayer)
  - **priority**: Layer compositing order (higher number = higher priority)
- **Growing mask behavior with subsaturation and supersaturation**:
  - distance < band_start_px: mask value continues decreasing below 0 (subsaturated, provides headroom for noise)
  - band_start_px ≤ distance ≤ band_end_px: mask grows from 0 to 1 with falloff curve
  - distance > band_end_px: mask continues growing beyond 1 (supersaturated, provides headroom for noise)
  - Final clipping to [0, 1] happens after noise application on both sides
- **Inverted hierarchy**: Path mask has LOWEST priority (0), custom masks override it

## Important Implementation Details

### Coordinate System
- Origin (0, 0) is top-left corner
- X increases rightward, Y increases downward
- All coordinates in pixel space matching heightmap resolution
- Spline points stored as floating-point for sub-pixel precision

### Heightmap Loading
- Only 16-bit grayscale PNG supported (8-bit auto-converted)
- Uses Pillow for loading: `Image.open().convert('I;16')`
- Stored as uint16 NumPy array
- File path stored in project, data reloaded on project open
- Maximum resolution: 8192×8192 (for performance)

### Mask Generation Rules
- Path width: Distance from spline centerline (both sides)
- **Band distances**: Define growing masks with subsaturation and supersaturation:
  - **Before band_start_px**: intensity continues decreasing below 0 (subsaturated)
  - **Within band (band_start_px to band_end_px)**: intensity grows from 0 to 1 with falloff curve
  - **Beyond band_end_px**: intensity continues growing beyond 1 (supersaturated)
  - Subsaturation and supersaturation allow noise to have headroom on both sides before final clipping
- Falloff curves: Linear, Smoothstep, Gaussian (applied only within the band)
- Per-mask modifiers: Enabled, Invert, Strength (0.0-1.0), Blur Amount (0.0-5.0px)

### Mask Blending System (NEW)
**NEW ALGORITHM**: Masks are now blended in the Python app using binarization and masking:
1. **Noise Application**: Simplex noise layers are applied to raw masks (as before)
2. **Binarization**: Any cell with intensity > 0 becomes 1.0, else 0 (creates hard edges)
3. **Superior Mask Masking**: For each mask (in priority order, lowest to highest):
   - Higher-priority (superior) masks "cut out" areas from lower-priority masks
   - If a superior mask has intensity > 0 at a location, the current mask becomes 0 there
4. **Gaussian Blur**: Each mask is blurred with its `blur_amount` parameter (0-5.0px)
   - Creates soft "bleed through" edges between adjacent masks
   - Default blur_amount = 1.0px for subtle transitions

**Priority System**:
- Path mask has implicit priority of -1 (lowest)
- Custom masks have user-defined priority values (higher = higher priority)
- Use `set_layer_priority(name, priority)` to change ordering

### Noise Modulation System
- **Multiple Simplex noise layers** can be applied to any custom mask
- **No Path mask** - Path appears implicitly where all custom masks are 0
- Each mask tab has "Add Noise Layer" button to create new layers dynamically
- Each NoiseLayer has:
  - **frequency**: Pixel wavelength (10-1000px, higher = larger features)
  - **strength**: Amplitude (0.0-10.0, can exceed 1.0 for strong modulation)
  - **seed_offset**: Randomly generated at creation for variation
- **Delete button** on each noise layer to remove it
- **No "Noise Enabled" checkbox** - noise active when layers exist
- **Random seed**: Project-level seed in Global tab (saved with project)
  - Combined with mask name hash for deterministic but varied results per mask
  - Changing seed regenerates all noise with different patterns
- **Noise is normalized around 0**:
  - With strength=1.0, noise ranges from -1 to +1 (not 0 to 1)
  - Applied as additive overlay: `mask_value + (noise * strength)`
  - Strength can exceed 1.0 (up to 10.0) for extreme modulation
- **Processing order (NEW)**:
  1. Generate mask with supersaturation (can exceed 1.0)
  2. Apply all noise layers sequentially (additive, centered at 0)
  3. Apply invert (if enabled)
  4. Apply strength multiplier
  5. Clip to [0, 1]
  6. **Binarize**: intensity > 0 → 1.0, else 0
  7. **Mask out superior layers**: higher-priority masks cut out areas
  8. **Apply Gaussian blur** with blur_amount
- Legacy single-noise interface automatically migrates to noise_layers
- Implemented in `src/core/noise_generator.py` and `src/core/mask_generator.py`

### UI/UX Patterns
- Tools are mutually exclusive (Select/Edit, Draw, Delete)
- Mask regeneration triggered automatically after spline changes with 100ms delay
- **Per-tab regeneration**: Each mask tab has "Regenerate & Preview This Mask" button
  - Regenerates all masks and automatically switches preview to that specific mask
  - Allows immediate visual feedback when adjusting parameters
- Preview modes: Heightmap, Splines, individual masks, Layered Composite, Composite RGB
- Status bar shows mouse position, zoom level, and operation feedback
- File dialogs use native OS dialogs via QFileDialog

### Export Validation
- All masks must match heightmap resolution exactly
- Pixel-perfect alignment guaranteed for UE import
- Metadata JSON includes all generation parameters for reproducibility

## Development Patterns

### Adding a New Mask Type
To add a custom mask layer at runtime:
1. Add entry to `project.rules.custom_masks` dictionary via `add_mask_layer(name, start_px, end_px)`
2. The MaskLayer is automatically created with:
   - Growing mask behavior (0 → 1 → 1 to infinity)
   - Auto-assigned priority (higher than existing layers)
   - Default MaskSettings with empty noise_layers
3. MaskGenerator.generate_all_masks() automatically processes it
4. RuleParametersPanel automatically creates a tab with all controls

### Adding Noise Layers to a Mask
Noise layers are added dynamically via UI:
1. Go to the custom mask tab
2. Click "Add Noise Layer" button
3. Adjust frequency (10-1000px) and strength (0-10.0) sliders
4. Each layer gets random seed_offset automatically
5. Click "Delete This Noise Layer" to remove

Programmatically:
```python
mask_settings = layer.settings
# seed_offset=None means random generation
mask_settings.add_noise_layer(frequency=50.0, strength=0.3, seed_offset=None)
mask_settings.add_noise_layer(frequency=200.0, strength=5.0, seed_offset=None)
# Layers applied sequentially: mask + noise1 + noise2, then clipped
```

### Adding a New Falloff Curve
1. Add curve implementation to `src/core/falloff_curves.py`
2. Update FalloffCurve enum in `src/models/rule_parameters.py`
3. Update RuleParametersPanel dropdown
4. No changes needed to mask generation (dynamically dispatched)

### Modifying Spline Interpolation
- All interpolation in `src/core/spline_interpolator.py`
- Returns List[Tuple[float, float]] of dense polyline points
- Default sampling: 20 points per segment (configurable)
- Must handle both open and closed splines

### Working with Distance Fields
- Distance field is a float32 NumPy array
- Cached until splines change (don't regenerate unnecessarily)
- Values are Euclidean pixel distances
- Regenerated in DistanceFieldGenerator.generate_from_splines()

## File Structure Notes

### Source Organization
```
src/
├── core/          # Algorithmic logic (no GUI dependencies)
├── gui/           # PySide6 UI components
├── models/        # Pure data classes with serialization
└── utils/         # Config, helpers
```

### Key Files
- `app.py`: Main application entry point and controller
- `main.py`: Legacy entry point (kept for compatibility)
- `src/gui/main_window.py`: Main window with menu/toolbar setup
- `src/gui/enhanced_viewport.py`: Interactive map viewport with spline editing
- `src/core/mask_generator.py`: Core mask generation logic
- `src/core/distance_field_generator.py`: OpenCV distance transform wrapper
- `src/models/project.py`: Project data model with serialization

### Test Files
All test files (test_*.py) are in the root directory and create output in `test_output/` or `exports/` directories.

## Configuration

User settings stored in Config class (`src/utils/config.py`):
- default_export_dir
- recent_projects list
- UI preferences
- Persisted automatically on changes

## Unreal Engine Integration

### Python Application Export

Exported masks are designed for:
- Landscape material layer blending (weight maps)
- Procedural foliage spawner distributions
- Import settings: sRGB OFF, Grayscale compression, No mipmaps
- Splines JSON can be imported into UE for reference

### UE5 Plugin (RedAtlasFoliage)

Located in `UE_Plugin/RedAtlasFoliage/`, this plugin spawns procedural foliage in Unreal Engine 5.5 based on Red Atlas masks.

**Landscape Material Integration:**
- **Recommended approach:** Use masks directly in landscape material (see `LANDSCAPE_MATERIAL_SETUP.md`)
- Import Red Atlas masks as textures (sRGB OFF, Grayscale compression)
- Sample masks in material using world-position-to-UV conversion
- Blend material layers using mask intensities
- Benefits: Works with UE 5.5 Edit Layers, real-time updates, no painting required
- **Legacy approach:** Landscape painting API (requires disabling Edit Layers)

#### Plugin Architecture

**Core Components:**
- `URedAtlasFoliageComponent` - Main component attached to actors, manages foliage generation
- `URedAtlasMaskLayer` - Represents a single mask layer with foliage types and settings
- `URedAtlasFoliageSpawner` - Handles instance placement and spatial distribution
- `URedAtlasMaskProcessor` - Samples mask textures and determines winning layers
- `URedAtlasLandscapePainter` - Stub for landscape material painting (not implemented)

**Key Structs:**
- `FRedAtlasFoliageType` - Configuration for a single mesh type (density, scale, rotation, etc.)

#### Foliage Generation System

**Mask Layer System (UPDATED - December 2025):**
- **NEW: Per-instance weighted probability system** - replaced per-cell winner selection
- Each layer has a grayscale mask texture (UTexture2D)
- **Blending in Python**: Masks are pre-blended in the Python app with binarization and Gaussian blur
- **Foliage spawning (NEW ALGORITHM)**:
  - Each spawn position samples ALL layer masks simultaneously
  - Mask intensities are used as weighted probabilities for layer selection
  - Example: Tree mask=128, Flower mask=64 → 2:1 ratio → 66.7% tree, 33.3% flower
  - Creates natural blending and mixing between layers at boundaries
  - No hard boundaries - foliage types gradually transition based on mask values

**Density Control (UPDATED - December 2025):**
- **NEW SYSTEM**: `MinimumDistance` is the primary density control
  - Smaller values = denser foliage (more instances)
  - Larger values = sparser foliage (fewer instances)
- **DEPRECATED properties** (replaced by MinimumDistance):
  - `BaseDensity_DEPRECATED` - no longer used
  - `DensityStdDev_DEPRECATED` - no longer used
  - `DensityMultiplier_DEPRECATED` - no longer used
- Density calculation: `InstanceCount = (CellArea / MinDist²) × 0.65` (Poisson efficiency)

**Spatial Distribution:**
- `MinimumDistance` (default 200cm): Primary density control via Poisson disk sampling
  - Ensures non-overlapping placement with minimum spacing
  - Smaller = denser, larger = sparser
- If MinimumDistance = 0: Falls back to random placement (faster but can overlap)
- Grid-based generation: World divided into cells (default 100cm)
- **Per-instance mask sampling**: Each potential spawn position samples all layers
  - Replaces old per-cell sampling approach
  - Creates much more natural blending between layers

**Transform Randomization:**
- `ScaleRange`: Uniform random scale (default 0.8-1.2)
- `RotationRange`: Random yaw rotation (default 0-360°)
- `SurfaceAlignmentStrength` (default 0.1): How much to tilt with terrain (0=upright, 1=fully aligned)
- `PositionOffset`: Fixed offset from spawn point

**Edge Blending:**
- Empty cells check 4 adjacent neighbors (N/S/E/W) for active layers
- If neighbor has BlendDistance > 0, foliage bleeds in with falloff: `intensity * (1 - distance/BlendDistance)`
- Maintains priority system: Only winning layer from neighbors can bleed in

#### Streaming System (Optional)

Chunk-based memory management for large landscapes:
- `bEnableStreaming`: Toggle streaming on/off
- `StreamingDistance` (default 5000cm = 50m): Load radius around player
- `UnloadDistance` (default 10000cm = 100m): Unload radius
- `StreamingUpdateInterval` (default 0.5s): Check frequency
- Chunks are 10×10 grid cells
- HISM components track instance indices per chunk for selective unloading

**Without Streaming:**
- All foliage spawns at BeginPlay
- Higher memory usage but simpler

**With Streaming:**
- Foliage loads dynamically as player moves
- 90%+ memory savings for large landscapes
- Chunks load/unload based on player distance

#### Runtime Behavior

**Editor Workflow:**
1. Add `RedAtlasFoliageComponent` to actor (place at world origin for simplicity)
2. Configure mask layers: Assign mask textures, foliage meshes, densities
3. Set `WorldOrigin` and `WorldSize` (or use "Detect Landscape Bounds" button)
4. Click "Regenerate Foliage" button to preview
5. HISM components are marked `RF_Transient` and won't save with level

**PIE (Play In Editor):**
- Streaming OFF: Foliage regenerates automatically at BeginPlay
- Streaming ON: Foliage spawns dynamically near player
- Foliage clears on EndPlay (except when stopping PIE in editor)

**Component Properties:**
- `MaskLayers`: Array of mask layers (Instanced, EditInline)
- `TargetLandscape`: Reference to landscape actor
- `RandomSeed`: Seed for deterministic randomness
- `GridCellSize` (default 100cm): Spawning grid resolution
- `bAutoRegenerate`: Disabled - manual button control only
- `bPaintLandscapeOnRegenerate`: Landscape painting stub (not functional)

#### Important Implementation Details

**HISM Component Management:**
- Components created with `RF_Transient | RF_DuplicateTransient | RF_TextExportTransient`
- One HISM per unique static mesh (cached)
- Instances added directly to HISM (no actor spawning)
- Components destroyed on EndPlay (except EndPlayInEditor)

**Mask Sampling (UPDATED - December 2025):**
- **NEW: Per-instance sampling** - each spawn position samples all layer masks
- **Weighted probability selection**: Mask intensities determine spawn probability
  - Example: If Tree=128 and Flower=64 at a position, 66.7% chance tree, 33.3% chance flower
  - Creates natural mixing and blending between layers
- Supports 8-bit (PF_G8), 16-bit (PF_G16), and RGBA (PF_B8G8R8A8) textures
- Bilinear filtering for smooth sampling
- Pixel data cached per texture for performance
- **Random seed hierarchy**:
  1. Cell seed: `ProjectSeed + (GridX × TotalCellsY + GridY)`
  2. Position seed: `CellSeed + (PositionIndex × 1000)`
  3. Ensures deterministic, reproducible foliage generation

**Coordinate System:**
- WorldOrigin defines mask UV (0,0) in world space
- WorldSize defines mask UV (1,1) extent
- All spawning in absolute world coordinates
- Actor location doesn't affect spawning (but instances attached to component)

**Performance Characteristics (UPDATED - December 2025):**
- Grid iteration: O(cells) = O((WorldSize/GridCellSize)²)
- Poisson sampling: ~30 attempts per instance (spatial grid acceleration)
- Landscape tracing: Line trace from +10000 to -10000 Z per instance
- **Mask sampling**: `N_instances × N_layers` texture samples per cell
  - Each potential spawn position samples all active layer masks
  - Trade-off: More samples than old per-cell approach, but creates superior blending
- Distance field not used (UE-side foliage doesn't match Python mask generation)

#### Known Limitations

- Landscape material painting not implemented (stub only)
- No undo/redo for foliage generation
- Chunk unloading can cause index shifting issues (TODO on line 529)
- Auto-regenerate disabled (manual control via button only)
- No selective export of specific layers

#### Common Issues

**Trees stacking:** Set `MinimumDistance = 200-500cm` (Poisson sampling)
**Pixelated transitions:** Now naturally smooth with per-instance weighted probability sampling
**Gaps between layers:** Now resolved - weighted probability creates natural mixing at boundaries
**Foliage displaced from landscape:** Verify `WorldOrigin` and `WorldSize` match mask extents
**Component disappears after PIE:** HISM components are transient (regenerate on play)
**Hierarchy polluted with plant names:** Fixed - components now properly marked transient

#### Recent Updates (December 2025)

**Per-Instance Weighted Probability System:**
- Completely refactored foliage spawning algorithm for natural layer blending
- **Old approach**: Each cell picked one "winning" layer → hard boundaries between layers
- **New approach**: Each spawn position samples all layers → weighted probability selection
- **Key changes**:
  1. Removed per-cell winner selection
  2. Added `SpawnFoliageForCellAllLayers()` function
  3. Each spawn position now samples ALL active layer masks
  4. Layer selection uses weighted probability based on mask intensities
  5. Example: Tree=128, Flower=64 → 66.7% tree, 33.3% flower at that exact position

**Deprecated Density System:**
- Removed `BaseDensity`, `DensityStdDev`, and `DensityMultiplier` properties
- Replaced with simpler `MinimumDistance` control (smaller = denser)
- Updated density calculation to use Poisson disk sampling efficiency
- All compilation errors fixed across all plugin files

**Improved Random Seeding:**
- Three-level seed hierarchy for full determinism:
  1. Cell seed: `ProjectSeed + (GridX × TotalCellsY + GridY)`
  2. Position seed: `CellSeed + (PositionIndex × 1000)`
  3. Ensures reproducible results with different project seeds

**Benefits:**
- Much more natural blending between different foliage types
- Smooth transitions at mask boundaries (no hard edges)
- Probabilistic mixing creates realistic vegetation distribution
- Still fully deterministic and reproducible

## Performance Considerations

- Distance field generation is the bottleneck (O(n) in pixel count)
- Uses OpenCV's optimized distance transform (DIST_L2, DIST_MASK_PRECISE)
- Large heightmaps (>4096×4096) may take several seconds
- Preview generation is fast (masks computed from cached distance field)
- No GPU acceleration currently (CPU-based)

## Known Limitations

- Only supports single heightmap per project
- No undo/redo system yet
- No real-time preview during parameter adjustment (manual regenerate)
- Spline editing limited to control point dragging (no tangent handles)
- Export always generates all enabled masks (no selective export)

## Common Gotchas

- Must create project before importing heightmap (enforced by UI)
- Heightmap path stored as absolute path in project JSON (may break on move)
- Spline IDs are UUIDs - don't rely on ordering
- Mask values are float32 (0.0-1.0) internally, converted to uint8/uint16 on export
- Distance field units are always pixels (no world-space conversion)
- Preview overlay is semi-transparent grayscale (not true RGB composite)
- **INVERTED HIERARCHY**: Path mask has LOWEST priority (implicit, no tab for it)
- **No Path tab**: Path appears where all custom masks are 0 (transparent)
- **Growing masks with subsaturation/supersaturation**: Band masks grow from below 0→0→1→beyond 1 (subsaturated and supersaturated)
- **Subsaturation/supersaturation purpose**: Provides headroom for noise to modulate on both sides of the band before final clipping
- **Noise is centered at 0**: With strength=1.0, noise ranges from -1 to +1 (additive overlay)
- **Noise strength range**: 0.0-10.0 (can exceed 1.0 for extreme effects)
- **Noise frequency**: Pixel wavelength (10-1000px), higher = larger features
- **Random seed**: Project-level setting in Global tab, affects all masks
- **Multiple noise layers**: Add/remove dynamically per mask, each with own frequency/strength
- **No noise checkbox**: Noise active when layers exist (use "Delete This Noise Layer")
- **Processing order**: mask → all noise layers → invert → strength → clip [0,1] → alpha suppression
- **Alpha suppression (NEW)**: Higher-priority layers automatically suppress lower-priority layers in preview AND export
  - Trees (priority 2) will reduce Flowers (priority 1) intensity where they overlap
  - Applied to all mask variants: grayscale, _blended, RGB, sub-layers
  - Preview matches export exactly
- Legacy single-noise settings automatically migrate to noise_layers list

## Testing Strategy

The codebase has several test files for different aspects:
- `test_phase2.py`: Core logic (distance fields, masks, falloff curves)
- `test_full_workflow.py`: End-to-end workflow simulation
- `test_gui.py`: GUI component initialization
- `test_heightmap_load.py`: Heightmap loading validation
- `test_noise_feature.py`: Noise generation
- `test_alpha_suppression.py`: Alpha suppression (NEW - December 2025)

When making changes, run the relevant test file to verify functionality.
