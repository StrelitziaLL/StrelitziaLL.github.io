// The Deep Space backdrop: a near-black sky with no subject at all. Layered
// stars, a few of them softly twinkling, and now and then a shooting star.
// Built once at load and kept as a string. With reduced motion the stars hold
// still and the shooting stars stay hidden.

const n1 = (v: number): string => (Math.round(v * 10) / 10).toString()

// A fixed starfield from a small seeded generator.
function stars(): string {
  let seed = 11
  const rnd = (): number => {
    seed = (seed * 16807) % 2147483647
    return seed / 2147483647
  }
  const out: string[] = []
  for (let i = 0; i < 280; i++) {
    const x = n1(rnd() * 1000)
    const y = n1(rnd() * 1000)
    const big = rnd() < 0.06
    const r = big ? n1(1.4 + rnd() * 0.9) : n1(0.35 + rnd() * rnd() * 1.1)
    const tint = rnd()
    const color = tint < 0.12 ? ' warm' : tint < 0.3 ? ' cool' : ''
    const tw = rnd() < 0.18 ? ` tw${1 + Math.floor(rnd() * 3)}` : ''
    if (big) {
      out.push(
        `<g transform="translate(${x} ${y})"><g class="star${color}${tw}">` +
          `<circle class="halo" r="${n1(Number(r) * 3.2)}"/><circle r="${r}"/>` +
          `<path class="glint" d="M0 -${n1(Number(r) * 5)}L0 ${n1(Number(r) * 5)}M-${n1(Number(r) * 5)} 0L${n1(Number(r) * 5)} 0"/></g></g>`,
      )
    } else {
      out.push(`<g transform="translate(${x} ${y})"><circle class="star${color}${tw}" r="${r}"/></g>`)
    }
  }
  return out.join('')
}

// A shooting star: a tapered tail behind a bright head, pointing along +x.
const SHOOT = '<path fill="url(#tail)" d="M0 -1.6L-180 0L0 1.6Z"/><circle class="head" r="1.9"/>'

// Where each one starts, its angle, and which timing it runs on.
const SHOOTERS: [number, number, number, string][] = [
  [140, 160, 24, 'sh1'],
  [520, 90, 32, 'sh2'],
  [300, 520, 18, 'sh3'],
  [700, 300, 28, 'sh4'],
]

const STYLE = `
.bg0{stop-color:#05060d}.bg1{stop-color:#020308}
.star{fill:#e8eeff;opacity:.8}
.warm{fill:#ffe6c4}.cool{fill:#c9d8ff}
.halo{opacity:.12}
.glint{fill:none;stroke:#e8eeff;stroke-width:.6;opacity:.35}
.head{fill:#ffffff}
.star,.shoot{transform-origin:0 0}
.shoot{opacity:0}
.tw1{animation:twinkle 5s ease-in-out infinite alternate}
.tw2{animation:twinkle 7s ease-in-out -2.5s infinite alternate}
.tw3{animation:twinkle 9s ease-in-out -5s infinite alternate}
.sh1{animation:fast 13s linear -2s infinite}
.sh2{animation:fast 19s linear -9s infinite}
.sh3{animation:slow 27s linear -6s infinite}
.sh4{animation:slow 34s linear -20s infinite}
@keyframes twinkle{from{opacity:.25}to{opacity:.95}}
@keyframes fast{0%,92%{transform:translate(0px,0px);opacity:0}93%{opacity:.95}98%{opacity:.7}100%{transform:translate(460px,0px);opacity:0}}
@keyframes slow{0%,95.5%{transform:translate(0px,0px);opacity:0}96.2%{opacity:.9}99%{opacity:.6}100%{transform:translate(520px,0px);opacity:0}}
`

function build(): string {
  const shooters = SHOOTERS.map(
    ([x, y, a, k]) => `<g transform="translate(${x} ${y}) rotate(${a})"><g class="shoot ${k}">${SHOOT}</g></g>`,
  ).join('')
  return (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000" preserveAspectRatio="xMidYMid slice">' +
    `<style>${STYLE}</style>` +
    '<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop class="bg0" offset="0"/><stop class="bg1" offset="1"/></linearGradient>' +
    '<linearGradient id="tail" gradientUnits="userSpaceOnUse" x1="-180" y1="0" x2="0" y2="0">' +
    '<stop offset="0" stop-color="#9fb8ff" stop-opacity="0"/><stop offset="1" stop-color="#ffffff" stop-opacity="0.9"/></linearGradient></defs>' +
    '<rect width="1000" height="1000" fill="url(#sky)"/>' +
    stars() +
    shooters +
    '</svg>'
  )
}

export const SCENE = build()
