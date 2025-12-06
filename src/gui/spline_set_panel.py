"""Spline set management panel for Phase 3.1."""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QListWidget,
    QListWidgetItem, QLabel, QDialog, QLineEdit, QColorDialog,
    QMessageBox, QMenu
)
from PySide6.QtCore import Signal, Qt
from PySide6.QtGui import QColor, QIcon, QPixmap, QPainter, QBrush

from models.spline_set import SplineSet


class SplineSetPanel(QWidget):
    """Panel for managing spline sets.

    Signals:
        spline_set_created: Emitted when a new spline set is created (SplineSet)
        spline_set_deleted: Emitted when a spline set is deleted (str: set_id)
        spline_set_modified: Emitted when a spline set is modified (str: set_id)
        spline_set_selected: Emitted when a spline set is selected (str: set_id or None)
        assign_spline_to_set: Emitted when user wants to assign a spline to a set (str: set_id)
    """

    spline_set_created = Signal(object)  # SplineSet
    spline_set_deleted = Signal(str)  # set_id
    spline_set_modified = Signal(str)  # set_id
    spline_set_selected = Signal(object)  # set_id or None
    assign_spline_to_set = Signal(str)  # set_id

    def __init__(self, parent=None):
        super().__init__(parent)
        self._spline_sets = {}  # Map set_id -> SplineSet
        self._setup_ui()

    def _setup_ui(self):
        """Initialize UI components."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        # Header
        header = QLabel("Spline Sets")
        header.setStyleSheet("font-weight: bold; font-size: 12pt;")
        layout.addWidget(header)

        # List widget
        self.list_widget = QListWidget()
        self.list_widget.setContextMenuPolicy(Qt.CustomContextMenu)
        self.list_widget.customContextMenuRequested.connect(self._show_context_menu)
        self.list_widget.itemSelectionChanged.connect(self._on_selection_changed)
        layout.addWidget(self.list_widget)

        # Button bar
        button_layout = QHBoxLayout()

        self.new_button = QPushButton("+ New Set")
        self.new_button.clicked.connect(self._create_new_set)
        button_layout.addWidget(self.new_button)

        self.delete_button = QPushButton("Delete")
        self.delete_button.setEnabled(False)
        self.delete_button.clicked.connect(self._delete_selected_set)
        button_layout.addWidget(self.delete_button)

        layout.addLayout(button_layout)

        # Info label
        self.info_label = QLabel("No spline sets")
        self.info_label.setStyleSheet("color: gray; font-style: italic;")
        layout.addWidget(self.info_label)

    def _create_new_set(self):
        """Show dialog to create a new spline set."""
        dialog = SplineSetDialog(self)
        if dialog.exec() == QDialog.Accepted:
            name, color = dialog.get_values()

            # Check for duplicate names
            for spline_set in self._spline_sets.values():
                if spline_set.name == name:
                    QMessageBox.warning(
                        self,
                        "Duplicate Name",
                        f"A spline set named '{name}' already exists."
                    )
                    return

            # Create new spline set
            spline_set = SplineSet(name=name, color=color)
            self._spline_sets[spline_set.id] = spline_set
            self._add_spline_set_item(spline_set)
            self._update_info_label()
            self.spline_set_created.emit(spline_set)

    def _delete_selected_set(self):
        """Delete the currently selected spline set."""
        current_item = self.list_widget.currentItem()
        if not current_item:
            return

        set_id = current_item.data(Qt.UserRole)
        spline_set = self._spline_sets.get(set_id)
        if not spline_set:
            return

        # Confirm deletion
        reply = QMessageBox.question(
            self,
            "Delete Spline Set",
            f"Delete spline set '{spline_set.name}'?\n"
            f"This will remove {spline_set.spline_count} spline(s) from the set.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            del self._spline_sets[set_id]
            self.list_widget.takeItem(self.list_widget.row(current_item))
            self._update_info_label()
            self.spline_set_deleted.emit(set_id)

    def _show_context_menu(self, position):
        """Show context menu for spline set items."""
        item = self.list_widget.itemAt(position)
        if not item:
            return

        set_id = item.data(Qt.UserRole)
        spline_set = self._spline_sets.get(set_id)
        if not spline_set:
            return

        menu = QMenu(self)

        rename_action = menu.addAction("Rename...")
        change_color_action = menu.addAction("Change Color...")
        menu.addSeparator()
        assign_spline_action = menu.addAction("Assign Selected Spline")
        menu.addSeparator()
        delete_action = menu.addAction("Delete")

        action = menu.exec_(self.list_widget.mapToGlobal(position))

        if action == rename_action:
            self._rename_set(spline_set)
        elif action == change_color_action:
            self._change_color(spline_set)
        elif action == assign_spline_action:
            self.assign_spline_to_set.emit(set_id)
        elif action == delete_action:
            self._delete_selected_set()

    def _rename_set(self, spline_set: SplineSet):
        """Rename a spline set."""
        dialog = SplineSetDialog(self, spline_set.name, spline_set.color)
        if dialog.exec() == QDialog.Accepted:
            new_name, _ = dialog.get_values()

            # Check for duplicate names
            for other_set in self._spline_sets.values():
                if other_set.id != spline_set.id and other_set.name == new_name:
                    QMessageBox.warning(
                        self,
                        "Duplicate Name",
                        f"A spline set named '{new_name}' already exists."
                    )
                    return

            spline_set.name = new_name
            self._refresh_list()
            self.spline_set_modified.emit(spline_set.id)

    def _change_color(self, spline_set: SplineSet):
        """Change the color of a spline set."""
        current_color = QColor(*spline_set.color)
        color = QColorDialog.getColor(current_color, self, "Select Spline Set Color")

        if color.isValid():
            spline_set.color = (color.red(), color.green(), color.blue())
            self._refresh_list()
            self.spline_set_modified.emit(spline_set.id)

    def _add_spline_set_item(self, spline_set: SplineSet):
        """Add a spline set to the list widget."""
        item = QListWidgetItem()
        item.setText(f"{spline_set.name} ({spline_set.spline_count})")
        item.setData(Qt.UserRole, spline_set.id)

        # Create color icon
        icon = self._create_color_icon(spline_set.color)
        item.setIcon(icon)

        self.list_widget.addItem(item)

    def _create_color_icon(self, color: tuple) -> QIcon:
        """Create a color icon for a spline set.

        Args:
            color: RGB tuple (0-255)

        Returns:
            QIcon with solid color square
        """
        pixmap = QPixmap(16, 16)
        painter = QPainter(pixmap)
        painter.fillRect(0, 0, 16, 16, QBrush(QColor(*color)))
        painter.end()
        return QIcon(pixmap)

    def _refresh_list(self):
        """Refresh the entire list widget."""
        self.list_widget.clear()
        for spline_set in sorted(self._spline_sets.values(), key=lambda s: s.name):
            self._add_spline_set_item(spline_set)
        self._update_info_label()

    def _on_selection_changed(self):
        """Handle selection changes."""
        current_item = self.list_widget.currentItem()
        self.delete_button.setEnabled(current_item is not None)

        if current_item:
            set_id = current_item.data(Qt.UserRole)
            self.spline_set_selected.emit(set_id)
        else:
            self.spline_set_selected.emit(None)

    def _update_info_label(self):
        """Update the info label with current count."""
        count = len(self._spline_sets)
        if count == 0:
            self.info_label.setText("No spline sets")
        elif count == 1:
            self.info_label.setText("1 spline set")
        else:
            self.info_label.setText(f"{count} spline sets")

    # Public API

    def set_spline_sets(self, spline_sets: list):
        """Load spline sets into the panel.

        Args:
            spline_sets: List of SplineSet objects
        """
        self._spline_sets.clear()
        for spline_set in spline_sets:
            self._spline_sets[spline_set.id] = spline_set
        self._refresh_list()

    def get_spline_sets(self) -> list:
        """Get all spline sets.

        Returns:
            List of SplineSet objects
        """
        return list(self._spline_sets.values())

    def update_spline_set(self, spline_set: SplineSet):
        """Update a spline set (refresh display).

        Args:
            spline_set: Updated SplineSet object
        """
        if spline_set.id in self._spline_sets:
            self._spline_sets[spline_set.id] = spline_set
            self._refresh_list()

    def get_selected_set_id(self) -> str:
        """Get the currently selected spline set ID.

        Returns:
            Set ID or None if no selection
        """
        current_item = self.list_widget.currentItem()
        if current_item:
            return current_item.data(Qt.UserRole)
        return None


class SplineSetDialog(QDialog):
    """Dialog for creating/editing a spline set."""

    def __init__(self, parent=None, name: str = "", color: tuple = (255, 255, 0)):
        super().__init__(parent)
        self.setWindowTitle("Spline Set")
        self._color = color
        self._setup_ui(name)

    def _setup_ui(self, name: str):
        """Initialize UI components."""
        layout = QVBoxLayout(self)

        # Name input
        name_layout = QHBoxLayout()
        name_layout.addWidget(QLabel("Name:"))
        self.name_input = QLineEdit(name)
        name_layout.addWidget(self.name_input)
        layout.addLayout(name_layout)

        # Color picker
        color_layout = QHBoxLayout()
        color_layout.addWidget(QLabel("Color:"))
        self.color_button = QPushButton()
        self.color_button.setFixedSize(50, 25)
        self.color_button.clicked.connect(self._pick_color)
        self._update_color_button()
        color_layout.addWidget(self.color_button)
        color_layout.addStretch()
        layout.addLayout(color_layout)

        # Buttons
        button_layout = QHBoxLayout()
        ok_button = QPushButton("OK")
        ok_button.clicked.connect(self.accept)
        cancel_button = QPushButton("Cancel")
        cancel_button.clicked.connect(self.reject)
        button_layout.addStretch()
        button_layout.addWidget(ok_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)

    def _pick_color(self):
        """Show color picker dialog."""
        current_color = QColor(*self._color)
        color = QColorDialog.getColor(current_color, self, "Select Spline Set Color")
        if color.isValid():
            self._color = (color.red(), color.green(), color.blue())
            self._update_color_button()

    def _update_color_button(self):
        """Update the color button appearance."""
        self.color_button.setStyleSheet(
            f"background-color: rgb({self._color[0]}, {self._color[1]}, {self._color[2]});"
        )

    def get_values(self) -> tuple:
        """Get the entered name and color.

        Returns:
            Tuple of (name: str, color: tuple)
        """
        return self.name_input.text().strip() or "Spline Set", self._color
