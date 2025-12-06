# UE Plugin: Mesh Assignment Warnings

## Overview

The UE plugin now provides comprehensive warnings when species have no meshes assigned in the data assets. This helps catch configuration errors early during development.

## Warning Locations

### 1. Mesh Map Data Asset (RedAtlasSpeciesMeshMap)

**When:** Cache is rebuilt (on load, property change, or validation)

**Where:** `RedAtlasSpeciesMeshMap::RebuildCache()` (RedAtlasSpeciesMeshMap.cpp:20-24)

**Warning Message:**
```
[Red Atlas Mesh Map] Species '<species_name>' has no mesh assigned in mesh map data asset
```

**Trigger:** A species entry exists in the mesh map but the `Mesh` field is null.

---

### 2. Species Data Asset (RedAtlasSpeciesData)

**When:** User clears the Mesh field in the editor

**Where:** `RedAtlasSpeciesData::PostEditChangeProperty()` (RedAtlasSpeciesData.cpp:60-66)

**Warning Message:**
```
[Red Atlas Species] Species '<species_name>' has no mesh assigned - foliage will not spawn!
```

**Trigger:** User modifies the `Mesh` property in the editor and sets it to null.

---

### 3. JSON Loader (CreateFoliageTypesFromJSON)

**When:** Creating foliage types from JSON species library

**Where:** `URedAtlasJSONLoader::CreateFoliageTypesFromJSON()` (RedAtlasJSONLoader.cpp:206)

**Warning Message:**
```
[Red Atlas JSON] Species '<species_name>' has no mesh in mesh map
```

**Trigger:** Species exists in JSON but has no corresponding mesh in the mesh map.

---

### 4. Foliage Component (RegenerateFoliage)

**When:** Regenerating foliage from mask layers

**Where:** `URedAtlasFoliageComponent::RegenerateFoliage()` (RedAtlasFoliageComponent.cpp:192-201)

**Warning Messages:**

**Partial failure:**
```
[Red Atlas] Layer '<layer_name>': X of Y species failed to resolve (missing mesh assignments?)
```

**Complete failure:**
```
[Red Atlas] Layer '<layer_name>': Failed to resolve ANY species (N assignments) - check mesh map data asset!
```

**Trigger:**
- Partial: Some species in a layer failed to resolve to meshes
- Complete: All species in a layer failed to resolve

---

## Validation Workflow

### Manual Validation

You can manually validate your mesh map at any time:

1. Open your `RedAtlasSpeciesMeshMap` data asset
2. Click the **"Validate Mesh Map"** button in the editor
3. Check the Output Log for validation results

**Validation checks:**
- Empty species names
- Missing mesh assignments
- Duplicate species names

**Example output:**
```
[Red Atlas Mesh Map] Validation found 3 issues:
  - [2] Species 'oak_tree' has no mesh assigned
  - [5] Species has empty name
  - Duplicate species name 'pine_tree' appears 2 times
```

### Automatic Validation

Warnings are automatically logged during:
- **Editor property changes** - When you modify mesh assignments
- **Foliage regeneration** - When generating foliage in PIE or editor
- **JSON loading** - When importing species from species_library.json

---

## Common Scenarios

### Scenario 1: Forgot to Assign Mesh

**Symptom:** No foliage spawns for a specific species

**Log Output:**
```
[Red Atlas Mesh Map] Species 'wildflower' has no mesh assigned in mesh map data asset
[Red Atlas] Layer 'Flowers_Wet Flowers': 1 of 1 species failed to resolve (missing mesh assignments?)
```

**Solution:**
1. Open your mesh map data asset
2. Find the 'wildflower' entry
3. Assign a static mesh to the `Mesh` field

---

### Scenario 2: Species Name Mismatch

**Symptom:** Species exists in JSON but isn't found in mesh map

**Log Output:**
```
[Red Atlas JSON] Species 'oak_tree_large' not found in JSON
[Red Atlas JSON] Species 'oak_tree_large' has no mesh in mesh map
```

**Solution:**
1. Check species name in `species_library.json` matches exactly (case-sensitive!)
2. Add an entry in the mesh map with the correct species name

---

### Scenario 3: Cleared Mesh Accidentally

**Symptom:** Warning appears when clearing mesh field in editor

**Log Output:**
```
[Red Atlas Species] Species 'pine_tree' has no mesh assigned - foliage will not spawn!
```

