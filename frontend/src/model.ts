export type Cell = [number, number]
export type Entry = {
  sequence: number
  kind: string
  position: Cell
  path: Cell[]
  obstacle: Cell | null
  error: string | null
}
export type Snapshot = {
  plan: Cell[]
  index: number
  mode: 'rules' | 'ollama' | null
  task_id: string
  state: 'running' | 'paused' | 'completed' | 'failed' | 'cancelled'
  position: Cell
  goal: Cell
  width: number
  height: number
  obstacles: Cell[]
  map_version: number
  events: Entry[]
}

export const scenario = {
  width: 16, height: 10, start: [1, 7], goal: [14, 2],
  obstacles: [[2,1],[3,1],[3,2],[3,3],[3,4],[1,5],[2,5],
    [5,6],[5,7],[5,8],[6,6],[7,6],[7,3],[7,4],[8,3],[9,3],
    [10,1],[10,2],[10,5],[10,6],[10,7],[11,7],[12,7],
    [13,4],[14,4],[13,5],[8,8]],
}

export function summarize(events: Entry[], walls: number[][]) {
  const trail: Cell[] = []
  let path: Cell[] = []
  let index = 0
  let replans = 0
  for (const e of events) {
    if (e.kind === 'planned' && !trail.length) trail.push(e.position)
    if (e.kind === 'replanning') replans++
    if (e.path.length && e.kind !== 'navigate') {
      path = e.path
      index = 0
    }
    if (e.kind === 'moved') {
      trail.push(e.position)
      index++
    }
    if (e.kind === 'failed' || e.kind === 'cancelled') path = []
  }
  const blocked = new Set(walls.map(String))
  const remaining = path.slice(index)
  const stale = remaining.some(p => blocked.has(String(p)))
  return { trail, replans, stale, route: stale ? [] : remaining }
}

const names: Record<string, string> = {
  planned: '初始路径已生成', moved: '移动至', obstacle_added: '新增障碍',
  replanning: '路径受阻，重新搜索', replanned: '新路径已生成',
  completed: '已抵达目标', paused: '任务已暂停', resumed: '任务已恢复',
  cancelled: '任务已取消', failed: '执行失败',
}
export function describe(e: Entry) {
  if (e.kind === 'navigate') return 'navigate → (' + e.path[0].join(', ') + ')'
  if (e.kind === 'waypoint') return '已抵达中间站 (' + e.position.join(', ') + ')'
  if (e.error === 'NO_PATH') return '目标不可达，请重置地图'
  if (e.error === 'REPLAN_LIMIT') return '已达重规划上限'
  const detail = e.path.length ? ' · ' + (e.path.length - 1) + ' 步'
    : e.error ? ' · ' + e.error : '  (' + (e.obstacle ?? e.position).join(', ') + ')'
  return (names[e.kind] ?? e.kind) + detail
}

export async function request(suffix: string, body?: object): Promise<Snapshot> {
  const response = await fetch('/api/v1/tasks' + suffix, {
    method: body ? 'POST' : 'GET',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(suffix === '/agent' ? 55000 : 8000),
  })
  if (!response.ok) {
    if (suffix === '/agent' && response.status === 422)
      throw new Error('计划无效，请使用补给站、充电站或可通行坐标，最多 8 站')
    if (response.status === 503) throw new Error('本机模型不可用，请检查配置或选择离线规则')
    const errors: Record<number, string> = {
      404: '任务已失效，请重置地图', 409: '任务已结束，请重置地图',
      422: '该位置无法放置障碍',
    }
    throw new Error(errors[response.status] ?? '无法连接 API，请检查后端服务')
  }
  return response.json()
}

export function connectTask(taskId: string, onSnapshot: (snapshot: Snapshot) => void,
                            onError: () => void): WebSocket {
  const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
  const socket = new WebSocket(protocol + '//' + location.host + '/api/v1/tasks/' + taskId + '/stream')
  socket.onmessage = event => {
    try { onSnapshot(JSON.parse(event.data) as Snapshot) } catch { onError() }
  }
  socket.onerror = onError
  return socket
}
