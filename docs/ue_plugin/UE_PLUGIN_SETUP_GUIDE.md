# Red Atlas UE Plugin - Manifest Import Workflow Guide

## Overview

This guide walks you through the **complete automated workflow** for importing Red Atlas foliage masks into Unreal Engine 5.5 using the manifest import system.

The manifest import system eliminates manual layer configuration by reading your exported `foliage_manifest.json` file and automatically creating all mask layers with correct species assignments.

---

## Prerequisites

1. **Red Atlas Python Application** installed and working
2. **Unreal Engine 5.5** project with landscape
3. **RedAtlasFoliage plugin** installed in your UE project
4. **Static mesh assets** for your foliage species

---

## Workflow Overview

```
Red Atlas App                    Unreal Engine
─────────────                    ─────────────
1. Create project
2. Draw splines
3. Configure layers
4. Export masks & manifest  ──>  5. Import masks as textures
                                 6. Create mesh map asset
                                 7. One-click manifest import
                                 8. Generate foliage
```

---

## Step 1: Export from Red Atlas (Python App)

### 1.1 Open your project in Red Atlas

```bash
python app.py
# File → Open Project → RedHero.json
```

### 1.2 Configure your intensity layers

Your project already has:
- **Trees layer** with 3 subchannels (Deciduous, Blend Zone, Coniferous)
- **Flowers layer** with 2 subchannels (Wet Flowers, Dry Flowers)
- Species assignments configured per subchannel

### 1.3 Export masks

1. **File → Export Masks**
2. Select export folder (e.g., `C:/Users/andbe/git/red-atlas/exports`)
3. Choose **RGBA** format
4. Select **8-bit** or **16-bit** depth
5. Click **Export**

This exports:
- `Untitled Project_Mask_Trees_rgba.png` (RGB = subchannels, A = intensity)
- `Untitled Project_Mask_Flowers_rgba.png` (RGB = subchannels, A = intensity)
- `Untitled Project_foliage_manifest.json` ✅ **THIS IS THE KEY FILE**
- `Untitled Project_Splines.json`
- `Untitled Project_export_metadata.json`

### 1.4 Verify the manifest

Open `Untitled Project_foliage_manifest.json` and verify it contains:

```json
{
  "version": "2.3",
  "project_name": "Untitled Project",
  "layers": [
    {
      "name": "Trees",
      "mask_file": "Untitled Project_Mask_Trees_rgba.png",
      "sub_layers": [
        {
          "name": "Deciduous",
          "channel": "R",
          "species": [
            {"name": "oak_tree", "density_multiplier": 1.0, "weight": 1.0},
            {"name": "MapleTree", "density_multiplier": 1.0, "weight": 1.0}
          ]
        },
        ...
      ]
    },
    ...
  ],
  "species_library": {
    "oak_tree": { ... },
    "pine_tree": { ... },
    ...
  }
}
```

---

## Step 2: Import Masks into Unreal Engine

### 2.1 Create a textures folder

In Content Browser:
1. Right-click → **New Folder** → Name it `Textures`
2. Inside `Textures`, create `Masks` folder
3. Your path should be: `/Game/Textures/Masks`

### 2.2 Import mask PNGs

1. Drag your exported PNG files into `/Game/Textures/Masks`
   - `Untitled Project_Mask_Trees_rgba.png`
   - `Untitled Project_Mask_Flowers_rgba.png`

### 2.3 Configure texture import settings ⚠️ **CRITICAL**

For **EACH** imported texture:

1. Double-click to open Texture Editor
2. Set these properties:

| Property | Value | Why |
|----------|-------|-----|
| **sRGB** | ❌ **OFF** | Masks are data, not color |
| **Compression Settings** | `Grayscale` or `VectorDisplacementmap` | Best for masks |
| **Mip Gen Settings** | `NoMipmaps` | Preserve exact values |
| **Texture Group** | `World` | Standard for terrain data |

3. Click **Save**
4. Repeat for all mask textures

---

## Step 3: Copy JSON Files to Accessible Location

The plugin needs to read JSON files at runtime, so place them somewhere accessible:

