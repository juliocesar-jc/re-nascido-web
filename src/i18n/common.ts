/** The words every page needs in the browser: all but the ones that belong to a single inner page, which its own frame adds (Page.tsx). */
export const common = <T extends Record<string, unknown>>(messages: T) => Object.fromEntries(Object.entries(messages).filter(([k]) => !k.startsWith('page-')))
