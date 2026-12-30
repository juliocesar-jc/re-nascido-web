import { defineRouting } from 'next-intl/routing'

export const routing = defineRouting({
  locales: ['pt-BR', 'en', 'es'],
  // for a visitor whose browser asks for none of the three
  defaultLocale: 'en',
  // every language has its own address; only / looks at the language of the browser
  localePrefix: { mode: 'always', prefixes: { 'pt-BR': '/pt', en: '/en', es: '/es' } },
  localeCookie: false,
  alternateLinks: false,
  pathnames: {
    '/': '/',
    '/features': { 'pt-BR': '/funcoes', en: '/features', es: '/funciones' },
    '/download': { 'pt-BR': '/baixar', en: '/download', es: '/descargar' },
    '/troubleshooting': { 'pt-BR': '/problemas', en: '/troubleshooting', es: '/problemas' },
    '/faq': { 'pt-BR': '/perguntas', en: '/faq', es: '/preguntas' },
    '/whats-new': { 'pt-BR': '/novidades', en: '/whats-new', es: '/novedades' },
    '/security': { 'pt-BR': '/seguranca', en: '/security', es: '/seguridad' },
    '/legal': { 'pt-BR': '/aviso-legal', en: '/legal', es: '/aviso-legal' },
  },
})

export type Route = keyof typeof routing.pathnames
