import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), 'VITE_');
  const base = env.VITE_API_BASE_URL || '/api';
  const target = /^https?:\/\//.test(base) ? base : 'http://127.0.0.1:8000';
  const proxy = {
    '/api': { target, changeOrigin: true, rewrite: (path) => path.replace(/^\/api/, '') },
  };
  return {
    plugins: [react()],
    server: { proxy },
    preview: { proxy },
  };
});
