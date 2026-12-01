import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

const apiProxy = {
  '/api': {
    target: process.env.API_PROXY_TARGET || 'http://127.0.0.1:8000',
  },
  '/asistencia': {
    target: process.env.ASISTENCIA_PROXY_TARGET || 'http://127.0.0.1:8001',
    rewrite: (ruta) => ruta.replace(/^\/asistencia/, ''),
  },
}

export default defineConfig({
  plugins: [react()],
  server: { proxy: apiProxy },
  preview: { proxy: apiProxy },
})
