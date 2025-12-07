"""Visual demonstration of alpha suppression."""

import numpy as np
from pathlib import Path
import sys

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from models.rule_parameters import RuleParameters, MaskLayer, MaskSettings
from core.export_manager import ExportManager


def visualize_suppression():
    """Create ASCII art visualization of alpha suppression."""

    print("=" * 70)
    print("ALPHA SUPPRESSION VISUALIZATION")
    print("=" * 70)

    # Create test masks (50x30 for ASCII visualization)
    height, width = 30, 50

    # Flowers mask: uniform 0.8 intensity
    flowers_mask = np.full((height, width), 0.8, dtype=np.float32)

    # Trees mask: 0.6 intensity in center region
    trees_mask = np.zeros((height, width), dtype=np.float32)
    trees_mask[10:20, 15:35] = 0.6

    masks = {
        "Flowers": flowers_mask,
        "Trees": trees_mask,
    }

    # Create rule parameters
    rules = RuleParameters()
    flowers_layer = MaskLayer(
        name="Flowers", band_start_px=50.0, band_end_px=150.0,
        priority=1, settings=MaskSettings(enabled=True)
    )
    trees_layer = MaskLayer(
        name="Trees", band_start_px=100.0, band_end_px=300.0,
        priority=2, settings=MaskSettings(enabled=True)
    )
    rules.custom_masks["Flowers"] = flowers_layer
    rules.custom_masks["Trees"] = trees_layer

    # Apply suppression
    suppressed = ExportManager._apply_alpha_suppression(masks, rules)

    # Visualize
    def intensity_to_char(value):
        """Convert intensity to ASCII character."""
        if value < 0.1:
            return ' '
        elif value < 0.3:
            return '.'
        elif value < 0.5:
            return '+'
        elif value < 0.7:
            return '#'
        else:
            return '@'

    print("\n1. ORIGINAL FLOWERS MASK (priority 1, intensity 0.8 everywhere)")
    print("-" * 52)
    for y in range(height):
        print("|" + "".join(intensity_to_char(flowers_mask[y, x]) for x in range(width)) + "|")
    print("-" * 52)

    print("\n2. ORIGINAL TREES MASK (priority 2, intensity 0.6 in center)")
    print("-" * 52)
    for y in range(height):
        print("|" + "".join(intensity_to_char(trees_mask[y, x]) for x in range(width)) + "|")
    print("-" * 52)

    print("\n3. SUPPRESSED FLOWERS MASK (Flowers - Trees)")
    print("   Outside tree area: 0.8 - 0.0 = 0.8 (full intensity)")
    print("   Inside tree area:  0.8 - 0.6 = 0.2 (reduced intensity)")
    print("-" * 52)
    for y in range(height):
        print("|" + "".join(intensity_to_char(suppressed["Flowers"][y, x]) for x in range(width)) + "|")
    print("-" * 52)

    print("\n4. SUPPRESSED TREES MASK (highest priority, no change)")
    print("   Trees remain at full intensity (0.6)")
    print("-" * 52)
    for y in range(height):
        print("|" + "".join(intensity_to_char(suppressed["Trees"][y, x]) for x in range(width)) + "|")
    print("-" * 52)

    print("\nLEGEND:")
    print("  ' ' = 0.0-0.1 (no intensity)")
    print("  '.' = 0.1-0.3 (low intensity)")
    print("  '+' = 0.3-0.5 (medium intensity)")
    print("  '#' = 0.5-0.7 (high intensity)")
    print("  '@' = 0.7-1.0 (full intensity)")

    print("\nINTERPRETATION:")
    print("- Flowers are FULL INTENSITY (@) outside tree area")
    print("- Flowers are REDUCED INTENSITY (+) under tree canopy")
    print("- Trees are HIGH INTENSITY (#) in their area")
    print("- This prevents flowers from appearing under trees!")

    print("\n" + "=" * 70)


if __name__ == "__main__":
    visualize_suppression()
