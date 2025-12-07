"""Intensity Layer Editor Panel for Phase 3.3 (Subchannel Editor).

This panel allows users to:
1. Create and manage intensity layers
2. Choose baseline intensity source (distance from path, water, altitude, slope)
3. Add Perlin noise layers for modulation
4. Split layers into 2-3 subchannels using intensity thresholds
5. Visualize subchannels in primary colors (RGB)
6. Apply Gaussian blur for blending
"""

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QComboBox,
    QPushButton,
    QSpinBox,
    QDoubleSpinBox,
    QSlider,
    QGroupBox,
    QScrollArea,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QFileDialog,
    QCheckBox,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor

from models.intensity_field import (
    IntensityLayer,
    IntensityFieldSource,
    IntensityFieldType,
    Subchannel,
)
from models.rule_parameters import NoiseLayer


class SubchannelWidget(QWidget):
    """Widget for editing a single subchannel definition."""

    subchannel_changed = Signal()
    removal_requested = Signal()

    # Primary colors for visualization
    SUBCHANNEL_COLORS = [
        (255, 0, 0, "Red"),     # R channel
        (0, 255, 0, "Green"),   # G channel
        (0, 0, 255, "Blue"),    # B channel
    ]

    def __init__(self, subchannel: Subchannel, index: int, species_groups=None, parent=None):
        """Initialize subchannel widget.

        Args:
            subchannel: Subchannel data model
            index: Subchannel index (0=R, 1=G, 2=B)
            species_groups: SpeciesGroupLibrary reference (optional)
            parent: Parent widget
        """
        super().__init__(parent)

        self.subchannel = subchannel
        self.index = index
        self.species_groups = species_groups
        self._updating = False

        self._setup_ui()
        self._load_from_model()

    def _setup_ui(self):
        """Set up the UI."""
        # Enable drop support
        self.setAcceptDrops(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        # Header row (color badge + name + remove button)
        header_layout = QHBoxLayout()

        # Color badge
        r, g, b, color_name = self.SUBCHANNEL_COLORS[self.index]
        badge_label = QLabel(f"  {color_name[0]}  ")
        badge_label.setStyleSheet(
            f"background-color: rgb({r},{g},{b}); color: white; "
            f"font-weight: bold; border-radius: 3px; padding: 2px 6px;"
        )
        header_layout.addWidget(badge_label)

        # Name field
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText(f"Subchannel {self.index + 1}")
        self.name_edit.textChanged.connect(self._on_name_changed)
        header_layout.addWidget(self.name_edit, 1)

        # Remove button
        remove_btn = QPushButton("✕")
        remove_btn.setMaximumWidth(30)
        remove_btn.setToolTip("Remove this subchannel")
        remove_btn.clicked.connect(self.removal_requested.emit)
        header_layout.addWidget(remove_btn)

        layout.addLayout(header_layout)

        # Species list area
        species_group = QGroupBox("Assigned Species (drop species or group here)")
        species_layout = QVBoxLayout(species_group)
        species_layout.setContentsMargins(4, 4, 4, 4)

        self.species_list_widget = QListWidget()
        self.species_list_widget.setMaximumHeight(100)
        self.species_list_widget.setContextMenuPolicy(Qt.CustomContextMenu)
        self.species_list_widget.customContextMenuRequested.connect(self._show_species_context_menu)
        species_layout.addWidget(self.species_list_widget)

        layout.addWidget(species_group)

        # Refresh species list
        self._refresh_species_list()

    def _load_from_model(self):
        """Load values from data model."""
        self._updating = True
        self.name_edit.setText(self.subchannel.name)
        self._updating = False

    def _on_name_changed(self):
        """Handle name change."""
        if not self._updating:
            self.subchannel.name = self.name_edit.text()
            self.subchannel_changed.emit()

    def get_subchannel(self) -> Subchannel:
        """Get the subchannel data model."""
        return self.subchannel

    def _refresh_species_list(self):
        """Display assigned species."""
        self.species_list_widget.clear()

        try:
            from models.species import get_global_library
            library = get_global_library()

            for assignment in self.subchannel.species_assignments:
                species = library.get_species(assignment.species_name)
                if species:
                    item_text = f"{species.display_name} (weight={assignment.weight:.2f}, density={assignment.density_multiplier:.2f})"
                    item = QListWidgetItem(item_text)
                    item.setData(Qt.UserRole, assignment.species_name)
                    self.species_list_widget.addItem(item)
        except Exception as e:
            print(f"[SUBCHANNEL] Error refreshing species list: {e}")

    def dragEnterEvent(self, event):
        """Accept species or species group drags."""
        if event.mimeData().hasText():
            # Accept both species drags and species group drags
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event):
        """Handle species or species group drop."""
        from PySide6.QtWidgets import QMessageBox

        mime_data = event.mimeData()

        # Check if it's a species group drop
        if mime_data.hasFormat("application/x-species-group-id"):
            if not self.species_groups:
                QMessageBox.warning(self, "Error", "Species groups not available")
                event.ignore()
                return

            group_id = mime_data.data("application/x-species-group-id").data().decode()

            try:
                group = self.species_groups.get_group(group_id)

                # Apply the species group to this subchannel
                self.subchannel.apply_species_group(group)
                self._refresh_species_list()
                self.subchannel_changed.emit()
                event.acceptProposedAction()

                QMessageBox.information(
                    self,
                    "Species Group Applied",
                    f"Applied species group '{group.name}' to subchannel '{self.subchannel.name}'\n"
                    f"({len(group.species_assignments)} species assigned)"
                )
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Failed to apply species group: {e}")
                event.ignore()

        # Otherwise it's a single species drop
        else:
            species_name = mime_data.text()

            try:
                # Add species to subchannel
                self.subchannel.add_species(species_name, density_multiplier=1.0, weight=1.0)
                self._refresh_species_list()
                self.subchannel_changed.emit()
                event.acceptProposedAction()

                QMessageBox.information(
                    self,
                    "Species Added",
                    f"Added species '{species_name}' to subchannel '{self.subchannel.name}'"
                )
            except ValueError as e:
                # Species already assigned
                QMessageBox.warning(self, "Cannot Add Species", str(e))
                event.ignore()

    def _show_species_context_menu(self, pos):
        """Show context menu for species list."""
        item = self.species_list_widget.itemAt(pos)
        if not item:
            return

        from PySide6.QtWidgets import QMenu
        menu = QMenu(self)

        remove_action = menu.addAction("Remove Species")
        action = menu.exec(self.species_list_widget.mapToGlobal(pos))

        if action == remove_action:
            species_name = item.data(Qt.UserRole)
            self.subchannel.remove_species(species_name)
            self._refresh_species_list()
            self.subchannel_changed.emit()


