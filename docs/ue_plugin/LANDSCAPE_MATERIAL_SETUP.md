# Red Atlas Landscape Material Setup Guide

## Material-Based Approach (No Painting Required)

This guide shows how to set up a landscape material that uses Red Atlas mask textures directly for blending, compatible with UE 5.5 Edit Layers.

---

## Material Setup (Step-by-Step)

### **Part 1: World Position to UV Conversion**

This converts landscape world coordinates to UV coordinates (0-1) for sampling masks.

**Nodes:**
1. **Absolute World Position** node
2. **Subtract** node (subtract WorldOrigin)
3. **Divide** node (divide by WorldSize)
4. **Component Mask** (R,G only - discard Z)

**Material Parameter Inputs:**
- `WorldOrigin` (Vector3 Parameter) - X, Y, Z of mask origin
- `WorldSize` (Vector2 Parameter) - X, Y size of mask area

**Node Graph:**
```
AbsoluteWorldPosition
    └─> Subtract (- WorldOrigin)
        └─> Divide (÷ WorldSize)
            └─> ComponentMask (R,G)
                └─> UV output (connects to texture samples)
```

**Create Material Parameters:**
- Right-click → Parameters → **Vector Parameter**
  - Name: `WorldOrigin`
  - Default: `(0, 0, 0)`
- Right-click → Parameters → **Vector Parameter**
  - Name: `WorldSize`
  - Default: `(10000, 10000, 0)`

---

### **Part 2: Sample Each Mask Texture**

For each Red Atlas mask (Dirt, Grass, Flowers, etc.):

**Nodes per mask:**
1. **Texture Sample** node
2. **Texture Object Parameter** node
3. Connect UV from Part 1
4. Connect to blend weight

**Example for "Dirt" mask:**
```
TextureObjectParameter (DirtMask)
    └─> TextureSample
        ├─ UVs: [UV from Part 1]
        └─ RGB output → Mask intensity (0-1)
```

**Create Texture Parameters:**
- Right-click → Parameters → **Texture Object Parameter**
  - Name: `DirtMask`
  - Default: None (assign in material instance)
- Repeat for each mask: `GrassMask`, `FlowersMask`, etc.

---

### **Part 3: Material Layer Blending**

Use **Material Attribute Layers** for clean blending.

**Option A: Manual Lerp Blending (Simple)**

```
Layer1 (Dirt Material)
    └─> Lerp
        ├─ A: Layer1
        ├─ B: Layer2 (Grass Material)
        └─ Alpha: DirtMask
            └─> Lerp
                ├─ A: Result from above
                ├─ B: Layer3 (Flowers)
                └─ Alpha: FlowersMask
                    └─> ... (chain more layers)
```

**Option B: Height-Based Blending (Advanced)**

For more natural transitions, use height-based blending with mask modulation:

```
MatLayerBlend_Standard
    ├─ Layer 0: Base terrain
    │   ├─ Material: M_Terrain_Base
    │   └─ Height: 0.5
    ├─ Layer 1: Dirt
    │   ├─ Material: M_Terrain_Dirt
    │   ├─ Height: DirtMask * 0.8
    │   └─ Blend: Height blend
    ├─ Layer 2: Grass
    │   ├─ Material: M_Terrain_Grass
    │   ├─ Height: GrassMask * 0.9
    │   └─ Blend: Height blend
    └─ Layer 3: Flowers
        ├─ Material: M_Terrain_Flowers
        ├─ Height: FlowersMask * 1.0
        └─ Blend: Height blend
```

---

### **Part 4: Material Instance Setup**

1. **Create Material Instance** from your landscape material
2. **Assign texture parameters:**
   - `DirtMask` → Your imported dirt mask texture
   - `GrassMask` → Grass mask texture
   - `FlowersMask` → Flowers mask texture
   - etc.
3. **Set world mapping parameters:**
   - `WorldOrigin` → Match your RedAtlasFoliageComponent's WorldOrigin
   - `WorldSize` → Match your RedAtlasFoliageComponent's WorldSize
4. **Assign to landscape:**
   - Select landscape
   - Set "Landscape Material" to your material instance

---

## Complete Material Graph Example

### **Minimal Working Example (3 Layers)**

