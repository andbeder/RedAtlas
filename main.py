#!/usr/bin/env python3
"""
Path-Based Procedural Foliage Mask Generator
Main application entry point.

This tool generates procedural foliage masks from heightmaps and user-drawn
path splines for use in Unreal Engine 5.5 landscape materials and foliage spawners.
"""

import sys
from pathlib import Path

# Add src directory to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))


def main():
    """Main application entry point."""
    # Fix Windows console encoding
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding='utf-8')

    print("=" * 60)
    print("Path-Based Procedural Foliage Mask Generator v1.0")
    print("=" * 60)
    print()

    # Test imports
    try:
        from models import (
            Heightmap,
            Spline,
            SplinePoint,
            RuleParameters,
            Project,
            FalloffCurve,
        )
        from utils import Config

        print("✓ Core modules imported successfully")
        print()

        # Test basic data model creation
        print("Testing data models...")
        print()

        # Test configuration
        config = Config.load()
        print(f"✓ Configuration loaded")
        print(f"  - Default export dir: {config.default_export_dir}")
        print(f"  - Max heightmap size: {config.max_heightmap_size}px")
        print()

        # Test rule parameters
        rules = RuleParameters.get_defaults()
        print(f"✓ Default rule parameters created")
        print(f"  - Path width: {rules.path_width_px}px")
        print(f"  - Near band: {rules.near_band_start_px}px - {rules.near_band_end_px}px")
        print(f"  - Far band start: {rules.far_band_start_px}px")
        print(f"  - Falloff curve: {rules.falloff_curve.value}")
        print()

        # Test spline creation
        points = [
            SplinePoint(100, 200),
            SplinePoint(150, 250),
            SplinePoint(200, 300),
        ]
        spline = Spline(points=points, closed=False)
        print(f"✓ Test spline created")
        print(f"  - ID: {spline.id}")
        print(f"  - Points: {spline.num_points}")
        print(f"  - Length estimate: {spline.length_estimate():.2f}px")
        print()

        # Test project creation
        project = Project.create_new("TestProject")
        project.add_spline(spline)
        print(f"✓ Test project created")
        print(f"  - Name: {project.name}")
        print(f"  - Has heightmap: {project.has_heightmap}")
        print(f"  - Has splines: {project.has_splines}")
        print(f"  - Spline count: {len(project.splines)}")
        print()

        # Test serialization
        project_dict = project.to_dict()
        print(f"✓ Project serialization working")
        print(f"  - Version: {project_dict['version']}")
        print(f"  - Splines in dict: {len(project_dict['splines'])}")
        print()

        print("=" * 60)
        print("Phase 1 Complete: Core Foundation")
        print("=" * 60)
        print()
        print("Next steps:")
        print("  - Phase 2: Implement core logic engine")
        print("  - Phase 3: Build GUI components")
        print()
        print("All core data models are working correctly!")

    except ImportError as e:
        print(f"✗ Import error: {e}")
        print()
        print("Please install dependencies:")
        print("  pip install -r requirements.txt")
        return 1
    except Exception as e:
        print(f"✗ Error during testing: {e}")
        import traceback

        traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
