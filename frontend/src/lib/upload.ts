export const MAX_UPLOAD_BYTES = 200 * 1024 * 1024
export const ACCEPT = '.mp4,.mov,video/mp4,video/quicktime'

/** Client-side pre-check; the server re-validates everything. Returns an error message or null. */
export function validateFile(file: { name: string; size: number }): string | null {
  if (!/\.(mp4|mov)$/i.test(file.name)) return 'Only .mp4 and .mov files are accepted.'
  if (file.size === 0) return 'That file is empty.'
  if (file.size > MAX_UPLOAD_BYTES) {
    return `That file is ${(file.size / 1024 / 1024).toFixed(0)} MB; the limit is 200 MB.`
  }
  return null
}
