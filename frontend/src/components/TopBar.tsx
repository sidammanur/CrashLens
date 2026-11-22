import { useRef } from 'react'
import { ACCEPT } from '../lib/upload'

/** Persistent top bar on every case page: back to the start, and a one-click way to upload another video. */
export function TopBar({ onHome, onPick }: { onHome: () => void; onPick: (file: File) => void }) {
  const picker = useRef<HTMLInputElement>(null)
  return (
    <div className="sticky top-0 z-30 border-b border-slate-800 bg-slate-950">
      <div className="mx-auto flex max-w-[1600px] items-center justify-between gap-4 px-4 py-2.5 lg:px-6">
        <button type="button" onClick={onHome} className="text-xs font-semibold uppercase tracking-[0.2em] text-amber-400 hover:text-amber-300">
          CrashLens
        </button>
        <div className="flex items-center gap-3">
          <span className="hidden text-xs text-slate-500 sm:inline">or drop a video anywhere</span>
          <input
            ref={picker} type="file" accept={ACCEPT} className="sr-only" aria-label="Choose a video to upload" tabIndex={-1}
            onChange={(e) => { const f = e.target.files?.[0]; if (f) onPick(f); e.target.value = '' }}
          />
          <button
            type="button" onClick={() => picker.current?.click()}
            className="rounded bg-amber-400 px-3 py-1.5 text-sm font-semibold text-slate-950 hover:bg-amber-300"
          >
            Upload a video
          </button>
        </div>
      </div>
    </div>
  )
}
