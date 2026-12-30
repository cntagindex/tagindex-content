// 每日热点数据访问层：读取 scripts/daily_ingest.py 产出的 src/data/daily/*.json
import indexData from '../data/daily/index.json';
import topicsData from '../data/daily/topics.json';

const modules = import.meta.glob('../data/daily/*.json', { eager: true }) as Record<string, any>;
const DATE_RE = /(\d{4}-\d{2}-\d{2})\.json$/;

export interface DayMeta {
  date: string;
  counts: Record<string, number>;
  has: string[];
  ai_headline: string;
  data_mainline: string;
  hot_top: string;
  movie_top: string;
}

export const DAY_META: DayMeta[] = (indexData as any).days || [];
export const UPDATED_AT: string = (indexData as any).updated_at || '';
export const LATEST_DATE: string = DAY_META[0]?.date || '';
export const ALL_DATES: string[] = DAY_META.map((d) => d.date);
export const TOPICS: Record<string, any> = (topicsData as any).topics || {};
export const TOPICS_UPDATED_AT: string = (topicsData as any).updated_at || '';

const DAY_CACHE: Record<string, any> = {};
for (const [path, mod] of Object.entries(modules)) {
  const m = path.match(DATE_RE);
  if (!m) continue;
  DAY_CACHE[m[1]] = (mod as any).default ?? mod;
}

export function getDay(date: string): any | null {
  return DAY_CACHE[date] || null;
}

export function getSiblings(date: string): { prev: string | null; next: string | null } {
  const i = ALL_DATES.indexOf(date);
  if (i < 0) return { prev: null, next: null };
  // ALL_DATES 倒序：索引更小 = 更新
  return { prev: ALL_DATES[i + 1] || null, next: ALL_DATES[i - 1] || null };
}

export function getMeta(date: string): DayMeta | undefined {
  return DAY_META.find((d) => d.date === date);
}

export function weekdayCN(date: string): string {
  try {
    return new Date(date + 'T12:00:00+08:00').toLocaleDateString('zh-CN', {
      weekday: 'long', timeZone: 'Asia/Shanghai',
    });
  } catch {
    return '';
  }
}

export const SOURCE_LABEL: Record<string, string> = {
  ai: 'AI 看点',
  data: '数据热点',
  hot: '全网热榜',
  movie: '电影资讯',
};

export const KIND_LABEL: Record<string, string> = {
  org: '公司 / 机构',
  person: '人物',
  event: '事件 / 主题',
};
