#!/usr/bin/env python3
"""Test loading the specific heightmap."""

import sys
from pathlib import Path

# Add src directory to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from core import HeightmapLoader, HeightmapLoadError

# Fix Windows console encoding
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")


def main():
    """Test loading the heightmap."""
    heightmap_path = Path("C:/Users/andbe/Documents/Gaea/Builds/Terrain 2/005/H_Rivers_Out.png")

    print("=" * 60)
    print("Heightmap Loading Test")
    print("=" * 60)
    print()
    print(f"File: {heightmap_path}")
    print(f"Exists: {heightmap_path.exists()}")
    print()

    try:
        # Get info first
        print("Getting heightmap info...")
        info = HeightmapLoader.get_heightmap_info(heightmap_path)
        print(f"✓ Info retrieved:")
        print(f"  - Resolution: {info['width']}x{info['height']}")
        print(f"  - Mode: {info['mode']}")
        print(f"  - Bit depth: {info['bit_depth']}")
        print(f"  - File size: {info['file_size_bytes'] / (1024*1024):.2f} MB")
        print()

        # Validate
        print("Validating format...")
        is_valid, error = HeightmapLoader.validate_png_format(heightmap_path)
        if is_valid:
            print("✓ Format validation passed")
        else:
            print(f"✗ Validation failed: {error}")
            return 1
        print()

        # Load
        print("Loading heightmap...")
        heightmap = HeightmapLoader.load_heightmap(heightmap_path)
        print(f"✓ Loaded successfully!")
        print(f"  - Resolution: {heightmap.width}x{heightmap.height}")
        print(f"  - Data type: {heightmap.data.dtype}")
        print(f"  - Min value: {heightmap.data.min()}")
        print(f"  - Max value: {heightmap.data.max()}")
        print(f"  - Mean value: {heightmap.data.mean():.2f}")
        print()

        print("✓ Heightmap loaded successfully!")
        return 0

    except HeightmapLoadError as e:
        print(f"✗ HeightmapLoadError: {e}")
        return 1
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
