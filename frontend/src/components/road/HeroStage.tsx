import { Line } from '@react-three/drei'
import { useFrame, useThree, type ThreeEvent } from '@react-three/fiber'
import { useEffect, useLayoutEffect, useRef, useState, type MutableRefObject } from 'react'
import { Plane, Vector3, type PerspectiveCamera } from 'three'
import { createReplayStore, ReplayContext } from '../../store'
import { poseAt, toThree } from '../../lib/track'
import type { Scene } from '../../types'
import { ReplayCanvas } from '../ReplayCanvas'
import { EDGE, EDGE_PHONE } from '../../lib/heroLayout'

/** The part of the stage the cars must fit in, as insets in px from the canvas edges (the headline band above, the
 * controls band below). */
export interface Insets { top: number; bottom: number; left: number; right: number }

const ELEVATION = (20 * Math.PI) / 180 // low: the cars are seen mostly side-on, so each is long on screen
const LABEL_H = 3.2 // m above the road the labels need, kept inside the frame
const ground = new Plane(new Vector3(0, 1, 0), 0)
const hit = new Vector3()

function corners(scene: Scene, t: number, heights: number[]): Vector3[] {
  const pts: Vector3[] = []
  for (const v of scene.vehicles) {
    const p = poseAt(v.track, t)
    const [l, w] = v.size
    for (const [dx, dy] of [[1, 1], [1, -1], [-1, 1], [-1, -1]]) {
      const x = p.x + (dx * l * Math.cos(p.heading)) / 2 - (dy * w * Math.sin(p.heading)) / 2
      const y = p.y + (dx * l * Math.sin(p.heading)) / 2 + (dy * w * Math.cos(p.heading)) / 2
      for (const h of heights) pts.push(new Vector3(...toThree(x, y, h)))
    }
  }
  return pts
}

/** Low and close: the camera looks across the line between the two cars and backs off only as far as it must for
 * both (and their labels) to fit inside `insets`; a view offset then centres them there. Refits whenever the gap
 * changes, except while the visitor is dragging a car (so the car stays under the pointer). */
