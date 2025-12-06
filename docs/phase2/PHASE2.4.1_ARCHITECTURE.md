# Phase 2.4.1 Architecture Documentation

## Overview

This document details the architecture of the sub-layer UI system implemented in Phase 2.4.1.

---

## Component Hierarchy

```
RedAtlasApp (app.py)
│
├─── MainWindow (gui/main_window.py)
│    └─── Status Bar
│
├─── EnhancedMapViewport (gui/enhanced_viewport.py)
│    ├─── Heightmap Display
│    ├─── Mask Overlay
│    └─── Spline Graphics
│
└─── RuleParametersPanel (gui/rule_parameters_panel.py)
     ├─── Global Tab
     ├─── Custom Mask Tabs (dynamic)
     │    ├─── Band Settings
     │    ├─── Mask Settings
     │    ├─── Noise Layers
     │    └─── Sub-Layers Section ← NEW
     │         ├─── [Add Sub-Layer] Button
     │         └─── SubLayerWidget (0-3) ← NEW
     │              ├─── RGB Badge
     │              ├─── Name Field
     │              ├─── Enabled Checkbox
     │              ├─── Environmental Sliders
     │              ├─── Species Section (placeholder)
     │              └─── [Remove] Button
     └─── Preview & Layers Tab
          ├─── [Add/Remove Mask Layer] Buttons
          └─── Preview Mode Radio Buttons (dynamic)
               ├─── Heightmap Only
               ├─── Splines Only
               ├─── [Mask Name] Mask
               │    ├─── └─ [Mask] R ([SubLayer Name]) ← NEW
               │    ├─── └─ [Mask] G ([SubLayer Name]) ← NEW
               │    └─── └─ [Mask] B ([SubLayer Name]) ← NEW
               ├─── Layered Composite
               └─── Composite RGB
```

---

## Data Model Structure

```
Project
├─── heightmap: Heightmap
├─── splines: List[Spline]
├─── rules: RuleParameters
│    ├─── path_width_px: float
│    ├─── falloff_curve: FalloffCurve
│    ├─── path_mask: MaskSettings
│    └─── custom_masks: Dict[str, MaskLayer]
│         └─── MaskLayer
│              ├─── name: str
│              ├─── band_start_px: float
│              ├─── band_end_px: float
│              ├─── priority: int
│              ├─── settings: MaskSettings
│              │    ├─── enabled: bool
│              │    ├─── invert: bool
│              │    ├─── strength: float
│              │    ├─── blur_amount: float
│              │    └─── noise_layers: List[NoiseLayer]
│              └─── sub_layers: List[SubLayer] ← NEW (max 3)
│                   └─── SubLayer
│                        ├─── name: str
│                        ├─── hydrology_strength: float (0-1)
│                        ├─── slope_strength: float (0-1)
│                        ├─── noise_modulation: float (0-1)
│                        ├─── species_assignments: List[SpeciesAssignment]
│                        └─── enabled: bool
└─── noise_seed: int
```

---

## Signal Flow Diagram

### Sub-Layer Parameter Change

```
User adjusts slider in SubLayerWidget
  │
  ├─► SubLayerWidget._on_parameter_changed()
  │   ├─► Updates SubLayer data model
  │   └─► Emits: sub_layer_changed signal
  │
  └─► RuleParametersPanel._on_sub_layer_changed(mask_name)
      ├─► Validates change
      └─► Emits: parameters_changed(RuleParameters) signal
          │
          └─► RedAtlasApp._on_parameters_changed()
              ├─► Updates project.rules
              └─► Triggers mask regeneration (future)
```

### Sub-Layer Addition

```
User clicks "Add Sub-Layer" button
  │
  ├─► RuleParametersPanel._add_sub_layer(mask_name)
  │   ├─► Checks if < 3 sub-layers exist
  │   ├─► Calls layer.add_sub_layer(name, hydro, slope, noise)
  │   ├─► Calls _refresh_sub_layers(mask_name, layer)
  │   │   ├─► Clears old widgets from layout
  │   │   ├─► Creates new SubLayerWidget for each sub-layer
  │   │   │   └─► Connects sub_layer_changed signal
  │   │   └─► Updates "Add Sub-Layer" button state
  │   └─► Emits: parameters_changed signal
  │
  └─► RedAtlasApp._on_parameters_changed()
      └─► Updates project model
```

### Sub-Layer Removal

```
User clicks "Remove" button in SubLayerWidget
  │
  ├─► SubLayerWidget.removal_requested signal
  │
  └─► RuleParametersPanel._remove_sub_layer(mask_name, index)
      ├─► Calls layer.remove_sub_layer(index)
      ├─► Calls _refresh_sub_layers(mask_name, layer)
      │   └─► Rebuilds entire sub-layer UI
      └─► Emits: parameters_changed signal
```

