"""
OAuth authentication dialog for eTrade API.
eTrade uses OAuth 1.0a with verification codes (not callback URLs).
"""
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTextEdit, QLineEdit, QMessageBox
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from loguru import logger
import webbrowser


class ETradeOAuthDialog(QDialog):
    """Dialog for handling eTrade OAuth 1.0a authentication flow."""
    
    def __init__(self, oauth_url: str, parent=None):
        """
        Initialize eTrade OAuth dialog.
        
        Args:
            oauth_url: The OAuth authorization URL to display
            parent: Parent widget
        """
        super().__init__(parent)
        self.oauth_url = oauth_url
        self.verification_code = None
        
        self.setWindowTitle("eTrade Authentication")
        self.setMinimumWidth(600)
        self.setMinimumHeight(400)
        
        self.init_ui()
    
    def init_ui(self):
        """Initialize user interface."""
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        # Title
        title = QLabel("<h2>🔐 eTrade Authentication</h2>")
        layout.addWidget(title)
        
        # Instructions
        instructions = QLabel(
            "<p>Please follow these steps to authenticate:</p>"
            "<ol>"
            "<li>Click 'Open in Browser' below</li>"
            "<li>Log into your eTrade account</li>"
            "<li>Click 'Accept' when asked for permissions</li>"
            "<li>Copy the <b>verification code</b> displayed on the page</li>"
            "<li>Paste it in the box below and click 'Submit'</li>"
            "</ol>"
        )
        instructions.setWordWrap(True)
        layout.addWidget(instructions)
        
        # OAuth URL display
        url_label = QLabel("<b>Step 1: Open this URL in your browser</b>")
        layout.addWidget(url_label)
        
        # OAuth URL text box (read-only)
        self.url_text = QTextEdit()
        self.url_text.setPlainText(self.oauth_url)
        self.url_text.setReadOnly(True)
        self.url_text.setMaximumHeight(80)
        self.url_text.setStyleSheet("color: gray; font-family: monospace;")
        layout.addWidget(self.url_text)
        
        # Buttons for URL
        url_buttons = QHBoxLayout()
        
        copy_btn = QPushButton("📋 Copy URL")
        copy_btn.clicked.connect(self.copy_url)
        copy_btn.setToolTip("Copy the OAuth URL to clipboard")
        url_buttons.addWidget(copy_btn)
        
        open_btn = QPushButton("🌐 Open in Browser")
        open_btn.clicked.connect(self.open_browser)
        open_btn.setStyleSheet("""
            QPushButton {
                background-color: #14b8a6;
                color: white;
                font-weight: bold;
                padding: 8px;
            }
            QPushButton:hover {
                background-color: #0d9488;
            }
        """)
        url_buttons.addWidget(open_btn)
        
        layout.addLayout(url_buttons)
        
        layout.addSpacing(20)
        
        # Verification code input
        code_label = QLabel("<b>Step 2: Enter the verification code</b>")
        layout.addWidget(code_label)
        
        help_text = QLabel(
            "After logging in and accepting permissions, eTrade will display a "
            "verification code. Copy that code and paste it below."
        )
        help_text.setWordWrap(True)
        help_text.setStyleSheet("color: gray; font-size: 10pt;")
        layout.addWidget(help_text)
        
        self.code_input = QLineEdit()
        self.code_input.setPlaceholderText("Enter verification code (e.g., ABCD1234)")
        self.code_input.returnPressed.connect(self.submit)
        layout.addWidget(self.code_input)
        
        # Bottom buttons
        layout.addStretch()
        
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(cancel_btn)
        
        submit_btn = QPushButton("✓ Submit")
        submit_btn.clicked.connect(self.submit)
        submit_btn.setDefault(True)
        submit_btn.setStyleSheet("""
            QPushButton {
                background-color: #22c55e;
                color: white;
                font-weight: bold;
                padding: 8px 16px;
            }
            QPushButton:hover {
                background-color: #16a34a;
            }
        """)
        button_layout.addWidget(submit_btn)
        
        layout.addLayout(button_layout)
    
    def copy_url(self):
        """Copy OAuth URL to clipboard."""
        from PyQt6.QtWidgets import QApplication
        clipboard = QApplication.clipboard()
        clipboard.setText(self.oauth_url)
        logger.info("eTrade OAuth URL copied to clipboard")
        QMessageBox.information(
            self,
            "Copied",
            "OAuth URL copied to clipboard!\n\nPaste it into your browser."
        )
    
    def open_browser(self):
        """Open OAuth URL in default browser."""
        try:
            webbrowser.open(self.oauth_url)
            logger.info("Opened eTrade OAuth URL in browser")
        except Exception as e:
            logger.error(f"Failed to open browser: {e}")
            QMessageBox.warning(
                self,
                "Browser Error",
                f"Could not open browser automatically.\n\n"
                f"Please copy the URL manually and paste it into your browser."
            )
    
    def submit(self):
        """Submit verification code."""
        self.verification_code = self.code_input.text().strip()
        
        if not self.verification_code:
            QMessageBox.warning(
                self,
                "No Code",
                "Please enter the verification code before submitting."
            )
            return
        
        if len(self.verification_code) < 4:
            QMessageBox.warning(
                self,
                "Invalid Code",
                "The verification code seems too short.\n\n"
                "Make sure you copied the entire code from eTrade."
            )
            return
        
        logger.info("Verification code received, proceeding with authentication")
        self.accept()
    
    def get_verification_code(self) -> str:
        """Get the verification code entered by user."""
        return self.verification_code

