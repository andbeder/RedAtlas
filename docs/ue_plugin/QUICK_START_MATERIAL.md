# Quick Start: Red Atlas Landscape Material

## 5-Minute Setup (Copy-Paste Material Nodes)

### **Step 1: Import Masks**
1. Import your Red Atlas mask PNGs to UE
2. For EACH texture:
   - Open it → **sRGB = OFF**
   - **Compression = Grayscale**
   - **Mip Gen = NoMipmaps**
   - Save

### **Step 2: Create Material**

1. Create new Material: `M_RedAtlas_Landscape`
2. Copy-paste these node instructions:

---

## **COPY THIS NODE SETUP:**

### **UV Calculation Section:**

```
// Add these nodes:
1. AbsoluteWorldPosition
2. VectorParameter "WorldOrigin" (0,0,0)
3. VectorParameter "WorldSize" (10000,10000,0)
4. Subtract (AbsoluteWorldPosition - WorldOrigin)
5. Divide (Result ÷ WorldSize)
6. ComponentMask (Select R and G only)

// Connect:
AbsoluteWorldPosition → Subtract.A
WorldOrigin → Subtract.B
Subtract → Divide.A
WorldSize → Divide.B
Divide → ComponentMask
ComponentMask → [This is your UV - use for all masks]
```

### **Mask Sampling Section (Repeat for Each Layer):**

```
// For Dirt layer:
1. TextureObjectParameter "DirtMask"
2. TextureSample
3. Connect: DirtMask → TextureSample.Tex
4. Connect: [UV from above] → TextureSample.UVs
5. Output: TextureSample.RGB = Dirt mask intensity

// Repeat for Grass, Flowers, etc.
```

### **Simple Blending (3 Layers Example):**

```
// Materials:
1. VectorParameter "DirtColor" (0.3, 0.2, 0.1)
2. VectorParameter "GrassColor" (0.1, 0.3, 0.05)
3. VectorParameter "FlowersColor" (0.8, 0.6, 0.2)

// Blend:
1. Lerp: A=DirtColor, B=GrassColor, Alpha=DirtMask
2. Lerp: A=[Result1], B=FlowersColor, Alpha=GrassMask
3. Connect final Lerp → Base Color
```

---

## **Step 3: Material Instance**

1. Right-click material → **Create Material Instance**
2. Open instance
3. **Assign textures:**
   - DirtMask → Your dirt mask texture
   - GrassMask → Your grass mask texture
   - etc.
4. **Set world coordinates:**
   - WorldOrigin → Same as RedAtlasFoliageComponent (e.g., 0, 0, 0)
   - WorldSize → Same as RedAtlasFoliageComponent (e.g., 10000, 10000, 0)

---

## **Step 4: Apply to Landscape**

1. Select landscape
2. Details panel → **Landscape Material** = Your material instance
3. Done! Masks now control landscape materials

---

## **Alignment Tips:**

**CRITICAL:** `WorldOrigin` and `WorldSize` in material instance **MUST EXACTLY MATCH** your `RedAtlasFoliageComponent` settings!

To verify alignment:
1. Place a test object at WorldOrigin (0,0,0)
2. Check that foliage and materials align at that point
3. If misaligned, adjust WorldOrigin/WorldSize in material instance

---

## **Advanced: Match Foliage Additive Blending**

To perfectly match the foliage spawner's probability system:

```
// Normalize masks (additive blending)
1. Add: DirtMask + GrassMask + FlowersMask = TotalMask
2. Divide: DirtMask ÷ TotalMask = DirtNormalized
3. Divide: GrassMask ÷ TotalMask = GrassNormalized
4. Divide: FlowersMask ÷ TotalMask = FlowersNormalized

// Use normalized values for blending
Lerp(Base, Dirt, DirtNormalized) →
Lerp(Previous, Grass, GrassNormalized) →
Lerp(Previous, Flowers, FlowersNormalized) → Base Color
```

---

## **Common Issues:**

**Masks appear upside down:**
- Add `OneMinus` node to V component of UV

**Masks are stretched:**
- Check WorldSize matches landscape bounds
- Use Vector2 for WorldSize (not Vector3)

**Blurry masks:**
- Disable mipmaps on textures
- Use VectorDisplacementmap compression

**Materials don't update:**
- Click "Apply" in material instance after changing textures

---

## **Example Values (4K Landscape):**

```
WorldOrigin: (-204800, -204800, 0)
WorldSize: (409600, 409600, 0)
// For 127-quad landscape, 1 unit = 100cm scale
```

Match these EXACTLY to your RedAtlasFoliageComponent!
