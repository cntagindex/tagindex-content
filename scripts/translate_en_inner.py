# -*- coding: utf-8 -*-
"""内页英文数据：翻译分类、场景（整页内容）、工具 features 与 model 字段。

产物（均放 src/data）：
  categories.en.json   {id: {name, description}}
  scenes.en.full.json  与 scenes.json 同结构的英文版场景数组（id/slugs 等保持不变）
  features.en.json     {中文 feature: English}
  models.en.json       {中文 model: English}

可重复运行：已完成的条目会跳过（断点续跑）。用法：python scripts/translate_en_inner.py [scenes|categories|features|models|all]
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from translate_en import chat, get_key, DATA  # noqa: E402


def load(path, default):
    return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else default


def save(path, obj):
    json.dump(obj, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)


def t_categories(key):
    cats = json.load(open(os.path.join(DATA, "categories.json"), encoding="utf-8"))
    out_path = os.path.join(DATA, "categories.en.json")
    out = load(out_path, {})
    miss = {c["id"]: {"name": c["name"], "description": c["description"]} for c in cats if c["id"] not in out}
    if miss:
        got = chat(key,
            "You translate AI-tool directory category names and one-line descriptions from Chinese to concise natural English. "
            "Return a JSON object mapping each id to {\"name\": \"...\", \"description\": \"...\"}. Keep names short (<=24 chars).",
            json.dumps(miss, ensure_ascii=False))
        for k, v in got.items():
            if isinstance(v, dict) and v.get("name") and v.get("description"):
                out[k] = {"name": str(v["name"]).strip(), "description": str(v["description"]).strip()}
        save(out_path, out)
    print(f"✓ categories.en.json {len(out)}/{len(cats)}", flush=True)


def t_features_models(key, which):
    tools = json.load(open(os.path.join(DATA, "tools.json"), encoding="utf-8"))
    if which == "features":
        vals = sorted({f for t in tools for f in (t.get("features") or [])})
        sysmsg = ("You translate short Chinese feature tags of AI tools into short English feature labels (1-4 words each). "
                  "Keep acronyms and product names as-is; if already English return unchanged. "
                  "Return a JSON object with exactly the same keys as the input.")
        path = os.path.join(DATA, "features.en.json")
    else:
        vals = sorted({t["model"] for t in tools if t.get("model")})
        sysmsg = ("You translate the 'model' field values of an AI-tool directory from Chinese into concise natural English. "
                  "Keep model names, vendor names and acronyms as-is; translate surrounding Chinese (e.g. 自研模型→In-house model, 官网未公布→Not disclosed). "
                  "Return a JSON object with exactly the same keys as the input.")
        path = os.path.join(DATA, "models.en.json")
    out = load(path, {})
    items = [v for v in vals if v not in out]
    batch = 60 if which == "features" else 50
    for i in range(0, len(items), batch):
        chunk = items[i:i + batch]
        got = chat(key, sysmsg, json.dumps({v: v for v in chunk}, ensure_ascii=False))
        for k, v in got.items():
            if isinstance(v, str) and v.strip():
                out[k] = v.strip()
        save(path, out)
        print(f"  {which} {min(i+batch, len(items))}/{len(items)}", flush=True)
    print(f"✓ {which}: {len(out)}/{len(vals)}", flush=True)


def t_scenes(key):
    sc = json.load(open(os.path.join(DATA, "scenes.json"), encoding="utf-8"))["scenes"]
    out_path = os.path.join(DATA, "scenes.en.full.json")
    done = load(out_path, {})  # id -> translated display fields

    def payload(s):
        return {
            "tagline": s.get("tagline", ""), "title": s.get("title", ""),
            "description": s.get("description", ""), "h1": s.get("h1", ""), "lead": s.get("lead", ""),
            "picks": [{"fit": p.get("fit", ""), "why": p.get("why", ""), "note": p.get("note", "")} for p in s.get("picks", [])],
            "quick": [{"task": q.get("task", ""), "sub": q.get("sub", "")} for q in s.get("quick", [])],
            "steps": [{"title": st.get("title", ""), "desc": st.get("desc", "")} for st in s.get("steps", [])],
            "faq": [{"q": f.get("q", ""), "a": f.get("a", "")} for f in s.get("faq", [])],
        }

    todo = [s for s in sc if s["id"] not in done]
    print(f"scenes: {len(sc)-len(todo)} done, {len(todo)} to translate", flush=True)
    sysmsg = (
        "You translate an English-language AI tool recommendation page from Chinese to natural, concise English. "
        "Input is a JSON object mapping scene id to its page copy: tagline, title, description, h1, lead, "
        "picks[{fit, why, note}], quick[{task, sub}], steps[{title, desc}], faq[{q, a}]. "
        "Rules: keep the exact same JSON structure and array lengths/order; translate every string; keep product names, "
        "'WPS AI', 'AiPPT', 'ChatExcel', 'Gamma', 'NotebookLM' etc. as-is; keep the tone practical and non-promotional; "
        "do not add or drop items; output English only. Return one JSON object keyed by scene id."
    )
    # 每次翻 2 个场景，避免单次输出过长被截断
    for i in range(0, len(todo), 2):
        chunk = {s["id"]: payload(s) for s in todo[i:i + 2]}
        try:
            got = chat(key, sysmsg, json.dumps(chunk, ensure_ascii=False))
        except Exception as e:  # noqa: BLE001
            print(f"  scene batch failed ({list(chunk)}): {type(e).__name__}: {str(e)[:120]}", flush=True)
            continue
        for sid, v in got.items():
            if isinstance(v, dict):
                done[sid] = v
        save(out_path, done)
        print(f"  scenes {min(i+2, len(todo))}/{len(todo)}", flush=True)

    # 合并成与 scenes.json 同结构
    merged = []
    for s in sc:
        t = done.get(s["id"], {})
        m = dict(s)
        for k in ("tagline", "title", "description", "h1", "lead"):
            if isinstance(t.get(k), str):
                m[k] = t[k]
        for listkey in ("picks", "quick", "steps", "faq"):
            tr = t.get(listkey) or []
            if isinstance(tr, list) and len(tr) == len(s.get(listkey, [])):
                newlist = []
                for orig, tt in zip(s.get(listkey, []), tr):
                    if isinstance(orig, dict) and isinstance(tt, dict):
                        o2 = dict(orig)
                        for k2 in ("fit", "why", "note", "task", "sub", "title", "desc", "q", "a"):
                            if k2 in o2 and isinstance(tt.get(k2), str) and tt[k2].strip():
                                o2[k2] = tt[k2]
                        newlist.append(o2)
                    else:
                        newlist.append(orig)
                m[listkey] = newlist
        merged.append(m)
    json.dump(merged, open(os.path.join(DATA, "scenes.en.full.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"✓ scenes.en.full.json {len(done)}/{len(sc)}", flush=True)


def main():
    key = get_key()
    if not key:
        print("⛔ no DEEPSEEK_API_KEY")
        sys.exit(2)
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("categories", "all"):
        t_categories(key)
    if what in ("features", "all"):
        t_features_models(key, "features")
    if what in ("models", "all"):
        t_features_models(key, "models")
    if what in ("scenes", "all"):
        t_scenes(key)
    print("done")


if __name__ == "__main__":
    main()
