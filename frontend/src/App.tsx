import { useEffect, useState } from 'react'
import MessageAnalysis from './MessageAnalysis'

type DatabaseStatus = 'connected' | 'not_configured' | 'unavailable' | 'unknown'
type SystemStatus = { api: boolean; database: DatabaseStatus }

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

  useEffect(() => {
    const controller = new AbortController()
    const timeout = window.setTimeout(() => controller.abort(), 8000)
    let active = true

    async function checkStatus() {
      try {
        const [api, database] = await Promise.allSettled([
          fetchHealth(controller.signal),
          fetchReadiness(controller.signal),
        ])
        if (active) {
          setStatus({
            api: api.status === 'fulfilled' && api.value,
            database: database.status === 'fulfilled' ? database.value : 'unknown',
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

  return (
    <div className="mx-auto max-w-5xl px-6 sm:px-10">
      <header className="flex flex-wrap items-center justify-between gap-4 border-b border-line py-6">
        <span className="font-display text-xl font-bold tracking-tight">VietShield AI</span>
        <a href="/docs" className="text-sm font-semibold text-accent underline-offset-4 hover:underline">
          Tài liệu API ↗
        </a>
      </header>

      <main className="space-y-10 py-10 sm:py-14">
        <MessageAnalysis />
        <details className="max-w-md border-t border-line pt-4" open>
          <summary className="mb-4 cursor-pointer font-semibold">Trạng thái hệ thống</summary>
          <dl className="space-y-3" aria-live="polite" aria-busy={status === null}>
            <div className="flex flex-wrap items-baseline justify-between gap-x-4 border-b border-line pb-3">
              <dt className="font-semibold">FastAPI</dt>
              <dd className={status?.api ? 'text-accent' : 'text-muted'}>
                {status ? (status.api ? 'Đang hoạt động' : 'Không phản hồi') : 'Đang kiểm tra…'}
              </dd>
            </div>
            <div className="flex flex-wrap items-baseline justify-between gap-x-4 border-b border-line pb-3">
              <dt className="font-semibold">PostgreSQL</dt>
              <dd className={status?.database === 'connected' ? 'text-accent' : 'text-muted'}>
                {status ? databaseLabels[status.database] : 'Đang kiểm tra…'}
              </dd>
            </div>
          </dl>
          <button
            type="button"
            className="mt-5 bg-accent px-4 py-2 text-sm font-bold text-canvas enabled:hover:brightness-90 disabled:opacity-60"
            disabled={!status}
            onClick={() => {
              setStatus(null)
              setAttempt((previous) => previous + 1)
            }}
          >
            Kiểm tra lại
          </button>
        </details>
      </main>
    </div>
  )
}
