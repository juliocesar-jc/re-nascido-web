/** Screens the monitor can show, in the language of the page (public/screens/<name>-<pt|en|es>.webp). */
export const SHOTS = ['menu', 'request', 'play-with-bots', 'join', 'overlay-friends', 'friends', 'test-everything', 'achievements', 'options-game'] as const

/** Details of the launcher: the capture, and the part of it that matters (x, y, width, height in the pixels of the 1280 x 720 capture). */
export interface Spot { id: string; shot: number; area: [number, number, number, number] }
export const SPOTS: Spot[] = [
  { id: 'host', shot: 1, area: [62, 122, 640, 246] },
  { id: 'bots', shot: 2, area: [62, 122, 640, 512] },
  { id: 'join', shot: 3, area: [62, 122, 640, 130] },
  { id: 'panel', shot: 4, area: [802, 72, 448, 576] },
  { id: 'friends', shot: 5, area: [62, 122, 640, 262] },
  { id: 'test', shot: 6, area: [62, 26, 760, 420] },
  { id: 'achievements', shot: 7, area: [62, 122, 640, 512] },
  { id: 'pass', shot: 8, area: [62, 350, 640, 170] },
  { id: 'source', shot: 8, area: [62, 122, 640, 130] },
]
