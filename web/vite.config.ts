import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { '@': new URL('./src', import.meta.url).pathname.replace(/%20/g, ' ') } },
  server: { port: 5180 },
  test: { include: ['tests/**/*.test.ts'], environment: 'node' },
});
