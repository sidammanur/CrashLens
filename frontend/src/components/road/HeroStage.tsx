import { useEffect, useState } from 'react'
import { createReplayStore, ReplayContext } from '../../store'
import type { Scene } from '../../types'
import { ReplayCanvas } from '../ReplayCanvas'

/** The hero's 3D: the scene paused at the moment the gap was measured, seen from above at an angle. Its own clock. */
export default function HeroStage({ scene, t }: { scene: Scene; t: number }) {
  const [store] = useState(createReplayStore)
  useEffect(() => {
    store.getState().setDuration(scene.duration_s)
    store.getState().setCamera('orbit')
    store.getState().jumpTo(t)
  }, [store, scene.duration_s, t])
  return (
    <ReplayContext.Provider value={store}>
      <ReplayCanvas scene={scene} compact />
    </ReplayContext.Provider>
  )
}
