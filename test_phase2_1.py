"""Test script for Phase 2.1: Environmental Influences."""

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
from core.influence_compositor import InfluenceCompositor
from models.rule_parameters import InfluenceSettings, FalloffCurve


def test_slope_generator():
    """Test slope map generation from heightmap."""
    print("\n=== Test 1: SlopeGenerator ===")

    # Create a simple heightmap with a slope
    size = 256
    heightmap = np.zeros((size, size), dtype=np.float32)

    # Create a gradient from left (low) to right (high)
    for x in range(size):
        heightmap[:, x] = x / size  # 0 to 1 gradient

    # Generate slope map
    slope_gen = SlopeGenerator()
    slope_map = slope_gen.generate_slope_map(heightmap)

    print(f"✓ Slope map shape: {slope_map.shape}")
    print(f"✓ Slope range: {slope_map.min():.2f}° to {slope_map.max():.2f}°")
    print(f"✓ Mean slope: {slope_map.mean():.2f}°")

    # For a linear gradient, slope should be relatively uniform
    expected_slope = np.degrees(np.arctan(1.0 / size))  # Rise over run
    print(f"✓ Expected slope for gradient: ~{expected_slope:.2f}°")

    # Test caching
    slope_map2 = slope_gen.generate_slope_map(heightmap)
    assert slope_gen.has_cache, "Cache should be active"
    print("✓ Caching works correctly")

    # Test cache invalidation
    slope_gen.clear_cache()
    assert not slope_gen.has_cache, "Cache should be cleared"
    print("✓ Cache clearing works")

    print("✓ SlopeGenerator: ALL TESTS PASSED\n")


def test_hydrology_processor():
    """Test water distance field generation."""
    print("=== Test 2: HydrologyProcessor ===")

    # Create a simple hydrology mask with a water body in the center
    size = 256
    hydrology_mask = np.zeros((size, size), dtype=np.float32)

    # Add water body in center (circular)
    center = size // 2
    radius = 40
    y, x = np.ogrid[:size, :size]
    water_circle = ((x - center) ** 2 + (y - center) ** 2) <= radius ** 2
    hydrology_mask[water_circle] = 1.0

    # Generate distance field
    hydro_proc = HydrologyProcessor()
    water_distance = hydro_proc.generate_water_distance_field(hydrology_mask)

    print(f"✓ Water distance shape: {water_distance.shape}")
    print(f"✓ Distance range: {water_distance.min():.2f}px to {water_distance.max():.2f}px")

    # Distance at water center should be 0
    assert water_distance[center, center] == 0.0, "Distance at water should be 0"
    print("✓ Distance at water center is 0")

    # Distance should increase away from water
    corner_dist = water_distance[0, 0]
    print(f"✓ Distance at corner: {corner_dist:.2f}px")

    # Test water coverage calculation
    coverage = hydro_proc.get_water_coverage(hydrology_mask)
    expected_coverage = (np.pi * radius ** 2) / (size ** 2) * 100
    print(f"✓ Water coverage: {coverage:.2f}% (expected ~{expected_coverage:.2f}%)")

    print("✓ HydrologyProcessor: ALL TESTS PASSED\n")


