# Phase 4: Random Scatter Spawning System

## Date: 2025-12-06

## Overview

Complete redesign of the foliage spawning system from grid-based density sampling to random scatter with minimum distance constraints. This approach provides more natural-looking distribution and eliminates visible grid patterns.

---

## Design Goals

1. **Natural Distribution**: Random scatter eliminates grid artifacts
2. **Minimum Distance Control**: Density controlled purely by minimum distance between instances
3. **Probabilistic Layer Selection**: Mask intensity drives layer probability at each test point
4. **Performance**: Configurable test count with spatial acceleration for distance checks
5. **Simplicity**: Remove density parameters - only min-distance matters

---

## High-Level Algorithm

```
For each grid cell (used only for spatial partitioning):
    For i = 1 to TestsPerCell (configurable, default 1000):
        1. Generate random point within cell bounds
        2. Sample all layer texture masks at point
        3. Filter layers: keep only if intensity > threshold
        4. Probabilistic selection: pick winning layer based on intensities
        5. Probabilistic subchannel: pick RGB species based on channel intensities
        6. Min-distance check: test against all instances of SAME species
        7. If passes: spawn instance of selected species
```

---

## Architecture Changes

### 1. New Component Properties

**URedAtlasFoliageComponent.h:**
```cpp
/** Number of random spawn attempts per grid cell (default: 1000) */
UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage|Random Scatter",
    meta = (ClampMin = "10", ClampMax = "10000", UIMin = "10", UIMax = "10000"))
int32 TestsPerCell = 1000;

/** Grid cell size for spatial partitioning (cm) - smaller = better distance checks, slower */
UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Foliage|Random Scatter",
    meta = (ClampMin = "100", ClampMax = "10000"))
float GridCellSize = 1000.0f;  // 10m cells (reduced from 100m for better spatial queries)
```

**Removed/Deprecated:**
- `BaseDensity` - No longer used
- `DensityStdDev` - No longer used
- `DensityMultiplier` - No longer used

**Retained:**
- `MinimumDistance` - **Primary density control mechanism**
- `IntensityThreshold` - Layer activation threshold
- Mask textures and channel indices

---

### 2. Spatial Acceleration Structure

**New Class: `FRedAtlasSpatialGrid`**

Purpose: Fast O(1) lookups for minimum distance checks

```cpp
// RedAtlasSpatialGrid.h
class FRedAtlasSpatialGrid
{
public:
    FRedAtlasSpatialGrid(FVector2D InWorldOrigin, FVector2D InWorldSize, float InCellSize);

    /** Add instance to spatial grid */
    void AddInstance(const FVector& WorldPosition, UStaticMesh* Mesh, int32 InstanceIndex);

    /** Check if point violates minimum distance to any instance of same mesh */
    bool CheckMinimumDistance(const FVector& TestPoint, UStaticMesh* Mesh, float MinDistance) const;

    /** Clear all instances */
    void Clear();

private:
    struct FGridCell
    {
        // Map: Mesh -> Array of (Position, InstanceIndex)
        TMap<UStaticMesh*, TArray<TPair<FVector, int32>>> Instances;
    };

    TMap<FIntPoint, FGridCell> Cells;
    FVector2D WorldOrigin;
    FVector2D WorldSize;
    float CellSize;

    FIntPoint WorldToCell(const FVector& WorldPos) const;
    TArray<FIntPoint> GetNeighborCells(FIntPoint CenterCell, float SearchRadius) const;
};
```

**Why Spatial Grid?**
- O(1) insertion and query for distance checks
- Only checks instances in nearby cells (9-cell neighborhood for typical distances)
- Scales well to millions of instances
- Memory efficient (only stores positions + indices)

---

### 3. Spawning Algorithm Pseudocode

