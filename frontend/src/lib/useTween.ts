import { useEffect, useRef, useState } from 'react'

const easeOutCubic = (x: number) => 1 - Math.pow(1 - x, 3)

/** Animates toward `target` over `ms` whenever it changes. Starts at the target (no intro animation). */
export function useTween(target: number, ms = 800): number {
  const [value, setValue] = useState(target)
  const current = useRef(target)
  useEffect(() => {
    const from = current.current
    if (from === target) return
    const start = performance.now()
    let raf = 0
    const step = (now: number) => {
      const k = Math.min(1, (now - start) / ms)
      current.current = from + (target - from) * easeOutCubic(k)
      setValue(current.current)
      if (k < 1) raf = requestAnimationFrame(step)
    }
    raf = requestAnimationFrame(step)
    return () => cancelAnimationFrame(raf)
  }, [target, ms])
  return value
}
