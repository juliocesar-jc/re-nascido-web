/**
 * Pictures of the set used by the page. track: 0 hall, 1 desk, 2 statue and medals, 3 gate; p: the point of its scroll, which decides
 * the light. pose: a camera of its own (position, target, vertical field of view, and where the target falls in the frame), and `tall` the one for phones.
 */
export const SHOTS = [
  { name: 'hall', track: 0, p: 0 },
  { name: 'terminal', track: 1, p: .8, data: { exploreOn: 0, exploreLift: 0 } },
  { name: 'statue', track: 2, p: .585 },
  { name: 'gate', track: 3, p: 1 },
  { name: 'trailer', track: 2, p: .3, pose: { at: [-1.9, 4.2, -6.6], to: [.1, 5.7, -12.2], fov: 38, x: .62, y: .5 } },
  { name: 'door', track: 0, p: .9, pose: { at: [2.7, 1.5, 1.9], to: [6, 1.35, -.25], fov: 44, x: .68, y: .5 }, tall: { at: [2.7, 1.5, 1.2], to: [6, 1.1, -.25], fov: 62, y: .34 } },
  { name: 'page-features', track: 0, p: .9, pose: { at: [0, 5.9, 5.5], to: [0, 2.6, -12], fov: 50, x: .62, y: .5 }, tall: { at: [0, 5.6, 6.5], to: [0, 3, -12], fov: 66, y: .42 } },
  { name: 'page-guide', track: 3, p: .42, pose: { at: [0, 1.75, 11.2], to: [0, 2.5, 0], fov: 34, x: .71, y: .52 }, tall: { at: [-.2, 1.6, 13.2], to: [0, 3, 0], fov: 54, y: .46 } },
  { name: 'page-troubleshooting', track: 0, p: .9, pose: { at: [-1.2, 1.55, 3], to: [6, 1.75, -2.4], fov: 42, x: .62, y: .5 }, tall: { at: [0, 1.6, 2.6], to: [6, 1.6, -2], fov: 66, y: .38 } },
  { name: 'page-questions', track: 0, p: .9, pose: { at: [1.9, 1.45, 1.5], to: [3.8, .82, -.85], fov: 36, x: .66, y: .55 }, tall: { at: [2.4, 1.6, 1.5], to: [3.8, .7, -.8], fov: 56, y: .36 } },
  { name: 'page-news', track: 0, p: .9, pose: { at: [3.9, 1.72, 3.1], to: [6, 1.68, 4.05], fov: 48, x: .64, y: .48 }, tall: { at: [3.7, 1.7, 3.5], to: [6, 1.6, 4.1], fov: 64, y: .34 } },
  { name: 'page-safety', track: 0, p: .9, pose: { at: [2.3, 1.15, 2.7], to: [3.55, .42, .2], fov: 34, x: .68, y: .56 }, tall: { at: [2.4, 1.3, 2.7], to: [3.6, .3, .2], fov: 54, y: .32 } },
  { name: 'page-legal', track: 0, p: .9, pose: { at: [3.05, 1.42, .2], to: [3.72, .92, -.95], fov: 30, x: .68, y: .55 }, tall: { at: [3.2, 1.5, .3], to: [3.72, .8, -.95], fov: 50, y: .34 } },
]
