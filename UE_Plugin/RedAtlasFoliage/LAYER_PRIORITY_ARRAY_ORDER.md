# Layer Priority - Two-Level System

## Date: 2025-12-05

## Summary

Removed the `Priority` field from `URedAtlasMaskLayer` and implemented a **two-level priority system**:
1. **Texture Priority**: Layer textures grouped by `MaskTexture` pointer - later textures override earlier textures
2. **Subchannel Selection**: Within each texture, RGBA channels use probabilistic/weighted selection based on intensity

## Previous System (Removed)

Previously, layers had a `Priority` integer field:
- Higher priority values overrode lower priority values
- Layers were sorted by priority
- Required manual priority management

**Problem**: User expected array order to match priority (Flowers first, Trees second = Trees override Flowers), but the priority field caused the opposite behavior.

## New System (Two-Level Hierarchy)

### Level 1: Texture Priority (Array Order)

Layer textures are **automatically grouped** by their `MaskTexture` pointer:
- Layers sharing the same texture = **one texture group**
- **Earlier texture groups** (first occurrence in array) = **lower priority**
- **Later texture groups** (last occurrence in array) = **higher priority**
- **Last texture group wins** when multiple textures overlap

### Level 2: Subchannel Selection (Probabilistic)

Within each texture group, RGBA channels use **weighted random selection**:
- Each channel's intensity acts as a probability weight
- Higher intensity = higher probability of being chosen
- Channel intensity also acts as density multiplier (255 = 1.0x, 128 = 0.5x)

**Example Setup:**
```cpp
// Flowers texture (RGB channels for 3 species)
MaskLayers[0] = Flowers_R (Wildflowers)   // ChannelIndex = 0
MaskLayers[1] = Flowers_G (Roses)         // ChannelIndex = 1
MaskLayers[2] = Flowers_B (Tulips)        // ChannelIndex = 2

// Trees texture (RGB channels for 3 species)
MaskLayers[3] = Trees_R (Oak)             // ChannelIndex = 0
MaskLayers[4] = Trees_G (Pine)            // ChannelIndex = 1
MaskLayers[5] = Trees_B (Birch)           // ChannelIndex = 2
```

**Result:**
- **Between textures**: Trees suppress Flowers (Trees texture group has higher priority)
- **Within Flowers texture**: If R=255, G=128, B=64 → Wildflowers most likely, Roses medium, Tulips unlikely
- **Within Trees texture**: If R=128, G=255, B=64 → Pine most likely, Oak medium, Birch unlikely
- **Blurred zones**: Gradual intensity transitions create natural mixing of species within same texture

## Changes Made

### 1. RedAtlasMaskLayer.h
- **Removed**: `Priority` property (line 70-72)
- **Updated**: Class documentation to explain array order priority system

### 2. RedAtlasMaskLayer.cpp
- **Removed**: `Priority = 0;` from constructor

### 3. RedAtlasMaskProcessor.cpp - `GetWinningLayerWithIntensity()`
**Completely rewrote the winning layer selection algorithm to support two-level hierarchy:**

**Before (Single-Level Additive Probability):**
```cpp
// Collected ALL active layers (across all textures)
// Randomly selected winner based on intensity weights
// Problem: No texture-level priority distinction
```

**After (Two-Level System):**
```cpp
// 1. Group layers by MaskTexture pointer
TMap<UTexture2D*, TArray<int32>> TextureGroups;
TArray<UTexture2D*> TextureOrder; // Preserve array order

// 2. Iterate through texture groups in REVERSE (highest priority first)
for (int32 TexIdx = TextureOrder.Num() - 1; TexIdx >= 0; --TexIdx)
{
    UTexture2D* Texture = TextureOrder[TexIdx];

    // 3. Sample ALL subchannels (RGBA) within this texture group
    TArray<float> Intensities;
    float TotalIntensity = 0.0f;

    for (int32 LayerIndex : TextureGroups[Texture])
    {
        float Intensity = SampleMaskIntensity(..., Layer->ChannelIndex);
        if (Intensity > Threshold)
        {
            Intensities.Add(Intensity);
            TotalIntensity += Intensity;
        }
    }

    // 4. If any subchannels active, use weighted random selection
    if (TotalIntensity > 0)
    {
        float RandomValue = FMath::FRand() * TotalIntensity;
        // Return the subchannel that wins the lottery
        return ChosenSubchannel;
    }
}
```

### 4. RedAtlasFoliageComponent.cpp - `AddMaskLayer()`
- **Removed**: Priority sorting logic
- **Removed**: `NewLayer->Priority = Priority;` assignment
- **Added**: Comment explaining array order determines priority

### 5. RedAtlasManifestLoader.cpp
- **Removed**: `GlobalPriority` counter variable
- **Removed**: `Priority` parameter from `CreateMaskLayerFromManifest()`
- **Removed**: `NewLayer->Priority = Priority;` assignment
- **Updated**: Log message from "priority=%d" to "array_index=%d"
- **Added**: Comment explaining array order determines priority

