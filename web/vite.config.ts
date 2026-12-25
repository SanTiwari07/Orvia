import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import tailwindcss from '@tailwindcss/vite';
import react from '@vitejs/plugin-react';
import type { Plugin } from 'vite';
import { defineConfig } from 'vitest/config';

const path = (p: string) => fileURLToPath(new URL(p, import.meta.url));
const { name } = JSON.parse(readFileSync(path('../brand/brand.json'), 'utf8')) as { name: string };

const SERVER = process.env.SERVER ?? 'http://127.0.0.1:8000';

/** Puts the name in the page title and serves the supplied app icon as the tab icon. favicon.ico is the same picture, for whatever still asks for one. */
function brandPage(): Plugin {
  const icon = () => readFileSync(path('../brand/logo-app-icon.svg'));
  const old = () => readFileSync(path('./favicon.ico'));
  return {
    name: 'brand-page',
    transformIndexHtml: (html) => html.replaceAll('%BRAND%', name),
    configureServer: (server) => {
      server.middlewares.use('/icon.svg', (_req, res) => { res.setHeader('Content-Type', 'image/svg+xml'); res.end(icon()); });
      server.middlewares.use('/favicon.ico', (_req, res) => { res.setHeader('Content-Type', 'image/x-icon'); res.end(old()); });
    },
    generateBundle() {
      this.emitFile({ type: 'asset', fileName: 'icon.svg', source: icon() });
      this.emitFile({ type: 'asset', fileName: 'favicon.ico', source: old() });
    },
  };
}

export default defineConfig({
  plugins: [react(), tailwindcss(), brandPage()],
  resolve: { alias: { '@': path('./src') } },
  server: { port: 5180, proxy: { '/api': { target: SERVER, ws: true }, '/admin/api': SERVER, '/health': SERVER }, fs: { allow: [path('.'), path('../brand')] } },
  test: { include: ['tests/**/*.test.ts'], environment: 'node' },
});
