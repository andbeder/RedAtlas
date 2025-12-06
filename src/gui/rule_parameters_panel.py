"""Rule parameters panel for configuring mask generation."""

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGroupBox,
    QLabel,
    QSlider,
    QComboBox,
    QCheckBox,
    QPushButton,
    QRadioButton,
    QButtonGroup,
    QTabWidget,
    QLineEdit,
    QInputDialog,
    QMessageBox,
)
from PySide6.QtCore import Qt, Signal

from models.rule_parameters import RuleParameters, FalloffCurve, MaskLayer, SubLayer
from gui.sub_layer_widget import SubLayerWidget


class RuleParametersPanel(QWidget):
    """Panel for configuring mask generation rules.

    Signals:
        parameters_changed: Emitted when any parameter changes
        preview_mode_changed: Emitted when preview mode changes (mode_name)
        regenerate_requested: Emitted when user requests regeneration
    """

    parameters_changed = Signal(RuleParameters)
    preview_mode_changed = Signal(str)
    regenerate_requested = Signal()

    def __init__(self, parent=None):
        """Initialize rule parameters panel."""
        super().__init__(parent)

        self.rules = RuleParameters.get_defaults()
        self.intensity_layers = []  # List of IntensityLayer objects (Phase 3.5)
        self._updating = False  # Prevent signal loops
        self._mask_tabs = {}  # Map of mask name -> tab widget

        self._setup_ui()

    def _setup_ui(self):
        """Set up the UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Create tab widget
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        # Global parameters tab
        self._create_global_tab()

        # Preview tab
        self._create_preview_tab()

        # Connect signals
        self.path_width_slider.valueChanged.connect(
            lambda v: self._update_label(self.path_width_label, v)
        )

    def _create_global_tab(self):
        """Create the global parameters tab."""
        global_tab = QWidget()
        global_layout = QVBoxLayout(global_tab)
        global_layout.setContentsMargins(5, 5, 5, 5)

        # Path width slider
        global_layout.addWidget(QLabel("Path Width (px):"))
        self.path_width_slider = self._create_slider(1, 100, 8)
        self.path_width_label = QLabel("8")
        global_layout.addWidget(self.path_width_slider)
        global_layout.addWidget(self.path_width_label)

        # Falloff curve combo
        global_layout.addWidget(QLabel("Falloff Curve:"))
        self.falloff_combo = QComboBox()
        self.falloff_combo.addItems(["linear", "smoothstep", "gaussian"])
        self.falloff_combo.setCurrentText("smoothstep")
        self.falloff_combo.currentTextChanged.connect(self._on_parameter_changed)
        global_layout.addWidget(self.falloff_combo)

        # Seed control
        global_layout.addWidget(QLabel("Random Seed:"))
        self.seed_spin = QLineEdit()
        self.seed_spin.setText("0")
        self.seed_spin.textChanged.connect(self._on_parameter_changed)
        global_layout.addWidget(self.seed_spin)

        global_layout.addStretch()
        self.tabs.addTab(global_tab, "Global")

    def _create_preview_tab(self):
        """Create the preview tab."""
        preview_tab = QWidget()
        preview_layout = QVBoxLayout(preview_tab)
        preview_layout.setContentsMargins(5, 5, 5, 5)

        # Add/Remove mask buttons
        btn_layout = QHBoxLayout()
        self.btn_add_mask = QPushButton("Add Mask Layer")
        self.btn_add_mask.clicked.connect(self._add_mask_layer)
        btn_layout.addWidget(self.btn_add_mask)

        self.btn_remove_mask = QPushButton("Remove Layer")
        self.btn_remove_mask.clicked.connect(self._remove_mask_layer)
        btn_layout.addWidget(self.btn_remove_mask)

        preview_layout.addLayout(btn_layout)

        preview_layout.addWidget(QLabel("Preview Mode:"))

        self.preview_buttons = QButtonGroup(self)

        # Container for preview mode radio buttons
        self.preview_container = QWidget()
        self.preview_container_layout = QVBoxLayout(self.preview_container)
        self.preview_container_layout.setContentsMargins(0, 0, 0, 0)
        preview_layout.addWidget(self.preview_container)

        # Create initial preview modes
        self._update_preview_modes()

        self.btn_regenerate = QPushButton("Regenerate Masks")
        self.btn_regenerate.clicked.connect(self.regenerate_requested.emit)
        preview_layout.addWidget(self.btn_regenerate)

        preview_layout.addStretch()
        self.tabs.addTab(preview_tab, "Preview & Layers")

    def _update_preview_modes(self):
        """Update preview mode radio buttons based on current masks."""
        # Remember current selection
        current_mode = None
        for btn in self.preview_buttons.buttons():
            if btn.isChecked():
                current_mode = btn.property("mode")
                break

        # Temporarily block signals to prevent unwanted emissions
        self.preview_buttons.blockSignals(True)

        # Clear existing buttons
        while self.preview_buttons.buttons():
            btn = self.preview_buttons.buttons()[0]
            self.preview_buttons.removeButton(btn)
            self.preview_container_layout.removeWidget(btn)
            btn.deleteLater()

        # Base modes
        modes = [
            ("Heightmap Only", "heightmap"),
            ("Splines Only", "splines"),
        ]

        # Add custom masks (sorted by priority)
        sorted_masks = sorted(
            self.rules.custom_masks.items(),
            key=lambda x: x[1].priority
        )
        for name, layer in sorted_masks:
            modes.append((f"{name} Mask", name))

            # Add RGB sub-layer preview modes if sub-layers exist
            if layer.sub_layers:
                for i, sub_layer in enumerate(layer.sub_layers):
                    channel_names = ["R", "G", "B"]
                    modes.append((f"  └─ {name} {channel_names[i]} ({sub_layer.name})", f"{name}_rgb_{i}"))

        # Add intensity layers (Phase 3.5)
        if self.intensity_layers:
            modes.append(("─── Intensity Layers ───", None))  # Section header (disabled)

            # Sort by priority
            sorted_intensity_layers = sorted(self.intensity_layers, key=lambda l: l.priority)

            for layer in sorted_intensity_layers:
                if not layer.enabled:
                    continue  # Skip disabled layers

                # Add grayscale intensity field
                modes.append((f"📊 {layer.name}", layer.name))

                # Add RGB subchannel view if subchannels exist
                if layer.subchannels and len(layer.subchannels) > 0:
                    modes.append((f"  └─ 🎨 {layer.name} (RGB)", f"{layer.name}_RGB"))

                    # Add individual subchannel views
                    for i, subchannel in enumerate(layer.subchannels):
                        channel_names = ["R", "G", "B"]
                        channel_colors = ["🔴", "🟢", "🔵"]
                        modes.append((
                            f"     └─ {channel_colors[i]} {subchannel.name}",
                            f"{layer.name}_subchannel_{i}"
                        ))

        # Add composite modes
        modes.append(("Layered Composite", "_composite"))
        modes.append(("Composite RGB", "composite"))

        # Create radio buttons
        mode_found = False
        for i, (label, mode) in enumerate(modes):
            radio = QRadioButton(label)
            radio.setProperty("mode", mode)

            # Disable section headers (mode=None)
            if mode is None:
                radio.setEnabled(False)
                radio.setStyleSheet("QRadioButton { font-weight: bold; color: #666; }")
            else:
                radio.toggled.connect(
                    lambda checked, m=mode: checked and self.preview_mode_changed.emit(m)
                )

            self.preview_buttons.addButton(radio, i)
            self.preview_container_layout.addWidget(radio)

            # Restore previous selection if it still exists
            if mode == current_mode:
                radio.setChecked(True)
                mode_found = True

        # If previous mode not found, default to heightmap
        if not mode_found and self.preview_buttons.buttons():
            self.preview_buttons.button(0).setChecked(True)

        # Re-enable signals
        self.preview_buttons.blockSignals(False)

    def _add_mask_layer(self):
        """Add a new custom mask layer."""
        # Get layer name
        name, ok = QInputDialog.getText(self, "New Mask Layer", "Layer name:")
        if not ok or not name:
            return

        # Validate name
        if name == "path":
            QMessageBox.warning(self, "Invalid Name", "Cannot use 'path' as a layer name.")
            return

        if name in self.rules.custom_masks:
            QMessageBox.warning(self, "Duplicate Name", f"Layer '{name}' already exists.")
            return

        # Get band start
        band_start, ok = QInputDialog.getDouble(
            self, "Band Start", f"Band start distance (px) for '{name}':",
            40.0, 0.0, 1000.0, 1
        )
        if not ok:
            return

        # Get band end
        band_end, ok = QInputDialog.getDouble(
            self, "Band End", f"Band end distance (px) for '{name}':",
            100.0, band_start + 1, 1000.0, 1
        )
        if not ok:
            return

        # Create the layer
        try:
            layer = self.rules.add_mask_layer(name, band_start, band_end)
            self._create_custom_mask_tab(name, layer)
            self._update_preview_modes()  # Update preview options
            self.parameters_changed.emit(self.rules)
            QMessageBox.information(self, "Success", f"Added layer '{name}'")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to add layer:\n{str(e)}")

    def _remove_mask_layer(self):
        """Remove a custom mask layer."""
        if not self.rules.custom_masks:
            QMessageBox.information(self, "No Layers", "No custom layers to remove.")
            return

        # Get list of custom mask names
        names = list(self.rules.custom_masks.keys())
        name, ok = QInputDialog.getItem(
            self, "Remove Mask Layer", "Select layer to remove:", names, 0, False
        )
        if not ok or not name:
            return

        # Confirm removal
        reply = QMessageBox.question(
            self, "Confirm Removal", f"Remove layer '{name}'?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return

        # Remove the layer
        try:
            self.rules.remove_mask_layer(name)

            # Remove the tab
            if name in self._mask_tabs:
                tab_widget = self._mask_tabs[name]
                index = self.tabs.indexOf(tab_widget)
                if index >= 0:
                    self.tabs.removeTab(index)
                del self._mask_tabs[name]

            self._update_preview_modes()  # Update preview options
            self.parameters_changed.emit(self.rules)
            QMessageBox.information(self, "Success", f"Removed layer '{name}'")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to remove layer:\n{str(e)}")

    def _create_custom_mask_tab(self, name: str, layer: MaskLayer):
        """Create a tab for a custom mask layer with dynamic noise layers.

        Args:
            name: Mask layer name
            layer: MaskLayer instance
        """
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(5, 5, 5, 5)

        # Band configuration (editable)
        layout.addWidget(QLabel("Band Start (px):"))
        band_start_slider = QSlider(Qt.Horizontal)
        band_start_slider.setMinimum(0)
        band_start_slider.setMaximum(200)
        band_start_slider.setValue(int(layer.band_start_px))
        band_start_slider.setProperty("mask_name", name)
        band_start_slider.valueChanged.connect(self._on_custom_band_changed)
        setattr(self, f"mask_{name}_band_start", band_start_slider)
        layout.addWidget(band_start_slider)

        band_start_label = QLabel(f"{layer.band_start_px:.1f}")
        setattr(self, f"mask_{name}_band_start_label", band_start_label)
        layout.addWidget(band_start_label)

        layout.addWidget(QLabel("Band End (px):"))
        band_end_slider = QSlider(Qt.Horizontal)
        band_end_slider.setMinimum(1)
        band_end_slider.setMaximum(200)
        band_end_slider.setValue(int(layer.band_end_px))
        band_end_slider.setProperty("mask_name", name)
        band_end_slider.valueChanged.connect(self._on_custom_band_changed)
        setattr(self, f"mask_{name}_band_end", band_end_slider)
        layout.addWidget(band_end_slider)

        band_end_label = QLabel(f"{layer.band_end_px:.1f}")
        setattr(self, f"mask_{name}_band_end_label", band_end_label)
        layout.addWidget(band_end_label)

        layout.addWidget(QLabel("--- Mask Settings ---"))

        # Enabled checkbox
        enabled_cb = QCheckBox("Enabled")
        enabled_cb.setChecked(layer.settings.enabled)
        enabled_cb.setProperty("mask_name", name)
        enabled_cb.toggled.connect(self._on_custom_parameter_changed)
        setattr(self, f"mask_{name}_enabled", enabled_cb)
        layout.addWidget(enabled_cb)

        # Invert checkbox
        invert_cb = QCheckBox("Invert")
        invert_cb.setChecked(layer.settings.invert)
        invert_cb.setProperty("mask_name", name)
        invert_cb.toggled.connect(self._on_custom_parameter_changed)
        setattr(self, f"mask_{name}_invert", invert_cb)
        layout.addWidget(invert_cb)

        # Strength slider
        layout.addWidget(QLabel("Strength:"))
        strength_slider = QSlider(Qt.Horizontal)
        strength_slider.setMinimum(0)
        strength_slider.setMaximum(100)
        strength_slider.setValue(int(layer.settings.strength * 100))
        strength_slider.setProperty("mask_name", name)
        strength_slider.valueChanged.connect(self._on_custom_parameter_changed)
        setattr(self, f"mask_{name}_strength", strength_slider)
        layout.addWidget(strength_slider)

        strength_label = QLabel(f"{layer.settings.strength:.2f}")
        setattr(self, f"mask_{name}_strength_label", strength_label)
        layout.addWidget(strength_label)

        # Blur amount slider
        layout.addWidget(QLabel("Blur Amount (px):"))
        blur_slider = QSlider(Qt.Horizontal)
        blur_slider.setMinimum(0)
        blur_slider.setMaximum(50)
        blur_slider.setValue(int(layer.settings.blur_amount * 10))  # 0-5.0 range with 0.1 precision
        blur_slider.setProperty("mask_name", name)
        blur_slider.valueChanged.connect(self._on_custom_parameter_changed)
        setattr(self, f"mask_{name}_blur", blur_slider)
        layout.addWidget(blur_slider)

        blur_label = QLabel(f"{layer.settings.blur_amount:.1f}")
        setattr(self, f"mask_{name}_blur_label", blur_label)
        layout.addWidget(blur_label)

        # Noise layers section
        layout.addWidget(QLabel("--- Noise Layers ---"))

        # Add Noise button
        add_noise_btn = QPushButton("Add Noise Layer")
        add_noise_btn.setProperty("mask_name", name)
        add_noise_btn.clicked.connect(lambda checked=False, n=name: self._add_noise_layer(n))
        layout.addWidget(add_noise_btn)

        # Container for noise layers (will be dynamically populated)
        noise_container = QWidget()
        noise_layout = QVBoxLayout(noise_container)
        noise_layout.setContentsMargins(0, 0, 0, 0)
        setattr(self, f"mask_{name}_noise_container", noise_container)
        setattr(self, f"mask_{name}_noise_layout", noise_layout)
        layout.addWidget(noise_container)

        # Populate existing noise layers
        self._refresh_noise_layers(name, layer)

        # Sub-Layers section (Phase 2.4.1)
        layout.addWidget(QLabel("--- Sub-Layers (RGB Channels) ---"))

        # Add Sub-Layer button
        add_sublayer_btn = QPushButton("Add Sub-Layer")
        add_sublayer_btn.setProperty("mask_name", name)
        add_sublayer_btn.clicked.connect(lambda checked=False, n=name: self._add_sub_layer(n))
        # Disable if already have 3 sub-layers
        add_sublayer_btn.setEnabled(len(layer.sub_layers) < 3)
        setattr(self, f"mask_{name}_add_sublayer_btn", add_sublayer_btn)
        layout.addWidget(add_sublayer_btn)

        # Container for sub-layers (will be dynamically populated)
        sublayer_container = QWidget()
        sublayer_layout = QVBoxLayout(sublayer_container)
        sublayer_layout.setContentsMargins(0, 0, 0, 0)
        setattr(self, f"mask_{name}_sublayer_container", sublayer_container)
        setattr(self, f"mask_{name}_sublayer_layout", sublayer_layout)
        layout.addWidget(sublayer_container)

        # Populate existing sub-layers
        self._refresh_sub_layers(name, layer)

        # Regenerate button for this mask
        regenerate_btn = QPushButton("Regenerate & Preview This Mask")
        regenerate_btn.clicked.connect(lambda checked=False, n=name: self._regenerate_and_preview(n))
        layout.addWidget(regenerate_btn)

        layout.addStretch()

        # Insert before the Preview tab (which is always last)
        insert_index = self.tabs.count() - 1
        self.tabs.insertTab(insert_index, tab, name)
        self._mask_tabs[name] = tab

    def _create_slider(self, min_val: int, max_val: int, default: int) -> QSlider:
        """Create a horizontal slider."""
        slider = QSlider(Qt.Horizontal)
        slider.setMinimum(min_val)
        slider.setMaximum(max_val)
        slider.setValue(default)
        slider.valueChanged.connect(self._on_parameter_changed)
        return slider

    def _update_label(self, label: QLabel, value: int):
        """Update a label with slider value."""
        label.setText(str(value))

    def _on_parameter_changed(self):
        """Handle global parameter changes."""
        if self._updating:
            return

        self._updating = True
        try:
            # Update global parameters
            self.rules.path_width_px = float(self.path_width_slider.value())
            self.rules.falloff_curve = FalloffCurve(self.falloff_combo.currentText())

            # Note: Seed is handled by app.py via project, not rules
            self.parameters_changed.emit(self.rules)
        finally:
            self._updating = False

    def _on_custom_band_changed(self):
        """Handle custom mask band parameter changes."""
        if self._updating:
            return

        sender = self.sender()
        mask_name = sender.property("mask_name")

        if not mask_name or mask_name not in self.rules.custom_masks:
            return

        self._updating = True
        try:
            layer = self.rules.custom_masks[mask_name]

            # Update band start/end
            band_start_slider = getattr(self, f"mask_{mask_name}_band_start", None)
            if band_start_slider:
                layer.band_start_px = float(band_start_slider.value())
                band_start_label = getattr(self, f"mask_{mask_name}_band_start_label", None)
                if band_start_label:
                    band_start_label.setText(f"{layer.band_start_px:.1f}")

            band_end_slider = getattr(self, f"mask_{mask_name}_band_end", None)
            if band_end_slider:
                layer.band_end_px = float(band_end_slider.value())
                band_end_label = getattr(self, f"mask_{mask_name}_band_end_label", None)
                if band_end_label:
                    band_end_label.setText(f"{layer.band_end_px:.1f}")

            self.parameters_changed.emit(self.rules)
        finally:
            self._updating = False

    def _on_custom_parameter_changed(self):
        """Handle custom mask parameter changes."""
        if self._updating:
            return

        sender = self.sender()
        mask_name = sender.property("mask_name")

        if not mask_name or mask_name not in self.rules.custom_masks:
            return

        self._updating = True
        try:
            layer = self.rules.custom_masks[mask_name]

            # Update settings from UI
            enabled_cb = getattr(self, f"mask_{mask_name}_enabled", None)
            if enabled_cb:
                layer.settings.enabled = enabled_cb.isChecked()

            invert_cb = getattr(self, f"mask_{mask_name}_invert", None)
            if invert_cb:
                layer.settings.invert = invert_cb.isChecked()

            strength_slider = getattr(self, f"mask_{mask_name}_strength", None)
            if strength_slider:
                layer.settings.strength = strength_slider.value() / 100.0
                strength_label = getattr(self, f"mask_{mask_name}_strength_label", None)
                if strength_label:
                    strength_label.setText(f"{layer.settings.strength:.2f}")

            blur_slider = getattr(self, f"mask_{mask_name}_blur", None)
            if blur_slider:
                layer.settings.blur_amount = blur_slider.value() / 10.0
                blur_label = getattr(self, f"mask_{mask_name}_blur_label", None)
                if blur_label:
                    blur_label.setText(f"{layer.settings.blur_amount:.1f}")

            self.parameters_changed.emit(self.rules)
        finally:
            self._updating = False

    def get_rule_parameters(self) -> RuleParameters:
        """Get current rule parameters."""
        return self.rules

    def set_rule_parameters(self, rules: RuleParameters):
        """Set rule parameters and update UI."""
        self._updating = True
        try:
            self.rules = rules

            # Update global parameters
            self.path_width_slider.setValue(int(rules.path_width_px))
            self.falloff_combo.setCurrentText(rules.falloff_curve.value)

            # Clear existing custom mask tabs
            for name in list(self._mask_tabs.keys()):
                tab_widget = self._mask_tabs[name]
                index = self.tabs.indexOf(tab_widget)
                if index >= 0:
                    self.tabs.removeTab(index)
            self._mask_tabs.clear()

            # Recreate custom mask tabs
            for name, layer in rules.custom_masks.items():
                self._create_custom_mask_tab(name, layer)

                # Update band sliders
                band_start_slider = getattr(self, f"mask_{name}_band_start", None)
                if band_start_slider:
                    band_start_slider.setValue(int(layer.band_start_px))

                band_end_slider = getattr(self, f"mask_{name}_band_end", None)
                if band_end_slider:
                    band_end_slider.setValue(int(layer.band_end_px))

            # Update preview modes
            self._update_preview_modes()

        finally:
            self._updating = False

    def set_seed(self, seed: int):
        """Set the random seed value."""
        self.seed_spin.setText(str(seed))

    def get_seed(self) -> int:
        """Get the random seed value."""
        try:
            return int(self.seed_spin.text())
        except ValueError:
            return 0

    def set_intensity_layers(self, layers: list):
        """Set intensity layers and update preview dropdown (Phase 3.5).

        Args:
            layers: List of IntensityLayer objects
        """
        self.intensity_layers = layers
        self._update_preview_modes()

    def _add_noise_layer(self, mask_name: str):
        """Add a new noise layer to a mask.

        Args:
            mask_name: Name of the mask
        """
        if mask_name not in self.rules.custom_masks:
            return

        layer = self.rules.custom_masks[mask_name]
        # Add noise layer (seed_offset is randomly generated)
        layer.settings.add_noise_layer(frequency=100.0, strength=0.5)

        # Refresh the noise layers UI
        self._refresh_noise_layers(mask_name, layer)
        self.parameters_changed.emit(self.rules)

    def _remove_noise_layer(self, mask_name: str, noise_index: int):
        """Remove a noise layer from a mask.

        Args:
            mask_name: Name of the mask
            noise_index: Index of the noise layer to remove
        """
        if mask_name not in self.rules.custom_masks:
            return

        layer = self.rules.custom_masks[mask_name]
        layer.settings.remove_noise_layer(noise_index)

        # Refresh the noise layers UI
        self._refresh_noise_layers(mask_name, layer)
        self.parameters_changed.emit(self.rules)

    def _refresh_noise_layers(self, mask_name: str, layer: MaskLayer):
        """Refresh the noise layers UI for a mask.

        Args:
            mask_name: Name of the mask
            layer: MaskLayer instance
        """
        noise_layout = getattr(self, f"mask_{mask_name}_noise_layout", None)
        if not noise_layout:
            return

        # Clear existing widgets
        while noise_layout.count():
            item = noise_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        # Add widget for each noise layer
        for i, noise_layer in enumerate(layer.settings.noise_layers):
            self._create_noise_layer_widget(mask_name, i, noise_layer, noise_layout)

    def _create_noise_layer_widget(self, mask_name: str, index: int, noise_layer, parent_layout):
        """Create UI widgets for a single noise layer.

        Args:
            mask_name: Name of the mask
            index: Index of the noise layer
            noise_layer: NoiseLayer instance
            parent_layout: Layout to add widgets to
        """
        # Group box for this noise layer
        group = QGroupBox(f"Noise Layer {index + 1}")
        layout = QVBoxLayout(group)

        # Frequency
        layout.addWidget(QLabel("Frequency (px wavelength):"))
        freq_slider = QSlider(Qt.Horizontal)
        freq_slider.setMinimum(10)
        freq_slider.setMaximum(1000)
        freq_slider.setValue(int(noise_layer.frequency))
        freq_slider.setProperty("mask_name", mask_name)
        freq_slider.setProperty("noise_index", index)
        freq_slider.valueChanged.connect(self._on_noise_layer_changed)
        layout.addWidget(freq_slider)

        freq_label = QLabel(f"{int(noise_layer.frequency)}")
        setattr(self, f"mask_{mask_name}_noise_{index}_freq_label", freq_label)
        layout.addWidget(freq_label)

        # Strength (scale 0-10)
        layout.addWidget(QLabel("Strength (0-10):"))
        strength_slider = QSlider(Qt.Horizontal)
        strength_slider.setMinimum(0)
        strength_slider.setMaximum(1000)  # 0-10.00
        strength_slider.setValue(int(noise_layer.strength * 100))
        strength_slider.setProperty("mask_name", mask_name)
        strength_slider.setProperty("noise_index", index)
        strength_slider.valueChanged.connect(self._on_noise_layer_changed)
        layout.addWidget(strength_slider)

        strength_label = QLabel(f"{noise_layer.strength:.2f}")
        setattr(self, f"mask_{mask_name}_noise_{index}_strength_label", strength_label)
        layout.addWidget(strength_label)

        # Seed offset (readonly display)
        seed_label = QLabel(f"Seed Offset: {noise_layer.seed_offset}")
        layout.addWidget(seed_label)

        # Delete button
        delete_btn = QPushButton("Delete This Noise Layer")
        delete_btn.clicked.connect(lambda: self._remove_noise_layer(mask_name, index))
        layout.addWidget(delete_btn)

        parent_layout.addWidget(group)

    def _on_noise_layer_changed(self):
        """Handle noise layer parameter changes."""
        if self._updating:
            return

        sender = self.sender()
        mask_name = sender.property("mask_name")
        noise_index = sender.property("noise_index")

        if not mask_name or mask_name not in self.rules.custom_masks or noise_index is None:
            return

        self._updating = True
        try:
            layer = self.rules.custom_masks[mask_name]
            if noise_index >= len(layer.settings.noise_layers):
                return

            noise_layer = layer.settings.noise_layers[noise_index]

            # Get the labels for this noise layer
            freq_label = getattr(self, f"mask_{mask_name}_noise_{noise_index}_freq_label", None)
            strength_label = getattr(self, f"mask_{mask_name}_noise_{noise_index}_strength_label", None)

            # Determine which slider this is by checking value range
            if sender.maximum() == 1000 and sender.minimum() == 10:
                # Frequency slider (range 10-1000)
                noise_layer.frequency = float(sender.value())
                if freq_label:
                    freq_label.setText(f"{int(noise_layer.frequency)}")
            elif sender.maximum() == 1000 and sender.minimum() == 0:
                # Strength slider (range 0-1000, maps to 0-10.0)
                noise_layer.strength = sender.value() / 100.0
                if strength_label:
                    strength_label.setText(f"{noise_layer.strength:.2f}")

            self.parameters_changed.emit(self.rules)
        finally:
            self._updating = False

    def _regenerate_and_preview(self, mask_name: str):
        """Regenerate masks and switch preview to the specified mask.

        Args:
            mask_name: Name of the mask to preview (e.g., custom mask name)
        """
        # Trigger regeneration
        self.regenerate_requested.emit()

        # Switch to the specified mask preview mode
        self.preview_mode_changed.emit(mask_name)

    def _add_sub_layer(self, mask_name: str):
        """Add a new sub-layer to a mask.

        Args:
            mask_name: Name of the mask
        """
        if mask_name not in self.rules.custom_masks:
            return

        layer = self.rules.custom_masks[mask_name]

        # Check if already have 3 sub-layers
        if len(layer.sub_layers) >= 3:
            QMessageBox.warning(self, "Maximum Sub-Layers", "Cannot add more than 3 sub-layers (R, G, B channels).")
            return

        # Add sub-layer with default name
        channel_index = len(layer.sub_layers)
        channel_names = ["R", "G", "B"]
        default_name = f"{mask_name} {channel_names[channel_index]}"

        layer.add_sub_layer(
            name=default_name,
            hydrology_strength=0.0,
            slope_strength=0.0,
            noise_modulation=0.0
        )

        # Refresh the sub-layers UI
        self._refresh_sub_layers(mask_name, layer)
        self.parameters_changed.emit(self.rules)

    def _remove_sub_layer(self, mask_name: str, sublayer_index: int):
        """Remove a sub-layer from a mask.

        Args:
            mask_name: Name of the mask
            sublayer_index: Index of the sub-layer to remove
        """
        if mask_name not in self.rules.custom_masks:
            return

        layer = self.rules.custom_masks[mask_name]
        layer.remove_sub_layer(sublayer_index)

        # Refresh the sub-layers UI
        self._refresh_sub_layers(mask_name, layer)
        self.parameters_changed.emit(self.rules)

    def _refresh_sub_layers(self, mask_name: str, layer: MaskLayer):
        """Refresh the sub-layers UI for a mask.

        Args:
            mask_name: Name of the mask
            layer: MaskLayer instance
        """
        sublayer_layout = getattr(self, f"mask_{mask_name}_sublayer_layout", None)
        if not sublayer_layout:
            return

        # Clear existing widgets
        while sublayer_layout.count():
            item = sublayer_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        # Add widget for each sub-layer
        for i, sub_layer in enumerate(layer.sub_layers):
            self._create_sub_layer_widget(mask_name, i, sub_layer, sublayer_layout)

        # Update "Add Sub-Layer" button enabled state
        add_btn = getattr(self, f"mask_{mask_name}_add_sublayer_btn", None)
        if add_btn:
            add_btn.setEnabled(len(layer.sub_layers) < 3)

    def _create_sub_layer_widget(self, mask_name: str, index: int, sub_layer: SubLayer, parent_layout):
        """Create UI widget for a single sub-layer.

        Args:
            mask_name: Name of the mask
            index: Index of the sub-layer (0=R, 1=G, 2=B)
            sub_layer: SubLayer instance
            parent_layout: Layout to add widget to
        """
        # Create SubLayerWidget
        widget = SubLayerWidget(sub_layer, index, parent=self)

        # Connect signals
        widget.sub_layer_changed.connect(lambda: self._on_sub_layer_changed(mask_name))
        widget.removal_requested.connect(lambda: self._remove_sub_layer(mask_name, index))

        parent_layout.addWidget(widget)

    def _on_sub_layer_changed(self, mask_name: str):
        """Handle sub-layer parameter changes.

        Args:
            mask_name: Name of the mask
        """
        # Emit parameters changed signal
        self.parameters_changed.emit(self.rules)
