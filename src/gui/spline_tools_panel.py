"""Spline tools panel for drawing and editing splines."""

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QGroupBox,
    QPushButton,
    QListWidget,
    QLabel,
)
from PySide6.QtCore import Signal


class SplineToolsPanel(QWidget):
    """Panel for spline drawing and editing tools.

    Signals:
        tool_changed: Emitted when tool is changed (tool_name)
        spline_selected: Emitted when spline is selected (spline_id)
    """

    tool_changed = Signal(str)
    spline_selected = Signal(str)

    def __init__(self, parent=None):
        """Initialize spline tools panel."""
        super().__init__(parent)

        self.current_tool = "select"
        self.spline_ids = []  # Track spline IDs in order
        self._setup_ui()

    def _setup_ui(self):
        """Set up the UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        # Tools group
        tools_group = QGroupBox("Tools")
        tools_layout = QVBoxLayout(tools_group)

        self.btn_select = QPushButton("Select / Edit")
        self.btn_select.setCheckable(True)
        self.btn_select.setChecked(True)
        self.btn_select.clicked.connect(lambda: self.set_tool("select"))
        tools_layout.addWidget(self.btn_select)

        self.btn_draw = QPushButton("Draw Spline")
        self.btn_draw.setCheckable(True)
        self.btn_draw.clicked.connect(lambda: self.set_tool("draw"))
        tools_layout.addWidget(self.btn_draw)

        self.btn_delete_point = QPushButton("Delete Point")
        self.btn_delete_point.setCheckable(True)
        self.btn_delete_point.clicked.connect(lambda: self.set_tool("delete_point"))
        tools_layout.addWidget(self.btn_delete_point)

        layout.addWidget(tools_group)

        # Splines list group
        splines_group = QGroupBox("Splines")
        splines_layout = QVBoxLayout(splines_group)

        self.splines_list = QListWidget()
        self.splines_list.currentTextChanged.connect(self._on_spline_selected)
        splines_layout.addWidget(self.splines_list)

        # Spline actions
        self.btn_delete_spline = QPushButton("Delete Spline")
        self.btn_delete_spline.setEnabled(False)
        splines_layout.addWidget(self.btn_delete_spline)

        self.btn_clear_all = QPushButton("Clear All")
        splines_layout.addWidget(self.btn_clear_all)

        layout.addWidget(splines_group)

        # Info label
        self.info_label = QLabel("Select a tool to begin")
        self.info_label.setWordWrap(True)
        layout.addWidget(self.info_label)

        layout.addStretch()

    def set_tool(self, tool_name: str):
        """Set the active tool.

        Args:
            tool_name: Name of tool ('select', 'draw', 'delete_point')
        """
        self.current_tool = tool_name

        # Update button states
        self.btn_select.setChecked(tool_name == "select")
        self.btn_draw.setChecked(tool_name == "draw")
        self.btn_delete_point.setChecked(tool_name == "delete_point")

        # Update info
        if tool_name == "select":
            self.info_label.setText("Click and drag control points to move them")
        elif tool_name == "draw":
            self.info_label.setText(
                "Click to add control points. Double-click to finish."
            )
        elif tool_name == "delete_point":
            self.info_label.setText("Click on a control point to delete it")

        self.tool_changed.emit(tool_name)

    def add_spline(self, spline_id: str, name: str = None):
        """Add a spline to the list.

        Args:
            spline_id: Unique ID of spline
            name: Display name (defaults to shortened ID)
        """
        if name is None:
            name = f"Spline {spline_id[:8]}"
        self.splines_list.addItem(name)
        self.spline_ids.append(spline_id)

    def remove_spline(self, index: int):
        """Remove a spline from the list.

        Args:
            index: Index to remove
        """
        self.splines_list.takeItem(index)
        if 0 <= index < len(self.spline_ids):
            self.spline_ids.pop(index)

    def clear_splines(self):
        """Clear all splines from the list."""
        self.splines_list.clear()
        self.spline_ids.clear()

    def _on_spline_selected(self, text: str):
        """Handle spline selection.

        Args:
            text: Selected spline text
        """
        self.btn_delete_spline.setEnabled(bool(text))
        if text:
            # Get the index and emit the actual spline ID
            index = self.splines_list.currentRow()
            if 0 <= index < len(self.spline_ids):
                self.spline_selected.emit(self.spline_ids[index])
