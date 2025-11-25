# PyQt6 Components Guide

## React vs PyQt6: Component Patterns

Your question about componentization is spot-on! Here's how PyQt6 maps to React concepts:

### React Component:
```jsx
const TabTitle = ({ children }) => (
  <h2 style={{ paddingBottom: '24px', fontWeight: 600 }}>
    {children}
  </h2>
);

// Usage
<TabTitle>Submit Orders</TabTitle>
```

### PyQt6 Component (Class):
```python
class TabTitle(QLabel):
    """Reusable tab title with consistent styling."""
    
    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setStyleSheet("""
            QLabel {
                font-size: 18pt;
                font-weight: 600;
                padding-bottom: 24px;
            }
        """)

# Usage
title = TabTitle("Submit Orders from Excel")
layout.addWidget(title)
```

## Available Components

All components are in `src/gui_pyqt/components.py`:

### 1. **TabTitle** - Main tab header
```python
from src.gui_pyqt.components import TabTitle

title = TabTitle("Submit Orders from Excel")
layout.addWidget(title)
```

**Styling:**
- Font: 18pt, weight 600
- Bottom padding: 24px
- White color

### 2. **ChipButton** - Material UI chip-style button
```python
from src.gui_pyqt.components import ChipButton

# Create a chip button with custom color and icon
buy_btn = ChipButton(
    text="Load BUY Orders",
    icon="fa5s.dollar-sign",    # QtAwesome icon (or mdi.currency-usd)
    color="#4CAF50",            # Material Green
    icon_size=18                # Optional: custom icon size in pixels (default: 16)
)
buy_btn.clicked.connect(lambda: do_something())

# Common Material colors:
# Green (Success): #4CAF50
# Red (Error): #F44336
# Blue (Info): #2196F3
# Orange (Warning): #FF9800
# Purple (Primary): #9C27B0

# Without icon
simple_chip = ChipButton(text="Simple Chip", color="#2196F3")

# With larger icon
large_icon_chip = ChipButton(
    text="Big Icon",
    icon="mdi.check-circle",
    color="#4CAF50",
    icon_size=24  # Larger icon
)

# Disabled state
chip.setEnabled(False)  # Automatically styled as gray
```

**Styling:**
- Translucent background (15% opacity of color)
- Rounded corners (16px border-radius)
- Subtle border matching the color (30% opacity)
- Compact padding: 6px 16px
- Font: 11pt, weight 500
- Hover state: 25% opacity background
- Pressed state: 35% opacity background
- Disabled state: Gray with low opacity

**Use Cases:**
- Action triggers (Load, Save, Refresh)
- Filter chips
- Tag-like buttons
- Compact action buttons that don't need heavy emphasis

### 3. **OutlinedButton** - Material Design outlined button
```python
from src.gui_pyqt.components import OutlinedButton

# Create an outlined button for secondary actions
cancel_btn = OutlinedButton(
    text="Cancel All",
    icon="mdi6.close-circle",   # QtAwesome icon
    color="#F44336",            # Material Red
    icon_size=24                # Icon size in pixels (default: 24)
)
cancel_btn.clicked.connect(lambda: cancel_action())

# Cancel & Replace (note: && to show single &)
replace_btn = OutlinedButton(
    text="Cancel && Replace",
    icon="mdi6.swap-horizontal",
    color="#FF9800"  # Material Orange
)

# Common Material colors:
# Red (Danger): #F44336
# Orange (Warning): #FF9800
# Blue (Info): #2196F3
# Teal (Accent): #14b8a6

# Without icon
simple_outlined = OutlinedButton(text="Delete", color="#F44336")

# Disabled state
button.setEnabled(False)  # Automatically styled as gray
```

**Styling:**
- Outlined border (1px solid, 30% opacity of color)
- Translucent background (15% opacity of color)
- Colored text matching the theme
- Border radius: 6px
- Padding: 8px 16px
- Font: weight 500
- Hover state: 25% opacity background, darker border
- Pressed state: 35% opacity background
- Disabled state: Gray with low opacity

**Use Cases:**
- Secondary actions (Cancel, Delete, Remove)
- Destructive actions (Cancel All)
- Warning actions (Cancel & Replace)
- Actions that need less visual weight than primary buttons

### 4. **SectionTitle** - Subsection headers
```python
from src.gui_pyqt.components import SectionTitle

section = SectionTitle("Active Orders")
layout.addWidget(section)
```

**Styling:**
- Font: 14pt, weight 600
- Bottom padding: 16px

