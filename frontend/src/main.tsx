import { useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { Activity, Blocks, Box, Check, Crosshair, Flag, Layers3, ListTree, MapPin, MousePointer2, Pause, Play, RotateCcw, Route, SkipForward, Square, Terminal, Zap } from 'lucide-react'
import { connectTask, describe, request, scenario, summarize, type Cell, type Snapshot } from './model'
import './style.css'

const points = (cells: Cell[]) => cells.map(([x,y]) => [x + .5, y + .5].join(',')).join(' ')
const coordinate = (p: number[]) => '(' + p.join(', ') + ')'
const states = { running: '待命', paused: '已暂停', failed: '任务失败', completed: '已完成', cancelled: '已取消' }

function Console() {
  const [text, setText] = useState('先去补给站，然后返回充电站')
  const [mode, setMode] = useState('rules')
  const [warning, setWarning] = useState('')
  const [task, setTask] = useState<Snapshot>()
  const [auto, setAuto] = useState(false)
  const [speed, setSpeed] = useState(1)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const locked = useRef(false)
  const socket = useRef<WebSocket | undefined>(undefined)
  const log = useRef<HTMLDivElement>(null)
  const map = task ?? scenario
  const pos = task?.position ?? scenario.start
  const events = task?.events ?? []
  const {route, trail, replans, stale} = summarize(events, map.obstacles)
  const active = task?.state === 'running' || task?.state === 'paused'
  const playing = auto && task?.state === 'running'
  const status = error ? '待同步' : playing ? '执行中' : task ? states[task.state] : '连接中'
  const disabled = busy || !active || Boolean(error)

  async function send(action: string, cell?: Cell) {
    if (locked.current) return
    locked.current = true
    setBusy(true)
    setWarning('')
    const id = '/' + task?.task_id
    try {
      const {width,height,obstacles} = map
      const next = action === 'agent' ? await request('/agent', {width,height,obstacles,start:pos,text,mode})
        : action === 'reset' ? await request('', scenario)
        : action === 'sync' ? await request(id)
        : cell ? await request(id + '/obstacles', {cell})
        : await request(id + '/controls', {action})
      setTask(next)
      setError('')
      if (next.state !== 'running' || action === 'reset') setAuto(false)
      else if (action === 'resume') setAuto(true)
    } catch (e) {
      setAuto(false)
      if (action === 'agent') {
        setWarning(e instanceof Error && e.name === 'Error' ? e.message : '生成失败，请检查后端')
        return
      }
      setError(e instanceof Error && e.name === 'Error' ? e.message : '请求中断，请同步状态后继续')
    } finally {
      locked.current = false
      setBusy(false)
    }
  }

  useEffect(() => { void send('reset') }, [])
  useEffect(() => {
    socket.current?.close()
    if (!task?.task_id) return
    const next = connectTask(task.task_id, snapshot => setTask(snapshot), () => {})
    socket.current = next
    return () => next.close()
  }, [task?.task_id])
  useEffect(() => {
    if (!playing || busy) return
    const timer = window.setTimeout(() => void send('step'), 650 / speed)
    return () => clearTimeout(timer)
  }, [playing, busy, speed, task])
  useEffect(() => {
    if (log.current) log.current.scrollTop = log.current.scrollHeight
  }, [task])

  function toggle() {
    if (playing) void send('pause')
    else if (task?.state === 'paused') void send('resume')
    else setAuto(true)
  }

  return <main>
    <header>
      <div className="brand"><span><Layers3/></span>AURA<b>AGENT</b></div>
      <div className="online" data-ok={!!task && !error}><i/>{error ? 'API 异常' : task ? 'API 已连接' : '正在连接'}</div>
    </header>
    <div className="title"><div><small>ROBOTICS / SIMULATION</small><h1>机器人模拟控制台</h1></div>
      <button onClick={() => send('reset')} disabled={busy}><RotateCcw/>重置地图</button>
    </div>
    {error && <div role="alert">{error}<button disabled={busy} onClick={() => send(task ? 'sync' : 'reset')}>{task ? '同步状态' : '重试'}</button></div>}
    <section className="agent">
      <form onSubmit={e=>{e.preventDefault(); void send('agent')}}>
        <select aria-label="规划模式" value={mode} onChange={e=>setMode(e.target.value)} disabled={busy}>
          <option value="rules">离线规则</option><option value="ollama">本机 Ollama</option>
        </select>
        <input aria-label="任务指令" value={text} maxLength={300} disabled={busy}
          onChange={e=>setText(e.target.value)} placeholder="去 (4, 2)，再去补给站"/>
        <button disabled={busy || playing || !task || !!error || !text.trim()}>生成计划</button>
      </form>
      {warning && <div role="alert">{warning}。原任务保留。</div>}
      {task?.mode ? <div className="plan">{task.mode === 'rules' ? '规则' : 'Ollama'} · 当前计划
        {task.plan.map((p,i)=><code key={i} aria-current={i===task.index ? 'step' : undefined}>
          {i+1} · {coordinate(p)}</code>)}</div>
        : <p>从当前位置生成新任务，保留地图。核对计划后点击开始。</p>}
    </section>
    <div className="layout">
      <section className="world">
        <div className="heading"><h2><Crosshair/>网格地图</h2><code>{map.width} × {map.height}　/　V{task?.map_version ?? 0}</code></div>
        <div className="board">
          {Array.from({length: map.width * map.height}, (_,n) => {
            const cell: Cell = [n % map.width, Math.floor(n / map.width)]
            const wall = map.obstacles.some(p => String(p) === String(cell))
            const goal = String(cell) === String(map.goal)
            const robot = String(cell) === String(pos)
            const name = wall ? '障碍' : robot ? '机器人' : goal ? '目标' : '添加障碍'
            return <button key={n} aria-label={name + coordinate(cell)} title={name + coordinate(cell)}
              className={wall ? 'wall' : goal ? 'goal' : ''}
              disabled={disabled || wall || goal || robot} onClick={() => send('obstacle', cell)}>
              {goal && <Flag/>}
            </button>
          })}
          <svg viewBox="0 0 16 10" className="paths" aria-hidden="true">
            <polyline points={points(trail)} stroke="#53768d" strokeWidth=".085"/>
            <polyline points={points(route)} stroke="#45e6d4" strokeWidth=".075" strokeDasharray=".13 .15"/>
          </svg>
          <div className="robot" style={{transform:'translate(' + pos[0]*100 + '%, ' + pos[1]*100 + '%)'}}>
            <span>{task?.state === 'completed' ? <Check/> : <Box/>}</span>
          </div>
        </div>
        <div className="legend"><span><i/>机器人</span><span><i/>目标</span><span><i/>障碍</span><span><i/>A* 路径</span></div>
        <div className="controls">
          <button className="primary" onClick={toggle} disabled={disabled}>
            {playing ? <Pause/> : <Play/>}{playing ? '暂停' : task?.state === 'paused' ? '继续' : '开始'}
          </button>
          <button onClick={() => send('step')} disabled={disabled || playing || task?.state === 'paused'}><SkipForward/>单步</button>
          <button onClick={() => send('cancel')} disabled={disabled}><Square/>取消</button>
          <select aria-label="播放速度" value={speed} onChange={e=>setSpeed(Number(e.target.value))}>
            {[.5,1,2,4].map(n=><option key={n} value={n}>{n}×</option>)}
          </select>
        </div>
        <p><MousePointer2/>{stale ? '路径受阻，下一步将重新规划' : active ? '点击空格添加障碍，观察机器人如何绕行。' : '重置地图可开始新任务。'}</p>
      </section>
      <aside>
        <section>
          <div className="heading"><h2><Activity/>任务状态</h2><strong data-state={task?.state} role="status">{status}</strong></div>
          <div className="locations"><span><MapPin/>当前位置</span><code>{coordinate(pos)}</code><span><Flag/>目标位置</span><code>{coordinate(map.goal)}</code></div>
          <div className="metrics">{[
            [<Route/>, '剩余路径', route.length ? route.length-1 : '—'],
            [<Zap/>, '移动步数', Math.max(0,trail.length-1)],
            [<Blocks/>, '重规划', replans],
          ].map(([icon,label,value])=><div key={String(label)}><span>{icon}{label}</span><b>{value}</b></div>)}</div>
        </section>
        <section className="logs">
          <div className="heading"><h2><Terminal/>执行日志</h2><code><ListTree/> {events.length}</code></div>
          <div ref={log} className="stream" role="log">
            {events.map(e=><div key={e.sequence} data-kind={e.kind}>
              <code>{String(e.sequence).padStart(3,'0')}</code>{describe(e)}
            </div>)}
          </div>
        </section>
      </aside>
    </div>
  </main>
}

createRoot(document.getElementById('root')!).render(<Console/>)
