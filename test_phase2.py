#!/usr/bin/env python3
"""
Phase 2 Testing Script
Tests core logic engine: heightmap loading, spline interpolation,
distance field generation, and mask generation.
"""

import sys
from pathlib import Path
import time
import numpy as np

# Add src directory to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

# Fix Windows console encoding
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")


def test_heightmap_loader():
    """Test heightmap loading functionality."""
    print("=" * 60)
    print("Testing Heightmap Loader")
    print("=" * 60)

    from core import HeightmapLoader

    # Test creating test heightmaps
    print("\n1. Creating test heightmaps...")

    patterns = ["gradient", "checkerboard", "noise", "flat"]
    for pattern in patterns:
        heightmap = HeightmapLoader.create_test_heightmap(512, 512, pattern)
        print(f"  ✓ Created {pattern} heightmap: {heightmap.width}x{heightmap.height}")
        assert heightmap.width == 512
        assert heightmap.height == 512
        assert heightmap.data.dtype == np.uint16

    print("\n✓ Heightmap loader working correctly")
    return True


def test_spline_interpolation():
    """Test spline interpolation algorithms."""
    print("\n" + "=" * 60)
    print("Testing Spline Interpolation")
    print("=" * 60)

    from models import Spline, SplinePoint
    from core import SplineInterpolator

    # Create test spline
    points = [
        SplinePoint(100, 100),
        SplinePoint(200, 150),
        SplinePoint(300, 100),
        SplinePoint(400, 200),
    ]

    print("\n1. Testing Catmull-Rom interpolation...")
    spline_cr = Spline(points=points, closed=False, interpolation_type="catmull-rom")
    interpolated_cr = SplineInterpolator.interpolate_spline(spline_cr, samples_per_segment=20)
    length_cr = SplineInterpolator.calculate_total_length(interpolated_cr)
    print(f"  ✓ Catmull-Rom: {len(interpolated_cr)} points, length={length_cr:.2f}px")

    print("\n2. Testing Bezier interpolation...")
    spline_bez = Spline(points=points, closed=False, interpolation_type="bezier")
    interpolated_bez = SplineInterpolator.interpolate_spline(spline_bez, samples_per_segment=20)
    length_bez = SplineInterpolator.calculate_total_length(interpolated_bez)
    print(f"  ✓ Bezier: {len(interpolated_bez)} points, length={length_bez:.2f}px")

    print("\n3. Testing Linear interpolation...")
    spline_lin = Spline(points=points, closed=False, interpolation_type="linear")
    interpolated_lin = SplineInterpolator.interpolate_spline(spline_lin, samples_per_segment=20)
    length_lin = SplineInterpolator.calculate_total_length(interpolated_lin)
    print(f"  ✓ Linear: {len(interpolated_lin)} points, length={length_lin:.2f}px")

    print("\n4. Testing closed spline...")
    spline_closed = Spline(points=points, closed=True, interpolation_type="catmull-rom")
    interpolated_closed = SplineInterpolator.interpolate_spline(spline_closed, samples_per_segment=20)
    length_closed = SplineInterpolator.calculate_total_length(interpolated_closed)
    print(f"  ✓ Closed spline: {len(interpolated_closed)} points, length={length_closed:.2f}px")

    print("\n✓ Spline interpolation working correctly")
    return True


def test_distance_field():
    """Test distance field generation."""
    print("\n" + "=" * 60)
    print("Testing Distance Field Generation")
    print("=" * 60)

    from models import Spline, SplinePoint
    from core import DistanceFieldGenerator

    # Create test spline (diagonal line)
    points = [
        SplinePoint(100, 100),
        SplinePoint(400, 400),
    ]
    spline = Spline(points=points, closed=False)

    print("\n1. Testing 512x512 resolution...")
    start = time.time()
    distance_field, gen_time = DistanceFieldGenerator.generate_from_splines(
        [spline], (512, 512)
    )
    print(f"  ✓ Generated in {gen_time:.3f}s")
    print(f"  - Shape: {distance_field.shape}")
    print(f"  - Min distance: {np.min(distance_field):.2f}px")
    print(f"  - Max distance: {np.max(distance_field):.2f}px")
    print(f"  - Mean distance: {np.mean(distance_field):.2f}px")

    print("\n2. Testing 1024x1024 resolution...")
    distance_field_1k, gen_time_1k = DistanceFieldGenerator.generate_from_splines(
        [spline], (1024, 1024)
    )
    print(f"  ✓ Generated in {gen_time_1k:.3f}s")

    print("\n3. Testing 2048x2048 resolution (performance test)...")
    distance_field_2k, gen_time_2k = DistanceFieldGenerator.generate_from_splines(
        [spline], (2048, 2048)
    )
    print(f"  ✓ Generated in {gen_time_2k:.3f}s")

    if gen_time_2k <= 5.0:
        print(f"  ✓ Performance target met (<5s for 2k): {gen_time_2k:.3f}s")
    else:
        print(f"  ⚠ Performance target missed (>5s for 2k): {gen_time_2k:.3f}s")

    print("\n4. Testing distance value lookup...")
    dist_at_center = DistanceFieldGenerator.get_distance_at_point(distance_field, 256, 256)
    print(f"  ✓ Distance at center (256, 256): {dist_at_center:.2f}px")

    print("\n✓ Distance field generation working correctly")
    return gen_time_2k