### 6. RedAtlasManifestLoader.h
- **Updated**: Function signature - removed `int32 Priority` parameter

## User-Facing Changes

### In Unreal Editor

**Details Panel:**
- ❌ **Removed**: "Priority" field from mask layer properties
- The order of layers in the `MaskLayers` array now directly controls priority

**To Change Priority:**
1. Select the RedAtlasFoliageComponent
2. Find the `MaskLayers` array
3. Use the up/down arrows to reorder layers
4. **Last layer** in the list = **highest priority**

### Expected Behavior

**Setup:**
```
MaskLayers[0]: "Flowers" mask
MaskLayers[1]: "Trees" mask
```

**Result:**
- Where only Flowers mask is active → Spawn flowers
- Where only Trees mask is active → Spawn trees
- **Where both masks overlap → Spawn ONLY trees** (trees suppress flowers)

**Why?** Trees is at index 1 (last), so it has higher priority than Flowers at index 0.

## Migration Guide

### For Existing Projects

If you have existing components with the old Priority field:
1. The Priority field will be ignored
2. Array order now determines priority
3. **Reorder your MaskLayers array** to match desired priority:
   - Move low-priority layers (flowers, grass) to the **beginning** of array
   - Move high-priority layers (trees, rocks) to the **end** of array

### Example Migration

**Old Setup (with Priority field):**
```
MaskLayers[0]: Trees (Priority=100)
MaskLayers[1]: Flowers (Priority=50)
```

**New Setup (array order):**
```
MaskLayers[0]: Flowers  // Move low-priority to front
MaskLayers[1]: Trees    // Move high-priority to back
```

## Algorithm Details

### GetWinningLayerWithIntensity()

**Input:**
- Array of mask layers
- World position to sample

**Process:**

**Step 1: Group Layers by Texture**
```cpp
for each Layer in MaskLayers:
    if Layer shares MaskTexture with previous layers:
        Add to existing texture group
    else:
        Create new texture group
    Track order of first occurrence
```

**Step 2: Iterate Texture Groups (Reverse Order)**
```cpp
for each TextureGroup (from last to first):
    // Higher index = higher priority
```

**Step 3: Sample All Subchannels in Group**
```cpp
for each Layer in current TextureGroup:
    intensity = SampleMaskIntensity(..., Layer->ChannelIndex)
    if intensity > threshold:
        Add to active subchannels
        Accumulate total intensity
```

**Step 4: Probabilistic Selection**
```cpp
if ActiveSubchannels.Num() == 1:
    return that subchannel
else if ActiveSubchannels.Num() > 1:
    randomValue = FRand() * TotalIntensity
    for each subchannel:
        if randomValue <= accumulated_intensity:
            return this subchannel
```

**Key Points:**
- **Texture grouping**: Automatic based on MaskTexture pointer equality
- **Reverse iteration**: Ensures later textures have priority
- **Weighted random**: Higher channel intensity = higher spawn probability
- **Early exit**: Returns immediately when active texture group found
- **Deterministic randomness**: Caller must seed RNG for consistency

### Performance

- **Better than old system**: Single backward loop vs. collecting all layers + sorting
- **O(n) time complexity** where n = number of layers
- **Early exit optimization**: Stops at first active layer (often faster than O(n))

## Testing

### Manual Tests

1. **Two overlapping layers:**
   - MaskLayers[0] = Flowers
   - MaskLayers[1] = Trees
   - ✅ Verify: Trees spawn in overlap areas (not flowers)

2. **Reorder test:**
   - Swap order: [Trees, Flowers]
   - ✅ Verify: Flowers spawn in overlap areas (not trees)

3. **Three layers:**
   - [Grass, Flowers, Trees]
   - ✅ Verify: Trees > Flowers > Grass in overlap priority

4. **Disabled layer:**
   - Disable Trees layer
   - ✅ Verify: Flowers spawn in all overlap areas

### Edge Cases

- Empty MaskLayers array → No foliage spawned
- All layers disabled → No foliage spawned
- Single layer → Always wins (no priority comparison needed)
- Layers with zero intensity → Skipped, next layer checked

## Related Documentation

- `LAYER_PRIORITY_CRITICAL.md` - Original priority system explanation (now outdated)
- `BUGFIX_grid_pattern.md` - Mask sampling improvements
- `UE_PLUGIN_IMPLEMENTATION_SUMMARY.md` - Overall plugin architecture

## Backward Compatibility

### Breaking Changes

⚠️ **Breaking**: The Priority field has been removed. Existing projects using Priority values will need to reorder their MaskLayers arrays.

### Non-Breaking Changes

- Foliage spawning algorithm remains compatible
- Mask sampling unchanged
- Species assignment system unchanged
- JSON manifest loading works (ignores old priority if present)

## Future Improvements

Possible enhancements:
1. **Visual priority indicator** in editor UI showing layer order with arrows
2. **Quick reorder buttons** in details panel (move up/down)
3. **Priority validation** warnings if order seems incorrect
4. **Manifest export** to document layer order in JSON comments
