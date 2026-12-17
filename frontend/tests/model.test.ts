import { expect, test } from 'vitest'
import { describe, summarize, type Entry } from '../src/model'

const plan: Entry = {
  sequence: 1, kind: 'planned', position: [0,0], obstacle: null,
  path: [[0,0],[1,0],[2,0]], error: null,
}
const move: Entry = { ...plan, sequence: 2, kind: 'moved', position: [1,0], path: [] }

test('the trail and remaining path meet at the robot', () => {
  const result = summarize([plan, move], [[0,0]])
  expect(result.trail).toEqual([[0,0],[1,0]])
  expect(result.route).toEqual([[1,0],[2,0]])
})

test('a new wall hides the invalid route until replanning', () => {
  const walls = [[1,0]]
  expect(summarize([plan], walls)).toMatchObject({ stale: true, route: [] })
  const replacement: Entry = { ...plan, kind: 'replanned',
    path: [[0,0],[0,1],[1,1],[2,1],[2,0]] }
  const result = summarize([plan, {...plan, kind:'replanning', path:[]}, replacement], walls)
  expect(result).toMatchObject({ replans: 1, stale: false, route: replacement.path })
})

test('failure preserves history and clears the route', () => {
  const failed = {...move, kind:'failed', error:'NO_PATH'}
  expect(summarize([plan, move, failed], [])).toMatchObject({ route: [], trail:[[0,0],[1,0]] })
  expect(describe(failed)).toContain('不可达')
})

test('cancel removes the active route', () => {
  expect(summarize([plan, {...move, kind:'cancelled'}], []).route).toEqual([])
})
