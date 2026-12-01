---
name: Cognitive Luminary
colors:
  surface: '#0f131d'
  surface-dim: '#0f131d'
  surface-bright: '#353944'
  surface-container-lowest: '#0a0e18'
  surface-container-low: '#171b26'
  surface-container: '#1c1f2a'
  surface-container-high: '#262a35'
  surface-container-highest: '#313540'
  on-surface: '#dfe2f1'
  on-surface-variant: '#bcc9cd'
  inverse-surface: '#dfe2f1'
  inverse-on-surface: '#2c303b'
  outline: '#869397'
  outline-variant: '#3d494c'
  surface-tint: '#4cd7f6'
  primary: '#4cd7f6'
  on-primary: '#003640'
  primary-container: '#06b6d4'
  on-primary-container: '#00424f'
  inverse-primary: '#00687a'
  secondary: '#c0c1ff'
  on-secondary: '#1000a9'
  secondary-container: '#3131c0'
  on-secondary-container: '#b0b2ff'
  tertiary: '#d0bcff'
  on-tertiary: '#3c0091'
  tertiary-container: '#b395ff'
  on-tertiary-container: '#4900ae'
  error: '#ffb4ab'
  on-error: '#690005'
  error-container: '#93000a'
  on-error-container: '#ffdad6'
  primary-fixed: '#acedff'
  primary-fixed-dim: '#4cd7f6'
  on-primary-fixed: '#001f26'
  on-primary-fixed-variant: '#004e5c'
  secondary-fixed: '#e1e0ff'
  secondary-fixed-dim: '#c0c1ff'
  on-secondary-fixed: '#07006c'
  on-secondary-fixed-variant: '#2f2ebe'
  tertiary-fixed: '#e9ddff'
  tertiary-fixed-dim: '#d0bcff'
  on-tertiary-fixed: '#23005c'
  on-tertiary-fixed-variant: '#5516be'
  background: '#0f131d'
  on-background: '#dfe2f1'
  surface-variant: '#313540'
typography:
  display:
    fontFamily: Geist
    fontSize: 48px
    fontWeight: '600'
    lineHeight: 56px
    letterSpacing: -0.03em
  display-mobile:
    fontFamily: Geist
    fontSize: 32px
    fontWeight: '600'
    lineHeight: 40px
    letterSpacing: -0.02em
  headline-lg:
    fontFamily: Geist
    fontSize: 32px
    fontWeight: '600'
    lineHeight: 40px
    letterSpacing: -0.02em
  headline-lg-mobile:
    fontFamily: Geist
    fontSize: 24px
    fontWeight: '600'
    lineHeight: 32px
    letterSpacing: -0.015em
  headline-md:
    fontFamily: Geist
    fontSize: 24px
    fontWeight: '500'
    lineHeight: 32px
    letterSpacing: -0.015em
  headline-sm:
    fontFamily: Geist
    fontSize: 18px
    fontWeight: '500'
    lineHeight: 26px
    letterSpacing: -0.01em
  body-lg:
    fontFamily: Geist
    fontSize: 16px
    fontWeight: '400'
    lineHeight: 24px
    letterSpacing: -0.005em
  body-md:
    fontFamily: Geist
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 20px
    letterSpacing: 0em
  body-sm:
    fontFamily: Geist
    fontSize: 12px
    fontWeight: '400'
    lineHeight: 16px
    letterSpacing: 0.005em
  label-md:
    fontFamily: JetBrains Mono
    fontSize: 12px
    fontWeight: '500'
    lineHeight: 16px
    letterSpacing: 0.02em
  label-sm:
    fontFamily: JetBrains Mono
    fontSize: 10px
    fontWeight: '500'
    lineHeight: 14px
    letterSpacing: 0.04em
rounded:
  sm: 0.125rem
  DEFAULT: 0.25rem
  md: 0.375rem
  lg: 0.5rem
  xl: 0.75rem
  full: 9999px