class NoiseLayerWidget(QWidget):
    """Widget for editing a single noise layer."""

    noise_changed = Signal()
    removal_requested = Signal()

    def __init__(self, noise_layer: NoiseLayer, index: int, parent=None):
        """Initialize noise layer widget.

        Args:
            noise_layer: NoiseLayer data model
            index: Noise layer index
            parent: Parent widget
        """
        super().__init__(parent)

        self.noise_layer = noise_layer
        self.index = index
        self._updating = False

        self._setup_ui()
        self._load_from_model()

    def _setup_ui(self):
        """Set up the UI."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)

        # Index label
        index_label = QLabel(f"#{self.index + 1}")
        index_label.setMinimumWidth(30)
        layout.addWidget(index_label)

        # Frequency
        layout.addWidget(QLabel("Frequency:"))
        self.frequency_spin = QDoubleSpinBox()
        self.frequency_spin.setRange(10.0, 1000.0)
        self.frequency_spin.setSuffix(" px")
        self.frequency_spin.valueChanged.connect(self._on_parameter_changed)
        layout.addWidget(self.frequency_spin)

        # Strength
        layout.addWidget(QLabel("Strength:"))
        self.strength_spin = QDoubleSpinBox()
        self.strength_spin.setRange(0.0, 10.0)
        self.strength_spin.setSingleStep(0.1)
        self.strength_spin.valueChanged.connect(self._on_parameter_changed)
        layout.addWidget(self.strength_spin)

        # Remove button
        remove_btn = QPushButton("Delete")
        remove_btn.clicked.connect(self.removal_requested.emit)
        layout.addWidget(remove_btn)

        layout.addStretch()

    def _load_from_model(self):
        """Load values from data model."""
        self._updating = True
        self.frequency_spin.setValue(self.noise_layer.frequency)
        self.strength_spin.setValue(self.noise_layer.strength)
        self._updating = False

    def _on_parameter_changed(self):
        """Handle parameter change."""
        if not self._updating:
            self.noise_layer.frequency = self.frequency_spin.value()
            self.noise_layer.strength = self.strength_spin.value()
            self.noise_changed.emit()


class IntensityLayerPanel(QWidget):
    """Panel for editing intensity layers (Phase 3.3 Subchannel Editor).

    This panel allows users to:
    - Create/edit/delete intensity layers
    - Choose intensity source (path/water/altitude/slope)
    - Add noise layers for modulation
    - Define subchannels with intensity thresholds
    - Configure blur amount for blending
    """

    layer_created = Signal(IntensityLayer)
    layer_modified = Signal(str)  # layer_id
    layer_deleted = Signal(str)  # layer_id
    regenerate_requested = Signal()
    regenerate_and_preview = Signal(str)  # layer_name to preview after regeneration

    def __init__(self, parent=None):
        """Initialize intensity layer panel."""
        super().__init__(parent)

        self.current_layer = None
        self.spline_sets = []  # Will be populated from project
        self.species_groups = None  # Will be populated from project
        self._updating = False

        self._setup_ui()

    def _setup_ui(self):
        """Set up the UI."""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(5, 5, 5, 5)

        # Header
        header_label = QLabel("<b>Intensity Layer Editor</b>")
        main_layout.addWidget(header_label)

        # Layer selection
        select_layout = QHBoxLayout()
        select_layout.addWidget(QLabel("Layer:"))

        self.layer_combo = QComboBox()
        self.layer_combo.currentIndexChanged.connect(self._on_layer_selected)
        select_layout.addWidget(self.layer_combo, 1)

        # New/Delete layer buttons
        new_btn = QPushButton("New")
        new_btn.clicked.connect(self._create_new_layer)
        select_layout.addWidget(new_btn)

        delete_btn = QPushButton("Delete")
        delete_btn.clicked.connect(self._delete_current_layer)
        select_layout.addWidget(delete_btn)

        main_layout.addLayout(select_layout)

        # Scroll area for layer settings
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        scroll_widget = QWidget()
        self.settings_layout = QVBoxLayout(scroll_widget)
        self.settings_layout.setContentsMargins(2, 2, 2, 2)

        # Layer name
        name_group = QGroupBox("Layer Name")
        name_layout = QHBoxLayout(name_group)
        self.layer_name_edit = QLineEdit()
        self.layer_name_edit.setPlaceholderText("Enter layer name")
        self.layer_name_edit.textChanged.connect(self._on_layer_name_changed)
        name_layout.addWidget(self.layer_name_edit)
        self.settings_layout.addWidget(name_group)

        # ===== ALPHA SOURCE GROUP (Stage 1: Cookie-Cutter) =====
        alpha_source_group = QGroupBox("Alpha Source (Cookie-Cutter Mask)")
        alpha_source_layout = QVBoxLayout(alpha_source_group)

        # Alpha source type selector
        alpha_type_layout = QHBoxLayout()
        alpha_type_layout.addWidget(QLabel("Type:"))
        self.alpha_source_type_combo = QComboBox()
        self.alpha_source_type_combo.addItems([
            "Distance from Path",
            "Distance from Water",
            "Altitude",
            "Slope",
        ])
        self.alpha_source_type_combo.currentIndexChanged.connect(self._on_alpha_source_type_changed)
        alpha_type_layout.addWidget(self.alpha_source_type_combo, 1)
        alpha_source_layout.addLayout(alpha_type_layout)

        # Alpha spline set selector (for distance from path)
        self.alpha_spline_set_layout = QHBoxLayout()
        self.alpha_spline_set_layout.addWidget(QLabel("Spline Set:"))
        self.alpha_spline_set_combo = QComboBox()
        self.alpha_spline_set_combo.currentIndexChanged.connect(self._on_alpha_source_parameter_changed)
        self.alpha_spline_set_layout.addWidget(self.alpha_spline_set_combo, 1)
        alpha_source_layout.addLayout(self.alpha_spline_set_layout)

        # Alpha water mask path selector (for distance from water)
        self.alpha_water_mask_layout = QHBoxLayout()
        self.alpha_water_mask_layout.addWidget(QLabel("Water Mask:"))
        self.alpha_water_mask_path_edit = QLineEdit()
        self.alpha_water_mask_path_edit.setPlaceholderText("Select water mask PNG...")
        self.alpha_water_mask_path_edit.textChanged.connect(self._on_alpha_source_parameter_changed)
        self.alpha_water_mask_layout.addWidget(self.alpha_water_mask_path_edit, 1)
        alpha_browse_btn = QPushButton("Browse...")
        alpha_browse_btn.clicked.connect(self._browse_alpha_water_mask)
        self.alpha_water_mask_layout.addWidget(alpha_browse_btn)
        alpha_source_layout.addLayout(self.alpha_water_mask_layout)

        # Alpha min/max value sliders
        alpha_range_layout = QVBoxLayout()

        alpha_min_layout = QHBoxLayout()
        alpha_min_layout.addWidget(QLabel("Min Value:"))
        self.alpha_min_value_spin = QDoubleSpinBox()
        self.alpha_min_value_spin.setRange(0.0, 65535.0)
        self.alpha_min_value_spin.valueChanged.connect(self._on_alpha_source_parameter_changed)
        alpha_min_layout.addWidget(self.alpha_min_value_spin)
        alpha_range_layout.addLayout(alpha_min_layout)

        alpha_max_layout = QHBoxLayout()
        alpha_max_layout.addWidget(QLabel("Max Value:"))
        self.alpha_max_value_spin = QDoubleSpinBox()
        self.alpha_max_value_spin.setRange(0.0, 65535.0)
        self.alpha_max_value_spin.valueChanged.connect(self._on_alpha_source_parameter_changed)
        alpha_max_layout.addWidget(self.alpha_max_value_spin)
        alpha_range_layout.addLayout(alpha_max_layout)

        alpha_source_layout.addLayout(alpha_range_layout)

        # Alpha invert checkbox
        self.alpha_invert_checkbox = QCheckBox("Invert Intensity")
        self.alpha_invert_checkbox.toggled.connect(self._on_alpha_source_parameter_changed)
        alpha_source_layout.addWidget(self.alpha_invert_checkbox)

        self.settings_layout.addWidget(alpha_source_group)

        # Alpha noise layers group
        alpha_noise_group = QGroupBox("Alpha Noise Modulation Layers")
        alpha_noise_layout = QVBoxLayout(alpha_noise_group)

        self.alpha_noise_list_widget = QWidget()
        self.alpha_noise_list_layout = QVBoxLayout(self.alpha_noise_list_widget)
        self.alpha_noise_list_layout.setContentsMargins(0, 0, 0, 0)
        alpha_noise_layout.addWidget(self.alpha_noise_list_widget)

        add_alpha_noise_btn = QPushButton("Add Alpha Noise Layer")
        add_alpha_noise_btn.clicked.connect(self._add_alpha_noise_layer)
        alpha_noise_layout.addWidget(add_alpha_noise_btn)

        visualize_alpha_btn = QPushButton("Visualize Alpha Channel")
        visualize_alpha_btn.clicked.connect(self._visualize_alpha_channel)
        alpha_noise_layout.addWidget(visualize_alpha_btn)

        self.settings_layout.addWidget(alpha_noise_group)

        # ===== INTENSITY SOURCE GROUP (Stage 2: Subchannel Selection) =====
        source_group = QGroupBox("Subchannel Source (Species Selection)")
        source_layout = QVBoxLayout(source_group)

        # Source type selector
        type_layout = QHBoxLayout()
        type_layout.addWidget(QLabel("Type:"))
        self.source_type_combo = QComboBox()
        self.source_type_combo.addItems([
            "Distance from Path",
            "Distance from Water",
            "Altitude",
            "Slope",
        ])
        self.source_type_combo.currentIndexChanged.connect(self._on_source_type_changed)
        type_layout.addWidget(self.source_type_combo, 1)
        source_layout.addLayout(type_layout)

        # Spline set selector (for distance from path)
        self.spline_set_layout = QHBoxLayout()
        self.spline_set_layout.addWidget(QLabel("Spline Set:"))
        self.spline_set_combo = QComboBox()
        self.spline_set_combo.currentIndexChanged.connect(self._on_source_parameter_changed)
        self.spline_set_layout.addWidget(self.spline_set_combo, 1)
        source_layout.addLayout(self.spline_set_layout)

        # Water mask path selector (for distance from water)
        self.water_mask_layout = QHBoxLayout()
        self.water_mask_layout.addWidget(QLabel("Water Mask:"))
        self.water_mask_path_edit = QLineEdit()
        self.water_mask_path_edit.setPlaceholderText("Select water mask PNG...")
        self.water_mask_path_edit.textChanged.connect(self._on_source_parameter_changed)
        self.water_mask_layout.addWidget(self.water_mask_path_edit, 1)
        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self._browse_water_mask)
        self.water_mask_layout.addWidget(browse_btn)
        source_layout.addLayout(self.water_mask_layout)

        # Min/Max value sliders (for altitude/slope/distance normalization)
        range_layout = QVBoxLayout()

        min_layout = QHBoxLayout()
        min_layout.addWidget(QLabel("Min Value:"))
        self.min_value_spin = QDoubleSpinBox()
        self.min_value_spin.setRange(0.0, 65535.0)
        self.min_value_spin.valueChanged.connect(self._on_source_parameter_changed)
        min_layout.addWidget(self.min_value_spin)
        range_layout.addLayout(min_layout)

        max_layout = QHBoxLayout()
        max_layout.addWidget(QLabel("Max Value:"))
        self.max_value_spin = QDoubleSpinBox()
        self.max_value_spin.setRange(0.0, 65535.0)
        self.max_value_spin.valueChanged.connect(self._on_source_parameter_changed)
        max_layout.addWidget(self.max_value_spin)
        range_layout.addLayout(max_layout)

        source_layout.addLayout(range_layout)

        # Invert checkbox
        self.invert_checkbox = QCheckBox("Invert Intensity")
        self.invert_checkbox.toggled.connect(self._on_source_parameter_changed)
        source_layout.addWidget(self.invert_checkbox)

        self.settings_layout.addWidget(source_group)

        # Noise layers group
        noise_group = QGroupBox("Noise Modulation Layers")
        noise_layout = QVBoxLayout(noise_group)

        self.noise_list_widget = QWidget()
        self.noise_list_layout = QVBoxLayout(self.noise_list_widget)
        self.noise_list_layout.setContentsMargins(0, 0, 0, 0)
        noise_layout.addWidget(self.noise_list_widget)

        add_noise_btn = QPushButton("Add Noise Layer")
        add_noise_btn.clicked.connect(self._add_noise_layer)
        noise_layout.addWidget(add_noise_btn)

        self.settings_layout.addWidget(noise_group)

        # Subchannels group
        subchannel_group = QGroupBox("Subchannels (Threshold Splitting)")
        subchannel_layout = QVBoxLayout(subchannel_group)

        subchannel_layout.addWidget(
            QLabel("Split intensity into 2-3 subchannels using thresholds:")
        )

        # Threshold controls
        self.threshold1_layout = QHBoxLayout()
        self.threshold1_layout.addWidget(QLabel("Threshold 1:"))
        self.threshold1_spin = QDoubleSpinBox()
        self.threshold1_spin.setRange(0.0, 1.0)
        self.threshold1_spin.setSingleStep(0.05)
        self.threshold1_spin.setValue(0.3)
        self.threshold1_spin.valueChanged.connect(self._on_threshold_changed)
        self.threshold1_layout.addWidget(self.threshold1_spin)
        subchannel_layout.addLayout(self.threshold1_layout)

        self.threshold2_layout = QHBoxLayout()
        self.threshold2_layout.addWidget(QLabel("Threshold 2:"))
        self.threshold2_spin = QDoubleSpinBox()
        self.threshold2_spin.setRange(0.0, 1.0)
        self.threshold2_spin.setSingleStep(0.05)
        self.threshold2_spin.setValue(0.6)
        self.threshold2_spin.valueChanged.connect(self._on_threshold_changed)
        self.threshold2_layout.addWidget(self.threshold2_spin)
        subchannel_layout.addLayout(self.threshold2_layout)

        # Subchannel list
        self.subchannel_list_widget = QWidget()
        self.subchannel_list_layout = QVBoxLayout(self.subchannel_list_widget)
        self.subchannel_list_layout.setContentsMargins(0, 0, 0, 0)
        subchannel_layout.addWidget(self.subchannel_list_widget)

        # Add subchannel button
        add_subchannel_btn = QPushButton("Add Subchannel")
        add_subchannel_btn.clicked.connect(self._add_subchannel)
        subchannel_layout.addWidget(add_subchannel_btn)

        self.settings_layout.addWidget(subchannel_group)

        # Blur group
        blur_group = QGroupBox("Gaussian Blur")
        blur_layout = QHBoxLayout(blur_group)
        blur_layout.addWidget(QLabel("Blur Amount:"))
        self.blur_spin = QDoubleSpinBox()
        self.blur_spin.setRange(0.0, 10.0)
        self.blur_spin.setSingleStep(0.1)
        self.blur_spin.setSuffix(" px")
        self.blur_spin.setValue(1.0)
        self.blur_spin.valueChanged.connect(self._on_blur_changed)
        blur_layout.addWidget(self.blur_spin)
        self.settings_layout.addWidget(blur_group)

        self.settings_layout.addStretch()

        scroll.setWidget(scroll_widget)
        main_layout.addWidget(scroll)

        # Regenerate button
        regen_btn = QPushButton("Regenerate & Preview This Layer")
        regen_btn.clicked.connect(self._on_regenerate_and_preview)
        regen_btn.setStyleSheet("font-weight: bold; padding: 8px;")
        main_layout.addWidget(regen_btn)

        # Initially hide all source-specific controls
        self._update_source_visibility()
        self._enable_settings(False)

    def set_intensity_layers(self, layers: list):
        """Set the list of intensity layers.

        Args:
            layers: List of IntensityLayer objects
        """
        self._updating = True

        # Clear and repopulate combo box
        self.layer_combo.clear()
        for layer in layers:
            self.layer_combo.addItem(layer.name, layer)

        self._updating = False

        # Select first layer if available
        if layers:
            self.layer_combo.setCurrentIndex(0)
            self._on_layer_selected(0)

    def set_spline_sets(self, spline_sets: list):
        """Set available spline sets for distance from path source.

        Args:
            spline_sets: List of SplineSet objects
        """
        self.spline_sets = spline_sets

        # Update both alpha and subchannel combo boxes
        self._updating = True

        # Alpha spline set combo
        self.alpha_spline_set_combo.clear()
        for spline_set in spline_sets:
            self.alpha_spline_set_combo.addItem(spline_set.name, spline_set.id)

        # Subchannel spline set combo
        self.spline_set_combo.clear()
        for spline_set in spline_sets:
            self.spline_set_combo.addItem(spline_set.name, spline_set.id)

        self._updating = False

    def _enable_settings(self, enabled: bool):
        """Enable or disable settings widgets.

        Args:
            enabled: Whether to enable settings
        """
        self.layer_name_edit.setEnabled(enabled)
        self.source_type_combo.setEnabled(enabled)
        self.spline_set_combo.setEnabled(enabled)
        self.water_mask_path_edit.setEnabled(enabled)
        self.min_value_spin.setEnabled(enabled)
        self.max_value_spin.setEnabled(enabled)
        self.invert_checkbox.setEnabled(enabled)
        self.blur_spin.setEnabled(enabled)

    def _create_new_layer(self):
        """Create a new intensity layer."""
        # Create default layer with ALTITUDE source (doesn't require spline_set_id)
        from models.intensity_field import IntensityFieldSource, IntensityFieldType

        source = IntensityFieldSource(
            type=IntensityFieldType.ALTITUDE,
            min_value=0.0,
            max_value=65535.0,  # Full 16-bit range for heightmaps
            invert=False
        )

        layer = IntensityLayer(
            name="New Layer",
            source=source
        )

        # Emit signal
        self.layer_created.emit(layer)

        # Add to combo box
        self.layer_combo.addItem(layer.name, layer)
        self.layer_combo.setCurrentIndex(self.layer_combo.count() - 1)

    def _delete_current_layer(self):
        """Delete the currently selected layer."""
        if not self.current_layer:
            return

        # Confirm deletion
        reply = QMessageBox.question(
            self,
            "Delete Layer",
            f"Delete layer '{self.current_layer.name}'?",
            QMessageBox.Yes | QMessageBox.No,
        )

        if reply == QMessageBox.Yes:
            layer_id = self.current_layer.id

            # Remove from combo box
            current_index = self.layer_combo.currentIndex()
            self.layer_combo.removeItem(current_index)

            # Emit deletion signal
            self.layer_deleted.emit(layer_id)

            # Clear current layer
            self.current_layer = None

    def _on_layer_selected(self, index: int):
        """Handle layer selection change."""
        if self._updating or index < 0:
            return

        # Get selected layer
        layer = self.layer_combo.itemData(index)
        if not layer:
            self._enable_settings(False)
            return

        self.current_layer = layer
        self._enable_settings(True)
        self._load_layer_settings()

    def _load_layer_settings(self):
        """Load settings from current layer."""
        if not self.current_layer:
            return

        self._updating = True

        # Layer name
        self.layer_name_edit.setText(self.current_layer.name)

        # ===== ALPHA SOURCE =====
        source_type_map = {
            IntensityFieldType.DISTANCE_FROM_PATH: 0,
            IntensityFieldType.DISTANCE_FROM_WATER: 1,
            IntensityFieldType.ALTITUDE: 2,
            IntensityFieldType.SLOPE: 3,
        }

        # Alpha source type
        self.alpha_source_type_combo.setCurrentIndex(
            source_type_map.get(self.current_layer.alpha_source.type, 0)
        )

        # Alpha source parameters
        if self.current_layer.alpha_source.spline_set_id:
            for i in range(self.alpha_spline_set_combo.count()):
                if self.alpha_spline_set_combo.itemData(i) == self.current_layer.alpha_source.spline_set_id:
                    self.alpha_spline_set_combo.setCurrentIndex(i)
                    break

        self.alpha_water_mask_path_edit.setText(self.current_layer.alpha_source.water_mask_path or "")
        self.alpha_min_value_spin.setValue(self.current_layer.alpha_source.min_value)
        self.alpha_max_value_spin.setValue(self.current_layer.alpha_source.max_value)
        self.alpha_invert_checkbox.setChecked(self.current_layer.alpha_source.invert)

        # Alpha noise layers
        self._refresh_alpha_noise_layers()

        # ===== SUBCHANNEL SOURCE =====
        # Source type
        self.source_type_combo.setCurrentIndex(
            source_type_map.get(self.current_layer.source.type, 0)
        )

        # Source parameters
        if self.current_layer.source.spline_set_id:
            # Find spline set index
            for i in range(self.spline_set_combo.count()):
                if self.spline_set_combo.itemData(i) == self.current_layer.source.spline_set_id:
                    self.spline_set_combo.setCurrentIndex(i)
                    break

        self.water_mask_path_edit.setText(self.current_layer.source.water_mask_path or "")
        self.min_value_spin.setValue(self.current_layer.source.min_value)
        self.max_value_spin.setValue(self.current_layer.source.max_value)
        self.invert_checkbox.setChecked(self.current_layer.source.invert)

        # Blur
        self.blur_spin.setValue(self.current_layer.blur_amount)

        # Noise layers
        self._refresh_noise_layers()

        # Subchannels
        self._refresh_subchannels()

        # Thresholds
        if len(self.current_layer.subchannel_thresholds) >= 1:
            self.threshold1_spin.setValue(self.current_layer.subchannel_thresholds[0])
        if len(self.current_layer.subchannel_thresholds) >= 2:
            self.threshold2_spin.setValue(self.current_layer.subchannel_thresholds[1])

        self._updating = False
        self._update_source_visibility()
        self._update_alpha_source_visibility()

    def _update_source_visibility(self):
        """Update visibility of source-specific controls."""
        source_type = self.source_type_combo.currentIndex()

        # Hide all
        for i in range(self.spline_set_layout.count()):
            widget = self.spline_set_layout.itemAt(i).widget()
            if widget:
                widget.setVisible(False)

        for i in range(self.water_mask_layout.count()):
            widget = self.water_mask_layout.itemAt(i).widget()
            if widget:
                widget.setVisible(False)

        # Show relevant controls
        if source_type == 0:  # Distance from Path
            for i in range(self.spline_set_layout.count()):
                widget = self.spline_set_layout.itemAt(i).widget()
                if widget:
                    widget.setVisible(True)
        elif source_type == 1:  # Distance from Water
            for i in range(self.water_mask_layout.count()):
                widget = self.water_mask_layout.itemAt(i).widget()
                if widget:
                    widget.setVisible(True)

    def _on_layer_name_changed(self):
        """Handle layer name change."""
        if self._updating or not self.current_layer:
            return

        self.current_layer.name = self.layer_name_edit.text()

        # Update combo box text
        current_index = self.layer_combo.currentIndex()
        self.layer_combo.setItemText(current_index, self.current_layer.name)

        self.layer_modified.emit(self.current_layer.id)

    def _on_source_type_changed(self):
        """Handle source type change."""
        if self._updating or not self.current_layer:
            return

        source_type = self.source_type_combo.currentIndex()
        type_map = [
            IntensityFieldType.DISTANCE_FROM_PATH,
            IntensityFieldType.DISTANCE_FROM_WATER,
            IntensityFieldType.ALTITUDE,
            IntensityFieldType.SLOPE,
        ]

        self.current_layer.source.type = type_map[source_type]

        # Set reasonable defaults for min/max based on source type
        self._updating = True
        if source_type == 0:  # Distance from Path
            # Default: 0-500 pixel distance range
            self.current_layer.source.min_value = 0.0
            self.current_layer.source.max_value = 500.0
            self.min_value_spin.setValue(0.0)
            self.max_value_spin.setValue(500.0)
        elif source_type == 1:  # Distance from Water
            # Default: 0-100 pixel distance range (more realistic for typical water masks)
            # User should adjust based on their specific water coverage
            self.current_layer.source.min_value = 0.0
            self.current_layer.source.max_value = 100.0
            self.min_value_spin.setValue(0.0)
            self.max_value_spin.setValue(100.0)
        elif source_type == 2:  # Altitude
            # Default: Full 16-bit range (0-65535) for heightmaps
            self.current_layer.source.min_value = 0.0
            self.current_layer.source.max_value = 65535.0
            self.min_value_spin.setValue(0.0)
            self.max_value_spin.setValue(65535.0)
        elif source_type == 3:  # Slope
            # Default: 0-45 degree range
            self.current_layer.source.min_value = 0.0
            self.current_layer.source.max_value = 45.0
            self.min_value_spin.setValue(0.0)
            self.max_value_spin.setValue(45.0)
        self._updating = False

        self._update_source_visibility()
        self.layer_modified.emit(self.current_layer.id)

    def _on_source_parameter_changed(self):
        """Handle source parameter change."""
        if self._updating or not self.current_layer:
            return

        # Update source parameters based on type
        source_type = self.current_layer.source.type

        if source_type == IntensityFieldType.DISTANCE_FROM_PATH:
            # Get selected spline set ID
            current_index = self.spline_set_combo.currentIndex()
            if current_index >= 0:
                self.current_layer.source.spline_set_id = self.spline_set_combo.itemData(current_index)

        elif source_type == IntensityFieldType.DISTANCE_FROM_WATER:
            self.current_layer.source.water_mask_path = self.water_mask_path_edit.text()

        # Always update min/max/invert
        self.current_layer.source.min_value = self.min_value_spin.value()
        self.current_layer.source.max_value = self.max_value_spin.value()
        self.current_layer.source.invert = self.invert_checkbox.isChecked()

        self.layer_modified.emit(self.current_layer.id)

    def _browse_water_mask(self):
        """Browse for water mask file."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Water Mask",
            "",
            "PNG Images (*.png);;All Files (*)",
        )

        if file_path:
            self.water_mask_path_edit.setText(file_path)

    def _add_noise_layer(self):
        """Add a new noise layer."""
        if not self.current_layer:
            return

        noise_layer = self.current_layer.add_noise_layer()
        self._refresh_noise_layers()
        self.layer_modified.emit(self.current_layer.id)

    def _refresh_noise_layers(self):
        """Refresh noise layer widgets."""
        # Clear existing widgets
        while self.noise_list_layout.count():
            item = self.noise_list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        # Create widgets for each noise layer
        if self.current_layer:
            for i, noise_layer in enumerate(self.current_layer.noise_layers):
                widget = NoiseLayerWidget(noise_layer, i)
                widget.noise_changed.connect(lambda: self._on_noise_changed())
                widget.removal_requested.connect(lambda idx=i: self._remove_noise_layer(idx))
                self.noise_list_layout.addWidget(widget)

    def _on_noise_changed(self):
        """Handle noise layer parameter change."""
        if self.current_layer:
            self.layer_modified.emit(self.current_layer.id)

    def _remove_noise_layer(self, index: int):
        """Remove a noise layer by index."""
        if not self.current_layer:
            return

        self.current_layer.remove_noise_layer(index)
        self._refresh_noise_layers()
        self.layer_modified.emit(self.current_layer.id)

    # ===== ALPHA SOURCE HANDLERS =====

    def _on_alpha_source_type_changed(self):
        """Handle alpha source type change."""
        if self._updating or not self.current_layer:
            return

        source_type = self.alpha_source_type_combo.currentIndex()
        type_map = [
            IntensityFieldType.DISTANCE_FROM_PATH,
            IntensityFieldType.DISTANCE_FROM_WATER,
            IntensityFieldType.ALTITUDE,
            IntensityFieldType.SLOPE,
        ]

        self.current_layer.alpha_source.type = type_map[source_type]

        # Set reasonable defaults for min/max based on source type
        self._updating = True
        if source_type == 0:  # Distance from Path
            self.current_layer.alpha_source.min_value = 0.0
            self.current_layer.alpha_source.max_value = 500.0
            self.alpha_min_value_spin.setValue(0.0)
            self.alpha_max_value_spin.setValue(500.0)
        elif source_type == 1:  # Distance from Water
            self.current_layer.alpha_source.min_value = 0.0
            self.current_layer.alpha_source.max_value = 100.0
            self.alpha_min_value_spin.setValue(0.0)
            self.alpha_max_value_spin.setValue(100.0)
        elif source_type == 2:  # Altitude
            self.current_layer.alpha_source.min_value = 0.0
            self.current_layer.alpha_source.max_value = 65535.0
            self.alpha_min_value_spin.setValue(0.0)
            self.alpha_max_value_spin.setValue(65535.0)
        elif source_type == 3:  # Slope
            self.current_layer.alpha_source.min_value = 0.0
            self.current_layer.alpha_source.max_value = 45.0
            self.alpha_min_value_spin.setValue(0.0)
            self.alpha_max_value_spin.setValue(45.0)
        self._updating = False

        self._update_alpha_source_visibility()
        self.layer_modified.emit(self.current_layer.id)

    def _on_alpha_source_parameter_changed(self):
        """Handle alpha source parameter change."""
        if self._updating or not self.current_layer:
            return

        # Update spline set ID
        if self.alpha_spline_set_combo.currentData():
            self.current_layer.alpha_source.spline_set_id = self.alpha_spline_set_combo.currentData()

        # Update water mask path
        self.current_layer.alpha_source.water_mask_path = self.alpha_water_mask_path_edit.text()

        # Update min/max values
        self.current_layer.alpha_source.min_value = self.alpha_min_value_spin.value()
        self.current_layer.alpha_source.max_value = self.alpha_max_value_spin.value()

        # Update invert
        self.current_layer.alpha_source.invert = self.alpha_invert_checkbox.isChecked()

        self.layer_modified.emit(self.current_layer.id)

    def _update_alpha_source_visibility(self):
        """Update visibility of alpha source-specific controls."""
        source_type = self.alpha_source_type_combo.currentIndex()

        # Hide all
        for i in range(self.alpha_spline_set_layout.count()):
            widget = self.alpha_spline_set_layout.itemAt(i).widget()
            if widget:
                widget.setVisible(False)

        for i in range(self.alpha_water_mask_layout.count()):
            widget = self.alpha_water_mask_layout.itemAt(i).widget()
            if widget:
                widget.setVisible(False)

        # Show relevant controls
        if source_type == 0:  # Distance from Path
            for i in range(self.alpha_spline_set_layout.count()):
                widget = self.alpha_spline_set_layout.itemAt(i).widget()
                if widget:
                    widget.setVisible(True)
        elif source_type == 1:  # Distance from Water
            for i in range(self.alpha_water_mask_layout.count()):
                widget = self.alpha_water_mask_layout.itemAt(i).widget()
                if widget:
                    widget.setVisible(True)

    def _browse_alpha_water_mask(self):
        """Browse for alpha water mask PNG file."""
        from PySide6.QtWidgets import QFileDialog

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Water Mask PNG",
            "",
            "PNG Files (*.png);;All Files (*)"
        )

        if file_path and self.current_layer:
            self.alpha_water_mask_path_edit.setText(file_path)

    def _add_alpha_noise_layer(self):
        """Add a new alpha noise layer."""
        if not self.current_layer:
            return

        self.current_layer.add_alpha_noise_layer()
        self._refresh_alpha_noise_layers()
        self.layer_modified.emit(self.current_layer.id)

    def _refresh_alpha_noise_layers(self):
        """Refresh alpha noise layer widgets."""
        # Clear existing widgets
        while self.alpha_noise_list_layout.count():
            item = self.alpha_noise_list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        # Create widgets for each alpha noise layer
        if self.current_layer:
            for i, noise_layer in enumerate(self.current_layer.alpha_noise_layers):
                widget = NoiseLayerWidget(noise_layer, i)
                widget.noise_changed.connect(lambda: self._on_alpha_noise_changed())
                widget.removal_requested.connect(lambda idx=i: self._remove_alpha_noise_layer(idx))
                self.alpha_noise_list_layout.addWidget(widget)

    def _on_alpha_noise_changed(self):
        """Handle alpha noise layer parameter change."""
        if self.current_layer:
            self.layer_modified.emit(self.current_layer.id)

    def _remove_alpha_noise_layer(self, index: int):
        """Remove an alpha noise layer by index."""
        if not self.current_layer:
            return

        self.current_layer.remove_alpha_noise_layer(index)
        self._refresh_alpha_noise_layers()
        self.layer_modified.emit(self.current_layer.id)

    def _visualize_alpha_channel(self):
        """Generate and visualize the alpha channel with zero-line overlay."""
        if not self.current_layer:
            return

        # Emit signal to request alpha visualization
        # The app controller will handle generation and display
        from PySide6.QtCore import Signal

        # We need to emit a signal that the main app can handle
        # For now, trigger a regeneration and request alpha preview
        self.regenerate_and_preview.emit(f"{self.current_layer.name}_alpha")

    def _add_subchannel(self):
        """Add a new subchannel."""
        if not self.current_layer:
            return

        if len(self.current_layer.subchannels) >= 3:
            QMessageBox.warning(
                self,
                "Maximum Subchannels",
                "Maximum 3 subchannels allowed (R, G, B).",
            )
            return

        # Assign color based on index
        colors = [(255, 0, 0), (0, 255, 0), (0, 0, 255)]
        color = colors[len(self.current_layer.subchannels)]

        subchannel = self.current_layer.add_subchannel(
            name=f"Subchannel {len(self.current_layer.subchannels) + 1}",
            color=color,
        )

        self._refresh_subchannels()
        self.layer_modified.emit(self.current_layer.id)

    def _refresh_subchannels(self):
        """Refresh subchannel widgets."""
        # Clear existing widgets
        while self.subchannel_list_layout.count():
            item = self.subchannel_list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        # Create widgets for each subchannel
        if self.current_layer:
            for i, subchannel in enumerate(self.current_layer.subchannels):
                widget = SubchannelWidget(subchannel, i, self.species_groups)
                widget.subchannel_changed.connect(lambda: self._on_subchannel_changed())
                widget.removal_requested.connect(lambda idx=i: self._remove_subchannel(idx))
                self.subchannel_list_layout.addWidget(widget)

    def _on_subchannel_changed(self):
        """Handle subchannel parameter change."""
        if self.current_layer:
            self.layer_modified.emit(self.current_layer.id)

    def _remove_subchannel(self, index: int):
        """Remove a subchannel by index."""
        if not self.current_layer:
            return

        self.current_layer.remove_subchannel(index)
        self._refresh_subchannels()
        self.layer_modified.emit(self.current_layer.id)

    def _on_threshold_changed(self):
        """Handle threshold change."""
        if self._updating or not self.current_layer:
            return

        # Update thresholds list
        thresholds = []
        if self.threshold1_spin.value() > 0:
            thresholds.append(self.threshold1_spin.value())
        if self.threshold2_spin.value() > 0 and self.threshold2_spin.value() > self.threshold1_spin.value():
            thresholds.append(self.threshold2_spin.value())

        self.current_layer.set_subchannel_thresholds(thresholds)
        self.layer_modified.emit(self.current_layer.id)

    def _on_blur_changed(self):
        """Handle blur amount change."""
        if self._updating or not self.current_layer:
            return

        self.current_layer.blur_amount = self.blur_spin.value()
        self.layer_modified.emit(self.current_layer.id)

    def _on_regenerate_and_preview(self):
        """Handle regenerate and preview button click."""
        if not self.current_layer:
            return

        # Emit signal with layer name to preview
        # Check if we should preview RGBA or grayscale
        if self.current_layer.subchannels and len(self.current_layer.subchannels) > 0:
            # Has subchannels - preview RGBA composite
            preview_name = f"{self.current_layer.name}_RGBA"
        else:
            # No subchannels - preview grayscale intensity
            preview_name = self.current_layer.name

        self.regenerate_and_preview.emit(preview_name)
