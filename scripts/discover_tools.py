"""
AI 工具自动发现脚本 — 检查源站，输出新增工具建议
用法: python scripts/discover_tools.py
"""

import json, os, sys, hashlib
from datetime import datetime
from urllib.parse import urlsplit
import difflib

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS_PATH = os.path.join(PROJECT, "src", "data", "tools.json")

def load_existing():
    with open(TOOLS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

def get_existing_slugs(tools):
    return {t["slug"] for t in tools}

def get_existing_urls(tools):
    return {t["url"] for t in tools}

def slugify(name):
    """Generate slug from tool name"""
    s = name.lower().replace(" ", "-").replace("_", "-")
    return "".join(c for c in s if c.isalnum() or c == "-")[:40]

def print_new_tool_template():
    """Print a JSON template the user or AI agent can fill in"""
    print("""
=== 新工具添加模板 ===
复制以下 JSON，填入新工具信息后追加到 src/data/tools.json（或走 --add 自动去重写入）：

{
  "slug": "tool-slug",                # 唯一，小写英文/数字/连字符
  "name": "EnglishName",
  "nameCN": "中文名",
  "icon": "🔧",                        # 单个 emoji
  "url": "https://tool.com",          # 一律官网，禁止返佣/推广链接
  "category": "chatbot-agent",        # 见上方分类 id 列表
  "description": "一句话描述（60—120 字，写清做什么、给谁用）",
  "features": ["功能1", "功能2"],
  "pricing": "免费",                   # 只能是：免费 / 免费试用 / 付费 / 开源 / 按量计费 / 企业版
  "platform": ["Web"],                # Web / App / API / 小程序 / Windows / macOS / iOS / Android / 插件
  "region": "国内",                    # 国内 / 海外
  "model": "自研模型",
  "skill_level": "零门槛",             # 零门槛 / 需基础 / 进阶
  "tags": ["标签1", "标签2"],          # 2—5 个，优先复用站内已有标签
  "added": "YYYY-MM-DD"
}

注意（2026-12 改版后）：
- 不再接受 affiliate_url：站内已下线全部推广/返佣链接，外链只指官网。
- 新增后 /free、/tools、/compare、/alternatives、详情页正文与 sitemap 都会自动生成，无需手改页面。
""")


if __name__ == "__main__":
    tools = load_existing()
    slugs = get_existing_slugs(tools)
    urls = get_existing_urls(tools)

    print(f"📊 现有工具: {len(tools)}")
    print(f"   分类分布:")
    
    cat_count = {}
    tag_count = {}
    for t in tools:
        cat_count[t["category"]] = cat_count.get(t["category"], 0) + 1
        for tag in t["tags"]:
            tag_count[tag] = tag_count.get(tag, 0) + 1
    
    for cat, n in sorted(cat_count.items(), key=lambda x: -x[1]):
        print(f"     {cat}: {n}")
    
    print(f"\n   热门标签 Top 10:")
    for tag, n in sorted(tag_count.items(), key=lambda x: -x[1])[:10]:
        print(f"     {tag}: {n}")
    
    print(f"\n💡 提示: 将已知的源站新工具 JSON 传入 stdin，脚本自动去重并追加")
    print(f"   用法: echo '[{{...}}]' | python scripts/discover_tools.py --add")

if __name__ == "__main__" and "--add" in sys.argv:
    def norm_url(u: str) -> str:
        """规范化官网 URL 用于查重：小写 host、去 www.、去 query/fragment、去末尾斜杠 → host+path。"""
        try:
            p = urlsplit((u or "").strip())
        except Exception:
            return (u or "").strip().lower().rstrip("/")
        host = (p.hostname or "").lower()
        if host.startswith("www."):
            host = host[4:]
        path = (p.path or "").rstrip("/")
        return host + path


    def url_key(u: str) -> str:
        """查重键：优先 host+path；空路径（官网首页）只算 host。"""
        k = norm_url(u)
        return k


    if "--add" in sys.argv:
        try:
            new_tools = json.loads(sys.stdin.read())
        except Exception:
            print("❌ 无有效 JSON 输入")
            sys.exit(1)

        update_all = "--update" in sys.argv
        added = 0
        updated = 0
        skipped = 0
        today = datetime.now().strftime("%Y-%m-%d")
        by_slug = {t["slug"]: i for i, t in enumerate(tools)}
        by_urlkey = {}
        by_host = {}
        for idx, t in enumerate(tools):
            k = url_key(t.get("url", ""))
            by_urlkey.setdefault(k, idx)
            by_host.setdefault(k.split("/")[0], []).append(idx)

        def find_existing(nt):
            """按 slug → 规范化 URL → 同名（忽略大小写/空格）→ 名称高度相似 找已有条目。返回 (idx, 命中方式)。"""
            if nt.get("slug") in by_slug:
                return by_slug[nt["slug"]], "slug"
            k = url_key(nt.get("url", ""))
            if k and k in by_urlkey:
                return by_urlkey[k], "url"
            # host 相同且任一方是官网首页（无路径）→ 视为同一官网
            host = k.split("/")[0]
            if host and host in by_host:
                for idx in by_host[host]:
                    other = url_key(tools[idx].get("url", ""))
                    if "/" not in k or "/" not in other:
                        return idx, "host"
            nm = (nt.get("name") or "").strip().lower()
            nmcn = (nt.get("nameCN") or "").strip().lower()
            for idx, t in enumerate(tools):
                cand = {(t.get("name") or "").strip().lower(), (t.get("nameCN") or "").strip().lower()}
                if (nm and nm in cand) or (nmcn and nmcn in cand):
                    return idx, "name"
            return None, ""

        def similar_hint(nt):
            """按名称相似度给人工/模型一个「疑似重复」提示（不阻止写入，只提示）。"""
            nm = (nt.get("name") or nt.get("nameCN") or "").strip().lower()
            if not nm:
                return None
            best = None
            for t in tools:
                for cand in {(t.get("name") or "").strip().lower(), (t.get("nameCN") or "").strip().lower()}:
                    if not cand:
                        continue
                    r = difflib.SequenceMatcher(None, nm, cand).ratio()
                    if best is None or r > best[0]:
                        best = (r, t["slug"])
            if best and best[0] >= 0.8:
                return best
            return None

        for nt in new_tools:
            # 与改版后的站点结构对齐：去掉返佣字段
            nt.pop("affiliate_url", None)
            if not nt.get("url") or not nt.get("name"):
                print(f"   ⏭️ 跳过（缺 url/name）：{nt.get('slug') or nt.get('nameCN')}")
                skipped += 1
                continue
            if "slug" not in nt or not nt["slug"]:
                nt["slug"] = slugify(nt.get("nameCN", nt.get("name", "")))

            mode = "update" if (update_all or nt.get("update") or nt.get("mode") == "update") else "add"
            idx, how = find_existing(nt)

            if idx is not None and mode == "update":
                # 更新已有条目：只覆盖本次给出且非空的字段；slug、added 保持不变
                cur = tools[idx]
                changed = []
                for k2, v in nt.items():
                    if k2 in ("slug", "added", "update", "mode", "affiliate_url"):
                        continue
                    if v in (None, "", [], {}):
                        continue
                    if k2 == "url":
                        old_host = url_key(cur.get("url", "")).split("/")[0]
                        new_host = url_key(v).split("/")[0]
                        # 同域名换路径（首页→某个子页）不覆盖，保留 canonical 官网地址；换品牌域名才更新
                        if old_host == new_host and url_key(cur.get("url", "")) != url_key(v):
                            continue
                    if cur.get(k2) != v:
                        cur[k2] = v
                        changed.append(k2)
                cur["updated"] = today
                updated += 1
                print(f"   ✏️ 更新 {cur['slug']}（按 {how} 命中）：{', '.join(changed) or '无字段变化'}")
                continue

            if idx is not None and mode == "add":
                print(f"   ⏭️ 已存在，不新增：{tools[idx]['slug']}（按 {how} 命中，URL={tools[idx].get('url')}）")
                skipped += 1
                hint = similar_hint(nt)
                if hint:
                    print(f"      🔎 名称疑似重复：{hint[1]}（相似度 {hint[0]:.2f}），请人工确认是否为同一产品")
                continue

            if idx is None and mode == "update":
                print(f"   ⚠️ 没有匹配到已有条目，按新收录处理：{nt.get('slug')}")
                # 继续走新增流程
            else:
                hint = similar_hint(nt)
                if hint:
                    print(f"      🔎 名称疑似重复：{hint[1]}（相似度 {hint[0]:.2f}），请人工确认是否为同一产品")

            nt.pop("update", None)
            nt.pop("mode", None)
            nt.setdefault("nameCN", nt["name"])
            nt.setdefault("icon", "🔧")
            nt.setdefault("features", [])
            nt.setdefault("platform", ["Web"])
            nt.setdefault("region", "国内")
            nt.setdefault("skill_level", "零门槛")
            nt.setdefault("tags", [])
            nt.setdefault("model", "自研模型")
            # 站内评分与精选位已下线：旧模板里带进来的字段一律丢弃
            nt.pop("rating", None)
            nt.pop("featured", None)
            if nt.get("pricing") not in ("免费", "免费试用", "付费", "开源", "按量计费", "企业版"):
                print(f"   ⚠️ {nt['slug']}: pricing「{nt.get('pricing')}」不在枚举内，已置为「免费试用」")
                nt["pricing"] = "免费试用"
            nt.setdefault("added", today)
            tools.append(nt)
            by_slug[nt["slug"]] = len(tools) - 1
            by_urlkey.setdefault(url_key(nt.get("url", "")), len(tools) - 1)
            by_host.setdefault(url_key(nt.get("url", "")).split("/")[0], []).append(len(tools) - 1)
            added += 1
            print(f"   + {nt.get('nameCN', nt['slug'])}")

        if added or updated:
            with open(TOOLS_PATH, "w", encoding="utf-8") as f:
                json.dump(tools, f, ensure_ascii=False, indent=2)
            print(f"✅ 新增 {added} 个、更新 {updated} 个（跳过 {skipped}），总计 {len(tools)}")
        else:
            print(f"⏭️ 无新增/更新（跳过 {skipped}）")
