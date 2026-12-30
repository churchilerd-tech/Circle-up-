import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'
import { fileURLToPath } from 'node:url'

// https://vite.dev/config/
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, fileURLToPath(new URL('.', import.meta.url)), '')

  return {
    plugins: [react()],
    server: {
      proxy: {
        "/user-service": {
          target: env.USER_SERVICE_PROXY_TARGET || "http://127.0.0.1:9080",
          changeOrigin: true,
          rewrite: (path) => path.replace(/^\/user-service/, "/users"),
        },
        "/group-service": {
          target: env.GROUP_SERVICE_PROXY_TARGET || "http://127.0.0.1:8005",
          changeOrigin: true,
          rewrite: (path) => path.replace(/^\/group-service/, ""),
        },
      },
    },
  }
})
