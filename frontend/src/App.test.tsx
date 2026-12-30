import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import App from './App'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

it('hiển thị trạng thái API và PostgreSQL từ backend', async () => {
  const fetchStatus = vi.fn()
    .mockResolvedValueOnce(Response.json({ status: 'ok' }))
    .mockResolvedValueOnce(Response.json({ status: 'ready', database: 'connected' }))
    .mockResolvedValueOnce(Response.json({ status: 'ready', model_version: 'vs-public-sms-v2-baseline', source: 'refit' }))
  vi.stubGlobal('fetch', fetchStatus)

  render(<App />)

  expect(await screen.findByText('Đang hoạt động')).toBeTruthy()
  expect(screen.getByText('Đã kết nối')).toBeTruthy()
  expect(screen.getByText(/TF-IDF v2 · huấn luyện tại chỗ/)).toBeTruthy()
  expect(screen.queryByText('Ảnh chụp')).toBeNull()
  expect(screen.queryByRole('checkbox')).toBeNull()
  expect(screen.getByText('Đường dẫn')).toBeTruthy()
  expect(fetchStatus.mock.calls.map(([url]) => url)).toEqual(['/api/v1/health', '/api/v1/ready', '/api/v1/ready/sms'])
})

it('đọc trạng thái 503 của backend và cho phép kiểm tra lại', async () => {
  vi.stubGlobal('fetch', vi.fn()
    .mockResolvedValueOnce(Response.json({ status: 'ok' }))
    .mockResolvedValueOnce(Response.json({ status: 'not_ready', database: 'not_configured' }, { status: 503 }))
    .mockResolvedValueOnce(Response.json({ status: 'not_ready' }, { status: 503 }))
    .mockResolvedValueOnce(Response.json({ status: 'ok' }))
    .mockResolvedValueOnce(Response.json({ status: 'ready', database: 'connected' }))
    .mockResolvedValueOnce(Response.json({ status: 'ready', model_version: 'vs-public-sms-v2-phobert' })))

  render(<App />)

  expect(await screen.findByText('Chưa cấu hình')).toBeTruthy()
  expect(screen.getByText(/Chưa nạp mô hình/)).toBeTruthy()
  fireEvent.click(screen.getByRole('button', { name: 'Kiểm tra lại' }))
  expect(await screen.findByText('Đã kết nối')).toBeTruthy()
  expect(screen.getByText(/PhoBERT v2/)).toBeTruthy()
})

it('hiển thị lỗi kết nối mà không báo sai trạng thái PostgreSQL', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('offline')))

  render(<App />)

  expect(await screen.findByText('Không phản hồi')).toBeTruthy()
  expect(screen.getByText('Chưa xác định')).toBeTruthy()
})
