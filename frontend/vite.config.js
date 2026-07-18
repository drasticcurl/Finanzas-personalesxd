import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// El backend se sirve bajo /api (mismo origen vía Caddy en producción).
// En desarrollo, proxy hacia el backend local.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
})