```
// UV Calculation
AbsoluteWorldPosition → Subtract(WorldOrigin) → Divide(WorldSize) → ComponentMask(R,G) → [UV]

// Mask Sampling
TextureObject(DirtMask) → TextureSample([UV]) → [DirtWeight]
TextureObject(GrassMask) → TextureSample([UV]) → [GrassWeight]
TextureObject(FlowersMask) → TextureSample([UV]) → [FlowersWeight]

// Base Material Layer
VectorParameter(DirtColor) → [DirtMaterial]
VectorParameter(GrassColor) → [GrassMaterial]
VectorParameter(FlowersColor) → [FlowersMaterial]

// Blending
Lerp(DirtMaterial, GrassMaterial, DirtWeight) → [Blend1]
Lerp(Blend1, FlowersMaterial, GrassWeight) → [Blend2]
Lerp(Blend2, FlowersMaterial, FlowersWeight) → [FinalColor]

// Output
[FinalColor] → Base Color
```

---

## Advanced Features

### **Option 1: Additive Blending (Match Foliage Logic)**

To match the new foliage spawner's additive probability system:

```
// Normalize all masks
Add(DirtWeight, GrassWeight, FlowersWeight) → [TotalWeight]

Divide(DirtWeight, TotalWeight) → [DirtNormalized]
Divide(GrassWeight, TotalWeight) → [GrassNormalized]
Divide(FlowersWeight, TotalWeight) → [FlowersNormalized]

// Use normalized weights for blending
Lerp(BaseMaterial, DirtMaterial, DirtNormalized) → ...
```

### **Option 2: World-Space Triplanar Mapping**

For steep slopes, use triplanar projection:

```
WorldAlignedTexture
    ├─ Texture: Your mask
    ├─ WorldPosition: AbsoluteWorldPosition
    └─ Output → Mask weight
```

### **Option 3: Distance-Based LOD**

Reduce mask sampling cost at distance:

```
CameraPositionWS → Distance(AbsoluteWorldPosition) → Divide(10000) → Saturate
    └─> Lerp
        ├─ A: Detailed masks (close)
        └─ B: Simplified/solid colors (far)
```

---

## Troubleshooting

### **Masks appear stretched/misaligned:**
- Check `WorldOrigin` and `WorldSize` match RedAtlasFoliageComponent exactly
- Verify mask textures are correct resolution
- Ensure sRGB is OFF on all mask textures

### **Masks appear blurry:**
- Set **Mip Gen Settings = NoMipmaps** on textures
- Use **Compression = VectorDisplacementmap** for uncompressed quality

### **Materials don't blend smoothly:**
- Check that mask textures have blur applied in Python app
- Use height-based blending instead of simple Lerp
- Add small constant to avoid hard edges: `DirtMask + 0.1`

### **Performance issues:**
- Use texture compression (BC4 for grayscale)
- Enable mipmaps for distant landscapes
- Use Material Quality switch for LOD

---

## Benefits of Material-Based Approach

✅ **No painting required** - Works with Edit Layers
✅ **Real-time updates** - Change masks, material updates instantly
✅ **Easier iteration** - Re-export from Python, re-import, done
✅ **Better performance** - No weight map storage overhead
✅ **More flexible** - Can use shader effects, LOD, etc.
✅ **Matches foliage exactly** - Same masks = perfect alignment

---

## Material Parameter Reference

| Parameter Name | Type | Purpose |
|---------------|------|---------|
| `WorldOrigin` | Vector3 | World-space origin (0,0) of masks |
| `WorldSize` | Vector2 | World-space size (X,Y) of mask area |
| `DirtMask` | Texture Object | Dirt layer mask texture |
| `GrassMask` | Texture Object | Grass layer mask texture |
| `FlowersMask` | Texture Object | Flowers layer mask texture |
| `TreesMask` | Texture Object | Trees layer mask texture |
| `PathMask` | Texture Object | Path layer mask texture |

---

## Next Steps

1. Create the landscape material following this guide
2. Import your Red Atlas masks as textures (sRGB OFF!)
3. Create a material instance and assign textures
4. Set WorldOrigin/WorldSize to match your foliage component
5. Assign material instance to landscape
6. Test - materials should match foliage perfectly!

For questions or issues, check the UE Output Log for texture import warnings.