```cpp
void URedAtlasFoliageSpawner::GenerateFoliage_RandomScatter()
{
    // 1. Initialize spatial grid
    FRedAtlasSpatialGrid SpatialGrid(WorldOrigin, WorldSize, GridCellSize);

    // 2. Calculate grid dimensions
    int32 GridWidth = FMath::CeilToInt(WorldSize.X / GridCellSize);
    int32 GridHeight = FMath::CeilToInt(WorldSize.Y / GridCellSize);

    // 3. Iterate grid cells (for spatial organization only)
    for (int32 Y = 0; Y < GridHeight; ++Y)
    {
        for (int32 X = 0; X < GridWidth; ++X)
        {
            FVector2D CellMin = WorldOrigin + FVector2D(X * GridCellSize, Y * GridCellSize);
            FVector2D CellMax = CellMin + FVector2D(GridCellSize, GridCellSize);

            // 4. Random scatter within cell
            for (int32 TestIdx = 0; TestIdx < TestsPerCell; ++TestIdx)
            {
                // 4a. Generate random point in cell
                FVector2D RandomXY = FVector2D(
                    FMath::FRandRange(CellMin.X, CellMax.X),
                    FMath::FRandRange(CellMin.Y, CellMax.Y)
                );

                // 4b. Trace to landscape
                FVector SpawnLocation;
                if (!TraceLandscape(RandomXY, SpawnLocation))
                    continue;

                // 4c. Sample all layer masks
                TArray<URedAtlasMaskLayer*> ActiveLayers;
                TArray<float> Intensities;
                float TotalIntensity = 0.0f;

                for (URedAtlasMaskLayer* Layer : MaskLayers)
                {
                    float Intensity = SampleMaskIntensity(Layer->MaskTexture, RandomXY, ...);
                    if (Intensity > Layer->IntensityThreshold)
                    {
                        ActiveLayers.Add(Layer);
                        Intensities.Add(Intensity);
                        TotalIntensity += Intensity;
                    }
                }

                if (TotalIntensity <= 0.0f)
                    continue;  // No active layers

                // 4d. Probabilistic layer selection (weighted random)
                URedAtlasMaskLayer* WinningLayer = nullptr;
                float RandomValue = FMath::FRand() * TotalIntensity;
                float AccumulatedIntensity = 0.0f;

                for (int32 i = 0; i < ActiveLayers.Num(); ++i)
                {
                    AccumulatedIntensity += Intensities[i];
                    if (RandomValue <= AccumulatedIntensity)
                    {
                        WinningLayer = ActiveLayers[i];
                        break;
                    }
                }

                if (!WinningLayer)
                    continue;

                // 4e. Sample RGB subchannels for species selection
                FLinearColor ChannelIntensities = SampleMaskRGBA(WinningLayer->MaskTexture, RandomXY, ...);

                // 4f. Probabilistic species selection from subchannels
                TArray<FRedAtlasSpeciesAssignment*> ActiveSpecies;
                TArray<float> SpeciesIntensities;
                float TotalSpeciesIntensity = 0.0f;

                for (FRedAtlasSpeciesAssignment& Assignment : WinningLayer->SpeciesAssignments)
                {
                    float ChannelValue = GetChannelValue(ChannelIntensities, Assignment.ChannelIndex);
                    if (ChannelValue > 0.0f)
                    {
                        ActiveSpecies.Add(&Assignment);
                        SpeciesIntensities.Add(ChannelValue);
                        TotalSpeciesIntensity += ChannelValue;
                    }
                }

                if (TotalSpeciesIntensity <= 0.0f)
                    continue;

                FRedAtlasSpeciesAssignment* WinningSpecies = nullptr;
                RandomValue = FMath::FRand() * TotalSpeciesIntensity;
                AccumulatedIntensity = 0.0f;

                for (int32 i = 0; i < ActiveSpecies.Num(); ++i)
                {
                    AccumulatedIntensity += SpeciesIntensities[i];
                    if (RandomValue <= AccumulatedIntensity)
                    {
                        WinningSpecies = ActiveSpecies[i];
                        break;
                    }
                }

                if (!WinningSpecies || !WinningSpecies->SpeciesData)
                    continue;

                // 4g. Min-distance check (only against same species)
                UStaticMesh* Mesh = WinningSpecies->SpeciesData->Mesh;
                float MinDistance = WinningSpecies->SpeciesData->MinimumDistance;

                if (!SpatialGrid.CheckMinimumDistance(SpawnLocation, Mesh, MinDistance))
                    continue;  // Too close to existing instance

                // 4h. Spawn instance
                FTransform InstanceTransform = CalculateInstanceTransform(
                    SpawnLocation,
                    WinningSpecies->SpeciesData
                );

                UHierarchicalInstancedStaticMeshComponent* HISM = GetOrCreateHISM(Mesh);
                int32 InstanceIndex = HISM->AddInstance(InstanceTransform);

                // 4i. Add to spatial grid for future distance checks
                SpatialGrid.AddInstance(SpawnLocation, Mesh, InstanceIndex);
            }
        }
    }
}
```

