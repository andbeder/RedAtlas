"""Test the Perlin noise feature with different frequencies and scales."""

import numpy as np
from pathlib import Path
import sys
import os

# Configure console for UTF-8 on Windows
if os.name == 'nt':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except:
        pass

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from models.rule_parameters import RuleParameters, MaskSettings
from core.mask_generator import MaskGenerator
from core.noise_generator import PerlinNoise
from PIL import Image


def save_test_image(mask: np.ndarray, filename: str):
    """Save a mask as 8-bit PNG for visual inspection."""
    output_dir = Path(__file__).parent / "test_noise_output"
    output_dir.mkdir(exist_ok=True)

    img_8bit = MaskGenerator.masks_to_8bit(mask)
    img = Image.fromarray(img_8bit, mode='L')
    img.save(output_dir / filename)
    print(f"  Saved: {filename}")


def test_basic_noise_generation():
    """Test basic Perlin noise generation."""
    print("\n=== Test 1: Basic Noise Generation ===")

    # Generate noise at different frequencies
    frequencies = [1.0, 4.0, 10.0, 20.0]

    for freq in frequencies:
        noise = PerlinNoise.generate(512, 512, frequency=freq, seed=42)

        # Check properties
        assert noise.shape == (512, 512), f"Wrong shape for frequency {freq}"
        assert noise.dtype == np.float32, f"Wrong dtype for frequency {freq}"
        assert 0.0 <= noise.min() <= 1.0, f"Noise values out of range for frequency {freq}"
        assert 0.0 <= noise.max() <= 1.0, f"Noise values out of range for frequency {freq}"

        save_test_image(noise, f"noise_freq_{freq:.1f}.png")
        print(f"  Frequency {freq:.1f}: min={noise.min():.3f}, max={noise.max():.3f}, mean={noise.mean():.3f}")

    print("✓ Basic noise generation works correctly")


def test_noise_modulation_on_masks():
    """Test noise modulation applied to masks."""
    print("\n=== Test 2: Noise Modulation on Masks ===")

    # Create a simple gradient mask for testing
    size = 512
    gradient = np.linspace(0, 1, size).reshape(1, -1)
    gradient = np.repeat(gradient, size, axis=0).astype(np.float32)

    # Test different noise scales
    scales = [0.0, 0.1, 0.3, 0.5, 0.8, 1.0]

    for scale in scales:
        modulated = PerlinNoise.apply_to_mask(
            gradient.copy(),
            frequency=4.0,
            scale=scale,
            seed=42
        )

        # Check properties
        assert modulated.shape == gradient.shape, f"Shape changed for scale {scale}"
        assert modulated.dtype == np.float32, f"Wrong dtype for scale {scale}"
        assert 0.0 <= modulated.min() <= 1.0, f"Values out of range for scale {scale}"
        assert 0.0 <= modulated.max() <= 1.0, f"Values out of range for scale {scale}"

        # At scale=0, should be identical to original
        if scale == 0.0:
            assert np.allclose(modulated, gradient), "Scale 0.0 should not modify mask"

        save_test_image(modulated, f"modulated_scale_{scale:.1f}.png")
        print(f"  Scale {scale:.1f}: min={modulated.min():.3f}, max={modulated.max():.3f}, diff from original={np.abs(modulated - gradient).mean():.3f}")

    print("✓ Noise modulation works correctly")


def test_mask_generation_with_noise():
    """Test full mask generation pipeline with noise settings."""
    print("\n=== Test 3: Mask Generation with Noise ===")

    # Create a simple distance field (circular pattern)
    size = 512
    center = size // 2
    y, x = np.ogrid[:size, :size]
    distance_field = np.sqrt((x - center)**2 + (y - center)**2).astype(np.float32)

    # Test configurations
    test_configs = [
        ("no_noise", False, 4.0, 0.3),
        ("noise_low_freq", True, 1.0, 0.5),
        ("noise_medium_freq", True, 4.0, 0.5),
        ("noise_high_freq", True, 10.0, 0.5),
        ("noise_low_scale", True, 4.0, 0.1),
        ("noise_high_scale", True, 4.0, 0.8),
    ]

    for name, enabled, freq, scale in test_configs:
        # Create rule parameters
        rules = RuleParameters()
        rules.path_mask.noise_enabled = enabled
        rules.path_mask.noise_frequency = freq
        rules.path_mask.noise_scale = scale

        # Generate mask
        path_mask = MaskGenerator.generate_path_mask(distance_field, rules)

        # Check properties
        assert path_mask.shape == distance_field.shape, f"Shape mismatch for {name}"
        assert path_mask.dtype == np.float32, f"Wrong dtype for {name}"
        assert 0.0 <= path_mask.min() <= 1.0, f"Values out of range for {name}"
        assert 0.0 <= path_mask.max() <= 1.0, f"Values out of range for {name}"

        save_test_image(path_mask, f"path_mask_{name}.png")
        print(f"  {name}: enabled={enabled}, freq={freq:.1f}, scale={scale:.1f}")

    print("✓ Mask generation with noise works correctly")


