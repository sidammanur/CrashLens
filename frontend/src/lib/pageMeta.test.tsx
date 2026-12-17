import { render } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { usePageMeta } from './pageMeta'

function Page({ title, description }: { title: string; description: string }) {
  usePageMeta(title, description)
  return null
}

describe('usePageMeta', () => {
  it('sets the page title and its meta description (creating the tag if missing)', () => {
    render(<Page title="How CrashLens works" description="From one dashcam clip to a cited answer." />)
    expect(document.title).toBe('How CrashLens works · CrashLens')
    expect(document.querySelector('meta[name="description"]')?.getAttribute('content')).toBe('From one dashcam clip to a cited answer.')
  })
})
