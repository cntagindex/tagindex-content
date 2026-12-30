// 工具数据的统一类型与数据源（避免在多个 .astro / .ts 里重复声明结构）
import toolsData from '../data/tools.json';
import logosData from '../data/logos.json';

export interface ToolItem {
  slug: string;
  name: string;
  nameCN: string;
  icon: string;
  url: string;
  category: string;
  description: string;
  features?: string[];
  pricing: string;
  platform: string[];
  region: string;
  model?: string;
  tags: string[];
  skill_level?: string;
  added?: string;
  /** 官方 logo（来自 src/data/logos.json，由 scripts/fetch_logos.py 抓取）；无则回退 icon emoji */
  logo?: string;
  /** 浅色 logo（深色底才看得清） */
  logoOnDark?: boolean;
}

type LogoMeta = { file: string; kind?: string; source?: string; on_dark?: boolean };
const LOGOS = logosData as unknown as Record<string, LogoMeta>;

export const TOOLS: ToolItem[] = (toolsData as unknown as ToolItem[]).map((t) => {
  const l = LOGOS[t.slug];
  return l && l.file ? { ...t, logo: l.file, logoOnDark: !!l.on_dark } : t;
});

export function byAddedDesc(a: ToolItem, b: ToolItem): number {
  return (b.added || '').localeCompare(a.added || '');
}

/** 免费（含免费试用 / 开源）工具 */
export function isFreeish(t: ToolItem): boolean {
  return t.pricing === '免费' || t.pricing === '免费试用' || t.pricing === '开源';
}
