# Spacing Guide

Your app now has a comprehensive spacing system! 🎨

## Philosophy

Like Material Design or Bootstrap, we use an **8px grid system** with semantic size names for consistent spacing throughout the app.

## Size Scale

| Name   | Pixels | Use Case                              |
|--------|--------|---------------------------------------|
| `xs`   | 4px    | Tight spacing, icons                  |
| `sm`   | 8px    | Button groups, related items          |
| `md`   | 16px   | Default spacing, form fields          |
| `lg`   | 24px   | Section breaks, major groups          |
| `xl`   | 32px   | Page sections, major separations      |
| `xxl`  | 48px   | Hero sections, page-level spacing     |

## Quick Start

```python
from src.gui_pyqt.spacing import (
    add_vertical_spacer,
    add_horizontal_spacer,
    add_stretch,
    Section,
    HSpacer,
    configure_layout
)
```

## Usage Examples

### 1. Add Spacing in Layouts

```python
layout = QVBoxLayout()

# Title
layout.addWidget(title_label)

# Space after title (like H1 margin-bottom)
add_vertical_spacer(layout, "lg")  # 24px

# Buttons
layout.addWidget(button_row)

# Space before table
add_vertical_spacer(layout, "lg")  # 24px

# Table
layout.addWidget(table)
```

### 2. Button Row with Spacing

```python
button_layout = QHBoxLayout()

button_layout.addWidget(load_buy_btn)
add_horizontal_spacer(button_layout, "sm")  # 8px between buttons

button_layout.addWidget(load_sell_btn)
add_horizontal_spacer(button_layout, "sm")

button_layout.addWidget(refresh_btn)

add_stretch(button_layout)  # Push submit to the right

button_layout.addWidget(submit_btn)
```

### 3. Use Section Container

```python
# Create a section with padding (like a card)
section = Section(padding="lg", spacing="md")

# Add widgets - they'll have consistent spacing
section.addWidget(title_label)
section.addWidget(order_type_combo)
section.addWidget(button_layout)
section.addWidget(table)

# Add to parent
main_layout.addWidget(section)
```

### 4. Widget-Based Spacers

```python
from src.gui_pyqt.spacing import HSpacer, VSpacer

# Horizontal spacer (like <hr> but invisible)
layout.addWidget(title)
layout.addWidget(HSpacer("lg"))  # 24px tall spacer
layout.addWidget(content)

# In horizontal layouts
h_layout.addWidget(left_content)
h_layout.addWidget(VSpacer("md"))  # 16px wide spacer
h_layout.addWidget(right_content)
```

### 5. Configure Layout Helper

```python
# Quick setup for consistent layouts
layout = QVBoxLayout()
configure_layout(layout, spacing="lg", margins="md")

# Equivalent to:
layout.setSpacing(24)
layout.setContentsMargins(16, 16, 16, 16)
```

### 6. Custom Pixel Values

```python
# You can also use exact pixels
add_vertical_spacer(layout, 20)  # 20px
section = Section(padding=(10, 15, 10, 15))  # left, top, right, bottom
```

## Design System Constants

Use these pre-defined constants for common patterns:

```python
from src.gui_pyqt.spacing import (
    BUTTON_ROW_SPACING,    # 8px - space between buttons
    SECTION_SPACING,       # 24px - space between sections
    FORM_FIELD_SPACING,    # 16px - space between form fields
    CARD_PADDING,          # 24px - padding inside cards
)

# Example
button_layout.setSpacing(BUTTON_ROW_SPACING)
```

## Real-World Example: Orders Tab

Before:
```python
def init_ui(self):
    layout = QVBoxLayout()
    layout.addWidget(self.title)
    layout.addWidget(self.buttons)
    layout.addWidget(self.table)
```

After:
```python
from src.gui_pyqt.spacing import add_vertical_spacer, Section

def init_ui(self):
    section = Section(padding="lg", spacing="md")
    
    # Title with breathing room
    section.addWidget(self.title)
    add_vertical_spacer(section.layout, "lg")
    
    # Button row
    section.addWidget(self.buttons)
    add_vertical_spacer(section.layout, "lg")
    
    # Table
    section.addWidget(self.table)
    
    main_layout = QVBoxLayout()
    main_layout.setContentsMargins(0, 0, 0, 0)
    main_layout.addWidget(section)
    self.setLayout(main_layout)
```

## Tips

### ✅ Do's
- Use semantic names (`"md"`, `"lg"`) for consistency
- Use the same spacing for similar elements
- Start with `"md"` (16px) as default
- Use `"lg"` (24px) between major sections
- Use `"sm"` (8px) for button groups

### ❌ Don'ts
- Avoid random pixel values (use the scale)
- Don't mix different spacing for similar elements
- Don't go smaller than `"xs"` (4px) - looks cramped
- Don't use `"xxl"` (48px) everywhere - too spacious

## Spacing Patterns

### Form Fields
```python
form = Section(padding="lg", spacing=FORM_FIELD_SPACING)
form.addWidget(name_label)
form.addWidget(name_input)
form.addWidget(email_label)
form.addWidget(email_input)
```

### Button Groups
```python
buttons = QHBoxLayout()
buttons.setSpacing(BUTTON_ROW_SPACING)
buttons.addWidget(cancel_btn)
buttons.addWidget(save_btn)
buttons.addWidget(submit_btn)
```

### Page Layout
```python
page = QVBoxLayout()
configure_layout(page, spacing="lg", margins="xl")

page.addWidget(header)
page.addWidget(content_section_1)
page.addWidget(content_section_2)
page.addWidget(footer)
```

## Combining with QSS

You can also set margins in stylesheets:

```python
# In apply_custom_styles()
QPushButton {
    margin: 0px 4px;  /* 0px top/bottom, 4px left/right */
}

QLabel[objectName="sectionTitle"] {
    margin-bottom: 24px;  /* Like H1 */
}
```

But layout-based spacing is more flexible and easier to adjust!

## Visual Reference

```
┌─────────────────────────────────────┐
│  Section (padding="lg", 24px)       │
│  ┌───────────────────────────────┐  │
│  │ Title                         │  │
│  │                               │  │
│  │ ↕ spacing="lg" (24px)        │  │
│  │                               │  │
│  │ ┌───┐ ↔ 8px ┌───┐ ↔ 8px ┌───┐│  │
│  │ │Btn│       │Btn│       │Btn││  │
│  │ └───┘       └───┘       └───┘│  │
│  │                               │  │
│  │ ↕ spacing="lg" (24px)        │  │
│  │                               │  │
│  │ ┌─────────────────────────┐  │  │
│  │ │      Table              │  │  │
│  │ └─────────────────────────┘  │  │
│  └───────────────────────────────┘  │
└─────────────────────────────────────┘
```

## Summary

With this spacing system, you get:
- ✅ **Consistent** spacing throughout the app
- ✅ **Semantic** naming (easy to understand)
- ✅ **Flexible** - use names or pixels
- ✅ **Reusable** - change values in one place
- ✅ **Professional** - follows design best practices

Start using these utilities in your layouts for a cleaner, more maintainable UI! 🎯