### Option A: Copy to project Content folder (recommended)

```
YourProject/Content/RedAtlas/
  ├── foliage_manifest.json
  └── species_library.json
```

### Option B: Use absolute paths

Keep files in Red Atlas export folder:
```
C:/Users/andbe/git/red-atlas/exports/Untitled Project_foliage_manifest.json
C:/Users/andbe/git/red-atlas/species_library.json
```

**Note on species_library.json format:**
The plugin supports both dictionary format (Red Atlas default) and array format:

✅ **Dictionary format** (Red Atlas default):
```json
{
  "oak_tree": { "name": "oak_tree", ... },
  "pine_tree": { "name": "pine_tree", ... }
}
```

✅ **Array format** (legacy):
```json
{
  "species": [
    { "name": "oak_tree", ... },
    { "name": "pine_tree", ... }
  ]
}
```

---

## Step 4: Create Species Mesh Map Data Asset

The mesh map links species names (e.g., `"oak_tree"`) to UE static meshes.

### 4.1 Create the asset

1. Content Browser → Right-click → **Miscellaneous → Data Asset**
2. Select **RedAtlasSpeciesMeshMap**
3. Name it `DA_SpeciesMeshMap`

### 4.2 Configure species mappings

Open `DA_SpeciesMeshMap` and add entries for each species in your manifest:

| Species Name | Static Mesh | Notes |
|--------------|-------------|-------|
| `oak_tree` | Your oak tree mesh | Match name EXACTLY (case-sensitive) |
| `MapleTree` | Your maple tree mesh | Match name EXACTLY |
| `pine_tree` | Your pine tree mesh | Match name EXACTLY |
| `Bluebell` | SM_Plant_Grass_Bluebell_Flower_01 | From Stylized Grass Pack |
| `wildflower` | SM_Plant_Grass_Assemble_Clover_02 | From Stylized Grass Pack |

**IMPORTANT:** Species names must **exactly match** what's in your `species_library.json`.

---

## Step 5: Add RedAtlasFoliageComponent to Level

### 5.1 Create actor with component

1. In level, create an **Empty Actor** (or use existing actor)
2. **Place at world origin (0, 0, 0)** for simplicity
3. Select the actor
4. Click **Add Component** → Search for **Red Atlas Foliage Component**

### 5.2 Configure component properties

Open the component details panel and configure:

#### **Red Atlas | Species** section:

| Property | Value | Example |
|----------|-------|---------|
| **Species Mesh Map** | Select `DA_SpeciesMeshMap` | Your created data asset |
| **Species Library JSON Path** | Path to `species_library.json` | `C:/Users/andbe/git/red-atlas/species_library.json` |
| **Auto Reload JSON On Regenerate** | ✅ **True** | Recommended |
| **Foliage Manifest JSON Path** | Path to `foliage_manifest.json` | `C:/Users/andbe/git/red-atlas/exports/Untitled Project_foliage_manifest.json` |
| **Layer Textures** | Map layer names to textures | See below |

#### **Layer Textures Map** (IMPORTANT):

Click the **+** button to add entries for each layer in your manifest:

| Key (Layer Name) | Value (Texture) |
|------------------|-----------------|
| `Trees` | Select your `Untitled Project_Mask_Trees_rgba` texture |
| `Flowers` | Select your `Untitled Project_Mask_Flowers_rgba` texture |

**Note:** The layer names must match exactly what's in your manifest JSON (case-sensitive).

#### **Red Atlas | World Mapping** section:

| Property | Value |
|----------|-------|
| **Target Landscape** | Select your landscape actor |
| **Auto Detect Landscape Bounds** | ✅ **True** |

#### **Red Atlas | Generation** section:

| Property | Recommended Value |
|----------|-------------------|
| **Random Seed** | `0` (match your Red Atlas project) |
| **Grid Cell Size** | `100.0` |
| **Auto Regenerate** | ❌ **False** (manual control) |

---

## Step 6: Auto-Configure from Manifest 🚀

This is the magic step that replaces all manual layer configuration!

