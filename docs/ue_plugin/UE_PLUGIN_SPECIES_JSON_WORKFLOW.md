# Red Atlas Species Library - Live JSON Workflow

## Overview

This document describes the **live JSON workflow** for species integration between Red Atlas Python app and Unreal Engine 5.5.

**Key Concept**: Red Atlas `species_library.json` is the **single source of truth** for all spawning parameters. UE reads this JSON file dynamically every time you click "Regenerate Foliage".

## Workflow Architecture

### 1. Red Atlas (Python App) - Parameter Authority

**File**: `~/.config/red_atlas/species_library.json` (or custom path)

Contains all spawning parameters:
- `base_density`: Instances per 100m²
- `density_std_dev`: Gaussian variation
- `minimum_distance`: Poisson disk spacing (cm)
- `scale_min`, `scale_max`: Random scale range
- `rotation_min`, `rotation_max`: Random rotation range
- `surface_alignment`: Terrain alignment (0-1)
- `cast_shadows`: Shadow casting
- `cull_distance`: LOD distance

**Example species_library.json**:
```json
{
  "species": [
    {
      "name": "oak_tree",
      "display_name": "Oak Tree",
      "description": "Large deciduous tree",
      "mesh_assets": ["/Game/Foliage/Trees/Oak_01"],
      "base_density": 0.5,
      "density_std_dev": 0.1,
      "minimum_distance": 300.0,
      "scale_min": 0.8,
      "scale_max": 1.2,
      "rotation_min": 0.0,
      "rotation_max": 360.0,
      "surface_alignment": 0.1,
      "cast_shadows": true,
      "cull_distance": 10000.0
    },
    {
      "name": "pine_tree",
      "display_name": "Pine Tree",
      "description": "Coniferous evergreen",
      "mesh_assets": ["/Game/Foliage/Trees/Pine_01"],
      "base_density": 0.7,
      "density_std_dev": 0.15,
      "minimum_distance": 250.0,
      "scale_min": 0.9,
      "scale_max": 1.3,
      "rotation_min": 0.0,
      "rotation_max": 360.0,
      "surface_alignment": 0.05,
      "cast_shadows": true,
      "cull_distance": 12000.0
    },
    {
      "name": "grass_tall",
      "display_name": "Tall Grass",
      "description": "Dense ground cover",
      "mesh_assets": ["/Game/Foliage/Grass/TallGrass_01"],
      "base_density": 1.5,
      "density_std_dev": 0.2,
      "minimum_distance": 50.0,
      "scale_min": 0.7,
      "scale_max": 1.0,
      "rotation_min": 0.0,
      "rotation_max": 360.0,
      "surface_alignment": 0.3,
      "cast_shadows": false,
      "cull_distance": 5000.0
    }
  ]
}
```

### 2. Unreal Engine - Mesh Mapping Only

**File**: Create `DA_SpeciesMeshMap` data asset (one-time setup)

This asset contains ONLY the mapping from species names to UE static meshes.
All other parameters come from JSON.

**Steps**:
1. Content Browser → Right-click → Miscellaneous → Data Asset
2. Choose `RedAtlasSpeciesMeshMap` class
3. Name it `DA_SpeciesMeshMap`
4. Open and configure:

```
Mesh Mappings:
  [0]:
    Species Name: "oak_tree"
    Mesh: SM_Oak_Tree
  [1]:
    Species Name: "pine_tree"
    Mesh: SM_Pine_Tree
  [2]:
    Species Name: "grass_tall"
    Mesh: SM_TallGrass
```

**That's it!** No density, scale, rotation, or other parameters in UE.

### 3. RedAtlasFoliageComponent Configuration

Configure the component to use live JSON:

```
Red Atlas Foliage Component:
  Species Configuration:
    Species Mesh Map: DA_SpeciesMeshMap (asset reference)
    Species Library JSON Path: "C:/Users/YourName/.config/red_atlas/species_library.json"
    Auto-Reload JSON on Regenerate: ✓ (default true)
```

## Complete Workflow

### Initial Setup (One-Time)

1. **Python App**: Create species in Species Library
   - Go to Species tab → Add/Edit species
   - Configure all parameters (density, scale, rotation, etc.)
   - Click Save → Updates `species_library.json`

2. **Unreal Engine**: Map species to meshes
   - Create `DA_SpeciesMeshMap` data asset
   - Add entry for each species: name → static mesh
   - Save asset

3. **UE Component**: Configure foliage component
   - Add RedAtlasFoliageComponent to actor
   - Set Species Mesh Map = DA_SpeciesMeshMap
   - Set Species Library JSON Path to your JSON file

### Iterative Workflow

**Iteration Loop** (as many times as needed):

1. **UE**: Generate foliage → Click "Regenerate Foliage"
   - Component reads JSON file
   - Loads latest parameters for each species
   - Spawns foliage with current settings

2. **Observe**: Check foliage density, scale, spacing, etc.

3. **Python App**: Adjust parameters
   - Change density too low? Increase `base_density`
   - Trees too close? Increase `minimum_distance`
   - Need more size variation? Widen `scale_min`/`scale_max`
   - Click Save → JSON file updated

