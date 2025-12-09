"""
Reusable UI components for consistent styling across tabs.

This is the PyQt6 equivalent of React components - 
reusable widgets with encapsulated styling and behavior.
"""
from PyQt6.QtWidgets import (
    QLabel, QWidget, QVBoxLayout, QPushButton, QHBoxLayout, 
    QTableWidgetItem, QDialog, QComboBox
)
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QIcon, QFont
import qtawesome as qta
from pathlib import Path


class ScrollResistantComboBox(QComboBox):
    """
    A QComboBox that only responds to mouse wheel events when focused.
    
    This prevents accidental selection changes when scrolling a page
    and the mouse happens to hover over a combo box.
    
    Usage:
        combo = ScrollResistantComboBox()
        combo.addItems(['Option 1', 'Option 2', 'Option 3'])
    """
    
    def __init__(self, parent=None):
        super().__init__(parent)
        # Don't accept focus from mouse wheel - must click to focus
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    
    def wheelEvent(self, event):
        """Only handle wheel events if the combo box has focus."""
        if self.hasFocus():
            super().wheelEvent(event)
        else:
            # Pass the event to parent (allows page scrolling to continue)
            event.ignore()


class TabTitle(QLabel):
    """
    Reusable tab title component with consistent styling.
    
    Like a React component:
    <TabTitle>Submit Orders</TabTitle>
    
    Usage:
        title = TabTitle("Submit Orders from Excel")
        layout.addWidget(title)
    """
    
    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        
        # Set object name for QSS targeting
        self.setObjectName("tabTitle")
        
        # Apply consistent styling
        self.setStyleSheet("""
            QLabel#tabTitle {
                font-size: 18pt;
                font-weight: 600;
                color: #ffffff;
                padding-top: 16px;
                padding-bottom: 16px;
                margin-bottom: 0px;
            }
        """)
        
        # Allow HTML formatting if needed
        self.setTextFormat(Qt.TextFormat.RichText)


class ChipButton(QPushButton):
    """
    Material UI-style chip button with custom color theming.
    
    Like a React component with props:
    <ChipButton color="#4CAF50" icon="fa5s.check" text="Approve" />
    
    Usage:
        buy_btn = ChipButton(
            text="Load BUY Orders",
            icon="fa5s.dollar-sign",
            color="#4CAF50",  # Material Green
            icon_size=18  # Optional: custom icon size in pixels
        )
        buy_btn.clicked.connect(lambda: do_something())
    
    Common Material colors:
        Green (Success): #4CAF50
        Red (Error): #F44336
        Blue (Info): #2196F3
        Orange (Warning): #FF9800
        Purple (Primary): #9C27B0
    """
    
    def __init__(self, text: str, icon: str = None, color: str = "#2196F3", 
                 icon_size: int = None, parent=None):
        """
        Create a chip-style button.
        
        Args:
            text: Button text
            icon: QtAwesome icon name (e.g., 'fa5s.check', 'mdi.refresh')
            color: Hex color for the chip theme (default: Material Blue)
            icon_size: Icon size in pixels (default: 16)
            parent: Parent widget
        """
        # Set up button with icon if provided
        if icon:
            icon_obj = qta.icon(icon, color=color)
            super().__init__(icon_obj, f" {text}", parent)
            
            # Set custom icon size if provided
            if icon_size:
                self.setIconSize(QSize(icon_size, icon_size))
        else:
            super().__init__(text, parent)
        
        # Store color for style generation
        self.color = color
        
        # Convert hex color to RGB for rgba() usage
        r, g, b = self._hex_to_rgb(color)
        
        # Apply chip styling with theme color
        self.setStyleSheet(f"""
            QPushButton {{
                background-color: rgba({r}, {g}, {b}, 0.15);
                color: {color};
                border: 0px solid rgba({r}, {g}, {b}, 0.3);
                border-radius: 12px;
                padding: 0px 10px;
                font-size: 11pt;
                font-weight: 700;
                text-transform: none;
            }}
            QPushButton:hover {{
                background-color: rgba({r}, {g}, {b}, 0.25);
                border: 1px solid rgba({r}, {g}, {b}, 0.5);
            }}
            QPushButton:pressed {{
                background-color: rgba({r}, {g}, {b}, 0.35);
            }}
            QPushButton:disabled {{
                background-color: rgba(128, 128, 128, 0.1);
                color: rgba(128, 128, 128, 0.5);
                border: 0px solid rgba(128, 128, 128, 0.2);
            }}
        """)
    
    @staticmethod
    def _hex_to_rgb(hex_color: str) -> tuple:
        """Convert hex color to RGB tuple."""
        hex_color = hex_color.lstrip('#')
        return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))