### 6.1 Click "Configure From Manifest" button

In the component details panel, under **Red Atlas | Species**, find and click:

**▶ Configure From Manifest**

### 6.2 Check the Output Log

You should see:

```
LogTemp: [Red Atlas] Configuring component from manifest: C:/Users/.../foliage_manifest.json
LogTemp: [Red Atlas Manifest] Loaded manifest v2.3: 2 layers
LogTemp: [Red Atlas Manifest] Created layer 'Trees_Deciduous' (priority=0, channel=R, species=2)
LogTemp: [Red Atlas Manifest] Created layer 'Trees_Blend Zone' (priority=1, channel=G, species=2)
LogTemp: [Red Atlas Manifest] Created layer 'Trees_Coniferous' (priority=2, channel=B, species=1)
LogTemp: [Red Atlas Manifest] Created layer 'Flowers_Wet Flowers' (priority=3, channel=R, species=1)
LogTemp: [Red Atlas Manifest] Created layer 'Flowers_Dry Flowers' (priority=4, channel=G, species=1)
LogTemp: [Red Atlas] Successfully configured 5 mask layers from manifest
LogTemp: [Red Atlas] Next steps:
LogTemp: [Red Atlas]   1. Verify mask textures are assigned (or assign manually if not found)
LogTemp: [Red Atlas]   2. Click 'Detect Landscape Bounds' to set WorldOrigin/WorldSize
LogTemp: [Red Atlas]   3. Click 'Regenerate Foliage' to spawn foliage
```

### 6.3 Verify created layers

Expand the **Mask Layers** array in the component. You should see 5 layers:

1. **Trees_Deciduous** (Priority 0)
   - Mask Texture: `Untitled Project_Mask_Trees_rgba`
   - Species Assignments: `oak_tree`, `MapleTree`

2. **Trees_Blend Zone** (Priority 1)
   - Mask Texture: `Untitled Project_Mask_Trees_rgba` (same texture!)
   - Species Assignments: `pine_tree`, `oak_tree`

3. **Trees_Coniferous** (Priority 2)
   - Mask Texture: `Untitled Project_Mask_Trees_rgba` (same texture!)
   - Species Assignments: `pine_tree`

4. **Flowers_Wet Flowers** (Priority 3)
   - Mask Texture: `Untitled Project_Mask_Flowers_rgba`
   - Species Assignments: `Bluebell`

5. **Flowers_Dry Flowers** (Priority 4)
   - Mask Texture: `Untitled Project_Mask_Flowers_rgba` (same texture!)
   - Species Assignments: `wildflower`

**Note:** Multiple layers can share the same RGBA texture - each layer reads a different channel (R/G/B).

---

## Step 7: Detect Landscape Bounds

Click the **▶ Detect Landscape Bounds** button.

This auto-fills:
- **World Origin**: Bottom-left corner of your landscape
- **World Size**: Landscape dimensions in world units

Verify these values match your landscape extents.

---

## Step 8: Generate Foliage 🎉

Click the **▶ Regenerate Foliage** button.

The plugin will:
1. Load `species_library.json`
2. Resolve species → mesh mappings
3. Sample mask textures at each grid cell
4. Spawn foliage instances with correct densities, scales, rotations

Watch the Output Log for progress and any warnings.

---

## Troubleshooting

### ❌ "No texture assigned for layer" warnings

**Problem:** Layer not found in `LayerTextures` map

**Solution:**
1. Open component properties
2. Find **Layer Textures** map
3. Click **+** to add entry
4. Set Key = layer name (e.g., "Trees")
5. Set Value = your imported texture
6. Click "Configure From Manifest" again

---

### ❌ "Species has no mesh in mesh map"

**Problem:** Species name in manifest doesn't match mesh map

**Solution:**
1. Open `DA_SpeciesMeshMap`
2. Verify species names **exactly match** (case-sensitive):
   - Manifest: `"oak_tree"` → Mesh Map: `oak_tree` ✅
   - Manifest: `"oak_tree"` → Mesh Map: `Oak_Tree` ❌ WRONG

---

### ❌ No foliage spawns

