import { describe, expect, it } from 'vitest'
import { keyNumbers, resultMoment } from './keyNumbers'
import ltScene from '../../public/samples/left-turn/scene.json'
import ltVerdict from '../../public/samples/left-turn/verdict.json'
import reScene from '../../public/samples/rear-end/scene.json'
import reVerdict from '../../public/samples/rear-end/verdict.json'

const DATA = { 'left-turn': { 'verdict.json': ltVerdict, 'scene.json': ltScene }, 'rear-end': { 'verdict.json': reVerdict, 'scene.json': reScene } }
const load = (slug: keyof typeof DATA, f: 'verdict.json' | 'scene.json') => DATA[slug][f] as never

describe('the four numbers under the result', () => {
  it('left turn: the gap with its error, the distance, both speeds as B turned (the demo clip, real run)', () => {
    const v = load('left-turn', 'verdict.json'), s = load('left-turn', 'scene.json')
    expect(resultMoment(v, s)).toEqual({ t: 3.4, factId: 'F6' })
    expect(keyNumbers(v, s)).toEqual([
      { value: '1.75 s', label: 'Gap when B turned', sub: 'give or take 0.32' },
      { value: '100 ft', label: 'How far off A was', sub: 'at that moment' },
      { value: '39 mph', label: 'Driver A', sub: 'as B turned' },
      { value: '11 mph', label: 'Driver B', sub: 'as B turned' },
    ])
  })
  it('no verdict: speeds just before the crash and the closing speed', () => {
    const v = load('rear-end', 'verdict.json'), s = load('rear-end', 'scene.json')
    const n = keyNumbers(v, s)
    expect(n.map((x) => x.label)).toEqual(['Driver A', 'Driver B', 'Closing speed'])
    expect(n[0].sub).toMatch(/just before the crash|assumed/)
  })
})
