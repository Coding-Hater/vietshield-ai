import { useEffect, useState } from 'react'
import Analysis from './Analysis'

const sections = { analyze: 'Phân tích', history: 'Lịch sử', dashboard: 'Thống kê', models: 'Mô hình AI' }
const kinds = { message: 'Tin nhắn', url: 'Đường dẫn', image: 'Ảnh chụp' }
const risks = { low: 'Thấp', medium: 'Trung bình', high: 'Cao' }
const button = 'border border-line px-4 py-2 text-sm font-semibold hover:bg-panel disabled:opacity-50'
const panel = 'min-w-0 border border-line bg-panel p-5'
const percent = new Intl.NumberFormat('vi-VN', { style: 'percent', maximumFractionDigits: 2 })
type Category = { kind: keyof typeof kinds; risk: keyof typeof risks }
type Entry = Category & {
  id: string; created_at: string; version: string; score: number | null; label: string | null; risk_policy: string | null
}
type Group = Category & { day: string; count: number }
type Report = {
  version: string; name: string; dataset: string; dataset_sha256: string; seed: number
  accuracy: number; macro_f1: number; test_size: number; configured: boolean
  configuration: Record<string, unknown>; files: Record<string, string>
  positive: { precision: number; recall: number; 'f1-score': number }
}

function useData<T>(path: string) {
  const [data, setData] = useState<T>()
  const [error, setError] = useState('')
  const [revision, setRevision] = useState(0)
  function refresh() { setRevision(value => value + 1) }
  useEffect(() => {
    const controller = new AbortController()
    setData(undefined)
    setError('')
    async function read() {
      try {
        const response = await fetch('/api/v1/' + path, { cache: 'no-store', signal: controller.signal })
        if (controller.signal.aborted) return
        if (response.status === 401) {
          setError('Chưa có lịch sử trên trình duyệt này. Bật lưu khi phân tích để bắt đầu.')
          return
        }
        if (!response.ok) throw new Error()
        const result = await response.json()
        if (!controller.signal.aborted) setData(result)
      } catch {
        if (!controller.signal.aborted) setError('Không tải được dữ liệu. Hãy kiểm tra API và PostgreSQL.')
      }
    }
    void read()
    return () => controller.abort()
  }, [path, revision])
  const status = error ? <div role="status">{error} <button className={button} onClick={refresh}>Thử lại</button></div>
    : !data ? <p role="status">Đang tải…</p> : null
  return { data, status, refresh }
}

function History() {
  const [page, setPage] = useState(1)
  const [confirm, setConfirm] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const { data, status, refresh } = useData<{ items: Entry[]; has_more: boolean }>('history?page=' + page)
  async function remove(id: string) {
    setBusy(true)
    setError('')
    try {
      const response = await fetch('/api/v1/history/' + encodeURIComponent(id), { method: 'DELETE' })
      if (!response.ok && response.status !== 404) throw new Error()
      if (page > 1 && data?.items.length === 1) setPage(page - 1)
      else refresh()
    } catch { setError('Chưa xóa được bản ghi. Hãy thử lại.') }
    finally { setBusy(false); setConfirm('') }
  }
  return <>
    <p className="text-muted">Kết quả đã lưu trong 30 ngày trên trình duyệt này. Xóa cookie sẽ làm mất quyền truy cập.</p>
    {status}
    {error && <p role="alert">{error}</p>}
    {data && <>
      {!data.items.length && <p>Chưa có kết quả đã lưu.</p>}
      <ul className="divide-y divide-line">
        {data.items.map(row => <li key={row.id} className="flex flex-wrap items-center justify-between gap-4 py-4">
          <div className="min-w-0">
            <p className="font-semibold">{kinds[row.kind]} · {row.kind === 'url' && row.risk === 'low'
              ? 'Chưa thấy dấu hiệu · Cần tự xác minh'
              : <span className="result-risk" data-risk={row.risk}>{risks[row.risk]}</span>}</p>
            {row.score !== null && (row.risk === 'medium'
              ? <p className="text-sm">Cần xác minh thêm</p>
              : <p className="text-sm">{row.label === 'scam' ? 'Nghiêng về rác hoặc lừa đảo' : 'Nghiêng về hợp lệ'} · Điểm nhãn gộp {percent.format(row.score)}</p>
            )}
            <p className="mt-1 wrap-anywhere text-sm text-muted">{new Date(row.created_at).toLocaleString('vi-VN', { timeZone: 'Asia/Ho_Chi_Minh' })} · {row.version}</p>
            {row.kind !== 'url' && <p className="text-xs text-muted">Bộ ngưỡng {row.risk_policy ?? 'chưa ghi nhận'}</p>}
          </div>
          {confirm === row.id ? <div className="flex gap-2">
            <button className={button + ' text-danger'} disabled={busy} onClick={() => void remove(row.id)}>Xác nhận xóa</button>
            <button className={button} disabled={busy} onClick={() => setConfirm('')}>Hủy</button>
          </div> : <button className={button} disabled={busy} onClick={() => setConfirm(row.id)}>Xóa</button>}
        </li>)}
      </ul>
      <div className="flex items-center gap-4">
        <button className={button} disabled={busy || page === 1} onClick={() => setPage(page - 1)}>Trước</button>
        Trang {page}
        <button className={button} disabled={busy || !data.has_more} onClick={() => setPage(page + 1)}>Sau</button>
      </div>
    </>}
  </>
}

