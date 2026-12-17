import { createContext, useContext } from 'react'
import { createStore, useStore, type StoreApi } from 'zustand'

export type CameraMode = 'top' | 'chase' | 'driverA' | 'driverB' | 'orbit'
export const SPEEDS = [0.25, 0.5, 1] as const

interface ReplayState {
  t: number
  duration: number
  playing: boolean
  speed: number
  camera: CameraMode
  setDuration: (d: number) => void
  seek: (t: number) => void
  /** Jump to a moment and pause (used by "Jump to moment"). */
  jumpTo: (t: number) => void
  play: () => void
  pause: () => void
  toggle: () => void
  setSpeed: (s: number) => void
  setCamera: (c: CameraMode) => void
  /** Advance by dt real seconds (scaled by speed); stops at the end. */
  advance: (dt: number) => void
}

const clamp = (v: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, v))

/** A replay clock. The app has one (the results page); each sample viewer makes its own, so two viewers on one page
 * (the landing's hero and its rule panel) never drive each other. */
export const createReplayStore = (): StoreApi<ReplayState> => createStore<ReplayState>()((set, get) => ({
  t: 0,
  duration: 0,
  playing: false,
  speed: 1,
  camera: 'top',
  setDuration: (duration) => set({ duration, t: 0, playing: false }),
  seek: (t) => set({ t: clamp(t, 0, get().duration) }),
  jumpTo: (t) => set({ t: clamp(t, 0, get().duration), playing: false }),
  play: () => {
    const { t, duration } = get()
    set({ playing: duration > 0, t: t >= duration ? 0 : t })
  },
  pause: () => set({ playing: false }),
  toggle: () => (get().playing ? get().pause() : get().play()),
  setSpeed: (speed) => set({ speed }),
  setCamera: (camera) => set({ camera }),
  advance: (dt) => {
    const { t, duration, speed, playing } = get()
    if (!playing) return
    const next = t + dt * speed
    if (next >= duration) set({ t: duration, playing: false })
    else set({ t: next })
  },
}))

const globalStore = createReplayStore()

/** The clock the components below read; the global one unless a viewer provides its own. */
export const ReplayContext = createContext<StoreApi<ReplayState>>(globalStore)

/** The current clock's store, for imperative reads and actions (getState) inside a viewer. */
export const useReplayApi = (): StoreApi<ReplayState> => useContext(ReplayContext)

export function useReplay(): ReplayState
export function useReplay<T>(selector: (s: ReplayState) => T): T
export function useReplay<T>(selector?: (s: ReplayState) => T): T | ReplayState {
  const store = useContext(ReplayContext)
  return useStore(store, (selector ?? ((s: ReplayState) => s)) as (s: ReplayState) => T | ReplayState)
}
/** The global clock, for code outside React and the existing tests. */
useReplay.getState = globalStore.getState
useReplay.setState = globalStore.setState
useReplay.subscribe = globalStore.subscribe
