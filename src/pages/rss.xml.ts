import type { APIRoute } from 'astro';
import { TOOLS, byAddedDesc } from '../lib/tools';
import dailyIndex from '../data/daily/index.json';

export const GET: APIRoute = () => {
  const site = 'https://tagindex.cn';
  const now = new Date().toUTCString();

  const latestDaily: any = (dailyIndex as any)?.days?.[0];

  const items = [
    ...(latestDaily
      ? [{
          title: `TagIndex 每日热点 · ${latestDaily.date} — AI 看点 / 数据热点 / 全网热榜 / 电影资讯`,
          link: `${site}/daily/`,
          description: [
            latestDaily.ai_headline ? `AI 看点：${latestDaily.ai_headline}` : '',
            latestDaily.data_mainline ? `数据热点：${latestDaily.data_mainline}` : '',
            latestDaily.hot_top ? `全网热榜：${latestDaily.hot_top}` : '',
            latestDaily.movie_top ? `电影资讯：${latestDaily.movie_top}` : '',
          ].filter(Boolean).join('；') || '当天四份日报聚合，历史按日归档。',
          pubDate: new Date(latestDaily.date).toUTCString(),
          category: '每日热点',
        }]
      : []),
    ...[...TOOLS].sort(byAddedDesc).slice(0, 10).map(t => ({
      title: `${t.icon} ${t.nameCN}（${t.pricing}）— ${t.description.slice(0, 40)}`,
      link: `${site}/tools/${t.slug}`,
      description: `${t.description} 价格类型：${t.pricing}；平台：${(t.platform || []).join('、')}。`,
      pubDate: t.added ? new Date(t.added).toUTCString() : now,
      category: '新收录工具',
    })),
    {
      title: '免费 AI 工具大全 — 不付费就能用的 AI 产品清单',
      link: `${site}/free`,
      description: '按分类整理完全免费、免费试用与开源的 AI 工具，标注地区与平台。',
      pubDate: now,
      category: '专题',
    },
    {
      title: 'AI 工具对比 — 同类工具逐项对比',
      link: `${site}/compare`,
      description: '价格类型、可用地区、支持平台与上手难度逐项对比，帮助选型。',
      pubDate: now,
      category: '专题',
    },
  ];

  const xml = `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
<channel>
  <title>TagIndex — AI 工具标签索引</title>
  <link>${site}</link>
  <description>用多维标签精准发现 AI 工具。每日热点（AI 看点 / 数据热点 / 全网热榜 / 电影资讯）+ 新工具速览。</description>
  <language>zh-CN</language>
  <atom:link href="${site}/rss.xml" rel="self" type="application/rss+xml"/>
${items.map(i => `  <item>
    <title>${escapeXml(i.title)}</title>
    <link>${i.link}</link>
    <description>${escapeXml(i.description)}</description>
    <pubDate>${i.pubDate}</pubDate>
    <category>${i.category}</category>
  </item>`).join('\n')}
</channel>
</rss>`;

  return new Response(xml, {
    headers: { 'Content-Type': 'application/rss+xml; charset=utf-8' },
  });
};

function escapeXml(s: string): string {
  return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}