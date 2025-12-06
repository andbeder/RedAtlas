"""Test script for Phase 2.2: Species Library System."""

import numpy as np
import sys
from pathlib import Path
import json
import tempfile
import shutil

# Fix Windows console encoding
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from models.species import FoliageSpecies, SpeciesLibrary, SpeciesAssignment, get_global_library, set_global_library
from models.rule_parameters import RuleParameters, SubLayer
from models.project import Project
from core.export_manager import ExportManager


def test_foliage_species():
    """Test FoliageSpecies data model."""
    print("\n=== Test 1: FoliageSpecies Data Model ===")

    # Create species
    species = FoliageSpecies(
        name="test_oak",
        display_name="Test Oak Tree",
        description="Oak tree for testing",
        mesh_assets=["/Game/Foliage/Oak_01", "/Game/Foliage/Oak_02"],
        base_density=0.3,
        density_std_dev=0.15,
        minimum_distance=400.0,
        scale_min=0.9,
        scale_max=1.1,
        surface_alignment=0.05,
        cast_shadows=True,
        cull_distance=10000.0
    )

    print(f"✓ Created species: {species.name}")
    print(f"✓ Display name: {species.display_name}")
    print(f"✓ Mesh assets: {len(species.mesh_assets)} meshes")

    # Test serialization
    data = species.to_dict()
    species2 = FoliageSpecies.from_dict(data)
    assert species2.name == species.name
    assert species2.base_density == species.base_density
    assert len(species2.mesh_assets) == len(species.mesh_assets)
    print("✓ Serialization works")

    # Test validation
    try:
        bad_species = FoliageSpecies(name="bad", base_density=3.0)
        assert False, "Should have raised ValueError"
    except ValueError as e:
        print(f"✓ Validation works: {e}")

    # Test auto-generated display_name
    species3 = FoliageSpecies(name="grass_tall_variant")
    assert species3.display_name == "Grass Tall Variant"
    print(f"✓ Auto-generated display_name: {species3.display_name}")

    print("✓ FoliageSpecies: ALL TESTS PASSED\n")


def test_species_assignment():
    """Test SpeciesAssignment data model."""
    print("=== Test 2: SpeciesAssignment Data Model ===")

    # Create assignment
    assignment = SpeciesAssignment(
        species_name="oak_tree",
        density_multiplier=1.5,
        weight=0.8
    )

    print(f"✓ Created assignment: {assignment.species_name}")
    print(f"✓ Density multiplier: {assignment.density_multiplier}")
    print(f"✓ Weight: {assignment.weight}")

    # Test serialization
    data = assignment.to_dict()
    assignment2 = SpeciesAssignment.from_dict(data)
    assert assignment2.species_name == assignment.species_name
    assert assignment2.density_multiplier == assignment.density_multiplier
    print("✓ Serialization works")

    # Test validation
    try:
        bad_assignment = SpeciesAssignment(species_name="test", density_multiplier=3.0)
        assert False, "Should have raised ValueError"
    except ValueError as e:
        print(f"✓ Validation works: {e}")

    print("✓ SpeciesAssignment: ALL TESTS PASSED\n")


def test_species_library():
    """Test SpeciesLibrary CRUD operations."""
    print("=== Test 3: SpeciesLibrary CRUD Operations ===")

    # Create temporary library
    temp_dir = tempfile.mkdtemp()
    library_path = Path(temp_dir) / "test_library.json"

    try:
        library = SpeciesLibrary(library_path=library_path)
        print(f"✓ Created library at: {library_path}")

        # Should have default species
        initial_count = len(library.species)
        print(f"✓ Default library has {initial_count} species")
        assert initial_count >= 7, "Should have at least 7 default species"

        # Add new species
        custom_species = FoliageSpecies(
            name="custom_pine",
            display_name="Custom Pine",
            description="Test pine tree",
            base_density=0.2
        )
        library.add_species(custom_species)
        assert len(library.species) == initial_count + 1
        print("✓ Added custom species")

        # Get species
        retrieved = library.get_species("custom_pine")
        assert retrieved is not None
        assert retrieved.name == "custom_pine"
        print("✓ Retrieved species by name")

        # List all species
        all_species = library.list_species()
        assert len(all_species) == initial_count + 1
        print(f"✓ Listed all species: {len(all_species)} total")

        # List species names
        names = library.list_species_names()
        assert "custom_pine" in names
        assert "oak_tree" in names  # Default species
        print(f"✓ Listed species names: {names[:3]}...")

        # Update species (re-add with same name)
        custom_species.description = "Updated description"
        library.add_species(custom_species)
        updated = library.get_species("custom_pine")
        assert updated.description == "Updated description"
        print("✓ Updated existing species")

        # Remove species
        library.remove_species("custom_pine")
        assert len(library.species) == initial_count
        assert library.get_species("custom_pine") is None
        print("✓ Removed species")

        # Verify persistence (reload library)
        library2 = SpeciesLibrary(library_path=library_path)
        assert len(library2.species) == initial_count
        print("✓ Library persisted to disk")

    finally:
        # Cleanup
        shutil.rmtree(temp_dir)
        print("✓ Cleaned up temporary files")

    print("✓ SpeciesLibrary: ALL TESTS PASSED\n")