function HeroCamera({ scene, t, insets, frozen }: { scene: Scene; t: number; insets: Insets; frozen: boolean }) {
  const camera = useThree((s) => s.camera) as PerspectiveCamera
  const controls = useThree((s) => s.controls) as { enabled: boolean; target: Vector3; update: () => void } | null
  const size = useThree((s) => s.size)
  const fog = useThree((s) => s.scene.fog) as { near: number; far: number } | null
  useLayoutEffect(() => {
    if (frozen) return
    const pts = corners(scene, t, [0, 1.5]) // the bodies: they set the width
    const tall = corners(scene, t, [LABEL_H]) // the labels' height: counted only up and down
    const a = scene.vehicles.find((v) => v.id === 'A')
    const b = scene.vehicles.find((v) => v.id === 'B')
    if (pts.length === 0 || !a || !b) return
    const c = pts.reduce((m, p) => m.add(p), new Vector3()).multiplyScalar(1 / pts.length)
    const pa = poseAt(a.track, t), pb = poseAt(b.track, t)
    const [ax, , az] = toThree(pa.x, pa.y), [bx, , bz] = toThree(pb.x, pb.y)
    const W = size.width, H = size.height
    const rw = Math.max(50, W - insets.left - insets.right), rh = Math.max(50, H - insets.top - insets.bottom)
    const ends = (v: typeof a, p: typeof pa) => { // the car's front and back, at mid height
      const h = v.size[0] / 2
      return [new Vector3(...toThree(p.x + h * Math.cos(p.heading), p.y + h * Math.sin(p.heading), 0.75)),
              new Vector3(...toThree(p.x - h * Math.cos(p.heading), p.y - h * Math.sin(p.heading), 0.75))]
    }
    const carEnds = [ends(a, pa), ends(b, pb)]
    const on = (p: Vector3) => { const q = p.clone().project(camera); return [((q.x + 1) / 2) * W, ((1 - q.y) / 2) * H, q.z] as const }
    const place = (dir: Vector3, d: number) => { camera.position.copy(c).addScaledVector(dir, d); camera.lookAt(c); camera.updateMatrixWorld() }
    const fits = () => {
      const px = pts.map(on), all = [...px, ...tall.map(on)]
      const xs = px.map((p) => p[0]), ys = all.map((p) => p[1])
      return { ok: all.every((p) => p[2] < 1) && Math.max(...xs) - Math.min(...xs) <= rw && Math.max(...ys) - Math.min(...ys) <= rh * 0.95,
               cx: (Math.max(...xs) + Math.min(...xs)) / 2, cy: (Math.max(...ys) + Math.min(...ys)) / 2 }
    }
    camera.clearViewOffset()
    // Look across the A-B line (A on the left), then try turning around the cars by up to 40 degrees either way and
    // keep the view where the smaller of the two cars is longest on screen.
    const base = Math.atan2(bx - ax, -(bz - az))
    let best = { score: -1, dir: new Vector3(), d: 0 }
    // A portrait stage (phones) looks down steeply and may turn all the way round, so the line between the cars can run
    // up the screen at an even scale; a wide stage stays low and turns at most 40 degrees.
    const portrait = W < H
    const elev = portrait ? (60 * Math.PI) / 180 : ELEVATION
    const turns = portrait ? [90, -90] : Array.from({ length: 17 }, (_, k) => -40 + 5 * k) // portrait: along the line
    for (const deg of turns) {
      const th = base + (deg * Math.PI) / 180
      const dir = new Vector3(Math.cos(th) * Math.cos(elev), Math.sin(elev), Math.sin(th) * Math.cos(elev))
      let lo = 4, hi = 600
      for (let k = 0; k < 32; k++) { const mid = (lo + hi) / 2; place(dir, mid); if (fits().ok) hi = mid; else lo = mid }
      place(dir, hi)
      const len = carEnds.map(([f, r]) => { const p = on(f), q = on(r); return Math.hypot(p[0] - q[0], p[1] - q[1]) })
      const score = Math.min(...len)
      if (score > best.score) best = { score, dir, d: hi }
    }
    place(best.dir, best.d)
    const { cx, cy } = fits()
    camera.setViewOffset(W, H, cx - (insets.left + rw / 2), cy - (insets.top + rh / 2), W, H)
    camera.updateProjectionMatrix()
    // the far road fades into the asphalt instead of stopping at an edge
    if (fog) { fog.near = best.d * 1.15; fog.far = best.d * 2.2 }
    if (controls) { controls.enabled = false; controls.target.copy(c) }
  }, [camera, controls, fog, scene, t, insets, frozen, size.width, size.height])
  useEffect(() => () => camera.clearViewOffset(), [camera])
  return null
}

type LabelEls = MutableRefObject<{ a?: HTMLSpanElement | null; b?: HTMLSpanElement | null; gap?: HTMLSpanElement | null }>
const proj = new Vector3()

/** Moves the DOM labels to their points on screen every frame (plain elements, not one React root per label). */
function LabelProjector({ pts, els }: { pts: Record<'a' | 'b' | 'gap', [number, number, number]>; els: LabelEls }) {
  const camera = useThree((s) => s.camera)
  const size = useThree((s) => s.size)
  useFrame(() => {
    for (const key of ['a', 'b', 'gap'] as const) {
      const el = els.current[key]
      if (!el) continue
      proj.set(...pts[key]).project(camera)
      const half = el.offsetWidth / 2 + (size.width >= 768 ? EDGE : EDGE_PHONE) // the whole label stays inside the margin
      const x = Math.min(size.width - half, Math.max(half, ((proj.x + 1) / 2) * size.width)), y = ((1 - proj.y) / 2) * size.height
      const lift = key === 'gap' ? 0 : 18 // the car labels sit just above their car on screen
      el.style.transform = `translate(${x}px, ${y - lift}px) translate(-50%, -100%)`
      el.style.visibility = proj.z < 1 ? 'visible' : 'hidden'
    }
  })
  return null
}

