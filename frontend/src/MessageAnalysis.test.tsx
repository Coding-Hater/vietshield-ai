import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import MessageAnalysis from './MessageAnalysis'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

it('điền tin minh họa mà không tự phân tích', () => {
  const api = vi.fn()
  vi.stubGlobal('fetch', api)
  render(<MessageAnalysis />)
  fireEvent.click(screen.getByRole('button', { name: /Gia hạn gói cước/ }))
  const input = screen.getByLabelText<HTMLTextAreaElement>('Nội dung tin nhắn')
  expect(input.value).toContain('Gói cước')
  expect(document.activeElement).toBe(input)
  expect(api).not.toHaveBeenCalled()
})

it('không tự đọc clipboard và có hướng dẫn khi bị từ chối', async () => {
  const readText = vi.fn().mockRejectedValue(new Error('denied'))
  vi.stubGlobal('navigator', { clipboard: { readText } })
  render(<MessageAnalysis />)
  expect(readText).not.toHaveBeenCalled()
  fireEvent.click(screen.getByRole('button', { name: 'Dán' }))
  expect(await screen.findByText('Dán trực tiếp vào ô nhập.')).toBeTruthy()
  expect(readText).toHaveBeenCalledTimes(1)
})

it('gửi tin nhắn và hiển thị nhãn gộp, mức rủi ro, giải thích và khuyến nghị từ API', async () => {
  const fetchAnalysis = vi.fn().mockResolvedValue(Response.json({
    label: 'scam',
    label_text: 'Nghiêng về rác hoặc lừa đảo',
    positive_class: 'rác hoặc lừa đảo',
    risk: 'high',
    score: 0.875,
    model_version: 'vs-public-sms-v1-baseline',
    risk_policy: 'baseline-v1',
    thresholds: [0.40, 0.64],
    contributions: [{ feature: ' phí', log_odds_contribution: 0.4 }],
    recommendations: ['Xác minh qua kênh chính thức.'],
  }))
  vi.stubGlobal('fetch', fetchAnalysis)
  render(<MessageAnalysis />)

  const textarea = screen.getByLabelText('Nội dung tin nhắn')
  const button = screen.getByRole<HTMLButtonElement>('button', { name: 'Phân tích' })
  expect(button.disabled).toBe(true)

  fireEvent.change(textarea, { target: { value: 'Nội dung cần kiểm tra' } })
  fireEvent.click(button)

  expect(await screen.findByText('Nghiêng về rác hoặc lừa đảo')).toBeTruthy()
  expect(screen.getByText('Cao')).toBeTruthy()
  expect(screen.getByText(/Thấp khi điểm/).textContent).toContain('64%')
  expect(screen.getByText('↑ Tăng')).toBeTruthy()
  expect(screen.getByText('Xác minh qua kênh chính thức.')).toBeTruthy()
  expect(fetchAnalysis).toHaveBeenCalledWith('/api/v1/messages/analyze', expect.objectContaining({
    method: 'POST',
    body: JSON.stringify({ text: 'Nội dung cần kiểm tra' }),
  }))

  fireEvent.click(screen.getByRole('button', { name: 'Xóa nội dung' }))
  expect((textarea as HTMLTextAreaElement).value).toBe('')
  expect(screen.queryByText('Nghiêng về rác hoặc lừa đảo')).toBeNull()
})

it('chỉ yêu cầu ngưỡng Anh khi chọn tiếng Anh ở v4', async () => {
  const api = vi.fn().mockResolvedValue(Response.json({
    model_version: 'vs-public-sms-v4-bilingual', risk_policy: 'v4-en-uci-val-v1',
    label: 'legitimate', risk: 'medium', score: 0.395, thresholds: [0.39, 0.75],
    contributions: [], recommendations: [],
  }))
  vi.stubGlobal('fetch', api)
  render(<MessageAnalysis bilingual />)
  const language = screen.getByRole<HTMLSelectElement>('combobox')
  expect(language.value).toBe('vi')
  fireEvent.change(language, { target: { value: 'en' } })
  fireEvent.change(screen.getByLabelText('Nội dung tin nhắn'), { target: { value: 'English check' } })
  fireEvent.click(screen.getByRole('button', { name: 'Phân tích' }))
  expect(await screen.findByText(/validation spam UCI/)).toBeTruthy()
  expect(JSON.parse(api.mock.calls[0][1].body)).toEqual({ language: 'en', text: 'English check' })
  fireEvent.change(language, { target: { value: 'vi' } })
  expect(screen.queryByText(/validation spam UCI/)).toBeNull()
})

it.each(['legitimate', 'scam'])('ưu tiên xác minh ở mức trung bình với nhãn %s', async label => {
  const negative = label === 'legitimate'
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(Response.json({
    label, label_text: negative ? 'Nghiêng về hợp lệ' : 'Nghiêng về rác hoặc lừa đảo',
    positive_class: 'rác hoặc lừa đảo', risk: 'medium', score: negative ? 0.0089 : 0.60,
    model_version: 'vs-public-sms-v1-phobert', risk_policy: 'phobert-v1',
    thresholds: [0.0089, 0.69], contributions: [], recommendations: ['Kiểm tra nguồn gửi.'],
  })))
  render(<MessageAnalysis />)
  fireEvent.change(screen.getByLabelText('Nội dung tin nhắn'), { target: { value: 'Kiểm thử giao diện' } })
  fireEvent.click(screen.getByRole('button', { name: 'Phân tích' }))
  expect(await screen.findByText('Cần xác minh thêm')).toBeTruthy()
  expect(screen.getByText('Trung bình')).toBeTruthy()
  expect(screen.queryByText(/Nghiêng về/)).toBeNull()
  const details = screen.getByText(label).closest('details')
  expect(details?.open).toBe(false)
  expect(details?.textContent).toContain('0,89%')
  expect(details?.textContent).toContain('giảm bỏ sót')
})

it('thông báo khi mô hình chưa sẵn sàng', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(null, { status: 503 })))
  render(<MessageAnalysis />)

  fireEvent.change(screen.getByLabelText('Nội dung tin nhắn'), { target: { value: 'Nội dung tin nhắn' } })
  fireEvent.click(screen.getByRole('button', { name: 'Phân tích' }))

  expect((await screen.findByRole('alert')).textContent).toMatch('Mô hình phân tích hiện chưa sẵn sàng')
  expect(screen.getByRole<HTMLButtonElement>('button', { name: 'Phân tích' }).disabled).toBe(false)
})

it('chặn văn bản vượt quá 2.000 ký tự', () => {
  const fetchAnalysis = vi.fn()
  vi.stubGlobal('fetch', fetchAnalysis)
  render(<MessageAnalysis />)

  const textarea = screen.getByLabelText('Nội dung tin nhắn')
  fireEvent.change(textarea, { target: { value: 'ắ'.repeat(2001) } })
  expect(textarea.getAttribute('aria-invalid')).toBe('true')
  expect(screen.getByRole<HTMLButtonElement>('button', { name: 'Phân tích' }).disabled).toBe(true)
  expect(fetchAnalysis).not.toHaveBeenCalled()
})
