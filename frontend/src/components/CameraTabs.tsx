import { useReplay } from '../store'
import { CAMERA_MODES } from './cameraModes'
import { Segmented } from './ui'

/** The replay's camera choice: the frosted segmented control over the scene (a radio group, one tab stop, arrow keys). */
export function CameraTabs({ className = '' }: { className?: string }) {
  const camera = useReplay((s) => s.camera)
  const setCamera = useReplay((s) => s.setCamera)
  return <Segmented label="Camera" options={CAMERA_MODES} value={camera} onChange={setCamera} className={className} />
}
