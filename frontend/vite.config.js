import {defineConfig} from 'vite';
export default defineConfig({
  server: {proxy: {'/api': {target: process.env.VITE_API_TARGET || 'http://localhost:8000',
    rewrite: path => path.replace(/^\/api/, '')}}}
});
