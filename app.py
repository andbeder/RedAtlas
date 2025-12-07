#!/usr/bin/env python3
"""
Red Atlas - Foliage Mask Generator
Fully integrated application with all components.
"""

import sys
from pathlib import Path

# Add src directory to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from PySide6.QtWidgets import QApplication, QMessageBox, QFileDialog
from PySide6.QtCore import QTimer

from gui import MainWindow, SplineToolsPanel, RuleParametersPanel
from gui.enhanced_viewport import EnhancedMapViewport
from gui.species_library_panel import SpeciesLibraryPanel
from gui.species_group_panel import SpeciesGroupPanel
from gui.spline_set_panel import SplineSetPanel
from gui.intensity_layer_panel import IntensityLayerPanel
from models.species_group import get_global_group_library
from core import (
    HeightmapLoader,
    HeightmapLoadError,
    DistanceFieldGenerator,
    MaskGenerator,
    ProjectSerializer,
    ExportManager,
)
from core.intensity_layer_mask_generator import IntensityLayerMaskGenerator
from models import Project, Spline
from models.species import SpeciesLibrary, set_global_library
from utils import Config

# Fix Windows console encoding
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

# Initialize global species library to use git repo path
_repo_root = Path(__file__).parent
_species_library_path = _repo_root / "species_library.json"
_global_species_lib = SpeciesLibrary(library_path=_species_library_path)
set_global_library(_global_species_lib)


