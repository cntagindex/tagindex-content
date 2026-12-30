// 英文界面（/en/*）的辅助数据与文案生成
import toolsEnJson from '../data/tools.en.json';
import tagsEnJson from '../data/tags.en.json';
import catsEnJson from '../data/categories.en.json';
import featuresEnJson from '../data/features.en.json';
import modelsEnJson from '../data/models.en.json';
import scenesEnJson from '../data/scenes.en.full.json';
import scenesLabelEnJson from '../data/scenes.en.json';
import type { ToolItem } from './tools';
import type { Scene } from './scenes';
import { CATEGORIES, type Category } from './content';
import { PRICING_META } from './site';

const descMap = toolsEnJson as Record<string, string>;
const tagMap = tagsEnJson as Record<string, string>;
const catMap = catsEnJson as Record<string, { name: string; description: string }>;
const featMap = featuresEnJson as Record<string, string>;
const modelMap = modelsEnJson as Record<string, string>;

export const EN_TOOL_DESCS = descMap;

/** 英文场景数据（与中文 scenes.json 同结构，文案为英文；label 也换成英文短名） */
const sceneLabelEn = scenesLabelEnJson as Record<string, string>;
export const SCENES_EN: Scene[] = (scenesEnJson as unknown as Scene[]).map((s) => ({
  ...s,
  label: sceneLabelEn[s.id] || s.label,
}));
export const SCENE_EN_BY_ID: Record<string, Scene> = Object.fromEntries(SCENES_EN.map((s) => [s.id, s]));

export interface EnCategory extends Category {
  enName: string;
  enDescription: string;
}

export const CATEGORIES_EN: EnCategory[] = CATEGORIES.map((c) => ({
  ...c,
  enName: catMap[c.id]?.name || c.id,
  enDescription: catMap[c.id]?.description || c.description,
}));

export function categoryEn(id: string): EnCategory | undefined {
  return CATEGORIES_EN.find((c) => c.id === id);
}

/** 工具在英文页面的显示名（用英文名，缺失时才退回中文名） */
export function toolName(t: ToolItem): string {
  return (t.name || t.nameCN || t.slug).trim();
}

export function descEn(t: ToolItem): string {
  return descMap[t.slug] || t.description;
}

export function tagEn(tag: string): string {
  return tagMap[tag] || tag;
}

export function skillsEn(t: ToolItem): string[] {
  const out: string[] = [];
  for (const f of t.features || []) {
    const v = featMap[f];
    if (v) out.push(v);
  }
  return out;
}

export function modelEn(t: ToolItem): string {
  if (!t.model) return '';
  return modelMap[t.model] || t.model;
}

export const PRICING_EN: Record<string, { label: string; cls: string }> = Object.fromEntries(
  Object.entries(PRICING_META).map(([k, v]) => [
    k,
    {
      label: { 免费: 'Free', 免费试用: 'Free trial', 付费: 'Paid', 开源: 'Open source', 按量计费: 'Pay as you go', 企业版: 'Enterprise' }[k] || k,
      cls: v.cls,
    },
  ]),
);

export function pricingEn(pricing: string): { label: string; cls: string } {
  return PRICING_EN[pricing] || { label: pricing, cls: 'bg-gray-50 text-gray-600 border-gray-200' };
}

const REGION_EN: Record<string, string> = {
  国内: 'China (direct access)',
  海外: 'Global (network setup may be needed)',
};

export function regionEn(region?: string): string {
  return REGION_EN[region || ''] || 'Not specified';
}

const SKILL_EN: Record<string, string> = {
  零门槛: 'No setup needed',
  初级: 'Beginner friendly',
  中级: 'Intermediate',
  专业: 'Advanced / professional',
  需基础: 'Basic knowledge needed',
};

export function skillEn(level?: string): string {
  return SKILL_EN[level || ''] || level || 'All levels';
}

const PLATFORM_EN: Record<string, string> = {
  小程序: 'Mini program',
  浏览器插件: 'Browser extension',
  Chrome扩展: 'Chrome extension',
  桌面客户端: 'Desktop app',
  插件: 'Extension',
  自托管: 'Self-hosted',
};

export function platformEn(p: string): string {
  return PLATFORM_EN[p] || p;
}

export function platformsEn(t: ToolItem): string[] {
  return (t.platform || []).map(platformEn);
}

