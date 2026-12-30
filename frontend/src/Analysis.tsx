import { useEffect, useRef, useState } from 'react'
import MessageAnalysis, { SaveStatus } from './MessageAnalysis'

const modes = { message: 'Tin nhắn', url: 'Đường dẫn', image: 'Ảnh chụp' }
type Mode = keyof typeof modes
type UrlResult = {
  risk: 'low' | 'medium' | 'high'
  signals: string[]
  recommendation: string
  version: string
  history: string
}
const risks = { low: 'Chưa thấy dấu hiệu', medium: 'Trung bình', high: 'Cao' }
const action = 'bg-accent px-4 py-2 font-semibold text-canvas enabled:hover:brightness-90 disabled:opacity-60'

function useAnalysis<T>(save = false) {
  const [result, setResult] = useState<T | null>(null)
  const [error, setError] = useState('')
  const [pending, setPending] = useState(false)
  const active = useRef<AbortController | null>(null)
  useEffect(() => () => active.current?.abort(), [])

  function reset(message = '') {
    setError(message)
    setResult(null)
  }

  async function send(path: '/urls/analyze' | '/images/extract', body: string | File) {
    if (active.current) return
    const controller = new AbortController()
    active.current = controller
    const timer = window.setTimeout(() => controller.abort(), 60000)
    reset()
    setPending(true)
    try {
      const response = await fetch('/api/v1' + path, {
        method: 'POST', body, redirect: 'error', cache: 'no-store', signal: controller.signal,
        headers: { 'Content-Type': typeof body === 'string' ? 'application/json' : body.type,
          ...(save ? { 'X-Save-History': '1' } : {}) },
      })
      const data = await response.json().catch(() => null)
      if (response.ok && data) setResult(data)
      else if (response.status === 413 && !data) setError('Ảnh vượt quá 5 MiB.')
      else setError(typeof data?.detail === 'string' ? data.detail : 'Không xử lý được đầu vào. Hãy kiểm tra lại.')
    } catch {
      setError(controller.signal.aborted ? 'Quá thời gian chờ. Hãy thử lại.' : 'Không thể kết nối API. Hãy thử lại.')
    } finally {
      window.clearTimeout(timer)
      active.current = null
      setPending(false)
    }
  }
  return { result, pending, error, send, reset }
}

function UrlAnalysis({ save }: { save: boolean }) {
  const [url, setUrl] = useState('')
  const { result, pending, error, send, reset } = useAnalysis<UrlResult>(save)
  return (
    <section>
      <h1 className="font-display text-4xl font-bold sm:text-5xl">Kiểm tra đường dẫn</h1>
      <p className="mt-3 max-w-xl text-muted">Chỉ kiểm tra cấu trúc URL. VietShield không mở trang, tra DNS hay theo chuyển hướng.</p>
      <div className="mt-8 grid items-start gap-5 md:grid-cols-2">
        <form className="min-w-0 border border-line bg-panel p-5" onSubmit={event => {
          event.preventDefault()
          if (url.trim()) void send('/urls/analyze', JSON.stringify({ url: url.trim() }))
        }}>
          <label className="block font-semibold" htmlFor="url-input">Đường dẫn HTTP, HTTPS hoặc tên miền</label>
          <textarea id="url-input" rows={5} spellCheck={false} autoComplete="off" autoCapitalize="off"
            className="my-4 block w-full break-all border border-line bg-canvas p-3"
            placeholder="Dán đường dẫn hoặc tên miền…" value={url} disabled={pending}
            onChange={event => { setUrl(event.target.value); reset() }} />
          <button className={action} disabled={pending || !url.trim() || [...url].length > 4096}>
            {pending ? 'Đang kiểm tra…' : 'Kiểm tra URL'}
          </button>
          {[...url].length > 4096 && <p role="alert">Giới hạn 4.096 ký tự.</p>}
        </form>
        <section aria-live="polite" className="result-panel border border-l-4 border-line bg-panel p-5" data-risk={result?.risk}>
          <h2 className="font-semibold">Mức cảnh báo theo quy tắc</h2>
          {error && <p role="alert" className="mt-3 text-danger">{error}</p>}
          {result && <>
            <p className={`mt-2 font-display text-4xl ${result.risk === 'low' ? 'text-text' : 'result-risk'}`} data-risk={result.risk}>{risks[result.risk]}</p>
            {result.signals.length ? <ul className="my-4 list-disc space-y-2 pl-5">
              {result.signals.map(signal => <li key={signal}>{signal}</li>)}
            </ul> : <p className="my-4 text-warning">Đường dẫn vẫn có thể dẫn tới trang giả mạo. Hãy kiểm tra qua kênh chính thức trước khi nhập thông tin.</p>}
            <p className="border-t border-line pt-4">{result.recommendation}</p>
            <p className="mt-3 text-xs text-muted">{result.version}</p>
            <SaveStatus value={result.history} />
          </>}
          <p className="mt-3 text-sm text-muted">Chỉ kiểm tra cấu trúc đường dẫn. Hệ thống không mở trang và không xác nhận trang an toàn.</p>
        </section>
      </div>
    </section>
  )
}

