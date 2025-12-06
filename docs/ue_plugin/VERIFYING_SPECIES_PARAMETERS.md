# Verifying Species Parameters in UE Plugin

## Overview

The plugin now shows all loaded species parameters in **read-only mode** so you can verify they're being loaded correctly from the `species_library.json` file.

---

## How to Verify Parameters

### Method 1: Output Log (Recommended)

When you click **"Regenerate Foliage"**, the Output Log will show detailed parameters for each species:

```
[Red Atlas] Loaded 9 species from JSON: C:/path/to/species_library.json
[Red Atlas] Layer 'Trees_Deciduous': Resolved 2 species from JSON
  - Species: oak_tree, BaseDensity=0.050, DensityMult=1.00, MinDist=2000cm, Scale=[0.90-1.10]
  - Species: MapleTree, BaseDensity=0.050, DensityMult=1.00, MinDist=2000cm, Scale=[0.80-1.20]
[Red Atlas] Layer 'Trees_BlendZone': Resolved 2 species from JSON
  - Species: pine_tree, BaseDensity=0.050, DensityMult=1.00, MinDist=2000cm, Scale=[0.85-1.15]
  - Species: oak_tree, BaseDensity=0.050, DensityMult=1.00, MinDist=2000cm, Scale=[0.90-1.10]
...
```

**What to check:**
- ✅ `BaseDensity` matches your JSON (e.g., `0.05` for trees)
- ✅ `DensityMult` is from your manifest species assignment
- ✅ `MinDist` matches your JSON (e.g., `2000` cm = 20 meters for trees)
- ✅ `Scale` range matches your JSON

---

### Method 2: Component Details Panel

After clicking **"Regenerate Foliage"**, you can inspect each layer's loaded parameters:

1. Select your actor with `RedAtlasFoliageComponent`
2. In Details panel, expand **Mask Layers** array
3. Expand any layer (e.g., `Trees_Deciduous`)
4. Find section: **"Foliage | Loaded From JSON (Read Only)"**
5. Expand **Foliage Types** array

You'll see all parameters for each species in that layer:

```
Foliage Types (Read Only)
├─ [0] oak_tree
│   ├─ Mesh: StaticMesh'OakTree'
│   ├─ Base Density: 0.05
│   ├─ Density Std Dev: 0.01
│   ├─ Density Multiplier: 1.0
│   ├─ Minimum Distance: 2000.0
│   ├─ Scale Range: (0.9, 1.1)
│   ├─ Rotation Range: (0.0, 360.0)
│   ├─ Surface Alignment Strength: 0.05
│   └─ ...
└─ [1] MapleTree
    └─ ...
```

---

## Understanding Density Parameters

### Base Density
- **Definition:** Mean instances per 100 square meters
- **From:** `species_library.json` → `"base_density"`
- **Example:** `0.05` = 1 tree per 2000 m² (roughly 45m × 45m)
- **Range:** 0.0 - 2.0

### Density Multiplier
- **Definition:** Additional multiplier from manifest
- **From:** Manifest `species_assignment` → `"density_multiplier"`
- **Purpose:** Override density per layer/subchannel
- **Example:** Set to `2.0` to double tree density in specific areas

### Effective Density Calculation
```
Effective Density = BaseDensity × DensityMultiplier × MaskIntensity
```

**Example:**
- BaseDensity = 0.05 (from JSON)
- DensityMultiplier = 1.0 (from manifest)
- MaskIntensity = 0.8 (from mask texture at that location)
- **Result:** 0.05 × 1.0 × 0.8 = 0.04 instances/100m²

---

## Common Issues & Solutions

### ❌ BaseDensity shows 1.0 instead of 0.05

**Problem:** Species not found in `species_library.json`

**Fix:**
1. Check Output Log for: `"Species 'oak_tree' not found in JSON"`
2. Verify species name in JSON matches exactly (case-sensitive)
3. Check JSON format is correct (dictionary or array)