4. **UE**: Regenerate → Click "Regenerate Foliage" again
   - Instantly uses new parameters from JSON
   - No need to close editor or modify assets

5. **Repeat** until satisfied

## Advantages

### 1. Single Source of Truth
- Red Atlas JSON is authoritative
- No parameter duplication between systems
- No sync issues

### 2. Fast Iteration
- Edit parameters in Python app
- Click Save
- Click Regenerate in UE
- See results immediately

### 3. No UE Asset Editing
- Mesh map is set once and rarely changes
- All tuning happens in Python app
- No need to modify data assets repeatedly

### 4. Version Control Friendly
- JSON file tracks all parameter changes
- Easy to commit and share
- Team members get latest parameters automatically

### 5. Batch Updates
- Change parameters for multiple species at once
- All changes apply on next regenerate
- No need to update multiple UE assets

## Technical Implementation

### JSON Loading (C++)

The component loads JSON on every regenerate:

```cpp
void URedAtlasFoliageComponent::RegenerateFoliage()
{
    // Load JSON file
    TSharedPtr<FJsonObject> JsonRoot;
    if (!LoadSpeciesLibraryJSON(SpeciesLibraryJSONPath, JsonRoot))
    {
        UE_LOG(LogTemp, Error, TEXT("Failed to load species library JSON"));
        return;
    }

    // Parse species array
    TArray<TSharedPtr<FJsonValue>> SpeciesArray = JsonRoot->GetArrayField(TEXT("species"));

    for (const TSharedPtr<FJsonValue>& SpeciesValue : SpeciesArray)
    {
        TSharedPtr<FJsonObject> SpeciesJson = SpeciesValue->AsObject();

        // Extract parameters
        FString SpeciesName = SpeciesJson->GetStringField(TEXT("name"));
        float BaseDensity = SpeciesJson->GetNumberField(TEXT("base_density"));
        float MinimumDistance = SpeciesJson->GetNumberField(TEXT("minimum_distance"));
        // ... etc

        // Get mesh from mapping
        UStaticMesh* Mesh = SpeciesMeshMap->FindMeshForSpecies(SpeciesName);

        // Create foliage type with JSON parameters + mesh
        FRedAtlasFoliageType FoliageType;
        FoliageType.Mesh = Mesh;
        FoliageType.BaseDensity = BaseDensity;
        FoliageType.MinimumDistance = MinimumDistance;
        // ... apply all JSON parameters ...
    }
}
```

### Mesh Resolution

Meshes are resolved from the mesh map:

```cpp
UStaticMesh* URedAtlasSpeciesMeshMap::FindMeshForSpecies(const FString& SpeciesName) const
{
    for (const FSpeciesMeshMapping& Mapping : MeshMappings)
    {
        if (Mapping.SpeciesName == SpeciesName)
        {
            return Mapping.Mesh;
        }
    }
    return nullptr;
}
```

### Error Handling

If species not found in mesh map:
```
[Red Atlas] Warning: Species 'oak_tree' not found in mesh map, skipping
```

If JSON file not found:
```
[Red Atlas] Error: Species library JSON not found at: C:/path/to/file.json
```

## Project Recommendations

### Recommended Paths

**Option A: User Config (Default)**
- JSON: `~/.config/red_atlas/species_library.json`
- Shared across all Red Atlas projects
- Easy to version control separately

**Option B: Project-Specific**
- JSON: `C:/MyProjects/ForestGame/RedAtlas/species_library.json`
- Committed with project
- Each project has independent species library

### File Watching (Future Enhancement)

Future versions could watch JSON file for changes:
- Automatically reload when file modified
- No need to click Regenerate manually
- Real-time preview of parameter changes

### Export Integration

When exporting masks from Python app:
- Export masks + species assignment JSON
- Species assignment JSON references species by name
- UE component reads both JSONs:
  - `species_library.json` for parameters
  - `layer_species_assignments.json` for which species go where

## Comparison: Data Assets vs. Live JSON

### ❌ Data Assets Approach (What We're NOT Doing)

```
UE Species Asset (DA_OakTree):
  Mesh: SM_Oak_Tree
  Base Density: 0.5
  Minimum Distance: 300
  Scale Range: (0.8, 1.2)
  ...
```

**Problems**:
- Must edit UE assets to change parameters
- Requires closing/reopening assets
- Slow iteration
- Two sources of truth (JSON + UE assets)

### ✅ Live JSON Approach (What We're Doing)

```
UE Mesh Map (DA_SpeciesMeshMap):
  "oak_tree" → SM_Oak_Tree

JSON (species_library.json):
  { "name": "oak_tree", "base_density": 0.5, ... }
```

**Benefits**:
- One source of truth (JSON)
- Fast iteration (edit JSON, click button)
- No UE asset editing after initial setup
- Easy version control

## Summary

1. **Create species in Python app** with all parameters
2. **Map species names to UE meshes** in mesh map asset (one-time)
3. **Point component to JSON file**
4. **Iterate**: Edit parameters in Python → Save → Regenerate in UE
5. **Done!** No manual parameter synchronization needed

The JSON is loaded fresh every time you regenerate foliage, ensuring UE always uses your latest parameters from Red Atlas.
