import { useEffect } from 'react'
import { useReplay } from '../store'

/** While `playing`, advances t from a requestAnimationFrame loop. */
export function usePlaybackLoop(): void {
  const playing = useReplay((s) => s.playing)
  useEffect(() => {
    if (!playing) return
    let last = performance.now()
    let raf = 0
    const frame = (now: number) => {
      useReplay.getState().advance((now - last) / 1000)
      last = now
      if (useReplay.getState().playing) raf = requestAnimationFrame(frame)
    }
    raf = requestAnimationFrame(frame)
    return () => cancelAnimationFrame(raf)
  }, [playing])
}