function Bars({ title, values, total }: { title: string; values: Record<string, number>; total: number }) {
  return <section className={panel}>
    <h2 className="mb-5 font-semibold">{title}</h2>
    {Object.entries(values).map(([label, count]) => <div key={label} className="mt-4">
      <div className="flex justify-between text-sm"><span>{label}</span><strong>{count}</strong></div>
      <div className="mt-2 h-2 bg-canvas"><div className="h-full bg-accent" style={{ width: count / total * 100 + '%' }} /></div>
    </div>)}
  </section>
}

function Dashboard() {
  const [days, setDays] = useState(7)
  const { data, status } = useData<{ total: number; groups: Group[] }>('dashboard?days=' + days)
  const byRisk: Record<string, number> = Object.fromEntries(Object.values(risks).map(label => [label, 0]))
  const byKind: Record<string, number> = Object.fromEntries(Object.values(kinds).map(label => [label, 0]))
  const byDay: Record<string, number> = {}
  for (const group of data?.groups ?? []) {
    byRisk[risks[group.risk]] += group.count
    byKind[kinds[group.kind]] += group.count
    byDay[group.day] = (byDay[group.day] ?? 0) + group.count
  }
  return <>
    <label>Khoảng thời gian
      <select className="ml-3 border border-line bg-panel p-2" value={days} onChange={event => setDays(Number(event.target.value))}>
        {[1, 7, 30].map(value => <option key={value} value={value}>{value === 1 ? 'Hôm nay' : value + ' ngày qua'}</option>)}
      </select>
    </label>
    {status}
    {data && (data.total ? <>
      <p><strong className="font-display text-4xl text-accent">{data.total}</strong> lượt đã lưu · giờ Việt Nam</p>
      <div className="grid gap-4 sm:grid-cols-2">
        <Bars title="Mức cảnh báo" values={byRisk} total={data.total} />
        <Bars title="Loại đầu vào" values={byKind} total={data.total} />
      </div>
      <Bars title="Ngày có lượt phân tích" values={byDay} total={data.total} />
      <p className="text-sm text-muted">Với URL, mức thấp chỉ cho biết chưa có quy tắc nào khớp. Các lượt cảnh báo cao chưa được xác nhận là lừa đảo.</p>
    </> : <p>Chưa có lượt phân tích được lưu trong khoảng này.</p>)}
  </>
}

type ModelEvents = { onModelChange?: () => void }

