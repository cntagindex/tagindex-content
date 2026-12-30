// 静态端点：/data/scenes-search.json —— 站内搜索的「场景」索引（中英双语），供首页下拉与 /search、/en/search 匹配场景
import type { APIRoute } from 'astro';
import scenesData from '../../data/scenes.json';
import scenesEn from '../../data/scenes.en.full.json';
import sceneLabelsEn from '../../data/scenes.en.json';

type RawScene = {
  id: string;
  type: string;
  emoji: string;
  label: string;
  tagline: string;
  title: string;
  h1: string;
  lead: string;
  description: string;
  match?: { tags?: string[]; keywords?: string[] };
};
type EnScene = { id: string; label?: string; tagline?: string; title?: string; h1?: string; lead?: string; description?: string };

const zh = (scenesData as unknown as { scenes: RawScene[] }).scenes;
const enById = Object.fromEntries((scenesEn as unknown as EnScene[]).map((s) => [s.id, s]));
const labelEnMap = sceneLabelsEn as Record<string, string>;

const norm = (parts: (string | undefined | null)[]) =>
  parts.filter(Boolean).join(' ').replace(/\s+/g, ' ').trim().toLowerCase();

export const GET: APIRoute = () => {
  const data = zh.map((s) => {
    const e = enById[s.id] || {};
    const zhLabel = s.label;
    const enLabel = labelEnMap[s.id] || s.label;
    const zhKw = [...(s.match?.keywords || []), ...(s.match?.tags || [])].join(' ');
    return {
      id: s.id,
      type: s.type,
      emoji: s.emoji,
      zh: {
        label: zhLabel,
        tagline: s.tagline,
        hay: norm([zhLabel, s.tagline, s.title, s.h1, s.lead, s.description, zhKw]),
      },
      en: {
        label: enLabel,
        tagline: e.tagline || '',
        hay: norm([enLabel, e.tagline, e.title, e.h1, e.lead, e.description]),
      },
    };
  });

  return new Response(JSON.stringify(data), {
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'public, max-age=1800',
    },
  });
};
