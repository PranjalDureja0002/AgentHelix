import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 3200,
    strictPort: true,
    // Bind IPv4 explicitly. Vite's default resolves `localhost` to ::1 only on
    // Windows, so http://127.0.0.1:3200 refuses the connection while
    // http://localhost:3200 works -- and every Helix backend is on 127.0.0.1.
    // Half the stack answering on one loopback and half on the other is a
    // confusing ten minutes nobody needs.
    host: '127.0.0.1',
  },
})