---

### ❌ DensityMultiplier is wrong

**Problem:** Manifest species assignment has incorrect value

**Fix:**
1. Open your manifest JSON
2. Find the layer → sub_layer → species array
3. Check `"density_multiplier"` value
4. Re-export from Red Atlas if needed

---

### ❌ Foliage Types array is empty

**Problem:** Species not resolved (missing mesh map or JSON file)

**Fix:**
1. Check Output Log for warnings
2. Verify `SpeciesMeshMap` has entries for all species
3. Verify `SpeciesLibraryJSONPath` points to valid file
4. Ensure species names match between manifest, JSON, and mesh map

---

### ❌ MinimumDistance = 0 (trees overlapping)

**Problem:** JSON has `"minimum_distance": 0.0`

**Fix:**
1. Edit `species_library.json`
2. Set `"minimum_distance": 2000.0` for trees (20 meters)
3. Click "Regenerate Foliage" again
4. Check Output Log to verify new value loaded

---

## Expected Values from Your species_library.json

Based on your current JSON:

| Species | BaseDensity | MinDistance | Scale Range | Surface Alignment |
|---------|-------------|-------------|-------------|-------------------|
| oak_tree | 0.05 | 2000 cm | 0.9 - 1.1 | 0.05 |
| MapleTree | 0.05 | 2000 cm | 0.8 - 1.2 | 0.1 |
| pine_tree | 0.05 | 2000 cm | 0.85 - 1.15 | 0.1 |
| Bluebell | 0.5 | 200 cm | 0.8 - 1.2 | 0.1 |
| wildflower | 1.0 | 80 cm | 0.7 - 1.3 | 0.15 |

---

## Density Reference Table

For context on what different densities mean:

| BaseDensity | Meaning | Use Case |
|-------------|---------|----------|
| 0.01 | Very sparse (1 per 10,000 m²) | Large lone trees |
| 0.05 | Sparse (1 per 2,000 m²) | Forest trees (your default) |
| 0.1 | Light (1 per 1,000 m²) | Dense forest |
| 0.5 | Moderate (1 per 200 m²) | Bushes, flowers |
| 1.0 | Dense (1 per 100 m²) | Grass, small plants |
| 2.0 | Very dense (2 per 100 m²) | Ground cover |

**Note:** These are **mean values** - actual density varies with:
- `DensityStdDev` (Gaussian variation)
- `DensityMultiplier` (per-layer override)
- Mask intensity (0-1 at each location)

---

## Testing Density Changes

To verify density is working:

1. **Before:**
   - Note current tree count in Output Log
   - Take screenshot of foliage distribution

2. **Change density:**
   - Edit `species_library.json`
   - Change `"base_density": 0.05` → `0.1` (double density)

3. **Regenerate:**
   - Click "Regenerate Foliage"
   - Check Output Log for new density value
   - Verify in Details panel → Foliage Types

4. **Verify:**
   - Tree count should roughly double
   - Distribution should be denser

---

## Debug Checklist

If foliage isn't spawning with expected density:

- [ ] Output Log shows correct `BaseDensity` value
- [ ] Output Log shows correct `DensityMultiplier` value
- [ ] Foliage Types array in Details panel shows correct values
- [ ] Mask textures have non-zero values (check in texture viewer)
- [ ] WorldOrigin and WorldSize are correct (landscape bounds)
- [ ] TargetLandscape is assigned
- [ ] Species have valid meshes assigned in SpeciesMeshMap

---

## Summary

**Two ways to verify parameters:**

1. ✅ **Output Log** - Shows all values when foliage regenerates
2. ✅ **Details Panel** - Shows read-only parameters per layer

**Both sources should match your `species_library.json` file.**

If they don't match, the problem is either:
- JSON not loading (check file path)
- Species not found (check name matching)
- Mesh map missing species (check data asset)

Check the Output Log first - it will tell you exactly what values were loaded! 🔍
