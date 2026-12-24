import { CanvasTexture, RepeatWrapping } from 'three'
import { crossingMarks, roadExtent, sidewalkSlabs } from '../lib/road'
import type { Road as RoadSpec, Vehicle } from '../types'

// Design B's scene palette: graphite asphalt, light concrete kerbs, a pale neutral ground fading into the sky.
/** Palettes: 'dark' (the default: the landing hero's colours from src/theme/tokens.json, the road a step lighter than
 * the ground so it still reads), 'light' (a pale ground) and 'asphalt' (the old hero). */
export type RoadTone = 'dark' | 'light' | 'asphalt'
const PALETTE: Record<RoadTone, { asphalt: string; concrete: string; ground: string; shoulder: string }> = {
  dark: { asphalt: '#1C1F1C', concrete: '#262B27', ground: '#0F110F', shoulder: '#171A17' },
  light: { asphalt: '#565c64', concrete: '#cfd4d9', ground: '#d3d8dd', shoulder: '#6b6f73' },
  asphalt: { asphalt: '#3b3f44', concrete: '#33373b', ground: '#222527', shoulder: '#6b6f73' },
}
const LINE = '#f4f6f8'
const YELLOW = '#e4b21f'

/** A subtle asphalt grain (generated once, no image file): breaks up the flat grey so speed and motion read. */
let grain: CanvasTexture | null = null
function asphaltGrain(): CanvasTexture | null {
  if (grain || typeof document === 'undefined') return grain
  const c = document.createElement('canvas')
  c.width = c.height = 128
  const g = c.getContext('2d')
  if (!g) return null
  const img = g.createImageData(128, 128)
  for (let i = 0; i < img.data.length; i += 4) {
    const v = 205 + Math.floor(Math.random() * 50)
    img.data[i] = img.data[i + 1] = img.data[i + 2] = v
    img.data[i + 3] = 255
  }
  g.putImageData(img, 0, 0)
  grain = new CanvasTexture(c)
  grain.wrapS = grain.wrapT = RepeatWrapping
  grain.repeat.set(40, 40)
  return grain
}

interface Props {
  road: RoadSpec
  vehicles?: Vehicle[]
}

/** A flat box lying on the ground, in scene metres: centre (cx, cy), size sx (east) by sy (north). */
function Slab({ cx, cy, sx, sy, h, color, lift = 0, grained = false }: {
  cx: number; cy: number; sx: number; sy: number; h: number; color: string; lift?: number; grained?: boolean
}) {
  return (
    <mesh position={[cx, lift + h / 2, -cy]} receiveShadow>
      <boxGeometry args={[sx, h, sy]} />
      <meshStandardMaterial color={color} roughness={0.92} map={grained ? asphaltGrain() : null} />
    </mesh>
  )
}

function DashedCentreLine({ axis, half, extent }: { axis: 'x' | 'y'; half: number; extent: number }) {
  const dashes: number[] = []
  for (let p = -extent; p < extent; p += 6) {
    const mid = p + 1.5
    if (Math.abs(mid) > half + 1) dashes.push(mid)
  }
  return (
    <>
      {dashes.map((m) => (
        <Slab
          key={m}
          cx={axis === 'x' ? m : 0}
          cy={axis === 'y' ? m : 0}
          sx={axis === 'x' ? 3 : 0.15}
          sy={axis === 'y' ? 3 : 0.15}
          h={0.02}
          lift={0.03}
          color={YELLOW}
        />
      ))}
    </>
  )
}

