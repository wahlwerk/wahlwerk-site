/**
 * Every colour, size and face of the site, as DESIGN.md gives them. No component writes one of
 * its own. `layout.svelte` turns them into custom properties.
 */

/** Light, then dark. */
export const COLORS = {
  paper: ['#f6f5f1', '#15161a'],
  surface: ['#ffffff', '#1d1f24'],
  ink: ['#1d1f24', '#e9e7e1'],
  muted: ['#5d606a', '#a3a5ad'],
  faint: ['#6e6b64', '#90929a'],
  // a dark gold on the yellow side; never an orange brown
  law: ['#735c00', '#e0b54a'],
  // what a mark of the law is filled with, inside an outline in `law`
  'law-fill': ['#f0cf66', '#6b571c'],
  'law-soft': ['#f3e7c4', '#3a3222'],
  stop: ['#a3261c', '#f08a7c'],
  // more and less than before; told apart by those who do not see red and green as well
  gain: ['#0b6b5e', '#5ccbb6'],
  loss: ['#a8401a', '#f2a07a'],
  line: ['#dcd9d0', '#34363d'],
  control: ['#85888f', '#7e818a'],
  // land on a map that can be chosen; a name in ink stands on it
  land: ['#b5b1a5', '#585c66'],
  // groups of seats, where they are not in the colours of their parties
  'seat-first': ['#1f5fa8', '#6aa9ee'],
  'seat-second': ['#e0912f', '#f0b45c'],
  'seat-third': ['#c9c6bd', '#4a4d55']
} as const satisfies Record<string, readonly [string, string]>;

/** Font sizes. Nothing on the site is smaller than the last one. */
export const SIZES = {
  number: '40px',
  title: '28px',
  section: '22px',
  text: '17px',
  list: '16px',
  law: '15px',
  small: '14px'
} as const;

export const FONTS = {
  sans: "'Source Sans 3', 'Segoe UI', Arial, sans-serif",
  mono: "ui-monospace, 'Cascadia Mono', Consolas, monospace"
} as const;

/** The style sheet that carries the tokens. */
export function getTokenSheet(): string {
  const colors = (side: 0 | 1): string =>
    Object.entries(COLORS)
      .map(([name, pair]) => `--${name}:${pair[side]}`)
      .join(';');
  const rest = [
    ...Object.entries(SIZES).map(([name, size]) => `--size-${name}:${size}`),
    ...Object.entries(FONTS).map(([name, font]) => `--font-${name}:${font}`)
  ].join(';');
  return [
    `:root{color-scheme:light;${colors(0)};${rest}}`,
    `@media (prefers-color-scheme:dark){:root:not([data-theme=light]){color-scheme:dark;${colors(1)}}}`,
    `:root[data-theme=dark]{color-scheme:dark;${colors(1)}}`
  ].join('');
}