### Preview Mode Change (RGB Channel)

```
User selects "└─ Flowers R (Lush Flowers)" preview mode
  │
  ├─► RuleParametersPanel.preview_mode_changed("Flowers_rgb_0") signal
  │
  └─► RedAtlasApp._on_preview_mode_changed("Flowers_rgb_0")
      ├─► Detects "_rgb_" in mode string
      ├─► Parses: mask_name="Flowers", channel_index=0
      ├─► Updates status bar: "RGB sub-layer preview: Flowers channel R (Backend pending)"
      └─► [Phase 2.1] Will load RGB mask from current_masks
          └─► Extract channel: rgb_mask[:, :, 0]
          └─► Display in viewport: viewport.set_preview_mask(channel_mask)
```

---

## File Organization

```
red-atlas/
├── app.py ← RedAtlasApp controller
├── src/
│   ├── models/
│   │   ├── rule_parameters.py ← SubLayer, MaskLayer data models
│   │   └── species.py ← SpeciesAssignment (Phase 2.4.2)
│   ├── gui/
│   │   ├── main_window.py
│   │   ├── enhanced_viewport.py
│   │   ├── rule_parameters_panel.py ← Updated with sub-layer methods
│   │   ├── sub_layer_widget.py ← NEW: Sub-layer UI widget
│   │   └── spline_tools_panel.py
│   └── core/
│       ├── mask_generator.py ← Will generate RGB masks (Phase 2.1)
│       ├── slope_generator.py ← To be created (Phase 2.1)
│       └── hydrology_processor.py ← To be created (Phase 2.1)
├── test_sublayer_ui.py ← NEW: Integration tests
├── PHASE2.4.1_COMPLETE.md ← NEW: Completion documentation
├── PHASE2.4.1_TESTING_GUIDE.md ← NEW: Manual testing guide
└── PHASE2.4.1_ARCHITECTURE.md ← NEW: This file
```

---

## UI Layout - Mask Tab with Sub-Layers

```
┌─────────────────────────────────────────────────┐
│ [Flowers] Tab                                   │
├─────────────────────────────────────────────────┤
│                                                 │
│ Band Start (px):                                │
│ ████████████░░░░░░░░░░░░░░░░░░░░░░░  40        │
│                                                 │
│ Band End (px):                                  │
│ ████████████████████████████░░░░░░  100        │
│                                                 │
│ --- Mask Settings ---                          │
│ ☑ Enabled                                      │
│ ☐ Invert                                       │
│                                                 │
│ Strength:                                       │
│ ████████████████████████████████████  1.00     │
│                                                 │
│ Blur Amount (px):                               │
│ ██████░░░░░░░░░░░░░░░░░░░░░░░░░░░░  1.0       │
│                                                 │
│ --- Noise Layers ---                           │
│ [Add Noise Layer]                              │
│ (dynamic noise layer widgets...)                │
│                                                 │
│ --- Sub-Layers (RGB Channels) ---              │
│ [Add Sub-Layer] ← Disabled when 3 exist        │
│                                                 │
│ ┌───────────────────────────────────────────┐ │
│ │ ┌───┐ Name: [Lush Flowers_____] ☑ Enabled│ │
│ │ │ R │                          [Remove]    │ │
│ │ └───┘                                      │ │
│ │ Environmental Influences:                  │ │
│ │ Hydrology Strength (0 = disabled):         │ │
│ │ ████████████████████████░░░░░░  0.90       │ │
│ │ Slope Strength (0 = disabled):             │ │
│ │ ██░░░░░░░░░░░░░░░░░░░░░░░░░░░░  0.10       │ │
│ │ Noise Modulation:                          │ │
│ │ ████░░░░░░░░░░░░░░░░░░░░░░░░░░░  0.20       │ │
│ │ Species Assignments:                       │ │
│ │ 0 species assigned                         │ │
│ │ [Species drag-and-drop: Phase 2.4.2]      │ │
│ └───────────────────────────────────────────┘ │
│                                                 │
│ ┌───────────────────────────────────────────┐ │
│ │ ┌───┐ Name: [Dry Flowers______] ☑ Enabled│ │
│ │ │ G │                          [Remove]    │ │
│ │ └───┘                                      │ │
│ │ Environmental Influences:                  │ │
│ │ Hydrology: ████████████░░░░░░░  0.50       │ │
│ │ Slope: ████████████░░░░░░░░░░░  0.50       │ │
│ │ Noise: ██████░░░░░░░░░░░░░░░░░  0.30       │ │
│ │ Species: 0 assigned                        │ │
│ └───────────────────────────────────────────┘ │
│                                                 │
│ ┌───────────────────────────────────────────┐ │
│ │ ┌───┐ Name: [Mountain Flowers] ☑ Enabled │ │
│ │ │ B │                          [Remove]    │ │
│ │ └───┘                                      │ │
│ │ Environmental Influences:                  │ │
│ │ Hydrology: ██░░░░░░░░░░░░░░░░░  0.10       │ │
│ │ Slope: ████████████████░░░░░░░  0.80       │ │
│ │ Noise: ████████░░░░░░░░░░░░░░░  0.40       │ │
│ │ Species: 0 assigned                        │ │
│ └───────────────────────────────────────────┘ │
│                                                 │
│ [Regenerate & Preview This Mask]              │
└─────────────────────────────────────────────────┘
```