**Checklist:**
1. ✅ All layers have `bEnabled = true`
2. ✅ Mask textures assigned to layers
3. ✅ Species mesh map has all species with valid meshes
4. ✅ `WorldOrigin` and `WorldSize` match landscape bounds
5. ✅ Masks are not all black (0 values)

---

### ❌ Foliage in wrong location

**Problem:** Foliage displaced from landscape

**Solution:**
1. Verify `WorldOrigin` and `WorldSize` match your landscape
2. Verify mask resolution matches landscape resolution
3. Click **Detect Landscape Bounds** to auto-fix

---

### ❌ All one species spawning

**Problem:** Plugin reading wrong mask channel

**Current Status:** The plugin creates layers correctly from manifest, but you need to verify it's reading the correct RGBA channel per layer.

**Workaround:** Check the `RedAtlasMaskProcessor` to ensure channel mapping (R=0, G=1, B=2) is correct.

---

## Advanced: Updating Species Parameters

### Workflow A: Update in species_library.json

1. Edit `species_library.json` in Red Atlas app or text editor
2. Change parameters (e.g., `base_density`, `scale_min`, etc.)
3. In UE, click **Regenerate Foliage**
4. Plugin auto-reloads JSON and applies new parameters ✅

### Workflow B: Re-export from Red Atlas

1. Change parameters in Red Atlas app
2. Export again (overwrites manifest)
3. In UE, click **Configure From Manifest** again
4. Click **Regenerate Foliage**

---

## Summary: Complete Workflow Checklist

- [ ] **Step 1:** Export masks + manifest from Red Atlas
- [ ] **Step 2:** Import mask PNGs into UE (`/Game/Textures/Masks`)
  - [ ] Set sRGB = OFF for all masks ⚠️
  - [ ] Set Compression = Grayscale
- [ ] **Step 3:** Copy JSON files to accessible location
- [ ] **Step 4:** Create `DA_SpeciesMeshMap` with species → mesh mappings
- [ ] **Step 5:** Add `RedAtlasFoliageComponent` to level actor
  - [ ] Set `SpeciesMeshMap`
  - [ ] Set `SpeciesLibraryJSONPath`
  - [ ] Set `FoliageManifestJSONPath`
  - [ ] Set `MaskTexturesFolder`
  - [ ] Set `TargetLandscape`
- [ ] **Step 6:** Click **▶ Configure From Manifest** button
- [ ] **Step 7:** Click **▶ Detect Landscape Bounds** button
- [ ] **Step 8:** Click **▶ Regenerate Foliage** button
- [ ] **Result:** Foliage spawned! 🎉

---

## Next Steps

- Adjust per-species density multipliers in manifest
- Tune `BlendDistance` on layers for smoother transitions
- Enable streaming for large landscapes (`bEnableStreaming = true`)
- Configure landscape material to use same masks

---

## Files Reference

### Python App Exports:
```
exports/
├── Untitled Project_Mask_Trees_rgba.png
├── Untitled Project_Mask_Flowers_rgba.png
├── Untitled Project_foliage_manifest.json  ← Import this
└── Untitled Project_Splines.json
```

### Red Atlas Root:
```
species_library.json  ← Import this
```

### Unreal Project:
```
Content/
├── Textures/
│   └── Masks/
│       ├── Untitled Project_Mask_Trees_rgba  (imported)
│       └── Untitled Project_Mask_Flowers_rgba  (imported)
└── RedAtlas/
    ├── DA_SpeciesMeshMap  (created)
    ├── foliage_manifest.json  (copied)
    └── species_library.json  (copied)
```

---

## Benefits of Manifest Workflow

✅ **No manual layer configuration** - One button replaces 30+ clicks
✅ **Guaranteed accuracy** - Species assignments match Python app exactly
✅ **Easy updates** - Re-export and re-import to sync changes
✅ **Version control friendly** - Manifest is human-readable JSON
✅ **Scalable** - Works with 2 layers or 20 layers equally easily

---

## Questions?

Check the CLAUDE.md file in the Red Atlas repository for detailed architecture documentation.
