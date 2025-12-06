#!/usr/bin/env python3
"""
Phase 3 GUI Testing Script
Tests the GUI components with sample data.
"""

import sys
from pathlib import Path

# Add src directory to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from PySide6.QtWidgets import QApplication
from gui import MainWindow, MapViewport, SplineToolsPanel, RuleParametersPanel
from core import HeightmapLoader
from models import Spline, SplinePoint

# Fix Windows console encoding
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")


def main():
    """Run GUI test application."""
    print("=" * 60)
    print("Phase 3: GUI Implementation - Test Application")
    print("=" * 60)
    print()

    # Create Qt application
    app = QApplication(sys.argv)
    app.setApplicationName("Red Atlas - Foliage Mask Generator")
    app.setOrganizationName("Red Atlas")

    # Create main window
    print("Creating main window...")
    window = MainWindow()

    # Create and integrate panels
    print("Integrating GUI components...")

    # Create viewport
    viewport = MapViewport()
    window.center_panel.layout().addWidget(viewport)

    # Create spline tools panel
    spline_tools = SplineToolsPanel()
    window.left_panel.layout().addWidget(spline_tools)

    # Create rule parameters panel
    rule_params = RuleParametersPanel()
    window.right_panel.layout().addWidget(rule_params)

    # Connect viewport zoom actions
    window.action_zoom_in.triggered.connect(viewport.zoom_in)
    window.action_zoom_out.triggered.connect(viewport.zoom_out)
    window.action_zoom_fit.triggered.connect(viewport.fit_to_view)

    # Connect viewport mouse movement to status bar
    def update_coordinates(x, y):
        if 0 <= x < 10000 and 0 <= y < 10000:  # Reasonable bounds
            window.update_status(f"Position: ({x:.1f}, {y:.1f})")

    viewport.mouse_moved.connect(update_coordinates)

    # Connect zoom level to status bar
    def update_zoom(zoom):
        window.update_status(f"Zoom: {zoom:.2f}x")

    viewport.zoom_changed.connect(update_zoom)

    # Load a test heightmap
    print("Loading test heightmap...")
    try:
        test_heightmap = HeightmapLoader.create_test_heightmap(
            512, 512, pattern="gradient"
        )
        viewport.set_heightmap(test_heightmap)
        print(f"✓ Loaded {test_heightmap.width}x{test_heightmap.height} heightmap")
    except Exception as e:
        print(f"✗ Failed to load heightmap: {e}")

    # Show window
    print("Showing main window...")
    window.show()

    print()
    print("=" * 60)
    print("GUI Test Application Running")
    print("=" * 60)
    print()
    print("Features to test:")
    print("  - File menu (New Project, etc.)")
    print("  - View menu (Zoom In/Out, Fit to View)")
    print("  - Viewport zoom with mouse wheel")
    print("  - Viewport pan with middle mouse drag")
    print("  - Spline tools panel (tool selection)")
    print("  - Rule parameters panel (sliders and checkboxes)")
    print("  - Preview mode selection")
    print()
    print("Press Ctrl+C or close window to exit")
    print()

    # Run application
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
