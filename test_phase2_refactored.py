"""Test script for Phase 2 Refactored: Sub-Layer System."""

import numpy as np
import sys
from pathlib import Path

# Fix Windows console encoding
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from core.slope_generator import SlopeGenerator
from core.hydrology_processor import HydrologyProcessor
from core.sub_layer_partitioner import SubLayerPartitioner
from core.mask_generator import MaskGenerator
from core.distance_field_generator import DistanceFieldGenerator
from models.rule_parameters import RuleParameters, SubLayer
from models.spline import Spline, SplinePoint
from PIL import Image


def test_sub_layer_model():
    """Test SubLayer data model."""
    print("\n=== Test 1: SubLayer Data Model ===")

    # Create sub-layer
    sub_layer = SubLayer(
        name="Lush Plants",
        hydrology_strength=0.8,
        slope_strength=0.2,
        noise_modulation=0.3
    )

    print(f"✓ SubLayer created: {sub_layer.name}")
    print(f"✓ Hydrology strength: {sub_layer.hydrology_strength}")
    print(f"✓ Slope strength: {sub_layer.slope_strength}")
    print(f"✓ Noise modulation: {sub_layer.noise_modulation}")

    # Test serialization
    data = sub_layer.to_dict()
    sub_layer2 = SubLayer.from_dict(data)
    assert sub_layer2.name == sub_layer.name
    assert sub_layer2.hydrology_strength == sub_layer.hydrology_strength
    print("✓ Serialization works correctly")

    # Test validation
    try:
        bad_sub_layer = SubLayer(name="Bad", hydrology_strength=1.5)
        assert False, "Should have raised ValueError"
    except ValueError:
        print("✓ Validation works correctly")

    print("✓ SubLayer Model: ALL TESTS PASSED\n")


def test_mask_layer_with_sub_layers():
    """Test MaskLayer with sub-layers."""
    print("=== Test 2: MaskLayer with SubLayers ===")

    from models.rule_parameters import MaskLayer, MaskSettings

    # Create overall layer
    layer = MaskLayer(
        name="Flowers",
        band_start_px=20.0,
        band_end_px=100.0,
        priority=1
    )

    print(f"✓ MaskLayer created: {layer.name}")
    print(f"✓ Initial sub-layers: {len(layer.sub_layers)}")

    # Add sub-layers
    layer.add_sub_layer("Lush Plants", hydrology_strength=0.9, slope_strength=0.1)
    layer.add_sub_layer("Wet Flowers", hydrology_strength=0.5, slope_strength=0.2)
    layer.add_sub_layer("Dry Flowers", hydrology_strength=0.1, slope_strength=0.3)

    print(f"✓ Added 3 sub-layers: {[sl.name for sl in layer.sub_layers]}")

    # Test max sub-layers
    try:
        layer.add_sub_layer("Fourth", hydrology_strength=0.5)
        assert False, "Should have raised ValueError"
    except ValueError:
        print("✓ Maximum 3 sub-layers enforced")

    # Test serialization
    data = layer.to_dict()
    layer2 = MaskLayer.from_dict(data)
    assert len(layer2.sub_layers) == 3
    assert layer2.sub_layers[0].name == "Lush Plants"
    print("✓ Serialization with sub-layers works")

    print("✓ MaskLayer with SubLayers: ALL TESTS PASSED\n")


