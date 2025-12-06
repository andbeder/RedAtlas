# Red Atlas → Unreal Engine 5.5 Quick Start

## 5-Minute Workflow

### Step 1: Python App - Create Masks (2 min)

1. Run `python app.py`
2. **File → New Project** → Import heightmap
3. **Intensity Layers** tab → **New Layer**
4. **Alpha Source**: Distance from Path (draw some paths first) or Altitude
5. **Subchannel Source**: Altitude (0-65535 range)
6. **Add 3 Subchannels**:
   - Red: "Low Trees"
   - Green: "Mid Trees"
   - Blue: "High Grass"
7. **Species** tab (left) → **Drag species** onto each subchannel
8. **Regenerate & Preview This Layer**
9. **File → Export Masks** → Choose folder

**Result**: 4 PNG files exported (alpha + 3 subchannels)

---

### Step 2: Unreal Engine - Import & Setup (3 min)

#### Import Masks

1. Drag PNGs into Content Browser
2. **Import Settings**: ✅ sRGB OFF, Grayscale, NoMipmaps

#### Add Component

1. Create empty actor at world origin
2. Add **RedAtlasFoliageComponent**
3. Set **Target Landscape** → Your landscape actor
4. Click **"Detect Landscape Bounds"** button

#### Create Mask Layers

For each subchannel (Red, Green, Blue):

1. **Mask Layers** → **+ Add**
2. **Layer Name**: "Low Trees" / "Mid Trees" / "High Grass"
3. **Priority**: 1 / 2 / 3 (higher = higher priority)
4. **Mask Texture**: subchannel_0 / 1 / 2
5. **Foliage Types** → **+ Add**:
   - **Mesh**: Your tree/grass mesh
   - **Base Density**: 0.5 (trees) or 1.5 (grass)
   - **Minimum Distance**: 200cm (trees) or 50cm (grass)

#### Generate

1. Click **"Regenerate Foliage"**
2. Done!

---

## Critical Settings

### Mask Import
- ✅ **sRGB**: OFF
- ✅ **Compression**: Grayscale
- ✅ **Mip Gen**: NoMipmaps

### World Mapping
- **World Origin**: Landscape minimum corner
- **World Size**: Landscape extent (XY only, Z=0)
- **Use "Detect Landscape Bounds"** for auto-setup

### Foliage Density
- **Base Density**: Mean instances per 100m² (0.5 = sparse, 1.5 = dense)
- **Minimum Distance**: Poisson spacing (200cm = trees, 50cm = grass)

---

## Common Issues

**Foliage not appearing?**
- Check mask texture: sRGB OFF
- Check World Origin/Size matches landscape
- Check Base Density > 0

**Trees stacking?**
- Set Minimum Distance = 200-500cm

**Foliage offset from landscape?**
- Click "Detect Landscape Bounds"

**Build errors?**
```bash
cd "C:\Users\andbe\Documents\Unreal Projects\RedHero"
cmd /c "\"C:\Program Files\Epic Games\UE_5.5\Engine\Build\BatchFiles\Build.bat\" RedHeroEditor Win64 Development \"RedHero.uproject\" -waitmutex"
```

---

## Next Steps

- Read `UE_INTEGRATION_GUIDE.md` for full documentation
- Experiment with noise modulation in Python app
- Try different intensity sources (slope, water distance)
- Enable streaming for large landscapes

---

## File Locations

- **Python App**: `C:\Users\andbe\git\red-atlas\`
- **UE Plugin**: `C:\Users\andbe\Documents\Unreal Projects\RedHero\Plugins\RedAtlasFoliage\`
- **Documentation**: `red-atlas/UE_INTEGRATION_GUIDE.md`