function Screenshot({ save, bilingual }: { save: boolean; bilingual?: boolean }) {
  const { result, pending, error, send, reset } = useAnalysis<{ text: string }>()
  const [file, setFile] = useState<File | null>(null)
  return (
    <section>
      <h1 className="font-display text-4xl font-bold sm:text-5xl">Đọc ảnh chụp tin nhắn</h1>
      <p className="mt-3 max-w-xl text-muted">Cắt sát tin nhắn và che thông tin riêng tư trước khi gửi. Máy chủ xử lý ảnh trong bộ nhớ bằng PaddleOCR.</p>
      <div className="my-6 border border-line bg-panel p-5">
        <label htmlFor="image-input" className="font-semibold">Ảnh PNG hoặc JPEG · tối đa 5 MiB và 10 triệu điểm ảnh</label>
        <div className="mt-4 flex flex-wrap items-center gap-4">
          <input id="image-input" type="file" accept="image/png,image/jpeg" disabled={pending}
            className="min-w-0 flex-1 basis-64 file:mr-3 file:border file:border-line file:px-3 file:py-2"
            onChange={event => {
              const selected = event.target.files?.[0]
              setFile(null)
              reset()
              if (!selected) return
              if (!['image/png', 'image/jpeg'].includes(selected.type)) return reset('Hãy chọn ảnh PNG hoặc JPEG.')
              if (selected.size > 5 * 1024 * 1024) return reset('Ảnh vượt quá 5 MiB.')
              setFile(selected)
            }} />
          <button className={action} disabled={!file || pending} onClick={() => file && void send('/images/extract', file)}>
            {pending ? 'Đang đọc ảnh…' : 'Trích xuất chữ'}
          </button>
        </div>
        {error && <p className="mt-3 text-danger" role="alert">{error}</p>}
      </div>
      {result && <MessageAnalysis initialText={result.text} save={save} bilingual={bilingual} />}
    </section>
  )
}

export default function Analysis({ save = false, bilingual, demo = false }: { save?: boolean; bilingual?: boolean; demo?: boolean }) {
  const [mode, setMode] = useState<Mode>('message')
  return (
    <div>
      <div className="mb-8 flex flex-wrap gap-2" role="group" aria-label="Loại đầu vào">
        {(Object.keys(modes) as Mode[]).filter(key => !demo || key !== 'image').map(key =>
          <button key={key} aria-pressed={mode === key} onClick={() => setMode(key)}
            className="border border-line px-3 py-2 text-sm font-semibold aria-pressed:border-accent aria-pressed:text-accent hover:bg-panel">
            {modes[key]}
          </button>)}
      </div>
      {mode === 'message' ? <MessageAnalysis demo={demo} save={save} bilingual={bilingual} /> : mode === 'url' ? <UrlAnalysis save={save} /> : <Screenshot save={save} bilingual={bilingual} />}
    </div>
  )
}
