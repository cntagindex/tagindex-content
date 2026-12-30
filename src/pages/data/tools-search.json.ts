// 静态端点：/data/tools-search.json —— 站内搜索索引（首页下拉 + /search、/en/search 页共用）
import type { APIRoute } from 'astro';
import { TOOLS } from '../../lib/tools';
import { PRICING_META, REGION_LABEL } from '../../lib/site';
import toolsEn from '../../data/tools.en.json';
import tagsEn from '../../data/tags.en.json';

const descEnMap = toolsEn as Record<string, string>;
const tagEnMap = tagsEn as Record<string, string>;
const PRICE_EN: Record<string, string> = { 免费: 'Free', 免费试用: 'Free trial', 付费: 'Paid', 开源: 'Open source', 按量计费: 'Pay as you go', 企业版: 'Enterprise' };
const REGION_EN: Record<string, string> = { 国内: 'China (direct access)', 海外: 'Global' };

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
    descriptionEn: descEnMap[t.slug] || '',
    features: t.features || [],
    pricing: t.pricing,
    pricingEn: PRICE_EN[t.pricing] || t.pricing,
    pricingCls: (PRICING_META[t.pricing] || { cls: 'bg-gray-50 text-gray-600 border-gray-200' }).cls,
    region: t.region,
    regionLabel: REGION_LABEL[t.region] || t.region || '地区待补充',
    regionEn: REGION_EN[t.region] || '—',
    tags: t.tags || [],
    tagsEn: (t.tags || []).map((g) => tagEnMap[g] || g),
    added: t.added || '',
  }));

  return new Response(JSON.stringify(data), {
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'public, max-age=1800',
    },
  });
};
