"""Test script for Phase 2.3: Biome Zones System."""

import numpy as np
import sys
from pathlib import Path
import uuid
import tempfile
import shutil

# Fix Windows console encoding
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from models.biome_zone import BiomeZone, BiomeZoneModifier, BiomeZoneLayer
from models.project import Project
from models.rule_parameters import RuleParameters
from models.spline import Spline, SplinePoint
from core.biome_mask_generator import BiomeMaskGenerator
from core.mask_generator import MaskGenerator
from core.distance_field_generator import DistanceFieldGenerator
from core.export_manager import ExportManager


def test_biome_zone_modifier():
    """Test BiomeZoneModifier data model."""
    print("\n=== Test 1: BiomeZoneModifier Data Model ===")

    # Create modifier
    modifier = BiomeZoneModifier(
        density_multiplier=1.5,
        layer_overrides={"Flowers": 2.0, "Grass": 0.5},
        disabled_layers=["Trees"]
    )

    print(f"✓ Created modifier")
    print(f"✓ Global density: {modifier.density_multiplier}")
    print(f"✓ Layer overrides: {modifier.layer_overrides}")
    print(f"✓ Disabled layers: {modifier.disabled_layers}")

    # Test serialization
    data = modifier.to_dict()
    modifier2 = BiomeZoneModifier.from_dict(data)
    assert modifier2.density_multiplier == modifier.density_multiplier
    assert modifier2.layer_overrides == modifier.layer_overrides
    print("✓ Serialization works")

    # Test validation
    try:
        bad_modifier = BiomeZoneModifier(density_multiplier=10.0)
        assert False, "Should have raised ValueError"
    except ValueError as e:
        print(f"✓ Validation works: {e}")

    print("✓ BiomeZoneModifier: ALL TESTS PASSED\n")


def test_biome_zone():
    """Test BiomeZone data model."""
    print("=== Test 2: BiomeZone Data Model ===")

    # Create zone
    zone_id = str(uuid.uuid4())
    zone = BiomeZone(
        id=zone_id,
        name="Dense Forest",
        vertices=[(100, 100), (200, 100), (200, 200), (100, 200)],
        priority=5,
        color=(50, 150, 50)
    )

    print(f"✓ Created zone: {zone.name}")
    print(f"✓ Vertices: {len(zone.vertices)}")
    print(f"✓ Priority: {zone.priority}")
    print(f"✓ Color: {zone.color}")

    # Test is_valid
    assert zone.is_valid()
    print("✓ Zone is valid (≥3 vertices)")

    # Test bounds
    bounds = zone.get_bounds()
    assert bounds == (100, 100, 200, 200)
    print(f"✓ Bounds: {bounds}")

    # Test vertex operations
    zone.add_vertex(250, 150)
    assert len(zone.vertices) == 5
    print("✓ Added vertex")

    zone.move_vertex(4, 260, 160)
    assert zone.vertices[4] == (260, 160)
    print("✓ Moved vertex")

    zone.remove_vertex(4)
    assert len(zone.vertices) == 4
    print("✓ Removed vertex")

    # Test serialization
    data = zone.to_dict()
    zone2 = BiomeZone.from_dict(data)
    assert zone2.id == zone.id
    assert zone2.name == zone.name
    assert len(zone2.vertices) == len(zone.vertices)
    print("✓ Serialization works")

    print("✓ BiomeZone: ALL TESTS PASSED\n")


def test_biome_zone_layer():
    """Test BiomeZoneLayer collection."""
    print("=== Test 3: BiomeZoneLayer Collection ===")

    layer = BiomeZoneLayer()
    print("✓ Created BiomeZoneLayer")

    # Add zones
    zone1 = BiomeZone(
        id=str(uuid.uuid4()),
        name="Forest",
        vertices=[(100, 100), (300, 100), (300, 300), (100, 300)],
        priority=1
    )
    zone2 = BiomeZone(
        id=str(uuid.uuid4()),
        name="Desert",
        vertices=[(400, 400), (600, 400), (600, 600), (400, 600)],
        priority=2
    )

    layer.add_zone(zone1)
    layer.add_zone(zone2)
    assert len(layer.zones) == 2
    print(f"✓ Added 2 zones: {[z.name for z in layer.list_zones()]}")

    # Test sorted by priority
    sorted_zones = layer.get_sorted_zones()
    assert sorted_zones[0].name == "Forest"  # Lower priority first
    assert sorted_zones[1].name == "Desert"
    print("✓ Zones sorted by priority")

    # Test get zone
    retrieved = layer.get_zone(zone1.id)
    assert retrieved.name == "Forest"
    print("✓ Retrieved zone by ID")

    # Test remove zone
    layer.remove_zone(zone2.id)
    assert len(layer.zones) == 1
    print("✓ Removed zone")

    # Test serialization
    data = layer.to_dict()
    layer2 = BiomeZoneLayer.from_dict(data)
    assert len(layer2.zones) == 1
    print("✓ Serialization works")

    # Test JSON file save/load
    temp_dir = tempfile.mkdtemp()
    try:
        json_path = Path(temp_dir) / "zones.json"
        layer.save_json(json_path)
        assert json_path.exists()
        print(f"✓ Saved to JSON: {json_path}")

        layer3 = BiomeZoneLayer.load_json(json_path)
        assert len(layer3.zones) == 1
        print("✓ Loaded from JSON")

    finally:
        shutil.rmtree(temp_dir)

    print("✓ BiomeZoneLayer: ALL TESTS PASSED\n")