def test_all_three_masks_with_noise():
    """Test all three mask types with different noise settings."""
    print("\n=== Test 4: All Masks with Noise ===")

    # Create a distance field
    size = 512
    center = size // 2
    y, x = np.ogrid[:size, :size]
    distance_field = np.sqrt((x - center)**2 + (y - center)**2).astype(np.float32)

    # Create rules with different noise for each mask
    rules = RuleParameters()

    # Path mask: high frequency, medium scale
    rules.path_mask.noise_enabled = True
    rules.path_mask.noise_frequency = 8.0
    rules.path_mask.noise_scale = 0.4

    # Flowers mask: medium frequency, high scale
    rules.flowers_mask.noise_enabled = True
    rules.flowers_mask.noise_frequency = 5.0
    rules.flowers_mask.noise_scale = 0.6

    # Grass mask: low frequency, medium scale
    rules.grass_mask.noise_enabled = True
    rules.grass_mask.noise_frequency = 2.0
    rules.grass_mask.noise_scale = 0.5

    # Generate all masks
    masks = MaskGenerator.generate_all_masks(distance_field, rules)

    # Save individual masks
    for mask_name, mask in masks.items():
        save_test_image(mask, f"all_masks_{mask_name}_with_noise.png")
        print(f"  {mask_name}: min={mask.min():.3f}, max={mask.max():.3f}, mean={mask.mean():.3f}")

    # Create composite
    composite = MaskGenerator.create_composite_rgb(
        masks["path"], masks["flowers"], masks["grass"]
    )

    output_dir = Path(__file__).parent / "test_noise_output"
    composite_img = Image.fromarray(composite, mode='RGB')
    composite_img.save(output_dir / "all_masks_composite_with_noise.png")
    print(f"  Saved: all_masks_composite_with_noise.png")

    print("✓ All three masks with noise work correctly")


def test_noise_reproducibility():
    """Test that noise is reproducible with the same seed."""
    print("\n=== Test 5: Noise Reproducibility ===")

    # Generate noise twice with same seed
    noise1 = PerlinNoise.generate(256, 256, frequency=4.0, seed=42)
    noise2 = PerlinNoise.generate(256, 256, frequency=4.0, seed=42)

    # Should be identical
    assert np.array_equal(noise1, noise2), "Noise not reproducible with same seed"
    print("  ✓ Same seed produces identical noise")

    # Generate with different seed
    noise3 = PerlinNoise.generate(256, 256, frequency=4.0, seed=123)

    # Should be different
    assert not np.array_equal(noise1, noise3), "Different seeds should produce different noise"
    print("  ✓ Different seeds produce different noise")

    # Test mask name seeding
    size = 256
    gradient = np.ones((size, size), dtype=np.float32)

    settings = MaskSettings(noise_enabled=True, noise_frequency=4.0, noise_scale=0.5)

    # Apply to different mask names
    path_result = MaskGenerator._apply_mask_settings(gradient.copy(), settings, "path")
    flowers_result = MaskGenerator._apply_mask_settings(gradient.copy(), settings, "flowers")
    grass_result = MaskGenerator._apply_mask_settings(gradient.copy(), settings, "grass")

    # Each mask should have different noise
    assert not np.array_equal(path_result, flowers_result), "Path and flowers should have different noise"
    assert not np.array_equal(flowers_result, grass_result), "Flowers and grass should have different noise"
    assert not np.array_equal(path_result, grass_result), "Path and grass should have different noise"
    print("  ✓ Different mask names produce different noise patterns")

    # But same mask name should be reproducible
    path_result2 = MaskGenerator._apply_mask_settings(gradient.copy(), settings, "path")
    assert np.array_equal(path_result, path_result2), "Same mask name should be reproducible"
    print("  ✓ Same mask name produces reproducible noise")

    print("✓ Noise reproducibility works correctly")


def test_parameter_serialization():
    """Test that noise parameters serialize/deserialize correctly."""
    print("\n=== Test 6: Parameter Serialization ===")

    # Create rules with noise settings
    rules = RuleParameters()
    rules.path_mask.noise_enabled = True
    rules.path_mask.noise_frequency = 7.5
    rules.path_mask.noise_scale = 0.65

    # Serialize
    data = rules.to_dict()

    # Check serialization
    assert "path_mask" in data, "Missing path_mask in serialization"
    assert data["path_mask"]["noise_enabled"] == True, "noise_enabled not serialized"
    assert data["path_mask"]["noise_frequency"] == 7.5, "noise_frequency not serialized"
    assert data["path_mask"]["noise_scale"] == 0.65, "noise_scale not serialized"
    print("  ✓ Serialization successful")

    # Deserialize
    rules2 = RuleParameters.from_dict(data)

    # Check deserialization
    assert rules2.path_mask.noise_enabled == True, "noise_enabled not deserialized"
    assert rules2.path_mask.noise_frequency == 7.5, "noise_frequency not deserialized"
    assert rules2.path_mask.noise_scale == 0.65, "noise_scale not deserialized"
    print("  ✓ Deserialization successful")

    print("✓ Parameter serialization works correctly")


if __name__ == "__main__":
    print("=" * 60)
    print("PERLIN NOISE FEATURE TEST SUITE")
    print("=" * 60)

    try:
        test_basic_noise_generation()
        test_noise_modulation_on_masks()
        test_mask_generation_with_noise()
        test_all_three_masks_with_noise()
        test_noise_reproducibility()
        test_parameter_serialization()

        print("\n" + "=" * 60)
        print("ALL TESTS PASSED!")
        print("=" * 60)
        print("\nTest images saved to: test_noise_output/")
        print("\nYou can now:")
        print("1. Review the generated images to see visual effects of different settings")
        print("2. Use the noise controls in the GUI (Noise Enabled, Frequency, Scale)")
        print("3. Experiment with different combinations for artistic effects")

    except AssertionError as e:
        print(f"\n✗ TEST FAILED: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ UNEXPECTED ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
