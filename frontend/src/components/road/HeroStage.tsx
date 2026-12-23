import { useThree } from '@react-three/fiber'
import { useEffect, useState } from 'react'
import { createReplayStore, ReplayContext } from '../../store'
import { poseAt, toThree } from '../../lib/track'
import type { Scene } from '../../types'
import { ReplayCanvas } from '../ReplayCanvas'

/** A fixed view from above at an angle, centred between car B and car A at the farthest gap where the rule still
 * applies (`farY`, scene meters), so the oncoming car stays in frame while the visitor drags. Orbiting is off. */
function HeroCamera({ scene, t, farY }: { scene: Scene; t: number; farY: number }) {
  const camera = useThree((s) => s.camera)
  const controls = useThree((s) => s.controls) as { enabled: boolean; target: { set: (x: number, y: number, z: number) => void }; update: () => void } | null
  useEffect(() => {
    const b = scene.vehicles.find((v) => v.id === 'B')
    if (!b) return
    const pb = poseAt(b.track, t)
    const cy = (pb.y + farY) / 2
    const [tx, , tz] = toThree(pb.x, cy)
    const span = Math.abs(pb.y - farY) * 1.15 // a margin, so car A at the farthest applying gap stays in frame
    camera.position.set(tx + span * 0.75, span * 0.7, tz + span * 0.35)
    camera.lookAt(tx, 0, tz)
    if (controls) { controls.enabled = false; controls.target.set(tx, 0, tz); controls.update() }
  }, [camera, controls, scene, t, farY])
  return null
}

/** The hero's 3D: the scene paused at the moment the gap was measured. Its own clock. */
export default function HeroStage({ scene, t, farY }: { scene: Scene; t: number; farY: number }) {
  const [store] = useState(createReplayStore)
  useEffect(() => {
    store.getState().setDuration(scene.duration_s)
    store.getState().setCamera('orbit')
    store.getState().jumpTo(t)
  }, [store, scene.duration_s, t])
  return (
    <ReplayContext.Provider value={store}>
      <ReplayCanvas scene={{ ...scene, signals: [] }} compact extras={<HeroCamera scene={scene} t={t} farY={farY} />} />
    </ReplayContext.Provider>
  )
}