### 5. **StatusLabel** - Colored status messages
```python
from src.gui_pyqt.components import StatusLabel

# Create with initial status
status = StatusLabel("✓ Orders loaded", status_type="success")

# Update later
status.set_status("❌ Failed to load", status_type="error")

# Types: "success", "error", "warning", "info"
```

**Colors:**
- Success: Green
- Error: Red
- Warning: Yellow
- Info: Blue

### 6. **InfoLabel** - Small help text
```python
from src.gui_pyqt.components import InfoLabel

info = InfoLabel("Select orders to submit from the table below")
layout.addWidget(info)
```

**Styling:**
- Font: 9pt
- Dimmed color (70% opacity)
- Small padding

### 7. **Card** - Container with border/background
```python
from src.gui_pyqt.components import Card

card = Card(padding=16)
card.addWidget(my_content_widget)
card.addWidget(another_widget)
layout.addWidget(card)
```

**Styling:**
- Background: Subtle semi-transparent
- Border: Rounded corners (8px)
- Padding: Configurable

### 8. **StyledCheckboxItem** - Theme-independent checkbox for tables
```python
from src.gui_pyqt.components import StyledCheckboxItem

# Create a checkbox for a table cell (default size: 24px)
checkbox = StyledCheckboxItem()
table.setItem(row, col, checkbox)

# Create with custom icon size
checkbox = StyledCheckboxItem(icon_size=28)
table.setItem(row, 0, checkbox)

# Check the state
if checkbox.checkState() == Qt.CheckState.Checked:
    # Do something with checked items
    process_order(row)

# Set check state
checkbox.setCheckState(Qt.CheckState.Checked)
checkbox.setCheckState(Qt.CheckState.Unchecked)

# Toggle programmatically
checkbox.toggle()

# Don't forget to set the table's icon size to match!
table.setIconSize(QSize(28, 28))
```

