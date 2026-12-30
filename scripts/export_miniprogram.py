#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""导出「AI工具随手查」小程序所需的数据包（只读站点数据，不改站点）。

用法（在 tagindex-site 目录下）：
    python scripts/export_miniprogram.py
    python scripts/export_miniprogram.py --out ../tagindex-miniapp/miniprogram/data

输出（默认写到 ../tagindex-miniapp/miniprogram/data/）：
    tools-app.js      工具全量（slug/name/nameCN/icon/url/category/description/features/
                      pricing/region/platform/model/skill_level/tags/added，**不含评分**）
    scenes-app.js     场景（scenes.json）+ home_order（首页主动推荐的顺序）
    同内容的 .json 落在 ../tagindex-miniapp/build/
    远程数据包写到站点 public/data/mp-data.json + mp-version.json（小程序启动时按 hash 拉取，可不发版更新内容）

数据来源：
    src/data/tools.json        工具主数据（唯一事实来源）
    src/data/categories.json   分类
    src/data/scenes.json       场景（picks/steps/faq）

注意：工具评分已于 2026-12-28 按要求从小程序全部去掉（展示、排序权重、同分比较都不用评分）。
"""
import argparse
import hashlib
import json
import sys
from datetime import date
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
DEFAULT_OUT = SITE.parent / "tagindex-miniapp" / "miniprogram" / "data"

# 首页「按场景找工具」区块展示哪些场景、什么顺序（改这里，不要写死在页面里）
# 与站点首页「常用入口」对齐（做 PPT、写论文、AI 绘画、AI 编程、做短视频、翻译、会议纪要）+ 教师角色
HOME_ORDER = ["ppt", "paper", "imagegen", "aicode", "shortvideo", "translate", "meeting", "teacher"]


def load_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def trim_scene(s: dict) -> dict:
    return {
        "id": s["id"],
        "type": s.get("type", "task"),
        "emoji": s.get("emoji", "🎯"),
        "label": s.get("label", ""),
        "tagline": s.get("tagline", ""),
        "title": s.get("title", s.get("label", "")),
        "h1": s.get("h1", s.get("title", s.get("label", ""))),
        "lead": s.get("lead", ""),
        "quick": s.get("quick", []),
        "picks": s.get("picks", []),
        "steps": s.get("steps", []),
        "faq": s.get("faq", []),
        "related": s.get("related", []),
        "reviewed_at": s.get("reviewed_at", ""),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DEFAULT_OUT), help="小程序 miniprogram/data 目录")
    args = ap.parse_args()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    build_dir = out_dir.parent.parent / "build"
    build_dir.mkdir(parents=True, exist_ok=True)

    tools = load_json(SITE / "src" / "data" / "tools.json")
    cats = load_json(SITE / "src" / "data" / "categories.json")
    scenes_doc = load_json(SITE / "src" / "data" / "scenes.json")
    # 真实 logo 索引（由 tagindex-miniapp/scripts/build-logos.cjs 生成；没有就全部回退首字色块）
    logo_path = SITE.parent / "tagindex-miniapp" / "build" / "logos-index.json"
    logo_index = load_json(logo_path).get("logos", {}) if logo_path.exists() else {}
    site_logo_path = SITE / "src" / "data" / "logos.json"
    site_logos = load_json(site_logo_path) if site_logo_path.exists() else {}

    items = []
    for t in tools:
        items.append(
            {
                "slug": t["slug"],
                "name": t["name"],
                "nameCN": t.get("nameCN", ""),
                "icon": t.get("icon", "🔧"),
                "url": t.get("url", ""),
                "category": t.get("category", ""),
                "description": t.get("description", ""),
                "features": t.get("features", []),
                "pricing": t.get("pricing", ""),
                "region": t.get("region", ""),
                "platform": t.get("platform", []),
                "model": t.get("model", ""),
                "skill_level": t.get("skill_level", ""),
                "tags": t.get("tags", []),
                "added": t.get("added", ""),
                "logo": (logo_index.get(t["slug"]) or {}).get("file", ""),
                "logoDark": bool((logo_index.get(t["slug"]) or {}).get("onDark", False)),
            }
        )
    items.sort(key=lambda x: x["slug"])

    added_dates = sorted({t.get("added", "") for t in tools if t.get("added")})
    updated = added_dates[-1] if added_dates else date.today().isoformat()
    payload = {
        "version": f"{updated}.{len(items)}",
        "updated": updated,
        "exported": date.today().isoformat(),
        "cats": [
            {"id": c["id"], "name": c["name"], "icon": c.get("icon", ""), "color": c.get("color", "#6366f1")}
            for c in cats
        ],
        "tools": items,
    }

    scenes = [trim_scene(s) for s in scenes_doc.get("scenes", [])]
    ids = {s["id"] for s in scenes}
    home_order = [i for i in HOME_ORDER if i in ids]

    # 内容指纹：工具/场景/分类任一字段变化都会变，小程序靠它判断要不要拉远程数据
    fp_src = json.dumps(
        {"version": payload["version"], "updated": updated, "cats": payload["cats"], "tools": items,
         "scenes_updated": scenes_doc.get("updated", updated), "home_order": home_order, "scenes": scenes},
        ensure_ascii=False, sort_keys=True, separators=(",", ":"),
    )
    content_hash = hashlib.sha1(fp_src.encode("utf-8")).hexdigest()[:12]
    payload["hash"] = content_hash

    scenes_payload = {
        "updated": scenes_doc.get("updated", updated),
        "home_order": home_order,
        "scenes": scenes,
        "hash": content_hash,
    }

    head = (
        "// 自动生成，请勿手改 —— 由 tagindex-site/scripts/export_miniprogram.py 导出\n"
        f"// 数据版本 {payload['version']}（导出 {payload['exported']}）\n"
    )
    for name, obj in (("tools-app", payload), ("scenes-app", scenes_payload)):
        js = head + "module.exports = " + json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + ";\n"
        (out_dir / f"{name}.js").write_text(js, encoding="utf-8", newline="\n")
        (build_dir / f"{name}.json").write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")

    # ---------- 远程数据包（启动时拉取，可不发版更新内容）----------
    # 写到站点 public/data/：构建部署后即 https://tagindex.cn/data/mp-data.json 与 mp-version.json
    remote_dir = SITE / "public" / "data"
    remote_dir.mkdir(parents=True, exist_ok=True)
    remote_tools = []
    for t in tools:
        sm = site_logos.get(t["slug"]) or {}
        ft = (site_logos.get(t["slug"]) or {}).get("file", "")
        remote_tools.append(
            {
                "slug": t["slug"],
                "name": t["name"],
                "nameCN": t.get("nameCN", ""),
                "icon": t.get("icon", "🔧"),
                "url": t.get("url", ""),
                "category": t.get("category", ""),
                "description": t.get("description", ""),
                "features": t.get("features", []),
                "pricing": t.get("pricing", ""),
                "region": t.get("region", ""),
                "platform": t.get("platform", []),
                "model": t.get("model", ""),
                "skill_level": t.get("skill_level", ""),
                "tags": t.get("tags", []),
                "added": t.get("added", ""),
                # 远程包里 logo 用站点路径（/logos/<slug>.png）；小程序端已打包的同名 logo 仍优先用本地文件
                "logo": ft if ft else "",
                "logoDark": bool(sm.get("on_dark", False)),
            }
        )
    remote_tools.sort(key=lambda x: x["slug"])
    remote_doc = {
        "version": payload["version"],
        "updated": updated,
        "exported": payload["exported"],
        "hash": content_hash,
        "cats": payload["cats"],
        "tools": remote_tools,
        "scenesUpdated": scenes_doc.get("updated", updated),
        "home_order": home_order,
        "scenes": scenes,
    }
    version_doc = {
        "version": payload["version"],
        "updated": updated,
        "scenesUpdated": scenes_doc.get("updated", updated),
        "exported": payload["exported"],
        "hash": content_hash,
        "tools": len(remote_tools),
        "scenes": len(scenes),
    }
    (remote_dir / "mp-data.json").write_text(
        json.dumps(remote_doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n"
    )
    (remote_dir / "mp-version.json").write_text(
        json.dumps(version_doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n"
    )
    print(f"[ok] 远程包 → public/data/mp-data.json ({(remote_dir / 'mp-data.json').stat().st_size // 1024} KB) + mp-version.json hash={content_hash}")

    print(f"[ok] 工具 {len(items)} 条 → {out_dir / 'tools-app.js'} ({(out_dir / 'tools-app.js').stat().st_size // 1024} KB)")
    print(f"[ok] 场景 {len(scenes)} 个 → {out_dir / 'scenes-app.js'} ({(out_dir / 'scenes-app.js').stat().st_size // 1024} KB)")
    n_logo = sum(1 for x in items if x.get("logo"))
    print(f"[ok] logo {n_logo}/{len(items)} 条（其余回退 emoji 图标）")
    print(f"[ok] version={payload['version']}  updated={payload['updated']}  home_order={home_order}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
