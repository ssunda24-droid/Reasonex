import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  // Always use this port, because the backend only accepts calls from this address.
  server: { port: 5173, strictPort: true },
})
