// 站内搜索客户端：Fuse.js 模糊 + 子串直击，首页下拉与 /search 页共用
import Fuse from 'fuse.js';

export interface SearchTool {
  slug: string;
  name: string;
  nameCN: string;
  icon: string;
  logo?: string;
  logoOnDark?: boolean;
  category: string;
  description: string;
  features: string[];
  pricing: string;
  pricingCls: string;
  region: string;
  regionLabel: string;
  tags: string[];
  added: string;
}

let indexPromise: Promise<SearchTool[]> | null = null;
let fusePromise: Promise<Fuse<SearchTool>> | null = null;

export function loadIndex(): Promise<SearchTool[]> {
  if (!indexPromise) {
    indexPromise = fetch('/data/tools-search.json')
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      })
      .catch((e) => {
        indexPromise = null;
        throw e;
      });
  }
  return indexPromise;
}

export function loadFuse(): Promise<Fuse<SearchTool>> {
  if (!fusePromise) {
    fusePromise = loadIndex().then(
      (items) =>
        new Fuse(items, {
          keys: [
            { name: 'nameCN', weight: 0.4 },
            { name: 'name', weight: 0.35 },
            { name: 'slug', weight: 0.2 },
            { name: 'tags', weight: 0.16 },
            { name: 'description', weight: 0.1 },
            { name: 'features', weight: 0.08 },
          ],
          threshold: 0.26,
          ignoreLocation: true,
          minMatchCharLength: 2,
          shouldSort: true,
        })
    );
  }
  return fusePromise;
}

/** 把文本拆成「词」：小写后按非字母数字切分（用于短查询的前缀匹配，避免 "pi" 命中 "api"） */
function wordTokens(text: string): string[] {
  return text.toLowerCase().split(/[^a-z0-9]+/).filter(Boolean);
}

const SHORT_ASCII = /^[a-z0-9]{1,3}$/;

/**
 * 同步检索（排序）：分档直击，越靠前越相关。
 * - 1–3 位纯英文/数字的短查询只做「词首前缀」匹配（"pi" → PiCode / PicklePort，不会命中 "api" 里的 pi）
 * - 其它查询做子串匹配（中文无分词，子串最稳）
 * 档位：0 = 名称/别名/slug 命中，2 = 标签命中，4 = 描述/功能命中；同档按原顺序。
 */
export function searchSync(items: SearchTool[], query: string): SearchTool[] {
  const q = query.trim().toLowerCase();
  if (!q) return [];
  const short = SHORT_ASCII.test(q);
  const hits: { t: SearchTool; tier: number; i: number }[] = [];
  items.forEach((t, i) => {
    const nameHay = [t.nameCN, t.name, t.slug].join(' ').toLowerCase();
    const tagHay = (t.tags || []).join(' ').toLowerCase();
    const bodyHay = [t.description, ...(t.features || [])].join(' ').toLowerCase();
    let tier = -1;
    if (short) {
      if (wordTokens(nameHay).some((w) => w.startsWith(q))) tier = 0;
      else if (wordTokens(tagHay).some((w) => w.startsWith(q))) tier = 2;
      else if (wordTokens(bodyHay).some((w) => w.startsWith(q))) tier = 4;
    } else {
      if (nameHay.includes(q)) tier = 0;
      else if (tagHay.includes(q)) tier = 2;
      else if (bodyHay.includes(q)) tier = 4;
    }
    if (tier >= 0) hits.push({ t, tier, i });
  });
  hits.sort((a, b) => a.tier - b.tier || a.i - b.i);
  return hits.map((h) => h.t);
}

/** 返回结果：先分档直击，零命中才走 Fuse 模糊纠错 */
export async function searchTools(query: string): Promise<SearchTool[]> {
  const q = query.trim();
  if (!q) return [];
  const [fuse, items] = await Promise.all([loadFuse(), loadIndex()]);
  const direct = searchSync(items, q);
  if (direct.length > 0) return direct;
  // 中文短语常常不是原文里的连续子串（如「写文章」 vs 描述里的「写作」「文章」）：
  // 按 2-gram + 单字覆盖率打分兜底，再交给 Fuse 纠错
  const partial = searchPartial(items, q);
  if (partial.length > 0) return partial;
  return fuse.search(q).map((r) => r.item);
}