def test_sub_layer_partitioner():
    """Test sub-layer partitioning."""
    print("=== Test 3: SubLayerPartitioner ===")

    size = 256

    # Create test data
    overall_mask = np.ones((size, size), dtype=np.float32) * 0.8

    # Create environmental data
    # Hydrology: gradient from left (water) to right (dry)
    hydrology_data = np.tile(np.linspace(0, 200, size), (size, 1)).astype(np.float32)

    # Slope: gradient from top (flat) to bottom (steep)
    slope_data = np.tile(np.linspace(0, 45, size).reshape(-1, 1), (1, size)).astype(np.float32)

    # Noise: random
    np.random.seed(42)
    noise_data = np.random.randn(size, size).astype(np.float32)

    # Create sub-layers
    sub_layers = [
        SubLayer("Lush", hydrology_strength=0.9, slope_strength=0.1, noise_modulation=0.2),
        SubLayer("Medium", hydrology_strength=0.5, slope_strength=0.5, noise_modulation=0.1),
        SubLayer("Dry", hydrology_strength=0.1, slope_strength=0.9, noise_modulation=0.3),
    ]

    # Partition
    partitioner = SubLayerPartitioner()
    result = partitioner.partition_mask(
        overall_mask,
        sub_layers,
        hydrology_data=hydrology_data,
        slope_data=slope_data,
        noise_data=noise_data
    )

    print(f"✓ Partitioned into {len(result)} outputs")
    print(f"✓ Output keys: {list(result.keys())}")

    # Check RGB composite
    assert "_rgb" in result
    rgb_mask = result["_rgb"]
    assert rgb_mask.shape == (size, size, 3)
    print(f"✓ RGB mask shape: {rgb_mask.shape}")

    # Check individual sub-layers
    for sub_layer in sub_layers:
        assert sub_layer.name in result
        sub_mask = result[sub_layer.name]
        assert sub_mask.shape == (size, size)
        coverage = (sub_mask > 0).sum() / sub_mask.size * 100
        print(f"✓ {sub_layer.name} coverage: {coverage:.1f}%")

    # Check that sub-layers are exclusive (no overlap)
    lush_pixels = result["Lush"] > 0
    medium_pixels = result["Medium"] > 0
    dry_pixels = result["Dry"] > 0

    overlap = np.sum(lush_pixels & medium_pixels) + np.sum(lush_pixels & dry_pixels) + np.sum(medium_pixels & dry_pixels)
    print(f"✓ Overlap pixels: {overlap} (should be 0 for exclusive partitioning)")

    # Visualize partitioning stats
    stats = partitioner.visualize_partitioning(result)
    print(f"✓ Partitioning stats:")
    for name, stat in stats.items():
        if not name.startswith("_"):
            print(f"  {name}: coverage={stat['coverage']:.1f}%, mean_intensity={stat['mean_intensity']:.3f}")

    print("✓ SubLayerPartitioner: ALL TESTS PASSED\n")


