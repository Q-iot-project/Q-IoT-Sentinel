
import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'
import { fileURLToPath } from 'node:url'

export default defineConfig(({ mode }) => {
  const rootDir = fileURLToPath(
    new URL('../', import.meta.url)
  )

  const env = loadEnv(mode, rootDir, 'BACKEND_')
  const backendToken = env.BACKEND_API_TOKEN

  return {
    plugins: [react()],

    server: {
      host: '127.0.0.1',
      port: 5173,
      strictPort: true,

      proxy: backendToken
        ? {
            '^/api/(devices|readings|detections|security-events|alerts|ml-metrics|pqc-benchmarks)(\\?.*)?$': {
              target: 'http://127.0.0.1:8000',
              changeOrigin: true,
              headers: {
                'X-Backend-Token': backendToken
              }
            }
          }
        : {}
    }
  }
})
