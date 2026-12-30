import { Icon, Paste, Samples } from './Tools'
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
const action = 'primary'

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
    <section className="desk">
      <div>
        <form className="editor" onSubmit={event => {
          event.preventDefault()
          if (url.trim()) void send('/urls/analyze', JSON.stringify({ url: url.trim() }))
        }}>
          <label className="sr-only" htmlFor="url-input">Đường dẫn HTTP, HTTPS hoặc tên miền</label>
          <textarea id="url-input" rows={5} spellCheck={false} autoComplete="off" autoCapitalize="off"
            placeholder="Dán đường dẫn hoặc tên miền tại đây…" value={url} disabled={pending}
            onChange={event => { setUrl(event.target.value); reset() }} />
          <div className="editor-row">
            {url ? <button type="button" disabled={pending} onClick={()=>{setUrl('');reset()}}><Icon name="clear"/>Xóa</button>
              : <Paste disabled={pending} onPaste={value=>{setUrl(value);reset()}} />}
            <span>{[...url].length} / 4.096</span>
          </div>
          <div className="actions">
            <span><Icon name="lock" />Không mở trang đích</span>
            <button className={action} disabled={pending || !url.trim() || [...url].length > 4096}>
              {pending ? 'Đang kiểm tra…' : 'Kiểm tra URL'}<Icon name="arrow" />
            </button>
          </div>
          {[...url].length > 4096 && <p role="alert">Giới hạn 4.096 ký tự.</p>}
        </form>
      </div>
      {!result && !error && !pending ? <Samples kind="url" onPick={value=>{setUrl(value); document.getElementById('url-input')?.focus()}} /> :
        <section aria-live="polite" className="result-panel" data-risk={result?.risk}>
          {pending && <p role="status">Đang kiểm tra cấu trúc…</p>}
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
        </section>}
    </section>
  )
}

function Screenshot({ save, bilingual }: { save: boolean; bilingual?: boolean }) {
  const { result, pending, error, send, reset } = useAnalysis<{ text: string }>()
  const [file, setFile] = useState<File | null>(null)
  return (
    <section>
      <div className="upload">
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

export default function Analysis({ save = false, onSave, bilingual, demo = false }: {
  save?: boolean; onSave?: (value: boolean) => void; bilingual?: boolean; demo?: boolean
}) {
  const [mode, setMode] = useState<Mode>('message')
  const titles = { message: 'Phân tích tin nhắn', url: 'Kiểm tra đường dẫn', image: 'Đọc ảnh chụp tin nhắn' }
  return <>
    <div className="heading">
      <h1>{titles[mode]}</h1>
      <p>{mode === 'message' ? 'Kiểm tra dấu hiệu tin rác hoặc lừa đảo trước khi làm theo yêu cầu của người gửi.'
        : mode === 'url' ? 'Chỉ phân tích cấu trúc. VietShield không mở liên kết, tra DNS hay theo chuyển hướng.'
        : 'Cắt sát tin nhắn và che thông tin riêng tư trước khi tải ảnh lên.'}</p>
    </div>
    <div className="toolbar">
      <div className="modes" role="group" aria-label="Loại đầu vào">
        {(Object.keys(modes) as Mode[]).filter(key => !demo || key !== 'image').map(key =>
          <button key={key} aria-pressed={mode === key} onClick={() => setMode(key)}>
            <Icon name={key} />{modes[key]}
          </button>)}
      </div>
      {!demo && onSave && <label className="save">
        <input type="checkbox" checked={save} onChange={event=>onSave(event.target.checked)} />
        Lưu kết quả 30 ngày
      </label>}
    </div>
    {mode === 'message' ? <MessageAnalysis save={save} bilingual={bilingual} /> : mode === 'url' ? <UrlAnalysis save={save} /> : <Screenshot save={save} bilingual={bilingual} />}
    <p className="privacy"><Icon name="info" />{demo ? 'Bản demo không lưu lịch sử. Hãy che số tài khoản, mật khẩu và mã OTP trước khi gửi.' :
      'Khi bật lưu, lịch sử chỉ hiển thị trong trình duyệt này. Máy chủ không lưu nội dung tin nhắn, đường dẫn hay ảnh.'}</p>
  </>
}