def test_biome_mask_rasterization():
    """Test biome zone rasterization."""
    print("=== Test 4: Biome Mask Rasterization ===")

    size = 512
    resolution = (size, size)

    # Create biome zones
    layer = BiomeZoneLayer()

    # Zone 1: Forest (lower left quadrant)
    forest = BiomeZone(
        id=str(uuid.uuid4()),
        name="Forest",
        vertices=[(0, size//2), (size//2, size//2), (size//2, size), (0, size)],
        priority=1,
        color=(50, 150, 50)
    )
    forest.modifiers.density_multiplier = 2.0

    # Zone 2: Desert (upper right quadrant, higher priority)
    desert = BiomeZone(
        id=str(uuid.uuid4()),
        name="Desert",
        vertices=[(size//2, 0), (size, 0), (size, size//2), (size//2, size//2)],
        priority=2,
        color=(200, 180, 100)
    )
    desert.modifiers.density_multiplier = 0.5

    layer.add_zone(forest)
    layer.add_zone(desert)
    print(f"✓ Created 2 zones: Forest (priority={forest.priority}), Desert (priority={desert.priority})")

    # Rasterize
    result = BiomeMaskGenerator.rasterize_zones(layer, resolution)

    zone_id_mask = result["zone_id_mask"]
    density_mask = result["density_mask"]
    zone_lookup = result["zone_lookup"]

    print(f"✓ Rasterized zones")
    print(f"✓ Zone lookup: {zone_lookup}")

    # Check shapes
    assert zone_id_mask.shape == (size, size)
    assert density_mask.shape == (size, size)
    print(f"✓ Mask shapes: {zone_id_mask.shape}")

    # Check zone coverage
    forest_pixels = (zone_id_mask == zone_lookup[forest.id])
    desert_pixels = (zone_id_mask == zone_lookup[desert.id])
    no_zone_pixels = (zone_id_mask == 0)

    forest_count = forest_pixels.sum()
    desert_count = desert_pixels.sum()
    no_zone_count = no_zone_pixels.sum()

    print(f"✓ Forest pixels: {forest_count} ({forest_count/(size*size)*100:.1f}%)")
    print(f"✓ Desert pixels: {desert_count} ({desert_count/(size*size)*100:.1f}%)")
    print(f"✓ No zone pixels: {no_zone_count} ({no_zone_count/(size*size)*100:.1f}%)")

    # Check density values
    assert np.all(density_mask[forest_pixels] == 2.0)
    assert np.all(density_mask[desert_pixels] == 0.5)
    assert np.all(density_mask[no_zone_pixels] == 1.0)
    print("✓ Density values correct")

    # Test statistics
    stats = BiomeMaskGenerator.get_zone_statistics(zone_id_mask, layer, zone_lookup)
    assert "Forest" in stats
    assert "Desert" in stats
    print(f"✓ Statistics:")
    for name, stat in stats.items():
        print(f"  {name}: {stat['coverage_percent']:.1f}% coverage, density={stat['density_multiplier']}")

    print("✓ Biome Mask Rasterization: ALL TESTS PASSED\n")


def test_zone_modifiers_on_layer():
    """Test applying zone modifiers to a mask layer."""
    print("=== Test 5: Zone Modifiers on Layer ===")

    size = 256

    # Create test layer mask
    layer_mask = np.ones((size, size), dtype=np.float32) * 0.8

    # Create biome zone
    layer = BiomeZoneLayer()
    zone = BiomeZone(
        id=str(uuid.uuid4()),
        name="Dense Area",
        vertices=[(size//4, size//4), (3*size//4, size//4), (3*size//4, 3*size//4), (size//4, 3*size//4)],
        priority=1
    )
    zone.modifiers.density_multiplier = 2.0
    zone.modifiers.layer_overrides["Flowers"] = 3.0
    zone.modifiers.disabled_layers.append("Grass")
    layer.add_zone(zone)

    # Rasterize
    result = BiomeMaskGenerator.rasterize_zones(layer, (size, size))
    zone_id_mask = result["zone_id_mask"]
    zone_lookup = result["zone_lookup"]

    # Apply modifiers to Flowers layer
    flowers_modified = BiomeMaskGenerator.apply_zone_modifiers_to_layer(
        layer_mask.copy(),
        "Flowers",
        zone_id_mask,
        layer,
        zone_lookup
    )

    # Apply modifiers to Grass layer (disabled)
    grass_modified = BiomeMaskGenerator.apply_zone_modifiers_to_layer(
        layer_mask.copy(),
        "Grass",
        zone_id_mask,
        layer,
        zone_lookup
    )

    # Check Flowers layer (should be multiplied by 3.0 in zone, but clipped to 1.0)
    zone_pixels = (zone_id_mask == zone_lookup[zone.id])
    # 0.8 * 3.0 = 2.4, but clipped to 1.0
    assert np.allclose(flowers_modified[zone_pixels], 1.0, atol=0.01)
    print(f"✓ Flowers layer multiplied by 3.0 in zone (clipped to 1.0)")

    # Check Grass layer (should be 0 in zone)
    assert np.all(grass_modified[zone_pixels] == 0.0)
    print(f"✓ Grass layer disabled in zone")

    # Check outside zone (should be unchanged)
    outside_pixels = ~zone_pixels
    assert np.allclose(flowers_modified[outside_pixels], 0.8, atol=0.01)
    print(f"✓ Outside zone unchanged")

    print("✓ Zone Modifiers on Layer: ALL TESTS PASSED\n")


def test_integration_with_mask_generation():
    """Test biome zones integrated with mask generation."""
    print("=== Test 6: Integration with Mask Generation ===")

    size = 512

    # Create project with zones
    project = Project(name="BiomeTest")

    # Create spline
    points = [
        SplinePoint(size//4, size//2),
        SplinePoint(3*size//4, size//2)
    ]
    spline = Spline(points=points)

    # Generate distance field
    dist_gen = DistanceFieldGenerator()
    distance_field, _ = dist_gen.generate_from_splines([spline], (size, size))
    print("✓ Generated distance field")

    # Create rules with layers
    rules = RuleParameters()
    flowers = rules.add_mask_layer("Flowers", 20.0, 100.0)
    grass = rules.add_mask_layer("Grass", 30.0, 150.0)
    print("✓ Created 2 mask layers")

    # Create biome zones
    # Zone 1: Dense area (upper half)
    dense_zone = BiomeZone(
        id=str(uuid.uuid4()),
        name="Dense Area",
        vertices=[(0, 0), (size, 0), (size, size//2), (0, size//2)],
        priority=1,
        color=(100, 200, 100)
    )
    dense_zone.modifiers.density_multiplier = 2.0

    # Zone 2: Sparse area (lower half, higher priority)
    sparse_zone = BiomeZone(
        id=str(uuid.uuid4()),
        name="Sparse Area",
        vertices=[(0, size//2), (size, size//2), (size, size), (0, size)],
        priority=2,
        color=(200, 100, 100)
    )
    sparse_zone.modifiers.density_multiplier = 0.3
    sparse_zone.modifiers.disabled_layers.append("Grass")

    project.biome_zones.add_zone(dense_zone)
    project.biome_zones.add_zone(sparse_zone)
    print(f"✓ Created 2 biome zones")

    # Generate masks with biome zones
    mask_gen = MaskGenerator()
    masks = mask_gen.generate_all_masks(
        distance_field,
        rules,
        project_seed=12345,
        biome_zones=project.biome_zones
    )

    print(f"✓ Generated masks: {list(masks.keys())}")

    # Check biome masks present
    assert "_biome_zone_id" in masks
    assert "_biome_density" in masks
    print("✓ Biome masks generated")

    # Check Flowers layer
    assert "Flowers" in masks
    flowers_mask = masks["Flowers"]
    assert flowers_mask.shape == (size, size)
    print(f"✓ Flowers mask: {flowers_mask.shape}")

    # Check Grass layer
    assert "Grass" in masks
    grass_mask = masks["Grass"]

    # Verify sparse zone disabled Grass
    zone_id_mask = masks["_biome_zone_id"]
    zone_lookup = {}
    for i, zone in enumerate([dense_zone, sparse_zone]):
        zone_lookup[zone.id] = i + 1

    sparse_pixels = (zone_id_mask == zone_lookup[sparse_zone.id])
    grass_in_sparse = grass_mask[sparse_pixels]
    assert np.all(grass_in_sparse == 0.0)
    print("✓ Grass disabled in sparse zone")

    print("✓ Integration with Mask Generation: ALL TESTS PASSED\n")


def test_export_with_biome_zones():
    """Test export with biome zones."""
    print("=== Test 7: Export with Biome Zones ===")

    temp_dir = tempfile.mkdtemp()

    try:
        size = 256

        # Create project
        project = Project(name="BiomeExportTest")

        # Create simple distance field
        distance_field = np.ones((size, size), dtype=np.float32) * 50.0

        # Create rules
        rules = RuleParameters()
        flowers = rules.add_mask_layer("Flowers", 20.0, 100.0)
        project.rules = rules

        # Create biome zone
        zone = BiomeZone(
            id=str(uuid.uuid4()),
            name="Test Zone",
            vertices=[(0, 0), (size, 0), (size, size), (0, size)],
            priority=1,
            color=(150, 150, 150)
        )
        zone.modifiers.density_multiplier = 1.5
        project.biome_zones.add_zone(zone)

        # Generate masks
        mask_gen = MaskGenerator()
        masks = mask_gen.generate_all_masks(
            distance_field,
            rules,
            biome_zones=project.biome_zones
        )
        print("✓ Generated masks")

        # Export
        export_dir = Path(temp_dir)
        exported_files, metadata_path = ExportManager.export_masks(
            project,
            masks,
            export_dir,
            bit_depth=8
        )

        print(f"✓ Exported {len(exported_files)} files")

        # Check BiomeZones.png was exported
        biome_file = f"{project.name}_BiomeZones.png"
        assert biome_file in exported_files
        print(f"✓ Biome zone visualization exported: {biome_file}")

        # Check file exists
        biome_path = export_dir / biome_file
        assert biome_path.exists()
        print(f"✓ File exists: {biome_path}")

        # Check manifest includes biome zones
        manifest_path = export_dir / f"{project.name}_foliage_manifest.json"
        assert manifest_path.exists()

        import json
        with open(manifest_path, 'r') as f:
            manifest = json.load(f)

        assert manifest["version"] == "2.3"
        assert "biome_zones" in manifest
        assert len(manifest["biome_zones"]) == 1
        assert manifest["biome_zones"][0]["name"] == "Test Zone"
        assert manifest["biome_zones"][0]["density_multiplier"] == 1.5
        print("✓ Manifest includes biome zone info")

    finally:
        shutil.rmtree(temp_dir)
        print("✓ Cleaned up")

    print("✓ Export with Biome Zones: ALL TESTS PASSED\n")


def main():
    """Run all Phase 2.3 biome zone tests."""
    print("\n" + "=" * 60)
    print("Phase 2.3: Biome Zones System Test Suite")
    print("=" * 60)

    try:
        test_biome_zone_modifier()
        test_biome_zone()
        test_biome_zone_layer()
        test_biome_mask_rasterization()
        test_zone_modifiers_on_layer()
        test_integration_with_mask_generation()
        test_export_with_biome_zones()

        print("=" * 60)
        print("✓✓✓ ALL PHASE 2.3 TESTS PASSED ✓✓✓")
        print("=" * 60)
        print("\nPhase 2.3 Biome Zones System is complete!")
        print("\nFeatures Implemented:")
        print("  ✓ BiomeZone data model with polygon vertices")
        print("  ✓ BiomeZoneModifier with density multipliers")
        print("  ✓ BiomeZoneLayer collection with priority system")
        print("  ✓ Polygon rasterization with cv2.fillPoly")
        print("  ✓ Priority-based zone overlap resolution")
        print("  ✓ Per-layer density overrides")
        print("  ✓ Layer enable/disable per zone")
        print("  ✓ Integration with mask generation")
        print("  ✓ Biome zone visualization export")
        print("  ✓ Manifest export with zone definitions")
        print("\nReady for Phase 2.4: UI Implementation")

    except Exception as e:
        print(f"\n✗ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    exit(main())
