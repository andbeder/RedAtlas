# Quick Iteration Guide

## 🚀 Fast Parameter Tweaking

### Setup (One Time)
```
1. ✅ Uncheck "Auto Reload JSON On Regenerate"
   (Otherwise JSON overwrites your edits!)
2. ✅ Click "Regenerate Foliage" once to load initial values
```

### Iteration Loop
```
1. 🎯 Find Parameters:
   Mask Layer > Foliage > Parameters (Editable) > Foliage Types > [0]

2. ✏️ Edit Any Value:
   - BaseDensity (0-2.0) - How many per m²
   - MinimumDistance (0-2000cm) - Spacing
   - ScaleRange - Size variation
   - RotationRange - Rotation variation
   - And 15+ more parameters...

3. 🔄 Click "Regenerate Foliage"
   - See changes immediately
   - Iterate until perfect

4. 💾 Export When Happy:
   - Click "Export Parameters To Log"
   - Copy JSON from Output Log
   - Paste into species_library.json
```

## 📝 Quick Export

### To Output Log (Fastest)
```cpp
1. Click "Export Parameters To Log"
2. Open Output Log (Window > Developer Tools > Output Log)
3. Search for "=== Red Atlas"
4. Copy JSON between { and }
5. Paste into species_library.json
```

### To File (Alternative)
```cpp
1. Click "Export Parameters To File"
2. Enter: C:/MyProject/params.json
3. File saved
4. Merge into species_library.json
```

## 🎯 Common Tweaks

### Too Sparse?
```
BaseDensity: 0.05 → 0.12
```

### Too Dense?
```
BaseDensity: 1.5 → 0.8
```

### Trees Overlapping?
```
MinimumDistance: 200 → 500
```

### Too Uniform?
```
ScaleRange: [0.9, 1.1] → [0.7, 1.4]
```

### Too Much Variation?
```
ScaleRange: [0.6, 1.5] → [0.85, 1.15]
```

## ⚠️ Important Notes

**MUST uncheck "Auto Reload JSON"** or your changes get overwritten!

**Regenerate after EVERY edit** to see changes

**Export uses mesh names** as species names (must match JSON)

**Export before closing UE** or changes are lost

## 🔥 Pro Tips

**Density too high?** Try `DensityMultiplier` instead of `BaseDensity`
- Keeps base value clean for JSON

**Testing multiple values?** Export to timestamped files:
- `params_v1.json`, `params_v2.json`, etc.

**Can't find parameter?** Expand all arrows in Foliage Types array

**Want per-species control?** Each species in array can have different values

## 📊 Parameter Cheat Sheet

| Parameter | Range | Quick Guide |
|-----------|-------|-------------|
| BaseDensity | 0-2.0 | 0.01=sparse trees, 1.0=medium, 2.0=dense grass |
| MinimumDistance | 0-2000 | 0=overlap OK, 500=trees, 50=flowers |
| ScaleRange | 0.1-10.0 | [0.8,1.2]=subtle, [0.6,1.5]=extreme |
| RotationRange | 0-360° | [0,360]=full random, [0,0]=no rotation |
| SurfaceAlignment | 0-1.0 | 0=upright, 0.1=trees, 1.0=terrain-hugging |

## 🎬 Example Session

```
1. Load initial values (BaseDensity=0.5)
2. Regenerate - looks sparse
3. Edit: BaseDensity=1.2
4. Regenerate - better!
5. Edit: MinimumDistance=200→300 (more spacing)
6. Regenerate - perfect!
7. Export to log
8. Copy JSON
9. Update species_library.json
10. Done! ✨
```

**Time saved:** 5-10 minutes vs editing JSON manually