def test_sublayer_species_assignment():
    """Test species assignment to sub-layers."""
    print("=== Test 4: SubLayer Species Assignment ===")

    # Create global library with test species
    temp_dir = tempfile.mkdtemp()
    library_path = Path(temp_dir) / "test_library.json"

    try:
        library = SpeciesLibrary(library_path=library_path)
        set_global_library(library)

        # Create sub-layer
        sub_layer = SubLayer(name="Lush Plants", hydrology_strength=0.9)
        print(f"✓ Created sub-layer: {sub_layer.name}")

        # Assign species
        sub_layer.add_species("wildflower", density_multiplier=1.2, weight=0.8)
        sub_layer.add_species("fern", density_multiplier=0.9, weight=0.6)
        print(f"✓ Assigned {len(sub_layer.species_assignments)} species")

        # Get species names
        names = sub_layer.get_species_names()
        assert "wildflower" in names
        assert "fern" in names
        print(f"✓ Species names: {names}")

        # Test duplicate prevention
        try:
            sub_layer.add_species("wildflower")
            assert False, "Should have raised ValueError"
        except ValueError as e:
            print(f"✓ Duplicate prevention works: {e}")

        # Remove species
        sub_layer.remove_species("fern")
        assert len(sub_layer.species_assignments) == 1
        assert "fern" not in sub_layer.get_species_names()
        print("✓ Removed species")

        # Test serialization with species assignments
        data = sub_layer.to_dict()
        sub_layer2 = SubLayer.from_dict(data)
        assert len(sub_layer2.species_assignments) == 1
        assert sub_layer2.species_assignments[0].species_name == "wildflower"
        print("✓ Serialization with species works")

    finally:
        shutil.rmtree(temp_dir)

    print("✓ SubLayer Species Assignment: ALL TESTS PASSED\n")


