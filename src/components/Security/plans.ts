import type { Path } from './Paths'

export type Point = [x: number, y: number]
export type Box = [x: number, y: number, w: number, h: number]
export type Place = 'launcher' | 'panel' | 'server' | 'steam' | 'game' | 'github'

/** The same drawing measured twice. One unit is about one pixel of the launcher. */
export interface Plan {
  name: 'wide' | 'tall'
  size: Point
  /** The wall of the firewall stands on the right side, so its doors open sideways. */
  upright: boolean
  room: string; wall: string
  at: Record<Place, Box>; program: Box; net: Box; pcs: Box[]
  cables: Record<Path, Point[][]>
  doors: Partial<Record<Path, Point>>
  marks: Record<Path, Point>
  ports: [Path, number, number, string, ('middle' | 'end')?][]
  words: Record<'pc' | 'firewall' | 'friends', Point>
}

export const plans: Plan[] = [
  {
    name: 'wide', size: [800, 536], upright: true,
    room: 'M574 8H2V526H574', wall: 'M578 2V532',
    at: { launcher: [336, 62, 142, 90], panel: [336, 188, 142, 64], server: [336, 348, 142, 100], steam: [24, 72, 140, 68], game: [24, 188, 190, 260], github: [660, 48, 138, 68] },
    program: [322, 24, 170, 446], net: [660, 196, 36, 334], pcs: [[724, 214, 74, 66], [724, 330, 74, 66], [724, 446, 74, 66]],
    cables: {
      steam: [[[336, 106], [164, 106]], [[94, 140], [94, 188]]],
      panel: [[[336, 220], [214, 220]]],
      memory: [[[322, 300], [214, 300]]],
      server: [[[336, 398], [214, 398]]],
      github: [[[478, 82], [660, 82]]],
      door: [[[478, 130], [508, 130], [508, 236], [660, 236]]],
      friends: [[[478, 398], [660, 398]]],
      remote: [[[119, 448], [119, 498], [660, 498]]],
    },
    doors: { github: [578, 82], door: [578, 236], friends: [578, 398], remote: [578, 498] },
    marks: { steam: [250, 106], panel: [275, 220], memory: [268, 300], server: [275, 398], github: [632, 82], door: [632, 236], friends: [632, 398], remote: [632, 498] },
    ports: [['github', 528, 73, 'HTTPS', 'middle'], ['door', 540, 227, 'TCP 5071', 'middle'], ['door', 540, 254, 'UDP 5071', 'middle'], ['friends', 534, 389, 'TCP 5080', 'middle'], ['friends', 534, 416, 'UDP 5070', 'middle'], ['remote', 534, 489, 'TCP 5080', 'middle'], ['remote', 534, 516, 'UDP 5070', 'middle'], ['server', 275, 434, 'TCP 5080', 'middle'], ['server', 275, 450, 'UDP 5070', 'middle']],
    words: { pc: [24, 40], firewall: [594, 20], friends: [798, 202] },
  },
  {
    name: 'tall', size: [360, 492], upright: false,
    room: 'M2 318V4H358V318', wall: 'M0 322H360',
    at: { launcher: [198, 36, 110, 46], panel: [198, 104, 110, 40], server: [198, 216, 110, 60], steam: [12, 40, 100, 38], game: [12, 104, 100, 172], github: [298, 384, 62, 30] },
    program: [188, 10, 130, 278], net: [2, 384, 284, 30], pcs: [[2, 432, 86, 38], [101, 432, 86, 38], [200, 432, 86, 38]],
    cables: {
      steam: [[[198, 59], [112, 59]], [[62, 78], [62, 104]]],
      panel: [[[198, 124], [112, 124]]],
      memory: [[[188, 184], [112, 184]]],
      server: [[[198, 246], [112, 246]]],
      github: [[[308, 59], [336, 59], [336, 384]]],
      door: [[[214, 288], [214, 384]]],
      friends: [[[271, 276], [271, 384]]],
      remote: [[[62, 276], [62, 384]]],
    },
    doors: { github: [336, 322], door: [214, 322], friends: [271, 322], remote: [62, 322] },
    marks: { steam: [155, 59], panel: [155, 124], memory: [150, 184], server: [155, 246], github: [336, 358], door: [214, 358], friends: [271, 358], remote: [62, 358] },
    ports: [['door', 208, 309, '5071', 'end'], ['friends', 265, 301, '5080', 'end'], ['friends', 265, 315, '5070', 'end'], ['remote', 56, 299, '5080', 'end'], ['remote', 56, 313, '5070', 'end']],
    words: { pc: [14, 27], firewall: [80, 340], friends: [144, 487] },
  },
]
