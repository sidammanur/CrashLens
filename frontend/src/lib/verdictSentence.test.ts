import { describe, expect, it } from 'vitest'
import { verdictSentence } from './verdictSentence'

describe('verdictSentence: the verdict as one sentence, never more certain than it is', () => {
  it('no split: says there is no verdict', () => {
    expect(verdictSentence(null, null, 'normal')).toEqual({ sentence: 'No verdict. The evidence isn’t strong enough to decide.', range: null })
  })
  it('a wide range: "mostly at fault" with the range beside it', () => {
    expect(verdictSentence({ A: 0, B: 1 }, { A: [0, 0.2018], B: [0.7982, 1] }, 'normal')) // the hero's real range
      .toEqual({ sentence: 'Driver B is mostly at fault.', range: 'B 80–100 %' })
  })
  it('low confidence: "probably", said in words, and no single number', () => {
    expect(verdictSentence({ A: 0, B: 1 }, { A: [0, 0.5], B: [0.5, 1] }, 'low'))
      .toEqual({ sentence: 'Driver B is probably mostly at fault. Low confidence.', range: 'B 50–100 %' })
  })
  it('a narrow range at normal confidence: the share', () => {
    expect(verdictSentence({ A: 0.3, B: 0.7 }, { A: [0.25, 0.35], B: [0.65, 0.75] }, 'normal'))
      .toEqual({ sentence: 'Driver B is 70 % at fault.', range: 'B 65–75 %' })
  })
})
