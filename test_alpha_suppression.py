"""Test alpha suppression during export."""

import numpy as np
from pathlib import Path
import sys

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from models.rule_parameters import RuleParameters, MaskLayer, MaskSettings
from core.export_manager import ExportManager


def test_alpha_suppression():
    """Test that higher-priority layers suppress lower-priority layers."""

    print("Testing alpha suppression...")

    # Create test masks
    height, width = 100, 100

    # Flowers mask: uniform 0.8 intensity
    flowers_mask = np.full((height, width), 0.8, dtype=np.float32)

    # Trees mask: 0.6 intensity in center square (50x50), 0.0 elsewhere
    trees_mask = np.zeros((height, width), dtype=np.float32)
    trees_mask[25:75, 25:75] = 0.6

    # Path mask: 0.5 intensity everywhere
    path_mask = np.full((height, width), 0.5, dtype=np.float32)

    masks = {
        "Flowers": flowers_mask,
        "Trees": trees_mask,
        "path": path_mask,
    }

    # Create rule parameters with priorities
    rules = RuleParameters()

    # Add Flowers layer (priority 1)
    flowers_layer = MaskLayer(
        name="Flowers",
        band_start_px=50.0,
        band_end_px=150.0,
        priority=1,
        settings=MaskSettings(enabled=True)
    )
    rules.custom_masks["Flowers"] = flowers_layer

    # Add Trees layer (priority 2 - higher than Flowers)
    trees_layer = MaskLayer(
        name="Trees",
        band_start_px=100.0,
        band_end_px=300.0,
        priority=2,
        settings=MaskSettings(enabled=True)
    )
    rules.custom_masks["Trees"] = trees_layer

    # Apply alpha suppression
    suppressed = ExportManager._apply_alpha_suppression(masks, rules)

    # Verify results
    print("\n=== Test Results ===")

    # 1. Path mask should be suppressed everywhere (lowest priority)
    # Path gets suppressed by both Flowers (0.8) and Trees (0.6 in center)
    # Outside center: 0.5 - 0.8 = -0.3 → clamped to 0.0
    # Inside center: 0.5 - 0.8 - 0.6 → still clamped to 0.0
    path_outside_center = suppressed["path"][0, 0]
    path_inside_center = suppressed["path"][50, 50]
    print(f"Path mask (should be ~0.0 everywhere):")
    print(f"  Outside center: {path_outside_center:.3f}")
    print(f"  Inside center: {path_inside_center:.3f}")
    assert path_outside_center < 0.01, "Path should be suppressed outside center"
    assert path_inside_center < 0.01, "Path should be suppressed inside center"

    # 2. Flowers mask should be suppressed where Trees exist
    # Outside center square: 0.8 - 0.0 = 0.8
    # Inside center square: 0.8 - 0.6 = 0.2
    flowers_outside_center = suppressed["Flowers"][0, 0]
    flowers_inside_center = suppressed["Flowers"][50, 50]
    print(f"\nFlowers mask (suppressed by Trees in center):")
    print(f"  Outside center (50, 50): {flowers_outside_center:.3f} (expected ~0.80)")
    print(f"  Inside center (50, 50): {flowers_inside_center:.3f} (expected ~0.20)")
    assert abs(flowers_outside_center - 0.8) < 0.01, "Flowers should be 0.8 outside center"
    assert abs(flowers_inside_center - 0.2) < 0.01, "Flowers should be 0.2 inside center (suppressed by Trees)"

    # 3. Trees mask should remain unchanged (highest priority)
    trees_outside_center = suppressed["Trees"][0, 0]
    trees_inside_center = suppressed["Trees"][50, 50]
    print(f"\nTrees mask (highest priority, no suppression):")
    print(f"  Outside center: {trees_outside_center:.3f} (expected 0.00)")
    print(f"  Inside center: {trees_inside_center:.3f} (expected 0.60)")
    assert abs(trees_outside_center - 0.0) < 0.01, "Trees should be 0.0 outside center"
    assert abs(trees_inside_center - 0.6) < 0.01, "Trees should be 0.6 inside center"

    print("\n[PASS] All tests passed!")
    print("\nVisualization:")
    print("- Flowers would be full intensity (0.8) outside tree area")
    print("- Flowers would be reduced (0.2) under tree canopy")
    print("- Trees would be full intensity (0.6) in their area")
    print("- Path would be completely suppressed by both layers")


if __name__ == "__main__":
    test_alpha_suppression()
