# Design System — "The Architectural Ledger"

## Philosophy

The design rejects cluttered fintech aesthetics in favor of structural integrity, intentional negative space, and tonal depth. Financial data should feel like an architectural blueprint — precise, spacious, and confident.

## Creative North Star

**Asymmetric Information Density** — balance heavy data visualizations against expansive white space. A wide 8-column chart next to a narrow 4-column sidebar creates a rhythmic "breathing" effect that guides the eye without cognitive overload.

## Core Rules

### No-Line Rule

**Do not use 1px borders to section the UI.** Separation is achieved through background shifts:

| Token | Hex | Usage |
|---|---|---|
| `surface` | #f8f9ff | Page foundation |
| `surface-container-low` | #eff4ff | Sidebars, secondary zones, input backgrounds |
| `surface-container` | #e5eeff | Main content sections |
| `surface-container-lowest` | #ffffff | Cards and interactive modules |
| `surface-container-high` | #dce9ff | Hover states, accent backgrounds |
| `surface-dim` | #cbdbf5 | Disabled/inactive states |

If a boundary is truly needed, use a **Ghost Border**: `border-outline-variant/15`.

### No Pure Black

Always use `text-on-surface` (#0b1c30), never `text-black` or `#000000`.

### No Rounded Without XL

Cards always use `rounded-xl`. Never use `rounded` (0.25rem) on large surfaces.

## Color Tokens

| Token | Hex | Usage |
|---|---|---|
| `primary` | #0F172A | Primary buttons, active states |
| `on-primary` | #FFFFFF | Text on primary surfaces |
| `primary-container` | #131b2e | Hero cards, CTAs, dark sections |
| `surface` | #f8f9ff | Page background |
| `surface-container-lowest` | #ffffff | Cards, elevated content |
| `surface-container-low` | #eff4ff | Input backgrounds, sidebars |
| `surface-container-high` | #dce9ff | Hover states, accent backgrounds |
| `on-surface` | #0b1c30 | Primary text |
| `on-surface-variant` | #45464d | Secondary text, labels |
| `secondary` | #515f74 | Muted text |
| `outline-variant` | #c6c6cd | Ghost borders (use at /15 opacity) |
| `error` | #ba1a1a | Errors, negative amounts, monthly burn |
| `tertiary-fixed` | #6ffbbe | Progress bars, badges on dark backgrounds |
| `on-tertiary-fixed-variant` | #005236 | Income text on light backgrounds |

Tokens are defined in `src/app/globals.css` and used as Tailwind classes.

## Typography

Inter used as an editorial typeface with dramatic scale shifts:

| Scale | Classes | Usage |
|---|---|---|
| Display Large | `text-4xl`/`text-5xl font-extrabold tracking-tighter` | Singular high-impact numbers (Total Balance, Net Worth) |
| Headlines | `text-xl`/`text-2xl font-bold` | Section titles |
| Labels | `text-xs font-bold uppercase tracking-widest` | Table headers, form labels |
| Body | `text-sm` | Table data, descriptions |

## Component Recipes

### Cards

```
bg-surface-container-lowest rounded-xl shadow-ambient
```

Shadow: `0px 12px 32px rgba(11, 28, 48, 0.06)` — tinted with Deep Blue, invisible until noticed.

### Buttons

| Type | Classes |
|---|---|
| Primary | `bg-primary-container text-on-primary rounded-lg shadow-ambient hover:opacity-95 active:scale-[0.98]` |
| Secondary | `bg-secondary-container text-on-secondary-container rounded-lg hover:opacity-80` |

Shape: `rounded-lg` (0.5rem). No pill shapes.

### Tables

```
<table className="w-full text-left border-separate border-spacing-y-0 table-fixed">
```

- Header: `text-on-surface-variant text-xs font-semibold uppercase tracking-widest bg-surface-container-low/30`
- Row hover: `hover:bg-surface-container-high transition-all cursor-pointer`
- No dividers between rows — use vertical spacing

### Input Fields

```
bg-surface-container-low border-none rounded-lg p-4 text-sm
focus:ring-2 focus:ring-primary-container/10 outline-none
```

Error state: `ring-2 ring-error/30`

### Side Drawers (Sheets)

Use shadcn `Sheet` with `side="right"`, `showCloseButton={false}`, custom close button in header.

### Confirmation Dialogs

Use shadcn `Dialog` with warning icon, 2-column button grid (Cancel + Action).

### Toasts

Custom via `sonner`, positioned `bottom-left`:
- Success: green left border (`border-l-4 border-[#4edea3]`) + check icon
- Error: red left border (`border-l-4 border-error`) + error icon

### Toggle Switches

```
w-12 h-6 rounded-full
```

Knob: `w-4 h-4 rounded-full` with `translate-x-6` animation (`duration-200 ease-in-out`).

### Financial Amounts

| Type | Classes |
|---|---|
| Income | `text-on-tertiary-fixed-variant font-bold` |
| Expense (regular) | `text-on-surface font-medium` |
| Expense (negative/burn) | `text-error` |
| Trending badge | `bg-[#059669]/20 text-[#34d399]` with `trending_up` icon |

### Pagination

Default page size 10, options `[10, 20, 50]`, styled as a toggle group matching the view toggle pattern.

### Icons

Material Symbols Outlined via Google Fonts:

```tsx
<span className="material-symbols-outlined">icon_name</span>
```

For filled icons: `style={{ fontVariationSettings: "'FILL' 1" }}`

## Layout Patterns

### Asymmetric Grids

Use grid ratios that create visual rhythm:
- **8+4**: Main content + sidebar (transactions, accounts)
- **9+3**: Wide content + narrow sidebar
- **12 (full)**: Tables without sidebar (categories)

### Glassmorphism (Nav)

```
glass-nav: surface at 80% opacity + backdrop-blur-[20px]
```

### Signature Gradient (Hero Cards)

Dark `primary-container` (#131b2e) to `on-surface` (#0b1c30) at 135°. "Matte silk" finish.

## Do's and Don'ts

**Do:**
- Use asymmetrical grid layouts
- Use `display-lg` typography for the most important financial figure on each page
- Use `surface-dim` for disabled states
- Use `formatCurrency()` from `lib/currency.ts` for all money display

**Don't:**
- Use pure black (#000000)
- Use "Alert Red" for everything negative — reserve `error` for critical warnings/overdrafts
- Use `rounded` (0.25rem) for large cards
- Use 1px borders to section the UI
- Manually edit files in `components/ui/` (shadcn managed)
