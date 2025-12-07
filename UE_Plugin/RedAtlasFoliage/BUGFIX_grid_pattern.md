# Bug Fix: Grid Pattern and Low Density Issues

## Date: 2025-12-05

## Issues Fixed

### 1. Low Density Values Not Working (BaseDensity < 0.5)

**Problem:**
- Setting `BaseDensity = 0.3` resulted in **zero instances** spawning
- Only values ≥ 0.5 would spawn any foliage
- This was because `FMath::RoundToInt(0.3)` rounds to 0

**Root Cause:**
- Line 527 in `RedAtlasFoliageSpawner.cpp` used `RoundToInt()` on fractional instance counts
- Example: 0.3 instances per cell → rounded to 0 → nothing spawns

**Solution:**
Implemented **probabilistic rounding** for fractional instance counts:
```cpp
float ExactInstanceCount = (SampledDensity * CellArea) / 10000.0f;

// Use probabilistic rounding for fractional instances
// For example, 0.3 instances = 30% chance of spawning 1 instance
int32 BaseCount = FMath::FloorToInt(ExactInstanceCount);
float Fractional = ExactInstanceCount - BaseCount;

int32 InstanceCount = BaseCount;
if (Fractional > 0.0f && RandomStream.FRand() < Fractional)
{
    InstanceCount++;
}
```

**Benefits:**
- `BaseDensity = 0.3`: Each cell has 30% chance of 1 tree
- `BaseDensity = 0.1`: Each cell has 10% chance of 1 tree
- `BaseDensity = 1.7`: Each cell gets 1 tree + 70% chance of 2nd tree
- Statistically correct over large landscapes

### 2. Visible Row/Grid Pattern in Foliage Placement

**Problem:**
- Foliage appeared to be planted in visible rows/grid pattern
- Pattern was especially visible with trees and low densities
- Made procedural placement look artificial

**Root Cause:**
- Mask intensity was sampled at the **exact center** of each grid cell
- This created a regular grid of decisions (spawn/no spawn)
- Even though instance positions were random within cells, the cell-level decision pattern was visible

**Solution:**
Added **random jitter** to mask sample position:
```cpp
// Add random jitter to cell center for mask sampling to break up grid patterns
// Jitter range: ±25% of cell size from center (keeps it within the cell)
float JitterRange = GridCellSize * 0.25f;
FVector2D MaskSamplePos = CellCenter + FVector2D(
    RandomStream.FRandRange(-JitterRange, JitterRange),
    RandomStream.FRandRange(-JitterRange, JitterRange)
);

// Sample mask at jittered position instead of cell center
URedAtlasMaskLayer* WinningLayer = MaskProcessor->GetWinningLayerWithIntensity(
    Layers,
    MaskSamplePos,  // ← jittered position
    WorldOrigin,
    WorldSize,
    MaskIntensity
);
```

**Benefits:**
- Each cell samples the mask at a slightly different position within the cell
- Breaks up the rigid grid pattern of spawn/no-spawn decisions
- Still deterministic (uses cell-specific seed)
- Jitter stays within cell bounds (±25% from center)
- Applied to both regular generation and chunk-based streaming generation

## Files Modified

- `UE_Plugin/RedAtlasFoliage/Source/RedAtlasFoliage/Private/RedAtlasFoliageSpawner.cpp`
  - `CalculateInstanceCount()`: Probabilistic rounding for fractional densities
  - `GenerateFoliage()`: Jittered mask sampling position
  - `GenerateFoliageForChunk()`: Jittered mask sampling position (streaming)

## Testing

After rebuilding the plugin in Unreal Editor:

1. **Low Density Test:**
   - Set `BaseDensity = 0.1` (should spawn ~1 tree per 10 cells)
   - Set `BaseDensity = 0.3` (should spawn ~3 trees per 10 cells)
   - Verify instances spawn with correct statistical distribution

2. **Grid Pattern Test:**
   - Generate foliage with trees at medium density
   - View from overhead camera
   - Verify no visible row/grid pattern
   - Should appear naturally random

## Notes

- Both fixes maintain deterministic behavior (same seed = same result)
- Jitter range of ±25% cell size is conservative; can be increased if needed
- Probabilistic rounding is statistically correct for large landscapes
- Fixes apply to both streaming and non-streaming modes
