import s from './Drawings.module.css'

/** Schematic of the Windows warning: two sheets, and only the words to click can be read. Not a copy of the window. */
export function Warning({ more, run, alt }: { more: string; run: string; alt: string }) {
  return (
    <svg className={s.warning} viewBox="0 0 640 480" role="img" aria-label={alt}>
      <rect className={s.sheet} x="36" y="40" width="400" height="176" />
      <path className={s.heading} d="M64 78h214" /><path className={s.words} d="M64 108h322M64 126h246" />
      <text x="64" y="180">{more}</text><path className={s.under} d={`M64 190h${more.length * 13.4}`} />
      <path className={s.way} d="M116 216v132h78m-12-10 13 10-13 10" />
      <g className={s.second}>
        <rect className={s.sheet} x="204" y="252" width="400" height="192" />
        <path className={s.heading} d="M232 290h214" /><path className={s.words} d="M232 320h322M232 338h180" />
        <rect className={s.button} x="232" y="368" width="348" height="52" />
        <text x="406" y="402" textAnchor="middle">{run}</text>
      </g>
      <g className={s.mark}><rect x="16" y="20" width="40" height="40" /><text x="36" y="48" textAnchor="middle">1</text></g>
      <g className={`${s.mark} ${s.second}`}><rect x="584" y="232" width="40" height="40" /><text x="604" y="260" textAnchor="middle">2</text></g>
    </svg>
  )
}

/** The password box of the game, filled by the program after Ctrl+V. */
export function PasswordBox({ alt, note }: { alt: string; note: string }) {
  return (
    <div className={s.password} role="img" aria-label={alt}>
      <p className={s.cells}>{[...'4821Q'].map((c, i) => <span key={i} style={{ animationDelay: `${.7 + i * .16}s` }}>{c}</span>)}</p>
      <p className={s.keys}><kbd>Ctrl</kbd><kbd>V</kbd></p>
      <p className={s.note}>{note}</p>
    </div>
  )
}
