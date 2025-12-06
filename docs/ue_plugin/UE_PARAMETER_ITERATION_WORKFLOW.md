# UE Parameter Iteration Workflow

## Overview

The UE plugin now supports **in-editor parameter tweaking** with the ability to export modified values back to JSON. This enables rapid iteration without constantly switching between the Python app and Unreal Engine.

## Workflow: Tweak in UE, Export to JSON

### Step 1: Load Initial Values from JSON

1. **Set up your component:**
   - Assign `SpeciesLibraryJSONPath` to your `species_library.json`
   - Assign `SpeciesMeshMap` data asset
   - Configure mask layers with species assignments

2. **Load parameters:**
   - Check `bAutoReloadJSONOnRegenerate`
   - Click **"Regenerate Foliage"** button
   - Parameters from JSON populate the FoliageTypes array

**Result:** All species parameters are now loaded in the `FoliageTypes` array under each mask layer.

---

### Step 2: Tweak Parameters in UE Editor

1. **Find the parameters:**
   - Expand a mask layer in the component details
   - Expand **"Foliage > Parameters (Editable)"**
   - Expand **"Foliage Types"** array

2. **Edit any parameter:**
   - **BaseDensity** (0-2.0) - Instances per square meter
   - **DensityStdDev** (0-1.0) - Gaussian variation
   - **DensityMultiplier** (0-2.0) - Additional multiplier
   - **MinimumDistance** (0-2000cm) - Poisson disk spacing
   - **ScaleRange** - Min/max uniform scale
   - **RotationRange** - Min/max yaw rotation
   - **SurfaceAlignmentStrength** (0-1.0) - Terrain alignment
   - **CullDistance** - Draw distance
   - **bCastShadows** - Shadow casting
   - And more...

3. **Regenerate to see changes:**
   - Click **"Regenerate Foliage"** after each tweak
   - Foliage spawns with new parameters immediately
   - Iterate quickly to find ideal values

**Tip:** You can edit values while in PIE (Play In Editor) for live testing, but changes won't persist unless you copy them before stopping PIE.

---

### Step 3: Export Modified Parameters

When you're happy with the values:

#### Option A: Export to Output Log (Quick Copy/Paste)

1. Click **"Export Parameters To Log"** button
2. Open Output Log (Window > Developer Tools > Output Log)
3. Find the export section:
   ```
   === Red Atlas Foliage Parameters Export ===
   Copy the JSON below to update your species_library.json

   {
     "OakTree": {
       "name": "OakTree",
       "base_density": 0.050,
       "minimum_distance": 500.0,
       ...
     },
     ...
   }

   === End Export ===
   Total species exported: 3
   ```
4. Copy the JSON (select between `{` and `}`)
5. Paste into your `species_library.json`

#### Option B: Export to File (Direct Save)

1. Click **"Export Parameters To File"** button
2. Enter file path: `C:/MyProject/exported_parameters.json`
3. File is saved with all current parameters
4. Merge into your `species_library.json` manually

---

### Step 4: Update Your Python Project

1. Open your `species_library.json` in the Python app directory
2. Replace or merge the exported species data
3. Save the file
4. Next time you regenerate in UE, it will use the new values

**Important:** The export uses mesh names as species names. Make sure these match your JSON structure.

---

## Example Iteration Session

### Initial State (from JSON)
```json
{
  "oak_tree": {
    "base_density": 0.05,
    "minimum_distance": 500.0,
    "scale_min": 0.9,
    "scale_max": 1.1
  }
}
```

### Iteration in UE

1. **Load and test:**
   - Regenerate foliage
   - Trees look too sparse

2. **Tweak density:**
   - Change `BaseDensity` from `0.05` to `0.08`
   - Regenerate
   - Better, but still sparse

3. **Tweak density again:**
   - Change `BaseDensity` to `0.12`
   - Regenerate
   - Perfect density!

4. **Adjust spacing:**
   - Trees sometimes too close
   - Change `MinimumDistance` from `500` to `600`
   - Regenerate
   - Good spacing!

