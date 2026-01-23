import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// https://vite.dev/config/
export default defineConfig({
  plugins: [vue()],
  server: {
    host: '0.0.0.0', // 允許外部連接
    port: 5173,
    watch: {
      usePolling: true, // 解決部分系統(如 Windows/WSL) 熱重載失效的問題
    }
  }
})