class OutlinedButton(QPushButton):
    """
    Material Design outlined button - border and text colored, transparent background.
    Perfect for secondary actions like Cancel, Delete, etc.
    
    Like a React component with props:
    <OutlinedButton color="#F44336" icon="mdi6.close" text="Cancel" />
    
    Usage:
        cancel_btn = OutlinedButton(
            text="Cancel All",
            icon="mdi6.close-circle",
            color="#F44336"  # Material Red
        )
        cancel_btn.clicked.connect(lambda: do_something())
        
        replace_btn = OutlinedButton(
            text="Cancel && Replace",  # Note: && to show single &
            icon="mdi6.swap-horizontal",
            color="#FF9800"  # Material Orange
        )
    
    Common Material colors:
        Red (Danger): #F44336
        Orange (Warning): #FF9800
        Blue (Info): #2196F3
        Teal (Accent): #14b8a6
    """
    
    def __init__(self, text: str, icon: str = None, color: str = "#2196F3",
                 icon_size: int = 24, parent=None):
        """
        Create an outlined button.
        
        Args:
            text: Button text
            icon: QtAwesome icon name (e.g., 'mdi6.close', 'fa5s.check')
            color: Hex color for the button theme (default: Material Blue)
            icon_size: Icon size in pixels (default: 24)
            parent: Parent widget
        """
        # Set up button with icon if provided
        if icon:
            icon_obj = qta.icon(icon, color=color)
            super().__init__(icon_obj, f" {text}", parent)
            self.setIconSize(QSize(icon_size, icon_size))
        else:
            super().__init__(text, parent)
        
        # Store color for style generation
        self.color = color
        
        # Convert hex color to RGB for rgba() usage
        r, g, b = self._hex_to_rgb(color)
        
        # Apply outlined button styling with theme color
        self.setStyleSheet(f"""
            QPushButton {{
                background-color: rgba({r}, {g}, {b}, 0.15);
                color: {color};
                color: white;
                border: 1px solid rgba({r}, {g}, {b}, 0.3);
                border-radius: 6px;
                padding: 4px 8px;
                font-weight: 600;
                min-height: 32px;
            }}
            QPushButton:hover {{
                background-color: rgba({r}, {g}, {b}, 0.25);
                border-color: rgba({r}, {g}, {b}, 0.5);
            }}
            QPushButton:pressed {{
                background-color: rgba({r}, {g}, {b}, 0.35);
            }}
            QPushButton:disabled {{
                background-color: rgba(128, 128, 128, 0.1);
                color: rgba(128, 128, 128, 0.5);
                border: 1px solid rgba(128, 128, 128, 0.2);
            }}
        """)
    
    @staticmethod
    def _hex_to_rgb(hex_color: str) -> tuple:
        """Convert hex color to RGB tuple."""
        hex_color = hex_color.lstrip('#')
        return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))


class SectionTitle(QLabel):
    """
    Smaller section title for subsections within tabs.
    
    Usage:
        section_title = SectionTitle("Active Orders")
        layout.addWidget(section_title)
    """
    
    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        
        self.setObjectName("sectionTitle")
        self.setStyleSheet("""
            QLabel#sectionTitle {
                font-size: 14pt;
                font-weight: 600;
                padding-bottom: 16px;
            }
        """)


class StatusLabel(QLabel):
    """
    Styled status label with color coding.
    
    Usage:
        status = StatusLabel("✓ Orders loaded", status_type="success")
        layout.addWidget(status)
    """
    
    def __init__(self, text: str = "", status_type: str = "info", parent=None):
        super().__init__(text, parent)
        
        self.status_type = status_type
        self.setObjectName("statusLabel")
        self._apply_style()
    
    def _apply_style(self):
        """Apply color based on status type."""
        colors = {
            "success": "#28a745",
            "error": "#dc3545",
            "warning": "#ffc107",
            "info": "#17a2b8",
        }
        
        color = colors.get(self.status_type, colors["info"])
        self.setStyleSheet(f"""
            QLabel#statusLabel {{
                color: {color};
                font-weight: 500;
                padding: 8px;
            }}
        """)
    
    def set_status(self, text: str, status_type: str = "info"):
        """Update status text and type."""
        self.setText(text)
        self.status_type = status_type
        self._apply_style()


