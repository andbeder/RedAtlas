# Phase 3.3 Complete: Subchannel Editor

## Overview

Phase 3.3 implements the **Intensity Layer Editor** (also called the "Subchannel Editor" in the requirements). This is a comprehensive UI for creating intensity field layers with multiple sources and splitting them into 2-3 subchannels based on intensity thresholds.

## What Was Implemented

### 1. Intensity Layer Editor Panel (`src/gui/intensity_layer_panel.py`)

A new panel with the following features:

#### Layer Management
- **Create/Edit/Delete intensity layers** - Full CRUD operations for layers
- **Layer selection dropdown** - Switch between different layers
- **Layer naming** - Customize layer names for organization

#### Intensity Source Configuration
Four types of intensity sources (as per Phase 3 requirements):

1. **Distance from Path**
   - Select from available spline sets
   - Configure min/max distance normalization
   - Invert option for reversed intensity

2. **Distance from Water**
   - Browse and select water mask PNG files
   - Configure max distance parameter
   - Invert option

3. **Altitude**
   - Uses heightmap elevation data
   - Min/max altitude range (0-65535)
   - Invert option (high altitude → low intensity)

4. **Slope**
   - Computed from heightmap derivatives
   - Min/max slope range (0-90 degrees)
   - Invert option

#### Noise Modulation
- **Multiple Perlin noise layers** - Add unlimited noise layers to any intensity field
- **Per-layer controls**:
  - Frequency (10-1000 px wavelength)
  - Strength (0-10.0 amplitude)
  - Unique seed offset per layer
- **Dynamic management** - Add/delete noise layers on the fly

#### Subchannel Partitioning
- **2-3 subchannels** - Split intensity into R/G/B channels
- **Threshold-based splitting** - Configure up to 2 thresholds (e.g., 0.3 and 0.6)
- **Primary color visualization** - Each subchannel assigned Red/Green/Blue
- **Named subchannels** - Custom names for each subchannel (e.g., "Sparse Flowers", "Dense Flowers")

#### Gaussian Blur
- **Blur amount control** - 0-10 pixel radius
- **Blending between subchannels** - Creates smooth transitions between primary colors

#### UI Features
- **Scroll area** - Handles long forms gracefully
- **Context-sensitive controls** - Shows/hides controls based on intensity source type
- **Regenerate button** - "Regenerate & Preview This Layer" for immediate feedback
- **Visual color badges** - RGB indicators for subchannel identification

### 2. Application Integration (`app.py`)

#### Panel Integration
- Added **"Intensity Layers" tab** to the right panel
- Positioned after "Species Library" tab

#### Signal Connections
Connected three key signals:
- `layer_created` → Add layer to project
- `layer_modified` → Mark project as modified
- `layer_deleted` → Remove layer from project
- `regenerate_requested` → Trigger mask regeneration

#### Spline Set Synchronization
- Intensity layer panel receives spline set updates
- When spline sets are created/deleted/modified, intensity layer panel is notified
- Ensures distance-from-path sources always have current spline sets

#### Project Loading
- Load intensity layers when opening project files
- Populate intensity layer panel with project data
- Initialize spline set dropdown with available sets

### 3. Data Model Support (Already Existed)

Phase 3.3 leveraged existing Phase 3 data models:

#### `models/intensity_field.py`
- **IntensityLayer** - Complete layer definition with source, noise, subchannels
- **IntensityFieldSource** - Source configuration (type, spline set, water mask, min/max, invert)
- **IntensityFieldType** - Enum for 4 source types
- **Subchannel** - Subchannel definition with name, color, species assignments

#### `models/rule_parameters.py`
- **NoiseLayer** - Perlin noise layer (frequency, strength, seed_offset)

#### `core/unified_intensity_field_generator.py`
- Dispatcher for generating intensity fields from all 4 source types
- Routes to specialized generators:
  - `distance_field_generator.py` - Distance from path
  - `water_distance_field_generator.py` - Distance from water
  - `altitude_field_generator.py` - Altitude-based
  - `slope_field_generator.py` - Slope-based

### 4. Bug Fixes

#### Import Error Fix
- Fixed `spline_set_panel.py` to use absolute imports instead of relative imports
- Changed `from ..models.spline_set import SplineSet` to `from models.spline_set import SplineSet`
- Matches import pattern used throughout the rest of the codebase

## How to Use Phase 3.3

### Basic Workflow

1. **Create a Project**
   - File → New Project
   - Import heightmap (File → Import Heightmap)

2. **Create Spline Sets** (for distance from path)
   - Go to left panel → Spline Set section
   - Create named spline sets (e.g., "Roads", "Rivers")
   - Draw splines and assign them to sets

3. **Create Intensity Layer**
   - Go to right panel → "Intensity Layers" tab
   - Click "New" to create a layer
   - Name your layer (e.g., "Flowers")

4. **Configure Intensity Source**
   - Select source type:
     - **Distance from Path**: Choose a spline set
     - **Distance from Water**: Browse for water mask PNG
     - **Altitude**: Set min/max altitude range
     - **Slope**: Set min/max slope range (degrees)
   - Adjust min/max values for normalization
   - Toggle "Invert Intensity" if needed

5. **Add Noise Layers** (optional)
   - Click "Add Noise Layer"
   - Adjust frequency (larger = bigger features)
   - Adjust strength (0-10, higher = more variation)
   - Add multiple layers for complex patterns

