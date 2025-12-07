# CRITICAL: Layer Priority and Spawning Hierarchy

## ⚠️ Layer Order Matters for UE Spawning! ⚠️

When creating intensity layers in Red Atlas, **the order you create them determines the spawning hierarchy in Unreal Engine**.

### The Rule: Higher Priority = Superior Spawning

```
HIGHER PRIORITY LAYERS SUPPRESS LOWER PRIORITY LAYERS
```

If a tree is going to spawn at a location, it will **suppress/prevent** flowers from spawning there.

## Example: Flowers vs Trees

### ❌ WRONG ORDER (Flowers will be invisible)

```
Layer 1: "Trees"         (priority = 0)  ← Created FIRST
Layer 2: "Flowers"       (priority = 1)  ← Created SECOND
```

**Result**: Flowers suppress trees! Trees won't spawn where flowers exist. **This is backwards!**

### ✅ CORRECT ORDER (Trees suppress flowers)

```
Layer 1: "Flowers"       (priority = 0)  ← Created FIRST
Layer 2: "Trees"         (priority = 1)  ← Created SECOND
```

**Result**: Trees suppress flowers! Where trees spawn, flowers are removed. **This is correct!**

## Why This Matters

The UE plugin uses **cookie-cutter compositing**:

1. Python exports layers sorted by priority (low to high)
2. UE processes layers in order
3. **Higher priority layers "cut out" areas from lower priority layers**
4. This creates natural-looking suppression (no overlap)

### Visual Example

Imagine a forest path:

```
Priority 0 (Flowers):     ████████████████████  (everywhere)
Priority 1 (Trees):         ████  ████  ████    (only in forest areas)
Priority 2 (Rocks):              █              (scattered)

Final Result:
  Flowers: ████  ████  █████  ████  ████  ████  (gaps where trees/rocks are)
  Trees:      ████  ████  ████                  (suppress flowers)
  Rocks:                 █                      (suppress trees AND flowers)
```

## Best Practices

### Typical Priority Hierarchy (Low → High)

```
Priority 0:  Ground Cover (grass, flowers, small plants)
Priority 1:  Bushes / Shrubs
Priority 2:  Small Trees
Priority 3:  Large Trees
Priority 4:  Rocks / Special Features
```

### Workflow Tips

1. **Create layers from bottom to top**:
   - Start with ground cover (grass, flowers)
   - Then add mid-level vegetation (bushes)
   - Finally add dominant features (trees, rocks)

2. **Think about ecological hierarchy**:
   - What would naturally suppress what?
   - Trees suppress grass (shade)
   - Rocks suppress everything (physical space)
   - Paths suppress everything (cleared area)

3. **Use descriptive names with priority hints**:
   - "0_Groundcover_Flowers"
   - "1_Midlayer_Bushes"
   - "2_Canopy_Trees"
   - "3_Special_Rocks"

## UE Plugin Behavior

The UE plugin (`RedAtlasFoliage`) implements this via **mask binarization and masking**:

```cpp
// From UE_Plugin/RedAtlasFoliage/.../RedAtlasFoliageSpawner.cpp
// 1. Each mask is binarized (>0 = 1, else 0)
// 2. Higher-priority masks "cut out" areas from lower-priority masks
// 3. Each mask is then blurred for soft transitions
```

### Example Processing

```python
# Python export (sorted by priority)
layers = [
    {"name": "Flowers", "priority": 0, "mask": flowers_mask.png},
    {"name": "Trees",   "priority": 1, "mask": trees_mask.png},
]

# UE processing (pseudo-code)
flowers_binary = binarize(flowers_mask)  # 0 or 1
trees_binary = binarize(trees_mask)      # 0 or 1

# Trees mask out flowers
flowers_final = flowers_binary * (1 - trees_binary)  # Flowers removed where trees exist
trees_final = trees_binary                          # Trees unaffected

# Apply blur for transitions
flowers_blurred = gaussian_blur(flowers_final, blur_amount=1.0)
trees_blurred = gaussian_blur(trees_final, blur_amount=1.0)
```

## Changing Layer Priority

### In Python App

Currently, layer priority is auto-assigned based on creation order. To reorder:

1. **Manual editing** (advanced):
   - Edit project JSON file
   - Change `priority` values
   - Higher number = higher priority

2. **Future feature** (not yet implemented):
   - Drag-and-drop layer reordering in UI
   - "Move Up/Down" buttons

### In UE Plugin

The plugin reads priority from the exported `foliage_manifest.json`:

```json
{
  "layers": [
    {
      "name": "Flowers",
      "priority": 0,
      "alpha_mask": "RedHero_Mask_Flowers.png"
    },
    {
      "name": "Trees",
      "priority": 1,
      "alpha_mask": "RedHero_Mask_Trees.png"
    }
  ]
}
```

## Common Mistakes

### Mistake 1: Creating Trees First

```
❌ Layer 1: Trees (priority=0)
❌ Layer 2: Flowers (priority=1)
```

**Fix**: Delete layers and recreate in reverse order, OR manually edit JSON.

### Mistake 2: All Layers Same Priority

```
❌ Layer 1: Trees (priority=0)
❌ Layer 2: Flowers (priority=0)
❌ Layer 3: Grass (priority=0)
```

**Result**: Undefined behavior! Layers compete randomly.

**Fix**: Assign distinct priorities (0, 1, 2).

### Mistake 3: Assuming Alphabetical Order

Layer **names** don't matter for priority. Only the `priority` field matters.

```
❌ Layer "AAA_Flowers" (priority=1)  ← Higher priority!
❌ Layer "ZZZ_Trees" (priority=0)    ← Lower priority!
```

Trees will be suppressed by flowers despite the "ZZZ" prefix.

## Debugging Priority Issues

### Symptoms

- **Trees not spawning**: Trees might have lower priority than ground cover
- **Flowers everywhere**: Flowers might have higher priority than trees
- **Weird gaps**: Check for unexpected high-priority layers cutting out vegetation

### Diagnosis

1. Check exported `foliage_manifest.json`:
   ```bash
   cat exports/Output/ProjectName_foliage_manifest.json
   ```

2. Look for `priority` values:
   ```json
   {"name": "Flowers", "priority": 0}  ← Should be LOWER
   {"name": "Trees", "priority": 1}    ← Should be HIGHER
   ```

3. Verify layer order in Python project:
   ```python
   # In Python console or test script
   for layer in project.get_sorted_intensity_layers():
       print(f"{layer.name}: priority={layer.priority}")
   ```

### Fix

1. **Temporary fix**: Swap mask file names in UE
2. **Permanent fix**: Recreate layers in correct order in Python app

## Future Improvements

Planned enhancements for layer priority management:

1. **Visual priority indicator** in layer list (0, 1, 2 badges)
2. **Drag-and-drop reordering** of layers
3. **"Move Up/Down" buttons** in layer editor
4. **Priority conflict warnings** (duplicate priorities)
5. **Auto-sort option** (alphabetical, by creation time, manual)
6. **Layer templates** with pre-set priorities ("Forest Ecosystem", "Desert Ecosystem")

## See Also

- `PHASE_3.6_TWO_STAGE_PIPELINE.md` - Two-stage alpha/subchannel system
- `UE_PLUGIN_IMPLEMENTATION_SUMMARY.md` - UE spawning algorithm
- `docs/bugfixes/BUGFIX_grid_pattern.md` - Mask blending with binarization
