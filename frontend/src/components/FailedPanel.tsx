interface Props {
  message: string
  onHome: () => void
  /** 'calibrate': detections exist, redo the calibration; 'impact': analysis exists, pick the impact again;
   *  'reingest': analysis must be redone. */
  retry: 'calibrate' | 'impact' | 'reingest' | null
  onRetry: () => void
  retryError?: string | null
}

export function FailedPanel({ message, onHome, retry, onRetry, retryError }: Props) {
  return (
    <section role="alert" className="max-w-xl space-y-3 rounded border border-red-800 bg-red-950/50 p-4 text-red-200">
      <p className="font-medium">{message}</p>
      <p className="text-sm text-red-300/80">
        The file was kept as received (its hash is above). {retry === 'calibrate'
          ? 'Check that the four corners sit on one lane’s lines and that the other vehicle is tapped.'
          : 'Try a different export of the clip, or trim it to the crash.'}
      </p>
      {retry && (
        <button type="button" onClick={onRetry} className="mr-2 rounded-sm bg-amber-400 px-3 py-1.5 text-sm font-semibold text-slate-950">
          {retry === 'calibrate' ? 'Adjust the calibration' : retry === 'impact' ? 'Pick the impact time again' : 'Retry analysis'}
        </button>
      )}
      {retryError && <p className="text-sm">{retryError}</p>}
      <button type="button" onClick={onHome} className="rounded-sm border border-red-700 px-3 py-1.5 text-sm hover:bg-red-900/40">
        Upload another video
      </button>
    </section>
  )
}
