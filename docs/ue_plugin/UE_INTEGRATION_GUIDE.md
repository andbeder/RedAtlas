# Red Atlas + Unreal Engine 5.5 Integration Guide

## Overview

This guide walks you through the complete workflow from generating foliage masks in the Red Atlas Python application to spawning procedural foliage in Unreal Engine 5.5 using the RedAtlasFoliage plugin.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Python App Workflow](#python-app-workflow)
3. [Exporting from Red Atlas](#exporting-from-red-atlas)
4. [Unreal Engine Setup](#unreal-engine-setup)
5. [Plugin Installation](#plugin-installation)
6. [Importing Masks](#importing-masks)
7. [Setting Up Foliage Component](#setting-up-foliage-component)
8. [Advanced Features](#advanced-features)
9. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### Python Application
- Python 3.11+
- Red Atlas application installed and working
- Heightmap (16-bit PNG recommended)
- Optional: Water mask, spline paths

### Unreal Engine
- Unreal Engine 5.5
- RedAtlasFoliage plugin installed
- Landscape actor in your level
- Static meshes for foliage (trees, grass, rocks, etc.)

---

## Python App Workflow

### 1. Create New Project

1. Launch Red Atlas: `python app.py`
2. Click **File → New Project**
3. Import your heightmap (16-bit PNG, up to 8192×8192)

### 2. Create Intensity Layers

Intensity layers define WHERE and WHICH species of foliage appear.

#### Alpha Source (Cookie-Cutter Mask)

The alpha source controls **where foliage appears** (the overall mask).

**Example: Path-Based Alpha**
1. Go to **Intensity Layers** tab → Click **New Layer**
2. Name it "Forest Layer"
3. In **Alpha Source** section:
   - Source Type: "Distance from Path"
   - Select spline set (or create paths first)
   - Min value: 40 (path width in pixels)
   - Max value: 200 (falloff distance)
   - Invert: **Checked** (foliage OUTSIDE path)

**Example: Altitude-Based Alpha**
1. Alpha Source Type: "Altitude"
2. Min value: 5000 (meters × 100 for UE units)
3. Max value: 15000
4. Invert: Unchecked (foliage at these altitudes)

**Example: Water-Based Alpha**
1. Alpha Source Type: "Distance from Water"
2. Import water mask PNG
3. Min value: 0
4. Max value: 100 (pixels from water)
5. Invert: Unchecked (foliage near water)

#### Subchannel Source (Species Selection)

The subchannel source controls **which species appear** in the masked area.

**Example: Altitude-Based Species**
1. Subchannel Source Type: "Altitude"
2. Min value: 0
3. Max value: 65535 (full heightmap range)
4. Add 3 subchannels:
   - **Subchannel 0 (Red)**: "Low Altitude Trees"
   - **Subchannel 1 (Green)**: "Mid Altitude Trees"
   - **Subchannel 2 (Blue)**: "High Altitude Grass"

#### Threshold Configuration

Thresholds split the intensity range into R/G/B channels:

- **Threshold 1 (0.33)**: Split between Red and Green
- **Threshold 2 (0.67)**: Split between Green and Blue

Example with altitude 0-65535:
- 0-21845: Red channel (low altitude)
- 21845-43690: Green channel (mid altitude)
- 43690-65535: Blue channel (high altitude)

### 3. Assign Species to Subchannels

1. Go to **Species** tab (left sidebar)
2. **Drag** a species (e.g., "oak_tree") from the Species Library
3. **Drop** onto a subchannel's "Assigned Species (drop here)" area
4. Repeat to assign multiple species per subchannel

**Example Configuration**:
- **Subchannel 0 (Red - Low Alt)**:
  - oak_tree (weight=0.7, density=1.0)
  - bush_small (weight=0.3, density=1.5)
- **Subchannel 1 (Green - Mid Alt)**:
  - pine_tree (weight=1.0, density=1.0)
- **Subchannel 2 (Blue - High Alt)**:
  - grass_tall (weight=1.0, density=2.0)

### 4. Add Noise Modulation (Optional)

Noise adds natural variation to both alpha and subchannels.

**Alpha Noise** (varies overall mask):
1. In Alpha Source section, click "Add Noise Layer"
2. Frequency: 200px (larger features)
3. Strength: 0.5 (subtle variation)

**Subchannel Noise** (varies species distribution):
1. In Subchannel Source section, click "Add Noise Layer"
2. Frequency: 50px (fine detail)
3. Strength: 0.3

### 5. Preview and Regenerate

1. Click **"Regenerate & Preview This Layer"**
2. View the composite RGB visualization
3. Use **"Visualize Alpha Channel"** to see the cookie-cutter mask
4. Adjust parameters and regenerate as needed

---

## Exporting from Red Atlas

### Export Masks

1. Click **File → Export Masks**
2. Choose output directory (e.g., `C:\RedAtlas\Exports\ForestLayer\`)
3. Select bit depth:
   - **8-bit** for smaller files (0-255 range)
   - **16-bit** for higher precision (recommended)

### Exported Files

For a layer named "Forest Layer":

```
ForestLayer_alpha.png           # Alpha mask (where foliage appears)
ForestLayer_subchannel_0.png    # Red channel (species 1)
ForestLayer_subchannel_1.png    # Green channel (species 2)
ForestLayer_subchannel_2.png    # Blue channel (species 3)
ForestLayer_RGB.png             # Preview visualization only
```

### Species Mapping (Future)

Future versions will export a JSON file:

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

---

## Unreal Engine Setup

### Plugin Installation

The RedAtlasFoliage plugin is located in:
```
C:\Users\andbe\Documents\Unreal Projects\RedHero\Plugins\RedAtlasFoliage\
```

The plugin is already installed in your RedHero project.

### Building the Plugin

1. Close Unreal Editor if open
2. Right-click `RedHero.uproject` → **Generate Visual Studio project files**
3. Open `RedHero.sln` in Visual Studio
4. Build the solution (Configuration: Development Editor, Platform: Win64)
5. Launch editor

Alternatively, use the command line:
```bash
cd "C:\Users\andbe\Documents\Unreal Projects\RedHero"
"C:\Program Files\Epic Games\UE_5.5\Engine\Binaries\DotNET\UnrealBuildTool\UnrealBuildTool.exe" -projectfiles -project="RedHero.uproject" -game -rocket -progress
```

---

## Importing Masks

### 1. Import Mask Textures

1. In Content Browser, navigate to `Content/RedAtlas/Masks/` (create folder if needed)
2. Drag and drop the exported PNG files
3. **Import Settings** (CRITICAL):
   - **sRGB**: OFF (unchecked)
   - **Compression Settings**: Grayscale (or VectorDisplacementmap)
   - **Mip Gen Settings**: NoMipmaps
   - **Texture Group**: Default

### 2. Configure Texture Properties

For each mask texture:
1. Double-click to open
2. Details panel:
   - **Filter**: Bilinear
   - **Address X/Y**: Clamp
   - **LOD Bias**: 0

---

## Setting Up Foliage Component

### 1. Add RedAtlasFoliageComponent to Level

1. Create new actor or use existing (e.g., empty actor at world origin)
2. **Add Component** → Search "Red Atlas Foliage Component"
3. Rename actor to "RedAtlasFoliageManager"

### 2. Configure World Mapping

**Option A: Manual Setup**

1. Set **World Origin** to landscape minimum corner
   - Example: `(-102400, -102400, 0)` for 2048m landscape centered at origin
2. Set **World Size** to landscape extent
   - Example: `(204800, 204800, 0)` for 2048m × 2048m landscape

**Option B: Auto-Detect**

1. Assign **Target Landscape** to your landscape actor
2. Click **"Detect Landscape Bounds"** button
3. World Origin and World Size will be set automatically

### 3. Create Mask Layers

Each mask layer corresponds to one subchannel from Red Atlas.

#### Layer 1: Low Altitude Trees (Red Channel)

1. In **Mask Layers** array, click **+ Add**
2. Configure:
   - **Layer Name**: "Low Altitude Trees"
   - **Priority**: 1
   - **Mask Texture**: `ForestLayer_subchannel_0` (Red channel)
   - **Enabled**: ✓
   - **Intensity Threshold**: 0.0 (any value > 0)
   - **Blend Distance**: 100.0 cm

#### Add Foliage Types

1. In **Foliage Types** array, click **+ Add**
2. Configure:
   - **Mesh**: Select your tree static mesh
   - **Base Density**: 0.5 (mean instances per 100m²)
   - **Density Std Dev**: 0.1 (variation)
   - **Density Multiplier**: 1.0
   - **Minimum Distance**: 200 cm (Poisson spacing)
   - **Scale Range**: (0.8, 1.2)
   - **Rotation Range**: (0, 360)
   - **Surface Alignment Strength**: 0.1

3. Add more foliage types for mixed species:
   - Add second entry for bushes with **Density Multiplier**: 1.5

#### Layer 2: Mid Altitude Trees (Green Channel)

Repeat for subchannel_1 with:
- **Priority**: 2 (higher priority)
- Different mesh (pine trees)

#### Layer 3: High Altitude Grass (Blue Channel)

Repeat for subchannel_2 with:
- **Priority**: 3 (highest priority)
- Grass mesh
- **Base Density**: 1.5 (denser)
- **Minimum Distance**: 50 cm (closer spacing)

### 4. Generate Foliage

1. Click **"Regenerate Foliage"** button
2. Wait for generation to complete
3. Check console for stats

### 5. Streaming (Optional)

For large landscapes:

1. **Enable Streaming**: ✓
2. **Streaming Distance**: 5000 cm (50m load radius)
3. **Unload Distance**: 10000 cm (100m unload radius)
4. **Streaming Update Interval**: 0.5s

Foliage will load dynamically around the player during PIE.

---

## Advanced Features

### Priority System

Higher priority layers override lower priority layers:
- **Priority 0**: Base layer (e.g., grass everywhere)
- **Priority 1**: Mid layer (e.g., near paths)
- **Priority 2**: High layer (e.g., special areas)

Example: If Green channel (priority 2) has intensity > 0 at a location, it "cuts out" Red channel (priority 1) at that location.

### Density Control

**Gaussian Distribution**:
- **Base Density**: Mean value (0.5 = 1 instance per 200m²)
- **Density Std Dev**: Variation (0.1 = ±10% variation)
- Per-instance random sampling from Gaussian

**Mask Intensity as Probability**:
- Mask intensity acts as spawn probability per instance
- Intensity 0.5 = 50% chance to spawn
- Creates smooth transitions at mask edges

### Poisson Disk Sampling

**Minimum Distance** > 0 enables Poisson sampling:
- Ensures instances don't overlap
- ~30 attempts per instance (spatial grid acceleration)
- Falls back to random if distance = 0 (faster but can overlap)

### Landscape Material Integration

**Recommended: Material-Based Workflow**

Instead of landscape painting, use masks directly in landscape material:

1. Import masks as textures (sRGB OFF)
2. In landscape material:
   - Add **Texture Coordinate** node → **WorldPosition** → Convert to UV
   - Sample masks using world-position UVs
   - Use mask intensities to blend material layers
   - Benefits: Works with UE 5.5 Edit Layers, real-time updates

See `LANDSCAPE_MATERIAL_SETUP.md` for detailed material setup.

**Legacy: Landscape Painting API**

> ⚠️ **Warning**: Landscape painting requires disabling Edit Layers in UE 5.5

1. Set **bPaintLandscapeOnRegenerate**: ✓
2. For each mask layer:
   - **bPaintLandscapeMaterial**: ✓
   - **Landscape Layer Name**: "Grass", "Dirt", etc.
   - **bBlendMaterial**: ✓
   - **Blend Radius**: 5 pixels

3. Click **"Repaint Landscape"**

---

## Troubleshooting

### Foliage Not Appearing

**Check**:
1. Mask texture imported correctly (sRGB OFF, Grayscale)
2. World Origin/Size match landscape bounds
3. Mask layer enabled and has foliage types assigned
4. Base Density > 0
5. Mesh is valid and visible

**Debug**:
- Enable **Show Debug Visualization** on component
- Enable **bShowDebugVisualization** on mask layers
- Check console for warnings

### Foliage Displaced from Landscape

**Fix**:
- Verify **World Origin** is landscape minimum corner
- Verify **World Size** matches landscape extent
- Click **"Detect Landscape Bounds"** to auto-fix

### Trees Stacking on Top of Each Other

**Fix**:
- Set **Minimum Distance** = 200-500 cm
- Enables Poisson disk sampling for non-overlapping placement

### Pixelated Mask Transitions

**Check**:
- Mask texture **Filter** set to Bilinear (not Nearest)
- Python app: Add noise modulation for smoother transitions
- UE: Increase **Blend Distance** on mask layer

### Gaps Between Different Layers

**Fix**:
- Increase **Blend Distance** on higher-priority layers
- Allows foliage to "bleed" into adjacent areas
- Adjust in 100cm increments

### Performance Issues

**Optimize**:
- Enable **Streaming** for large landscapes
- Reduce **Grid Cell Size** (100cm default)
- Use **Cull Distance** on foliage types
- Disable **Cast Shadows** for distant foliage

### Plugin Won't Build

**Check**:
1. Visual Studio 2022 installed with C++ workload
2. Unreal Engine 5.5 installed correctly
3. .uplugin file has ProceduralMeshComponent dependency
4. Regenerate project files after changes

**Fix**:
```bash
# Clean build
rd /s /q "Binaries" "Intermediate"
# Regenerate
"C:\Program Files\Epic Games\UE_5.5\Engine\Binaries\DotNET\UnrealBuildTool\UnrealBuildTool.exe" -projectfiles -project="RedHero.uproject" -game -rocket -progress
```

### HISM Components Disappear After PIE

**Expected Behavior**:
- HISM components are marked `RF_Transient`
- They don't save with the level (prevents clutter)
- Regenerate on BeginPlay automatically (if not streaming)

**If using streaming**:
- Foliage loads dynamically around player
- Not generated at BeginPlay

---

## Workflow Summary

### Python App
1. Create project → Import heightmap
2. Create intensity layer → Configure alpha source (WHERE)
3. Configure subchannel source (WHICH species)
4. Assign species to subchannels via drag-and-drop
5. Add noise modulation for variation
6. Export masks (8-bit or 16-bit PNG)

### Unreal Engine
1. Import masks (sRGB OFF, Grayscale, NoMipmaps)
2. Add RedAtlasFoliageComponent to actor
3. Configure World Origin/Size (or auto-detect)
4. Create mask layers for each subchannel
5. Assign mask textures and foliage meshes
6. Set density, scale, rotation parameters
7. Click "Regenerate Foliage"

### Result
- Procedural foliage spawned across landscape
- Species distribution matches Red Atlas masks
- Natural variation from noise and density settings
- Optional streaming for large worlds

---

## Performance Tips

1. **Use 8-bit masks** for smaller file sizes (unless you need extreme precision)
2. **Enable streaming** for landscapes > 1km²
3. **Set Cull Distance** appropriately (10000cm = 100m)
4. **Use LODs** on static meshes
5. **Batch similar meshes** (one HISM per unique mesh)
6. **Disable shadows** for distant grass/small plants
7. **Reduce Grid Cell Size** only if needed (100cm default is good)

---

## Next Steps

- Experiment with different intensity sources (altitude, slope, water)
- Combine multiple intensity layers with different priorities
- Use noise modulation for natural variation
- Create biome-specific species libraries
- Export multiple layers for complex ecosystems

---

## Support

For issues or questions:
- Check console logs in both Python app and UE Editor
- Enable debug visualization in both systems
- Refer to `CLAUDE.md` for architecture details
- Check `LANDSCAPE_MATERIAL_SETUP.md` for material integration