**Solution:**
- Immediately re-assign a mesh to the `Mesh` field
- Or undo the change (Ctrl+Z)

---

### Scenario 4: Complete Layer Failure

**Symptom:** Entire mask layer produces no foliage

**Log Output:**
```
[Red Atlas] Layer 'Trees_Deciduous': Failed to resolve ANY species (3 assignments) - check mesh map data asset!
```

**Solution:**
1. Check that `SpeciesMeshMap` is assigned in the component
2. Verify all 3 species have mesh assignments
3. Run "Validate Mesh Map" to find specific issues

---

## Best Practices

### 1. Validate Early
Always run "Validate Mesh Map" after:
- Creating a new mesh map
- Adding new species
- Importing from a new JSON file

### 2. Check Output Log
Monitor the Output Log during:
- Foliage regeneration
- PIE (Play In Editor) sessions
- JSON imports

### 3. Consistent Naming
Ensure species names match **exactly** between:
- Python `species_library.json` → `name` field
- UE Mesh Map → `SpeciesName` field
- Layer Species Assignments → `SpeciesName` field

**Case-sensitive!** `Oak_Tree` ≠ `oak_tree`

### 4. Mesh Assignment Checklist
Before regenerating foliage, verify:
- [ ] Mesh map data asset created
- [ ] All species have meshes assigned
- [ ] Species names match JSON exactly
- [ ] Component references mesh map
- [ ] JSON path is correct

---

## Code Changes Summary

### Files Modified

1. **RedAtlasSpeciesMeshMap.cpp**
   - Added warning in `RebuildCache()` for null meshes
   - Line 20-24

2. **RedAtlasSpeciesData.cpp**
   - Added warning in `PostEditChangeProperty()` when mesh cleared
   - Line 60-66

3. **RedAtlasFoliageComponent.cpp**
   - Enhanced warnings in `RegenerateFoliage()` for partial/complete failures
   - Line 192-201

4. **RedAtlasJSONLoader.cpp**
   - Existing warning for missing meshes (unchanged)
   - Line 206

---

## Example: Full Warning Flow

**Setup:**
- Species: `oak_tree`, `pine_tree`, `wildflower`
- JSON: All 3 species defined
- Mesh Map: Only `oak_tree` has mesh assigned

**Log Output:**
```
[Red Atlas] Loaded 3 species from JSON: C:/Projects/species_library.json

[Red Atlas Mesh Map] Species 'pine_tree' has no mesh assigned in mesh map data asset
[Red Atlas Mesh Map] Species 'wildflower' has no mesh assigned in mesh map data asset

[Red Atlas] Layer 'Mixed_Forest': Resolved 1 species from JSON
  - Species: oak_tree, BaseDensity=0.050, DensityMult=1.00, MinDist=500cm, Scale=[0.90-1.10]

[Red Atlas] Layer 'Mixed_Forest': 2 of 3 species failed to resolve (missing mesh assignments?)

[Red Atlas JSON] Species 'pine_tree' has no mesh in mesh map
[Red Atlas JSON] Species 'wildflower' has no mesh in mesh map
```

**Interpretation:**
- ✅ `oak_tree` resolved successfully
- ❌ `pine_tree` has no mesh assigned
- ❌ `wildflower` has no mesh assigned
- Result: Only oak trees will spawn

---

## Troubleshooting

### Warning Not Appearing

**Check:**
1. Output Log filter is set to "Log" or "All" (not "Errors Only")
2. LogTemp category is not filtered out
3. Rebuild the C++ project if warnings were recently added

### Too Many Warnings

If you see repeated warnings:
- Warnings are logged once per regeneration/validation
- Fix the underlying issue (assign meshes) to clear them

### False Positives

If you get warnings but meshes ARE assigned:
- Check species name spelling (case-sensitive!)
- Verify mesh map asset is saved
- Try clicking "Validate Mesh Map" to rebuild cache

---

## Summary

The UE plugin now provides **4 layers of validation** to catch missing mesh assignments:

1. **Data asset validation** - Manual "Validate Mesh Map" button
2. **Editor property changes** - Immediate warning when clearing mesh
3. **Cache rebuild** - Automatic check when mesh map loads
4. **Foliage generation** - Comprehensive warnings during regeneration

All warnings use the `[Red Atlas ...]` prefix for easy filtering in the Output Log.
