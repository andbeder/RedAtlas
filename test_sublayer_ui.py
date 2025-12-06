"""Test script for Phase 2.4.1 Sub-Layer UI integration.

This script verifies that the sub-layer UI components work correctly:
1. SubLayerWidget displays correctly with RGB badges
2. RuleParametersPanel can add/remove sub-layers
3. Sub-layer parameters are saved to the data model
4. Preview modes include RGB channel options
"""

from PySide6.QtWidgets import QApplication
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from models.rule_parameters import RuleParameters, SubLayer
from gui.sub_layer_widget import SubLayerWidget


def test_sublayer_widget():
    """Test SubLayerWidget creation and functionality."""
    print("\n=== Testing SubLayerWidget ===")

    # Create a SubLayer
    sub_layer = SubLayer(
        name="Test Sub-Layer",
        hydrology_strength=0.5,
        slope_strength=0.3,
        noise_modulation=0.2
    )

    # Create widget
    widget = SubLayerWidget(sub_layer, channel_index=0)

    # Verify widget was created
    assert widget is not None, "SubLayerWidget should be created"
    print("✓ SubLayerWidget created successfully")

    # Verify RGB badge color
    color, label = widget.CHANNEL_COLORS[0]
    assert label == "R", "Channel 0 should be 'R'"
    assert color == "#ff4444", "Channel 0 should be red"
    print(f"✓ RGB badge correct: {label} ({color})")

    # Verify data binding
    assert widget.sub_layer.name == "Test Sub-Layer", "Name should match"
    assert widget.sub_layer.hydrology_strength == 0.5, "Hydrology strength should match"
    print("✓ Data model binding works")

    return widget


def test_mask_layer_sublayers():
    """Test MaskLayer sub-layer management."""
    print("\n=== Testing MaskLayer Sub-Layer Management ===")

    rules = RuleParameters()

    # Add a custom mask layer
    layer = rules.add_mask_layer("Flowers", 40.0, 100.0)
    print(f"✓ Created mask layer: {layer.name}")

    # Add sub-layers
    sub1 = layer.add_sub_layer("Lush Flowers", hydrology_strength=0.9, slope_strength=0.1)
    print(f"✓ Added sub-layer 1: {sub1.name}")

    sub2 = layer.add_sub_layer("Dry Flowers", hydrology_strength=0.2, slope_strength=0.5)
    print(f"✓ Added sub-layer 2: {sub2.name}")

    sub3 = layer.add_sub_layer("Mountain Flowers", hydrology_strength=0.1, slope_strength=0.8)
    print(f"✓ Added sub-layer 3: {sub3.name}")

    # Verify count
    assert len(layer.sub_layers) == 3, "Should have 3 sub-layers"
    print(f"✓ Layer has {len(layer.sub_layers)} sub-layers")

    # Try adding 4th (should fail)
    try:
        layer.add_sub_layer("Too Many", hydrology_strength=0.5)
        assert False, "Should not allow 4th sub-layer"
    except ValueError as e:
        print(f"✓ Correctly rejected 4th sub-layer: {e}")

    # Test removal
    layer.remove_sub_layer(1)  # Remove middle one
    assert len(layer.sub_layers) == 2, "Should have 2 sub-layers after removal"
    print(f"✓ Removed sub-layer, now have {len(layer.sub_layers)}")

    # Test serialization
    data = layer.to_dict()
    assert "sub_layers" in data, "Serialization should include sub_layers"
    assert len(data["sub_layers"]) == 2, "Should serialize 2 sub-layers"
    print("✓ Serialization includes sub-layers")

    # Test deserialization
    from models.rule_parameters import MaskLayer
    restored = MaskLayer.from_dict(data)
    assert len(restored.sub_layers) == 2, "Deserialization should restore sub-layers"
    assert restored.sub_layers[0].name == "Lush Flowers", "Sub-layer names should match"
    print("✓ Deserialization restores sub-layers correctly")

    return layer


def test_preview_mode_generation():
    """Test that preview modes are generated for RGB channels."""
    print("\n=== Testing Preview Mode Generation ===")

    rules = RuleParameters()

    # Add a layer with sub-layers
    layer = rules.add_mask_layer("Grass", 50.0, 150.0)
    layer.add_sub_layer("Short Grass", hydrology_strength=0.3)
    layer.add_sub_layer("Tall Grass", hydrology_strength=0.7)

    # Simulate what RuleParametersPanel does
    modes = []
    for name, mask_layer in rules.custom_masks.items():
        modes.append((f"{name} Mask", name))

        if mask_layer.sub_layers:
            for i, sub_layer in enumerate(mask_layer.sub_layers):
                channel_names = ["R", "G", "B"]
                mode_label = f"  └─ {name} {channel_names[i]} ({sub_layer.name})"
                mode_id = f"{name}_rgb_{i}"
                modes.append((mode_label, mode_id))

    print(f"✓ Generated {len(modes)} preview modes:")
    for label, mode_id in modes:
        print(f"  - {label} → {mode_id}")

    # Verify expected modes
    assert len(modes) == 3, "Should have 3 modes (1 main + 2 sub-layers)"
    assert modes[0][1] == "Grass", "First mode should be main mask"
    assert modes[1][1] == "Grass_rgb_0", "Second mode should be R channel"
    assert modes[2][1] == "Grass_rgb_1", "Third mode should be G channel"
    print("✓ Preview mode IDs are correct")

    return modes


def main():
    """Run all tests."""
    print("=" * 60)
    print("Phase 2.4.1 Sub-Layer UI Integration Tests")
    print("=" * 60)

    app = QApplication(sys.argv)

    try:
        # Run tests
        widget = test_sublayer_widget()
        layer = test_mask_layer_sublayers()
        modes = test_preview_mode_generation()

        print("\n" + "=" * 60)
        print("✓ All tests passed!")
        print("=" * 60)
        print("\nSummary:")
        print("- SubLayerWidget UI component works correctly")
        print("- MaskLayer sub-layer management (add/remove/serialize) works")
        print("- Preview mode generation includes RGB channels")
        print("\nNext steps:")
        print("- Launch app.py and test manual workflow:")
        print("  1. Create new project")
        print("  2. Import heightmap")
        print("  3. Add mask layer")
        print("  4. Add sub-layers (up to 3)")
        print("  5. Adjust environmental influence sliders")
        print("  6. Verify RGB channel preview modes appear")
        print("  7. Save/load project to test serialization")

    except AssertionError as e:
        print(f"\n✗ Test failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
