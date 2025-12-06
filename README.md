# Red Atlas - Procedural Foliage Mask Generator

A standalone Python application for generating procedural foliage masks from heightmaps, splines, and intensity fields for use in Unreal Engine 5.5.

![Version](https://img.shields.io/badge/version-3.6-blue)
![Python](https://img.shields.io/badge/python-3.11+-green)
![Status](https://img.shields.io/badge/status-production-brightgreen)

## Overview

Red Atlas generates foliage distribution masks based on:
- **Path splines** - User-drawn paths defining roads, trails, rivers
- **Terrain analysis** - Altitude, slope, and water proximity
- **Noise modulation** - Simplex noise for organic variation
- **Layer compositing** - Multiple intensity sources with threshold-based splitting

The output masks drive foliage spawning in the accompanying Unreal Engine 5.5 plugin.

## Quick Start

### Python Application

```bash
# Install dependencies
pip install -r requirements.txt

# Run the application
python app.py
```

### Unreal Engine Plugin

See [UE Plugin Setup Guide](docs/ue_plugin/UE_PLUGIN_SETUP_GUIDE.md) for integration instructions.

## Features

### Mask Generation
- **4 Intensity Sources:**
  - Path distance fields (Euclidean distance transform)
  - Water distance fields (from spline sets)
  - Altitude fields (normalized heightmap)
  - Slope fields (gradient magnitude)

- **Noise Modulation:**
  - Multiple Simplex noise layers per field
  - Configurable frequency (10-1000px wavelength)
  - Configurable strength (0-10.0 amplitude)
  - Deterministic seeding for reproducibility

- **Subchannel Splitting:**
  - Threshold-based layer division (2-3 subchannels per layer)
  - RGB visualization for mask preview
  - Export to separate grayscale masks or RGB composite

### Interactive Editing
- **Spline Tools:**
  - Draw, edit, delete path splines
  - Catmull-Rom, Bezier, Linear interpolation
  - Multiple spline sets (paths, water, etc.)

- **Real-time Preview:**
  - Interactive 2D viewport with zoom/pan
  - Mask overlay visualization
  - Per-layer regeneration

- **Species Management:**
  - Global species library (JSON)
  - Drag-and-drop species assignment
  - Per-assignment density multipliers

### Export
- **Mask Export:**
  - 8-bit or 16-bit grayscale PNG
  - RGB composite for visualization
  - Automatic naming (ProjectName_Mask_LayerName.png)

- **Metadata Export:**
  - Generation parameters JSON
  - Splines JSON for UE import
  - Foliage manifest (species assignments per layer)

## Project Structure

```
red-atlas/
├── src/
│   ├── models/          # Data models (Project, Heightmap, IntensityLayer, etc.)
│   ├── core/            # Mask generation engine
│   ├── gui/             # PySide6 UI components
│   └── utils/           # Configuration, helpers
├── UE_Plugin/           # Unreal Engine 5.5 plugin
│   └── RedAtlasFoliage/ # Foliage spawning system
├── docs/                # Documentation
│   ├── ue_plugin/       # UE integration guides
│   ├── features/        # Feature documentation
│   ├── phase2/          # Development phase 2 docs
│   ├── phase3/          # Development phase 3 docs
│   ├── bugfixes/        # Bugfix documentation
│   └── archive/         # Old planning docs
├── app.py               # Main application entry point
├── requirements.txt     # Python dependencies
├── CLAUDE.md            # AI assistant instructions
└── QUICK_START.md       # Quick start guide

```

## Documentation

### Getting Started
- [Quick Start Guide](QUICK_START.md) - Installation and basic usage
- [CLAUDE.md](CLAUDE.md) - Project architecture and development guide

### UE Plugin
- [UE Plugin Setup](docs/ue_plugin/UE_PLUGIN_SETUP_GUIDE.md) - Installation and configuration
- [Parameter Iteration Workflow](docs/ue_plugin/UE_PARAMETER_ITERATION_WORKFLOW.md) - Tweak parameters in UE
- [Quick Iteration Guide](docs/ue_plugin/UE_QUICK_ITERATION_GUIDE.md) - Fast iteration reference
- [Mesh Warnings](docs/ue_plugin/UE_MESH_WARNINGS.md) - Missing mesh detection
- [Landscape Material Setup](docs/ue_plugin/LANDSCAPE_MATERIAL_SETUP.md) - Material integration
- [Species JSON Workflow](docs/ue_plugin/UE_PLUGIN_SPECIES_JSON_WORKFLOW.md) - JSON-based spawning

### Features
- [Simplex Noise Migration](docs/features/SIMPLEX_NOISE_MIGRATION.md) - Perlin → Simplex upgrade
- [Alpha Visualization](docs/features/FEATURE_alpha_visualization.md) - Transparent mask overlay
- [Species Drag & Drop](docs/features/FEATURE_species_drag_drop_COMPLETE.md) - UI assignment workflow
- [Subsaturation/Supersaturation](docs/features/FEATURE_subsaturation_supersaturation.md) - Noise headroom

### Development History
- [Phase 2](docs/phase2/) - Species library, biome zones, UI improvements
- [Phase 3](docs/phase3/) - Intensity field system, two-stage pipeline
- [Bugfixes](docs/bugfixes/) - Bug documentation and resolutions
- [Archive](docs/archive/) - Historical planning documents

## Requirements

- **Python:** 3.11+
- **Dependencies:**
  - PySide6 >= 6.6.0 (Qt GUI)
  - Pillow >= 10.0.0 (Image processing)
  - opencv-python >= 4.8.0 (Distance transforms)
  - numpy >= 1.24.0 (Numerical computing)
  - scipy >= 1.11.0 (Scientific computing)
  - opensimplex >= 0.4.5 (Noise generation)
  - Shapely >= 2.0.0 (Geometry operations)

## Workflow

1. **Create Project** - Import 16-bit heightmap
2. **Draw Splines** - Paths, water features, etc.
3. **Configure Layers** - Intensity sources, noise, thresholds
4. **Assign Species** - Drag species to subchannels
5. **Preview Masks** - Real-time visualization
6. **Export** - Masks + metadata for UE
7. **Import to UE** - Load masks and regenerate foliage
8. **Iterate in UE** - Tweak parameters, export back to JSON

## Unreal Engine Integration

The UE plugin spawns foliage based on Red Atlas masks:
- **Mask-based spawning** - Grayscale intensities control density
- **JSON-driven parameters** - All settings from species_library.json
- **Additive probability** - Natural blending between mask layers
- **Poisson disk sampling** - Even distribution with configurable spacing
- **Streaming support** - Chunk-based loading for large landscapes

See [UE Plugin docs](docs/ue_plugin/) for full integration guide.

## Version History

- **3.6** - Two-stage pipeline (intensity fields + threshold splitting)
- **3.5** - Species library and drag-drop assignment
- **3.4** - Altitude and slope fields
- **3.3** - Water distance fields
- **3.1** - Intensity layer system
- **2.4** - UI polish and species editor
- **2.3** - Biome zone support
- **2.2** - Species library implementation
- **2.1** - Noise modulation system
- **1.0** - Initial release (distance-based masks)

## License

(To be determined)

## Author

Created for the Red Atlas terrain decoration workflow.

**Current Version:** 3.6
**Last Updated:** 2025-12-05
