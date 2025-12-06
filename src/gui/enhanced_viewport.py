"""Enhanced map viewport with spline drawing and mask preview."""

from PySide6.QtWidgets import QGraphicsView, QGraphicsScene, QGraphicsPixmapItem
from PySide6.QtCore import Qt, Signal, QPointF
from PySide6.QtGui import QPixmap, QImage, QPainter, QWheelEvent, QMouseEvent
import numpy as np

from models import Heightmap, Spline, SplinePoint
from .spline_graphics import SplineGraphicsItem


class EnhancedMapViewport(QGraphicsView):
    """Enhanced viewport with spline drawing and mask preview.

    Signals:
        mouse_moved: Emitted when mouse moves (x, y in scene coordinates)
        zoom_changed: Emitted when zoom level changes
        spline_created: Emitted when a spline is finished
        spline_modified: Emitted when a spline is modified
    """

    mouse_moved = Signal(float, float)
    zoom_changed = Signal(float)
    spline_created = Signal(Spline)
    spline_modified = Signal(Spline)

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

        # State
        self.heightmap = None
        self.base_image_item = None
        self.preview_image_item = None
        self.zoom_level = 1.0
        self.min_zoom = 0.1
        self.max_zoom = 10.0

        # Splines
        self.spline_graphics = []  # List of SplineGraphicsItem
        self.current_tool = "select"
        self.drawing_spline = None  # Spline being drawn
        self.drawing_points = []  # Points for current drawing

        # Track mouse
        self.setMouseTracking(True)

    def set_heightmap(self, heightmap: Heightmap):
        """Set the heightmap to display.

        Args:
            heightmap: Heightmap to display
        """
        self.heightmap = heightmap

        # Convert to 8-bit for display
        data_8bit = (heightmap.data / 256).astype(np.uint8)

        # Create QImage
        height, width = data_8bit.shape
        qimage = QImage(
            data_8bit.data, width, height, width, QImage.Format_Grayscale8
        )

        # Convert to QPixmap
        pixmap = QPixmap.fromImage(qimage)

        # Remove old base image
        if self.base_image_item:
            self.scene.removeItem(self.base_image_item)

        # Add to scene
        self.base_image_item = QGraphicsPixmapItem(pixmap)
        self.base_image_item.setZValue(0)  # Bottom layer
        self.scene.addItem(self.base_image_item)

        # Set scene rect
        self.scene.setSceneRect(0, 0, width, height)

        # Fit to view
        self.fit_to_view()

    def set_preview_mask(self, mask: np.ndarray):
        """Set a mask to preview as overlay.

        Args:
            mask: Mask data (grayscale or RGB)
                  - Grayscale: (H, W) with 0-1 float or 0-255 uint8
                  - RGB: (H, W, 3) with 0-255 uint8
        """
        if mask is None:
            # Remove preview overlay
            if self.preview_image_item:
                self.scene.removeItem(self.preview_image_item)
                self.preview_image_item = None
            return

        # Check if RGB, RGBA, or grayscale
        is_rgba = (mask.ndim == 3 and mask.shape[2] == 4)
        is_rgb = (mask.ndim == 3 and mask.shape[2] == 3)

        if is_rgba:
            # RGBA mask - display directly (already has alpha)
            height, width = mask.shape[:2]

            # Ensure 0-255 range
            if mask.dtype == np.float32 or mask.dtype == np.float64:
                rgba = (np.clip(mask, 0, 1) * 255).astype(np.uint8)
            else:
                rgba = mask.astype(np.uint8)

        elif is_rgb:
            # RGB mask - display directly as semi-transparent overlay
            height, width = mask.shape[:2]

            # Ensure 0-255 range
            if mask.dtype == np.float32 or mask.dtype == np.float64:
                rgb_8bit = (np.clip(mask, 0, 1) * 255).astype(np.uint8)
            else:
                rgb_8bit = mask.astype(np.uint8)

            # Create RGBA image
            rgba = np.zeros((height, width, 4), dtype=np.uint8)
            rgba[:, :, :3] = rgb_8bit  # Copy RGB channels

            # Alpha channel: max of RGB channels for visibility
            alpha = np.max(rgb_8bit, axis=2)
            rgba[:, :, 3] = np.clip(alpha * 1.5, 0, 255).astype(np.uint8)

        else:
            # Grayscale mask - convert to RGBA
            height, width = mask.shape

            # Ensure 0-255 range
            if mask.dtype == np.float32 or mask.dtype == np.float64:
                mask_8bit = (np.clip(mask, 0, 1) * 255).astype(np.uint8)
            else:
                mask_8bit = mask.astype(np.uint8)

            # Create RGBA image (semi-transparent overlay)
            rgba = np.zeros((height, width, 4), dtype=np.uint8)
            rgba[:, :, 0] = mask_8bit  # Red channel
            rgba[:, :, 1] = mask_8bit // 2  # Green channel (darker)
            rgba[:, :, 2] = 0  # Blue channel
            rgba[:, :, 3] = np.clip(mask_8bit * 1.5, 0, 255).astype(np.uint8)  # Alpha (more visible)

            # Draw white contour at intensity = 0 boundary
            # This visualizes where the alpha channel transitions from negative to positive
            import cv2

            # For alpha channel visualization, we want to show the zero-crossing
            # Use the original float mask for precise contour detection
            if mask.dtype == np.float32 or mask.dtype == np.float64:
                # Find contours at exactly 0.0 intensity
                # First, create a binary mask: positive values = 1, negative/zero = 0
                positive_mask = (mask > 0).astype(np.uint8) * 255

                # Find contours using OpenCV
                contours, _ = cv2.findContours(positive_mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)

                # Draw contours as bright cyan lines (highly visible)
                contour_overlay = np.zeros((height, width, 3), dtype=np.uint8)
                cv2.drawContours(contour_overlay, contours, -1, (0, 255, 255), 2)  # Cyan, 2px thick

                # Apply contour overlay to RGBA
                contour_mask = (contour_overlay[:, :, 1] > 0)  # Where contour was drawn
                rgba[contour_mask, 0] = 0    # Cyan R
                rgba[contour_mask, 1] = 255  # Cyan G
                rgba[contour_mask, 2] = 255  # Cyan B
                rgba[contour_mask, 3] = 255  # Full opacity
            else:
                # Fallback for 8-bit masks: find edge at value = 0
                zero_mask = (mask_8bit == 0).astype(np.uint8)
                kernel = np.ones((3, 3), np.uint8)
                dilated = cv2.dilate(zero_mask, kernel, iterations=1)
                edge = dilated - zero_mask
                edge_mask = edge > 0
                rgba[edge_mask, 0] = 0    # Cyan R
                rgba[edge_mask, 1] = 255  # Cyan G
                rgba[edge_mask, 2] = 255  # Cyan B
                rgba[edge_mask, 3] = 255  # Full opacity

        # Create QImage
        qimage = QImage(
            rgba.data, width, height, width * 4, QImage.Format_RGBA8888
        )

        pixmap = QPixmap.fromImage(qimage)

        # Remove old preview
        if self.preview_image_item:
            self.scene.removeItem(self.preview_image_item)

        # Add new preview
        self.preview_image_item = QGraphicsPixmapItem(pixmap)
        self.preview_image_item.setZValue(0.5)  # Above heightmap, below splines
        self.scene.addItem(self.preview_image_item)

    def add_spline(self, spline: Spline, color: tuple = None) -> SplineGraphicsItem:
        """Add a spline to the viewport.

        Args:
            spline: Spline to add
            color: Optional RGB tuple for spline color

        Returns:
            Created SplineGraphicsItem
        """
        spline_item = SplineGraphicsItem(spline, color=color)
        self.scene.addItem(spline_item)
        self.spline_graphics.append(spline_item)

        # Add control points to scene
        for cp in spline_item.control_points:
            self.scene.addItem(cp)

        return spline_item

    def remove_spline(self, spline_item_or_id):
        """Remove a spline from viewport.

        Args:
            spline_item_or_id: SplineGraphicsItem or spline ID string
        """
        # Support both SplineGraphicsItem and ID string
        if isinstance(spline_item_or_id, str):
            # Find spline by ID
            spline_item = None
            for item in self.spline_graphics:
                if item.spline.id == spline_item_or_id:
                    spline_item = item
                    break
            if not spline_item:
                return
        else:
            spline_item = spline_item_or_id

        spline_item.cleanup()
        if spline_item in self.spline_graphics:
            self.spline_graphics.remove(spline_item)
        self.scene.removeItem(spline_item)

    def clear_splines(self):
        """Remove all splines."""
        for spline_item in self.spline_graphics[:]:
            self.remove_spline(spline_item)

    def highlight_spline(self, spline_id: str):
        """Highlight a specific spline and unhighlight others.

        Args:
            spline_id: ID of spline to highlight
        """
        for spline_item in self.spline_graphics:
            if spline_item.spline.id == spline_id:
                spline_item.set_highlighted(True)
            else:
                spline_item.set_highlighted(False)

    def clear_highlight(self):
        """Clear highlighting from all splines."""
        for spline_item in self.spline_graphics:
            spline_item.set_highlighted(False)

    def update_spline_colors(self, spline_sets: list):
        """Update spline colors based on spline set membership.

        Args:
            spline_sets: List of SplineSet objects
        """
        # Create mapping of spline_id -> color
        spline_color_map = {}
        for spline_set in spline_sets:
            for spline_id in spline_set.spline_ids:
                spline_color_map[spline_id] = spline_set.color

        # Update each spline's color
        for spline_item in self.spline_graphics:
            spline_id = spline_item.spline.id
            if spline_id in spline_color_map:
                spline_item.set_color(spline_color_map[spline_id])
            else:
                # Reset to default cyan if not in any set
                spline_item.set_color((0, 255, 255))

    def get_spline_item_by_id(self, spline_id: str):
        """Get SplineGraphicsItem by spline ID.

        Args:
            spline_id: ID of spline to find

        Returns:
            SplineGraphicsItem or None if not found
        """
        for spline_item in self.spline_graphics:
            if spline_item.spline.id == spline_id:
                return spline_item
        return None

    def set_tool(self, tool_name: str):
        """Set the active tool.

        Args:
            tool_name: Tool name ('select', 'draw', 'delete_point')
        """
        self.current_tool = tool_name

        # Adjust drag mode based on tool
        if tool_name == "draw" or tool_name == "delete_point":
            self.setDragMode(QGraphicsView.NoDrag)
        else:
            self.setDragMode(QGraphicsView.ScrollHandDrag)

    def mousePressEvent(self, event: QMouseEvent):
        """Handle mouse press for drawing and deleting."""
        if event.button() == Qt.LeftButton and self.current_tool == "draw":
            # Get scene coordinates
            scene_pos = self.mapToScene(event.pos())

            # Add point to current drawing
            self.drawing_points.append(SplinePoint(scene_pos.x(), scene_pos.y()))

            # Visual feedback (could add temporary markers here)
        elif event.button() == Qt.LeftButton and self.current_tool == "delete_point":
            # Get item at click position
            item = self.itemAt(event.pos())

            # Check if it's a control point
            from gui.spline_graphics import SplineControlPoint
            if isinstance(item, SplineControlPoint):
                parent_spline = item.parent_spline
                point_index = item.index

                # Remove the point from the spline model
                if len(parent_spline.spline.points) > 2:
                    parent_spline.spline.points.pop(point_index)
                    # Rebuild the spline graphics
                    parent_spline.rebuild()
                else:
                    # Can't delete if only 2 points left (minimum for a spline)
                    print("Cannot delete point: spline needs at least 2 points")
        else:
            super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent):
        """Handle double-click to finish drawing."""
        if event.button() == Qt.LeftButton and self.current_tool == "draw":
            # Finish drawing spline
            if len(self.drawing_points) >= 2:
                # Create spline
                spline = Spline(points=self.drawing_points, closed=False)
                self.add_spline(spline)
                self.spline_created.emit(spline)

                # Reset drawing state
                self.drawing_points = []
        else:
            super().mouseDoubleClickEvent(event)

    def fit_to_view(self):
        """Fit the entire scene to the view."""
        if self.base_image_item:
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
        """Zoom by a given factor."""
        new_zoom = self.zoom_level * factor

        if new_zoom < self.min_zoom or new_zoom > self.max_zoom:
            return

        self.scale(factor, factor)
        self.zoom_level = new_zoom
        self.zoom_changed.emit(self.zoom_level)

    def wheelEvent(self, event: QWheelEvent):
        """Handle mouse wheel for zooming."""
        delta = event.angleDelta().y()

        if delta > 0:
            factor = 1.1
        else:
            factor = 1.0 / 1.1

        self.zoom_by_factor(factor)

    def mouseMoveEvent(self, event: QMouseEvent):
        """Handle mouse move."""
        scene_pos = self.mapToScene(event.pos())
        self.mouse_moved.emit(scene_pos.x(), scene_pos.y())

        super().mouseMoveEvent(event)

    def clear(self):
        """Clear all items."""
        self.scene.clear()
        self.heightmap = None
        self.base_image_item = None
        self.preview_image_item = None
        self.spline_graphics.clear()
