import { useState } from 'react'

const paths = {
  message: 'M5 4h14a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H9l-5 3v-3a2 2 0 0 1-1-2V6a2 2 0 0 1 2-2Z M7 9h10M7 13h6',
  url: 'M10 13a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-1 1M14 11a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l1-1',
  image: 'M5 3h14q2 0 2 2v14q0 2-2 2H5q-2 0-2-2V5q0-2 2-2ZM3 17l6-6 5 5 3-3 4 4M16 7a1.5 1.5 0 1 0 0 3 1.5 1.5 0 1 0 0-3',
  paste: 'M9 5H6a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-3M9 3h6v4H9ZM8 12h8m-8 4h6',
  arrow: 'M4 12h16m-7-7 7 7-7 7',
  lock: 'M5 10h14v11H5ZM8 10V7a4 4 0 0 1 8 0v3m-4 5v2',
  clear: 'M6 6l12 12M18 6 6 18',
  insert: 'M20 5v7H4m6-6-6 6 6 6',
  down: 'M6 9l6 6 6-6',
  info: 'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM12 11v5m0-9v.3',
}

export function Icon({ name }: { name: keyof typeof paths }) {
  return <svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none"
    stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
    <path d={paths[name]} />
  </svg>
}

export function Paste({ onPaste, disabled }: { onPaste: (text: string) => void; disabled: boolean }) {
  const [failed, setFailed] = useState(false)
  const [busy, setBusy] = useState(false)
  async function read() {
    setBusy(true)
    try {
      const value = await navigator.clipboard.readText()
      setFailed(!value)
      if (value) onPaste(value)
    } catch { setFailed(true) }
    finally { setBusy(false) }
  }
  return <div className="paste">
    <button type="button" onClick={read} disabled={disabled || busy}><Icon name="paste" />Dán</button>
    {failed && <span role="status">Dán trực tiếp vào ô nhập.</span>}
  </div>
}

const examples = {
  vi: [
    ['Thông báo trúng thưởng', 'Chúc mừng bạn đã trúng thưởng! Vui lòng xác nhận thông tin để nhận quà miễn phí.'],
    ['Gia hạn gói cước', 'Gói cước của quý khách đã được gia hạn thành công.'],
    ['Tin nhắn cá nhân', 'Mai mình đi học lúc mấy giờ?'],
  ],
  en: [
    ['Lời hẹn', 'Can we meet at the library after class?'],
    ['Thông báo trúng thưởng', 'Congratulations! Claim your free prize today.'],
  ],
  url: [
    ['Địa chỉ IP trực tiếp', 'http://192.0.2.1'],
    ['Tên miền thử nghiệm', 'https://example.invalid'],
  ],
}

export function Samples({ kind, onPick }: { kind: keyof typeof examples; onPick: (value: string) => void }) {
  return <aside className="samples" aria-label="Ví dụ minh họa">
    <h2>Thử với {kind === 'url' ? 'đường dẫn' : 'tin nhắn'} mẫu</h2>
    {examples[kind].map(([title, value]) =>
      <button key={title} type="button" onClick={() => onPick(value)}>
        <span><strong>{title}</strong><span>{value}</span></span><Icon name="insert" />
      </button>)}
    <p>Ví dụ tự soạn. Chọn để thay nội dung ô nhập.</p>
  </aside>
}
