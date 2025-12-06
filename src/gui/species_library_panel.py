"""Species library browser panel with drag-and-drop support."""

from typing import Optional

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QGroupBox,
    QTextEdit,
    QMessageBox,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDrag
from PySide6.QtCore import QMimeData

from models.species import FoliageSpecies, SpeciesLibrary, get_global_library


class SpeciesLibraryPanel(QWidget):
    """Panel for browsing and managing the global species library.

    Features:
    - List view of all species
    - Details panel showing selected species properties
    - CRUD operations (Create, Read, Update, Delete)
    - Drag-and-drop source for assigning species to sub-layers

    Signals:
        species_selected: Emitted when a species is selected (species_name)
        species_added: Emitted when a species is added (FoliageSpecies)
        species_updated: Emitted when a species is updated (FoliageSpecies)
        species_removed: Emitted when a species is removed (species_name)
    """

    species_selected = Signal(str)
    species_added = Signal(FoliageSpecies)
    species_updated = Signal(FoliageSpecies)
    species_removed = Signal(str)

    def __init__(self, parent=None):
        """Initialize species library panel."""
        super().__init__(parent)

        self.library = get_global_library()
        self._setup_ui()
        self._refresh_species_list()

    def _setup_ui(self):
        """Set up the UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        # Title
        title = QLabel("Species Library")
        title.setStyleSheet("font-size: 14pt; font-weight: bold;")
        layout.addWidget(title)

        # Buttons
        button_layout = QHBoxLayout()

        self.btn_new = QPushButton("New Species")
        self.btn_new.clicked.connect(self._on_new_species)
        button_layout.addWidget(self.btn_new)

        self.btn_edit = QPushButton("Edit")
        self.btn_edit.clicked.connect(self._on_edit_species)
        self.btn_edit.setEnabled(False)
        button_layout.addWidget(self.btn_edit)

        self.btn_duplicate = QPushButton("Duplicate")
        self.btn_duplicate.clicked.connect(self._on_duplicate_species)
        self.btn_duplicate.setEnabled(False)
        button_layout.addWidget(self.btn_duplicate)

        self.btn_delete = QPushButton("Delete")
        self.btn_delete.clicked.connect(self._on_delete_species)
        self.btn_delete.setEnabled(False)
        button_layout.addWidget(self.btn_delete)

        layout.addLayout(button_layout)

        # Species list
        list_label = QLabel("Species (drag to sub-layer to assign):")
        layout.addWidget(list_label)

        self.species_list = QListWidget()
        self.species_list.setDragEnabled(True)
        self.species_list.setDragDropMode(QListWidget.DragOnly)
        self.species_list.setSelectionMode(QListWidget.SingleSelection)
        self.species_list.currentItemChanged.connect(self._on_selection_changed)
        # Override start drag to send species name
        self.species_list.startDrag = lambda supportedActions: self._start_drag(supportedActions)
        layout.addWidget(self.species_list, stretch=2)

        # Details panel
        details_group = QGroupBox("Species Details")
        details_layout = QVBoxLayout(details_group)

        self.details_text = QTextEdit()
        self.details_text.setReadOnly(True)
        details_layout.addWidget(self.details_text)

        layout.addWidget(details_group, stretch=1)

        # Refresh button
        self.btn_refresh = QPushButton("Refresh Library")
        self.btn_refresh.clicked.connect(self._refresh_species_list)
        layout.addWidget(self.btn_refresh)

    def _refresh_species_list(self):
        """Refresh the species list from library."""
        # Remember current selection
        current_name = None
        current_item = self.species_list.currentItem()
        if current_item:
            current_name = current_item.data(Qt.UserRole)

        # Clear list
        self.species_list.clear()

        # Reload library
        self.library.load()

        # Add species to list
        for species in self.library.list_species():
            item = QListWidgetItem(species.display_name)
            item.setData(Qt.UserRole, species.name)  # Store species name
            item.setToolTip(f"{species.name}\n{species.description}")
            self.species_list.addItem(item)

        # Restore selection if possible
        if current_name:
            for i in range(self.species_list.count()):
                item = self.species_list.item(i)
                if item.data(Qt.UserRole) == current_name:
                    self.species_list.setCurrentItem(item)
                    break

    def _on_selection_changed(self, current, previous):
        """Handle species selection change."""
        if current is None:
            self.btn_edit.setEnabled(False)
            self.btn_duplicate.setEnabled(False)
            self.btn_delete.setEnabled(False)
            self.details_text.clear()
            return

        species_name = current.data(Qt.UserRole)
        species = self.library.get_species(species_name)

        if species:
            # Enable buttons
            self.btn_edit.setEnabled(True)
            self.btn_duplicate.setEnabled(True)
            self.btn_delete.setEnabled(True)

            # Update details
            self._update_details_panel(species)

            # Emit signal
            self.species_selected.emit(species_name)

    def _update_details_panel(self, species: FoliageSpecies):
        """Update the details panel with species information."""
        html = f"""
        <h3>{species.display_name}</h3>
        <p><b>ID:</b> {species.name}</p>
        <p><b>Description:</b> {species.description or "(none)"}</p>

        <h4>Spawning Parameters</h4>
        <ul>
            <li><b>Base Density:</b> {species.base_density} per 100m²</li>
            <li><b>Density Std Dev:</b> {species.density_std_dev}</li>
            <li><b>Minimum Distance:</b> {species.minimum_distance} cm</li>
        </ul>

        <h4>Transform</h4>
        <ul>
            <li><b>Scale Range:</b> {species.scale_min} - {species.scale_max}</li>
            <li><b>Rotation:</b> {species.rotation_min}° - {species.rotation_max}°</li>
            <li><b>Surface Alignment:</b> {species.surface_alignment}</li>
        </ul>

        <h4>Rendering</h4>
        <ul>
            <li><b>Cast Shadows:</b> {"Yes" if species.cast_shadows else "No"}</li>
            <li><b>Cull Distance:</b> {species.cull_distance} cm {"(disabled)" if species.cull_distance == 0 else ""}</li>
        </ul>

        <h4>Mesh Assets</h4>
        <ul>
        {"".join(f"<li>{asset}</li>" for asset in species.mesh_assets) if species.mesh_assets else "<li><i>(no assets assigned)</i></li>"}
        </ul>
        """
        self.details_text.setHtml(html)

    def _on_new_species(self):
        """Create a new species."""
        # Import dialog here to avoid circular dependency
        from gui.species_editor_dialog import SpeciesEditorDialog

        dialog = SpeciesEditorDialog(species=None, parent=self)
        if dialog.exec():
            species = dialog.get_species()
            try:
                self.library.add_species(species)
                self._refresh_species_list()
                self.species_added.emit(species)
                QMessageBox.information(self, "Success", f"Added species '{species.display_name}'")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to add species:\n{str(e)}")

    def _on_edit_species(self):
        """Edit the selected species."""
        current_item = self.species_list.currentItem()
        if not current_item:
            return

        species_name = current_item.data(Qt.UserRole)
        species = self.library.get_species(species_name)
        if not species:
            return

        # Import dialog here to avoid circular dependency
        from gui.species_editor_dialog import SpeciesEditorDialog

        dialog = SpeciesEditorDialog(species=species, parent=self)
        if dialog.exec():
            updated_species = dialog.get_species()
            try:
                # Remove old if name changed
                if updated_species.name != species_name:
                    self.library.remove_species(species_name)

                self.library.add_species(updated_species)
                self._refresh_species_list()
                self.species_updated.emit(updated_species)
                QMessageBox.information(self, "Success", f"Updated species '{updated_species.display_name}'")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to update species:\n{str(e)}")

    def _on_duplicate_species(self):
        """Duplicate the selected species."""
        current_item = self.species_list.currentItem()
        if not current_item:
            return

        species_name = current_item.data(Qt.UserRole)
        species = self.library.get_species(species_name)
        if not species:
            return

        # Create a copy with modified name
        import copy
        duplicated = copy.deepcopy(species)
        duplicated.name = f"{species.name}_copy"
        duplicated.display_name = f"{species.display_name} (Copy)"

        # Import dialog here to avoid circular dependency
        from gui.species_editor_dialog import SpeciesEditorDialog

        dialog = SpeciesEditorDialog(species=duplicated, parent=self)
        if dialog.exec():
            new_species = dialog.get_species()
            try:
                self.library.add_species(new_species)
                self._refresh_species_list()
                self.species_added.emit(new_species)
                QMessageBox.information(self, "Success", f"Duplicated as '{new_species.display_name}'")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to duplicate species:\n{str(e)}")

    def _on_delete_species(self):
        """Delete the selected species."""
        current_item = self.species_list.currentItem()
        if not current_item:
            return

        species_name = current_item.data(Qt.UserRole)
        species = self.library.get_species(species_name)
        if not species:
            return

        # Confirm deletion
        reply = QMessageBox.question(
            self,
            "Confirm Deletion",
            f"Delete species '{species.display_name}'?\n\nThis cannot be undone.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            try:
                self.library.remove_species(species_name)
                self._refresh_species_list()
                self.species_removed.emit(species_name)
                QMessageBox.information(self, "Success", f"Deleted species '{species.display_name}'")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to delete species:\n{str(e)}")

    def get_selected_species(self) -> Optional[FoliageSpecies]:
        """Get the currently selected species.

        Returns:
            Selected FoliageSpecies or None if no selection
        """
        current_item = self.species_list.currentItem()
        if not current_item:
            return None

        species_name = current_item.data(Qt.UserRole)
        return self.library.get_species(species_name)

    def _start_drag(self, supportedActions):
        """Start drag operation with species name."""
        current_item = self.species_list.currentItem()
        if not current_item:
            return

        species_name = current_item.data(Qt.UserRole)

        # Create drag
        drag = QDrag(self.species_list)
        mime_data = QMimeData()
        mime_data.setText(species_name)
        drag.setMimeData(mime_data)

        # Execute drag
        drag.exec(supportedActions)
