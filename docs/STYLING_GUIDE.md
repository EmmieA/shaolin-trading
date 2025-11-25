# Custom Styling Guide

Your app now has custom QSS (Qt Style Sheets) on top of Material Design! 🎨

## How It Works

1. **Material Design base** - `qt-material` provides the foundation
2. **Custom QSS** - Layered on top in `apply_custom_styles()` function in `main.py`

## Current Custom Styles

### 🔤 Fonts
```css
QWidget {
    font-family: 'Segoe UI', 'Roboto', 'Arial', sans-serif;
}
```

### 🔘 Buttons
- Border radius: `8px` (rounded corners)
- Padding: `10px 20px`
- Min height: `36px`
- Font weight: `500` (medium)

### 📊 Tables
- Border radius: `8px`
- Cell padding: `8px`
- Subtle gridlines

### 📑 Tabs
- Top corners rounded: `8px 8px 0px 0px`
- Padding: `10px 20px`

### 📝 Input Fields
- Border radius: `6px`
- Padding: `8px`
- Min height: `32px`

## Customization Examples

### Change Button Corner Radius

Edit the `apply_custom_styles()` function in `main.py`:

```python
QPushButton {
    border-radius: 4px;  /* Less rounded */
    # or
    border-radius: 16px;  /* More rounded */
    # or
    border-radius: 0px;   /* Square corners */
}
```

### Change Font Family

```python
QWidget {
    font-family: 'Inter', 'SF Pro Display', 'Helvetica Neue', sans-serif;
}
```

**Popular font stacks:**
- **Modern/Tech**: `'Inter', 'SF Pro Display', sans-serif`
- **Professional**: `'Segoe UI', 'Roboto', 'Arial', sans-serif`
- **Minimal**: `'Helvetica Neue', 'Arial', sans-serif`
- **Classic**: `'Georgia', 'Times New Roman', serif`

### Change Font Sizes

```python
QWidget {
    font-size: 11pt;  /* Slightly larger */
}

QPushButton {
    font-size: 12pt;  /* Bigger buttons */
}

QLabel {
    font-size: 10pt;  /* Smaller labels */
}
```

### Style Specific Buttons

Target buttons by their text or add object names:

```python
/* Style Submit button specifically */
QPushButton[text="✅ Submit Orders"] {
    background-color: #28a745;
    border-radius: 12px;
    font-weight: 600;
}

/* Danger/Cancel buttons */
QPushButton[text*="Cancel"] {
    background-color: #dc3545;
}
```

### Custom Colors

```python
/* Override Material colors */
QPushButton {
    background-color: #6200ea;  /* Custom purple */
    color: white;
}

QPushButton:hover {
    background-color: #7c4dff;  /* Lighter on hover */
}

QTableWidget {
    background-color: #1a1a1a;  /* Darker table */
}
```

### Shadows and Effects

```python
QPushButton {
    border-radius: 8px;
    border: none;
    box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
}

QTableWidget {
    border: 1px solid rgba(255, 255, 255, 0.1);
    box-shadow: 0 4px 8px rgba(0, 0, 0, 0.3);
}
```

### Table Header Styling

```python
QHeaderView::section {
    background-color: #2d2d2d;
    color: white;
    padding: 12px;
    border: none;
    font-weight: 600;
    border-radius: 4px;
}

QHeaderView::section:hover {
    background-color: #3d3d3d;
}
```

### Status Labels by Color

```python
/* Success messages */
QLabel[text^="✓"] {
    color: #28a745;
    font-weight: 600;
}

/* Error messages */
QLabel[text^="❌"] {
    color: #dc3545;
    font-weight: 600;
}

/* Warning messages */
QLabel[text^="⚠️"] {
    color: #ffc107;
    font-weight: 600;
}
```

## QSS Selectors Reference

- `QWidget` - All widgets
- `QPushButton` - All buttons
- `QLabel` - All labels
- `QTableWidget` - Tables
- `QHeaderView::section` - Table headers
- `QTabWidget::pane` - Tab content area
- `QTabBar::tab` - Individual tabs
- `QLineEdit` - Text input fields
- `QComboBox` - Dropdown lists
- `QCheckBox` - Checkboxes

## Pseudo-States

- `:hover` - When mouse is over
- `:pressed` - When clicked
- `:disabled` - When disabled
- `:checked` - When checked (checkboxes)
- `:focus` - When has keyboard focus

## Example: Trading App Theme

```python
def apply_custom_styles(app: QApplication):
    custom_qss = """
    /* Professional trading theme */
    QWidget {
        font-family: 'Inter', 'SF Pro Display', sans-serif;
    }
    
    /* Bold action buttons */
    QPushButton {
        border-radius: 6px;
        padding: 12px 24px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    
    /* Table with clear separation */
    QTableWidget {
        border: 1px solid rgba(255, 255, 255, 0.1);
        gridline-color: rgba(255, 255, 255, 0.05);
    }
    
    QHeaderView::section {
        background-color: rgba(0, 0, 0, 0.3);
        padding: 15px;
        font-weight: 700;
        text-transform: uppercase;
        font-size: 9pt;
        letter-spacing: 1px;
    }
    
    /* Success/Buy actions */
    QPushButton[text*="BUY"], QPushButton[text*="Submit"] {
        background-color: #00c853;
    }
    
    /* Cancel/Danger actions */
    QPushButton[text*="Cancel"], QPushButton[text*="Delete"] {
        background-color: #d32f2f;
    }
    """
    
    current_stylesheet = app.styleSheet()
    app.setStyleSheet(current_stylesheet + custom_qss)
```

## Testing Your Changes

1. Edit `apply_custom_styles()` in `main.py`
2. Save the file
3. Restart the app: `python main.py`
4. See your changes instantly!

## Resources

- [Qt Style Sheets Reference](https://doc.qt.io/qt-6/stylesheet-reference.html)
- [Qt Style Sheets Examples](https://doc.qt.io/qt-6/stylesheet-examples.html)
- [CSS for reference](https://www.w3schools.com/css/) - QSS is similar to CSS

## Tips

- 💡 Start small - change one thing at a time
- 🎨 Use browser dev tools to test colors first
- 📏 Keep spacing consistent (multiples of 4 or 8)
- 🔍 Use `!important` to override stubborn styles (use sparingly)
- 🧪 Test both light and dark themes