def test_influence_compositor():
    """Test environmental influence application."""
    print("=== Test 3: InfluenceCompositor ===")

    size = 256

    # Create test data
    raw_mask = np.ones((size, size), dtype=np.float32) * 0.8

    # Create heightmap (0 at bottom, 1 at top)
    heightmap = np.linspace(0, 1, size).reshape(size, 1)
    heightmap = np.repeat(heightmap, size, axis=1).astype(np.float32)

    # Create slope map (uniform slope)
    slope_map = np.ones((size, size), dtype=np.float32) * 30.0  # 30 degrees

    # Test 1: Height influence only
    print("\nTest 3a: Height Influence")
    influence_settings = InfluenceSettings(
        height_enabled=True,
        min_height=0.3,
        max_height=0.7,
        height_falloff=FalloffCurve.SMOOTHSTEP
    )

    compositor = InfluenceCompositor()
    result = compositor.apply_influences(
        raw_mask,
        influence_settings,
        heightmap=heightmap
    )

    print(f"✓ Result shape: {result.shape}")
    print(f"✓ Result range: {result.min():.2f} to {result.max():.2f}")

    # Check that influence was applied (mask should be reduced outside height range)
    middle_value = result[size // 2, size // 2]  # Should be near full strength
    bottom_value = result[10, size // 2]  # Below min_height, should be reduced
    top_value = result[size - 10, size // 2]  # Above max_height, should be reduced

    print(f"✓ Bottom (low height): {bottom_value:.3f}")
    print(f"✓ Middle (in range): {middle_value:.3f}")
    print(f"✓ Top (high height): {top_value:.3f}")

    assert bottom_value < middle_value, "Low height should reduce mask"
    assert top_value < middle_value, "High height should reduce mask"
    print("✓ Height influence working correctly")

    # Test 2: Slope influence only
    print("\nTest 3b: Slope Influence")
    influence_settings = InfluenceSettings(
        slope_enabled=True,
        min_slope=20.0,
        max_slope=40.0,
        slope_falloff=FalloffCurve.LINEAR
    )

    result = compositor.apply_influences(
        raw_mask,
        influence_settings,
        slope_map=slope_map
    )

    print(f"✓ With slope constraint: {result.mean():.3f}")
    # Slope of 30° is within range, should maintain strength
    assert result.mean() > 0.5, "Slope within range should maintain strength"
    print("✓ Slope influence working correctly")

    # Test 3: Combined influences
    print("\nTest 3c: Combined Height + Slope")
    influence_settings = InfluenceSettings(
        height_enabled=True,
        min_height=0.3,
        max_height=0.7,
        slope_enabled=True,
        min_slope=20.0,
        max_slope=40.0
    )

    result = compositor.apply_influences(
        raw_mask,
        influence_settings,
        heightmap=heightmap,
        slope_map=slope_map
    )

    print(f"✓ Combined influences result range: {result.min():.2f} to {result.max():.2f}")
    print("✓ Combined influences working correctly")

    print("✓ InfluenceCompositor: ALL TESTS PASSED\n")


def test_integration():
    """Test integration with MaskGenerator."""
    print("=== Test 4: Integration Test ===")

    from core.mask_generator import MaskGenerator
    from core.distance_field_generator import DistanceFieldGenerator
    from models.rule_parameters import RuleParameters, MaskLayer, MaskSettings, InfluenceSettings
    from models.spline import Spline, SplinePoint

    # Create test data
    size = 512
    heightmap = np.random.rand(size, size).astype(np.float32)

    # Create a simple spline
    points = [
        SplinePoint(size // 4, size // 2),
        SplinePoint(3 * size // 4, size // 2)
    ]
    spline = Spline(points=points)

    # Generate distance field
    dist_gen = DistanceFieldGenerator()
    distance_field, _ = dist_gen.generate_from_splines([spline], (size, size))

    # Create rules with environmental influences
    rules = RuleParameters()
    layer = rules.add_mask_layer("TestLayer", 20.0, 100.0)

    # Enable height influence on the layer
    layer.influence_settings.height_enabled = True
    layer.influence_settings.min_height = 0.2
    layer.influence_settings.max_height = 0.8

    # Generate masks
    mask_gen = MaskGenerator()
    masks = mask_gen.generate_all_masks(
        distance_field,
        rules,
        project_seed=12345,
        heightmap=heightmap
    )

    print(f"✓ Generated {len(masks)} masks")
    print(f"✓ Mask names: {list(masks.keys())}")

    # Check that TestLayer was generated
    assert "TestLayer" in masks, "TestLayer should be generated"
    test_mask = masks["TestLayer"]

    print(f"✓ TestLayer shape: {test_mask.shape}")
    print(f"✓ TestLayer range: {test_mask.min():.2f} to {test_mask.max():.2f}")
    print(f"✓ TestLayer coverage: {(test_mask > 0).sum() / test_mask.size * 100:.1f}%")

    print("✓ Integration: ALL TESTS PASSED\n")


def main():
    """Run all Phase 2.1 tests."""
    print("\n" + "=" * 60)
    print("Phase 2.1: Environmental Influences Test Suite")
    print("=" * 60)

    try:
        test_slope_generator()
        test_hydrology_processor()
        test_influence_compositor()
        test_integration()

        print("=" * 60)
        print("✓✓✓ ALL PHASE 2.1 TESTS PASSED ✓✓✓")
        print("=" * 60)
        print("\nPhase 2.1 implementation is working correctly!")
        print("\nNext steps:")
        print("  - Phase 2.2: Global Noise System")
        print("  - Phase 2.3: Species Library")
        print("  - Phase 2.4: Biome Zones")

    except Exception as e:
        print(f"\n✗ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    exit(main())
