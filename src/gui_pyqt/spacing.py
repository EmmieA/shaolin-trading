"""
Spacing utilities for consistent UI layout.

This module provides reusable spacing components and constants
for maintaining a consistent design system across the application.
Similar to Material Design spacing or Bootstrap spacing utilities.
"""
from PyQt6.QtWidgets import QWidget, QSpacerItem, QSizePolicy, QVBoxLayout, QHBoxLayout
from PyQt6.QtCore import Qt


# Standard spacing constants (8px grid system)
# Based on Material Design spacing: multiples of 4 or 8
SPACING_NONE = 0
SPACING_XS = 4
SPACING_SM = 8
SPACING_MD = 16
SPACING_LG = 24
SPACING_XL = 32
SPACING_XXL = 48


def add_vertical_spacer(layout, size="md"):
    """
    Add vertical space to a layout.
    
    Args:
        layout: QLayout to add spacing to
        size: Size name ("xs", "sm", "md", "lg", "xl", "xxl") or int
    
    Example:
        add_vertical_spacer(layout, "lg")  # 24px space
        add_vertical_spacer(layout, 12)    # 12px space
    """
    spacing_map = {
        "none": SPACING_NONE,
        "xs": SPACING_XS,
        "sm": SPACING_SM,
        "md": SPACING_MD,
        "lg": SPACING_LG,
        "xl": SPACING_XL,
        "xxl": SPACING_XXL,
    }
    
    if isinstance(size, int):
        spacing = size
    else:
        spacing = spacing_map.get(size, SPACING_MD)
    
    layout.addSpacing(spacing)


def add_horizontal_spacer(layout, size="md"):
    """
    Add horizontal space to a layout.
    
    Args:
        layout: QLayout to add spacing to
        size: Size name ("xs", "sm", "md", "lg", "xl", "xxl") or int
    
    Example:
        add_horizontal_spacer(button_layout, "sm")  # 8px space
    """
    spacing_map = {
        "none": SPACING_NONE,
        "xs": SPACING_XS,
        "sm": SPACING_SM,
        "md": SPACING_MD,
        "lg": SPACING_LG,
        "xl": SPACING_XL,
        "xxl": SPACING_XXL,
    }
    
    if isinstance(size, int):
        spacing = size
    else:
        spacing = spacing_map.get(size, SPACING_MD)
    
    layout.addSpacing(spacing)


def add_stretch(layout, factor=1):
    """
    Add flexible space that stretches to fill available space.
    Pushes widgets apart (like justify-content: space-between in CSS).
    
    Args:
        layout: QLayout to add stretch to
        factor: Stretch factor (higher = takes more space)
    
    Example:
        layout.addWidget(left_button)
        add_stretch(layout)  # Push to sides
        layout.addWidget(right_button)
    """
    layout.addStretch(factor)


def create_spacer_widget(height=None, width=None):
    """
    Create an invisible spacer widget with fixed size.
    Useful when you need a widget (not just spacing) in a layout.
    
    Args:
        height: Fixed height in pixels (None = flexible)
        width: Fixed width in pixels (None = flexible)
    
    Returns:
        QWidget configured as a spacer
    
    Example:
        spacer = create_spacer_widget(height=20)
        layout.addWidget(spacer)
    """
    spacer = QWidget()
    spacer.setObjectName("spacer")
    
    if height is not None:
        spacer.setFixedHeight(height)
    if width is not None:
        spacer.setFixedWidth(width)
    
    # Make it transparent
    spacer.setStyleSheet("QWidget#spacer { background: transparent; }")
    
    return spacer


def create_expanding_spacer(orientation="vertical"):
    """
    Create a spacer that expands to fill available space.
    
    Args:
        orientation: "vertical" or "horizontal"
    
    Returns:
        QSpacerItem that expands
    
    Example:
        spacer = create_expanding_spacer("vertical")
        layout.addItem(spacer)
    """
    if orientation == "vertical":
        return QSpacerItem(0, 0, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)
    else:
        return QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)


