import { render, screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { MeasuredRow, ProductWindow, SectionMarker } from './system'

describe('the system layer', () => {
  it('SectionMarker: a mono "// 01 · NAME" line with a dashed rule to the edge', () => {
    const { container } = render(<SectionMarker n={1} label="Thesis" />)
    expect(screen.getByText('// 01 · THESIS')).toHaveClass('font-mono')
    expect(container.querySelector('[data-rule]')).toHaveClass('border-dashed')
  })

  it('MeasuredRow: mono label, a big numeral with its unit, a blunt footnote, MEASURED/CITED and the source link', () => {
    render(<MeasuredRow label="Speed · known geometry" value="13" unit="%" kind="measured"
                        footnote="median own-speed error with the true camera calibration" href="https://example.test/README.md#x" />)
    const row = screen.getByRole('group', { name: /Speed · known geometry/ })
    expect(within(row).getByText('13')).toBeInTheDocument()
    expect(within(row).getByText('%')).toBeInTheDocument()
    expect(within(row).getByText('MEASURED')).toBeInTheDocument()
    expect(within(row).getByRole('link', { name: /source/i })).toHaveAttribute('href', 'https://example.test/README.md#x')
  })

  it('ProductWindow: a request pill above a window titled like the app, with real content inside', () => {
    render(<ProductWindow request="Show me what happened." title="crashlens · case 03 · left turn" backdrop="/x.jpg"><p>inside</p></ProductWindow>)
    expect(screen.getByText('Show me what happened.')).toBeInTheDocument()
    const win = screen.getByRole('figure', { name: 'crashlens · case 03 · left turn' })
    expect(within(win).getByText('inside')).toBeInTheDocument()
  })
})
