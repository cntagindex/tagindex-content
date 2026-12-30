// 场景推荐（/scenes）：按角色 / 任务的策展页数据与工具查找
import scenesData from '../data/scenes.json';
import { TOOLS, isFreeish, type ToolItem } from './tools';

export interface SceneQuick {
  task: string;
  sub?: string;
  first: string;
  alt?: string[];
}

export interface ScenePick {
  slug: string;
  fit: string;
  why: string;
  note?: string;
}

export interface SceneStep {
  k: string;
  title: string;
  desc: string;
  slugs: string[];
}

export interface SceneFaq {
  q: string;
  a: string;
}

export interface Scene {
  id: string;
  type: 'role' | 'task';
  emoji: string;
  label: string;
  tagline: string;
  title: string;
  description: string;
  h1: string;
  lead: string;
  quick: SceneQuick[];
  picks: ScenePick[];
  steps: SceneStep[];
  faq: SceneFaq[];
  related: string[];
  reviewed_at: string;
  match?: {
    tags?: string[];
    keywords?: string[];
    categories?: string[];
  };
}

type RawScenes = { version: number; updated: string; scenes: Scene[] };

export const SCENES: Scene[] = (scenesData as unknown as RawScenes).scenes;

export const SCENE_BY_ID: Record<string, Scene> = Object.fromEntries(
  SCENES.map((s) => [s.id, s]),
);

const TOOL_BY_SLUG: Record<string, ToolItem> = Object.fromEntries(
  TOOLS.map((t) => [t.slug, t]),
);

export function toolOf(slug: string): ToolItem | undefined {
  return TOOL_BY_SLUG[slug];
}

/** 场景页的统计（全部由 picks 实时算，不手写） */
export function sceneStats(scene: Scene) {
  const tools = scene.picks.map((p) => toolOf(p.slug)).filter(Boolean) as ToolItem[];
  return {
    total: tools.length,
    freeish: tools.filter(isFreeish).length,
    domestic: tools.filter((t) => t.region === '国内').length,
    tools,
  };
}