---

## RGB Badge Color Codes

```python
CHANNEL_COLORS = {
    0: ("#ff4444", "R"),  # Red - First sub-layer (index 0)
    1: ("#44ff44", "G"),  # Green - Second sub-layer (index 1)
    2: ("#4444ff", "B"),  # Blue - Third sub-layer (index 2)
}
```

Visual representation:
```
┌───┐  Red badge (#ff4444)
│ R │  Export channel: Red (0)
└───┘

┌───┐  Green badge (#44ff44)
│ G │  Export channel: Green (1)
└───┘

┌───┐  Blue badge (#4444ff)
│ B │  Export channel: Blue (2)
└───┘
```

---

## Preview Mode Naming Convention

### Format
```
"  └─ {MaskName} {ChannelLetter} ({SubLayerName})"
```

### Examples
```
Radio button label:     "  └─ Flowers R (Lush Flowers)"
Mode ID passed to app:  "Flowers_rgb_0"

Radio button label:     "  └─ Grass G (Tall Grass)"
Mode ID passed to app:  "Grass_rgb_1"
```

### Parsing in app.py
```python
if "_rgb_" in mode:
    parts = mode.split("_rgb_")
    mask_name = parts[0]        # "Flowers"
    channel_index = int(parts[1])  # 0, 1, or 2
```

---

## Environmental Influence Model

### Concept
Sub-layers partition the overall mask based on environmental preferences. Each sub-layer has **strength values** (0.0-1.0) for different environmental factors.

### Influence Types

1. **Hydrology Strength**
   - 0.0 = No preference for water proximity
   - 1.0 = Maximum preference for water proximity
   - Uses distance-to-water field (Phase 2.1)
   - Example: Reeds = 0.9, Cacti = 0.1

2. **Slope Strength**
   - 0.0 = No preference for terrain slope
   - 1.0 = Maximum preference for slope
   - Uses slope map from heightmap (Phase 2.1)
   - Example: Grass = 0.2, Mountain flowers = 0.8

3. **Noise Modulation**
   - 0.0 = No random variation
   - 1.0 = Maximum random variation
   - Applied **after** environmental partitioning
   - Creates natural boundaries between sub-layers

### Partitioning Algorithm (Phase 2.1)

```
For each pixel in mask:
    1. Compute scores for each sub-layer:
       score[i] = (hydrology_map * hydro_strength[i]) +
                  (slope_map * slope_strength[i])

    2. Assign pixel to sub-layer with highest score

    3. Apply noise modulation to soften boundaries

    4. Write to RGB channels:
       R = sub_layer_0_intensity
       G = sub_layer_1_intensity
       B = sub_layer_2_intensity
```

---

## Export Format (Phase 2.8)

### RGB Mask Export

```
File: Flowers_Mask_RGB.png
Format: 24-bit RGB PNG (or 48-bit for 16-bit export)
Dimensions: Match heightmap resolution

Channels:
- Red channel: Sub-layer 0 ("Lush Flowers")
- Green channel: Sub-layer 1 ("Dry Flowers")
- Blue channel: Sub-layer 2 ("Mountain Flowers")

Usage in UE:
- Sample texture in material
- Extract channels: R, G, B
- Use as layer weights for foliage spawning
```

### Manifest Export

```json
{
  "version": "2.0",
  "layers": {
    "Flowers": {
      "band_start_px": 40.0,
      "band_end_px": 100.0,
      "priority": 0,
      "settings": {...},
      "sub_layers": [
        {
          "name": "Lush Flowers",
          "hydrology_strength": 0.9,
          "slope_strength": 0.1,
          "noise_modulation": 0.2,
          "species_assignments": [],
          "enabled": true
        },
        {
          "name": "Dry Flowers",
          "hydrology_strength": 0.5,
          "slope_strength": 0.5,
          "noise_modulation": 0.3,
          "species_assignments": [],
          "enabled": true
        },
        {
          "name": "Mountain Flowers",
          "hydrology_strength": 0.1,
          "slope_strength": 0.8,
          "noise_modulation": 0.4,
          "species_assignments": [],
          "enabled": true
        }
      ]
    }
  }
}
```

---

## Integration Points for Phase 2.1

### Required Backend Components