class InfoLabel(QLabel):
    """
    Small info/help text label.
    
    Usage:
        info = InfoLabel("Select accounts from the list above")
        layout.addWidget(info)
    """
    
    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        
        self.setObjectName("infoLabel")
        self.setStyleSheet("""
            QLabel#infoLabel {
                font-size: 9pt;
                color: rgba(255, 255, 255, 0.7);
                padding: 4px;
            }
        """)


class Card(QWidget):
    """
    Container widget styled as a card with padding and background.
    
    Like a React card component:
    <Card>
        <Content />
    </Card>
    
    Usage:
        card = Card()
        card.addWidget(my_content)
        layout.addWidget(card)
    """
    
    def __init__(self, padding: int = 16, parent=None):
        super().__init__(parent)
        
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(padding, padding, padding, padding)
        
        self.setObjectName("card")
        self.setStyleSheet("""
            QWidget#card {
                background-color: rgba(255, 255, 255, 0.05);
                border-radius: 8px;
                border: 1px solid rgba(255, 255, 255, 0.1);
            }
        """)
    
    def addWidget(self, widget):
        """Add widget to card."""
        self.layout.addWidget(widget)
    
    def addLayout(self, layout):
        """Add layout to card."""
        self.layout.addLayout(layout)


# Component factory functions (alternative to classes)
# These are simpler if you don't need inheritance

def create_tab_title(text: str) -> QLabel:
    """
    Factory function to create a tab title.
    Simpler than class if you don't need to subclass.
    
    Usage:
        title = create_tab_title("My Tab")
        layout.addWidget(title)
    """
    label = QLabel(text)
    label.setObjectName("tabTitle")
    label.setStyleSheet("""
        QLabel#tabTitle {
            font-size: 18pt;
            font-weight: 600;
            padding-bottom: 24px;
        }
    """)
    return label


def create_section_title(text: str) -> QLabel:
    """Factory function for section titles."""
    label = QLabel(text)
    label.setObjectName("sectionTitle")
    label.setStyleSheet("""
        QLabel#sectionTitle {
            font-size: 14pt;
            font-weight: 600;
            padding-bottom: 16px;
        }
    """)
    return label


class IconLabel(QWidget):
    """
    Label with icon + text, similar to MUI's combination components.
    
    Usage:
        status = IconLabel(
            text="Authenticated",
            icon="mdi6.check-circle",
            icon_color="#22c55e",
            icon_size=20
        )
    """
    def __init__(self, text: str = "", icon: str = None, icon_color: str = "#ffffff",
                 icon_size: int = 20, spacing: int = 8, parent=None):
        super().__init__(parent)
        
        self.icon_label = QLabel()
        self.text_label = QLabel(text)
        self.icon_name = icon
        self.icon_color = icon_color
        self.icon_size = icon_size
        
        # Layout
        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(spacing)
        
        if icon:
            self._update_icon()
            layout.addWidget(self.icon_label)
        
        layout.addWidget(self.text_label)
        layout.addStretch()
        
        self.setLayout(layout)
    
    def _update_icon(self):
        """Update the icon pixmap."""
        if self.icon_name:
            icon = qta.icon(self.icon_name, color=self.icon_color)
            pixmap = icon.pixmap(self.icon_size, self.icon_size)
            self.icon_label.setPixmap(pixmap)
    
    def setText(self, text: str):
        """Update the text."""
        self.text_label.setText(text)
    
    def setIcon(self, icon: str, color: str = None):
        """Update the icon."""
        self.icon_name = icon
        if color:
            self.icon_color = color
        self._update_icon()
    
    def setIconColor(self, color: str):
        """Update the icon color."""
        self.icon_color = color
        self._update_icon()
    
    def setStyleSheet(self, stylesheet: str):
        """Apply stylesheet to the text label."""
        self.text_label.setStyleSheet(stylesheet)


