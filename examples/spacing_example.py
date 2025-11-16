"""
Example: Using the spacing system in your UI

This file shows how to integrate the spacing utilities
into your existing PyQt6 layouts.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
    QLabel, QTableWidget, QComboBox
)
from src.gui_pyqt.spacing import (
    add_vertical_spacer,
    add_horizontal_spacer,
    add_stretch,
    Section,
    HSpacer,
    configure_layout,
    BUTTON_ROW_SPACING,
    SECTION_SPACING,
)


class BeforeExample(QWidget):
    """Before: No consistent spacing"""
    
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout()
        
        # Everything cramped together
        layout.addWidget(QLabel("Orders"))
        layout.addWidget(QPushButton("Load"))
        layout.addWidget(QPushButton("Submit"))
        layout.addWidget(QTableWidget())
        
        self.setLayout(layout)


class AfterExample(QWidget):
    """After: Using spacing system"""
    
    def __init__(self):
        super().__init__()
        
        # Create main section with padding
        section = Section(padding="lg", spacing="md")
        
        # Title
        title = QLabel("Orders")
        title.setStyleSheet("font-size: 18pt; font-weight: 600;")
        section.addWidget(title)
        
        # Space after title (like H1 margin)
        add_vertical_spacer(section.layout, "lg")
        
        # Button row with consistent spacing
        button_layout = QHBoxLayout()
        button_layout.setSpacing(BUTTON_ROW_SPACING)
        
        button_layout.addWidget(QPushButton("📥 Load BUY"))
        button_layout.addWidget(QPushButton("📥 Load SELL"))
        button_layout.addWidget(QPushButton("🔄 Refresh"))
        
        add_stretch(button_layout)  # Push submit to right
        
        button_layout.addWidget(QPushButton("✅ Submit"))
        
        section.addLayout(button_layout)
        
        # Space before table
        add_vertical_spacer(section.layout, "lg")
        
        # Table
        section.addWidget(QTableWidget())
        
        # Set as main layout
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(section)
        self.setLayout(main_layout)


class FormExample(QWidget):
    """Example: Form with consistent field spacing"""
    
    def __init__(self):
        super().__init__()
        
        # Form section
        form = Section(padding="lg", spacing="md")
        
        # Field 1
        form.addWidget(QLabel("Order Type:"))
        form.addWidget(QComboBox())
        
        # Field 2
        form.addWidget(QLabel("Quantity:"))
        form.addWidget(QComboBox())
        
        # Space before buttons
        add_vertical_spacer(form.layout, "xl")
        
        # Buttons
        buttons = QHBoxLayout()
        buttons.setSpacing(BUTTON_ROW_SPACING)
        add_stretch(buttons)  # Push to right
        buttons.addWidget(QPushButton("Cancel"))
        buttons.addWidget(QPushButton("Submit"))
        
        form.addLayout(buttons)
        
        # Set layout
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(form)
        self.setLayout(main_layout)


class MultiSectionExample(QWidget):
    """Example: Multiple sections with spacing between"""
    
    def __init__(self):
        super().__init__()
        
        main_layout = QVBoxLayout()
        configure_layout(main_layout, spacing="none", margins="lg")
        
        # Section 1: Header
        header_section = Section(padding="md")
        header_section.addWidget(QLabel("Dashboard"))
        main_layout.addWidget(header_section)
        
        # Space between sections
        main_layout.addSpacing(SECTION_SPACING)
        
        # Section 2: Orders
        orders_section = Section(padding="lg")
        orders_section.addWidget(QLabel("Orders"))
        orders_section.addWidget(QTableWidget())
        main_layout.addWidget(orders_section)
        
        # Space between sections
        main_layout.addSpacing(SECTION_SPACING)
        
        # Section 3: History
        history_section = Section(padding="lg")
        history_section.addWidget(QLabel("History"))
        history_section.addWidget(QTableWidget())
        main_layout.addWidget(history_section)
        
        # Push everything to top
        add_stretch(main_layout)
        
        self.setLayout(main_layout)


class WidgetSpacerExample(QWidget):
    """Example: Using HSpacer and VSpacer widgets"""
    
    def __init__(self):
        super().__init__()
        
        layout = QVBoxLayout()
        
        layout.addWidget(QLabel("Section 1"))
        layout.addWidget(QTableWidget())
        
        # Visual separator (like <hr> but invisible)
        layout.addWidget(HSpacer("xl"))  # 32px tall spacer
        
        layout.addWidget(QLabel("Section 2"))
        layout.addWidget(QTableWidget())
        
        self.setLayout(layout)


# Quick reference for common patterns
PATTERNS = {
    "button_row": """
        button_layout = QHBoxLayout()
        button_layout.setSpacing(BUTTON_ROW_SPACING)
        button_layout.addWidget(btn1)
        button_layout.addWidget(btn2)
        add_stretch(button_layout)
        button_layout.addWidget(submit_btn)
    """,
    
    "section_with_title": """
        section = Section(padding="lg")
        section.addWidget(title_label)
        add_vertical_spacer(section.layout, "lg")
        section.addWidget(content)
    """,
    
    "form_fields": """
        form = Section(padding="lg", spacing="md")
        form.addWidget(label1)
        form.addWidget(input1)
        form.addWidget(label2)
        form.addWidget(input2)
    """,
    
    "page_layout": """
        page = QVBoxLayout()
        configure_layout(page, spacing="lg", margins="xl")
        page.addWidget(header)
        page.addWidget(content)
        add_stretch(page)
        page.addWidget(footer)
    """,
}