spacing:
  gutter: 1.5rem
  gutter-mobile: 1rem
  margin: 2rem
  margin-mobile: 1rem
  space-xs: 0.25rem
  space-sm: 0.5rem
  space-md: 1rem
  space-lg: 1.5rem
  space-xl: 2.5rem
---

## Brand & Style
The design system positions adaptive learning not as rote repetition, but as high-performance cognitive augmentation. Designed for lifelong technical learners, enterprise operators, and researchers, the interface exudes the quiet precision of deep-space telemetry instruments merged with the polished clarity of modern executive workspaces. 

Visual tone borrows from **Futuristic Minimal Glass**: deep, optical dark-mode backdrops ground high-density data visualizations, while razor-thin translucent surfaces layer spatial depth without visual noise. Restrained electric luminous accents guide cognitive flow, signalling adaptive state transitions, mastery milestones, and predictive pathways without overwhelming the learner's attention span.

## Colors
The color architecture relies on a nocturnal spectrum optimized for extended deep-work sessions with zero eye fatigue.

- **Base Surfaces**: The foundational canvas starts at `#0B0F19` (Midnight Navy), layered with `#111827` (Obsidian Charcoal) for modular panels and container backdrops. Sub-panels and modals utilize elevated obsidian tiers (`#1E293B` at variable opacities).
- **Core Accents**:
  - **Electric Cyan (`#06B6D4`)**: Key interactive focal points, dynamic AI suggestions, and neural path highlights.
  - **Indigo (`#6366F1`) & Vibrant Violet (`#8B5CF6`)**: Curated skill branches, macro telemetry clusters, and adaptive engine indicators.
- **Semantic State Mapping**:
  - **Emerald Green (`#10B981`)**: Topic mastery, verification badges, and positive skill retention vectors.
  - **Amber Warmth (`#F59E0B`)**: Active retention intervals, mid-progress tasks, and review alerts.
- **Dividers & Strokes**: Translucent white boundaries strictly maintained at `rgba(255, 255, 255, 0.08)` to form subtle, razor-sharp light-catching bevels on surfaces.

## Typography
The system balances modernist product legibility with calculated technical telemetry:

- **Primary Typeface (Geist)**: Delivers geometric neutrality, tight tracking, and optical precision at micro-densities, ensuring that complex instructional copy and analytics cards mirror modern developer environments.
- **Technical & Metric Accent (JetBrains Mono)**: Applied selectively to progression values, statistical readouts, code references, algorithmic confidence metrics, and timestamp tags to evoke computational authority.
- **Hierarchy Rules**: Primary labels and headlines favor tighter negative tracking (`-0.01em` to `-0.03em`) to retain visual density. Numerical values must always use tabular figures (`tnum`) to prevent jitter across real-time dynamic learning metrics.

## Layout & Spacing
A fluid 12-column layout structured for high-density contextual workspaces:

- **Desktop (1280px+)**: 12 columns with `1.5rem` (24px) gutters and a dynamic outer canvas margin bounded by an application shell with a persistent `256px` modular navigation rail.
- **Tablet (768px - 1279px)**: 8 columns with `1.5rem` gutters, responsive canvas collapsing secondary analytics sidebars into slide-over panels.
- **Mobile (< 768px)**: 4 columns with `1rem` gutters and `1rem` margins. Multicolumn data cards collapse sequentially along their semantic hierarchy.
- **Spatial Rhythm**: Component padding relies strictly on the `space-*` tokens. High-frequency UI (interactive buttons, metric chips, inline selectors) employs `space-xs` and `space-sm`. Analytics cards and modular lesson containers implement `space-lg` to prevent interface claustrophobia.

## Elevation & Depth
Depth is created through optical atmospheric luminosity rather than opaque drop shadows. Surfaces feel suspended over the midnight navy canvas.

