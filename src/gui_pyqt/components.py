"""
Reusable UI components for consistent styling across tabs.

This is the PyQt6 equivalent of React components - 
reusable widgets with encapsulated styling and behavior.
"""
from PyQt6.QtWidgets import QLabel, QWidget, QVBoxLayout
from PyQt6.QtCore import Qt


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
                padding-bottom: 24px;
                margin-bottom: 0px;
            }
        """)
        
        # Allow HTML formatting if needed
        self.setTextFormat(Qt.TextFormat.RichText)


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