5. **Adjust scale variation:**
   - Trees too uniform
   - Change `ScaleRange` from `[0.9-1.1]` to `[0.8-1.3]`
   - Regenerate
   - Nice variety!

### Export Final Values

Click "Export Parameters To Log", copy JSON:
```json
{
  "OakTree": {
    "name": "OakTree",
    "base_density": 0.120,
    "minimum_distance": 600.0,
    "scale_min": 0.80,
    "scale_max": 1.30,
    ...
  }
}
```

Update `species_library.json` with new values.

---

## Parameter Reference

### Density Parameters

| Parameter | Range | Description | Default |
|-----------|-------|-------------|---------|
| `BaseDensity` | 0-2.0 | Instances per 1 m² (mean) | 1.0 |
| `DensityStdDev` | 0-1.0 | Gaussian variation | 0.0 |
| `DensityMultiplier` | 0-2.0 | Additional scaling | 1.0 |

**Effective density** = `BaseDensity × DensityMultiplier`

**Examples:**
- `0.01` = Very sparse (1 per 100m²) - Large trees
- `0.05` = Sparse (5 per 100m²) - Medium trees
- `0.5` = Medium (50 per 100m²) - Small plants
- `2.0` = Dense (200 per 100m²) - Grass clumps

### Spatial Distribution

| Parameter | Range | Description | Default |
|-----------|-------|-------------|---------|
| `MinimumDistance` | 0-2000cm | Min spacing (Poisson disk) | 200cm |

**0 = Random placement** (faster, can overlap)
**>0 = Poisson disk** (evenly spaced, no overlap)

**Examples:**
- `0` - Grass (overlapping OK)
- `50` - Small flowers
- `200` - Bushes
- `500` - Medium trees
- `1000` - Large trees

### Transform Randomization

| Parameter | Range | Description | Default |
|-----------|-------|-------------|---------|
| `ScaleRange.Min` | 0.1-10.0 | Minimum uniform scale | 0.8 |
| `ScaleRange.Max` | 0.1-10.0 | Maximum uniform scale | 1.2 |
| `RotationRange.Min` | 0-360° | Minimum yaw rotation | 0° |
| `RotationRange.Max` | 0-360° | Maximum yaw rotation | 360° |
| `SurfaceAlignmentStrength` | 0-1.0 | Terrain alignment | 0.1 |
| `PositionJitter` | 0-100cm | Random XY offset | 10cm |

**SurfaceAlignment:**
- `0.0` = Always upright (buildings)
- `0.1` = Slight tilt (trees)
- `0.5` = Half-aligned (bushes on slopes)
- `1.0` = Fully aligned (grass on cliffs)

### Rendering

| Parameter | Range | Description | Default |
|-----------|-------|-------------|---------|
| `CullDistance` | 0-100000cm | Draw distance | 10000cm |
| `bCastShadows` | true/false | Cast dynamic shadows | true |
| `bCastStaticShadows` | true/false | Cast static shadows | true |
| `bAffectDistanceFieldLighting` | true/false | Distance field AO | true |

---

## Best Practices

### 1. Iterative Refinement

**Start broad, refine narrow:**
1. Adjust density until roughly correct
2. Adjust spacing to prevent overlap
3. Adjust scale variation for realism
4. Fine-tune other parameters

### 2. Test at Multiple Scales

- **Close-up view:** Check scale variation, spacing
- **Medium view:** Check density, distribution
- **Far view:** Check cull distance, LOD

### 3. Use Version Control

**Before major changes:**
1. Export current parameters to timestamped file
2. `exported_params_2025_12_05_v1.json`
3. Make changes
4. If you don't like them, revert to backup

### 4. Document Your Changes

In the Output Log export, add notes:
```
=== Oak Trees ===
Changed density from 0.05 to 0.12 - forests looked too sparse
Changed min distance from 500 to 600 - trees were clumping
```

### 5. Organize by Biome

Create separate JSON files for different biomes:
- `species_library_forest.json`
- `species_library_desert.json`
- `species_library_grassland.json`

Switch between them for different landscapes.

