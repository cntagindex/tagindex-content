import { defineConfig } from 'astro/config';
import tailwind from '@astrojs/tailwind';

export default defineConfig({
  site: 'https://tagindex.cn',
  integrations: [tailwind()],
  output: 'static',
  build: {
    assets: 'assets',
    inlineStylesheets: 'auto',
  },
  // 稳定资源文件名（去掉内容 hash）：CSS/JS 改名后所有 HTML 的 <link>/<script> 引用不变，
  // 这样只改样式的部署不会让 1400+ 个 HTML 全部变化 → FTPS 只传真正变动的文件。
  // 缓存策略由 public/web.config 控制：/css 与 /js 走全局 5 分钟，不再放进 1 年强缓存的 /assets。
  vite: {
    build: {
      rollupOptions: {
        output: {
          entryFileNames: 'js/[name].js',
          chunkFileNames: 'js/[name].js',
          assetFileNames: (info) => {
            const raw = (info.names && info.names[0]) || info.name || '';
            const base = String(raw).split('/').pop() || 'asset';
            if (base.endsWith('.css')) return 'css/[name][extname]';
            return 'assets/[name][extname]';
          },
        },
      },
    },
  },
});