import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

export default defineConfig({
  plugins: [react()],
  server: {
    // 開發時把 API 轉送到本機後端，前後端使用相同網址，登入 Cookie 才能正常運作
    proxy: { '/api': 'http://localhost:8000' },
  },
  test: {
    environment: 'happy-dom',
  },
})