**Visual Appearance:**
- **Unchecked**: Gray square outline (empty, no fill, no icon) using `mdi6.checkbox-blank-outline`
- **Checked**: Green square with white checkmark using `mdi6.checkbox-marked` (rounded corners, Material Design style)
- Color: #28a745 (green) when checked, #6c757d (gray) when unchecked
- Consistent across all Windows themes (doesn't inherit system checkbox styling)

**Why Use This?**
Unlike native Qt checkboxes that inherit system theme (which may have poor visibility or hide checkmarks), this provides explicit Material Design styling with guaranteed visibility.

**Important Notes:**
- Must set `table.setIconSize(QSize(width, height))` on the QTableWidget for icons to display at correct size
- Not selectable (prevents red border when clicked)
- Uses Material Design Icons (mdi6) for consistency with the rest of the app
- Click handling must be implemented separately (see example below)

**Full Example with Click Handling:**
```python
from PyQt6.QtWidgets import QTableWidget
from PyQt6.QtCore import QSize
from src.gui_pyqt.components import StyledCheckboxItem

# Create table
table = QTableWidget()
table.setIconSize(QSize(28, 28))  # Set icon size for checkboxes

# Connect click handler for toggling
table.cellClicked.connect(self._handle_cell_click)

# Populate checkboxes
for row in range(table.rowCount()):
    checkbox = StyledCheckboxItem(icon_size=28)
    table.setItem(row, 0, checkbox)

# Click handler
def _handle_cell_click(self, row, col):
    """Toggle checkbox when clicked."""
    if col == 0:  # Checkbox column
        checkbox_item = self.table.item(row, col)
        if isinstance(checkbox_item, StyledCheckboxItem):
            checkbox_item.toggle()
```

**Use Cases:**
- Include/exclude checkboxes in order submission tables
- Multi-select lists where visibility is critical
- Any table where native checkboxes look poor on user's Windows theme
- Tables that need consistent checkbox appearance across different machines

## Usage Patterns

### Pattern 1: Custom Widget Class (Recommended for complex components)

**When to use:**
- Need to add methods/behavior
- Want to subclass for variants
- Component has state

```python
class TabTitle(QLabel):
    """Custom widget class."""
    
    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setStyleSheet("...")
    
    def set_warning(self):
        """Add custom methods."""
        self.setStyleSheet("color: yellow;")
```

### Pattern 2: Factory Function (Simpler)

**When to use:**
- Simple components
- No inheritance needed
- Just need consistent styling

```python
def create_tab_title(text: str) -> QLabel:
    """Factory function."""
    label = QLabel(text)
    label.setStyleSheet("...")
    return label

# Usage
title = create_tab_title("My Tab")
```

### Pattern 3: QSS with Object Names (Global styling)

**When to use:**
- Style ALL instances the same
- Want centralized theming
- No per-component logic

```python
# In main.py apply_custom_styles()
QLabel[objectName="tabTitle"] {
    font-size: 18pt;
    padding-bottom: 24px;
}

# In your tab
title = QLabel("My Title")
title.setObjectName("tabTitle")  # Gets the global style
```

## Real-World Example

### Before (Repetitive):

```python
# orders_tab.py
header = QLabel("<h2>Submit Orders</h2>")
header.setStyleSheet("font-size: 18pt; font-weight: 600; padding-bottom: 24px;")

# active_orders_tab.py
header = QLabel("<h2>Active Orders</h2>")
header.setStyleSheet("font-size: 18pt; font-weight: 600; padding-bottom: 24px;")

# history_tab.py
header = QLabel("<h2>Order History</h2>")
header.setStyleSheet("font-size: 18pt; font-weight: 600; padding-bottom: 24px;")
```

### After (DRY):

```python
from src.gui_pyqt.components import TabTitle

# orders_tab.py
header = TabTitle("Submit Orders from Excel")

# active_orders_tab.py
header = TabTitle("Active Orders")

# history_tab.py
header = TabTitle("Order History")
```

✅ **Benefits:**
- Change padding once, affects all tabs
- Consistent styling guaranteed
- Less code duplication
- Easy to maintain

## Updating Styles

### Option A: Change Component Class
```python
# In src/gui_pyqt/components.py
class TabTitle(QLabel):
    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setStyleSheet("""
            QLabel {
                padding-bottom: 32px;  /* Changed from 24px */
            }
        """)
```

All tabs update automatically! 🎉

### Option B: Use Props (like React)
```python
class TabTitle(QLabel):
    def __init__(self, text: str, padding_bottom: int = 24, parent=None):
        super().__init__(text, parent)
        self.setStyleSheet(f"""
            QLabel {{
                padding-bottom: {padding_bottom}px;
            }}
        """)

# Usage
title = TabTitle("My Title", padding_bottom=32)  # Custom padding
```

## Component Composition

Like React, you can compose components:

```python
class OrderCard(Card):
    """Specialized card for displaying orders."""
    
    def __init__(self, order, parent=None):
        super().__init__(padding=16, parent=parent)
        
        # Add title
        title = SectionTitle(f"Order #{order.id}")
        self.addWidget(title)
        
        # Add status
        status = StatusLabel(order.status, status_type="success")
        self.addWidget(status)
        
        # Add details
        details = InfoLabel(f"Submitted: {order.timestamp}")
        self.addWidget(details)

# Usage - just one line!
card = OrderCard(my_order)
layout.addWidget(card)
```

## Pro Tips

### 1. **Extract Common Patterns**
If you use the same widget setup 3+ times, make it a component!

### 2. **Use Object Names for QSS**
```python
self.setObjectName("myComponent")
```
Allows targeting in global styles without inline CSS.

### 3. **Group Related Components**
```python
# components.py
class TabTitle(QLabel): pass
class SectionTitle(QLabel): pass
class InfoLabel(QLabel): pass

# Or create submodules
# components/
#   __init__.py
#   labels.py
#   buttons.py
#   cards.py
```

### 4. **Document Your Components**
Like we did - include usage examples in docstrings!

### 5. **Create a Component Library**
Build up your `components.py` over time as you find patterns.

## Comparison to Other Patterns

### ❌ Inline Styling (Bad - Not DRY)
```python
label = QLabel("Title")
label.setStyleSheet("font-size: 18pt; padding-bottom: 24px;")  # Repeated everywhere
```

### ⚠️ Global QSS Only (Limited)
```python
# In main.py
QLabel { font-size: 18pt; }  # Affects ALL labels, too broad
```

### ✅ Component Pattern (Best)
```python
from src.gui_pyqt.components import TabTitle
title = TabTitle("My Title")  # Reusable, maintainable, DRY
```

## Summary

**PyQt6 ≈ React Component Patterns:**

| React | PyQt6 |
|-------|-------|
| `const MyComponent = () => <div>...</div>` | `class MyComponent(QWidget)` |
| `<MyComponent />` | `widget = MyComponent()` |
| Props: `<Component title="Hi" />` | Constructor args: `MyComponent("Hi")` |
| `children` | `layout.addWidget(child)` |
| CSS modules | `.setStyleSheet()` or object names |
| Styled-components | Custom widget classes |

**The PyQt6 component pattern follows the same DRY principles as React - just with classes instead of functions!** 🎯

