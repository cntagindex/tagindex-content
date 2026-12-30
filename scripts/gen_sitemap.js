// 生成 sitemap.xml —— 扫描 dist/ 实际产出，与线上页面 1:1 一致，永不过期。
// 用法：npm run build 之后由 postbuild 钩子自动调用；也可手动 `node scripts/gen_sitemap.js`。
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');
const DIST = path.join(ROOT, 'dist');
const SITE = 'https://tagindex.cn';

// 工具「added」日期作为更精准的 lastmod
const toolsPath = path.join(ROOT, 'src', 'data', 'tools.json');
const tools = JSON.parse(fs.readFileSync(toolsPath, 'utf8'));
const addedBySlug = {};
for (const t of tools) if (t.added) addedBySlug[t.slug] = String(t.added).slice(0, 10);

const today = () => new Date().toISOString().slice(0, 10);

function urlEntry(loc, lastmod, priority, extra = '') {
  return `  <url>\n    <loc>${loc}</loc>${extra}\n    <lastmod>${lastmod}</lastmod>\n    <priority>${priority}</priority>\n  </url>`;
}

// 首页中英互链（hreflang）
const homeAlts =
  `\n    <xhtml:link rel="alternate" hreflang="zh-CN" href="${SITE}/"/>` +
  `\n    <xhtml:link rel="alternate" hreflang="en" href="${SITE}/en/"/>` +
  `\n    <xhtml:link rel="alternate" hreflang="x-default" href="${SITE}/"/>`;

// 遍历 dist 下某类页面的子目录
function collectPages(dir, prefix, lastmodFn, priority) {
  const out = [];
  if (!fs.existsSync(dir)) return out;
  for (const name of fs.readdirSync(dir)) {
    const full = path.join(dir, name);
    if (fs.statSync(full).isDirectory()) {
      const lastmod = (lastmodFn && lastmodFn(name)) || today();
      out.push(urlEntry(`${SITE}${prefix}/${name}/`, lastmod, priority));
    }
  }
  return out;
}

const urls = [];

// 静态页（/search 已被 robots.txt Disallow + noindex，不进 sitemap；/404、/data 也不进）
const staticPages = [
  ['', '1.0'],
  ['en', '0.9'],
  ['free', '0.9'],
  ['tools', '0.9'],
  ['alternatives', '0.9'],
  ['compare', '0.8'],
  ['categories', '0.8'],
  ['tags', '0.6'],
  ['daily', '0.9'],
  ['daily/archive', '0.7'],
  ['daily/topics', '0.6'],
  ['scenes', '0.75'],
  ['submit', '0.7'],
  ['about', '0.3'],
  ['privacy', '0.3'],
];
for (const [p, priority] of staticPages) {
  const loc = p === '' ? `${SITE}/` : `${SITE}/${p}/`;
  const extra = p === '' || p === 'en' ? homeAlts : '';
  urls.push(urlEntry(loc, today(), priority, extra));
}

urls.push(...collectPages(path.join(DIST, 'categories'), '/categories', null, '0.7'));
urls.push(...collectPages(path.join(DIST, 'scenes'), '/scenes', null, '0.7'));
urls.push(...collectPages(path.join(DIST, 'compare'), '/compare', null, '0.7'));
urls.push(...collectPages(path.join(DIST, 'alternatives'), '/alternatives', null, '0.7'));
urls.push(...collectPages(path.join(DIST, 'tags'), '/tags', null, '0.5'));
// 每日热点：按日期归档（lastmod = 当天），主题页 lastmod = 今天
const dailyDir = path.join(DIST, 'daily');
if (fs.existsSync(dailyDir)) {
  for (const name of fs.readdirSync(dailyDir)) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(name)) continue;
    if (!fs.statSync(path.join(dailyDir, name)).isDirectory()) continue;
    urls.push(urlEntry(`${SITE}/daily/${name}/`, name, '0.7'));
  }
}
urls.push(...collectPages(path.join(DIST, 'daily', 'topics'), '/daily/topics', null, '0.5'));
urls.push(...collectPages(path.join(DIST, 'tools'), '/tools', (slug) => addedBySlug[slug] || today(), '0.6'));

// 英文站（/en/…）：与中文站同结构，方便分别收录；/en/search/ 为 noindex，不进 sitemap
const enDir = path.join(DIST, 'en');
if (fs.existsSync(enDir)) {
  for (const [p, priority] of [['', '0.9'], ['free', '0.8'], ['tools', '0.8'], ['alternatives', '0.8'], ['compare', '0.7'], ['categories', '0.7'], ['tags', '0.5'], ['scenes', '0.7'], ['submit', '0.6'], ['about', '0.3'], ['privacy', '0.3']]) {
    const loc = p === '' ? `${SITE}/en/` : `${SITE}/en/${p}/`;
    urls.push(urlEntry(loc, today(), priority, p === '' ? homeAlts : ''));
  }
  urls.push(...collectPages(path.join(enDir, 'categories'), '/en/categories', null, '0.6'));
  urls.push(...collectPages(path.join(enDir, 'scenes'), '/en/scenes', null, '0.6'));
  urls.push(...collectPages(path.join(enDir, 'compare'), '/en/compare', null, '0.6'));
  urls.push(...collectPages(path.join(enDir, 'alternatives'), '/en/alternatives', null, '0.6'));
  urls.push(...collectPages(path.join(enDir, 'tags'), '/en/tags', null, '0.4'));
  urls.push(...collectPages(path.join(enDir, 'tools'), '/en/tools', (slug) => addedBySlug[slug] || today(), '0.5'));
}

const xml = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n${urls.join('\n')}\n</urlset>\n`;

fs.writeFileSync(path.join(DIST, 'sitemap.xml'), xml, 'utf8');
const toolCount = collectPages(path.join(DIST, 'tools'), '/tools', null, '0.6').length;
const compareCount = collectPages(path.join(DIST, 'compare'), '/compare', null, '0.6').length;
console.log(`✅ sitemap.xml 已生成：${urls.length} 个 URL（工具页 ${toolCount} + 对比页 ${compareCount} + 分类/标签/静态页）`);
