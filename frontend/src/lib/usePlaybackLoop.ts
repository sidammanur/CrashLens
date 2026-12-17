import { useEffect } from 'react'
import { useReplay, useReplayApi } from '../store'

/** While `playing`, advances t from a requestAnimationFrame loop. */
export function usePlaybackLoop(): void {
  const playing = useReplay((s) => s.playing)
  const replay = useReplayApi()
  useEffect(() => {
    if (!playing) return
    let last = performance.now()
    let raf = 0
    const frame = (now: number) => {
      replay.getState().advance((now - last) / 1000)
      last = now
      if (replay.getState().playing) raf = requestAnimationFrame(frame)
    }
    raf = requestAnimationFrame(frame)
    return () => cancelAnimationFrame(raf)
  }, [playing, replay])
}
