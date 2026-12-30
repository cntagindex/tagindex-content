// 由站内既有字段「推导」的页面内容（不引入任何外部未核实数据）
// 原则：只复述 tools.json / categories.json 里已有的字段，价格等以官网为准的措辞必须保留
import type { ToolItem } from './tools';
import categories from '../data/categories.json';

export interface Category {
  id: string;
  name: string;
  icon: string;
  description: string;
  color: string;
  tags: string[];
}

export const CATEGORIES = categories as Category[];

export function categoryOf(id: string) {
  return CATEGORIES.find((c) => c.id === id);
}

export function pricingSentence(pricing: string): string {
  switch (pricing) {
    case '免费':
      return '本站标注为「免费」，可直接使用；是否另有付费档位以官网为准。';
    case '免费试用':
      return '本站标注为「免费试用」，可以先试用再决定是否付费，额度与定价以官网为准。';
    case '开源':
      return '本站标注为「开源」，可自行部署；托管版是否收费以官方仓库/官网说明为准。';
    case '按量计费':
      return '本站标注为「按量计费」，费用随调用量变化，具体单价以官网价格页为准。';
    case '企业版':
      return '本站标注为「企业版」，通常需要商务对接，具体方案与报价以官网为准。';
    case '付费':
      return '本站标注为「付费」，属于付费产品，具体定价与是否有免费额度以官网为准。';
    default:
      return `本站标注的价格类型为「${pricing}」，具体以官网为准。`;
  }
}

export function regionSentence(region?: string): string {
  if (region === '国内') return '属于国内服务，通常可直接访问；实际可用性以官网为准。';
  if (region === '海外') return '属于海外服务，访问时可能需要合规的网络环境，具体以官网为准。';
  return '地区信息待补充，请以官网为准。';
}

/** 「适合谁」：从分类、难度、标签与平台推导 */
export function audienceText(tool: ToolItem): string {
  const cat = categoryOf(tool.category);
  const level = tool.skill_level || '各类';
  const tags = (tool.tags || []).slice(0, 3).join('、');
  const platforms = (tool.platform || []).join(' / ');
  const base = `${tool.nameCN}属于${cat ? cat.name : 'AI 工具'}分类，上手难度标注为「${level}」`;
  const tail = [
    tags ? `主要覆盖 ${tags} 等场景` : '',
    platforms ? `可在 ${platforms} 上使用` : '',
  ]
    .filter(Boolean)
    .join('，');
  return `${base}${tail ? `，${tail}` : ''}。`;
}

/** 同类工具（先同分类，再补同标签），同分时新收录的在前 */
export function relatedTools(tools: ToolItem[], tool: ToolItem, limit = 3): ToolItem[] {
  const score = (t: ToolItem) => {
    let s = 0;
    if (t.category === tool.category) s += 2;
    const shared = (t.tags || []).filter((tag) => (tool.tags || []).includes(tag)).length;
    s += shared;
    return s;
  };
  return tools
    .filter((t) => t.slug !== tool.slug)
    .map((t) => ({ t, s: score(t) }))
    .filter((x) => x.s > 0)
    .sort((a, b) => b.s - a.s || (b.t.added || '').localeCompare(a.t.added || ''))
    .slice(0, limit)
    .map((x) => x.t);
}

/** 工具页 FAQ（可见文本与 FAQPage 结构化数据必须一致） */
export function toolFaq(tool: ToolItem, related: ToolItem[]) {
  const qas = [
    { q: `${tool.nameCN}是免费的吗？`, a: `${tool.nameCN} ${pricingSentence(tool.pricing)}` },
    {
      q: `${tool.nameCN}支持哪些平台？`,
      a: `本站收录信息显示，${tool.nameCN}支持的平台包括：${(tool.platform || []).join('、') || '暂未标注'}。`,
    },
    {
      q: `${tool.nameCN}在国内可以正常使用吗？`,
      a: `${tool.nameCN} ${regionSentence(tool.region)}`,
    },
  ];
  if (related.length > 0) {
    qas.push({
      q: `有哪些和${tool.nameCN}类似的工具？`,
      a: `本站收录的同类工具包括${related.map((r) => r.nameCN).join('、')}等，可在同类推荐与对比页中查看价格、平台与适用场景的差异。`,
    });
  }
  return qas;
}