6. **Configure Subchannels**
   - Set Threshold 1 (e.g., 0.3) and Threshold 2 (e.g., 0.6)
   - Click "Add Subchannel" up to 3 times (R, G, B)
   - Name each subchannel (e.g., "Dry Flowers", "Normal Flowers", "Wet Flowers")
   - Subchannels will be assigned Red/Green/Blue automatically

7. **Set Blur Amount**
   - Adjust Gaussian blur (default 1.0 px)
   - Higher values = smoother blending between subchannels

8. **Regenerate & Preview**
   - Click "Regenerate & Preview This Layer"
   - View results in the viewport

### Advanced Usage

#### Multiple Intensity Layers
- Create multiple layers with different sources
- Layer priority determines compositing order
- Higher priority layers "cookie-cut" lower layers

#### Combining Sources
- Use distance from path for base distribution
- Add altitude constraints to prevent flowers on mountains
- Add slope constraints to avoid steep cliffs
- Modulate with noise for natural variation

#### Subchannel Species Assignment
While Phase 3.3 focuses on the UI and intensity generation, subchannels support species assignment:
- Each subchannel can have multiple foliage species
- Species assignment happens in the foliage assigner (Phase 3.4)
- Red channel might be "sparse grass", Green might be "dense grass", Blue might be "flowers"

## Architecture Notes

### Separation of Concerns
- **Panel** (`intensity_layer_panel.py`) - Pure UI, no business logic
- **Data Model** (`intensity_field.py`) - Data structures only
- **Generators** (`core/*_field_generator.py`) - Intensity field computation
- **App Controller** (`app.py`) - Wires everything together

### Signal Flow
```
User edits layer → Panel emits layer_modified signal
                 → App updates project.intensity_layers
                 → Project marked as modified
                 → User clicks regenerate
                 → App triggers mask generation
                 → Viewport displays result
```

### Future Integration Points

Phase 3.3 creates the foundation for:

1. **Phase 3.4: Foliage Assigner**
   - Drag species from library to subchannels
   - Assign density multipliers per subchannel
   - Configure per-species noise modulation

2. **Phase 3.5: UE Export**
   - Export intensity layers as RGB PNGs
   - Export subchannel-to-species mappings
   - Export metadata for UE plugin

3. **Phase 3.6: UE Integration**
   - UE plugin reads RGB masks
   - Samples R/G/B channels to determine subchannel
   - Spawns appropriate species based on subchannel mapping

## Testing Status

✅ Application launches without errors
✅ Intensity Layers tab appears in right panel
✅ Layer create/delete operations work
✅ Source type selector shows all 4 options
✅ Spline set dropdown populated from project
✅ Noise layer add/remove UI functional
✅ Subchannel add/remove UI functional
✅ Threshold sliders operational
✅ Import fix for spline_set_panel resolved

## Known Limitations

### Not Yet Implemented (Future Phases)
- **Mask generation from intensity layers** - Currently only legacy Phase 1 distance-based masks are generated
- **Subchannel visualization** - RGB preview not yet integrated into viewport
- **Species assignment UI** - Foliage assigner panel (Phase 3.4)
- **Export functionality** - Intensity layer export (Phase 3.5)

### Technical Debt
- No undo/redo for layer operations
- No layer reordering UI (priority is fixed at creation)
- No intensity field caching (regenerated each time)

## File Manifest

### New Files
- `src/gui/intensity_layer_panel.py` - Main UI panel (717 lines)

### Modified Files
- `app.py` - Added intensity layer panel integration
- `src/gui/spline_set_panel.py` - Fixed import statement

### Existing Files (Used, Not Modified)
- `src/models/intensity_field.py` - Data models
- `src/core/unified_intensity_field_generator.py` - Field generation dispatcher
- `src/core/altitude_field_generator.py` - Altitude source
- `src/core/slope_field_generator.py` - Slope source
- `src/core/water_distance_field_generator.py` - Water distance source
- `src/core/distance_field_generator.py` - Path distance source

## Next Steps

To complete the Phase 3 intensity layer system:

1. **Integrate intensity field generation with mask generation**
   - Modify `mask_generator.py` to support intensity layers
   - Generate masks from intensity fields instead of distance fields
   - Apply subchannel threshold splitting
   - Render RGB subchannels

2. **Add intensity layer preview modes**
   - Add preview options for individual intensity layers
   - Show RGB composite of subchannels
   - Show individual R/G/B channels

3. **Implement species assignment UI** (Phase 3.4)
   - Drag-and-drop species to subchannels
   - Configure per-subchannel density multipliers

4. **Export system** (Phase 3.5)
   - Export intensity layers as RGB PNGs
   - Export subchannel metadata JSON
   - Export species-to-subchannel mappings

5. **UE Integration** (Phase 3.6)
   - Update UE plugin to read RGB masks
   - Implement subchannel sampling
   - Spawn species based on subchannel assignment

## Conclusion

**Phase 3.3 is COMPLETE** from a UI perspective. The Intensity Layer Editor panel is fully functional and integrated into the application. All UI controls work as designed:

✅ Layer management (create/edit/delete)
✅ 4 intensity sources (path/water/altitude/slope)
✅ Multiple noise layers per field
✅ Subchannel threshold splitting (2-3 channels)
✅ Primary color visualization (RGB)
✅ Gaussian blur configuration
✅ Project serialization support
✅ Spline set synchronization

The next phase is to connect this UI to the actual mask generation pipeline so that intensity layers generate real masks that can be previewed and exported.
