import { Icon, Paste, Samples } from './Tools'
import { type FormEvent, useEffect, useRef, useState } from 'react'

const MAX_MESSAGE_LENGTH = 2000

type Risk = 'low' | 'medium' | 'high'
type Contribution = { feature: string; log_odds_contribution: number }

type Analysis = {
  label: 'legitimate' | 'scam'
  label_text: string
  positive_class: 'rác hoặc lừa đảo'
  score: number
  risk: Risk
  model_version: string
  risk_policy: string
  thresholds: [number, number]
  history: string
  contributions: Contribution[]
  recommendations: string[]
}

const riskLabels: Record<Risk, string> = { low: 'Thấp', medium: 'Trung bình', high: 'Cao' }
const formatScore = new Intl.NumberFormat('vi-VN', { style: 'percent', maximumFractionDigits: 2 })

export function SaveStatus({ value }: { value: string }) {
  if (value === 'saved') return <p className="mt-3 text-sm text-accent">Đã lưu vào lịch sử.</p>
  if (value === 'unavailable') return <p role="alert" className="mt-3 text-warning">Có kết quả nhưng chưa lưu được. Hãy kiểm tra PostgreSQL.</p>
  return null
}

function Result({ analysis }: { analysis: Analysis }) {
  return (
    <>
      <dl className="space-y-4">
        <div>
          <dt className="text-sm text-muted">Mức rủi ro</dt>
          <dd className="result-risk mt-1 font-display text-4xl leading-tight" data-risk={analysis.risk}>
            {riskLabels[analysis.risk]}
          </dd>
        </div>
      </dl>
      <p className="mt-3 font-semibold">
        {analysis.risk === 'medium' ? 'Cần xác minh thêm' : analysis.label_text}
      </p>

      <section className="mt-4 mb-5" aria-labelledby="recommendations-title">
        <h3 id="recommendations-title" className="font-semibold">Bạn nên làm gì?</h3>
        <ul className="mt-2 list-disc space-y-2 pl-5 text-sm leading-relaxed">
          {analysis.recommendations.map((action) => <li key={action}>{action}</li>)}
        </ul>
      </section>
      <details>
        <summary>Vì sao có kết quả này?</summary>
        {analysis.model_version.endsWith('-phobert') ? (
          <p className="mt-2 text-sm text-muted">PhoBERT xét ngữ cảnh trong tối đa 128 token. Phần cuối tin dài có thể bị cắt. Chưa có giải thích từng cụm từ.</p>
        ) : <>
        <p className="mt-1 text-sm leading-relaxed text-muted">
          Các cụm ký tự hoặc từ dưới đây làm tăng hoặc giảm điểm cho nhãn gộp trong mô hình.
        </p>
        {analysis.contributions.length > 0 ? (
          <ul className="mt-3 grid gap-2 sm:grid-cols-2">
            {analysis.contributions.map(({ feature, log_odds_contribution }) => (
              <li key={feature} className="flex min-w-0 items-baseline gap-2 text-sm">
                <span className="min-w-16 shrink-0 text-muted">
                  {log_odds_contribution > 0 ? '↑ Tăng' : '↓ Giảm'}
                </span>
                <code className="whitespace-break-spaces break-all border border-line bg-canvas px-2 py-0.5">
                  {'“'}{feature}{'”'}
                </code>
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-2 text-sm text-muted">Không có cụm ký tự có đóng góp đáng kể.</p>
        )}
        </>}
      </details>

      {analysis.thresholds && (
        <details className="mt-3 text-sm text-muted">
          <summary className="cursor-pointer">Điểm mô hình và cách xác định mức cảnh báo</summary>
          <p className="mt-2 tabular-nums">Điểm cho nhãn {analysis.positive_class} là {formatScore.format(analysis.score)}.</p>
          <p>Điểm chưa được hiệu chỉnh thành xác suất và không đo riêng nguy cơ lừa đảo.</p>
          <p className="mt-2">Nhãn kỹ thuật ở mốc 50% là <strong>{analysis.label}</strong>.</p>
          <p className="mt-2">Thấp khi điểm dưới {formatScore.format(analysis.thresholds[0])}.
            Cao từ {formatScore.format(analysis.thresholds[1])}. Các điểm còn lại ở mức trung bình.</p>
          {analysis.model_version.endsWith('-bilingual')
            ? <p>{analysis.risk_policy === 'v4-en-uci-val-v1'
              ? 'Ngưỡng tiếng Anh được chọn trên validation spam UCI. Chưa đo ba mức trên tập độc lập.'
              : 'V4 dùng lại ngưỡng cảnh báo v2 cho tiếng Việt.'}</p>
            : <p>Bộ ngưỡng {analysis.risk_policy} ưu tiên giảm bỏ sót nên có thể đề nghị xác minh cả khi điểm dưới 50%.</p>}
        </details>
      )}
      <p className="mt-2 wrap-anywhere text-xs text-muted">Phiên bản mô hình {analysis.model_version}</p>
      <SaveStatus value={analysis.history} />
    </>
  )
}

async function errorMessage(response: Response): Promise<string> {
  if (response.status === 503) return 'Mô hình phân tích hiện chưa sẵn sàng.'
  if (response.status === 422) {
    const body = await response.json().catch(() => null)
    return typeof body?.detail === 'string'
      ? body.detail
      : 'Hãy kiểm tra nội dung và giới hạn 2.000 ký tự.'
  }
  return 'Không thể phân tích tin nhắn. Hãy thử lại.'
}

export default function MessageAnalysis({ initialText = '', save = false, bilingual = false }: {
  initialText?: string; save?: boolean; bilingual?: boolean
}) {
  const [language, setLanguage] = useState<'vi' | 'en'>('vi')
  const [text, setText] = useState(initialText)
  const [analysis, setAnalysis] = useState<Analysis | null>(null)
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  const request = useRef<AbortController | null>(null)
  const length = [...text].length

  useEffect(() => () => {
    const controller = request.current
    request.current = null
    controller?.abort()
  }, [])

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!text.trim() || length > MAX_MESSAGE_LENGTH || request.current) return

    const controller = new AbortController()
    const timeout = window.setTimeout(() => controller.abort(), 150000)
    request.current = controller
    setAnalysis(null)
    setError('')
    setPending(true)

    try {
      const response = await fetch('/api/v1/messages/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json',
          ...(save ? { 'X-Save-History': '1' } : {}),
          ...(initialText ? { 'X-Input-Kind': 'image' } : {}) },
        body: JSON.stringify(bilingual ? { text, language } : { text }),
        signal: controller.signal,
        cache: 'no-store',
      })
      if (!response.ok) throw new Error(await errorMessage(response))
      const result: Analysis = await response.json()
      if (request.current === controller) setAnalysis(result)
    } catch (cause) {
      if (request.current === controller) {
        setError(controller.signal.aborted
          ? 'Yêu cầu đã hết thời gian chờ. Hãy thử lại.'
          : cause instanceof Error && !(cause instanceof TypeError || cause instanceof SyntaxError)
            ? cause.message
            : 'Không thể kết nối API phân tích. Hãy thử lại.')
      }
    } finally {
      window.clearTimeout(timeout)
      if (request.current === controller) {
        request.current = null
        setPending(false)
      }
    }
  }

  function edit(value: string) {
    setText(value)
    setAnalysis(null)
    setError('')
  }

  const resultBox = useRef<HTMLElement>(null)
  useEffect(() => {
    if ((analysis || error) && window.matchMedia?.('(max-width: 800px)').matches) {
      resultBox.current?.scrollIntoView({ block: 'nearest' })
    }
  }, [analysis, error])

  return <>
    {initialText && <div className="mb-5">
      <h2 className="text-xl font-semibold">Rà soát và sửa chữ trước khi phân tích</h2>
      <p className="mt-2 text-warning" role="status">OCR có thể bỏ sót chữ có dấu hoặc đọc sai số. Hãy đối chiếu với ảnh và chỉ giữ phần tin nhắn cần kiểm tra.</p>
    </div>}
    <div className="desk">
      <div>
        <form className="editor" onSubmit={submit}>
          {bilingual && <label className="language">
            Ngôn ngữ tin nhắn
            <select value={language} disabled={pending} onChange={event => {
              setLanguage(event.target.value === 'en' ? 'en' : 'vi')
              edit(text)
            }}>
              <option value="vi">Tiếng Việt</option>
              <option value="en">Tiếng Anh (spam)</option>
            </select>
          </label>}
          <label htmlFor="message" className="sr-only">Nội dung tin nhắn</label>
          <textarea id="message" autoComplete="off" spellCheck={false} aria-describedby="message-count"
            aria-invalid={length > MAX_MESSAGE_LENGTH} rows={6} disabled={pending} value={text}
            onChange={event => edit(event.target.value)}
            placeholder="Nhập hoặc dán tin nhắn cần kiểm tra…"
          />
          <div className="editor-row">
            {text ? <button type="button" disabled={pending} onClick={() => edit('')}>
              <Icon name="clear" />Xóa nội dung
            </button> : <Paste disabled={pending} onPaste={edit} />}
            <span id="message-count" className={length > MAX_MESSAGE_LENGTH ? 'text-danger' : ''}>{length} / 2.000 ký tự</span>
          </div>
          <div className="actions">
            <span><Icon name="lock" />Không lưu nội dung</span>
            <button type="submit" className="primary" disabled={pending || !text.trim() || length > MAX_MESSAGE_LENGTH}>
              {pending ? 'Đang phân tích…' : 'Phân tích'}<Icon name="arrow"/>
            </button>
          </div>
        </form>
      </div>
      {!analysis && !pending && !error && !initialText && <Samples kind={language} onPick={value=>{
        edit(value)
        document.getElementById('message')?.focus()
      }} />}
      <section ref={resultBox} className="result-panel" hidden={!analysis && !pending && !error}
        data-risk={analysis?.risk} aria-label="Kết quả phân tích" aria-busy={pending} aria-live="polite">
        {analysis && <Result analysis={analysis} />}
        {error && <p role="alert">{error}</p>}
        {pending && <p role="status">Đang lấy kết quả từ mô hình…</p>}
      </section>
    </div>
  </>
}
