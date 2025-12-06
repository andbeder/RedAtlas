# Red Atlas Documentation

Complete documentation for the Red Atlas Procedural Foliage Mask Generator and Unreal Engine plugin.

## Quick Links

### Essential Guides
- [Main README](../README.md) - Project overview and quick start
- [QUICK_START.md](../QUICK_START.md) - Installation and first steps
- [CLAUDE.md](../CLAUDE.md) - Architecture and development guide

### UE Plugin (Start Here!)
- [UE Plugin Setup](ue_plugin/UE_PLUGIN_SETUP_GUIDE.md) - **Installation guide**
- [Parameter Iteration Workflow](ue_plugin/UE_PARAMETER_ITERATION_WORKFLOW.md) - **Tweak parameters in UE**
- [Quick Iteration Guide](ue_plugin/UE_QUICK_ITERATION_GUIDE.md) - **Fast iteration reference**

---

## Documentation Structure

### 📁 ue_plugin/
**Unreal Engine integration guides**

#### Setup & Configuration
- `UE_PLUGIN_SETUP_GUIDE.md` - Plugin installation and configuration
- `UE_INTEGRATION_GUIDE.md` - Complete integration reference
- `QUICKSTART_UE_INTEGRATION.md` - Quick setup checklist
- `UE_PLUGIN_IMPLEMENTATION_SUMMARY.md` - Technical implementation details

#### Workflows
- `UE_PARAMETER_ITERATION_WORKFLOW.md` - In-editor parameter tweaking (comprehensive)
- `UE_QUICK_ITERATION_GUIDE.md` - Quick iteration reference card
- `UE_PLUGIN_SPECIES_JSON_WORKFLOW.md` - JSON-based spawning system
- `VERIFYING_SPECIES_PARAMETERS.md` - Parameter verification guide

#### Debugging & Troubleshooting
- `UE_MESH_WARNINGS.md` - Missing mesh detection system
- `LANDSCAPE_MATERIAL_SETUP.md` - Landscape material integration
- `QUICK_START_MATERIAL.md` - Material quick start

---

### 📁 features/
**Feature documentation and guides**

#### Noise System
- `SIMPLEX_NOISE_MIGRATION.md` - Perlin → Simplex noise upgrade
- `NOISE_FEATURE_GUIDE.md` - Noise modulation system
- `FEATURE_subsaturation_supersaturation.md` - Noise headroom feature

#### UI Features
- `FEATURE_species_drag_drop_COMPLETE.md` - Drag & drop species assignment
- `FEATURE_alpha_visualization.md` - Transparent mask overlay

#### Workflows
- `WORKFLOW_spline_assignment.md` - Spline assignment workflow

---

### 📁 phase2/
**Development Phase 2 - Species library and UI improvements**

- `PHASE2_REFACTOR_SUMMARY.md` - Phase 2 refactoring overview
- `PHASE2.2_SPECIES_LIBRARY_SUMMARY.md` - Species library implementation
- `PHASE2.3_BIOME_ZONES_SUMMARY.md` - Biome zone support
- `PHASE2.4_UI_PLAN.md` - UI improvement plan
- `PHASE2.4.1_COMPLETE.md` - UI phase 4.1 completion
- `PHASE2.4.1_TESTING_GUIDE.md` - Testing guide
- `PHASE2.4.1_ARCHITECTURE.md` - Architecture details
- `PHASE2.4.1_SUMMARY.md` - Phase summary
- `PHASE2.4.1_QUICKSTART.md` - Quick start
- `PHASE2.4.2_COMPLETE.md` - UI phase 4.2 completion
- `PHASE2.4_SUMMARY.md` - Overall phase 2.4 summary

---

### 📁 phase3/
**Development Phase 3 - Intensity field system**

- `PHASE3_PLAN.md` - Phase 3 planning document
- `PHASE3_1_COMPLETE.md` - Phase 3.1 completion (intensity layers)
- `PHASE_3.3_COMPLETE.md` - Phase 3.3 completion (water distance)
- `PHASE_3.4_COMPLETE.md` - Phase 3.4 completion (altitude fields)
- `PHASE_3.5_COMPLETE.md` - Phase 3.5 completion (slope fields)
- `PHASE_3.6_TWO_STAGE_PIPELINE.md` - Two-stage pipeline architecture
- `PHASE_3.6_COMPLETE.md` - Phase 3.6 completion summary

