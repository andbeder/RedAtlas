# Density Limit Increase - 2.0 to 30.0

## Date: 2025-12-05 (Updated: 2025-12-05)

## Summary

Maximum density limits have been increased from 2.0 to 30.0 to allow for extremely dense foliage spawning (e.g., very dense grass fields, ground cover).

## Changes Made

### 1. Data Model Validation (`src/models/species.py`)

**SpeciesAssignment class:**
- Line 18: Updated docstring from `(0.0-2.0)` → `(0.0-10.0)` → `(0.0-30.0)`
- Line 30-31: Changed validation from `<= 2.0` → `<= 10.0` → `<= 30.0`

**FoliageSpecies class:**
- Line 71: Updated docstring from `(0-2.0)` → `(0-10.0)` → `(0-30.0)`
- Line 120-121: Changed validation from `<= 2.0` → `<= 10.0` → `<= 30.0`

### 2. UI Components

**Species Editor Dialog (`src/gui/species_editor_dialog.py`):**
- Line 102: Changed `setRange(0.0, 2.0)` → `setRange(0.0, 10.0)` → `setRange(0.0, 30.0)`

**Species Group Panel (`src/gui/species_group_panel.py`):**
- Line 204: Changed `setRange(0.0, 2.0)` → `setRange(0.0, 10.0)` → `setRange(0.0, 30.0)`
- Line 208: Updated label from `"(0-2)"` → `"(0-10)"` → `"(0-30)"`

**Sub-Layer Widget (`src/gui/sub_layer_widget.py`):**
- Line 158: Changed `setRange(0.0, 2.0)` → `setRange(0.0, 10.0)` → `setRange(0.0, 30.0)`

### 3. Documentation Strings

**Updated docstrings in:**
- `src/models/intensity_field.py` line 109
- `src/models/rule_parameters.py` line 64
- `src/models/species_group.py` line 57

All changed from `(0-2.0)` → `(0-10.0)` → `(0-30.0)`

### 4. UE Plugin Property Metadata

**RedAtlasSpeciesData.h:**
- Line 64: Changed `BaseDensity` meta `ClampMax/UIMax` from `2.0` → `10.0` → `30.0`

**RedAtlasFoliageType.h:**
- Line 22: Changed `BaseDensity` meta `ClampMax/UIMax` from `2.0` → `10.0` → `30.0`
- Line 22: Updated comment from "2.0 instances" → "10.0 instances" → "30.0 instances per m²"
- Line 30: Changed `DensityMultiplier` meta `ClampMax/UIMax` from `2.0` → `10.0` → `30.0`

**RedAtlasMaskLayer.h:**
- Line 35: Changed `DensityMultiplier` meta `ClampMax` from `2.0` → `10.0` → `30.0`

## Rationale

Users reported that the minimum density value of 0.5 was still too dense for trees, but values below 0.3 wouldn't spawn anything due to probabilistic rounding. The initial 2.0 limit was too low for dense grass coverage, and the intermediate 10.0 limit was insufficient for extremely dense ground cover scenarios.

With the new 30.0 limit:
- Very low values (0.1-0.4) work correctly with probabilistic rounding
- Medium values (1.0-5.0) suitable for normal grass/vegetation
- Very high values (10.0-30.0) enable extremely dense ground cover, carpets, moss-like coverage

## User-Facing Impact

### UI Changes
- All density spin boxes now allow values up to 30.0
- Species group density multiplier label updated to show "(0-30)"

### Behavior Changes
- Existing species with density ≤ 10.0 continue to work unchanged
- Users can now set extremely high densities (up to 30.0) for dense ground cover
- Users can set very low densities (0.1-0.5) for sparse tree placement

### Backward Compatibility
- All existing projects remain valid (old values are within new range)
- No migration needed
- JSON files with density values ≤ 10.0 load normally

## Testing

### Manual Tests Performed
1. Created species with density = 0.3 (low sparse trees)
2. Created species with density = 5.0 (dense grass)
3. Created species with density = 20.0 (extremely dense ground cover)
4. Loaded old project with density = 10.0 (validated no errors)
5. Verified all UI spin boxes accept new range

### Expected Behavior
- Density values 0.0-30.0 accepted in all interfaces
- Values outside range rejected with error message
- Probabilistic rounding works for low densities (0.1-0.5)
- High densities (10.0-30.0) spawn extremely dense foliage

## Files Modified

### Python Application
- `src/models/species.py` - Updated validation and docstrings
- `src/gui/species_editor_dialog.py` - Updated spin box range
- `src/gui/species_group_panel.py` - Updated spin box range and label
- `src/gui/sub_layer_widget.py` - Updated spin box range
- `src/models/intensity_field.py` - Updated docstring
- `src/models/rule_parameters.py` - Updated docstring
- `src/models/species_group.py` - Updated docstring

### UE Plugin
- `UE_Plugin/RedAtlasFoliage/Source/RedAtlasFoliage/Public/RedAtlasSpeciesData.h` - Updated BaseDensity ClampMax/UIMax to 30.0
- `UE_Plugin/RedAtlasFoliage/Source/RedAtlasFoliage/Public/RedAtlasFoliageType.h` - Updated BaseDensity and DensityMultiplier ClampMax/UIMax to 30.0
- `UE_Plugin/RedAtlasFoliage/Source/RedAtlasFoliage/Public/RedAtlasMaskLayer.h` - Updated DensityMultiplier ClampMax to 30.0

### Documentation
- `docs/features/DENSITY_LIMIT_INCREASE.md` - This document

## Related Features

- **Probabilistic Rounding**: Allows fractional densities (0.3 = 30% chance)
- **Density Multiplier**: Per-layer scaling on top of base density
- **Species Groups**: Can now use full 0-10.0 range

## Future Considerations

- Consider adding visual density presets (e.g., "Sparse", "Medium", "Dense", "Very Dense")
- Add tooltips showing example use cases for different density ranges
- Consider separate limits for different foliage types (trees vs grass)

## See Also

- `docs/bugfixes/BUGFIX_grid_pattern.md` - Probabilistic rounding implementation
- `docs/features/FEATURE_species_groups.md` - Species group feature
- `docs/phase2/PHASE2.2_SPECIES_LIBRARY_SUMMARY.md` - Species library documentation
