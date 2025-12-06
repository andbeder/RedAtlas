# Phase 2.4.1 Quick Start Guide

**5-Minute Overview of Sub-Layer System**

---

## What Are Sub-Layers?

Sub-layers divide a mask layer into 3 environmental zones (R/G/B channels) based on:
- **Hydrology** (water proximity)
- **Slope** (terrain steepness)
- **Noise** (random variation)

---

## Quick Usage

### 1. Add a Mask Layer
1. Go to **Preview & Layers** tab
2. Click **Add Mask Layer**
3. Enter name (e.g., "Flowers")
4. Set band distances (e.g., 40-100 pixels)

### 2. Add Sub-Layers
1. Click on the mask tab (e.g., "Flowers")
2. Scroll to **Sub-Layers (RGB Channels)** section
3. Click **Add Sub-Layer** (repeat up to 3 times)

### 3. Configure Environmental Preferences
For each sub-layer, adjust sliders:
- **Hydrology Strength** (0.0-1.0): How much it likes water
- **Slope Strength** (0.0-1.0): How much it likes slopes
- **Noise Modulation** (0.0-1.0): Random variation

### 4. Preview RGB Channels
1. Go to **Preview & Layers** tab
2. Select **"└─ [Mask] R/G/B ([Name])"** to preview channels
3. (Currently shows placeholder - actual visualization in Phase 2.1)

---

## Key Concepts

| Concept | Explanation |
|---------|-------------|
| **R/G/B Badges** | Color-coded labels showing which channel (Red/Green/Blue) |
| **Max 3 Sub-Layers** | One per RGB channel (R=0, G=1, B=2) |
| **Environmental Strength** | 0.0 = no preference, 1.0 = maximum preference |
| **Pixel Assignment** | Highest-scoring sub-layer "wins" each pixel (Phase 2.1) |

---

## Example Workflow

### Forest Edge Scenario
**Goal:** Three plant types based on distance from water

**Setup:**
1. Mask Layer: "Forest Plants" (band 20-150 pixels)
2. Sub-Layer R: "Reeds" (hydrology: 0.9, slope: 0.1)
3. Sub-Layer G: "Flowers" (hydrology: 0.5, slope: 0.3)
4. Sub-Layer B: "Shrubs" (hydrology: 0.2, slope: 0.7)

**Result (Phase 2.1):**
- **Red channel:** Pixels near water (reeds)
- **Green channel:** Moderate water distance (flowers)
- **Blue channel:** Dry, steep areas (shrubs)

---

## UI Elements Quick Reference

```
[Mask Tab]
├─ Band Settings (distance from path)
├─ Mask Settings (enabled, strength, blur)
├─ Noise Layers (per-mask Perlin noise)
└─ Sub-Layers Section ← NEW
   ├─ [Add Sub-Layer] ← Disabled when 3 exist
   └─ SubLayerWidget (0-3)
      ├─ [R/G/B] Badge ← Color-coded
      ├─ Name Field
      ├─ ☑ Enabled
      ├─ Hydrology Slider (0-1)
      ├─ Slope Slider (0-1)
      ├─ Noise Slider (0-1)
      └─ [Remove] Button
```

---

## Tips

### Environmental Strengths
- **0.0** = Doesn't care about this factor
- **0.5** = Moderate preference
- **1.0** = Strong preference

### Common Patterns
- **Water-loving:** Hydrology 0.8-1.0, Slope 0.0-0.3
- **Mountain plants:** Hydrology 0.0-0.2, Slope 0.7-1.0
- **Versatile plants:** All values 0.3-0.7
- **Random mix:** Noise 0.5-0.8

### Naming Conventions
- Use descriptive names: "Lush Flowers" vs "Sub-Layer 1"
- Mention environment: "Wet Grass", "Dry Shrubs", "Mountain Moss"
- Helps when assigning species later (Phase 2.4.2)

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Can't add 4th sub-layer | Maximum 3 (R/G/B channels) |
| Sub-layers not visible | Scroll down in mask tab |
| Preview shows placeholder | Backend not implemented yet (Phase 2.1) |
| Changes not saving | Click save project after changes |

---

## File Locations

| Item | Path |
|------|------|
| SubLayerWidget | `src/gui/sub_layer_widget.py` |
| Integration | `src/gui/rule_parameters_panel.py` |
| Data Model | `src/models/rule_parameters.py` (SubLayer class) |
| Tests | `test_sublayer_ui.py` |

---

## What's Next?

### Phase 2.1 (Backend)
- Implement slope map generation
- Implement hydrology distance field
- Implement pixel partitioning algorithm
- **Result:** RGB masks actually generated

### Phase 2.4.2 (Species)
- Drag-and-drop species to sub-layers
- Configure density/weight per species
- **Result:** Assign foliage types to RGB channels

---

## Status

- ✅ UI: Complete
- ⏳ Backend: Pending (Phase 2.1)
- ⏳ Species: Pending (Phase 2.4.2)

---

## Quick Commands

```bash
# Run application
python app.py

# Run tests
python test_sublayer_ui.py
```

---

**Need More Info?**
- Full documentation: `PHASE2.4.1_COMPLETE.md`
- Testing guide: `PHASE2.4.1_TESTING_GUIDE.md`
- Architecture: `PHASE2.4.1_ARCHITECTURE.md`