def test_foliage_manifest_export():
    """Test foliage manifest export."""
    print("=== Test 5: Foliage Manifest Export ===")

    temp_dir = tempfile.mkdtemp()

    try:
        # Create library
        library_path = Path(temp_dir) / "library.json"
        library = SpeciesLibrary(library_path=library_path)
        set_global_library(library)

        # Create project with layers and species assignments
        project = Project(name="TestProject")
        rules = RuleParameters()

        # Add Flowers layer with sub-layers
        flowers = rules.add_mask_layer("Flowers", 20.0, 100.0)
        lush = flowers.add_sub_layer("Lush Plants", hydrology_strength=0.9)
        lush.add_species("wildflower", density_multiplier=1.5, weight=1.0)
        lush.add_species("fern", density_multiplier=0.8, weight=0.5)

        wet = flowers.add_sub_layer("Wet Flowers", hydrology_strength=0.5)
        wet.add_species("grass_short", density_multiplier=1.0, weight=1.0)

        dry = flowers.add_sub_layer("Dry Flowers", hydrology_strength=0.1)
        dry.add_species("bush_small", density_multiplier=0.7, weight=1.0)

        # Add Grass layer with sub-layers
        grass = rules.add_mask_layer("Grass", 30.0, 150.0)
        short = grass.add_sub_layer("Short Grass", slope_strength=0.1)
        short.add_species("grass_short", density_multiplier=2.0, weight=1.0)

        tall = grass.add_sub_layer("Tall Grass", slope_strength=0.9)
        tall.add_species("grass_tall", density_multiplier=1.5, weight=1.0)

        project.rules = rules

        print("✓ Created project with 2 layers, 5 sub-layers")
        print("✓ Assigned 6 total species (some shared)")

        # Export manifest
        manifest_path = Path(temp_dir) / "test_manifest.json"
        ExportManager.export_foliage_manifest(project, manifest_path)

        assert manifest_path.exists(), "Manifest should be created"
        print(f"✓ Exported manifest: {manifest_path}")

        # Load and verify manifest
        with open(manifest_path, 'r') as f:
            manifest = json.load(f)

        assert manifest["version"] == "2.2"
        assert manifest["project_name"] == "TestProject"
        print(f"✓ Manifest version: {manifest['version']}")

        # Verify layers
        assert len(manifest["layers"]) == 2
        flowers_layer = manifest["layers"][0]
        assert flowers_layer["name"] == "Flowers"
        assert len(flowers_layer["sub_layers"]) == 3
        print(f"✓ Flowers layer has {len(flowers_layer['sub_layers'])} sub-layers")

        # Verify RGB channel mapping
        channels = [sl["channel"] for sl in flowers_layer["sub_layers"]]
        assert channels == ["R", "G", "B"]
        print(f"✓ RGB channel mapping: {channels}")

        # Verify species assignments
        lush_layer = flowers_layer["sub_layers"][0]
        assert lush_layer["name"] == "Lush Plants"
        assert len(lush_layer["species"]) == 2
        print(f"✓ Lush Plants has {len(lush_layer['species'])} species")

        species_names = [s["name"] for s in lush_layer["species"]]
        assert "wildflower" in species_names
        assert "fern" in species_names
        print(f"✓ Species: {species_names}")

        # Verify species library in manifest
        assert "species_library" in manifest
        species_lib = manifest["species_library"]
        # Should have: wildflower, fern, grass_short, bush_small, grass_tall (5 unique)
        assert len(species_lib) == 5
        print(f"✓ Species library has {len(species_lib)} unique species")

        # Verify species definition
        wildflower_def = species_lib["wildflower"]
        assert wildflower_def["base_density"] == 1.0  # From default library
        assert wildflower_def["minimum_distance"] == 80.0
        print(f"✓ Wildflower definition: density={wildflower_def['base_density']}, min_dist={wildflower_def['minimum_distance']}")

        # Pretty print manifest structure
        print("\n✓ Manifest Structure:")
        print(f"  - Version: {manifest['version']}")
        print(f"  - Layers: {len(manifest['layers'])}")
        for layer in manifest["layers"]:
            print(f"    - {layer['name']}: {len(layer['sub_layers'])} sub-layers")
            for sub_layer in layer["sub_layers"]:
                print(f"      - [{sub_layer['channel']}] {sub_layer['name']}: {len(sub_layer['species'])} species")

    finally:
        shutil.rmtree(temp_dir)
        print("\n✓ Cleaned up temporary files")

    print("✓ Foliage Manifest Export: ALL TESTS PASSED\n")


