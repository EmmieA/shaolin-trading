# Font Awesome Icons Guide (QtAwesome)

Your app now uses **QtAwesome** - the professional standard for icons in PyQt apps! 🎨

## Install

```bash
pip install QtAwesome
```

Already added to `requirements.txt`! ✅

## Basic Usage

```python
import qtawesome as qta

# Simple icon
icon = qta.icon('fa5s.home')

# Icon with color
icon = qta.icon('fa5s.heart', color='red')

# Icon with size
icon = qta.icon('fa5s.star', color='gold', scale_factor=1.5)

# Use in button
button = QPushButton(qta.icon('fa5s.save', color='blue'), " Save")
```

## Icon Families

### Font Awesome 5 Solid (`fa5s.`)
Most common, filled icons:
- `fa5s.home`
- `fa5s.user`
- `fa5s.check`
- `fa5s.times`

### Font Awesome 5 Regular (`fa5.`)
Outline style:
- `fa5.heart`
- `fa5.star`
- `fa5.circle`

### Font Awesome 5 Brands (`fa5b.`)
Brand logos:
- `fa5b.github`
- `fa5b.twitter`
- `fa5b.python`

### Material Design Icons (`mdi.` or `mdi6.`)
Google's Material Design:
- `mdi.home`
- `mdi.account`
- `mdi.settings`

## Popular Trading App Icons

```python
# Buy/Sell
qta.icon('fa5s.arrow-circle-up', color='green')      # Buy
qta.icon('fa5s.arrow-circle-down', color='red')      # Sell
qta.icon('fa5s.exchange-alt', color='blue')          # Trade

# Orders
qta.icon('fa5s.list')                                # Order list
qta.icon('fa5s.check-circle', color='lightgreen')    # Submit
qta.icon('fa5s.times-circle', color='red')           # Cancel
qta.icon('fa5s.edit')                                # Edit order

# Actions
qta.icon('fa5s.sync')                                # Refresh
qta.icon('fa5s.download')                            # Load
qta.icon('fa5s.upload')                              # Submit
qta.icon('fa5s.trash')                               # Delete

# Status
qta.icon('fa5s.spinner', color='yellow')             # Loading
qta.icon('fa5s.exclamation-triangle', color='orange') # Warning
qta.icon('fa5s.check', color='green')                # Success
qta.icon('fa5s.times', color='red')                  # Error

# Financial
qta.icon('fa5s.dollar-sign', color='green')          # Money
qta.icon('fa5s.chart-line', color='blue')            # Chart
qta.icon('fa5s.calculator')                          # Calculate
qta.icon('fa5s.wallet')                              # Account

// Data
qta.icon('fa5s.table')                               # Table
qta.icon('fa5s.file-excel', color='green')           # Excel
qta.icon('fa5s.database')                            # Database
qta.icon('fa5s.chart-bar')                           # Stats

# Navigation
qta.icon('fa5s.home')                                # Home
qta.icon('fa5s.cog')                                 # Settings
qta.icon('fa5s.history')                             # History
qta.icon('fa5s.info-circle')                         // Info
```

## Advanced Options

### Colors
```python
# Named colors
qta.icon('fa5s.heart', color='red')
qta.icon('fa5s.star', color='gold')

# Hex colors
qta.icon('fa5s.circle', color='#FF5733')

# RGB colors
qta.icon('fa5s.square', color='rgb(100, 200, 50)')
```

### Size
```python
# Scale factor (1.0 = normal)
qta.icon('fa5s.home', scale_factor=1.5)  # 50% bigger
qta.icon('fa5s.home', scale_factor=2.0)  # 2x bigger
qta.icon('fa5s.home', scale_factor=0.8)  // Smaller
```

### Multiple Icons (Stacked)
```python
# Stack icons on top of each other
icon = qta.icon('fa5s.circle', 
                'fa5s.check',
                options=[
                    {'color': 'blue', 'scale_factor': 1.5},
                    {'color': 'white', 'scale_factor': 0.8}
                ])
```

