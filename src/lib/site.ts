// 站点级共享工具：URL、slug、结构化数据
// 统一权威域名 https://tagindex.cn（裸域），与 astro.config 的 site 保持一致

export const SITE_URL = 'https://tagindex.cn';
export const SITE_NAME = 'TagIndex';

/** 中文标签 -> ASCII slug（英文标签原样小写，其余做稳定哈希） */
export function tagSlug(tag: string): string {
  if (/^[a-zA-Z0-9_-]+$/.test(tag)) return tag.toLowerCase();
  let hash = 0;
  for (let i = 0; i < tag.length; i++) {
    hash = (hash << 5) - hash + tag.charCodeAt(i);
    hash |= 0;
  }
  return 't' + Math.abs(hash).toString(36);
}

export function abs(path: string): string {
  return new URL(path, SITE_URL).href;
}

export interface Crumb {
  name: string;
  path: string;
}

export function breadcrumbSchema(crumbs: Crumb[]) {
  return {
    '@context': 'https://schema.org',
    '@type': 'BreadcrumbList',
    itemListElement: crumbs.map((c, i) => ({
      '@type': 'ListItem',
      position: i + 1,
      name: c.name,
      item: abs(c.path),
    })),
  };
}

export function faqSchema(qas: { q: string; a: string }[]) {
  return {
    '@context': 'https://schema.org',
    '@type': 'FAQPage',
    mainEntity: qas.map(({ q, a }) => ({
      '@type': 'Question',
      name: q,
      acceptedAnswer: { '@type': 'Answer', text: a },
    })),
  };
}

export function itemListSchema(name: string, items: { name: string; path: string }[]) {
  return {
    '@context': 'https://schema.org',
    '@type': 'ItemList',
    name,
    numberOfItems: items.length,
    itemListElement: items.map((it, i) => ({
      '@type': 'ListItem',
      position: i + 1,
      name: it.name,
      url: abs(it.path),
    })),
  };
}

export const PRICING_META: Record<string, { label: string; cls: string }> = {
  '免费': { label: '免费', cls: 'bg-green-50 text-green-700 border-green-200' },
  '免费试用': { label: '免费试用', cls: 'bg-blue-50 text-blue-700 border-blue-200' },
  '付费': { label: '付费', cls: 'bg-orange-50 text-orange-700 border-orange-200' },
  '开源': { label: '开源', cls: 'bg-purple-50 text-purple-700 border-purple-200' },
  '按量计费': { label: '按量计费', cls: 'bg-cyan-50 text-cyan-700 border-cyan-200' },
  '企业版': { label: '企业版', cls: 'bg-red-50 text-red-700 border-red-200' },
};

export const REGION_LABEL: Record<string, string> = {
  '国内': '🇨🇳 国内直连',
  '海外': '🌍 海外（需网络环境）',
};