class Section(QWidget):
    """
    Container widget with standard padding (like a <section> in HTML).
    Provides consistent spacing around content.
    
    Args:
        padding: Size name ("sm", "md", "lg") or tuple (left, top, right, bottom)
        spacing: Spacing between child widgets (int or size name)
        parent: Parent widget
    
    Example:
        section = Section(padding="lg", spacing="md")
        section.addWidget(title_label)
        section.addWidget(button_row)
        main_layout.addWidget(section)
    """
    
    def __init__(self, padding="md", spacing="md", parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        
        # Set padding (margins)
        if isinstance(padding, tuple):
            self.layout.setContentsMargins(*padding)
        else:
            padding_map = {
                "none": (0, 0, 0, 0),
                "xs": (4, 4, 4, 4),
                "sm": (8, 8, 8, 8),
                "md": (16, 16, 16, 16),
                "lg": (24, 24, 24, 24),
                "xl": (32, 32, 32, 32),
            }
            self.layout.setContentsMargins(*padding_map.get(padding, (16, 16, 16, 16)))
        
        # Set spacing between children
        if isinstance(spacing, int):
            self.layout.setSpacing(spacing)
        else:
            spacing_map = {
                "none": 0,
                "xs": 4,
                "sm": 8,
                "md": 16,
                "lg": 24,
                "xl": 32,
            }
            self.layout.setSpacing(spacing_map.get(spacing, 16))
    
    def addWidget(self, widget, stretch=0, alignment=Qt.AlignmentFlag.Align(0)):
        """Add widget to section."""
        self.layout.addWidget(widget, stretch, alignment)
    
    def addLayout(self, layout, stretch=0):
        """Add layout to section."""
        self.layout.addLayout(layout, stretch)
    
    def addSpacing(self, size):
        """Add spacing within section."""
        self.layout.addSpacing(size)
    
    def addStretch(self, factor=1):
        """Add stretch within section."""
        self.layout.addStretch(factor)


class HSpacer(QWidget):
    """Horizontal spacer widget (like <hr> in HTML but invisible)."""
    
    def __init__(self, size="md", parent=None):
        super().__init__(parent)
        
        spacing_map = {
            "xs": SPACING_XS,
            "sm": SPACING_SM,
            "md": SPACING_MD,
            "lg": SPACING_LG,
            "xl": SPACING_XL,
            "xxl": SPACING_XXL,
        }
        
        height = spacing_map.get(size, SPACING_MD) if isinstance(size, str) else size
        self.setFixedHeight(height)
        self.setStyleSheet("background: transparent;")


class VSpacer(QWidget):
    """Vertical spacer widget."""
    
    def __init__(self, size="md", parent=None):
        super().__init__(parent)
        
        spacing_map = {
            "xs": SPACING_XS,
            "sm": SPACING_SM,
            "md": SPACING_MD,
            "lg": SPACING_LG,
            "xl": SPACING_XL,
            "xxl": SPACING_XXL,
        }
        
        width = spacing_map.get(size, SPACING_MD) if isinstance(size, str) else size
        self.setFixedWidth(width)
        self.setStyleSheet("background: transparent;")


# Convenience function for setting consistent layout properties
def configure_layout(layout, spacing="md", margins="md"):
    """
    Configure a layout with consistent spacing and margins.
    
    Args:
        layout: QLayout to configure
        spacing: Spacing between items (int or size name)
        margins: Margins around layout (int, size name, or tuple)
    
    Example:
        layout = QVBoxLayout()
        configure_layout(layout, spacing="lg", margins="md")
    """
    # Set spacing
    if isinstance(spacing, int):
        layout.setSpacing(spacing)
    else:
        spacing_map = {
            "none": 0,
            "xs": 4,
            "sm": 8,
            "md": 16,
            "lg": 24,
            "xl": 32,
        }
        layout.setSpacing(spacing_map.get(spacing, 16))
    
    # Set margins
    if isinstance(margins, tuple):
        layout.setContentsMargins(*margins)
    elif isinstance(margins, int):
        layout.setContentsMargins(margins, margins, margins, margins)
    else:
        margin_map = {
            "none": (0, 0, 0, 0),
            "xs": (4, 4, 4, 4),
            "sm": (8, 8, 8, 8),
            "md": (16, 16, 16, 16),
            "lg": (24, 24, 24, 24),
            "xl": (32, 32, 32, 32),
        }
        layout.setContentsMargins(*margin_map.get(margins, (16, 16, 16, 16)))


# Design system recommendation: Use these standard combinations
BUTTON_ROW_SPACING = SPACING_SM  # 8px between buttons
SECTION_SPACING = SPACING_LG      # 24px between sections
FORM_FIELD_SPACING = SPACING_MD   # 16px between form fields
CARD_PADDING = SPACING_LG         # 24px inside cards

