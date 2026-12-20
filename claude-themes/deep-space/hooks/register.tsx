import type { Register, ThemeSetArgs, ThemeSound, ThemeStyle } from 'claude-code'

import { makeColors } from './make-colors.js'
import { SCENE } from './scene.js'

// Deep Space: dark mode only, and nearly black. Grays with the faintest blue
// in them, a starlight-blue accent, and the usual meanings kept for the roles.
const { theme, problems } = makeColors({
  label: 'Deep Space',
  only: 'dark',
  roles: { accent: '#6f97ff', danger: '#f06470', success: '#4cc38a', warning: '#e8b04b', pro: '#b49cff' },
  dark: {
    gray: {
      anchors: {
        'surface-0': '#030409',
        'surface-1': '#07090f',
        'surface-2': '#0b0e16',
        'surface-3': '#10131d',
        'text-primary': '#e8ecf5',
        'text-secondary': '#b9c0d0',
        'text-muted': '#8f97aa',
      },
    },
  },
})

const inputs = theme.inputs as Record<'dark', Record<string, string>>
Object.assign(inputs.dark, {
  'bg-user-message': '#131a2c',
  'text-user-message': '#eef2ff',
  'bg-assistant-message': '#07090f',
  'text-assistant-message': '#e8ecf5',
})

const STYLE: ThemeStyle = {
  Text: { fontSize: 15, lineHeight: 24 },
  Heading: { fontWeight: 'semibold', letterSpacing: 0.3 },
  UserMessage: {
    backgroundColor: 'bg-user-message',
    color: 'text-user-message',
    radius: [18, 18, 6, 18],
    paddingX: 16,
    paddingY: 11,
    borderColor: '#25304d',
  },
  AssistantMessage: {
    backgroundColor: 'bg-assistant-message',
    color: 'text-assistant-message',
    radius: 14,
    paddingX: 18,
    paddingY: 14,
    borderColor: '#151a28',
  },
  ToolUse: { backgroundColor: 'surface-2', radius: 10, paddingX: 10, paddingY: 4 },
}

// A low cosmic hum, faint star chimes, and a slow far-off swell now and then.
const SOUND: ThemeSound = {
  ambience: {
    reverb: 0.6,
    layers: [
      { wave: 'sine', drone: true, notes: ['D2', 'A2'], gain: 0.12, tremolo: { hz: 0.08, depth: 0.4 } },
      { wave: 'pink', drone: true, gain: 0.05, filter: { type: 'lowpass', hz: 260, to: 420 } },
      { wave: 'bell', notes: ['D6', 'E6', 'A6', 'B6', 'D7'], scatter: 0.08, gain: 0.05, release: 2.2, pan: 0.35 },
      { wave: 'triangle', notes: ['A3', 'D4', 'F#4'], scatter: 0.025, gain: 0.05, attack: 1.5, release: 3.5, pan: -0.4 },
    ],
  },
  cues: {
    send: { layers: [{ wave: 'sine', notes: ['A5'], glide: 5, gain: 0.2, release: 0.22 }] },
    tool: { layers: [{ wave: 'sine', notes: ['E6'], gain: 0.06, release: 0.07 }] },
    done: { reverb: 0.6, layers: [{ wave: 'bell', notes: ['D5', 'A5', 'D6', 'F#6'], step: 0.1, gain: 0.22, release: 1.6 }] },
    ask: { layers: [{ wave: 'triangle', notes: ['A5', 'E6'], step: 0.15, gain: 0.22, release: 0.5 }] },
    error: { layers: [{ wave: 'sine', notes: ['D4'], glide: -6, gain: 0.26, release: 0.7 }] },
    compact: {
      layers: [{ wave: 'pink', gain: 0.16, attack: 0.3, release: 1, filter: { type: 'lowpass', hz: 2400, to: 300 } }],
    },
    click: { reverb: 0.5, layers: [{ wave: 'bell', notes: ['D5', 'E5', 'F#5', 'A5', 'B5', 'D6'], gain: 0.2, release: 1.2 }] },
  },
}

const BASE: ThemeSetArgs = {
  colors: theme,
  overrideColorScheme: 'dark',
  backdrop: { scene: 'deep-space', glass: { blur: 10, opacity: 0.55 } },
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    const unpainted = problems.find(line => line.startsWith("Desktop won't paint"))

    if (unpainted !== undefined) {
      $.ui.toast(unpainted)
    }
    // A build that doesn't take style or sound refuses the whole set: fall back step by step.
    let set
    try {
      set = await $.theme.set({ ...BASE, style: STYLE, sound: SOUND })
    } catch (error) {
      $.ui.log(`deep-space: ${String(error)}`)
      try {
        set = await $.theme.set({ ...BASE, style: STYLE })
      } catch (error2) {
        $.ui.log(`deep-space: ${String(error2)}`)
        set = await $.theme.set(BASE)
      }
    }

    if (!set.isDrawn) {
      $.ui.status(set.reason)
    }

    return next(e)
  })

  on('ui.render', { component: 'Backdrop' }, ($, e, next) => {
    if (e.surface !== 'desktop' && e.surface !== 'mobile') {
      return next(e)
    }
    const { Svg } = $.ui.resolve(e)

    return (
      <Svg
        source={SCENE}
        alt="A nearly black night sky full of small stars, a few softly twinkling, with an occasional shooting star streaking across"
        isInteractive
      />
    )
  })
}