class RedAtlasApp:
    """Main application controller."""

    def __init__(self):
        """Initialize application."""
        self.config = Config.load()
        self.project = None
        self.distance_field = None
        self.current_masks = None
        self.current_preview_mode = "heightmap"

        # Create Qt application
        self.qt_app = QApplication(sys.argv)
        self.qt_app.setApplicationName("Red Atlas - Foliage Mask Generator")
        self.qt_app.setOrganizationName("Red Atlas")

        # Create main window
        self.window = MainWindow()

        # Create and integrate components
        self.viewport = EnhancedMapViewport()
        self.window.center_panel.layout().addWidget(self.viewport)

        # Left panel: Tabbed interface with Species Library, Species Groups, Spline Tools, and Spline Sets
        # Species library panel (Phase 2.4.2, Phase 3.7 - moved to left sidebar)
        self.species_library = SpeciesLibraryPanel()
        self.window.left_panel.addTab(self.species_library, "Species")

        # Species group panel (NEW - reusable foliage mixes)
        # Uses global singleton library (shared across all projects)
        self.species_group_panel = SpeciesGroupPanel(get_global_group_library())
        self.window.left_panel.addTab(self.species_group_panel, "Groups")

        # Spline tools panel
        self.spline_tools = SplineToolsPanel()
        self.window.left_panel.addTab(self.spline_tools, "Tools")

        # Spline set panel (Phase 3.1)
        self.spline_set_panel = SplineSetPanel()
        self.window.left_panel.addTab(self.spline_set_panel, "Spline Sets")

        # Set Species tab as default
        self.window.left_panel.setCurrentIndex(0)

        # Right panel: Parameters and Intensity Layers
        self.rule_params = RuleParametersPanel()
        self.window.right_panel.addTab(self.rule_params, "Parameters")

        # Intensity layer panel (Phase 3.3 - Subchannel Editor)
        self.intensity_layer_panel = IntensityLayerPanel()
        self.intensity_layer_panel.species_groups = get_global_group_library()
        self.window.right_panel.addTab(self.intensity_layer_panel, "Intensity Layers")

        # Connect signals
        self._connect_signals()

        print("✓ Red Atlas application initialized")

    def _connect_signals(self):
        """Connect all signals and slots."""
        # Main window actions
        self.window.action_new.triggered.connect(self.new_project)
        self.window.action_open.triggered.connect(self.open_project)
        self.window.action_save.triggered.connect(self.save_project)
        self.window.action_save_as.triggered.connect(self.save_project_as)
        self.window.action_import_heightmap.triggered.connect(self.import_heightmap)
        self.window.action_export.triggered.connect(self.export_masks)

        # Viewport actions
        self.window.action_zoom_in.triggered.connect(self.viewport.zoom_in)
        self.window.action_zoom_out.triggered.connect(self.viewport.zoom_out)
        self.window.action_zoom_fit.triggered.connect(self.viewport.fit_to_view)

        # Viewport signals
        self.viewport.mouse_moved.connect(self._on_mouse_moved)
        self.viewport.zoom_changed.connect(self._on_zoom_changed)
        self.viewport.spline_created.connect(self._on_spline_created)

        # Spline set panel (Phase 3.1)
        self.spline_set_panel.spline_set_created.connect(self._on_spline_set_created)
        self.spline_set_panel.spline_set_deleted.connect(self._on_spline_set_deleted)
        self.spline_set_panel.spline_set_modified.connect(self._on_spline_set_modified)
        self.spline_set_panel.assign_spline_to_set.connect(self._on_assign_spline_to_set)

        # Spline tools
        self.spline_tools.tool_changed.connect(self.viewport.set_tool)
        self.spline_tools.btn_clear_all.clicked.connect(self._clear_all_splines)
        self.spline_tools.btn_delete_spline.clicked.connect(self._delete_selected_spline)
        self.spline_tools.spline_selected.connect(self.viewport.highlight_spline)

        # Rule parameters
        self.rule_params.parameters_changed.connect(self._on_parameters_changed)
        self.rule_params.preview_mode_changed.connect(self._on_preview_mode_changed)
        self.rule_params.regenerate_requested.connect(self._regenerate_masks)

        # Seed changes
        self.rule_params.seed_spin.textChanged.connect(self._on_seed_changed)

        # Intensity layer panel (Phase 3.3)
        self.intensity_layer_panel.layer_created.connect(self._on_intensity_layer_created)
        self.intensity_layer_panel.layer_modified.connect(self._on_intensity_layer_modified)
        self.intensity_layer_panel.layer_deleted.connect(self._on_intensity_layer_deleted)
        self.intensity_layer_panel.regenerate_requested.connect(self._regenerate_masks)
        self.intensity_layer_panel.regenerate_and_preview.connect(self._on_regenerate_and_preview_layer)

        # Species group panel (global, no project modification needed)
        # Groups are saved automatically when changed

    def _on_mouse_moved(self, x: float, y: float):
        """Handle mouse movement."""
        if 0 <= x < 10000 and 0 <= y < 10000:
            self.window.update_status(f"Position: ({x:.1f}, {y:.1f})")

    def _on_zoom_changed(self, zoom: float):
        """Handle zoom change."""
        self.window.update_status(f"Zoom: {zoom:.2f}x")

    def _on_spline_created(self, spline: Spline):
        """Handle spline creation."""
        if self.project:
            self.project.add_spline(spline)
            self.spline_tools.add_spline(spline.id)
            self.window.update_status(f"Created spline {spline.id[:8]}")
            # Regenerate masks with delay
            QTimer.singleShot(100, self._regenerate_masks)

    def _clear_all_splines(self):
        """Clear all splines."""
        if self.project:
            self.viewport.clear_splines()
            self.project.clear_splines()
            self.spline_tools.clear_splines()
            self.window.update_status("Cleared all splines")

    def _delete_selected_spline(self):
        """Delete the currently selected spline."""
        if not self.project:
            return

        # Get selected index from splines list
        current_row = self.spline_tools.splines_list.currentRow()
        if current_row < 0:
            return

        # Get spline ID from project (by index)
        if current_row < len(self.project.splines):
            spline = self.project.splines[current_row]
            spline_id = spline.id

            # Remove from project
            self.project.remove_spline(spline_id)

            # Remove from viewport
            self.viewport.remove_spline(spline_id)

            # Remove from UI list
            self.spline_tools.remove_spline(current_row)

            self.window.update_status(f"Deleted spline {spline_id[:8]}")

            # Regenerate masks with delay
            QTimer.singleShot(100, self._regenerate_masks)

    def _on_parameters_changed(self, rules):
        """Handle parameter changes."""
        if self.project:
            self.project.rules = rules
            # Debounced regeneration could be added here

    def _on_seed_changed(self):
        """Handle seed value changes."""
        if self.project:
            try:
                self.project.noise_seed = self.rule_params.get_seed()
            except ValueError:
                pass  # Invalid seed value, ignore

    # Spline Set Management (Phase 3.1)

    def _on_spline_set_created(self, spline_set):
        """Handle spline set creation."""
        if self.project:
            self.project.add_spline_set(spline_set)
            # Update intensity layer panel with new spline sets
            self.intensity_layer_panel.set_spline_sets(self.project.spline_sets)
            self.window.update_status(f"Created spline set '{spline_set.name}'")

    def _on_spline_set_deleted(self, set_id: str):
        """Handle spline set deletion."""
        if self.project:
            # Remove spline set from project
            self.project.remove_spline_set(set_id)
            # Update viewport colors (removed splines revert to default)
            self.viewport.update_spline_colors(self.project.spline_sets)
            # Update intensity layer panel
            self.intensity_layer_panel.set_spline_sets(self.project.spline_sets)
            self.window.update_status("Deleted spline set")

    def _on_spline_set_modified(self, set_id: str):
        """Handle spline set modification (name or color change)."""
        if self.project:
            # Update viewport colors
            self.viewport.update_spline_colors(self.project.spline_sets)
            self.window.update_status("Updated spline set")

    def _on_assign_spline_to_set(self, set_id: str):
        """Assign currently selected spline to a spline set."""
        if not self.project:
            return

        # Get currently selected spline from spline tools panel
        current_row = self.spline_tools.splines_list.currentRow()
        if current_row < 0 or current_row >= len(self.project.splines):
            QMessageBox.warning(
                self.window,
                "No Spline Selected",
                "Please select a spline from the splines list first."
            )
            return

        spline = self.project.splines[current_row]
        spline_set = self.project.get_spline_set_by_id(set_id)

        if not spline_set:
            return

        # Check if spline is already in this set
        if spline_set.has_spline(spline.id):
            QMessageBox.information(
                self.window,
                "Already Assigned",
                f"Spline is already in set '{spline_set.name}'."
            )
            return

        # Remove spline from any other sets first
        for other_set in self.project.spline_sets:
            if other_set.id != set_id:
                other_set.remove_spline(spline.id)

        # Add to target set
        spline_set.add_spline(spline.id)

        # Update UI
        self.spline_set_panel.update_spline_set(spline_set)
        self.viewport.update_spline_colors(self.project.spline_sets)
        self.window.update_status(f"Assigned spline to '{spline_set.name}'")

    # Intensity Layer Management (Phase 3.3)

    def _on_intensity_layer_created(self, layer):
        """Handle intensity layer creation."""
        if self.project:
            self.project.intensity_layers.append(layer)
            # Update preview dropdown with new layer (Phase 3.5)
            self.rule_params.set_intensity_layers(self.project.intensity_layers)
            self.window.update_status(f"Created intensity layer '{layer.name}'")

    def _on_intensity_layer_modified(self, layer_id: str):
        """Handle intensity layer modification."""
        if self.project:
            # Update preview dropdown in case layer name or subchannels changed (Phase 3.5)
            self.rule_params.set_intensity_layers(self.project.intensity_layers)
            self.window.update_status("Intensity layer modified")

    def _on_intensity_layer_deleted(self, layer_id: str):
        """Handle intensity layer deletion."""
        if self.project:
            # Find and remove layer
            for i, layer in enumerate(self.project.intensity_layers):
                if layer.id == layer_id:
                    self.project.intensity_layers.pop(i)
                    # Update preview dropdown to remove deleted layer (Phase 3.5)
                    self.rule_params.set_intensity_layers(self.project.intensity_layers)
                    self.window.update_status(f"Deleted intensity layer")
                    break

    def _on_regenerate_and_preview_layer(self, layer_name: str):
        """Handle regenerate and preview request from intensity layer panel.

        Args:
            layer_name: Name of the layer mask to preview after regeneration
        """
        # First regenerate all masks
        self._regenerate_masks()

        # Then switch preview to the requested layer
        self._on_preview_mode_changed(layer_name)

        # Update the preview radio button selection in rule params panel
        # This ensures the UI shows the correct selection
        for btn in self.rule_params.preview_buttons.buttons():
            if btn.property("mode") == layer_name:
                btn.setChecked(True)
                break

    def _on_preview_mode_changed(self, mode: str):
        """Handle preview mode change."""
        print(f"Preview mode changed to: {mode}")
        print(f"Current masks available: {list(self.current_masks.keys()) if self.current_masks else 'None'}")

        # Store current mode
        self.current_preview_mode = mode

        if not self.current_masks:
            # No masks generated yet, clear preview
            print("No masks generated yet")
            self.viewport.set_preview_mask(None)
            return

        if mode == "heightmap":
            # Show only heightmap (no overlay)
            print("Showing heightmap only")
            self.viewport.set_preview_mask(None)
        elif mode == "splines":
            # Show only splines (no mask overlay)
            print("Showing splines only")
            self.viewport.set_preview_mask(None)
        elif mode == "composite":
            # Show composite RGB
            print("Showing composite")
            composite = MaskGenerator.create_composite_rgb(self.current_masks)
            # Convert RGB to grayscale for overlay (or we could enhance viewport to show RGB)
            # For now, just show the first channel
            if composite.shape[2] == 3:
                # Average the RGB channels for preview
                import numpy as np
                gray = np.mean(composite, axis=2).astype(np.uint8)
                self.viewport.set_preview_mask(gray)
        elif "_rgb_" in mode:
            # RGB sub-layer preview (Phase 2.1 COMPLETE - now fully functional!)
            # Format: "MaskName_rgb_0" (0=R, 1=G, 2=B)
            parts = mode.split("_rgb_")
            if len(parts) == 2:
                mask_name = parts[0]
                channel_index = int(parts[1])
                print(f"RGB sub-layer preview requested: {mask_name}, channel {channel_index}")

                # Check if RGBA mask exists in current_masks
                rgba_key = f"{mask_name}_RGBA"
                if rgba_key in self.current_masks:
                    # Extract single channel from RGBA mask
                    import numpy as np
                    rgba_mask = self.current_masks[rgba_key]
                    if rgba_mask.ndim == 3 and rgba_mask.shape[2] >= channel_index + 1:
                        # Extract channel and convert to grayscale for viewport display
                        channel_mask = rgba_mask[:, :, channel_index]
                        # Convert float32 (0-1) to uint8 (0-255) for display
                        display_mask = (channel_mask * 255).astype(np.uint8)
                        self.viewport.set_preview_mask(display_mask)
                        self.window.update_status(
                            f"RGBA sub-layer: {mask_name} channel {['R', 'G', 'B'][channel_index]} "
                            f"(Phase 2.4 RGBA packing)"
                        )
                    else:
                        print(f"RGBA mask shape invalid: {rgba_mask.shape}")
                        self.viewport.set_preview_mask(None)
                        self.window.update_status(f"RGBA mask format error for {mask_name}")
                else:
                    # RGBA mask not generated yet - layer needs sub-layers
                    print(f"RGBA mask '{rgba_key}' not found in current_masks")
                    self.viewport.set_preview_mask(None)
                    self.window.update_status(
                        f"RGBA mask not generated for {mask_name} (add sub-layers and regenerate masks)"
                    )
            else:
                print(f"Invalid RGB mode format: {mode}")
                self.viewport.set_preview_mask(None)
        else:
            # Show specific mask (path, custom mask name, or intensity layer)
            if mode in self.current_masks:
                import numpy as np
                mask = self.current_masks[mode]

                # Check if it's an RGB/RGBA mask
                is_multi_channel = (mask.ndim == 3 and mask.shape[2] in [3, 4])

                if is_multi_channel:
                    channels = "RGBA" if mask.shape[2] == 4 else "RGB"
                    print(f"Showing {channels} mask: {mode}, shape: {mask.shape}")
                else:
                    min_val = np.min(mask)
                    max_val = np.max(mask)
                    print(f"Showing grayscale mask: {mode}, shape: {mask.shape}, min: {min_val}, max: {max_val}")

                self.viewport.set_preview_mask(mask)
            else:
                print(f"Mask {mode} not found in current_masks")
                self.viewport.set_preview_mask(None)

    def _regenerate_masks(self):
        """Regenerate masks from current splines and intensity layers."""
        if not self.project or not self.project.heightmap:
            return

        try:
            self.current_masks = {}

            # Generate legacy distance-based masks if splines exist
            if self.project.splines:
                # Generate distance field
                resolution = self.project.heightmap.resolution
                self.distance_field, gen_time = DistanceFieldGenerator.generate_from_splines(
                    self.project.splines, resolution
                )

                # Generate masks with project seed (legacy Phase 1/2 system)
                mask_generator = MaskGenerator()
                legacy_masks = mask_generator.generate_all_masks(
                    self.distance_field, self.project.rules, self.project.noise_seed
                )

                self.current_masks.update(legacy_masks)
                print(f"Generated legacy masks: {list(legacy_masks.keys())}")

            # Generate intensity layer masks (Phase 3 system)
            if self.project.intensity_layers:
                intensity_generator = IntensityLayerMaskGenerator(self.project.heightmap)

                intensity_masks = intensity_generator.generate_all_layer_masks(
                    self.project.intensity_layers,
                    self.project.spline_sets,
                    self.project.splines,
                    self.project.noise_seed
                )

                self.current_masks.update(intensity_masks)
                print(f"Generated intensity layer masks: {list(intensity_masks.keys())}")

            print(f"Total masks generated: {list(self.current_masks.keys())}")

            self.window.update_status(
                f"Regenerated {len(self.current_masks)} masks"
            )

            # Update the current preview
            self._on_preview_mode_changed(self.current_preview_mode)

        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.warning(self.window, "Error", f"Failed to generate masks:\n{str(e)}")

    def new_project(self):
        """Create new project."""
        self.project = Project.create_new("Untitled Project")

        self.window.action_save.setEnabled(True)
        self.window.action_save_as.setEnabled(True)
        self.window.action_import_heightmap.setEnabled(True)
        self.window.update_status("Created new project")

        # Show helpful message
        QMessageBox.information(
            self.window,
            "New Project Created",
            "Project created!\n\n"
            "Next steps:\n"
            "1. Import a heightmap (File → Import Heightmap)\n"
            "2. Draw splines on the map\n"
            "3. Adjust parameters and generate masks",
        )

    def open_project(self):
        """Open existing project."""
        file_path, _ = QFileDialog.getOpenFileName(
            self.window,
            "Open Project",
            str(Path.home()),
            "Red Atlas Projects (*.json);;All Files (*.*)",
        )

        if file_path:
            try:
                self.project = ProjectSerializer.load_project(Path(file_path))

                # Load heightmap if available
                if self.project.heightmap:
                    self.viewport.set_heightmap(self.project.heightmap)

                # Load spline sets (Phase 3.1)
                self.spline_set_panel.set_spline_sets(self.project.spline_sets)

                # Load splines
                self.viewport.clear_splines()
                self.spline_tools.clear_splines()
                for spline in self.project.splines:
                    self.viewport.add_spline(spline)
                    self.spline_tools.add_spline(spline.id)

                # Update spline colors based on sets
                self.viewport.update_spline_colors(self.project.spline_sets)

                # Load rules and seed
                self.rule_params.set_rule_parameters(self.project.rules)
                self.rule_params.set_seed(self.project.noise_seed)

                # Load intensity layers (Phase 3.3)
                self.intensity_layer_panel.set_intensity_layers(self.project.intensity_layers)
                self.intensity_layer_panel.set_spline_sets(self.project.spline_sets)

                # Update preview dropdown with intensity layers (Phase 3.5)
                self.rule_params.set_intensity_layers(self.project.intensity_layers)

                self.window.action_save.setEnabled(True)
                self.window.action_save_as.setEnabled(True)
                self.window.action_import_heightmap.setEnabled(True)
                self.window.action_export.setEnabled(True)

                self.config.add_recent_project(file_path)
                self.window.update_status(f"Opened: {Path(file_path).name}")

            except Exception as e:
                QMessageBox.critical(self.window, "Error", f"Failed to open project:\n{str(e)}")

    def save_project(self):
        """Save current project."""
        if not self.project:
            return

        if self.project.file_path:
            try:
                ProjectSerializer.save_project(self.project, self.project.file_path)
                self.window.update_status(f"Saved: {self.project.file_path.name}")
            except Exception as e:
                QMessageBox.critical(self.window, "Error", f"Failed to save:\n{str(e)}")
        else:
            self.save_project_as()

    def save_project_as(self):
        """Save project with new name."""
        if not self.project:
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self.window,
            "Save Project As",
            str(Path.home() / f"{self.project.name}.json"),
            "Red Atlas Projects (*.json);;All Files (*.*)",
        )

        if file_path:
            try:
                ProjectSerializer.save_project(self.project, Path(file_path))
                self.config.add_recent_project(file_path)
                self.window.update_status(f"Saved: {Path(file_path).name}")
            except Exception as e:
                QMessageBox.critical(self.window, "Error", f"Failed to save:\n{str(e)}")

    def import_heightmap(self):
        """Import heightmap PNG."""
        # Check if project exists
        if not self.project:
            QMessageBox.warning(
                self.window,
                "No Project",
                "Please create a new project first (File → New Project)",
            )
            return

        file_path, _ = QFileDialog.getOpenFileName(
            self.window,
            "Import Heightmap",
            str(Path.home()),
            "PNG Images (*.png);;All Files (*.*)",
        )

        if file_path:
            try:
                print(f"Loading heightmap from: {file_path}")
                heightmap = HeightmapLoader.load_heightmap(Path(file_path))
                print(f"Loaded: {heightmap.width}x{heightmap.height}")

                self.project.set_heightmap(heightmap)
                self.viewport.set_heightmap(heightmap)
                self.window.action_export.setEnabled(True)
                self.window.update_status(
                    f"Imported: {heightmap.width}x{heightmap.height} heightmap"
                )

                QMessageBox.information(
                    self.window,
                    "Import Successful",
                    f"Loaded {heightmap.width}x{heightmap.height} heightmap\n"
                    f"You can now draw splines on the map.",
                )

            except HeightmapLoadError as e:
                QMessageBox.critical(self.window, "Error", f"Failed to import heightmap:\n{str(e)}")
            except Exception as e:
                QMessageBox.critical(self.window, "Error", f"Unexpected error:\n{str(e)}\n\nCheck console for details.")
                import traceback
                traceback.print_exc()

    def export_masks(self):
        """Export generated masks."""
        if not self.project or not self.current_masks:
            QMessageBox.warning(
                self.window,
                "No Masks",
                "Generate masks first by drawing splines and clicking 'Regenerate Masks'",
            )
            return

        export_dir = QFileDialog.getExistingDirectory(
            self.window, "Select Export Directory", self.config.default_export_dir
        )

        if export_dir:
            try:
                files, metadata_path = ExportManager.export_masks(
                    self.project, self.current_masks, Path(export_dir)
                )
                QMessageBox.information(
                    self.window,
                    "Export Complete",
                    f"Exported {len(files)} files to:\n{export_dir}",
                )
                self.window.update_status(f"Exported {len(files)} files")
            except Exception as e:
                QMessageBox.critical(self.window, "Error", f"Failed to export:\n{str(e)}")

    def run(self):
        """Run the application."""
        self.window.show()
        return self.qt_app.exec()


def main():
    """Main entry point."""
    print("=" * 60)
    print("Red Atlas - Foliage Mask Generator v1.0")
    print("=" * 60)
    print()

    app = RedAtlasApp()

    print("Starting application...")
    print()

    return app.run()


if __name__ == "__main__":
    sys.exit(main())
