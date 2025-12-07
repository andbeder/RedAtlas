"""Dialog for creating and editing foliage species."""

from typing import Optional

from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QLabel,
    QLineEdit,
    QTextEdit,
    QDoubleSpinBox,
    QSpinBox,
    QCheckBox,
    QPushButton,
    QGroupBox,
    QListWidget,
    QMessageBox,
)
from PySide6.QtCore import Qt

from models.species import FoliageSpecies


class SpeciesEditorDialog(QDialog):
    """Dialog for editing foliage species properties.

    Provides a form for all FoliageSpecies fields with validation.
    """

    def __init__(self, species: Optional[FoliageSpecies] = None, parent=None):
        """Initialize species editor dialog.

        Args:
            species: Existing species to edit, or None for new species
            parent: Parent widget
        """
        super().__init__(parent)

        self.species = species
        self.is_new = (species is None)

        self._setup_ui()
        self._load_species_data()

        # Set window properties
        self.setWindowTitle("New Species" if self.is_new else f"Edit Species: {species.display_name}")
        self.setModal(True)
        self.resize(500, 700)

    def _setup_ui(self):
        """Set up the UI."""
        layout = QVBoxLayout(self)

        # Identification section
        id_group = QGroupBox("Identification")
        id_layout = QFormLayout(id_group)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("e.g., oak_tree")
        id_layout.addRow("Name (ID)*:", self.name_edit)

        self.display_name_edit = QLineEdit()
        self.display_name_edit.setPlaceholderText("e.g., Oak Tree")
        id_layout.addRow("Display Name:", self.display_name_edit)

        self.description_edit = QTextEdit()
        self.description_edit.setMaximumHeight(60)
        self.description_edit.setPlaceholderText("Optional description...")
        id_layout.addRow("Description:", self.description_edit)

        layout.addWidget(id_group)

        # Mesh Assets section
        mesh_group = QGroupBox("Unreal Engine Mesh Assets")
        mesh_layout = QVBoxLayout(mesh_group)

        mesh_layout.addWidget(QLabel("Asset paths (e.g., /Game/Foliage/Oak_01):"))

        self.mesh_list = QListWidget()
        self.mesh_list.setMaximumHeight(100)
        mesh_layout.addWidget(self.mesh_list)

        mesh_buttons = QHBoxLayout()
        self.btn_add_mesh = QPushButton("Add")
        self.btn_add_mesh.clicked.connect(self._add_mesh_asset)
        mesh_buttons.addWidget(self.btn_add_mesh)

        self.btn_remove_mesh = QPushButton("Remove")
        self.btn_remove_mesh.clicked.connect(self._remove_mesh_asset)
        mesh_buttons.addWidget(self.btn_remove_mesh)

        mesh_layout.addLayout(mesh_buttons)
        layout.addWidget(mesh_group)

        # Spawning Parameters section
        spawn_group = QGroupBox("Spawning Parameters")
        spawn_layout = QFormLayout(spawn_group)

        self.density_spin = QDoubleSpinBox()
        self.density_spin.setRange(0.0, 30.0)
        self.density_spin.setSingleStep(0.1)
        self.density_spin.setDecimals(2)
        self.density_spin.setSuffix(" per 100m²")
        spawn_layout.addRow("Base Density:", self.density_spin)

        self.density_dev_spin = QDoubleSpinBox()
        self.density_dev_spin.setRange(0.0, 1.0)
        self.density_dev_spin.setSingleStep(0.05)
        self.density_dev_spin.setDecimals(2)
        spawn_layout.addRow("Density Std Dev:", self.density_dev_spin)

        self.min_distance_spin = QDoubleSpinBox()
        self.min_distance_spin.setRange(0.0, 10000.0)
        self.min_distance_spin.setSingleStep(10.0)
        self.min_distance_spin.setDecimals(1)
        self.min_distance_spin.setSuffix(" cm")
        spawn_layout.addRow("Minimum Distance:", self.min_distance_spin)

        layout.addWidget(spawn_group)

        # Transform section
        transform_group = QGroupBox("Transform Randomization")
        transform_layout = QFormLayout(transform_group)

        scale_layout = QHBoxLayout()
        self.scale_min_spin = QDoubleSpinBox()
        self.scale_min_spin.setRange(0.1, 5.0)
        self.scale_min_spin.setSingleStep(0.1)
        self.scale_min_spin.setDecimals(2)
        scale_layout.addWidget(self.scale_min_spin)

        scale_layout.addWidget(QLabel("to"))

        self.scale_max_spin = QDoubleSpinBox()
        self.scale_max_spin.setRange(0.1, 5.0)
        self.scale_max_spin.setSingleStep(0.1)
        self.scale_max_spin.setDecimals(2)
        scale_layout.addWidget(self.scale_max_spin)

        transform_layout.addRow("Scale Range:", scale_layout)

        rotation_layout = QHBoxLayout()
        self.rotation_min_spin = QDoubleSpinBox()
        self.rotation_min_spin.setRange(0.0, 360.0)
        self.rotation_min_spin.setSingleStep(15.0)
        self.rotation_min_spin.setDecimals(1)
        self.rotation_min_spin.setSuffix("°")
        rotation_layout.addWidget(self.rotation_min_spin)

        rotation_layout.addWidget(QLabel("to"))

        self.rotation_max_spin = QDoubleSpinBox()
        self.rotation_max_spin.setRange(0.0, 360.0)
        self.rotation_max_spin.setSingleStep(15.0)
        self.rotation_max_spin.setDecimals(1)
        self.rotation_max_spin.setSuffix("°")
        rotation_layout.addWidget(self.rotation_max_spin)

        transform_layout.addRow("Rotation Range:", rotation_layout)

        self.surface_alignment_spin = QDoubleSpinBox()
        self.surface_alignment_spin.setRange(0.0, 1.0)
        self.surface_alignment_spin.setSingleStep(0.1)
        self.surface_alignment_spin.setDecimals(2)
        transform_layout.addRow("Surface Alignment:", self.surface_alignment_spin)

        layout.addWidget(transform_group)

        # Rendering section
        render_group = QGroupBox("Rendering")
        render_layout = QFormLayout(render_group)

        self.cast_shadows_check = QCheckBox("Cast shadows")
        render_layout.addRow("", self.cast_shadows_check)

        self.cull_distance_spin = QDoubleSpinBox()
        self.cull_distance_spin.setRange(0.0, 50000.0)
        self.cull_distance_spin.setSingleStep(1000.0)
        self.cull_distance_spin.setDecimals(0)
        self.cull_distance_spin.setSuffix(" cm (0 = disabled)")
        render_layout.addRow("Cull Distance:", self.cull_distance_spin)

        layout.addWidget(render_group)

        # Buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()

        self.btn_ok = QPushButton("OK")
        self.btn_ok.clicked.connect(self._on_accept)
        button_layout.addWidget(self.btn_ok)

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.clicked.connect(self.reject)
        button_layout.addWidget(self.btn_cancel)

        layout.addLayout(button_layout)

    def _load_species_data(self):
        """Load species data into form."""
        if self.species is None:
            # Set defaults for new species
            self.density_spin.setValue(0.5)
            self.density_dev_spin.setValue(0.1)
            self.min_distance_spin.setValue(200.0)
            self.scale_min_spin.setValue(0.8)
            self.scale_max_spin.setValue(1.2)
            self.rotation_min_spin.setValue(0.0)
            self.rotation_max_spin.setValue(360.0)
            self.surface_alignment_spin.setValue(0.1)
            self.cast_shadows_check.setChecked(True)
            self.cull_distance_spin.setValue(0.0)
            return

        # Load existing species data
        self.name_edit.setText(self.species.name)
        self.display_name_edit.setText(self.species.display_name)
        self.description_edit.setPlainText(self.species.description)

        # Mesh assets
        for asset in self.species.mesh_assets:
            self.mesh_list.addItem(asset)

        # Spawning
        self.density_spin.setValue(self.species.base_density)
        self.density_dev_spin.setValue(self.species.density_std_dev)
        self.min_distance_spin.setValue(self.species.minimum_distance)

        # Transform
        self.scale_min_spin.setValue(self.species.scale_min)
        self.scale_max_spin.setValue(self.species.scale_max)
        self.rotation_min_spin.setValue(self.species.rotation_min)
        self.rotation_max_spin.setValue(self.species.rotation_max)
        self.surface_alignment_spin.setValue(self.species.surface_alignment)

        # Rendering
        self.cast_shadows_check.setChecked(self.species.cast_shadows)
        self.cull_distance_spin.setValue(self.species.cull_distance)

    def _add_mesh_asset(self):
        """Add a mesh asset to the list."""
        from PySide6.QtWidgets import QInputDialog

        asset_path, ok = QInputDialog.getText(
            self,
            "Add Mesh Asset",
            "Enter UE asset path (e.g., /Game/Foliage/Oak_01):"
        )

        if ok and asset_path:
            self.mesh_list.addItem(asset_path)

    def _remove_mesh_asset(self):
        """Remove selected mesh asset."""
        current_item = self.mesh_list.currentItem()
        if current_item:
            self.mesh_list.takeItem(self.mesh_list.row(current_item))

    def _validate(self) -> bool:
        """Validate form input.

        Returns:
            True if valid, False otherwise
        """
        # Name is required
        name = self.name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "Validation Error", "Species name is required.")
            self.name_edit.setFocus()
            return False

        # Name must be valid identifier (no spaces, special chars)
        if not name.replace("_", "").replace("-", "").isalnum():
            QMessageBox.warning(
                self,
                "Validation Error",
                "Species name must contain only letters, numbers, underscores, and hyphens."
            )
            self.name_edit.setFocus()
            return False

        # Scale min must be <= scale max
        if self.scale_min_spin.value() > self.scale_max_spin.value():
            QMessageBox.warning(
                self,
                "Validation Error",
                "Scale minimum cannot be greater than scale maximum."
            )
            self.scale_min_spin.setFocus()
            return False

        # Rotation min must be <= rotation max
        if self.rotation_min_spin.value() > self.rotation_max_spin.value():
            QMessageBox.warning(
                self,
                "Validation Error",
                "Rotation minimum cannot be greater than rotation maximum."
            )
            self.rotation_min_spin.setFocus()
            return False

        return True

    def _on_accept(self):
        """Handle OK button click."""
        if not self._validate():
            return

        self.accept()

    def get_species(self) -> FoliageSpecies:
        """Get the species from form data.

        Returns:
            FoliageSpecies instance with form data
        """
        # Collect mesh assets
        mesh_assets = []
        for i in range(self.mesh_list.count()):
            mesh_assets.append(self.mesh_list.item(i).text())

        # Create species
        return FoliageSpecies(
            name=self.name_edit.text().strip(),
            display_name=self.display_name_edit.text().strip() or self.name_edit.text().strip(),
            description=self.description_edit.toPlainText().strip(),
            mesh_assets=mesh_assets,
            base_density=self.density_spin.value(),
            density_std_dev=self.density_dev_spin.value(),
            minimum_distance=self.min_distance_spin.value(),
            scale_min=self.scale_min_spin.value(),
            scale_max=self.scale_max_spin.value(),
            rotation_min=self.rotation_min_spin.value(),
            rotation_max=self.rotation_max_spin.value(),
            surface_alignment=self.surface_alignment_spin.value(),
            cast_shadows=self.cast_shadows_check.isChecked(),
            cull_distance=self.cull_distance_spin.value(),
        )
