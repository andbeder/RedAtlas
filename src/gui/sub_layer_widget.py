"""Widget for editing a sub-layer within a mask layer."""

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QSlider,
    QLineEdit,
    QGroupBox,
    QCheckBox,
    QPushButton,
    QListWidget,
    QListWidgetItem,
    QDoubleSpinBox,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QPalette, QDragEnterEvent, QDropEvent

from models.rule_parameters import SubLayer
from models.species import get_global_library


class SubLayerWidget(QWidget):
    """Widget for editing a single sub-layer.

    A sub-layer represents one of up to 3 sub-divisions within a mask layer,
    exported as R/G/B channels. Each sub-layer has environmental influence
    strengths that determine pixel assignment.

    Signals:
        sub_layer_changed: Emitted when any sub-layer parameter changes
        removal_requested: Emitted when user clicks remove button
    """

    sub_layer_changed = Signal()
    removal_requested = Signal()

    # RGB channel colors for visual identification
    CHANNEL_COLORS = {
        0: ("#ff4444", "R"),  # Red
        1: ("#44ff44", "G"),  # Green
        2: ("#4444ff", "B"),  # Blue
    }

    def __init__(self, sub_layer: SubLayer, channel_index: int, parent=None):
        """Initialize sub-layer widget.

        Args:
            sub_layer: SubLayer data model instance
            channel_index: RGB channel index (0=R, 1=G, 2=B)
            parent: Parent widget
        """
        super().__init__(parent)

        self.sub_layer = sub_layer
        self.channel_index = channel_index
        self._updating = False  # Prevent signal loops

        self._setup_ui()
        self._load_from_model()

    def _setup_ui(self):
        """Set up the UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        # Get channel color and label
        color, channel_label = self.CHANNEL_COLORS.get(self.channel_index, ("#888888", "?"))

        # Header with channel badge and name
        header_layout = QHBoxLayout()

        # Channel badge (colored)
        badge_label = QLabel(f"  {channel_label}  ")
        badge_label.setStyleSheet(f"background-color: {color}; color: white; font-weight: bold; border-radius: 3px;")
        header_layout.addWidget(badge_label)

        # Name field
        name_label = QLabel("Name:")
        header_layout.addWidget(name_label)

        self.name_edit = QLineEdit()
        self.name_edit.setText(self.sub_layer.name)
        self.name_edit.textChanged.connect(self._on_name_changed)
        self.name_edit.setPlaceholderText(f"Sub-layer {self.channel_index + 1}")
        header_layout.addWidget(self.name_edit)

        # Enabled checkbox
        self.enabled_checkbox = QCheckBox("Enabled")
        self.enabled_checkbox.setChecked(self.sub_layer.enabled)
        self.enabled_checkbox.toggled.connect(self._on_parameter_changed)
        header_layout.addWidget(self.enabled_checkbox)

        # Remove button
        self.remove_btn = QPushButton("Remove")
        self.remove_btn.clicked.connect(self.removal_requested.emit)
        header_layout.addWidget(self.remove_btn)

        layout.addLayout(header_layout)

        # Environmental Influences group
        influences_group = QGroupBox("Environmental Influences")
        influences_layout = QVBoxLayout(influences_group)

        # Hydrology strength slider
        influences_layout.addWidget(QLabel("Hydrology Strength (0 = disabled):"))
        self.hydrology_slider = self._create_slider(0, 100,
                                                      int(self.sub_layer.hydrology_strength * 100))
        influences_layout.addWidget(self.hydrology_slider)

        self.hydrology_label = QLabel(f"{self.sub_layer.hydrology_strength:.2f}")
        influences_layout.addWidget(self.hydrology_label)

        # Slope strength slider
        influences_layout.addWidget(QLabel("Slope Strength (0 = disabled):"))
        self.slope_slider = self._create_slider(0, 100,
                                                 int(self.sub_layer.slope_strength * 100))
        influences_layout.addWidget(self.slope_slider)

        self.slope_label = QLabel(f"{self.sub_layer.slope_strength:.2f}")
        influences_layout.addWidget(self.slope_label)

        # Noise modulation slider
        influences_layout.addWidget(QLabel("Noise Modulation:"))
        self.noise_slider = self._create_slider(0, 100,
                                                int(self.sub_layer.noise_modulation * 100))
        influences_layout.addWidget(self.noise_slider)

        self.noise_label = QLabel(f"{self.sub_layer.noise_modulation:.2f}")
        influences_layout.addWidget(self.noise_label)

        layout.addWidget(influences_group)

        # Species Assignment section
        species_group = QGroupBox("Species Assignments")
        species_layout = QVBoxLayout(species_group)

        # Drop zone label
        drop_label = QLabel("Drag species from library to assign:")
        drop_label.setStyleSheet("font-style: italic; color: #666;")
        species_layout.addWidget(drop_label)

        # Species list widget
        self.species_list = QListWidget()
        self.species_list.setMaximumHeight(120)
        self.species_list.setAcceptDrops(True)
        self.species_list.setDragDropMode(QListWidget.DropOnly)
        self.species_list.currentItemChanged.connect(self._on_species_selection_changed)
        species_layout.addWidget(self.species_list)

        # Species controls
        controls_layout = QHBoxLayout()

        # Density multiplier
        controls_layout.addWidget(QLabel("Density×:"))
        self.species_density_spin = QDoubleSpinBox()
        self.species_density_spin.setRange(0.0, 30.0)
        self.species_density_spin.setSingleStep(0.1)
        self.species_density_spin.setDecimals(2)
        self.species_density_spin.setValue(1.0)
        self.species_density_spin.valueChanged.connect(self._on_species_params_changed)
        controls_layout.addWidget(self.species_density_spin)

        # Weight
        controls_layout.addWidget(QLabel("Weight:"))
        self.species_weight_spin = QDoubleSpinBox()
        self.species_weight_spin.setRange(0.0, 1.0)
        self.species_weight_spin.setSingleStep(0.1)
        self.species_weight_spin.setDecimals(2)
        self.species_weight_spin.setValue(1.0)
        self.species_weight_spin.valueChanged.connect(self._on_species_params_changed)
        controls_layout.addWidget(self.species_weight_spin)

        # Remove button
        self.btn_remove_species = QPushButton("Remove")
        self.btn_remove_species.clicked.connect(self._remove_selected_species)
        self.btn_remove_species.setEnabled(False)
        controls_layout.addWidget(self.btn_remove_species)

        controls_layout.addStretch()
        species_layout.addLayout(controls_layout)

        layout.addWidget(species_group)

        # Enable drag and drop for this widget
        self.setAcceptDrops(True)

        # Populate existing species
        self._refresh_species_list()

    def _create_slider(self, min_val: int, max_val: int, default: int) -> QSlider:
        """Create a horizontal slider.

        Args:
            min_val: Minimum value
            max_val: Maximum value
            default: Default value

        Returns:
            Configured QSlider
        """
        slider = QSlider(Qt.Horizontal)
        slider.setMinimum(min_val)
        slider.setMaximum(max_val)
        slider.setValue(default)
        slider.valueChanged.connect(self._on_parameter_changed)
        return slider

    def _load_from_model(self):
        """Load values from data model into UI."""
        self._updating = True
        try:
            self.name_edit.setText(self.sub_layer.name)
            self.enabled_checkbox.setChecked(self.sub_layer.enabled)
            self.hydrology_slider.setValue(int(self.sub_layer.hydrology_strength * 100))
            self.slope_slider.setValue(int(self.sub_layer.slope_strength * 100))
            self.noise_slider.setValue(int(self.sub_layer.noise_modulation * 100))

            self._update_labels()
        finally:
            self._updating = False

    def _update_labels(self):
        """Update value labels."""
        self.hydrology_label.setText(f"{self.sub_layer.hydrology_strength:.2f}")
        self.slope_label.setText(f"{self.sub_layer.slope_strength:.2f}")
        self.noise_label.setText(f"{self.sub_layer.noise_modulation:.2f}")

    def _on_name_changed(self):
        """Handle name field changes."""
        if self._updating:
            return

        self.sub_layer.name = self.name_edit.text()
        self.sub_layer_changed.emit()

    def _on_parameter_changed(self):
        """Handle slider/checkbox changes."""
        if self._updating:
            return

        self._updating = True
        try:
            # Update model from UI
            self.sub_layer.enabled = self.enabled_checkbox.isChecked()
            self.sub_layer.hydrology_strength = self.hydrology_slider.value() / 100.0
            self.sub_layer.slope_strength = self.slope_slider.value() / 100.0
            self.sub_layer.noise_modulation = self.noise_slider.value() / 100.0

            # Update labels
            self._update_labels()

            # Emit signal
            self.sub_layer_changed.emit()
        finally:
            self._updating = False

    def get_sub_layer(self) -> SubLayer:
        """Get the SubLayer data model.

        Returns:
            SubLayer instance
        """
        return self.sub_layer

    def set_sub_layer(self, sub_layer: SubLayer):
        """Set the SubLayer data model and update UI.

        Args:
            sub_layer: SubLayer instance
        """
        self.sub_layer = sub_layer
        self._load_from_model()

    def _refresh_species_list(self):
        """Refresh the species list from sub-layer data model."""
        self.species_list.clear()

        library = get_global_library()

        for assignment in self.sub_layer.species_assignments:
            # Get species from library
            species = library.get_species(assignment.species_name)
            if species:
                display_text = f"{species.display_name} (×{assignment.density_multiplier:.1f}, w={assignment.weight:.2f})"
            else:
                display_text = f"{assignment.species_name} [NOT FOUND] (×{assignment.density_multiplier:.1f}, w={assignment.weight:.2f})"

            item = QListWidgetItem(display_text)
            item.setData(Qt.UserRole, assignment.species_name)
            self.species_list.addItem(item)

    def _on_species_selection_changed(self, current, previous):
        """Handle species selection change."""
        if current is None:
            self.btn_remove_species.setEnabled(False)
            self.species_density_spin.setEnabled(False)
            self.species_weight_spin.setEnabled(False)
            return

        # Enable controls
        self.btn_remove_species.setEnabled(True)
        self.species_density_spin.setEnabled(True)
        self.species_weight_spin.setEnabled(True)

        # Load species parameters
        species_name = current.data(Qt.UserRole)
        for assignment in self.sub_layer.species_assignments:
            if assignment.species_name == species_name:
                self._updating = True
                self.species_density_spin.setValue(assignment.density_multiplier)
                self.species_weight_spin.setValue(assignment.weight)
                self._updating = False
                break

    def _on_species_params_changed(self):
        """Handle species parameter changes."""
        if self._updating:
            return

        current_item = self.species_list.currentItem()
        if not current_item:
            return

        species_name = current_item.data(Qt.UserRole)

        # Update assignment
        for assignment in self.sub_layer.species_assignments:
            if assignment.species_name == species_name:
                assignment.density_multiplier = self.species_density_spin.value()
                assignment.weight = self.species_weight_spin.value()

                # Refresh list display
                self._refresh_species_list()

                # Restore selection
                for i in range(self.species_list.count()):
                    item = self.species_list.item(i)
                    if item.data(Qt.UserRole) == species_name:
                        self.species_list.setCurrentItem(item)
                        break

                # Emit signal
                self.sub_layer_changed.emit()
                break

    def _remove_selected_species(self):
        """Remove the selected species assignment."""
        current_item = self.species_list.currentItem()
        if not current_item:
            return

        species_name = current_item.data(Qt.UserRole)

        try:
            self.sub_layer.remove_species(species_name)
            self._refresh_species_list()
            self.sub_layer_changed.emit()
        except ValueError as e:
            print(f"Error removing species: {e}")

    def dragEnterEvent(self, event: QDragEnterEvent):
        """Handle drag enter event."""
        if event.mimeData().hasText():
            # Check if it's a species name
            species_name = event.mimeData().text()
            library = get_global_library()
            if library.get_species(species_name):
                event.acceptProposedAction()
            else:
                event.ignore()
        else:
            event.ignore()

    def dropEvent(self, event: QDropEvent):
        """Handle drop event."""
        species_name = event.mimeData().text()

        # Check if already assigned
        for assignment in self.sub_layer.species_assignments:
            if assignment.species_name == species_name:
                print(f"Species '{species_name}' is already assigned to this sub-layer")
                event.ignore()
                return

        # Add species to sub-layer
        try:
            self.sub_layer.add_species(species_name, density_multiplier=1.0, weight=1.0)
            self._refresh_species_list()
            self.sub_layer_changed.emit()
            event.acceptProposedAction()
        except ValueError as e:
            print(f"Error adding species: {e}")
            event.ignore()
