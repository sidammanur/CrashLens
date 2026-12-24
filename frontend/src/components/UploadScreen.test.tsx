import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { resetVehicleTypesCache } from '../lib/vehicleTypes'
import { UploadScreen } from './UploadScreen'

class FakeXHR {
  static last: FakeXHR
  upload: { onprogress: ((e: { lengthComputable: boolean; loaded: number; total: number }) => void) | null } = { onprogress: null }
  onload: (() => void) | null = null
  onerror: (() => void) | null = null
  status = 0
  statusText = ''
  responseText = ''
  method = ''
  url = ''
  body: FormData | null = null
  constructor() { FakeXHR.last = this }
  open(m: string, u: string) { this.method = m; this.url = u }
  send(b: FormData) { this.body = b }
  reply(status: number, body: unknown) { this.status = status; this.responseText = JSON.stringify(body); this.onload?.() }
}

beforeEach(() => {
  resetVehicleTypesCache()
  vi.stubGlobal('XMLHttpRequest', FakeXHR)
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (url) =>
    new Response(String(url).endsWith('/vehicle-types') ? JSON.stringify(TYPES) : '[]', { status: 200 }))
})
afterEach(() => { vi.unstubAllGlobals(); vi.restoreAllMocks() })

const TYPES = [
  { id: 'compact_sedan', label: 'Compact / sedan', length_m: 4.5, width_m: 1.8, height_m: 1.45, model: 'sedan.glb', articulated: false },
  { id: 'semi_trailer', label: 'Semi with trailer', length_m: 21, width_m: 2.59, height_m: 4.1, model: 'semi_trailer.glb', articulated: true },
]
const pick = (file: File) => fireEvent.change(screen.getByLabelText(/Choose a file|drop/i, { selector: 'input' }), { target: { files: [file] } })
const clip = () => new File([new Uint8Array(100)], 'crash.mp4', { type: 'video/mp4' })

describe('UploadScreen', () => {
  it('starts as a drop area and nothing else; a wrong file type is refused there', () => {
    render(<UploadScreen onUploaded={vi.fn()} onOpen={vi.fn()} />)
    expect(screen.queryByRole('button', { name: 'Upload and analyze' })).toBeNull()
    expect(screen.queryByRole('combobox')).toBeNull() // no questions yet
    pick(new File(['x'], 'clip.avi'))
    expect(screen.getByRole('alert')).toHaveTextContent(/\.mp4 and \.mov/)
    expect(screen.queryByRole('button', { name: 'Upload and analyze' })).toBeNull()
  })

  it('then asks three questions at a time, all pre-filled, with the next group on request', () => {
    render(<UploadScreen onUploaded={vi.fn()} onOpen={vi.fn()} />)
    pick(clip())
    expect(document.querySelectorAll('fieldset:not([hidden])')).toHaveLength(1)
    expect(screen.getByRole('group', { name: /About the crash/ })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Upload and analyze' })).toBeEnabled()
    fireEvent.click(screen.getByRole('button', { name: 'More questions' }))
    expect(screen.getByRole('group', { name: /The camera car/ })).toBeInTheDocument()
  })

  it('submits the form fields, shows progress and the SHA-256, then navigates', async () => {
    const onUploaded = vi.fn()
    render(<UploadScreen onUploaded={onUploaded} onOpen={vi.fn()} />)
    pick(clip())
    fireEvent.change(screen.getByLabelText('Which vehicle is yours?'), { target: { value: 'B' } })
    fireEvent.change(screen.getByLabelText('Where did it happen?'), { target: { value: 'parking_lot' } })
    fireEvent.change(screen.getByLabelText(/What happened, in your words\?/), { target: { value: 'rear ended' } })
    fireEvent.change(screen.getByLabelText(/Posted limit/), { target: { value: '35' } })
    await screen.findByRole('option', { name: 'Semi with trailer', hidden: true })  // the list comes from the backend config
    fireEvent.change(screen.getByLabelText('Camera vehicle type'), { target: { value: 'semi_trailer' } })
    fireEvent.click(screen.getByRole('button', { name: 'Upload and analyze' }))

    const xhr = FakeXHR.last
    expect(xhr.method).toBe('POST')
    expect(xhr.url).toBe('/api/cases')
    expect(Object.fromEntries([...xhr.body!.entries()].filter(([k]) => k !== 'video'))).toEqual({
      location_type: 'parking_lot', user_vehicle: 'B', description: 'rear ended', posted_limit_mph: '35', vehicle_type: 'semi_trailer',
      camera_facing: 'front', camera_type: 'dashcam', camera_car_involved: 'yes',
    })
    expect((xhr.body!.get('video') as File).name).toBe('crash.mp4')

    fireEvent.change(screen.getByRole('button', { name: 'Upload and analyze' }), {})
    xhr.upload.onprogress?.({ lengthComputable: true, loaded: 50, total: 100 })
    expect(await screen.findByRole('progressbar', { name: 'Upload progress' })).toHaveAttribute('aria-valuenow', '50')

    xhr.reply(201, { case_id: 'abc', evidence_sha256: 'a'.repeat(64), received_at: 'x' })
    expect(await screen.findByText('a'.repeat(64))).toBeInTheDocument()
    await waitFor(() => expect(onUploaded).toHaveBeenCalledWith('abc'), { timeout: 3000 })
  })

  it('shows the server error and lets the user retry', async () => {
    render(<UploadScreen onUploaded={vi.fn()} onOpen={vi.fn()} />)
    pick(clip())
    fireEvent.click(screen.getByRole('button', { name: 'Upload and analyze' }))
    FakeXHR.last.reply(400, { detail: 'No pictures could be read from this file; it may be damaged.' })
    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent('No pictures could be read from this file')
    expect(alert).not.toHaveTextContent('400')
    expect(screen.getByRole('button', { name: 'Upload and analyze' })).toBeEnabled()
  })

  it('sends a rear-facing camera answer and shows the refusal', async () => {
    render(<UploadScreen onUploaded={vi.fn()} onOpen={vi.fn()} />)
    pick(clip())
    fireEvent.change(screen.getByLabelText('Which way does the camera face?'), { target: { value: 'rear' } })
    fireEvent.click(screen.getByRole('button', { name: 'Upload and analyze' }))
    expect(FakeXHR.last.body!.get('camera_facing')).toBe('rear')
    FakeXHR.last.reply(422, { detail: "Rear-facing camera footage isn't supported yet" })
    expect(await screen.findByRole('alert')).toHaveTextContent("Rear-facing camera footage isn't supported yet")
  })
})
