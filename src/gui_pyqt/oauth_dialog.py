"""
OAuth authentication dialog for Schwab API.
Provides a GUI-based OAuth flow instead of command-line prompts.
"""
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTextEdit, QLineEdit, QMessageBox
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from loguru import logger
import webbrowser

from config import Config


class OAuthDialog(QDialog):
    """Dialog for handling Schwab OAuth authentication flow."""
    
    def __init__(self, oauth_url: str, parent=None):
        """
        Initialize OAuth dialog.
        
        Args:
            oauth_url: The OAuth authorization URL to display
            parent: Parent widget
        """
        super().__init__(parent)
        self.oauth_url = oauth_url
        self.callback_url = None
        
        self.setWindowTitle("Schwab Authentication")
        self.setMinimumWidth(600)
        self.setMinimumHeight(400)
        
        self.init_ui()
    
    def init_ui(self):
        """Initialize user interface."""
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        # Title
        title = QLabel("<h2>🔐 Schwab Authentication</h2>")
        layout.addWidget(title)
        
        # Instructions
        instructions = QLabel(
            "<p>Please follow these steps to authenticate:</p>"
            "<ol>"
            "<li>Click 'Open in Browser' below</li>"
            "<li>Log into your Schwab account</li>"
            "<li>Click 'Allow' when asked for permissions</li>"
            "<li>Copy the ENTIRE redirect URL from the browser</li>"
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
        self.url_text.setStyleSheet("background-color: #f0f0f0; font-family: monospace;")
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
        
        # Callback URL input
        callback_label = QLabel("<b>Step 2: Paste the redirect URL here</b>")
        layout.addWidget(callback_label)
        
        help_text = QLabel(
            "After logging in, your browser will redirect to a URL that starts with "
            "'https://127.0.0.1:8182'. Copy the ENTIRE URL and paste it below."
        )
        help_text.setWordWrap(True)
        help_text.setStyleSheet("color: gray; font-size: 10pt;")
        layout.addWidget(help_text)
        
        self.callback_input = QLineEdit()
        self.callback_input.setPlaceholderText("https://127.0.0.1:8182/?code=...")
        self.callback_input.returnPressed.connect(self.submit)
        layout.addWidget(self.callback_input)
        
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
        logger.info("OAuth URL copied to clipboard")
        QMessageBox.information(
            self,
            "Copied",
            "OAuth URL copied to clipboard!\n\nPaste it into your browser."
        )
    
    def open_browser(self):
        """Open OAuth URL in default browser."""
        try:
            webbrowser.open(self.oauth_url)
            logger.info("Opened OAuth URL in browser")
        except Exception as e:
            logger.error(f"Failed to open browser: {e}")
            QMessageBox.warning(
                self,
                "Browser Error",
                f"Could not open browser automatically.\n\n"
                f"Please copy the URL manually and paste it into your browser."
            )
    
    def submit(self):
        """Submit callback URL."""
        self.callback_url = self.callback_input.text().strip()
        
        if not self.callback_url:
            QMessageBox.warning(
                self,
                "No URL",
                "Please paste the redirect URL before submitting."
            )
            return
        
        if not self.callback_url.startswith("https://127.0.0.1"):
            QMessageBox.warning(
                self,
                "Invalid URL",
                "The URL should start with 'https://127.0.0.1:8182'.\n\n"
                "Make sure you copied the ENTIRE redirect URL from your browser."
            )
            return
        
        logger.info("Callback URL received, proceeding with authentication")
        self.accept()
    
    def get_callback_url(self) -> str:
        """Get the callback URL entered by user."""
        return self.callback_url