export function Road({ road, vehicles, tone = 'dark' }: Props & { tone?: RoadTone }) {
  const { asphalt: ASPHALT, concrete: CONCRETE, ground: GROUND, shoulder: SHOULDER } = PALETTE[tone]
  const { extent: EXTENT, shoulder } = roadExtent(road, vehicles)
  const half = road.lanes_per_dir * road.lane_width_m // half of the total road width
  const full = half * 2
  const { walk, stop: off } = crossingMarks(road) // drawn outside the intersection box, whatever the lane count
  const isIntersection = road.template.startsWith('intersection') || road.template === 't_junction'

  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.02, 0]} receiveShadow>
        <planeGeometry args={[Math.max(2400, EXTENT * 8), Math.max(2400, EXTENT * 8)]} />
        <meshStandardMaterial color={GROUND} roughness={1} />
      </mesh>

      {/* east-west road */}
      {isIntersection && <Slab cx={0} cy={0} sx={EXTENT * 2} sy={full} h={0.02} color={ASPHALT} grained />}
      {/* north-south road */}
      <Slab cx={0} cy={0} sx={full} sy={EXTENT * 2} h={0.02} color={ASPHALT} lift={0.005} grained />

      <DashedCentreLine axis="y" half={isIntersection ? half : 0} extent={EXTENT} />
      {/* white dashed dividers between lanes going the same way */}
      {!isIntersection && Array.from({ length: road.lanes_per_dir - 1 }, (_, k) => (k + 1) * road.lane_width_m).flatMap((x) =>
        [x, -x].map((cx) =>
          Array.from({ length: Math.floor((EXTENT * 2) / 9) }, (_, j) => -EXTENT + 1.5 + j * 9).map((cy) => (
            <Slab key={`ld${cx}_${cy}`} cx={cx} cy={cy} sx={0.15} sy={3} h={0.02} lift={0.03} color={LINE} />
          )),
        ),
      )}
      {isIntersection && <DashedCentreLine axis="x" half={half} extent={EXTENT} />}

      {/* unmarked shoulder out to a vehicle that is outside the lanes */}
      {shoulder > 0 && [1, -1].map((side) => (
        <Slab key={`sh${side}`} cx={side * (half + shoulder / 2)} cy={0} sx={shoulder} sy={EXTENT * 2} h={0.02} color={SHOULDER} />
      ))}
      {/* sidewalks frame the road so it reads from above; split where the other road crosses (no strips across asphalt) */}
      {sidewalkSlabs(road, EXTENT, shoulder).map((w) => (
        <Slab key={`sw${w.cx}_${w.cy}`} cx={w.cx} cy={w.cy} sx={w.sx} sy={w.sy} h={0.15} color={CONCRETE} />
      ))}
      {[1, -1].map((side) => (
        <group key={`sw${side}`}>
          {/* white edge lines */}
          <Slab cx={side * (half - 0.15)} cy={0} sx={0.15} sy={EXTENT * 2} h={0.02} lift={0.03} color={LINE} />
          {isIntersection && <Slab cx={0} cy={side * (half - 0.15)} sx={EXTENT * 2} sy={0.15} h={0.02} lift={0.03} color={LINE} />}
        </group>
      ))}
      {isIntersection && (
        <>
          {/* clear the intersection box of sidewalk and edge lines */}
          <Slab cx={0} cy={0} sx={full + 0.02} sy={full + 0.02} h={0.03} color={ASPHALT} lift={0.02} />
          {/* zebra crosswalks on each arm */}
          {Array.from({ length: Math.floor(full / 0.9) }, (_, k) => -half + 0.45 + k * 0.9).map((p) => (
            <group key={`cw${p}`}>
              <Slab cx={p} cy={walk} sx={0.5} sy={2.6} h={0.02} lift={0.05} color={LINE} />
              <Slab cx={p} cy={-walk} sx={0.5} sy={2.6} h={0.02} lift={0.05} color={LINE} />
              <Slab cx={walk} cy={p} sx={2.6} sy={0.5} h={0.02} lift={0.05} color={LINE} />
              <Slab cx={-walk} cy={p} sx={2.6} sy={0.5} h={0.02} lift={0.05} color={LINE} />
            </group>
          ))}
          {/* stop lines: one per approach, across that approach's lanes */}
          <Slab cx={half / 2} cy={-off} sx={half} sy={0.4} h={0.02} lift={0.03} color="#f1f5f9" />
          <Slab cx={-half / 2} cy={off} sx={half} sy={0.4} h={0.02} lift={0.03} color="#f1f5f9" />
          <Slab cx={-off} cy={-half / 2} sx={0.4} sy={half} h={0.02} lift={0.03} color="#f1f5f9" />
          <Slab cx={off} cy={half / 2} sx={0.4} sy={half} h={0.02} lift={0.03} color="#f1f5f9" />
        </>
      )}
    </group>
  )
}