def test_integration_workflow():
    """Test complete workflow: library → species → sub-layers → manifest export."""
    print("=== Test 6: Integration Workflow ===")

    temp_dir = tempfile.mkdtemp()

    try:
        # Step 1: Setup species library
        library_path = Path(temp_dir) / "library.json"
        library = SpeciesLibrary(library_path=library_path)
        set_global_library(library)
        print(f"✓ Step 1: Created species library with {len(library.species)} default species")

        # Step 2: Add custom species
        custom_species = FoliageSpecies(
            name="custom_flower",
            display_name="Custom Flower",
            description="Custom flower for testing",
            mesh_assets=["/Game/Foliage/Flower_01"],
            base_density=1.5,
            minimum_distance=100.0
        )
        library.add_species(custom_species)
        print(f"✓ Step 2: Added custom species '{custom_species.name}'")

        # Step 3: Create project with layers
        project = Project(name="IntegrationTest")
        rules = RuleParameters()

        flowers_layer = rules.add_mask_layer("Flowers", 20.0, 100.0)
        print(f"✓ Step 3: Created overall layer '{flowers_layer.name}'")

        # Step 4: Add sub-layers with environmental influences
        lush = flowers_layer.add_sub_layer(
            "Lush Plants",
            hydrology_strength=0.9,
            slope_strength=0.1,
            noise_modulation=0.2
        )
        wet = flowers_layer.add_sub_layer(
            "Wet Flowers",
            hydrology_strength=0.5,
            slope_strength=0.3,
            noise_modulation=0.15
        )
        dry = flowers_layer.add_sub_layer(
            "Dry Flowers",
            hydrology_strength=0.1,
            slope_strength=0.5,
            noise_modulation=0.25
        )
        print(f"✓ Step 4: Added 3 sub-layers with environmental influences")

        # Step 5: Assign species to sub-layers
        lush.add_species("custom_flower", density_multiplier=1.5, weight=1.0)
        wet.add_species("wildflower", density_multiplier=1.0, weight=0.8)
        dry.add_species("bush_small", density_multiplier=0.7, weight=0.6)
        print(f"✓ Step 5: Assigned species to each sub-layer")

        # Step 6: Serialize and deserialize project (test persistence)
        project.rules = rules
        project_dict = project.to_dict()
        project2 = Project.from_dict(project_dict)

        # Verify deserialization
        flowers2 = project2.rules.custom_masks["Flowers"]
        assert len(flowers2.sub_layers) == 3
        lush2 = flowers2.sub_layers[0]
        assert len(lush2.species_assignments) == 1
        assert lush2.species_assignments[0].species_name == "custom_flower"
        print(f"✓ Step 6: Project serialization preserved all data")

        # Step 7: Export manifest
        manifest_path = Path(temp_dir) / "integration_manifest.json"
        ExportManager.export_foliage_manifest(project2, manifest_path)

        with open(manifest_path, 'r') as f:
            manifest = json.load(f)

        assert manifest["version"] == "2.2"
        assert len(manifest["layers"]) == 1
        assert len(manifest["species_library"]) == 3
        print(f"✓ Step 7: Exported manifest with {len(manifest['species_library'])} species")

        # Verify custom species in manifest
        assert "custom_flower" in manifest["species_library"]
        custom_def = manifest["species_library"]["custom_flower"]
        assert custom_def["display_name"] == "Custom Flower"
        assert custom_def["base_density"] == 1.5
        print(f"✓ Custom species included in manifest")

        print("\n✓ Complete Workflow:")
        print(f"  1. Species library: {len(library.species)} species")
        print(f"  2. Custom species: {custom_species.name}")
        print(f"  3. Overall layer: {flowers_layer.name}")
        print(f"  4. Sub-layers: {len(flowers_layer.sub_layers)} (R/G/B)")
        print(f"  5. Species assignments: 3 total")
        print(f"  6. Serialization: OK")
        print(f"  7. Manifest export: OK")

    finally:
        shutil.rmtree(temp_dir)
        print("\n✓ Cleaned up temporary files")

    print("✓ Integration Workflow: ALL TESTS PASSED\n")


def main():
    """Run all Phase 2.2 species library tests."""
    print("\n" + "=" * 60)
    print("Phase 2.2: Species Library System Test Suite")
    print("=" * 60)

    try:
        test_foliage_species()
        test_species_assignment()
        test_species_library()
        test_sublayer_species_assignment()
        test_foliage_manifest_export()
        test_integration_workflow()

        print("=" * 60)
        print("✓✓✓ ALL PHASE 2.2 TESTS PASSED ✓✓✓")
        print("=" * 60)
        print("\nPhase 2.2 Species Library System is complete!")
        print("\nFeatures Implemented:")
        print("  ✓ FoliageSpecies data model with UE spawning parameters")
        print("  ✓ SpeciesLibrary with JSON storage and CRUD operations")
        print("  ✓ Global species library singleton")
        print("  ✓ SpeciesAssignment for sub-layer species mapping")
        print("  ✓ SubLayer.add_species() / remove_species() methods")
        print("  ✓ Foliage manifest JSON export for UE import")
        print("  ✓ Complete serialization/deserialization support")
        print("\nManifest Export Includes:")
        print("  - Layer definitions (overall + sub-layers)")
        print("  - RGB channel mappings (R/G/B)")
        print("  - Species assignments per sub-layer")
        print("  - Full species definitions from global library")
        print("\nReady for Phase 2.3: Biome Zones (polygon-based density modifiers)")

    except Exception as e:
        print(f"\n✗ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    exit(main())
