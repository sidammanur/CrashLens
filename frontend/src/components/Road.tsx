import type { Road as RoadSpec, Vehicle } from '../types'

const ASPHALT = '#4a4e53'
const CONCRETE = '#c8c3b6'
const GRASS = '#a9b393'
const LINE = '#eef2f6'
const MIN_EXTENT = 150 // metres each way from the centre
const MARGIN = 30 // metres of road beyond the farthest vehicle position
const SIDE_MARGIN = 2 // metres of shoulder beyond a vehicle outside the lanes
const HALF_CAR = 0.9 // half a car's width

interface Props {
  road: RoadSpec
  vehicles?: Vehicle[]
}

/** How far the road must reach (T-05): every vehicle position, assumed ones included, lies on it with margin.
 * Length extends the lanes; a vehicle outside the lanes gets an unmarked shoulder out to it, so the lane lines
 * stay where they were measured and a vehicle that really was off the lanes still reads as off them. */
export function roadExtent(road: RoadSpec, vehicles: Vehicle[] = []): { extent: number; shoulder: number } {
  const half = road.lanes_per_dir * road.lane_width_m
  let extent = MIN_EXTENT
  let shoulder = 0
  for (const v of vehicles)
    for (const p of v.track) {
      extent = Math.max(extent, Math.abs(p.y) + MARGIN)
      const out = Math.abs(p.x) + HALF_CAR - half // how far the car's body reaches past the lanes
      if (out > 0) shoulder = Math.max(shoulder, out + SIDE_MARGIN)
    }
  return { extent: Math.ceil(extent), shoulder: Math.max(0, Math.ceil(shoulder * 10 - 1e-6) / 10) }
}

/** A flat box lying on the ground, in scene metres: centre (cx, cy), size sx (east) by sy (north). */
function Slab({ cx, cy, sx, sy, h, color, lift = 0 }: {
  cx: number; cy: number; sx: number; sy: number; h: number; color: string; lift?: number
}) {
  return (
    <mesh position={[cx, lift + h / 2, -cy]} receiveShadow>
      <boxGeometry args={[sx, h, sy]} />
      <meshStandardMaterial color={color} roughness={0.95} />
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
          color="#f5c518"
        />
      ))}
    </>
  )
}

export function Road({ road, vehicles }: Props) {
  const { extent: EXTENT, shoulder } = roadExtent(road, vehicles)
  const half = road.lanes_per_dir * road.lane_width_m // half of the total road width
  const full = half * 2
  const off = road.stop_line_offset_m
  const isIntersection = road.template.startsWith('intersection') || road.template === 't_junction'

  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.02, 0]} receiveShadow>
        <planeGeometry args={[Math.max(600, EXTENT * 4), Math.max(600, EXTENT * 4)]} />
        <meshStandardMaterial color={GRASS} roughness={1} />
      </mesh>

      {/* east-west road */}
      {isIntersection && <Slab cx={0} cy={0} sx={EXTENT * 2} sy={full} h={0.02} color={ASPHALT} />}
      {/* north-south road */}
      <Slab cx={0} cy={0} sx={full} sy={EXTENT * 2} h={0.02} color={ASPHALT} lift={0.005} />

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
        <Slab key={`sh${side}`} cx={side * (half + shoulder / 2)} cy={0} sx={shoulder} sy={EXTENT * 2} h={0.02} color="#6b6f73" />
      ))}
      {/* sidewalks frame the road so it reads from above */}
      {[1, -1].map((side) => (
        <group key={`sw${side}`}>
          <Slab cx={side * (half + shoulder + 1.2)} cy={0} sx={2.4} sy={EXTENT * 2} h={0.15} color={CONCRETE} />
          {isIntersection && <Slab cx={0} cy={side * (half + 1.2)} sx={EXTENT * 2} sy={2.4} h={0.15} color={CONCRETE} lift={0.001} />}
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
              <Slab cx={p} cy={off - 2.2} sx={0.5} sy={2.6} h={0.02} lift={0.05} color={LINE} />
              <Slab cx={p} cy={-(off - 2.2)} sx={0.5} sy={2.6} h={0.02} lift={0.05} color={LINE} />
              <Slab cx={off - 2.2} cy={p} sx={2.6} sy={0.5} h={0.02} lift={0.05} color={LINE} />
              <Slab cx={-(off - 2.2)} cy={p} sx={2.6} sy={0.5} h={0.02} lift={0.05} color={LINE} />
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