export function pricingSentenceEn(pricing: string): string {
  switch (pricing) {
    case '免费':
      return 'is listed as Free and can be used right away; check the official site for any paid tiers.';
    case '免费试用':
      return 'offers a free trial, so you can try it before paying; quotas and pricing are set by the official site.';
    case '开源':
      return 'is listed as open source and can be self-hosted; check the repository or official site for hosted pricing.';
    case '按量计费':
      return 'uses pay-as-you-go pricing that scales with usage; see the official pricing page for unit prices.';
    case '企业版':
      return 'is an enterprise product that usually requires contacting sales; see the official site for plans and quotes.';
    case '付费':
      return 'is a paid product; check the official site for pricing and whether a free tier exists.';
    default:
      return `is listed with the pricing type "${pricing}"; check the official site for details.`;
  }
}

export function regionSentenceEn(region?: string): string {
  if (region === '国内') return 'is a China-based service and is usually directly accessible; availability is subject to the official site.';
  if (region === '海外') return 'is an overseas service, so access may need a compliant network environment; see the official site for details.';
  return 'region information is not available yet; please check the official site.';
}

/** 「适合谁」英文 */
export function audienceTextEn(t: ToolItem): string {
  const cat = categoryEn(t.category);
  const level = skillEn(t.skill_level);
  const tags = (t.tags || []).slice(0, 3).map(tagEn).join(', ');
  const plats = platformsEn(t).join(' / ');
  const base = `${toolName(t)} is listed under ${cat ? cat.enName : 'AI tools'} with a difficulty level of "${level}"`;
  const tail = [tags ? `covering ${tags}` : '', plats ? `available on ${plats}` : ''].filter(Boolean).join(', ');
  return `${base}${tail ? `, ${tail}` : ''}.`;
}

/** 工具页 FAQ（英文，可见文本与 FAQPage 结构化数据一致） */
export function toolFaqEn(tool: ToolItem, related: ToolItem[]): { q: string; a: string }[] {
  const nm = toolName(tool);
  const qas = [
    { q: `Is ${nm} free?`, a: `${nm} ${pricingSentenceEn(tool.pricing)}` },
    {
      q: `Which platforms does ${nm} support?`,
      a: `Our listing shows ${nm} supports: ${platformsEn(tool).join(', ') || 'not specified'}.`,
    },
    {
      q: `Can ${nm} be used from mainland China?`,
      a: `${nm} ${regionSentenceEn(tool.region)}`,
    },
  ];
  if (related.length > 0) {
    qas.push({
      q: `What tools are similar to ${nm}?`,
      a: `Similar tools in our directory include ${related.map(toolName).join(', ')}; compare pricing, platforms and use cases on their pages.`,
    });
  }
  return qas;
}

/** 对比页「怎么选」英文 */
export function compareAdviceEn(a: ToolItem, b: ToolItem): string[] {
  const out: string[] = [];
  const an = toolName(a);
  const bn = toolName(b);
  if (a.pricing !== b.pricing) {
    out.push(
      `Different pricing models: ${an} is ${pricingEn(a.pricing).label}, ${bn} is ${pricingEn(b.pricing).label}. If budget matters or you want a small pilot first, start from a free or trial tier.`,
    );
  }
  if (a.region !== b.region) {
    const domestic = a.region === '国内' ? a : b;
    const other = a.region === '国内' ? b : a;
    out.push(
      `Different regions: ${toolName(domestic)} is a China-based service that is usually directly accessible, while ${toolName(other)} is an overseas service that may need a compliant network environment. Factor access and compliance cost into your rollout.`,
    );
  }
  if (a.skill_level !== b.skill_level) {
    out.push(
      `Different learning curves: ${an} is rated "${skillEn(a.skill_level)}", ${bn} is rated "${skillEn(b.skill_level)}". For non-technical teammates, pick the one with the lower bar.`,
    );
  }
  const pa = platformsEn(a).join('/');
  const pb = platformsEn(b).join('/');
  if (pa !== pb) {
    out.push(
      `Different platforms: ${an} supports ${pa}, ${bn} supports ${pb}. Match the devices your team actually uses (Web / desktop / API).`,
    );
  }
  if (out.length === 0) out.push('Both tools are close on core attributes — run a real task on each free tier before deciding.');
  return out;
}