---

## Implementation Plan

### **Step 1: Create Spatial Grid Class**
**Files:**
- `UE_Plugin/RedAtlasFoliage/Source/RedAtlasFoliage/Public/RedAtlasSpatialGrid.h` (new)
- `UE_Plugin/RedAtlasFoliage/Source/RedAtlasFoliage/Private/RedAtlasSpatialGrid.cpp` (new)

**Tasks:**
- Implement `FRedAtlasSpatialGrid` class
- `AddInstance()` - Add instance to grid
- `CheckMinimumDistance()` - Query 9-cell neighborhood for conflicts
- `WorldToCell()` - Convert world position to grid cell
- `GetNeighborCells()` - Get cells within search radius
- Unit tests for distance checks

---

### **Step 2: Update Component Properties**
**Files:**
- `UE_Plugin/RedAtlasFoliage/Source/RedAtlasFoliage/Public/RedAtlasFoliageComponent.h`

**Tasks:**
- Add `TestsPerCell` property (default: 1000, range: 10-10000)
- Change `GridCellSize` default from 10000cm to 1000cm (10m → 1m for better spatial queries)
- Add tooltip documentation explaining random scatter system
- Mark old density properties as deprecated (add `DeprecatedProperty` meta tag)

---

### **Step 3: Refactor Mask Sampling**
**Files:**
- `UE_Plugin/RedAtlasFoliage/Source/RedAtlasFoliage/Private/RedAtlasMaskProcessor.cpp`

**Tasks:**
- Extract `SampleMaskRGBA()` - Sample all 4 channels at once
- Extract `GetChannelValue()` - Get R/G/B/A value from FLinearColor
- Optimize texture sampling (cache platform data, reduce redundant lookups)

---

### **Step 4: Implement Random Scatter Algorithm**
**Files:**
- `UE_Plugin/RedAtlasFoliage/Source/RedAtlasFoliage/Private/RedAtlasFoliageSpawner.cpp`

**Tasks:**
- Create new `GenerateFoliage()` method (replaces old grid-based version)
- Implement grid cell iteration (spatial partitioning only)
- Implement random point generation within cells
- Implement probabilistic layer selection (intensity-weighted)
- Implement probabilistic species selection (RGB channel-weighted)
- Implement min-distance checks using `FRedAtlasSpatialGrid`
- Integrate with existing `CalculateInstanceTransform()` logic

---

### **Step 5: Update Manifest Loader**
**Files:**
- `UE_Plugin/RedAtlasFoliage/Source/RedAtlasFoliage/Private/RedAtlasManifestLoader.cpp`

**Tasks:**
- Skip loading deprecated density properties from JSON
- Log warnings if density properties found in manifest
- Update documentation strings

---

### **Step 6: Update Documentation**
**Files:**
- `UE_Plugin/RedAtlasFoliage/README.md`
- `docs/ue_plugin/UE_PLUGIN_IMPLEMENTATION_SUMMARY.md`
- `docs/ue_plugin/UE_QUICK_ITERATION_GUIDE.md`
- New: `docs/phase4/PHASE4_MIGRATION_GUIDE.md`

**Tasks:**
- Document new random scatter system
- Document performance characteristics (tests per cell vs generation time)
- Document min-distance tuning guidelines
- Create migration guide for users transitioning from density-based system
- Add example configurations (sparse trees, dense grass, etc.)

---

### **Step 7: Performance Optimization**
**Tasks:**
- Profile `CheckMinimumDistance()` - ensure O(1) average case
- Add progress feedback for large landscapes (log every 10% completion)
- Consider multithreading grid cells (parallel_for on cell iteration)
- Benchmark: 1000 tests/cell × 10000 cells = 10M tests (target: <30 seconds)

---

### **Step 8: Testing & Validation**
**Test Cases:**
1. **Min-Distance Enforcement**: Verify no instances closer than MinimumDistance
2. **Probabilistic Distribution**: Higher mask intensity → more instances
3. **Layer Priority**: Overlapping layers respect intensity weighting
4. **Subchannel Selection**: RGB channels correctly map to species
5. **Edge Cases**: Empty masks, single-pixel masks, threshold edge cases
6. **Performance**: 10km² landscape with 1000 tests/cell completes in <60s
7. **Visual Quality**: No visible grid patterns, natural clustering

---

## Performance Estimates

