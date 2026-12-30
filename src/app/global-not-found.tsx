import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = { title: 'RE:NASCIDO', robots: { index: false } }

const LINES = [['pt-BR', '/pt', 'Não há nada neste endereço.', 'Ir para o início'], ['en', '/en', 'There is nothing at this address.', 'Go to the start'], ['es', '/es', 'No hay nada en esta dirección.', 'Ir al inicio']]

/** Addresses that belong to no language, such as /something.txt. */
export default function GlobalNotFound() {
  return (
    <html lang="en">
      <body>
        <main style={{ minHeight: '100svh', display: 'grid', placeContent: 'center', gap: 34, padding: 24 }}>
          <h1 className="h2">404</h1>
          {LINES.map(([lang, href, text, link]) => <p key={lang} lang={lang}>{text} <a className="link" href={href}>{link}</a></p>)}
        </main>
      </body>
    </html>
  )
}
