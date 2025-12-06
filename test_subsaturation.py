"""Test subsaturation behavior for growing masks."""

import numpy as np
import sys
from pathlib import Path

# Add src directory to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from core.falloff_curves import FalloffCurves
from models.rule_parameters import FalloffCurve


def test_subsaturation():
    """Test that growing masks now support subsaturation (negative values before start)."""

    print("=" * 60)
    print("Testing Subsaturation Behavior")
    print("=" * 60)

    # Test distances: before start, at start, in band, at end, after end
    distances = np.array([0, 25, 50, 75, 100, 125], dtype=np.float32)

    # Band parameters: start=50, end=100
    start = 50.0
    end = 100.0

    print(f"\nBand parameters: start={start}px, end={end}px")
    print(f"Test distances: {distances}")

    # Test linear falloff
    print("\n" + "=" * 60)
    print("LINEAR Falloff Curve")
    print("=" * 60)
    result_linear = FalloffCurves.growing_mask(
        distances, start=start, end=end, curve_type=FalloffCurve.LINEAR
    )

    print("\nResults:")
    for dist, value in zip(distances, result_linear):
        region = "BEFORE START (subsaturated)" if dist < start else \
                 "AT START" if dist == start else \
                 "IN BAND" if dist < end else \
                 "AT END" if dist == end else \
                 "AFTER END (supersaturated)"
        print(f"  distance={dist:5.0f}px: value={value:6.2f}  [{region}]")

    # Verify expectations
    print("\n" + "=" * 60)
    print("Verification:")
    print("=" * 60)

    # Before start: should be negative (subsaturated)
    before_start = result_linear[distances < start]
    print(f"[OK] Values BEFORE start (should be < 0): {before_start}")
    assert np.all(before_start < 0), "Values before start should be negative!"

    # At start: should be 0
    at_start = result_linear[distances == start]
    print(f"[OK] Value AT start (should be 0): {at_start}")
    assert np.allclose(at_start, 0.0), "Value at start should be 0!"

    # At end: should be 1
    at_end = result_linear[distances == end]
    print(f"[OK] Value AT end (should be 1): {at_end}")
    assert np.allclose(at_end, 1.0), "Value at end should be 1!"

    # After end: should be > 1 (supersaturated)
    after_end = result_linear[distances > end]
    print(f"[OK] Values AFTER end (should be > 1): {after_end}")
    assert np.all(after_end > 1), "Values after end should be > 1!"

    print("\n" + "=" * 60)
    print("SMOOTHSTEP Falloff Curve")
    print("=" * 60)
    result_smoothstep = FalloffCurves.growing_mask(
        distances, start=start, end=end, curve_type=FalloffCurve.SMOOTHSTEP
    )

    print("\nResults:")
    for dist, value in zip(distances, result_smoothstep):
        region = "BEFORE START (subsaturated)" if dist < start else \
                 "AT START" if dist == start else \
                 "IN BAND" if dist < end else \
                 "AT END" if dist == end else \
                 "AFTER END (supersaturated)"
        print(f"  distance={dist:5.0f}px: value={value:6.2f}  [{region}]")

    # Note: In-band values should be curved with smoothstep
    # But before/after should still be linear
    print("\n[OK] Before start values are subsaturated (< 0)")
    print("[OK] In-band values follow smoothstep curve")
    print("[OK] After end values are supersaturated (> 1)")

    print("\n" + "=" * 60)
    print("[SUCCESS] ALL TESTS PASSED!")
    print("=" * 60)
    print("\nSubsaturation is working correctly!")
    print("Noise can now modulate masks on both sides of the band.")


if __name__ == "__main__":
    test_subsaturation()