---

## Common Workflows

### Workflow 1: Density Fine-Tuning

**Goal:** Get the perfect grass density

1. Load from JSON (`base_density: 1.5`)
2. Regenerate - too sparse
3. Edit: `BaseDensity = 2.0`
4. Regenerate - still sparse
5. Edit: `DensityMultiplier = 1.5` (effective = 3.0)
6. Regenerate - too dense
7. Edit: `DensityMultiplier = 1.3` (effective = 2.6)
8. Regenerate - perfect!
9. Export to log
10. Update JSON with `base_density: 2.6`

**Result:** Saved ~10 minutes vs. editing JSON and reloading

---

### Workflow 2: Multi-Species Balancing

**Goal:** Balance tree species in mixed forest

1. Load 3 species from JSON
2. Oak trees dominate visually
3. Edit: Oak `BaseDensity = 0.05` → `0.03`
4. Edit: Pine `BaseDensity = 0.04` → `0.06`
5. Regenerate - better balance!
6. Export all species
7. Update JSON

**Result:** Quick visual balancing without switching tools

---

### Workflow 3: Scale Variation Testing

**Goal:** Find natural-looking scale range

1. Load from JSON (`scale: [0.8, 1.2]`)
2. Regenerate - trees too uniform
3. Edit: `ScaleRange = [0.7, 1.4]`
4. Regenerate - too much variation
5. Edit: `ScaleRange = [0.75, 1.35]`
6. Regenerate - looks natural!
7. Export

**Result:** Visual feedback beats guessing ranges

---

## Limitations

### Current Limitations

1. **Mesh names must match JSON:**
   - Export uses mesh asset names as species names
   - `SM_Oak_Tree` in UE → `"SM_Oak_Tree"` in JSON
   - Must match your species_library.json structure

2. **Manual merge required:**
   - Export doesn't preserve mesh_assets arrays
   - Must manually add mesh paths in JSON
   - `"mesh_assets": []` placeholder in export

3. **No per-layer export:**
   - Exports ALL species from ALL layers
   - Can't export just one layer
   - Must filter manually if needed

4. **DensityMultiplier confusion:**
   - `DensityMultiplier` is per-assignment in layer
   - Export shows current effective multiplier
   - Original JSON multiplier may differ

### Workarounds

**Issue:** Mesh names don't match species names

**Solution:** Rename meshes in UE to match JSON, or vice versa

**Issue:** Need to export only one species

**Solution:** Temporarily clear other layers before exporting

**Issue:** Lost mesh_assets after export

**Solution:** Keep original JSON, only replace parameters

---

## Troubleshooting

### Parameters Don't Change After Regenerate

**Check:**
1. Did you actually click "Regenerate Foliage"?
2. Is `bAutoReloadJSONOnRegenerate` checked?
   - If yes, JSON overwrites your changes!
   - Uncheck it to preserve manual edits
3. Are you editing the correct layer?

### Export Button Doesn't Appear

**Check:**
1. Component selected in outliner?
2. Details panel showing component properties?
3. UE project compiled with latest code?

### Exported JSON Has Wrong Values

**Check:**
1. Export happens AFTER regenerate
2. If you edited but didn't regenerate, old values exported
3. Always regenerate before exporting

### Can't Find Output Log

**Fix:**
1. Window > Developer Tools > Output Log
2. Filter by "Red Atlas" to find export section

---

## Summary

**Iteration Workflow:**
1. ✅ Load from JSON (one time)
2. ✅ Edit parameters in UE (fast iteration)
3. ✅ Regenerate to test (instant feedback)
4. ✅ Export when happy (preserve settings)
5. ✅ Update JSON (sync back to Python)

**Benefits:**
- ⚡ **Fast iteration** - No Python app switching
- 👁️ **Visual feedback** - See changes immediately
- 💾 **Easy export** - One button to JSON
- 🔄 **Roundtrip workflow** - JSON → UE → JSON

**Remember:** Uncheck `bAutoReloadJSONOnRegenerate` when iterating, or your changes will be overwritten!
