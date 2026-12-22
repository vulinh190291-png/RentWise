import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

const mapTarget = 'http://127.0.0.1:' + (process.env.RW_MAP_PORT || '5175')

export default defineConfig({
  plugins: [vue()],
  server: {
    host: 'localhost',
    port: 5173,
    proxy: {
      '/map-local': { target: mapTarget, changeOrigin: true },
      '/_AMapService': { target: mapTarget, changeOrigin: true },
      '/api': {
        target: process.env.RENTWISE_API_PROXY || 'http://localhost:8080',
        changeOrigin: true,
      },
    },
  },
})
