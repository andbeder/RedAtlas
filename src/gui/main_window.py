"""Main application window."""

from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QSplitter,
    QToolBar,
    QStatusBar,
    QMessageBox,
    QTabWidget,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction, QKeySequence

from models import Project
from models.species import get_global_library
from utils import Config


class MainWindow(QMainWindow):
    """Main application window.

    Signals:
        project_changed: Emitted when project is loaded/created
    """

    project_changed = Signal(Project)

    def __init__(self):
        """Initialize main window."""
        super().__init__()

        self.project = None
        self.config = Config.load()

        self._setup_ui()
        self._create_menus()
        self._create_toolbar()
        self._create_statusbar()

        # Window properties
        self.setWindowTitle("Red Atlas - Foliage Mask Generator")
        self.setMinimumSize(1200, 800)
        self.resize(1400, 900)

    def _setup_ui(self):
        """Set up the main UI layout."""
        # Central widget with splitter layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # Main horizontal layout
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)

        # Create three-panel splitter
        self.splitter = QSplitter(Qt.Horizontal)

        # Left panel - tabbed interface with Species Library, Spline Tools, and Spline Sets
        self.left_panel = QTabWidget()
        self.left_panel.setMinimumWidth(200)
        self.left_panel.setMaximumWidth(350)

        # Center panel (viewport) - will be added in next step
        self.center_panel = QWidget()
        center_layout = QVBoxLayout(self.center_panel)
        center_layout.setContentsMargins(0, 0, 0, 0)

        # Right panel (tabbed interface for parameters)
        self.right_panel = QTabWidget()
        self.right_panel.setMinimumWidth(350)
        self.right_panel.setMaximumWidth(550)

        # Add panels to splitter
        self.splitter.addWidget(self.left_panel)
        self.splitter.addWidget(self.center_panel)
        self.splitter.addWidget(self.right_panel)

        # Set initial splitter sizes (left: 250, center: stretch, right: 450)
        self.splitter.setSizes([250, 700, 450])

        main_layout.addWidget(self.splitter)

    def _create_menus(self):
        """Create menu bar with all menus."""
        menubar = self.menuBar()

        # File menu
        file_menu = menubar.addMenu("&File")

        self.action_new = QAction("&New Project", self)
        self.action_new.setShortcut(QKeySequence.New)
        # Note: Signal connected in app.py controller
        file_menu.addAction(self.action_new)

        self.action_open = QAction("&Open Project...", self)
        self.action_open.setShortcut(QKeySequence.Open)
        # Note: Signal connected in app.py controller
        file_menu.addAction(self.action_open)

        file_menu.addSeparator()

        self.action_save = QAction("&Save Project", self)
        self.action_save.setShortcut(QKeySequence.Save)
        # Note: Signal connected in app.py controller
        self.action_save.setEnabled(False)
        file_menu.addAction(self.action_save)

        self.action_save_as = QAction("Save Project &As...", self)
        self.action_save_as.setShortcut(QKeySequence.SaveAs)
        # Note: Signal connected in app.py controller
        self.action_save_as.setEnabled(False)
        file_menu.addAction(self.action_save_as)

        file_menu.addSeparator()

        self.action_import_heightmap = QAction("Import &Heightmap...", self)
        # Note: Signal connected in app.py controller
        self.action_import_heightmap.setEnabled(False)
        file_menu.addAction(self.action_import_heightmap)

        file_menu.addSeparator()

        self.action_export = QAction("&Export Masks...", self)
        self.action_export.setShortcut(QKeySequence("Ctrl+E"))
        # Note: Signal connected in app.py controller
        self.action_export.setEnabled(False)
        file_menu.addAction(self.action_export)

        file_menu.addSeparator()

        self.action_exit = QAction("E&xit", self)
        self.action_exit.setShortcut(QKeySequence.Quit)
        self.action_exit.triggered.connect(self.close)
        file_menu.addAction(self.action_exit)

        # View menu
        view_menu = menubar.addMenu("&View")

        self.action_zoom_in = QAction("Zoom &In", self)
        self.action_zoom_in.setShortcut(QKeySequence.ZoomIn)
        view_menu.addAction(self.action_zoom_in)

        self.action_zoom_out = QAction("Zoom &Out", self)
        self.action_zoom_out.setShortcut(QKeySequence.ZoomOut)
        view_menu.addAction(self.action_zoom_out)

        self.action_zoom_fit = QAction("&Fit to View", self)
        self.action_zoom_fit.setShortcut(QKeySequence("Ctrl+0"))
        view_menu.addAction(self.action_zoom_fit)

        view_menu.addSeparator()

        self.action_toggle_left = QAction("Toggle &Spline Tools", self)
        self.action_toggle_left.setCheckable(True)
        self.action_toggle_left.setChecked(True)
        self.action_toggle_left.triggered.connect(
            lambda checked: self.left_panel.setVisible(checked)
        )
        view_menu.addAction(self.action_toggle_left)

        self.action_toggle_right = QAction("Toggle &Parameters", self)
        self.action_toggle_right.setCheckable(True)
        self.action_toggle_right.setChecked(True)
        self.action_toggle_right.triggered.connect(
            lambda checked: self.right_panel.setVisible(checked)
        )
        view_menu.addAction(self.action_toggle_right)

        # Help menu
        help_menu = menubar.addMenu("&Help")

        self.action_about = QAction("&About", self)
        self.action_about.triggered.connect(self.show_about)
        help_menu.addAction(self.action_about)

    def _create_toolbar(self):
        """Create toolbar with common actions."""
        toolbar = QToolBar("Main Toolbar")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        toolbar.addAction(self.action_new)
        toolbar.addAction(self.action_open)
        toolbar.addAction(self.action_save)
        toolbar.addSeparator()
        toolbar.addAction(self.action_export)

    def _create_statusbar(self):
        """Create status bar."""
        self.statusbar = QStatusBar()
        self.setStatusBar(self.statusbar)
        self.statusbar.showMessage("Ready")

    def show_about(self):
        """Show about dialog."""
        # Get species library path
        library = get_global_library()
        library_path = str(library.library_path.resolve())

        QMessageBox.about(
            self,
            "About Red Atlas",
            "<h3>Red Atlas - Foliage Mask Generator</h3>"
            "<p>Version 1.0.0</p>"
            "<p>Generate procedural foliage masks from heightmaps and "
            "path splines for Unreal Engine 5.5.</p>"
            "<p><b>Phase 3: GUI Implementation</b></p>"
            "<hr>"
            f"<p><b>Species Library Path:</b><br><code>{library_path}</code></p>",
        )

    def update_status(self, message: str):
        """Update status bar message.

        Args:
            message: Status message to display
        """
        self.statusbar.showMessage(message)