---

### 📁 bugfixes/
**Bug documentation and resolutions**

- `BUGFIX_intensity_layer_creation.md` - Intensity layer creation fix
- `BUGFIX_mask_generator_instantiation.md` - Mask generator instantiation fix
- `BUGFIX_regenerate_and_preview.md` - Regenerate and preview fix
- `BUGFIX_distance_from_path_defaults.md` - Distance field defaults fix
- `BUGFIX_alpha_noise_sensitivity.md` - Alpha noise sensitivity fix
- `BUGFIX_water_distance_defaults.md` - Water distance defaults fix

---

### 📁 archive/
**Historical planning and session documents**

#### Planning Documents
- `requirements.md` - Original project requirements
- `implementation_plan.md` - Original implementation plan
- `phase2_requirements.md` - Phase 2 requirements
- `phase2_plan.md` - Phase 2 plan
- `ue_integration.md` - Early UE integration notes

#### Session Summaries
- `COMPLETION_SUMMARY.md` - Project completion summary
- `SESSION_SUMMARY.md` - Session notes
- `SESSION_COMPLETE.md` - Session completion markers
- `IMPLEMENTATION_SUMMARY.md` - Implementation summary
- `PHASE2.1_STATUS.md` - Phase 2.1 status
- `PHASE2.1_COMPLETE.md` - Phase 2.1 completion
- `PHASE2_PROGRESS_SUMMARY.md` - Phase 2 progress

---

## Documentation by Topic

### Getting Started
1. [Main README](../README.md) - Start here
2. [QUICK_START.md](../QUICK_START.md) - Basic usage
3. [UE Plugin Setup](ue_plugin/UE_PLUGIN_SETUP_GUIDE.md) - UE integration

### Mask Generation
1. [CLAUDE.md](../CLAUDE.md) - Architecture overview
2. [Phase 3.6 Pipeline](phase3/PHASE_3.6_TWO_STAGE_PIPELINE.md) - Two-stage system
3. [Noise System](features/SIMPLEX_NOISE_MIGRATION.md) - Simplex noise
4. [Subsaturation](features/FEATURE_subsaturation_supersaturation.md) - Noise headroom

### Species & Foliage
1. [Species Library](phase2/PHASE2.2_SPECIES_LIBRARY_SUMMARY.md) - Species system
2. [Drag & Drop](features/FEATURE_species_drag_drop_COMPLETE.md) - UI workflow
3. [JSON Workflow](ue_plugin/UE_PLUGIN_SPECIES_JSON_WORKFLOW.md) - UE spawning

### Iteration & Tweaking
1. [Parameter Iteration](ue_plugin/UE_PARAMETER_ITERATION_WORKFLOW.md) - **Full guide**
2. [Quick Iteration](ue_plugin/UE_QUICK_ITERATION_GUIDE.md) - **Quick reference**
3. [Verifying Parameters](ue_plugin/VERIFYING_SPECIES_PARAMETERS.md) - Verification

### Troubleshooting
1. [Mesh Warnings](ue_plugin/UE_MESH_WARNINGS.md) - Missing meshes
2. [Bugfixes](bugfixes/) - Bug documentation
3. [Material Setup](ue_plugin/LANDSCAPE_MATERIAL_SETUP.md) - Landscape integration

---

## Development History

### Version 3.6 (Current)
- Two-stage pipeline (intensity → threshold splitting)
- Simplex noise migration
- Parameter iteration workflow

### Version 3.5
- Species library system
- Drag & drop assignment
- UE plugin JSON workflow

### Version 3.4
- Altitude and slope fields
- Water distance fields

### Version 3.1
- Intensity layer system
- Multi-source compositing

### Version 2.4
- UI improvements
- Species editor

### Version 2.3
- Biome zones

### Version 2.2
- Species library implementation

### Version 2.1
- Noise modulation

### Version 1.0
- Initial release
- Distance-based masks

---

## Contributing

When adding new documentation:
- **UE-related:** → `ue_plugin/`
- **Features:** → `features/`
- **Bugfixes:** → `bugfixes/`
- **Planning/sessions:** → `archive/`

Keep the main README and this index updated with new documents.

---

**Last Updated:** 2025-12-05
