"""Graphics items for visualizing and editing splines."""

from PySide6.QtWidgets import QGraphicsItem, QGraphicsEllipseItem, QGraphicsPathItem
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QPen, QBrush, QColor, QPainterPath

from models import Spline, SplinePoint
from core import SplineInterpolator


class SplineControlPoint(QGraphicsEllipseItem):
    """Graphics item for a spline control point."""

    def __init__(self, x: float, y: float, index: int, parent_spline):
        """Initialize control point.

        Args:
            x: X coordinate
            y: Y coordinate
            index: Index in spline's points list
            parent_spline: Parent SplineGraphicsItem
        """
        # Create circle centered at (x, y)
        radius = 5
        super().__init__(-radius, -radius, radius * 2, radius * 2)

        self.index = index
        self.parent_spline = parent_spline

        # Position
        self.setPos(x, y)

        # Styling
        self.setPen(QPen(QColor(255, 255, 0), 2))  # Yellow outline
        self.setBrush(QBrush(QColor(255, 200, 0)))  # Orange fill

        # Make draggable
        self.setFlag(QGraphicsItem.ItemIsMovable, True)
        self.setFlag(QGraphicsItem.ItemIsSelectable, True)
        self.setFlag(QGraphicsItem.ItemSendsGeometryChanges, True)

        # Z-order (above spline curve)
        self.setZValue(2)

    def itemChange(self, change, value):
        """Handle item changes (position updates).

        Args:
            change: Type of change
            value: New value

        Returns:
            Processed value
        """
        if change == QGraphicsItem.ItemPositionChange and self.scene():
            # Update parent spline when position changes
            new_pos = value
            self.parent_spline.update_control_point(self.index, new_pos.x(), new_pos.y())

        return super().itemChange(change, value)

    def mousePressEvent(self, event):
        """Handle mouse press for selection highlight."""
        # Highlight when selected
        self.setPen(QPen(QColor(255, 100, 100), 3))  # Red outline when pressed
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        """Handle mouse release."""
        # Return to normal color
        self.setPen(QPen(QColor(255, 255, 0), 2))
        super().mouseReleaseEvent(event)


class SplineGraphicsItem(QGraphicsPathItem):
    """Graphics item for visualizing a spline curve."""

    def __init__(self, spline: Spline, color: tuple = None):
        """Initialize spline graphics item.

        Args:
            spline: Spline data model
            color: Optional RGB tuple (0-255) for custom color
        """
        super().__init__()

        self.spline = spline
        self.control_points = []
        self.is_highlighted = False

        # Styling colors
        if color:
            self.normal_color = QColor(*color)
        else:
            self.normal_color = QColor(0, 255, 255)  # Cyan default
        self.highlight_color = QColor(255, 100, 255)  # Magenta
        self.custom_color = color  # Store custom color

        # Set initial styling
        self.setPen(QPen(self.normal_color, 2, Qt.SolidLine))
        self.setZValue(1)  # Below control points

        # Build graphics
        self.rebuild()

    def rebuild(self):
        """Rebuild the spline visualization."""
        # Clear existing control points
        for cp in self.control_points:
            if cp.scene():
                cp.scene().removeItem(cp)
        self.control_points.clear()

        # Create control points
        for i, point in enumerate(self.spline.points):
            cp = SplineControlPoint(point.x, point.y, i, self)
            self.control_points.append(cp)

            # Add to scene if we're in one
            if self.scene():
                self.scene().addItem(cp)

        # Update curve path
        self.update_curve()

    def update_curve(self):
        """Update the interpolated curve path."""
        if len(self.spline.points) < 2:
            self.setPath(QPainterPath())
            return

        # Interpolate spline
        interpolated = SplineInterpolator.interpolate_spline(
            self.spline, samples_per_segment=20
        )

        # Create path
        path = QPainterPath()
        if interpolated:
            path.moveTo(interpolated[0][0], interpolated[0][1])
            for x, y in interpolated[1:]:
                path.lineTo(x, y)

            # Close path if spline is closed
            if self.spline.closed and len(interpolated) > 0:
                path.lineTo(interpolated[0][0], interpolated[0][1])

        self.setPath(path)

    def update_control_point(self, index: int, x: float, y: float):
        """Update a control point position.

        Args:
            index: Index of control point
            x: New X coordinate
            y: New Y coordinate
        """
        if 0 <= index < len(self.spline.points):
            self.spline.points[index].x = x
            self.spline.points[index].y = y
            self.update_curve()

    def add_control_point(self, x: float, y: float, index: int = -1):
        """Add a new control point.

        Args:
            x: X coordinate
            y: Y coordinate
            index: Insert position (-1 for append)
        """
        point = SplinePoint(x, y)
        self.spline.add_point(point, index)
        self.rebuild()

    def remove_control_point(self, index: int):
        """Remove a control point.

        Args:
            index: Index to remove
        """
        try:
            self.spline.remove_point(index)
            self.rebuild()
        except ValueError:
            # Can't remove if < 2 points would remain
            pass

    def set_visible(self, visible: bool):
        """Set visibility of spline and control points.

        Args:
            visible: Whether to show spline
        """
        self.spline.visible = visible
        self.setVisible(visible)
        for cp in self.control_points:
            cp.setVisible(visible)

    def set_color(self, color: tuple):
        """Set the spline color.

        Args:
            color: RGB tuple (0-255)
        """
        self.custom_color = color
        self.normal_color = QColor(*color)
        if not self.is_highlighted:
            self.setPen(QPen(self.normal_color, 2, Qt.SolidLine))

    def set_highlighted(self, highlighted: bool):
        """Set highlight state of the spline.

        Args:
            highlighted: Whether to highlight the spline
        """
        self.is_highlighted = highlighted
        if highlighted:
            self.setPen(QPen(self.highlight_color, 3, Qt.SolidLine))  # Thicker magenta
        else:
            self.setPen(QPen(self.normal_color, 2, Qt.SolidLine))  # Normal cyan

    def cleanup(self):
        """Clean up graphics items."""
        for cp in self.control_points:
            if cp.scene():
                cp.scene().removeItem(cp)
        self.control_points.clear()
