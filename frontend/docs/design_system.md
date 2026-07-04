# ComplianceOS Design System

## Brand Essence

Minimalist, premium, high-trust enterprise compliance platform. Dark-first with subtle depth. Inspired by Linear, Stripe, Arc, and Apple Vision Pro.

## Color Tokens

### Neutrals (Base)
```
--bg-base:       #0a0d14    (deepest background)
--bg-surface:    #11141c    (card/panel surfaces)
--bg-elevated:   #181c28    (hovered/floating surfaces)
--bg-overlay:    rgba(16, 20, 30, 0.85)  (modal overlays)
--border-subtle: rgba(255,255,255,0.06)
--border:        rgba(255,255,255,0.08)
--border-hover:  rgba(255,255,255,0.12)
```

### Text
```
--text-primary:   #f0f2f5
--text-secondary: #8b92a0
--text-tertiary:  #565d6d
--text-inverse:   #0a0d14
```

### Accent
```
--accent-blue:    #4b8bff     (primary actions, links)
--accent-green:   #22c55e     (success, positive)
--accent-amber:   #f59e0b     (warning, attention)
--accent-red:     #ef4444     (danger, errors)
--accent-purple:  #8b5cf6     (AI/insights)
```

### Severity (Semantic)
```
--severity-low:     rgba(34,197,94,0.12)    bg + #22c55e text
--severity-medium:  rgba(245,158,11,0.12)   bg + #f59e0b text
--severity-high:    rgba(239,68,68,0.12)    bg + #ef4444 text
--severity-critical: rgba(239,68,68,0.18)   bg + #ef4444 text
```

## Typography

```
--font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif
--font-mono: 'JetBrains Mono', 'SF Mono', 'Fira Code', monospace
```

### Scale (rem)
```
--text-xs:   0.69rem   (11px)  — labels, metadata
--text-sm:   0.81rem   (13px)  — body small
--text-base: 0.94rem   (15px)  — body
--text-lg:   1.125rem  (18px)  — subheadings
--text-xl:   1.35rem   (22px)  — section titles
--text-2xl:  1.625rem  (26px)  — page titles
--text-3xl:  2rem      (32px)  — hero numbers
```

### Weights
```
--weight-normal: 400
--weight-medium: 500
--weight-semibold: 600
--weight-bold: 700
```

### Leading
```
--leading-tight:   1.15
--leading-normal:  1.5
--leading-relaxed: 1.65
```

## Spacing (8px grid)

```
--space-1:  0.25rem  (4px)
--space-2:  0.5rem   (8px)
--space-3:  0.75rem  (12px)
--space-4:  1rem     (16px)
--space-5:  1.25rem  (20px)
--space-6:  1.5rem   (24px)
--space-8:  2rem     (32px)
--space-10: 2.5rem   (40px)
--space-12: 3rem     (48px)
--space-16: 4rem     (64px)
```

## Shadows (Layered Depth)

```
--shadow-sm:     0 1px 2px rgba(0,0,0,0.3), 0 1px 3px rgba(0,0,0,0.15)
--shadow-md:     0 4px 12px rgba(0,0,0,0.25), 0 2px 4px rgba(0,0,0,0.2)
--shadow-lg:     0 8px 30px rgba(0,0,0,0.3), 0 4px 8px rgba(0,0,0,0.2)
--shadow-xl:     0 20px 60px rgba(0,0,0,0.35), 0 8px 16px rgba(0,0,0,0.25)
--shadow-glow-blue:   0 0 20px rgba(75,139,255,0.15)
--shadow-glow-green:  0 0 20px rgba(34,197,94,0.15)
--shadow-glow-amber:  0 0 20px rgba(245,158,11,0.12)
```

## Border Radius

```
--radius-sm:  4px
--radius-md:  8px
--radius-lg:  12px
--radius-xl:  16px
--radius-2xl: 20px
--radius-full: 9999px
```

## Surface Depth (CSS)

```css
.card-floating {
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-md);
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.card-floating:hover {
  transform: translateY(-2px);
  box-shadow: var(--shadow-lg);
}

.card-glass {
  background: rgba(24, 28, 40, 0.6);
  backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px);
  border: 1px solid var(--border-subtle);
}

.card-interactive {
  cursor: pointer;
  transition: all 0.2s ease;
}

.card-interactive:hover {
  background: var(--bg-elevated);
  border-color: var(--border-hover);
  transform: translateY(-1px);
}
```

## Layout

- 3-column layout: Sidebar (240px) | Main (flex) | Copilot (320px)
- Max content width: 1440px
- Sidebar: fixed, full height, no scrollbar
- Main: scrollable, padding 32px
- Copilot: fixed, full height, no scrollbar

## Responsive Breakpoints

```
--bp-sm:  640px   — mobile
--bp-md:  768px   — tablet
--bp-lg:  1024px  — small desktop
--bp-xl:  1280px  — desktop
--bp-2xl: 1536px  — wide desktop
```