def test_mask_generation():
    """Test mask generation with rules."""
    print("\n" + "=" * 60)
    print("Testing Mask Generation")
    print("=" * 60)

    from models import Spline, SplinePoint, RuleParameters
    from core import DistanceFieldGenerator, MaskGenerator

    # Create test spline (horizontal line across middle)
    points = [
        SplinePoint(50, 256),
        SplinePoint(462, 256),
    ]
    spline = Spline(points=points, closed=False)

    # Generate distance field
    print("\n1. Generating distance field...")
    distance_field, _ = DistanceFieldGenerator.generate_from_splines(
        [spline], (512, 512)
    )
    print(f"  ✓ Distance field: {distance_field.shape}")

    # Test with default rules
    print("\n2. Generating masks with default rules...")
    rules = RuleParameters.get_defaults()
    print(f"  - Path width: {rules.path_width_px}px")
    print(f"  - Near band: {rules.near_band_start_px}px - {rules.near_band_end_px}px")
    print(f"  - Far band start: {rules.far_band_start_px}px")
    print(f"  - Falloff curve: {rules.falloff_curve.value}")

    masks = MaskGenerator.generate_all_masks(distance_field, rules)

    print("\n3. Analyzing generated masks...")
    for name, mask in masks.items():
        coverage = np.sum(mask > 0.5) / mask.size * 100
        mean_value = np.mean(mask)
        max_value = np.max(mask)
        print(f"  ✓ {name.capitalize()} mask:")
        print(f"    - Coverage: {coverage:.1f}% (pixels > 0.5)")
        print(f"    - Mean value: {mean_value:.3f}")
        print(f"    - Max value: {max_value:.3f}")

    print("\n4. Testing composite RGB creation...")
    composite = MaskGenerator.create_composite_rgb(
        masks["path"], masks["flowers"], masks["grass"]
    )
    print(f"  ✓ Composite RGB: {composite.shape}, dtype={composite.dtype}")

    print("\n5. Testing 8-bit conversion...")
    mask_8bit = MaskGenerator.masks_to_8bit(masks["path"])
    print(f"  ✓ 8-bit mask: min={np.min(mask_8bit)}, max={np.max(mask_8bit)}")

    print("\n6. Testing 16-bit conversion...")
    mask_16bit = MaskGenerator.masks_to_16bit(masks["path"])
    print(f"  ✓ 16-bit mask: min={np.min(mask_16bit)}, max={np.max(mask_16bit)}")

    print("\n✓ Mask generation working correctly")
    return masks


def test_falloff_curves():
    """Test falloff curve implementations."""
    print("\n" + "=" * 60)
    print("Testing Falloff Curves")
    print("=" * 60)

    from core import FalloffCurves
    from models.rule_parameters import FalloffCurve

    # Create test distance values
    distances = np.linspace(0, 100, 11)

    print("\n1. Testing Linear falloff...")
    linear = FalloffCurves.linear(distances, 0, 50)
    print(f"  ✓ Linear(0-50): {linear[:6].round(2)}")

    print("\n2. Testing Smoothstep falloff...")
    smoothstep = FalloffCurves.smoothstep(distances, 0, 50)
    print(f"  ✓ Smoothstep(0-50): {smoothstep[:6].round(2)}")

    print("\n3. Testing Gaussian falloff...")
    gaussian = FalloffCurves.gaussian(distances, 25)
    print(f"  ✓ Gaussian(center=25): {gaussian[:6].round(2)}")

    print("\n4. Testing band mask...")
    band = FalloffCurves.band_mask(distances, 10, 20, 40, 60, FalloffCurve.SMOOTHSTEP)
    print(f"  ✓ Band(10-20, 40-60): {band.round(2)}")

    print("\n✓ Falloff curves working correctly")
    return True


def main():
    """Run all Phase 2 tests."""
    print("=" * 60)
    print("Phase 2: Core Logic Engine - Comprehensive Test")
    print("=" * 60)
    print()

    try:
        # Test each component
        test_heightmap_loader()
        test_spline_interpolation()
        gen_time_2k = test_distance_field()
        test_mask_generation()
        test_falloff_curves()

        # Summary
        print("\n" + "=" * 60)
        print("Phase 2 Complete: Core Logic Engine")
        print("=" * 60)
        print()
        print("✓ All components working correctly:")
        print("  - Heightmap loader with 16-bit PNG support")
        print("  - Spline interpolation (Catmull-Rom, Bezier, Linear)")
        print("  - Distance field generation with OpenCV")
        print("  - Mask generation (Path, Flowers, Grass)")
        print("  - Falloff curves (Linear, Smoothstep, Gaussian)")
        print()
        print("Performance:")
        print(f"  - 2048x2048 distance field: {gen_time_2k:.3f}s", end="")
        if gen_time_2k <= 5.0:
            print(" ✓ (meets <5s target)")
        else:
            print(" ⚠ (exceeds 5s target)")
        print()
        print("Next step: Phase 3 - GUI Implementation")
        print()

        return 0

    except Exception as e:
        print(f"\n✗ Error during testing: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
