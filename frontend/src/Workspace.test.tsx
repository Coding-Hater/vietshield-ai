import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import Workspace from './Workspace'

afterEach(() => { cleanup(); vi.unstubAllGlobals() })

function click(name: string) {
  fireEvent.click(screen.getByRole('button', { name }))
}

it('lưu theo lựa chọn và báo lỗi lưu riêng với kết quả URL', async () => {
  const api = vi.fn().mockResolvedValue(Response.json({
    risk: 'low', recommendation: 'Kiểm tra nguồn', signals: [], history: 'unavailable',
  }))
  vi.stubGlobal('fetch', api)
  render(<Workspace />)
  const checkbox = screen.getByRole<HTMLInputElement>('checkbox')
  expect(checkbox.checked).toBe(false)
  fireEvent.click(checkbox)
  click('Đường dẫn')
  fireEvent.change(screen.getByLabelText(/Đường dẫn HTTP/), { target: { value: 'https://example.invalid' } })
  click('Kiểm tra URL')
  expect(await screen.findByText(/chưa lưu được/)).toBeTruthy()
  expect(screen.getByText('Kiểm tra nguồn')).toBeTruthy()
  expect(screen.getByText('Chưa thấy dấu hiệu')).toBeTruthy()
  expect(screen.getByText(/vẫn có thể dẫn tới trang giả mạo/)).toBeTruthy()
  expect(screen.queryByText('Thấp')).toBeNull()
  expect(api.mock.calls[0][1].headers['X-Save-History']).toBe('1')
})

it('xác nhận trước khi xóa và tải lại lịch sử', async () => {
  const api = vi.fn().mockResolvedValueOnce(Response.json({
    items: [{ id: 'entry', kind: 'url', risk: 'low', version: 'url-rules-v1', score: null, created_at: '2026-01-01' }],
    has_more: false,
  })).mockResolvedValueOnce(new Response(null, { status: 204 }))
    .mockResolvedValueOnce(Response.json({ items: [], has_more: false }))
  vi.stubGlobal('fetch', api)
  render(<Workspace />)
  click('Lịch sử')
  fireEvent.click(await screen.findByText('Xóa'))
  expect(api).toHaveBeenCalledTimes(1)
  click('Xác nhận xóa')
  expect(await screen.findByText(/Chưa có kết quả/)).toBeTruthy()
  expect(api).toHaveBeenCalledWith('/api/v1/history/entry', { method: 'DELETE' })
})

it('đổi khoảng thống kê và hiển thị khi trống', async () => {
  const api = vi.fn().mockResolvedValueOnce(Response.json({ total: 1,
    groups: [{ kind: 'image', risk: 'medium', day: '2026-01-01', count: 1 }] }))
    .mockResolvedValueOnce(Response.json({ total: 0, groups: [] }))
  vi.stubGlobal('fetch', api)
  render(<Workspace />)
  click('Thống kê')
  expect(await screen.findByText('2026-01-01')).toBeTruthy()
  fireEvent.change(screen.getByRole('combobox'), { target: { value: '30' } })
  expect(await screen.findByText(/Chưa có lượt/)).toBeTruthy()
  expect(api.mock.calls[1][0]).toBe('/api/v1/dashboard?days=30')
})

it('lịch sử dùng cùng lời khuyên cho SMS rủi ro trung bình', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValueOnce(Response.json({
    items: [{ id: 'sms', kind: 'message', risk: 'medium', score: 0.0089, label: 'legitimate',
      version: 'vs-public-sms-v1-phobert', risk_policy: 'phobert-v1', created_at: '2026-01-01' }],
    has_more: false,
  })))
  render(<Workspace />)
  click('Lịch sử')
  expect(await screen.findByText('Cần xác minh thêm')).toBeTruthy()
  expect(screen.queryByText(/Nghiêng về hợp lệ/)).toBeNull()
})

it('ghi rõ phạm vi test tiếng Anh khi chọn v4', async () => {
  const version = 'vs-public-sms-v4-bilingual'
  const items = [{ name: 'TF-IDF v4 · Việt – Anh', version, configured: true, positive: {} }]
  const api = vi.fn().mockResolvedValueOnce(Response.json({ items, selected: 'v2' }))
    .mockResolvedValueOnce(Response.json({ selected: version }))
    .mockResolvedValueOnce(Response.json({ items, selected: version }))
  vi.stubGlobal('fetch', api)
  render(<Workspace />)
  click('Mô hình AI')
  expect(await screen.findByText(/spam tiếng Anh trên UCI/)).toBeTruthy()
  expect(screen.getByText('Recall spam')).toBeTruthy()
  fireEvent.click(screen.getByText('Chọn phiên bản'))
  expect(await screen.findByText('Đang chọn')).toBeTruthy()
  expect(api.mock.calls[1][0]).toBe('/api/v1/models/' + version + '/select')
})

it('chỉ cập nhật lựa chọn mô hình sau khi API xác nhận', async () => {
  const items = [{ name: 'PhoBERT', version: 'v2', configured: true, positive: {} }]
  const api = vi.fn().mockResolvedValueOnce(Response.json({ items, selected: 'v1' }))
    .mockResolvedValueOnce(Response.json({ selected: 'v2' }))
    .mockResolvedValueOnce(Response.json({ items, selected: 'v2' }))
  vi.stubGlobal('fetch', api)
  render(<Workspace />)
  click('Mô hình AI')
  fireEvent.click(await screen.findByText('Chọn phiên bản'))
  expect(await screen.findByText('Đang chọn')).toBeTruthy()
  expect(api.mock.calls[1][0]).toBe('/api/v1/models/v2/select')
})