/** The labels, the gap line with its value, and a handle on car A that drags it along its lane. */
function Overlay({ scene, t, els, onDrag, onDragging }: {
  scene: Scene; t: number; els: LabelEls
  onDrag: (alongM: number) => void; onDragging: (on: boolean) => void
}) {
  const [drag, setDrag] = useState<{ start: number } | null>(null)
  const a = scene.vehicles.find((v) => v.id === 'A')
  const b = scene.vehicles.find((v) => v.id === 'B')
  if (!a || !b) return null
  const pa = poseAt(a.track, t), pb = poseAt(b.track, t)
  const A = toThree(pa.x, pa.y), B = toThree(pb.x, pb.y)
  const along = (e: ThreeEvent<PointerEvent>) => {
    if (!e.ray.intersectPlane(ground, hit)) return null
    // m along A's heading from a fixed origin (A itself moves while it is dragged)
    return hit.x * Math.cos(pa.heading) - hit.z * Math.sin(pa.heading)
  }
  return (
    <>
      <Line points={[[A[0], 0.15, A[2]], [B[0], 0.15, B[2]]]} color="#F3F4F4" lineWidth={4} />
      <LabelProjector els={els} pts={{ a: [A[0], 2.6, A[2]], b: [B[0], 2.6, B[2]], gap: [(A[0] + B[0]) / 2, 0.4, (A[2] + B[2]) / 2] }} />
      <mesh position={[A[0], 0.8, A[2]]} rotation={[0, pa.heading, 0]}
            onPointerOver={() => { document.body.style.cursor = 'grab' }}
            onPointerOut={() => { if (!drag) document.body.style.cursor = '' }}
            onPointerDown={(e) => {
              e.stopPropagation()
              const s = along(e)
              if (s === null) return
              ;(e.target as unknown as Element).setPointerCapture(e.pointerId)
              setDrag({ start: s }); onDragging(true); document.body.style.cursor = 'grabbing'
            }}
            onPointerMove={(e) => {
              if (!drag) return
              const s = along(e)
              if (s !== null) onDrag(s - drag.start)
            }}
            onPointerUp={(e) => {
              if (!drag) return
              ;(e.target as unknown as Element).releasePointerCapture(e.pointerId)
              setDrag(null); onDragging(false); document.body.style.cursor = ''
            }}>
        <boxGeometry args={[a.size[0] + 1.5, 1.6, a.size[1] + 1.5]} />
        <meshBasicMaterial transparent opacity={0} depthWrite={false} />
      </mesh>
    </>
  )
}

/** The hero's 3D: the scene paused at the moment the gap was measured, on the asphalt palette. Its own clock. `onDrag`
 * gets how far car A was pulled along its lane since the drag began (m, + = forward, closer). */
export default function HeroStage({ scene, t, insets, gapText, onDrag, onDragEnd }: {
  scene: Scene; t: number; insets: Insets; gapText: string; onDrag: (alongM: number) => void; onDragEnd: () => void
}) {
  const [store] = useState(createReplayStore)
  const [dragging, setDragging] = useState(false)
  const els: LabelEls = useRef({})
  const chip = 'road-label pointer-events-none absolute left-0 top-0 whitespace-nowrap rounded-road px-2 py-1 font-road'
  useEffect(() => {
    store.getState().setDuration(scene.duration_s)
    store.getState().setCamera('orbit')
    store.getState().jumpTo(t)
  }, [store, scene.duration_s, t])
  return (
    <ReplayContext.Provider value={store}>
      <div className="relative h-full overflow-hidden">
        <ReplayCanvas scene={{ ...scene, signals: [] }} compact tone="asphalt" extras={(
          <>
            <HeroCamera scene={scene} t={t} insets={insets} frozen={dragging} />
            <Overlay scene={scene} t={t} els={els} onDrag={onDrag}
                     onDragging={(on) => { setDragging(on); if (!on) onDragEnd() }} />
          </>
        )} />
        <span ref={(e) => { els.current.a = e }} className={`${chip} bg-road-a text-white`} style={{ visibility: 'hidden' }}>A, oncoming</span>
        <span ref={(e) => { els.current.b = e }} className={`${chip} bg-road-b text-white`} style={{ visibility: 'hidden' }}>B, turning left</span>
        <span ref={(e) => { els.current.gap = e }} className={`${chip} bg-road-page text-road-ink`} style={{ visibility: 'hidden' }}>{gapText}</span>
      </div>
    </ReplayContext.Provider>
  )
}