function Models({ onModelChange }: ModelEvents) {
  const { data, status, refresh } = useData<{ items: Report[]; selected: string; refit: boolean }>('models')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function choose(version: string) {
    setBusy(true)
    setError('')
    try {
      const response = await fetch('/api/v1/models/' + encodeURIComponent(version) + '/select', {
        method: 'POST', headers: { 'X-VietShield': '1' },
      })
      if (!response.ok) throw new Error()
      onModelChange?.()
      refresh()
    } catch { setError('Không thể nạp mô hình. Hãy kiểm tra môi trường và trọng số.') }
    finally { setBusy(false) }
  }
  return <>
    <p className="max-w-2xl text-muted">Chọn mô hình cho tin nhắn và chữ từ ảnh trong phiên trình duyệt này. V4 dùng tập test tiếng Anh riêng. Chỉ so sánh điểm trên cùng tập test.</p>
    {status}
    {data?.refit && <p className="text-accent">Demo huấn luyện lại TF-IDF v2 trong bộ nhớ. Số đo và mã băm bên dưới thuộc bản nghiên cứu đã lưu.</p>}
    {busy && <p role="status">Đang xác minh và nạp mô hình…</p>}
    {error && <p role="alert">{error}</p>}
    <div className="grid gap-5 md:grid-cols-2">
      {data?.items.map(item => <article className={panel} key={item.version}>
        <h2 className="text-xl font-semibold">{item.name}</h2>
        {item.version.endsWith('-bilingual') && <p className="mt-2 text-sm text-muted">
          Thử nghiệm Việt – Anh. Điểm dưới đây đo spam tiếng Anh trên UCI, chưa đo riêng lừa đảo. Chọn tiếng Anh trong biểu mẫu để dùng ngưỡng riêng.
        </p>}
        <p className="my-2 wrap-anywhere text-sm text-muted">{item.version}</p>
        <button disabled={busy || !item.configured || item.version === data.selected} className={button + ' text-accent'}
          onClick={() => void choose(item.version)}>
          {!item.configured ? 'Chưa cấu hình' : item.version === data.selected ? 'Đang chọn' : 'Chọn phiên bản'}
        </button>
        <dl className="my-5 divide-y divide-line">
          {Object.entries({ 'Macro F1': item.macro_f1, Accuracy: item.accuracy, 'Precision nhãn gộp': item.positive.precision,
            'Recall nhãn gộp': item.positive.recall, 'F1 nhãn gộp': item.positive['f1-score'] }).map(([name, value]) =>
            <div key={name} className="flex justify-between py-2"><dt>{item.version.endsWith('-bilingual') ? name.replace('nhãn gộp', 'spam') : name}</dt><dd>{percent.format(value)}</dd></div>)}
        </dl>
        <p className="text-sm">{item.dataset} · {item.test_size} mẫu test · seed {item.seed}</p>
        <details className="mt-4 text-sm"><summary className="cursor-pointer">Cấu hình và SHA-256</summary>
          <pre className="mt-3 whitespace-pre-wrap break-all text-xs text-muted">{JSON.stringify({
            dataset_sha256: item.dataset_sha256, ...item.configuration, files: item.files,
          }, null, 2)}</pre>
        </details>
      </article>)}
    </div>
  </>
}

export default function Workspace({ onModelChange, bilingual, demo = false }: ModelEvents & { demo?: boolean; bilingual?: boolean }) {
  const [section, setSection] = useState<keyof typeof sections>('analyze')
  const [save, setSave] = useState(false)
  if (demo) return <div className="space-y-6">
    <p className="border-l-2 border-accent pl-3 text-sm text-muted">
      Bản demo cục bộ · Tin nhắn tiếng Việt và URL. Không lưu lịch sử.
    </p>
    <Analysis demo />
  </div>
  return <div className="space-y-6">
    <nav aria-label="Chức năng" className="flex flex-wrap gap-x-6 gap-y-2 border-b border-line">
      {(Object.keys(sections) as Array<keyof typeof sections>).map(key =>
        <button key={key} aria-current={section === key ? 'page' : undefined} onClick={() => setSection(key)}
          className="border-b-2 border-transparent pb-3 font-semibold aria-current:border-accent aria-current:text-accent">
          {sections[key]}
        </button>)}
    </nav>
    {section === 'analyze' ? <>
      <label className="flex items-start gap-3 text-sm text-muted">
        <input type="checkbox" checked={save} onChange={event => setSave(event.target.checked)} className="mt-1 accent-accent" />
        Lưu kết quả trong 30 ngày cho trình duyệt này. Không lưu nội dung, URL hay ảnh.
      </label>
      <Analysis save={save} bilingual={bilingual} />
    </> : <>
      <h1 className="font-display text-4xl font-bold">{sections[section]}</h1>
      {section === 'history' ? <History /> : section === 'dashboard' ? <Dashboard /> : <Models onModelChange={onModelChange} />}
    </>}
  </div>
}
