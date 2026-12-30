// 静态端点：/data/tools-lite.json
// 首页「加载更多」与排序用它，避免首屏塞进全部卡片（首屏 HTML 从 ~500KB 降到 ~120KB）
import type { APIRoute } from 'astro';
import { TOOLS } from '../../lib/tools';
import { PRICING_META, REGION_LABEL } from '../../lib/site';

export const GET: APIRoute = () => {
  const data = TOOLS.map((t) => ({
    slug: t.slug,
    name: t.name,
    nameCN: t.nameCN,
    icon: t.icon,
    logo: t.logo || '',
    logoOnDark: !!t.logoOnDark,
    category: t.category,
    description: t.description,
    pricing: t.pricing,
    pricingCls: (PRICING_META[t.pricing] || { cls: 'bg-gray-50 text-gray-600 border-gray-200' }).cls,
    region: t.region,
    regionLabel: REGION_LABEL[t.region] || t.region || '地区待补充',
    tags: (t.tags || []).slice(0, 3),
    extraTags: Math.max(0, (t.tags || []).length - 3),
    added: t.added || '',
  }));

  return new Response(JSON.stringify(data), {
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'public, max-age=3600',
    },
  });
};