### Spinning Icons (Animated)
```python
# For loading indicators
spinner = qta.icon('fa5s.spinner', color='white',
                   animation=qta.Spin(self.button))
button.setIcon(spinner)
```

### Disabled State
```python
# Icon changes when button is disabled
icon = qta.icon('fa5s.save',
                active='fa5s.save',
                disabled='fa5s.ban',
                color='blue',
                color_disabled='gray')
```

## Real-World Examples

### Button with Icon
```python
import qtawesome as qta

save_btn = QPushButton(qta.icon('fa5s.save', color='blue'), " Save")
delete_btn = QPushButton(qta.icon('fa5s.trash', color='red'), " Delete")
```

### Label with Icon
```python
# Set icon on QLabel
label = QLabel("Status: Active")
label.setPixmap(qta.icon('fa5s.check-circle', color='green').pixmap(16, 16))
```

### Menu Item with Icon
```python
menu = QMenu()
action = menu.addAction(qta.icon('fa5s.file'), "Open File")
```

### Tab Icons
```python
tabs = QTabWidget()
tabs.addTab(orders_widget, qta.icon('fa5s.list'), "Orders")
tabs.addTab(history_widget, qta.icon('fa5s.history'), "History")
tabs.addTab(settings_widget, qta.icon('fa5s.cog'), "Settings")
```

## Finding Icons

### Online Browser
Browse all icons at: https://fontawesome.com/icons

### Search Pattern
1. Go to Font Awesome website
2. Find icon (e.g., "arrow up")
3. Copy name: `arrow-up`
4. Use in code: `qta.icon('fa5s.arrow-up')`

### List All Available Icons
```python
import qtawesome as qta

# Print all icon names
for name in qta.icon_names['fa5s']:
    print(name)
```

## Current Usage in App

### Orders Tab Buttons:
```python
# Load BUY: Green up arrow
qta.icon('fa5s.arrow-circle-up', color='green')

# Load SELL: Red down arrow
qta.icon('fa5s.arrow-circle-down', color='red')

# Refresh: Blue sync icon
qta.icon('fa5s.sync', color='white')

# Submit: Green check circle
qta.icon('fa5s.check-circle', color='lightgreen')
```

## Professional Icon Recommendations

### ✅ Do's:
- Use solid icons (`fa5s.`) for most UI elements
- Match icon color to button purpose (green=positive, red=negative)
- Keep icon sizes consistent (default scale_factor is usually good)
- Use semantic icons (trash for delete, check for confirm)

### ❌ Don'ts:
- Don't mix icon styles (solid + regular + brands) too much
- Don't use too many colors (2-3 semantic colors max)
- Don't make icons too large (scale_factor > 2.0)
- Don't use complex stacked icons everywhere (performance)

## Themed Icons

Icons automatically inherit theme colors if you don't specify:

```python
# Uses theme color
icon = qta.icon('fa5s.home')

# Override theme
icon = qta.icon('fa5s.home', color='red')
```

## Icon Performance

QtAwesome is fast, but for best performance:
- ✅ Reuse icon objects when possible
- ✅ Cache frequently used icons
- ❌ Don't create thousands of unique icons

```python
# Cache common icons
class Icons:
    SAVE = qta.icon('fa5s.save', color='blue')
    DELETE = qta.icon('fa5s.trash', color='red')
    REFRESH = qta.icon('fa5s.sync')

# Reuse
button = QPushButton(Icons.SAVE, " Save")
```

## Summary

**QtAwesome gives you:**
- ✅ 10,000+ professional icons
- ✅ Scalable vector icons (look perfect at any size)
- ✅ Easy customization (color, size, animation)
- ✅ Used by professional PyQt apps worldwide
- ✅ Actively maintained
- ✅ Much better than emoji or old Windows icons!

**Quick start:**
```python
import qtawesome as qta
button = QPushButton(qta.icon('fa5s.heart', color='red'), " Like")
```

Browse icons: https://fontawesome.com/icons 🎨

