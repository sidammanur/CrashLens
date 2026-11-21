import { describe, expect, it } from 'vitest'
import { MAX_UPLOAD_BYTES, validateFile } from './upload'

describe('validateFile', () => {
  it('accepts mp4 and mov (any case)', () => {
    expect(validateFile({ name: 'a.mp4', size: 10 })).toBeNull()
    expect(validateFile({ name: 'A.MOV', size: 10 })).toBeNull()
  })
  it('rejects other types, empty and oversize files', () => {
    expect(validateFile({ name: 'a.avi', size: 10 })).toMatch(/mp4/)
    expect(validateFile({ name: 'a.mp4', size: 0 })).toMatch(/empty/)
    expect(validateFile({ name: 'a.mp4', size: MAX_UPLOAD_BYTES + 1 })).toMatch(/200 MB/)
  })
})
