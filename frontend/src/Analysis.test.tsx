import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import Analysis from './Analysis'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

function click(name: string) {
  fireEvent.click(screen.getByRole('button', { name }))
}

it('chỉ gửi URL trong JSON đến API nội bộ và không tạo liên kết', async () => {
  const fetcher = vi.fn().mockResolvedValue(Response.json({
    risk: 'medium', signals: ['Dùng HTTP'], recommendation: 'Xác minh nguồn gửi', version: 'url-rules-v2',
  }))
  vi.stubGlobal('fetch', fetcher)
  render(<Analysis />)
  click('Đường dẫn')
  const url = 'http://example.invalid'
  const input = screen.getByLabelText(/Đường dẫn HTTP/)
  fireEvent.change(input, { target: { value: url } })
  click('Kiểm tra URL')
  expect(await screen.findByText('Trung bình')).toBeTruthy()
  expect(screen.getByText('Dùng HTTP')).toBeTruthy()
  expect(fetcher).toHaveBeenCalledTimes(1)
  expect(fetcher).toHaveBeenCalledWith('/api/v1/urls/analyze', expect.objectContaining({
    body: JSON.stringify({ url }), redirect: 'error',
  }))
  expect(document.querySelector('a, img, iframe')).toBeNull()
  fireEvent.change(input, { target: { value: '' } })
  expect(screen.queryByText('Dùng HTTP')).toBeNull()
})

it('cho sửa OCR và chỉ phân tích khi người dùng gửi', async () => {
  const fetcher = vi.fn().mockResolvedValueOnce(Response.json({ text: 'Chữ đọc từ ảnh' }))
    .mockResolvedValueOnce(new Response(null, { status: 503 }))
  vi.stubGlobal('fetch', fetcher)
  render(<Analysis />)
  click('Ảnh chụp')
  const file = new File(['bytes'], 'image.png', { type: 'image/png' })
  fireEvent.change(screen.getByLabelText(/Ảnh PNG/), { target: { files: [file] } })
  click('Trích xuất chữ')
  const text = await screen.findByDisplayValue('Chữ đọc từ ảnh')
  expect(fetcher).toHaveBeenCalledTimes(1)
  expect(fetcher).toHaveBeenCalledWith('/api/v1/images/extract', expect.objectContaining({ body: file }))
  fireEvent.change(text, { target: { value: 'Chữ đã sửa' } })
  click('Phân tích')
  expect(await screen.findByRole('alert')).toBeTruthy()
  expect(fetcher).toHaveBeenLastCalledWith('/api/v1/messages/analyze', expect.objectContaining({
    body: JSON.stringify({ text: 'Chữ đã sửa' }),
  }))
})

it('từ chối tệp không hỗ trợ trước khi gửi và hiển thị lỗi OCR', async () => {
  const fetcher = vi.fn().mockResolvedValue(Response.json({ detail: 'Không đọc được chữ' }, { status: 422 }))
  vi.stubGlobal('fetch', fetcher)
  render(<Analysis />)
  click('Ảnh chụp')
  const input = screen.getByLabelText(/Ảnh PNG/)
  fireEvent.change(input, { target: { files: [new File([], 'a.txt')] } })
  expect(screen.getByRole('alert').textContent).toMatch('JPEG')
  expect(fetcher).not.toHaveBeenCalled()
  fireEvent.change(input, { target: { files: [new File(['bytes'], 'a.jpg', { type: 'image/jpeg' })] } })
  click('Trích xuất chữ')
  expect(await screen.findByText('Không đọc được chữ')).toBeTruthy()
})