/**
 * 部分匹配兜底：把查询拆成 2-gram 与单字，按命中覆盖率给每款工具打分（名称/标签权重更高）。
 * 只返回覆盖率 >= 0.5 的结果；短中文查询（≥2 字）尤其有效。
 */
export function searchPartial(items: SearchTool[], query: string): SearchTool[] {
  const q = query.trim().toLowerCase().replace(/\s+/g, ' ');
  if (q.length < 2) return [];
  const compact = q.replace(/\s+/g, '');
  const grams: string[] = [];
  for (let i = 0; i < compact.length - 1; i++) grams.push(compact.slice(i, i + 2));
  const chars = [...new Set(compact.split(''))];
  const words = q.split(' ').filter((w) => w.length >= 2);
  const total = grams.length * 2 + chars.length;
  if (total === 0) return [];

  const scored: { t: SearchTool; score: number; i: number }[] = [];
  items.forEach((t, i) => {
    const head = [t.nameCN, t.name, t.slug].join(' ').toLowerCase();
    const tagHay = (t.tags || []).join(' ').toLowerCase();
    const body = [t.description, ...(t.features || [])].join(' ').toLowerCase();
    const all = `${head} ${tagHay} ${body}`;

    let hit = 0;
    for (const g of grams) if (all.includes(g)) hit += 2;
    for (const c of chars) if (all.includes(c)) hit += 1;
    // 名称/标签额外加权，避免只靠描述里的零散字凑分
    let bonus = 0;
    for (const g of grams) if (head.includes(g)) bonus += 2;
    for (const w of words) if (head.includes(w) || tagHay.includes(w)) bonus += 2;
    const score = (hit + bonus) / total;
    if (hit / total >= 0.5) scored.push({ t, score, i });
  });
  scored.sort((a, b) => b.score - a.score || a.i - b.i);
  return scored.map((x) => x.t);
}

/** 工具 logo（官方 logo 优先，缺省回退 emoji icon）——客户端拼 HTML 用 */
export function logoHtml(
  t: { name: string; icon: string; logo?: string; logoOnDark?: boolean },
  cls = 'w-10 h-10 text-2xl',
): string {
  if (t.logo) {
    const bg = t.logoOnDark ? 'bg-gray-800' : 'bg-gray-50 border border-gray-100';
    return `<span class="inline-flex shrink-0 items-center justify-center rounded-xl overflow-hidden ${bg} ${cls}"><img src="${t.logo}" alt="${t.name} logo" width="128" height="128" loading="lazy" decoding="async" class="w-full h-full object-contain p-[6%]" /></span>`;
  }
  return `<span class="inline-flex shrink-0 items-center justify-center ${cls}">${t.icon}</span>`;
}

/** 与首页「最新收录」卡片同款的 HTML（供 /search 客户端渲染） */
export function cardHtml(t: SearchTool): string {
  const tags = (t.tags || [])
    .slice(0, 3)
    .map((tag) => `<span class="inline-block px-2 py-0.5 rounded-full text-xs text-indigo-600 bg-indigo-50 border border-indigo-100">${tag}</span>`)
    .join('');
  const extra = (t.tags || []).length > 3 ? `<span class="text-xs text-gray-400">+${t.tags.length - 3}</span>` : '';
  return `<a href="/tools/${t.slug}/" data-added="${t.added}" class="tool-card block bg-white rounded-xl border border-gray-100 p-5 hover:border-indigo-200">
    <div class="flex items-start justify-between mb-3">
      <div class="flex items-center gap-3">
        ${logoHtml(t)}
        <div>
          <h3 class="font-semibold text-gray-900 text-sm leading-tight">${t.nameCN}</h3>
          <p class="text-xs text-gray-400">${t.name}</p>
        </div>
      </div>
    </div>
    <p class="text-xs text-gray-500 mb-2 line-clamp-2 leading-relaxed">${t.description}</p>
    ${t.added ? `<div class="text-xs text-gray-300 mb-2">📅 ${t.added}</div>` : ''}
    <div class="flex flex-wrap gap-1.5 mb-2">
      <span class="inline-block px-2 py-0.5 rounded-full text-xs font-medium border ${t.pricingCls}">${t.pricing}</span>
      <span class="inline-block px-2 py-0.5 rounded-full text-xs text-gray-500 bg-gray-50 border border-gray-200">${t.regionLabel}</span>
      ${tags}${extra}
    </div>
  </a>`;
}

