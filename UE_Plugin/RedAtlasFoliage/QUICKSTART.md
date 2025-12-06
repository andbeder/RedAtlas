# Red Atlas Foliage - Quick Start Guide

Get up and running with Red Atlas automated foliage in 5 minutes!

## Prerequisites

- Unreal Engine 5.5+
- Red Atlas Python app with exported masks
- A landscape in your level

## Step 1: Install Plugin (1 minute)

1. Copy `RedAtlasFoliage` folder to your project's `Plugins/` directory
2. Restart Unreal Editor
3. Enable plugin: Edit → Plugins → search "Red Atlas" → Enable → Restart

## Step 2: Import Masks (2 minutes)

1. Drag your exported mask PNGs into Content Browser

2. **For EACH mask texture**, set these properties:
   ```
   Compression Settings: BC4 (or Displacementmap for 16-bit)
   sRGB: ❌ DISABLED
   Mip Gen Settings: NoMipmaps
   Texture Group: WorldNormalMap
   ```

3. Click **Save All**

## Step 3: Setup Component (1 minute)

1. Create empty Actor in your level
2. Add Component → **Red Atlas Foliage Component**
3. In Details panel:
   - Set **Target Landscape** → Pick your landscape
   - Click **Detect Landscape Bounds** button
   - Set **Random Seed** (match Red Atlas project seed)

## Step 4: Configure Layers (3 minutes)

### Add Mask Layers

Click + on **Mask Layers** array for each exported mask:

**Example: Path Layer (Priority 0)**
```
Layer Name: "Path"
Priority: 0
Mask Texture: (select Path_Mask texture)
Enabled: ✅

Landscape Material:
  Paint Landscape Material: ✅
  Landscape Layer Name: "Dirt"

Foliage Types:
  [0]:
    Mesh: (select small rock mesh)
    Base Density: 0.05
    Scale Range: 0.8 - 1.2
```

**Example: Flowers Layer (Priority 2)**
```
Layer Name: "Flowers"
Priority: 2
Mask Texture: (select Flowers_Mask texture)
Enabled: ✅

Landscape Material:
  Paint Landscape Material: ✅
  Landscape Layer Name: "Grass"

Foliage Types:
  [0]:
    Mesh: (select flower mesh A)
    Base Density: 0.3
    Scale Range: 0.9 - 1.1
    Rotation Range: 0 - 360
  [1]:
    Mesh: (select flower mesh B)
    Base Density: 0.2
    Scale Range: 0.8 - 1.0
```

**Example: Long Grass Layer (Priority 3)**
```
Layer Name: "Long Grass"
Priority: 3
Mask Texture: (select LongGrass_Mask texture)
Enabled: ✅

Landscape Material:
  Paint Landscape Material: ✅
  Landscape Layer Name: "TallGrass"

Foliage Types:
  [0]:
    Mesh: (select grass mesh)
    Base Density: 2.0
    Scale Range: 0.7 - 1.3
    Rotation Range: 0 - 360
    Align To Surface: ✅
    Surface Alignment Strength: 0.8
```

### Priority Reminder

Remember the **inverted hierarchy**:
- **Higher priority = wins**
- Priority 3 (Long Grass) overrides all others
- Priority 0 (Path) only appears where all others are 0

## Step 5: Generate! (< 1 minute)

1. Click **Regenerate Foliage** button
2. Wait for generation to complete
3. Foliage appears! 🎉

## Quick Settings Reference

### Good Default Values

**Grid Cell Size**: 100.0 (smaller = more accurate, slower)

**Density Values**:
- Dense grass/flowers: 1.0 - 5.0
- Scattered plants: 0.1 - 0.5
- Rare objects: 0.01 - 0.1

**Cull Distance**:
- Small grass: 5000 - 8000
- Flowers/plants: 8000 - 12000
- Large objects: 15000 - 25000

**Scale Range**:
- Natural variation: 0.8 - 1.2
- High variation: 0.5 - 1.5
- Uniform: 1.0 - 1.0

**Rotation Range**:
- Full random: 0 - 360
- Limited: 0 - 45 (for directional plants)
- No rotation: 0 - 0

## Troubleshooting

### Nothing spawns?
- ✅ Check mask textures have non-zero values (view in texture editor)
- ✅ Click "Detect Landscape Bounds"
- ✅ Increase Base Density to 1.0+
- ✅ Check at least one layer has Enabled = true

### Wrong locations?
- ✅ Verify WorldOrigin and WorldSize match your landscape
- ✅ Check mask textures imported correctly (not inverted/flipped)

### Poor performance?
- ✅ Increase Grid Cell Size to 150-200
- ✅ Lower Base Density
- ✅ Set Cull Distance on all foliage types

### Landscape not painting?
- ✅ Create landscape layer info objects first (Landscape Mode)
- ✅ Verify Landscape Layer Name matches exactly (case-sensitive)
- ✅ Enable "Paint Landscape Material" checkbox

## Next Steps

- Read full README.md for detailed documentation
- Experiment with density and scale values
- Add multiple foliage types per layer for variety
- Use debug visualization to verify mask coverage

## Tips & Tricks

### Preview Masks
Enable debug visualization to see which mask wins where:
```
Show Debug Visualization: ✅
Show Debug Grid: ✅
Debug Visualization Opacity: 0.5
```

### Iterate Quickly
Enable auto-regenerate for instant feedback:
```
Auto Regenerate: ✅
```
⚠️ **Warning**: Can be slow for large landscapes!

### Match Red Atlas Seed
Use the same random seed as your Red Atlas project for consistent results:
```
Red Atlas Project: seed = 12345
UE Component: Random Seed = 12345
```

### Layer Naming Convention
Use descriptive names that match your workflow:
- "Path_Dirt" (Priority 0)
- "NearPath_SmallPlants" (Priority 1)
- "MidRange_Flowers" (Priority 2)
- "FarRange_LongGrass" (Priority 3)

---

**You're all set!** Happy foliage painting! 🌿🌸🌾
