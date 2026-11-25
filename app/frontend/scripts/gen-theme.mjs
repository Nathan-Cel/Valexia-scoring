// Génère src/theme/tokens.css : jetons Material 3 Expressive (couleur, forme, mouvement, typographie, état).
// Couleurs : bibliothèque officielle de Google (@material/material-color-utilities), schéma Tonal Spot, spécification 2025.
// Lancer : node scripts/gen-theme.mjs
import { writeFileSync } from 'node:fs'
import { register } from 'node:module'

// La bibliothèque contient un import sans extension (« ./dynamic_scheme ») que Node refuse : on le complète.
register('data:text/javascript,' + encodeURIComponent(`
export async function resolve(specifier, context, next) {
  try { return await next(specifier, context) } catch (err) {
    if (specifier.startsWith('.') && !specifier.endsWith('.js')) return next(specifier + '.js', context)
    throw err
  }
}`))
const { argbFromHex, Blend, Hct, hexFromArgb, MaterialDynamicColors, SchemeTonalSpot, TonalPalette } = await import('@material/material-color-utilities')

const SEED = '#0b6b5d' // vert sarcelle VALEXIA

const ROLES = [
  'primary', 'onPrimary', 'primaryContainer', 'onPrimaryContainer', 'inversePrimary',
  'secondary', 'onSecondary', 'secondaryContainer', 'onSecondaryContainer',
  'tertiary', 'onTertiary', 'tertiaryContainer', 'onTertiaryContainer',
  'error', 'onError', 'errorContainer', 'onErrorContainer',
  'surface', 'surfaceDim', 'surfaceBright', 'onSurface', 'onSurfaceVariant',
  'surfaceContainerLowest', 'surfaceContainerLow', 'surfaceContainer', 'surfaceContainerHigh', 'surfaceContainerHighest',
  'inverseSurface', 'inverseOnSurface', 'outline', 'outlineVariant', 'shadow', 'scrim',
]
const kebab = (s) => s.replace(/[A-Z]/g, (c) => '-' + c.toLowerCase())

function colors(isDark) {
  // Thème clair : spécification 2021, plus sobre (la 2025 donne des conteneurs très saturés en clair :
  // carte du score vert menthe vif, alertes saumon). Thème sombre : 2025, inchangé.
  const scheme = new SchemeTonalSpot(Hct.fromInt(argbFromHex(SEED)), isDark, 0, isDark ? '2025' : '2021')
  const colors = new MaterialDynamicColors()
  const value = (role) => {
    // conteneur principal du thème clair adouci : même teinte, saturation réduite, un peu plus clair
    if (!isDark && (role === 'primaryContainer' || role === 'onPrimaryContainer')) {
      const soft = TonalPalette.fromHueAndChroma(Hct.fromInt(argbFromHex(SEED)).hue, 18)
      return hexFromArgb(soft.tone(role === 'primaryContainer' ? 93 : 20))
    }
    return hexFromArgb(colors[role]().getArgb(scheme))
  }
  const roles = ROLES.map((role) => `  --md-sys-color-${kebab(role)}: ${value(role)};`)
  // Couleurs personnalisées M3 (succès, avertissement) harmonisées avec la couleur source
  const tones = isDark ? [80, 20, 30, 90] : [40, 100, 90, 10]
  for (const [name, hex] of Object.entries(CUSTOM)) {
    const palette = TonalPalette.fromInt(Blend.harmonize(argbFromHex(hex), argbFromHex(SEED)))
    const [c, on, container, onContainer] = tones.map((t) => hexFromArgb(palette.tone(t)))
    roles.push(`  --md-custom-color-${name}: ${c};`, `  --md-custom-color-on-${name}: ${on};`,
      `  --md-custom-color-${name}-container: ${container};`, `  --md-custom-color-on-${name}-container: ${onContainer};`)
  }
  return roles.join('\n')
}
const CUSTOM = { success: '#1e8e3e', warning: '#e8a200' }

// Ressorts M3 Expressive (amortissement, raideur) convertis en courbe CSS linear() + durée.
const SPRINGS = {
  'expressive-fast-spatial': [0.6, 800], 'expressive-default-spatial': [0.8, 380], 'expressive-slow-spatial': [0.8, 200],
  'expressive-fast-effects': [1, 3800], 'expressive-default-effects': [1, 1600], 'expressive-slow-effects': [1, 800],
  'standard-fast-spatial': [0.9, 1400], 'standard-default-spatial': [0.9, 700], 'standard-slow-spatial': [0.9, 300],
}
function spring(damping, stiffness) {
  const w0 = Math.sqrt(stiffness)
  const at = (t) => {
    if (damping < 1) {
      const wd = w0 * Math.sqrt(1 - damping ** 2)
      return 1 - Math.exp(-damping * w0 * t) * (Math.cos(wd * t) + ((damping * w0) / wd) * Math.sin(wd * t))
    }
    return 1 - Math.exp(-w0 * t) * (1 + w0 * t)
  }
  let end = 0.01
  for (let t = 0; t < 3; t += 0.001) if (Math.abs(1 - at(t)) > 0.002) end = t
  const steps = 32
  const points = Array.from({ length: steps + 1 }, (_, i) => +at((i / steps) * end).toFixed(4))
  points[steps] = 1
  return { duration: Math.round(end * 1000), easing: `linear(${points.join(', ')})` }
}
const motion = Object.entries(SPRINGS).map(([name, [d, k]]) => {
  const s = spring(d, k)
  return `  --md-sys-motion-spring-${name}-duration: ${s.duration}ms;\n  --md-sys-motion-spring-${name}: ${s.easing};`
}).join('\n')