// 供 SearchBar 的 inline 脚本使用
declare global {
  interface Window {
    __tagIndex?: { loadFuse: typeof loadFuse; search: typeof searchTools; logoHtml: typeof logoHtml };
  }
}

/* ---------------- 场景（use case）搜索 ---------------- */

export interface SceneHit {
  id: string;
  type: string;
  emoji: string;
  label: string;
  tagline: string;
}

interface SceneDoc {
  id: string;
  type: string;
  emoji: string;
  zh: { label: string; tagline: string; hay: string };
  en: { label: string; tagline: string; hay: string };
}

let scenesPromise: Promise<SceneDoc[]> | null = null;

export function loadScenes(): Promise<SceneDoc[]> {
  if (!scenesPromise) {
    scenesPromise = fetch('/data/scenes-search.json')
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      })
      .catch((e) => {
        scenesPromise = null;
        throw e;
      });
  }
  return scenesPromise;
}

function scoreScene(doc: SceneDoc, q: string, lang: 'zh' | 'en'): number {
  const d = doc[lang];
  if (!d) return 0;
  const hay = d.hay || '';
  const label = (d.label || '').toLowerCase();
  const tagline = (d.tagline || '').toLowerCase();
  const ql = q.toLowerCase().replace(/\s+/g, ' ').trim();
  const compact = ql.replace(/\s+/g, '');
  if (!ql) return 0;
  if (label.includes(ql)) return 6;
  if (tagline.includes(ql)) return 5;
  if (hay.includes(ql)) return 4;
  if (/[\u4e00-\u9fff]/.test(compact)) {
    // 中文短语：2-gram + 单字覆盖率（「写论文」→「论文」命中即可）
    const grams: string[] = [];
    for (let i = 0; i < compact.length - 1; i++) grams.push(compact.slice(i, i + 2));
    const chars = [...new Set(compact.split(''))];
    const total = grams.length * 2 + chars.length;
    if (!total) return 0;
    let hit = 0;
    for (const g of grams) if (hay.includes(g)) hit += 2;
    for (const c of chars) if (hay.includes(c)) hit += 1;
    const ratio = hit / total;
    return ratio >= 0.5 ? 1 + ratio * 2 : 0;
  }
  // 英文：按词匹配，全部出现最好，半数以上给低分
  const words = ql.split(/\s+/).filter((w) => w.length >= 2);
  if (!words.length) return 0;
  const hits = words.filter((w) => hay.includes(w)).length;
  if (hits === words.length) return 2 + words.length * 0.3;
  return hits / words.length >= 0.5 ? hits / words.length : 0;
}

/** 按关键词匹配「场景 / use case」，返回按相关度排序的前 N 条 */
export async function searchScenes(query: string, lang: 'zh' | 'en' = 'zh', limit = 6): Promise<SceneHit[]> {
  const q = query.trim();
  if (!q) return [];
  let docs: SceneDoc[];
  try {
    docs = await loadScenes();
  } catch {
    return [];
  }
  const scored = docs
    .map((d, i) => ({ d, s: scoreScene(d, q, lang), i }))
    .filter((x) => x.s > 0)
    .sort((a, b) => b.s - a.s || a.i - b.i)
    .slice(0, limit);
  return scored.map(({ d }) => ({
    id: d.id,
    type: d.type,
    emoji: d.emoji,
    label: d[lang].label,
    tagline: d[lang].tagline,
  }));
}
