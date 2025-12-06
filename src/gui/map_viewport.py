"""Map viewport for displaying heightmap and splines."""

from PySide6.QtWidgets import QGraphicsView, QGraphicsScene, QGraphicsPixmapItem
from PySide6.QtCore import Qt, Signal, QPointF, QRectF
from PySide6.QtGui import QPixmap, QImage, QPainter, QWheelEvent, QMouseEvent
import numpy as np

from models import Heightmap, Spline


class MapViewport(QGraphicsView):
    """Interactive map viewport with zoom and pan.

    Signals:
        mouse_moved: Emitted when mouse moves (x, y in scene coordinates)
        zoom_changed: Emitted when zoom level changes
    """

    mouse_moved = Signal(float, float)
    zoom_changed = Signal(float)

    def __init__(self, parent=None):
        """Initialize viewport."""
        super().__init__(parent)

        # Create scene
        self.scene = QGraphicsScene(self)
        self.setScene(self.scene)

        # Viewport settings
        self.setRenderHint(QPainter.Antialiasing, True)
        self.setRenderHint(QPainter.SmoothPixmapTransform, True)
        self.setViewportUpdateMode(QGraphicsView.FullViewportUpdate)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorUnderMouse)
        self.setDragMode(QGraphicsView.ScrollHandDrag)

        # State
        self.heightmap = None
        self.heightmap_item = None
        self.zoom_level = 1.0
        self.min_zoom = 0.1
        self.max_zoom = 10.0

        # Track mouse for coordinate display
        self.setMouseTracking(True)

    def set_heightmap(self, heightmap: Heightmap):
        """Set the heightmap to display.

        Args:
            heightmap: Heightmap to display
        """
        self.heightmap = heightmap

        # Convert heightmap data to QImage
        # Normalize 16-bit data to 8-bit for display
        data_8bit = (heightmap.data / 256).astype(np.uint8)

        # Create QImage from numpy array
        height, width = data_8bit.shape
        bytes_per_line = width
        qimage = QImage(
            data_8bit.data, width, height, bytes_per_line, QImage.Format_Grayscale8
        )

        # Convert to QPixmap
        pixmap = QPixmap.fromImage(qimage)

        # Remove old heightmap item if exists
        if self.heightmap_item:
            self.scene.removeItem(self.heightmap_item)

        # Add to scene
        self.heightmap_item = QGraphicsPixmapItem(pixmap)
        self.scene.addItem(self.heightmap_item)

        # Set scene rect to match heightmap
        self.scene.setSceneRect(0, 0, width, height)

        # Fit to view
        self.fit_to_view()

    def fit_to_view(self):
        """Fit the entire scene to the view."""
        if self.heightmap_item:
            self.fitInView(self.scene.sceneRect(), Qt.KeepAspectRatio)
            self.zoom_level = 1.0
            self.zoom_changed.emit(self.zoom_level)

    def zoom_in(self):
        """Zoom in by a fixed factor."""
        self.zoom_by_factor(1.2)

    def zoom_out(self):
        """Zoom out by a fixed factor."""
        self.zoom_by_factor(1.0 / 1.2)

    def zoom_by_factor(self, factor: float):
        """Zoom by a given factor.

        Args:
            factor: Zoom factor (>1 zooms in, <1 zooms out)
        """
        new_zoom = self.zoom_level * factor

        # Clamp to min/max
        if new_zoom < self.min_zoom or new_zoom > self.max_zoom:
            return

        self.scale(factor, factor)
        self.zoom_level = new_zoom
        self.zoom_changed.emit(self.zoom_level)

    def wheelEvent(self, event: QWheelEvent):
        """Handle mouse wheel for zooming.

        Args:
            event: Wheel event
        """
        # Get wheel delta (positive = zoom in, negative = zoom out)
        delta = event.angleDelta().y()

        if delta > 0:
            factor = 1.1
        else:
            factor = 1.0 / 1.1

        self.zoom_by_factor(factor)

    def mouseMoveEvent(self, event: QMouseEvent):
        """Handle mouse move to emit coordinates.

        Args:
            event: Mouse event
        """
        # Get scene coordinates
        scene_pos = self.mapToScene(event.pos())
        self.mouse_moved.emit(scene_pos.x(), scene_pos.y())

        # Call parent implementation for drag handling
        super().mouseMoveEvent(event)

    def get_scene_coordinates(self, view_pos: QPointF) -> tuple:
        """Convert view coordinates to scene coordinates.

        Args:
            view_pos: Position in view coordinates

        Returns:
            Tuple of (x, y) in scene coordinates
        """
        scene_pos = self.mapToScene(view_pos.toPoint())
        return (scene_pos.x(), scene_pos.y())

    def clear(self):
        """Clear all items from the scene."""
        self.scene.clear()
        self.heightmap = None
        self.heightmap_item = None
