# Red Atlas UE Plugin - Quick Start Guide

## 5-Minute Setup

### Step 1: Export from Red Atlas
```bash
python app.py
# File → Export Masks (RGBA format)
```

**You get:**
- `ProjectName_Mask_Trees_rgba.png`
- `ProjectName_Mask_Flowers_rgba.png`
- `ProjectName_foliage_manifest.json`

---

### Step 2: Import into UE

1. **Import mask textures** → `/Game/Textures/Masks`
   - ⚠️ Set **sRGB = OFF** for each texture!
   - Set **Compression = Grayscale**

2. **Create Species Mesh Map** data asset
   - Right-click → Miscellaneous → Data Asset → `RedAtlasSpeciesMeshMap`
   - Add entries: `oak_tree` → mesh, `pine_tree` → mesh, etc.

---

### Step 3: Configure Component

1. Add `RedAtlasFoliageComponent` to actor
2. Set these 4 properties:

   | Property | Value |
   |----------|-------|
   | **Species Mesh Map** | `DA_SpeciesMeshMap` |
   | **Species Library JSON Path** | `C:/path/to/species_library.json` |
   | **Foliage Manifest JSON Path** | `C:/path/to/foliage_manifest.json` |
   | **Layer Textures** | See below ↓ |

3. **Layer Textures Map** - Add these entries:

   | Key | Value |
   |-----|-------|
   | `Trees` | `Mask_Trees_rgba` texture |
   | `Flowers` | `Mask_Flowers_rgba` texture |

---

### Step 4: Generate Foliage

1. Click **"Configure From Manifest"** button
2. Click **"Detect Landscape Bounds"** button
3. Click **"Regenerate Foliage"** button
4. **Done!** 🎉

---

## Expected Output Log

```
[Red Atlas] Configuring component from manifest
[Red Atlas Manifest] Loaded manifest v2.3: 2 layers
[Red Atlas Manifest] Layer 'Trees' using manually assigned texture: Mask_Trees_rgba
[Red Atlas Manifest] Layer 'Flowers' using manually assigned texture: Mask_Flowers_rgba
[Red Atlas Manifest] Created layer 'Trees_Deciduous' (priority=0, channel=R, species=2, texture=assigned)
[Red Atlas Manifest] Created layer 'Trees_BlendZone' (priority=1, channel=G, species=2, texture=assigned)
[Red Atlas Manifest] Created layer 'Trees_Coniferous' (priority=2, channel=B, species=1, texture=assigned)
[Red Atlas Manifest] Created layer 'Flowers_WetFlowers' (priority=3, channel=R, species=1, texture=assigned)
[Red Atlas Manifest] Created layer 'Flowers_DryFlowers' (priority=4, channel=G, species=1, texture=assigned)
[Red Atlas] Successfully configured 5 mask layers from manifest
```

---

## What Gets Created

| # | Layer Name | Texture | Channel | Species |
|---|------------|---------|---------|---------|
| 1 | Trees_Deciduous | Trees_rgba | **R** | oak_tree, MapleTree |
| 2 | Trees_BlendZone | Trees_rgba | **G** | pine_tree, oak_tree |
| 3 | Trees_Coniferous | Trees_rgba | **B** | pine_tree |
| 4 | Flowers_WetFlowers | Flowers_rgba | **R** | Bluebell |
| 5 | Flowers_DryFlowers | Flowers_rgba | **G** | wildflower |

---

## Common Issues

### ❌ "No texture assigned for layer 'Trees'"

**Fix:** Add entry to `LayerTextures` map:
- Key: `Trees`
- Value: Select your `Mask_Trees_rgba` texture

### ❌ "Species 'oak_tree' has no mesh"

**Fix:** Open `DA_SpeciesMeshMap` and add matching entry

### ❌ Wrong location

**Fix:** Click **"Detect Landscape Bounds"** button
