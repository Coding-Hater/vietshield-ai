import { Icon } from './Tools'
import { useEffect, useState } from 'react'
import Workspace from './Workspace'

type DatabaseStatus = 'connected' | 'not_configured' | 'unavailable' | 'unknown'
type SystemStatus = { api: boolean; database: DatabaseStatus; sms: string | null }

const demoName = 'TF-IDF v2 · huấn luyện tại chỗ'
const bilingualName = 'TF-IDF v4 · Việt – Anh'

async function fetchSms(signal: AbortSignal): Promise<string | null> {
  const response = await fetch('/api/v1/ready/sms', { signal, cache: 'no-store' })
  const data = await response.json()
  if (response.status === 503 && data.status === 'not_ready') return null
  if (response.ok && data.status === 'ready' && data.model_version === 'vs-public-sms-v4-bilingual') {
    return bilingualName
  }
  const version = /^vs-public-sms-(v[12])-(baseline|phobert)$/.exec(data.model_version)
  if (!response.ok || data.status !== 'ready' || !version) throw new Error()
  const name = version[2] === 'baseline' ? 'TF-IDF' : 'PhoBERT'
  return data.source === 'refit' ? demoName : name + ' ' + version[1]
}

const databaseLabels: Record<DatabaseStatus, string> = {
  connected: 'Đã kết nối',
  not_configured: 'Chưa cấu hình',
  unavailable: 'Kết nối thất bại',
  unknown: 'Chưa xác định',
}

async function fetchHealth(signal: AbortSignal): Promise<boolean> {
  const response = await fetch('/api/v1/health', { signal, cache: 'no-store' })
  return response.ok && (await response.json()).status === 'ok'
}

async function fetchReadiness(signal: AbortSignal): Promise<DatabaseStatus> {
  const response = await fetch('/api/v1/ready', { signal, cache: 'no-store' })
  if (response.status !== 200 && response.status !== 503) return 'unknown'

  const data = await response.json()
  if (response.status === 200 && data.status === 'ready' && data.database === 'connected') {
    return 'connected'
  }
  if (response.status === 503 && data.status === 'not_ready') {
    if (data.database === 'not_configured') return 'not_configured'
    if (data.database === 'unavailable') return 'unavailable'
  }
  return 'unknown'
}

export default function App() {
  const [status, setStatus] = useState<SystemStatus | null>(null)
  const [attempt, setAttempt] = useState(0)

  function refresh() {
    setStatus(null)
    setAttempt(previous => previous + 1)
  }

  useEffect(() => {
    const controller = new AbortController()
    const timeout = window.setTimeout(() => controller.abort(), 8000)
    let active = true

    async function checkStatus() {
      try {
        const [api, database, sms] = await Promise.allSettled([
          fetchHealth(controller.signal),
          fetchReadiness(controller.signal),
          fetchSms(controller.signal),
        ])
        if (active) {
          setStatus({
            api: api.status === 'fulfilled' && api.value,
            database: database.status === 'fulfilled' ? database.value : 'unknown',
            sms: sms.status === 'fulfilled' ? sms.value : '',
          })
        }
      } finally {
        window.clearTimeout(timeout)
      }
    }

    void checkStatus()
    return () => {
      active = false
      window.clearTimeout(timeout)
      controller.abort()
    }
  }, [attempt])

  const demo = status?.sms === demoName
  const system = <details className="system"
    onKeyDown={event => { if (event.key === 'Escape') event.currentTarget.open = false }}
    onBlur={event => {
      if (!event.currentTarget.contains(event.relatedTarget)) event.currentTarget.open = false
    }}>
    <summary>
      <span className={status?.sms ? 'online' : 'offline'} />
      <span role="status">
        <span className="wide-status">SMS · {status ? status.sms || 'Chưa nạp mô hình' : 'Đang kiểm tra…'}</span>
        <span className="short-status" aria-hidden="true">{status?.sms?.split(' ')[0] || 'Hệ thống'}</span>
      </span>
      <Icon name="down" />
    </summary>
    <div className="system-info">
      <h2>Trạng thái hệ thống</h2>
      <dl>
        <div><dt>FastAPI</dt><dd>{status ? (status.api ? 'Đang hoạt động' : 'Không phản hồi') : 'Đang kiểm tra…'}</dd></div>
        <div><dt>PostgreSQL</dt><dd>{status ? databaseLabels[status.database] : 'Đang kiểm tra…'}</dd></div>
      </dl>
      <button type="button" disabled={!status} onClick={refresh}>Kiểm tra lại</button>
    </div>
  </details>
  return <Workspace system={system} demo={demo} onModelChange={refresh} bilingual={status?.sms === bilingualName} />
}