1. **Slope Map Generator**
   ```python
   class SlopeGenerator:
       def generate_slope_map(heightmap: np.ndarray) -> np.ndarray:
           # Sobel filter → slope in degrees (0-90)
           pass
   ```

2. **Hydrology Processor**
   ```python
   class HydrologyProcessor:
       def load_hydrology_mask(path: str) -> np.ndarray:
           # Load water mask → 0=land, 1=water
           pass

       def generate_water_distance_field(hydro_mask: np.ndarray) -> np.ndarray:
           # Distance transform → pixels to nearest water
           pass
   ```

3. **Sub-Layer Compositor**
   ```python
   class SubLayerCompositor:
       def partition_layer(
           distance_field: np.ndarray,
           slope_map: np.ndarray,
           water_distance: np.ndarray,
           sub_layers: List[SubLayer]
       ) -> np.ndarray:
           # Return RGB mask (H, W, 3)
           pass
   ```

### MaskGenerator Integration

```python
def generate_all_masks(distance_field, rules, seed):
    results = {}

    # Generate slope map
    slope_map = slope_generator.generate_slope_map(heightmap)

    # Generate hydrology distance (if hydrology mask loaded)
    water_distance = hydrology_processor.generate_water_distance_field(hydro_mask)

    for name, layer in rules.custom_masks.items():
        if layer.sub_layers:
            # Generate RGB mask for this layer
            rgb_mask = sublayer_compositor.partition_layer(
                distance_field, slope_map, water_distance, layer.sub_layers
            )
            results[f"{name}_rgb"] = rgb_mask
        else:
            # Generate grayscale mask (existing logic)
            results[name] = generate_grayscale_mask(...)

    return results
```

### Preview System Update

```python
def _on_preview_mode_changed(self, mode: str):
    if "_rgb_" in mode:
        parts = mode.split("_rgb_")
        mask_name = parts[0]
        channel_index = int(parts[1])

        # Load RGB mask
        rgb_mask = self.current_masks.get(f"{mask_name}_rgb")
        if rgb_mask is not None:
            # Extract specific channel
            channel_mask = rgb_mask[:, :, channel_index]
            self.viewport.set_preview_mask(channel_mask)
        else:
            # Mask not generated yet
            self.window.update_status("RGB mask not generated")
```

---

## Memory and Performance Considerations

### Memory Usage

For a 2048×2048 heightmap with 3 sub-layers:

```
Heightmap (16-bit):     2048 × 2048 × 2 bytes = 8 MB
Slope map (float32):    2048 × 2048 × 4 bytes = 16 MB
Water distance (float32): 2048 × 2048 × 4 bytes = 16 MB
RGB mask (uint8):       2048 × 2048 × 3 bytes = 12 MB

Total per layer: ~52 MB
With 5 mask layers: ~260 MB
```

### Performance Targets

| Operation | Target Time (2048²) | Target Time (4096²) |
|-----------|---------------------|---------------------|
| Slope map generation | < 0.1s | < 0.5s |
| Distance field (hydrology) | < 0.5s | < 2s |
| Sub-layer partitioning | < 0.2s | < 1s |
| RGB mask export | < 0.1s | < 0.5s |

### Optimization Strategies

1. **Caching**: Cache slope map, water distance field
2. **Lazy loading**: Only generate RGB masks when previewed
3. **Async processing**: Generate masks in background thread
4. **Progressive preview**: Show low-res preview while computing high-res

---

## Testing Strategy

### Unit Tests
- SubLayer data model validation
- MaskLayer sub-layer list management
- Serialization/deserialization
- Preview mode ID generation

### Integration Tests
- Sub-layer widget creation
- Signal propagation
- UI state synchronization
- Project save/load with sub-layers

### Manual Tests
- See PHASE2.4.1_TESTING_GUIDE.md

---

## Future Enhancements

### Phase 2.4.2: Species Library
- Replace species placeholder with drag-and-drop UI
- Species list widget per sub-layer
- Density/weight sliders per species
- Visual species icons

### Phase 2.5: Advanced Environmental Influences
- Height influence (altitude bands)
- Custom influence maps (user-provided masks)
- Influence blending modes (multiply, add, etc.)

### Phase 3: Undo/Redo
- Command pattern for sub-layer operations
- Undo stack per project
- Redo buffer

### Phase 4: Performance
- GPU acceleration for mask generation
- Parallel sub-layer processing
- Memory-mapped file I/O for large heightmaps

---

## Conclusion

Phase 2.4.1 provides a complete, extensible UI framework for sub-layer management. The architecture supports:
- Clean separation between UI and data models
- Flexible environmental influence configuration
- Easy integration with backend (Phase 2.1)
- Natural workflow for users (add/configure/preview/export)

The system is production-ready for the UI side and awaits backend implementation to unlock full functionality.
