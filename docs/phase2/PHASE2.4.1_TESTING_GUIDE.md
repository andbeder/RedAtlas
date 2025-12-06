# Phase 2.4.1 Manual Testing Guide

This guide walks through testing the new sub-layer UI features.

---

## Prerequisites

1. Run the application:
   ```bash
   cd C:\Users\andbe\git\red-atlas
   python app.py
   ```

2. Have a test heightmap ready (any 16-bit grayscale PNG)

---

## Test Workflow 1: Basic Sub-Layer Creation

### Step 1: Create New Project
1. Click **File → New Project**
2. Enter project name: "SubLayer Test"
3. Click OK

### Step 2: Import Heightmap
1. Click **File → Import Heightmap**
2. Select a test heightmap (e.g., 512×512 or 1024×1024)
3. Verify heightmap displays in viewport

### Step 3: Draw a Spline
1. In **Spline Tools**, click **Draw Spline**
2. Click several points on the heightmap to create a path
3. Double-click or press Enter to finish
4. Verify spline appears as a line

### Step 4: Add Custom Mask Layer
1. In **Rule Parameters**, go to **Preview & Layers** tab
2. Click **Add Mask Layer**
3. Enter name: "Flowers"
4. Band Start: 40 pixels
5. Band End: 100 pixels
6. Click OK
7. Verify new "Flowers" tab appears

### Step 5: Add Sub-Layers
1. Click on the **Flowers** tab
2. Scroll down to **"--- Sub-Layers (RGB Channels) ---"** section
3. Click **Add Sub-Layer** button
4. **Verify:**
   - ✅ New sub-layer widget appears
   - ✅ Shows **red "R" badge**
   - ✅ Default name: "Flowers R"
   - ✅ All sliders at 0.0
   - ✅ Enabled checkbox is checked

5. Click **Add Sub-Layer** again
6. **Verify:**
   - ✅ Second sub-layer widget appears
   - ✅ Shows **green "G" badge**
   - ✅ Default name: "Flowers G"

7. Click **Add Sub-Layer** a third time
8. **Verify:**
   - ✅ Third sub-layer widget appears
   - ✅ Shows **blue "B" badge**
   - ✅ Default name: "Flowers B"
   - ✅ **"Add Sub-Layer" button is now disabled** (max 3 reached)

### Step 6: Configure Environmental Influences
1. In **Flowers R** sub-layer:
   - Set **Hydrology Strength** to 0.9 (water-loving)
   - Set **Slope Strength** to 0.1 (prefers flat terrain)
   - Set **Noise Modulation** to 0.2

2. In **Flowers G** sub-layer:
   - Set **Hydrology Strength** to 0.5 (moderate water)
   - Set **Slope Strength** to 0.5 (moderate slope)
   - Set **Noise Modulation** to 0.3

3. In **Flowers B** sub-layer:
   - Set **Hydrology Strength** to 0.1 (dry areas)
   - Set **Slope Strength** to 0.8 (steep slopes)
   - Set **Noise Modulation** to 0.4

4. **Verify:**
   - ✅ Slider values update labels correctly
   - ✅ No errors in console

### Step 7: Test RGB Preview Modes
1. Go to **Preview & Layers** tab
2. Scroll through preview mode radio buttons
3. **Verify you see:**
   ```
   ○ Heightmap Only
   ○ Splines Only
   ○ Flowers Mask
     └─ Flowers R (Flowers R)
     └─ Flowers G (Flowers G)
     └─ Flowers B (Flowers B)
   ○ Layered Composite
   ○ Composite RGB
   ```

4. Select **"└─ Flowers R (Flowers R)"** preview mode
5. **Verify:**
   - ✅ Status bar shows: "RGB sub-layer preview: Flowers channel R (Backend implementation pending in Phase 2.1)"
   - ✅ Console prints: "RGB sub-layer preview requested: Flowers, channel 0"

6. Repeat for G and B channels
7. **Verify status bar updates correctly each time**

---

## Test Workflow 2: Sub-Layer Removal

### Step 1: Remove Middle Sub-Layer
1. In **Flowers G** (green badge) sub-layer, click **Remove** button
2. **Verify:**
   - ✅ Flowers G widget disappears
   - ✅ Flowers B is now the 2nd sub-layer (still shows blue badge)
   - ✅ **"Add Sub-Layer" button is now enabled** (only 2 sub-layers)
   - ✅ Preview modes update (only R and B channels listed)