class StyledCheckboxItem(QTableWidgetItem):
    """
    Custom checkbox table item with consistent styling across all Windows themes.
    
    Unlike native Qt checkboxes that inherit system theme (which may have
    poor visibility), this provides explicit green/gray styling with checkmarks.
    
    Usage in QTableWidget:
        checkbox = StyledCheckboxItem(icon_size=32)
        table.setItem(row, col, checkbox)
        
        # Check the state
        if checkbox.checkState() == Qt.CheckState.Checked:
            # Do something
    
    Args:
        icon_size: Size of the checkbox icon in pixels (default: 24)
        parent: Parent widget (optional)
    
    Visual appearance:
        Unchecked: Gray square outline (empty, no fill, no icon)
        Checked: Green square with white checkmark (rounded corners)
    """
    
    def __init__(self, icon_size: int = 24, parent=None):
        super().__init__()
        
        # Make it enabled but NOT selectable (prevents red selection border)
        self.setFlags(Qt.ItemFlag.ItemIsEnabled)
        
        # Store checked state and icon size
        self._is_checked = False
        self.icon_size = icon_size
        
        # Center align
        self.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # Use QtAwesome icons for consistent checkmarks
        self._update_icon()
    
    def _update_icon(self):
        """Update the icon based on check state."""
        if self._is_checked:
            # Checked: Green square with white checkmark (Material Design)
            icon = qta.icon('mdi6.checkbox-marked', color='#28a745')
        else:
            # Unchecked: Empty gray square outline (Material Design)
            icon = qta.icon('mdi6.checkbox-blank-outline', color='#6c757d')
        
        # Set icon directly (table's setIconSize handles the sizing)
        self.setIcon(icon)
    
    def checkState(self):
        """Get the check state (compatible with Qt API)."""
        return Qt.CheckState.Checked if self._is_checked else Qt.CheckState.Unchecked
    
    def setCheckState(self, state):
        """Set the check state (compatible with Qt API)."""
        self._is_checked = (state == Qt.CheckState.Checked)
        self._update_icon()
    
    def toggle(self):
        """Toggle the checked state."""
        self._is_checked = not self._is_checked
        self._update_icon()


class StyledConfirmationDialog(QDialog):
    """
    Simple styled confirmation dialog for order submission.
    
    Just one level up from standard Windows dialog with:
    - Custom colored border (green for live, purple for paper)
    - Themed buttons
    - Clean, standard-sized layout
    
    Usage:
        dialog = StyledConfirmationDialog(
            parent=self,
            message="Submit 25 orders for 5 symbol(s):\\nAAPL, GOOGL...",
            is_paper_trading=True
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            # User clicked Yes
            pass
    """
    
    def __init__(self, parent=None, message="", submit_text="Submit", is_paper_trading=True):
        super().__init__(parent)
        
        self.setWindowTitle("CONFIRM SUBMISSION")
        
        # Choose theme colors based on trading mode
        if is_paper_trading:
            border_color = "#9C27B0"  # Purple for paper trading
            button_color = "#9C27B0"
            button_hover = "#7B1FA2"
        else:
            border_color = "#1B4D3E"  # Green for live trading
            button_color = "#4CAF50"
            button_hover = "#45A049"
        
        # Apply custom stylesheet - just subtle border and button theming
        self.setStyleSheet(f"""
            QDialog {{
                border: 3px solid {border_color};
            }}
            QPushButton#submitButton {{
                background-color: {button_color};
                color: white;
                padding: 6px 16px;
                border: none;
                border-radius: 8px;
                font-weight: bold;
            }}
            QPushButton#submitButton:hover {{
                background-color: {button_hover};
            }}
            QPushButton#cancelButton {{
                background-color: #666666;
                color: white;
                padding: 6px 16px;
                border: none;
                border-radius: 8px;
            }}
            QPushButton#cancelButton:hover {{
                background-color: #777777;
            }}
        """)
        
        # Create layout
        layout = QVBoxLayout()
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Message label
        message_label = QLabel(message)
        message_label.setWordWrap(True)
        message_label.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(message_label)
        
        # Buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        cancel_button = QPushButton("Cancel")
        cancel_button.setObjectName("cancelButton")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(cancel_button)
        
        submit_button = QPushButton(submit_text)
        submit_button.setIcon(qta.icon('mdi6.send', color='white'))
        submit_button.setIconSize(QSize(28, 28))

        submit_button.setObjectName("submitButton")
        submit_button.clicked.connect(self.accept)
        submit_button.setDefault(False)  # Don't make it default (safety)
        button_layout.addWidget(submit_button)
        
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
        self.setMinimumWidth(350)

