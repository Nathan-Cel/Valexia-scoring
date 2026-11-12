import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// En développement (npm run dev), l'API tourne sur le port 8000.
export default defineConfig({
  plugins: [react()],
  server: { proxy: { '/api': 'http://127.0.0.1:8000' } },
})