### Baseline Configuration
- Landscape: 5km × 5km (500,000 cm²)
- Grid Cell Size: 1000cm (10m)
- Tests Per Cell: 1000
- Total Cells: (5000/10)² = 250,000 cells
- Total Tests: 250,000 × 1000 = 250 million tests

### Operations Per Test
1. Random point generation: ~5 ops
2. Landscape trace: ~100 ops (line trace)
3. Mask sampling (4 layers × 4 channels): ~50 ops
4. Probabilistic selection: ~20 ops
5. Min-distance check: ~50 ops (spatial grid lookup)
6. Instance spawn: ~100 ops

**Total: ~325 ops per test**

### Expected Performance
- 250M tests × 325 ops = 81B operations
- Modern CPU: ~3 GHz = 3B ops/sec
- Single-threaded: ~27 seconds
- **With multithreading (8 cores): ~3-5 seconds**

### Tuning Recommendations
- **Sparse trees (MinDistance=500cm)**: 100-200 tests/cell
- **Medium vegetation (MinDistance=200cm)**: 500-1000 tests/cell
- **Dense grass (MinDistance=50cm)**: 2000-5000 tests/cell
- **Very dense ground cover (MinDistance=10cm)**: 5000-10000 tests/cell

---

## Migration Guide

### Breaking Changes
1. **Density properties removed**: `BaseDensity`, `DensityStdDev`, `DensityMultiplier` no longer used
2. **Control mechanism changed**: Density now controlled purely by `MinimumDistance`
3. **Mask intensity role changed**: Now acts as probability weight, not density multiplier

### Migration Steps
1. **Estimate current density**: Count instances in old system
2. **Calculate MinimumDistance**: `MinDistance ≈ sqrt(CellArea / InstanceCount)`
3. **Tune TestsPerCell**: Start with 1000, increase if density too low
4. **Verify results**: Regenerate and compare instance counts

### Example Conversion
**Old System:**
- BaseDensity = 5.0 instances/m²
- Cell size = 100cm² = 1m²
- Expected instances: 5 per cell

**New System:**
- MinimumDistance = sqrt(1m² / 5) ≈ 45cm
- TestsPerCell = 1000
- Expected instances: ~5 per cell (statistically)

---

## Risk Assessment

### High Risk
- **Performance regression**: 10M+ tests could be slow on large landscapes
  - **Mitigation**: Multithreading, spatial grid optimization, configurable tests/cell

### Medium Risk
- **Different visual results**: Random scatter will look different from grid-based
  - **Mitigation**: Provide migration guide with tuning recommendations

- **Memory usage spike**: Spatial grid stores all instance positions
  - **Mitigation**: Use FVector2D instead of FVector (12 bytes → 8 bytes), clear grid after generation

### Low Risk
- **Min-distance bugs**: Edge cases in distance checks
  - **Mitigation**: Comprehensive unit tests, visual debugging tools

---

## Success Criteria

1. ✅ No visible grid patterns in spawned foliage
2. ✅ Min-distance constraints enforced (no instances closer than MinimumDistance)
3. ✅ Probabilistic layer selection works correctly (higher intensity = more instances)
4. ✅ Performance: 5km² landscape generates in <10 seconds (multithreaded)
5. ✅ Memory: Spatial grid uses <100MB for 1M instances
6. ✅ Configurable: TestsPerCell adjustable from Blueprint
7. ✅ Documentation: Complete migration guide and tuning recommendations

---

## Next Steps

1. Review and approve this plan
2. Create Phase 4 branch in git
3. Implement Step 1 (Spatial Grid) and validate performance
4. Iterate through Steps 2-8
5. Benchmark and optimize
6. Create before/after comparison screenshots
7. Merge to master

---

## Questions for Review

1. Is 1000cm (10m) grid cell size appropriate for spatial partitioning?
2. Should we add a "max instances per cell" cap as a safety net?
3. Should TestsPerCell auto-scale based on MinimumDistance?
4. Should we add visual debugging (draw failed tests, min-distance circles, etc.)?
5. Should we support async generation (spawn over multiple frames)?

---

## Related Documents

- `docs/features/DENSITY_LIMIT_INCREASE.md` - Old density system (now deprecated)
- `docs/ue_plugin/UE_PLUGIN_IMPLEMENTATION_SUMMARY.md` - Current implementation
- `UE_Plugin/RedAtlasFoliage/LAYER_PRIORITY_ARRAY_ORDER.md` - Layer priority system
