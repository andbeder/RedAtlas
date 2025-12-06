#!/usr/bin/env python3
"""
Complete Workflow Test
Tests the entire application workflow without GUI.
"""

import sys
from pathlib import Path
import shutil

# Add src directory to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from models import Project, Spline, SplinePoint, RuleParameters
from core import (
    HeightmapLoader,
    DistanceFieldGenerator,
    MaskGenerator,
    ProjectSerializer,
    ExportManager,
)

# Fix Windows console encoding
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")


def test_complete_workflow():
    """Test complete workflow from project creation to export."""
    print("=" * 60)
    print("Complete Workflow Test")
    print("=" * 60)
    print()

    # Step 1: Create a new project
    print("Step 1: Creating new project...")
    project = Project.create_new("TestWorkflow")
    print(f"✓ Created project: {project.name}")
    print()

    # Step 2: Load/create a heightmap
    print("Step 2: Creating test heightmap...")
    heightmap = HeightmapLoader.create_test_heightmap(512, 512, pattern="gradient")
    project.set_heightmap(heightmap)
    print(f"✓ Heightmap: {heightmap.width}x{heightmap.height}")
    print()

    # Step 3: Create some splines
    print("Step 3: Creating splines...")

    # Spline 1: Horizontal path
    spline1 = Spline(
        points=[
            SplinePoint(50, 256),
            SplinePoint(200, 256),
            SplinePoint(350, 256),
            SplinePoint(462, 256),
        ],
        closed=False,
    )
    project.add_spline(spline1)
    print(f"✓ Created spline 1: {spline1.num_points} points, {spline1.length_estimate():.1f}px")

    # Spline 2: Vertical path
    spline2 = Spline(
        points=[
            SplinePoint(256, 50),
            SplinePoint(256, 200),
            SplinePoint(256, 350),
            SplinePoint(256, 462),
        ],
        closed=False,
    )
    project.add_spline(spline2)
    print(f"✓ Created spline 2: {spline2.num_points} points, {spline2.length_estimate():.1f}px")
    print()

    # Step 4: Configure rules
    print("Step 4: Configuring mask generation rules...")
    project.rules.path_width_px = 10.0
    project.rules.near_band_end_px = 50.0
    project.rules.far_band_start_px = 100.0
    print(f"✓ Path width: {project.rules.path_width_px}px")
    print(f"✓ Near band: {project.rules.near_band_start_px}-{project.rules.near_band_end_px}px")
    print(f"✓ Far band start: {project.rules.far_band_start_px}px")
    print(f"✓ Falloff: {project.rules.falloff_curve.value}")
    print()

    # Step 5: Generate distance field
    print("Step 5: Generating distance field...")
    distance_field, gen_time = DistanceFieldGenerator.generate_from_splines(
        project.splines, project.heightmap.resolution
    )
    print(f"✓ Generated in {gen_time:.3f}s")
    print(f"  - Shape: {distance_field.shape}")
    print(f"  - Min distance: {distance_field.min():.2f}px")
    print(f"  - Max distance: {distance_field.max():.2f}px")
    print()

    # Step 6: Generate masks
    print("Step 6: Generating masks...")
    masks = MaskGenerator.generate_all_masks(distance_field, project.rules)

    for name, mask in masks.items():
        coverage = (mask > 0.5).sum() / mask.size * 100
        print(f"✓ {name.capitalize()} mask:")
        print(f"  - Coverage: {coverage:.1f}%")
        print(f"  - Mean value: {mask.mean():.3f}")
        print(f"  - Max value: {mask.max():.3f}")
    print()

    # Step 7: Save project
    print("Step 7: Saving project...")
    test_dir = Path("test_output")
    test_dir.mkdir(exist_ok=True)

    project_file = test_dir / "TestWorkflow.json"
    ProjectSerializer.save_project(project, project_file)
    print(f"✓ Saved to: {project_file}")
    print()

    # Step 8: Export masks
    print("Step 8: Exporting masks...")
    export_dir = test_dir / "exports"
    export_dir.mkdir(exist_ok=True)

    exported_files, metadata_path = ExportManager.export_masks(
        project, masks, export_dir, bit_depth=8
    )

    print(f"✓ Exported {len(exported_files)} files:")
    for filename in exported_files:
        filepath = export_dir / filename
        if filepath.exists():
            size_kb = filepath.stat().st_size / 1024
            print(f"  - {filename} ({size_kb:.1f} KB)")
    print()

    # Step 9: Load project back
    print("Step 9: Loading project back...")
    loaded_project = ProjectSerializer.load_project(project_file)
    print(f"✓ Loaded project: {loaded_project.name}")
    print(f"  - Splines: {len(loaded_project.splines)}")
    print(f"  - Has heightmap: {loaded_project.has_heightmap}")
    print(f"  - Path width: {loaded_project.rules.path_width_px}px")
    print()

    # Step 10: Verify export info
    print("Step 10: Verifying export...")
    export_info = ExportManager.get_export_info(masks, bit_depth=8)
    print(f"✓ Export info:")
    print(f"  - Number of masks: {export_info['num_masks']}")
    print(f"  - Bit depth: {export_info['bit_depth']}")
    print(f"  - Total size: {export_info['total_estimated_size_kb']:.1f} KB")
    print()

    # Summary
    print("=" * 60)
    print("Workflow Test Complete!")
    print("=" * 60)
    print()
    print("✓ All steps completed successfully:")
    print("  1. Project creation")
    print("  2. Heightmap loading")
    print("  3. Spline creation (2 splines)")
    print("  4. Rules configuration")
    print("  5. Distance field generation")
    print("  6. Mask generation (3 masks)")
    print("  7. Project save")
    print("  8. Mask export (8-bit PNG)")
    print("  9. Project load")
    print("  10. Export validation")
    print()
    print(f"Output directory: {test_dir.absolute()}")
    print()

    return True


def main():
    """Run complete workflow test."""
    try:
        success = test_complete_workflow()
        return 0 if success else 1
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
