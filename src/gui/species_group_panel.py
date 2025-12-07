"""Species group manager panel for creating reusable foliage mixes."""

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
    QLineEdit,
    QTextEdit,
    QMessageBox,
    QInputDialog,
    QSpinBox,
    QDoubleSpinBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QColorDialog,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDrag, QColor
from PySide6.QtCore import QMimeData

from models.species_group import SpeciesGroup, SpeciesGroupLibrary
from models.species import SpeciesAssignment, get_global_library


class SpeciesGroupEditorDialog(QDialog):
    """Dialog for editing a species group."""

    def __init__(self, group: SpeciesGroup, parent=None):
        """Initialize species group editor.

        Args:
            group: SpeciesGroup to edit
            parent: Parent widget
        """
        super().__init__(parent)
        self.group = group
        self.species_library = get_global_library()

        self.setWindowTitle(f"Edit Species Group: {group.name}")
        self.setMinimumWidth(500)
        self.setMinimumHeight(400)

        self._setup_ui()
        self._load_group_data()

    def _setup_ui(self):
        """Set up the UI."""
        layout = QVBoxLayout(self)

        # Group properties
        props_group = QGroupBox("Group Properties")
        props_layout = QFormLayout(props_group)

        self.name_edit = QLineEdit()
        props_layout.addRow("Name:", self.name_edit)

        self.description_edit = QTextEdit()
        self.description_edit.setMaximumHeight(60)
        props_layout.addRow("Description:", self.description_edit)

        # Color picker
        color_layout = QHBoxLayout()
        self.color_label = QLabel()
        self.color_label.setFixedSize(30, 30)
        self.color_label.setStyleSheet("border: 1px solid black;")
        color_layout.addWidget(self.color_label)

        self.btn_pick_color = QPushButton("Pick Color")
        self.btn_pick_color.clicked.connect(self._on_pick_color)
        color_layout.addWidget(self.btn_pick_color)
        color_layout.addStretch()

        props_layout.addRow("Color:", color_layout)

        layout.addWidget(props_group)

        # Species assignments
        species_group = QGroupBox("Species in Group")
        species_layout = QVBoxLayout(species_group)

        # Buttons
        btn_layout = QHBoxLayout()

        self.btn_add_species = QPushButton("Add Species")
        self.btn_add_species.clicked.connect(self._on_add_species)
        btn_layout.addWidget(self.btn_add_species)

        self.btn_remove_species = QPushButton("Remove Selected")
        self.btn_remove_species.clicked.connect(self._on_remove_species)
        self.btn_remove_species.setEnabled(False)
        btn_layout.addWidget(self.btn_remove_species)

        self.btn_normalize = QPushButton("Normalize Weights")
        self.btn_normalize.clicked.connect(self._on_normalize_weights)
        btn_layout.addWidget(self.btn_normalize)

        btn_layout.addStretch()
        species_layout.addLayout(btn_layout)

        # Species list
        self.species_list = QListWidget()
        self.species_list.currentItemChanged.connect(self._on_species_selection_changed)
        species_layout.addWidget(self.species_list)

        layout.addWidget(species_group)

        # Dialog buttons
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)

    def _load_group_data(self):
        """Load group data into UI."""
        self.name_edit.setText(self.group.name)
        self.description_edit.setPlainText(self.group.description)

        # Update color display
        color = QColor(*self.group.color)
        self.color_label.setStyleSheet(f"background-color: {color.name()}; border: 1px solid black;")

        # Load species
        self._refresh_species_list()

    def _refresh_species_list(self):
        """Refresh species list display."""
        self.species_list.clear()

        for assignment in self.group.species_assignments:
            # Get species details
            species = self.species_library.get_species(assignment.species_name)
            display_name = species.display_name if species else assignment.species_name

            # Format: "Oak Tree (w:0.50, d:1.0x)"
            item_text = f"{display_name} (w:{assignment.weight:.2f}, d:{assignment.density_multiplier:.1f}x)"
            item = QListWidgetItem(item_text)
            item.setData(Qt.UserRole, assignment.species_name)
            self.species_list.addItem(item)

    def _on_species_selection_changed(self, current, previous):
        """Handle species selection change."""
        self.btn_remove_species.setEnabled(current is not None)

    def _on_pick_color(self):
        """Open color picker dialog."""
        current_color = QColor(*self.group.color)
        color = QColorDialog.getColor(current_color, self, "Pick Species Group Color")

        if color.isValid():
            self.group.color = (color.red(), color.green(), color.blue())
            self.color_label.setStyleSheet(f"background-color: {color.name()}; border: 1px solid black;")

    def _on_add_species(self):
        """Add a species to the group."""
        # Get list of all species
        species_names = self.species_library.list_species_names()

        if not species_names:
            QMessageBox.warning(self, "No Species", "No species available in library.\nCreate species first.")
            return

        # Get species already in group
        existing = set(self.group.get_species_names())
        available = [name for name in species_names if name not in existing]

        if not available:
            QMessageBox.information(self, "All Added", "All species already in this group.")
            return

        # Show selection dialog
        species_name, ok = QInputDialog.getItem(
            self,
            "Add Species",
            "Select species:",
            available,
            0,
            False
        )

        if not ok or not species_name:
            return

        # Show parameters dialog
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Add {species_name}")
        layout = QFormLayout(dialog)

        weight_spin = QDoubleSpinBox()
        weight_spin.setRange(0.0, 1.0)
        weight_spin.setSingleStep(0.1)
        weight_spin.setValue(1.0)
        weight_spin.setDecimals(2)
        layout.addRow("Weight (0-1):", weight_spin)

        density_spin = QDoubleSpinBox()
        density_spin.setRange(0.0, 30.0)
        density_spin.setSingleStep(0.1)
        density_spin.setValue(1.0)
        density_spin.setDecimals(1)
        layout.addRow("Density Multiplier (0-30):", density_spin)

        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(dialog.accept)
        button_box.rejected.connect(dialog.reject)
        layout.addWidget(button_box)

        if dialog.exec() == QDialog.Accepted:
            try:
                self.group.add_species(
                    species_name=species_name,
                    weight=weight_spin.value(),
                    density_multiplier=density_spin.value()
                )
                self._refresh_species_list()
            except ValueError as e:
                QMessageBox.warning(self, "Error", str(e))

    def _on_remove_species(self):
        """Remove selected species from group."""
        current = self.species_list.currentItem()
        if not current:
            return

        species_name = current.data(Qt.UserRole)

        reply = QMessageBox.question(
            self,
            "Remove Species",
            f"Remove {species_name} from group?",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            try:
                self.group.remove_species(species_name)
                self._refresh_species_list()
            except ValueError as e:
                QMessageBox.warning(self, "Error", str(e))

    def _on_normalize_weights(self):
        """Normalize all species weights to sum to 1.0."""
        self.group.normalize_weights()
        self._refresh_species_list()
        QMessageBox.information(self, "Weights Normalized", "All weights have been normalized to sum to 1.0")

    def accept(self):
        """Validate and save changes."""
        name = self.name_edit.text().strip()

        if not name:
            QMessageBox.warning(self, "Invalid Name", "Group name cannot be empty.")
            return

        # Update group
        self.group.name = name
        self.group.description = self.description_edit.toPlainText()

        super().accept()


class SpeciesGroupPanel(QWidget):
    """Panel for managing species groups (reusable foliage mixes).

    Features:
    - Create/edit/delete species groups
    - Add/remove species from groups
    - Drag-and-drop groups to subchannels
    - Visual feedback with colors

    Signals:
        group_selected: Emitted when a group is selected (group_id)
        group_changed: Emitted when library changes
    """

    group_selected = Signal(str)
    group_changed = Signal()

    def __init__(self, library: SpeciesGroupLibrary, parent=None):
        """Initialize species group panel.

        Args:
            library: SpeciesGroupLibrary to manage
            parent: Parent widget
        """
        super().__init__(parent)

        self.library = library
        self._setup_ui()
        self._refresh_group_list()

    def _setup_ui(self):
        """Set up the UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        # Title
        title = QLabel("Species Groups")
        title.setStyleSheet("font-size: 14pt; font-weight: bold;")
        layout.addWidget(title)

        help_label = QLabel("Create reusable species mixes (drag to subchannel to assign)")
        help_label.setStyleSheet("color: gray; font-size: 9pt;")
        help_label.setWordWrap(True)
        layout.addWidget(help_label)

        # Buttons
        button_layout = QHBoxLayout()

        self.btn_new = QPushButton("New Group")
        self.btn_new.clicked.connect(self._on_new_group)
        button_layout.addWidget(self.btn_new)

        self.btn_edit = QPushButton("Edit")
        self.btn_edit.clicked.connect(self._on_edit_group)
        self.btn_edit.setEnabled(False)
        button_layout.addWidget(self.btn_edit)

        self.btn_duplicate = QPushButton("Duplicate")
        self.btn_duplicate.clicked.connect(self._on_duplicate_group)
        self.btn_duplicate.setEnabled(False)
        button_layout.addWidget(self.btn_duplicate)

        self.btn_delete = QPushButton("Delete")
        self.btn_delete.clicked.connect(self._on_delete_group)
        self.btn_delete.setEnabled(False)
        button_layout.addWidget(self.btn_delete)

        layout.addLayout(button_layout)

        # Group list
        self.group_list = QListWidget()
        self.group_list.setDragEnabled(True)
        self.group_list.setDragDropMode(QListWidget.DragOnly)
        self.group_list.setSelectionMode(QListWidget.SingleSelection)
        self.group_list.currentItemChanged.connect(self._on_selection_changed)
        self.group_list.itemDoubleClicked.connect(self._on_edit_group)
        # Override start drag to send group ID
        self.group_list.startDrag = lambda supportedActions: self._start_drag(supportedActions)
        layout.addWidget(self.group_list, stretch=1)

    def _refresh_group_list(self):
        """Refresh group list display."""
        self.group_list.clear()

        for group in self.library.list_groups():
            # Show group name with species count
            species_count = len(group.species_assignments)
            item_text = f"{group.name} ({species_count} species)"

            item = QListWidgetItem(item_text)
            item.setData(Qt.UserRole, group.id)

            # Set color indicator
            color = QColor(*group.color)
            item.setBackground(color.lighter(180))  # Lighter version for background

            self.group_list.addItem(item)

    def _on_selection_changed(self, current, previous):
        """Handle selection change."""
        has_selection = current is not None
        self.btn_edit.setEnabled(has_selection)
        self.btn_duplicate.setEnabled(has_selection)
        self.btn_delete.setEnabled(has_selection)

        if current:
            group_id = current.data(Qt.UserRole)
            self.group_selected.emit(group_id)

    def _on_new_group(self):
        """Create a new species group."""
        # Get name from user
        name, ok = QInputDialog.getText(
            self,
            "New Species Group",
            "Group name:",
            text="New Mix"
        )

        if not ok or not name.strip():
            return

        # Create new group
        group = SpeciesGroup(name=name.strip())

        # Open editor dialog
        dialog = SpeciesGroupEditorDialog(group, self)
        if dialog.exec() == QDialog.Accepted:
            self.library.add_group(group)
            self._refresh_group_list()
            self.group_changed.emit()

    def _on_edit_group(self):
        """Edit selected species group."""
        current = self.group_list.currentItem()
        if not current:
            return

        group_id = current.data(Qt.UserRole)
        group = self.library.get_group(group_id)

        # Open editor dialog
        dialog = SpeciesGroupEditorDialog(group, self)
        if dialog.exec() == QDialog.Accepted:
            self._refresh_group_list()
            self.group_changed.emit()

    def _on_duplicate_group(self):
        """Duplicate selected species group."""
        current = self.group_list.currentItem()
        if not current:
            return

        group_id = current.data(Qt.UserRole)
        original = self.library.get_group(group_id)

        # Create copy
        import uuid
        new_group = SpeciesGroup(
            id=str(uuid.uuid4()),
            name=f"{original.name} (Copy)",
            description=original.description,
            species_assignments=original.copy_assignments(),
            color=original.color
        )

        self.library.add_group(new_group)
        self._refresh_group_list()
        self.group_changed.emit()

    def _on_delete_group(self):
        """Delete selected species group."""
        current = self.group_list.currentItem()
        if not current:
            return

        group_id = current.data(Qt.UserRole)
        group = self.library.get_group(group_id)

        reply = QMessageBox.question(
            self,
            "Delete Species Group",
            f"Delete species group '{group.name}'?\n\nThis will not affect subchannels that use this group.",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            self.library.remove_group(group_id)
            self._refresh_group_list()
            self.group_changed.emit()

    def _start_drag(self, supported_actions):
        """Start drag operation with group ID."""
        current = self.group_list.currentItem()
        if not current:
            return

        group_id = current.data(Qt.UserRole)

        # Create mime data with group ID
        mime_data = QMimeData()
        mime_data.setText(group_id)
        mime_data.setData("application/x-species-group-id", group_id.encode())

        # Create drag
        drag = QDrag(self.group_list)
        drag.setMimeData(mime_data)
        drag.exec_(Qt.CopyAction)

    def refresh(self):
        """Refresh the group list."""
        self._refresh_group_list()