// Formes M3 Expressive : sommets d'un polygone en étoile arrondie, même nombre de points pour permettre le morphing.
function shape(lobes, depth, rotation = 0, n = 72) {
  const pts = []
  for (let i = 0; i < n; i++) {
    const a = (i / n) * 2 * Math.PI
    const r = 50 * (1 - depth + depth * (0.5 + 0.5 * Math.cos(lobes * (a + rotation))))
    pts.push(`${(50 + r * Math.cos(a)).toFixed(2)}% ${(50 + r * Math.sin(a)).toFixed(2)}%`)
  }
  return `polygon(${pts.join(', ')})`
}
const SHAPES = { 'soft-burst': shape(10, 0.16), 'cookie-9': shape(9, 0.1), pentagon: shape(5, 0.12, 0.3), 'cookie-4': shape(4, 0.14), sunny: shape(8, 0.08), oval: shape(2, 0.12) }
const shapes = Object.entries(SHAPES).map(([k, v]) => `  --md-sys-shape-${k}: ${v};`).join('\n')

// Échelle typographique M3 (base et accentuée), police Google Sans Flex.
const TYPE = {
  'display-large': [57, 64, 400, -0.25], 'display-medium': [45, 52, 400, 0], 'display-small': [36, 44, 400, 0],
  'headline-large': [32, 40, 400, 0], 'headline-medium': [28, 36, 400, 0], 'headline-small': [24, 32, 400, 0],
  'title-large': [22, 28, 400, 0], 'title-medium': [16, 24, 500, 0.15], 'title-small': [14, 20, 500, 0.1],
  'body-large': [16, 24, 400, 0.5], 'body-medium': [14, 20, 400, 0.25], 'body-small': [12, 16, 400, 0.4],
  'label-large': [14, 20, 500, 0.1], 'label-medium': [12, 16, 500, 0.5], 'label-small': [11, 16, 500, 0.5],
}
const type = Object.entries(TYPE).map(([k, [size, line, weight, tracking]]) => [
  `  --md-sys-typescale-${k}: ${weight} ${size / 16}rem/${line / 16}rem var(--md-ref-typeface);`,
  `  --md-sys-typescale-${k}-tracking: ${tracking / size}em;`,
  `  --md-sys-typescale-emphasized-${k}: ${Math.min(weight + 200, 800)} ${size / 16}rem/${line / 16}rem var(--md-ref-typeface);`,
].join('\n')).join('\n')

const css = `/* Généré par scripts/gen-theme.mjs : ne pas modifier à la main. */

:root {
  color-scheme: light;
${colors(false)}
}
:root[data-theme='dark'] {
  color-scheme: dark;
${colors(true)}
}

:root {
  --md-ref-typeface: 'Google Sans Flex Variable', 'Google Sans', Roboto, system-ui, sans-serif;
  --md-ref-icon-font: 'Material Symbols Rounded Variable';
${type}

  --md-sys-shape-corner-none: 0px;
  --md-sys-shape-corner-extra-small: 4px;
  --md-sys-shape-corner-small: 8px;
  --md-sys-shape-corner-medium: 12px;
  --md-sys-shape-corner-large: 16px;
  --md-sys-shape-corner-large-increased: 20px;
  --md-sys-shape-corner-extra-large: 28px;
  --md-sys-shape-corner-extra-large-increased: 32px;
  --md-sys-shape-corner-extra-extra-large: 48px;
  --md-sys-shape-corner-full: 9999px;
${shapes}

  --md-sys-state-hover-state-layer-opacity: 0.08;
  --md-sys-state-focus-state-layer-opacity: 0.1;
  --md-sys-state-pressed-state-layer-opacity: 0.1;
  --md-sys-state-dragged-state-layer-opacity: 0.16;

  --md-sys-elevation-level1: 0 1px 2px rgb(0 0 0 / 0.3), 0 1px 3px 1px rgb(0 0 0 / 0.15);
  --md-sys-elevation-level2: 0 1px 2px rgb(0 0 0 / 0.3), 0 2px 6px 2px rgb(0 0 0 / 0.15);
  --md-sys-elevation-level3: 0 1px 3px rgb(0 0 0 / 0.3), 0 4px 8px 3px rgb(0 0 0 / 0.15);
  --md-sys-elevation-level4: 0 2px 3px rgb(0 0 0 / 0.3), 0 6px 10px 4px rgb(0 0 0 / 0.15);
  --md-sys-elevation-level5: 0 4px 4px rgb(0 0 0 / 0.3), 0 8px 12px 6px rgb(0 0 0 / 0.15);

${motion}
}
`
writeFileSync(new URL('../src/theme/tokens.css', import.meta.url), css)
console.log('src/theme/tokens.css écrit')
