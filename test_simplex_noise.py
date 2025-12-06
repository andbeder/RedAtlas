"""Test script for Simplex noise generator."""

import sys
sys.path.insert(0, '.')

import numpy as np
from opensimplex import OpenSimplex

def test_opensimplex_basic():
    """Test basic OpenSimplex functionality."""
    print("Testing OpenSimplex basic functionality...")

    gen = OpenSimplex(seed=42)

    # Test single value
    value = gen.noise2(1.0, 2.0)
    print(f"Single noise value at (1.0, 2.0): {value:.3f}")

    # Test range
    width, height = 256, 256
    noise = np.zeros((height, width), dtype=np.float32)

    scale = 1.0 / 50.0  # frequency = 50

    for y in range(height):
        for x in range(width):
            noise[y, x] = gen.noise2(x * scale, y * scale)

    print(f"Generated noise shape: {noise.shape}")
    print(f"Noise range: [{noise.min():.3f}, {noise.max():.3f}]")

    # Normalize to [0, 1]
    noise_normalized = (noise + 1.0) / 2.0
    print(f"Normalized range: [{noise_normalized.min():.3f}, {noise_normalized.max():.3f}]")

    print("[OK] OpenSimplex basic test passed!")

def test_simplex_noise_class():
    """Test SimplexNoise class from noise_generator.py."""
    print("\nTesting SimplexNoise class...")

    # Direct import to avoid module resolution issues
    import importlib.util
    spec = importlib.util.spec_from_file_location("noise_generator", "src/core/noise_generator.py")
    noise_gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(noise_gen)

    SimplexNoise = noise_gen.SimplexNoise

    # Test generate method
    noise = SimplexNoise.generate(256, 256, 50.0, 42)
    print(f"Generated noise shape: {noise.shape}")
    print(f"Noise range: [{noise.min():.3f}, {noise.max():.3f}]")

    # Test apply_to_mask method
    test_mask = np.ones((256, 256), dtype=np.float32) * 0.5
    modulated = SimplexNoise.apply_to_mask(test_mask, frequency=50.0, scale=0.3, seed=42)
    print(f"Modulated mask range: [{modulated.min():.3f}, {modulated.max():.3f}]")

    print("[OK] SimplexNoise class test passed!")

def test_backward_compatibility():
    """Test PerlinNoise alias."""
    print("\nTesting backward compatibility (PerlinNoise alias)...")

    import importlib.util
    spec = importlib.util.spec_from_file_location("noise_generator", "src/core/noise_generator.py")
    noise_gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(noise_gen)

    PerlinNoise = noise_gen.PerlinNoise
    SimplexNoise = noise_gen.SimplexNoise

    # Test that PerlinNoise is an alias for SimplexNoise
    assert PerlinNoise is SimplexNoise, "PerlinNoise should be an alias for SimplexNoise"

    # Test that it works
    noise = PerlinNoise.generate(128, 128, 30.0, 123)
    print(f"PerlinNoise (alias) generated shape: {noise.shape}")

    print("[OK] Backward compatibility test passed!")

if __name__ == "__main__":
    test_opensimplex_basic()
    test_simplex_noise_class()
    test_backward_compatibility()
    print("\n[SUCCESS] All tests passed!")