export interface Pair {
  a: ToolItem;
  b: ToolItem;
  slug: string;
  category?: Category;
}

/** 免费类（含试用/开源） */
export function isFreeish(tool: ToolItem): boolean {
  return tool.pricing === '免费' || tool.pricing === '免费试用' || tool.pricing === '开源';
}

/** 「替代品」排序：同分类 + 共享标签 + 免费优先 + 同地区，同分时新收录的在前 */
export function alternativesFor(tools: ToolItem[], tool: ToolItem, limit = 6): ToolItem[] {
  const baseFree = isFreeish(tool);
  return tools
    .filter((t) => t.slug !== tool.slug)
    .map((t) => {
      const shared = (t.tags || []).filter((x) => (tool.tags || []).includes(x)).length;
      let score = shared;
      if (t.category === tool.category) score += 2;
      if (!baseFree && isFreeish(t)) score += 1.5; // 付费工具优先给免费替代
      if (t.region === tool.region) score += 0.5;
      return { t, score, shared };
    })
    .filter((x) => x.score >= 1)
    .sort((a, b) => b.score - a.score || (b.t.added || '').localeCompare(a.t.added || ''))
    .slice(0, limit)
    .map((x) => x.t);
}

/** 哪些工具值得单独建「替代品」聚合页：付费类，且至少有 3 个候选（免费工具仍会作为替代品出现） */
export function shouldHaveAlternatives(tools: ToolItem[], tool: ToolItem): boolean {
  const paid = tool.pricing === '付费' || tool.pricing === '按量计费' || tool.pricing === '企业版';
  if (!paid) return false;
  return alternativesFor(tools, tool, 6).length >= 3;
}

/** 每个分类取最近收录的 N 款做两两对比（N 越大页数越多，注意薄页风险） */
export const PAIRS_PER_CATEGORY = 6;

export function buildPairs(tools: ToolItem[], perCategory = PAIRS_PER_CATEGORY): Pair[] {
  const pairs: Pair[] = [];
  for (const cat of CATEGORIES) {
    const top = tools
      .filter((t) => t.category === cat.id && (t.description || '').length > 20)
      .sort((x, y) => (y.added || '').localeCompare(x.added || '') || x.slug.localeCompare(y.slug))
      .slice(0, perCategory);
    for (let i = 0; i < top.length; i++) {
      for (let j = i + 1; j < top.length; j++) {
        const a = top[i];
        const b = top[j];
        pairs.push({ a, b, slug: `${a.slug}-vs-${b.slug}`, category: cat });
      }
    }
  }
  return pairs;
}

/** 对比页「怎么选」：只对确实存在差异的字段发表意见 */
export function compareAdvice(a: ToolItem, b: ToolItem): string[] {
  const out: string[] = [];
  if (a.pricing !== b.pricing) {
    out.push(
      `价格类型不同：${a.nameCN}为「${a.pricing}」，${b.nameCN}为「${b.pricing}」。预算敏感或想先小规模验证的，可以先从免费/试用档位开始。`
    );
  }
  if (a.region !== b.region) {
    const domestic = a.region === '国内' ? a : b;
    out.push(
      `访问地区不同：${domestic.nameCN}属于国内服务，通常可直接访问；另一款为海外服务，可能需要合规的网络环境。团队落地时优先考虑访问与合规成本。`
    );
  }
  if (a.skill_level !== b.skill_level) {
    out.push(
      `上手难度不同：${a.nameCN}标注为「${a.skill_level}」，${b.nameCN}标注为「${b.skill_level}」。给非技术同事用，选门槛更低的那款。`
    );
  }
  const pa = (a.platform || []).join('/');
  const pb = (b.platform || []).join('/');
  if (pa !== pb) {
    out.push(`支持平台不同：${a.nameCN}支持 ${pa}，${b.nameCN}支持 ${pb}。以团队实际终端（Web / 客户端 / API）为准。`);
  }
  if (out.length === 0) out.push('两款工具的核心属性接近，建议各用免费额度跑一遍真实任务再决定。');
  return out;
}