### Step 2: Re-add Sub-Layer
1. Click **Add Sub-Layer**
2. **Verify:**
   - ✅ New sub-layer appears as 3rd
   - ✅ Shows **green "G" badge** (because it's index 1 now that middle one was removed)
   - ✅ Default name: "Flowers G"

---

## Test Workflow 3: Custom Naming

### Step 1: Rename Sub-Layers
1. In Flowers R sub-layer, change name to: "Lush Flowers"
2. In Flowers G sub-layer, change name to: "Dry Flowers"
3. In Flowers B sub-layer, change name to: "Mountain Flowers"

### Step 2: Verify Preview Modes Update
1. Go to **Preview & Layers** tab
2. **Verify preview modes show:**
   ```
   ○ Flowers Mask
     └─ Flowers R (Lush Flowers)
     └─ Flowers G (Dry Flowers)
     └─ Flowers B (Mountain Flowers)
   ```

---

## Test Workflow 4: Project Persistence

### Step 1: Save Project
1. Click **File → Save Project**
2. Choose location and filename: "sublayer_test.json"
3. Save

### Step 2: Modify Sub-Layers
1. Change **Lush Flowers** hydrology strength to 0.5
2. Remove **Dry Flowers** sub-layer

### Step 3: Reload Without Saving
1. Click **File → Open Project**
2. Select "sublayer_test.json"
3. **Verify:**
   - ✅ Flowers layer has 3 sub-layers (not 2)
   - ✅ Lush Flowers hydrology is 0.9 (not 0.5)
   - ✅ Dry Flowers sub-layer exists
   - ✅ All settings restored correctly

---

## Test Workflow 5: Multiple Mask Layers

### Step 1: Add Second Mask Layer
1. Go to **Preview & Layers** tab
2. Click **Add Mask Layer**
3. Name: "Grass"
4. Band Start: 10
5. Band End: 40

### Step 2: Add Sub-Layers to Grass
1. Go to **Grass** tab
2. Add 2 sub-layers:
   - "Short Grass" (hydrology: 0.3, slope: 0.2)
   - "Tall Grass" (hydrology: 0.7, slope: 0.1)

### Step 3: Verify Preview Modes
1. Go to **Preview & Layers** tab
2. **Verify preview modes show:**
   ```
   ○ Heightmap Only
   ○ Splines Only
   ○ Flowers Mask
     └─ Flowers R (Lush Flowers)
     └─ Flowers G (Dry Flowers)
     └─ Flowers B (Mountain Flowers)
   ○ Grass Mask
     └─ Grass R (Short Grass)
     └─ Grass G (Tall Grass)
   ○ Layered Composite
   ○ Composite RGB
   ```

3. **Verify:**
   - ✅ Both mask layers have independent sub-layers
   - ✅ RGB preview modes listed for both
   - ✅ No interference between layers

---

## Test Workflow 6: Species Assignment Placeholder

### Step 1: Check Species Section
1. Go to any sub-layer widget
2. Scroll to **Species Assignments** section
3. **Verify:**
   - ✅ Shows "0 species assigned"
   - ✅ Shows placeholder text: "[Species drag-and-drop will be added in Phase 2.4.2]"
   - ✅ Section is grayed out / disabled appearance

---

## Test Workflow 7: Edge Cases

### Test 7A: Maximum Sub-Layers Limit
1. Try adding 4th sub-layer when 3 already exist
2. **Verify:**
   - ✅ Button is disabled (cannot click)
   - ✅ No error occurs

### Test 7B: Empty Sub-Layer Name
1. Clear a sub-layer name field (empty string)
2. Tab away or click elsewhere
3. **Verify:**
   - ✅ Accepts empty name
   - ✅ Preview mode shows: "└─ Flowers R ()" (empty name in parentheses)

### Test 7C: Slider Extremes
1. Set all sliders to 0.0
2. **Verify:** No errors, label shows "0.00"
3. Set all sliders to 1.0 (100 on slider)
4. **Verify:** No errors, label shows "1.00"

### Test 7D: Rapid Add/Remove
1. Quickly add 3 sub-layers
2. Quickly remove all 3
3. Quickly add 3 again
4. **Verify:**
   - ✅ No crashes
   - ✅ UI updates correctly
   - ✅ RGB badges correct (R/G/B)

---

## Expected Behavior Summary

### ✅ Working Features
- Sub-layer creation (up to 3 per mask)
- RGB badge display (R=red, G=green, B=blue)
- Environmental influence sliders (0.0-1.0)
- Sub-layer naming (custom names)
- Sub-layer removal
- Preview mode generation (with RGB channels)
- Project save/load (sub-layers persist)
- Multiple mask layers with independent sub-layers
- "Add Sub-Layer" button disables at max

### ⏳ Pending Features (Placeholder)
- RGB mask generation (Phase 2.1 backend)
- RGB channel visualization (Phase 2.1 backend)
- Species drag-and-drop (Phase 2.4.2 UI)
- Slope/hydrology data loading (Phase 2.1 backend)
- Environmental partitioning algorithm (Phase 2.1 backend)

### 🚫 Known Limitations
- Preview modes show placeholder message (not actual RGB masks)
- Species section is empty (not implemented)
- No visual distinction in viewport (all masks show same overlay)
- Environmental influences don't affect mask generation yet

---

## Console Output to Monitor

When testing, watch console for:
- `"Preview mode changed to: Flowers_rgb_0"`
- `"RGB sub-layer preview requested: Flowers, channel 0"`
- No Python exceptions or errors

---

## Troubleshooting

### Issue: "Add Sub-Layer" button does nothing
**Solution:** Check if 3 sub-layers already exist (max limit)

### Issue: Sub-layer widgets don't show
**Solution:** Scroll down in the mask tab (they appear after Noise Layers section)

### Issue: Preview modes don't show RGB channels
**Solution:** Ensure sub-layers were added (they only appear when sub-layers exist)

### Issue: Project won't save sub-layers
**Solution:** This shouldn't happen - file a bug if it does (serialization is implemented)

---

## Success Criteria

Phase 2.4.1 is working correctly if:
1. ✅ All 7 test workflows complete without errors
2. ✅ RGB badges display with correct colors
3. ✅ Sliders update data model (verify via save/load)
4. ✅ Preview modes list RGB channels when sub-layers exist
5. ✅ "Add Sub-Layer" button behavior is correct (enabled/disabled)
6. ✅ Sub-layers can be added/removed without crashes
7. ✅ Project persistence works (save/load sub-layers)

---

## Next Steps After Testing

If all tests pass:
- ✅ Mark Phase 2.4.1 as complete
- 🚀 Begin Phase 2.1 (backend) or Phase 2.4.2 (species library UI)

If any tests fail:
- 🐛 File bug in test results document
- 🔧 Fix issues before moving to next phase