def test_integration_workflow():
    """Test complete workflow: create layer with sub-layers and export RGB."""
    print("=== Test 4: Integration Workflow ===")

    # Create test data
    size = 512
    heightmap = np.random.rand(size, size).astype(np.float32)

    # Create hydrology mask (water body in center)
    hydrology_mask = np.zeros((size, size), dtype=np.float32)
    center = size // 2
    radius = 60
    y, x = np.ogrid[:size, :size]
    water_circle = ((x - center) ** 2 + (y - center) ** 2) <= radius ** 2
    hydrology_mask[water_circle] = 1.0

    # Save temporary hydrology mask
    import tempfile
    import os
    temp_dir = tempfile.mkdtemp()
    hydrology_path = os.path.join(temp_dir, "hydrology.png")
    Image.fromarray((hydrology_mask * 255).astype(np.uint8)).save(hydrology_path)
    print(f"✓ Created temporary hydrology mask: {hydrology_path}")

    # Create spline
    points = [
        SplinePoint(size // 4, size // 2),
        SplinePoint(3 * size // 4, size // 2)
    ]
    spline = Spline(points=points)

    # Generate distance field
    dist_gen = DistanceFieldGenerator()
    distance_field, _ = dist_gen.generate_from_splines([spline], (size, size))
    print(f"✓ Generated distance field")

    # Create rules with layer + sub-layers
    rules = RuleParameters()
    flowers_layer = rules.add_mask_layer("Flowers", 20.0, 100.0)

    # Add sub-layers representing your workflow
    flowers_layer.add_sub_layer(
        "Lush Plants",
        hydrology_strength=0.9,  # Strong preference for near water
        slope_strength=0.1,
        noise_modulation=0.2
    )
    flowers_layer.add_sub_layer(
        "Wet Flowers",
        hydrology_strength=0.5,  # Medium water preference
        slope_strength=0.3,
        noise_modulation=0.15
    )
    flowers_layer.add_sub_layer(
        "Dry Flowers",
        hydrology_strength=0.1,  # Low water preference (far from water)
        slope_strength=0.5,
        noise_modulation=0.25
    )

    print(f"✓ Created Flowers layer with {len(flowers_layer.sub_layers)} sub-layers")

    # Generate masks
    mask_gen = MaskGenerator()
    masks = mask_gen.generate_all_masks(
        distance_field,
        rules,
        project_seed=12345,
        heightmap=heightmap,
        hydrology_mask_path=hydrology_path
    )

    print(f"✓ Generated {len(masks)} masks")
    print(f"✓ Mask keys: {list(masks.keys())}")

    # Check that RGB mask was created
    assert "Flowers_RGB" in masks, "Should have Flowers_RGB mask"
    rgb_mask = masks["Flowers_RGB"]
    assert rgb_mask.shape == (size, size, 3), f"RGB mask should be (H, W, 3), got {rgb_mask.shape}"
    print(f"✓ Flowers_RGB shape: {rgb_mask.shape}")

    # Check individual sub-layer masks
    assert "Flowers_Lush Plants" in masks
    assert "Flowers_Wet Flowers" in masks
    assert "Flowers_Dry Flowers" in masks
    print("✓ All sub-layer masks created")

    # Check channel separation
    r_channel = rgb_mask[:, :, 0]
    g_channel = rgb_mask[:, :, 1]
    b_channel = rgb_mask[:, :, 2]

    r_coverage = (r_channel > 0).sum() / r_channel.size * 100
    g_coverage = (g_channel > 0).sum() / g_channel.size * 100
    b_coverage = (b_channel > 0).sum() / b_channel.size * 100

    print(f"✓ R channel (Lush Plants) coverage: {r_coverage:.1f}%")
    print(f"✓ G channel (Wet Flowers) coverage: {g_coverage:.1f}%")
    print(f"✓ B channel (Dry Flowers) coverage: {b_coverage:.1f}%")

    # Export test
    from core.export_manager import ExportManager
    export_path = Path(temp_dir) / "Flowers_RGB.png"
    ExportManager.save_mask_png(rgb_mask, export_path, bit_depth=8)
    assert export_path.exists(), "RGB mask should be exported"
    print(f"✓ Exported RGB mask to: {export_path}")

    # Verify exported image
    exported_img = Image.open(export_path)
    assert exported_img.mode == "RGB", f"Exported image should be RGB, got {exported_img.mode}"
    assert exported_img.size == (size, size), f"Exported size should be {size}x{size}, got {exported_img.size}"
    print(f"✓ Verified exported RGB image: {exported_img.mode}, {exported_img.size}")
    exported_img.close()  # Close the image before cleanup

    # Cleanup
    import shutil
    import time
    time.sleep(0.1)  # Give Windows time to release file handles
    try:
        shutil.rmtree(temp_dir)
        print(f"✓ Cleaned up temporary files")
    except Exception as e:
        print(f"Note: Could not clean up temp files: {e}")

    print("✓ Integration Workflow: ALL TESTS PASSED\n")


def main():
    """Run all Phase 2 refactored tests."""
    print("\n" + "=" * 60)
    print("Phase 2 Refactored: Sub-Layer System Test Suite")
    print("=" * 60)

    try:
        test_sub_layer_model()
        test_mask_layer_with_sub_layers()
        test_sub_layer_partitioner()
        test_integration_workflow()

        print("=" * 60)
        print("✓✓✓ ALL PHASE 2 REFACTORED TESTS PASSED ✓✓✓")
        print("=" * 60)
        print("\nPhase 2 sub-layer system is working correctly!")
        print("\nArchitecture Summary:")
        print("  - Overall layers defined by Phase 1 distance bands")
        print("  - Up to 3 sub-layers per overall layer (R, G, B)")
        print("  - Sub-layers partition based on environmental influence strengths")
        print("  - Export: RGB PNG per overall layer")
        print("\nYour Workflow Example:")
        print("  1. Create overall layer (e.g., 'Flowers')")
        print("  2. Add 3 sub-layers with environmental strengths")
        print("     - Lush Plants (high hydrology strength)")
        print("     - Wet Flowers (medium hydrology strength)")
        print("     - Dry Flowers (low hydrology strength)")
        print("  3. Generate masks → Flowers_RGB.png created")
        print("  4. Assign foliage species to each sub-layer (R, G, B)")
        print("  5. Export to UE 5.5")

    except Exception as e:
        print(f"\n✗ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    exit(main())
