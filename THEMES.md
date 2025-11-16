# Material Design Themes

The application now uses `qt-material` for beautiful Material Design styling! 🎨

## Changing Themes

Edit line 43 in `main.py`:

```python
apply_stylesheet(app, theme='dark_teal.xml')
```

## Available Themes

### 🌙 Dark Themes
- `dark_teal.xml` - **Current** - Teal accent on dark background
- `dark_blue.xml` - Blue accent on dark background
- `dark_cyan.xml` - Cyan accent on dark background
- `dark_purple.xml` - Purple accent on dark background
- `dark_pink.xml` - Pink accent on dark background
- `dark_amber.xml` - Amber/orange accent on dark background
- `dark_lightgreen.xml` - Light green accent on dark background
- `dark_red.xml` - Red accent on dark background
- `dark_yellow.xml` - Yellow accent on dark background

### ☀️ Light Themes
- `light_blue.xml` - Blue accent on light background
- `light_cyan.xml` - Cyan accent on light background
- `light_purple.xml` - Purple accent on light background
- `light_pink.xml` - Pink accent on light background
- `light_amber.xml` - Amber accent on light background
- `light_lightgreen.xml` - Light green accent on light background
- `light_red.xml` - Red accent on light background
- `light_yellow.xml` - Yellow accent on light background
- `light_teal.xml` - Teal accent on light background

## Features You Get

✨ **Material Ripple Effects** - Buttons respond with smooth ripple animations
🎨 **Elevation Shadows** - Proper depth and hierarchy
🔘 **Material Components** - Buttons, inputs, and controls styled like modern apps
📐 **Consistent Spacing** - Professional layout and typography
🌈 **Color System** - Primary, accent, and background colors follow Material Design

## Customization

For more control, you can also pass custom colors:

```python
apply_stylesheet(app, theme='dark_teal.xml', extra={
    'danger': '#dc3545',
    'warning': '#ffc107',
    'success': '#17a2b8',
})
```

## Try Different Themes

Just change the theme name, save, and restart the app to see the difference!

**Popular combos:**
- Trading/Finance apps: `dark_teal.xml` or `dark_blue.xml`
- Modern/Sleek: `dark_purple.xml` or `dark_cyan.xml`
- High visibility: `light_blue.xml` or `light_cyan.xml`