- **Base Canvas**: Ground level (`#0B0F19`), completely matte and unreflective.
- **Level 1 (Cards & Work Panels)**: Background set to `rgba(17, 24, 39, 0.75)` with `16px` backdrop blur (`backdrop-filter: blur(16px)`), framed with a single hairline border stroke: `1px solid rgba(255, 255, 255, 0.08)`.
- **Level 2 (Popovers, Select Flyouts, Hovered Cards)**: Background elevated to `rgba(30, 41, 59, 0.85)` with `20px` backdrop blur, a top hairline border of `rgba(255, 255, 255, 0.15)`, lateral/bottom borders of `rgba(255, 255, 255, 0.08)`, and an ambient drop shadow: `0 12px 32px -4px rgba(0, 0, 0, 0.45)`.
- **Level 3 (Modal Overlays, Critical Diagnostic HUDs)**: Background elevated to `rgba(15, 23, 42, 0.95)`, surrounded by a diffuse atmospheric outer ring glow: `0 0 40px -8px rgba(99, 102, 241, 0.2)`.

## Shapes
A controlled, engineering-inspired geometric radius (`0.25rem` base, matching Level 1) defines the shape language:

- **Micro Controls**: Checkboxes, tag badges, small buttons, and table cells utilize the base radius (`0.25rem` / 4px).
- **Interactive Tiles & Inputs**: Medium buttons, text fields, and segmented tabs use `rounded-lg` (`0.5rem` / 8px).
- **Structural Containers**: Analytical metric cards, course tree panels, and modal windows scale up to `rounded-xl` (`0.75rem` / 12px).
- **Circular Indicators**: Exclusively reserved for user avatars, radial mastery rings, and status connectivity pings.

## Components

### Buttons
- **Primary Action**: Background solid Electric Cyan (`#06B6D4`), label in Dark Slate (`#082F49`, font-weight 500). Hover triggers an ambient cyan aura: `box-shadow: 0 0 16px rgba(6, 182, 212, 0.4)`.
- **Secondary Action**: Translucent dark fill `rgba(255, 255, 255, 0.05)`, border `1px solid rgba(255, 255, 255, 0.1)`. Text in crisp white (`#F9FAFB`). Hover shifts fill to `rgba(255, 255, 255, 0.09)`.
- **Ghost Action**: Unbordered, text colored `#94A3B8`. Hover states tint to Electric Cyan text with `rgba(6, 182, 212, 0.08)` background fill.

### Input Fields
- Dark slate fill `rgba(15, 23, 42, 0.6)` inset with `1px solid rgba(255, 255, 255, 0.08)`. Placeholder in muted slate (`#64748B`).
- On active focus: Border shifts immediately to `#06B6D4` paired with an inner box ring of `0 0 0 1px #06B6D4`.

### Cards & Dashboards Panels
- Surfaces use `rgba(17, 24, 39, 0.75)` backdrop-blurred glass with a strict `1px solid rgba(255, 255, 255, 0.08)` stroke.
- Hoverable workspace cards illuminate slightly via a subtle interior radial gradient originating from top-center, shifting boundary borders to `rgba(99, 102, 241, 0.3)`.

### Chips & Telemetry Tags
- Micro pill metrics displaying skill velocity and retention index utilize `label-sm` (`JetBrains Mono`).
- **Mastery Chip**: Emerald background tint `rgba(16, 185, 129, 0.12)`, emerald border `rgba(16, 185, 129, 0.25)`, text `#34D399`.
- **Active Review Chip**: Amber background tint `rgba(245, 158, 11, 0.12)`, amber border `rgba(245, 158, 11, 0.25)`, text `#FBBF24`.

### Checkboxes & Radio Elements
- Base square (`rounded: 4px`) with `1px solid rgba(255, 255, 255, 0.2)` over Obsidian fill.
- Selected state transitions to solid Indigo (`#6366F1`) with an ambient mini-glow (`0 0 8px rgba(99, 102, 241, 0.5)`), housing a crisp white check vector.

### Progress Nodes & Adaptive Learning Pathways
- Neural tree pathways use 2px connecting polyline paths tinted `#1E293B`. Completed paths animate sequentially in `#10B981`. Active target nodes utilize a pulsating Electric Cyan ring animation with multi-layered low-opacity borders.