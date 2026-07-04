# Motion Guidelines

## Philosophy

Motion is used for feedback and spatial understanding, not decoration. Every animation serves a purpose: orienting the user, confirming an action, or guiding attention.

## Principles

1. **Fast** — Durations stay under 300ms for UI feedback, under 500ms for page transitions
2. **Subtle** — No bouncing, elastic, or spring effects. Use ease-out for most cases
3. **Spatial** — Elements move as though they exist in physical space (lift, fade, slide)
4. **Respect reduced motion** — All animations check `prefers-reduced-motion`

## Timing Tokens

```css
--duration-instant: 0ms
--duration-fast:   100ms     (button press, micro-interactions)
--duration-normal: 200ms     (hover, card lift, panel slide)
--duration-slow:   300ms     (page transitions, panel open)
--duration-xslow:  500ms     (mount animations)
```

## Easing Tokens

```css
--ease-out:       cubic-bezier(0.16, 1, 0.3, 1)       — deceleration
--ease-in-out:    cubic-bezier(0.65, 0, 0.35, 1)      — standard
--ease-emphasized: cubic-bezier(0.2, 0, 0, 1)          — dramatic
```

## Animation Patterns

### Card Hover Lift
```css
.card {
  transform: translateY(0);
  transition: transform var(--duration-normal) var(--ease-out),
              box-shadow var(--duration-normal) var(--ease-out);
}
.card:hover {
  transform: translateY(-2px);
  box-shadow: var(--shadow-lg);
}
```

### Mount Animation (Elements appearing)
```css
@keyframes fadeInUp {
  from { opacity: 0; transform: translateY(12px); }
  to   { opacity: 1; transform: translateY(0); }
}
.element {
  animation: fadeInUp var(--duration-slow) var(--ease-out) both;
}
```

### Panel Slide (Sidebar/Copilot)
```css
@keyframes slideIn {
  from { transform: translateX(-100%); }
  to   { transform: translateX(0); }
}
```

### SVG Arc Draw (Compliance Score)
```css
@keyframes drawArc {
  from { stroke-dashoffset: 283; }
  to   { stroke-dashoffset: var(--target); }
}
.arc {
  animation: drawArc var(--duration-xslow) var(--ease-out) forwards;
}
```

### Progress Bar
```css
@keyframes progressPulse {
  0%   { transform: scaleX(0); transform-origin: left; }
  50%  { transform: scaleX(0.7); }
  100% { transform: scaleX(1); }
}
```

### Loading Skeleton
```css
@keyframes shimmer {
  0%   { background-position: -200% 0; }
  100% { background-position: 200% 0; }
}
.skeleton {
  background: linear-gradient(90deg, var(--bg-surface) 25%, var(--bg-elevated) 50%, var(--bg-surface) 75%);
  background-size: 200% 100%;
  animation: shimmer 1.5s ease-in-out infinite;
}
```

## Reduced Motion

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
  }
}
```

## Transition Map

| Interaction | Element | Duration | Easing |
|------------|---------|----------|--------|
| Card hover | Card | 200ms | ease-out |
| Button hover | Button | 150ms | ease-out |
| Sidebar item active | Nav item | 200ms | ease-out |
| Modal open | Overlay + Panel | 300ms | ease-out |
| Tab switch | Content | 200ms | ease-in-out |
| Upload progress | Progress bar | 300ms | ease-out |
| Score mount | SVG arc | 500ms | ease-out |
| Skeleton pulse | Skeleton | 1.5s | ease-in-out |
