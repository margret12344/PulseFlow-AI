import { fileURLToPath } from 'node:url';
import tailwind from '@tailwindcss/vite';
import react from '@vitejs/plugin-react';
import { loadEnv } from 'vite';
import { defineConfig } from 'vitest/config';

export default defineConfig(({ mode }) => {
  const base = loadEnv(mode, process.cwd()).VITE_API_BASE_URL || 'http://127.0.0.1:8000';
  return {
    plugins: [react(), tailwind()],
    resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
    server: {
      host: '127.0.0.1', port: 5173, strictPort: true,
      proxy: {
        '^/api/': { target: base, changeOrigin: true, rewrite: (path) => path.replace(/^\/api/, '') },
      },
    },
    test: { environment: 'jsdom', setupFiles: ['./src/test/setup.ts'] },
  };
});
