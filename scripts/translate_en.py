# -*- coding: utf-8 -*-
"""用 DeepSeek 把工具一句话描述与标签翻译成英文，写入 src/data/tools.en.json 和 src/data/tags.en.json。

用法：python scripts/translate_en.py [--force]
可重复运行：已有译文会被复用，只补缺失部分。
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "src", "data")
API = "https://api.deepseek.com/chat/completions"


def get_key():
    k = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if k:
        return k
    try:
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command", "[Environment]::GetEnvironmentVariable('DEEPSEEK_API_KEY','User')"],
            stderr=subprocess.DEVNULL,
        )
        return out.decode("utf-8", "ignore").strip()
    except Exception:
        return ""


def chat(key, system, user, retries=3):
    body = json.dumps({
        "model": "deepseek-chat",
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "response_format": {"type": "json_object"},
        "temperature": 0.2,
    }).encode("utf-8")
    for attempt in range(retries):
        try:
            req = urllib.request.Request(API, data=body, headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer " + key,
            })
            with urllib.request.urlopen(req, timeout=180) as r:
                d = json.loads(r.read().decode("utf-8"))
            txt = d["choices"][0]["message"]["content"]
            return json.loads(txt)
        except Exception as e:  # noqa: BLE001
            print(f"  retry {attempt+1}: {type(e).__name__}: {str(e)[:120]}", flush=True)
            time.sleep(3 + attempt * 5)
    raise RuntimeError("translation call failed")


def translate_map(key, items, system, batch=40, label="", on_batch=None):
    out = {}
    keys = list(items.keys())
    for i in range(0, len(keys), batch):
        chunk = {k: items[k] for k in keys[i:i + batch]}
        got = chat(key, system, json.dumps(chunk, ensure_ascii=False))
        if not isinstance(got, dict):
            raise RuntimeError("bad response type")
        for k, v in got.items():
            if isinstance(v, str) and v.strip():
                out[k] = v.strip()
        if on_batch:
            on_batch(out)
        print(f"  {label} {min(i+batch, len(keys))}/{len(keys)}", flush=True)
    return out


def main():
    force = "--force" in sys.argv
    key = get_key()
    if not key:
        print("⛔ 没有 DEEPSEEK_API_KEY")
        sys.exit(2)
    tools = json.load(open(os.path.join(DATA, "tools.json"), encoding="utf-8"))
    tags_all = sorted({g for t in tools for g in t.get("tags", [])})

    tools_en_path = os.path.join(DATA, "tools.en.json")
    tags_en_path = os.path.join(DATA, "tags.en.json")
    tools_en = {} if force or not os.path.exists(tools_en_path) else json.load(open(tools_en_path, encoding="utf-8"))
    tags_en = {} if force or not os.path.exists(tags_en_path) else json.load(open(tags_en_path, encoding="utf-8"))

    # 工具描述：只补缺失
    missing = {t["slug"]: t["description"] for t in tools if t["slug"] not in tools_en and t.get("description")}
    if missing:
        print(f"翻译工具描述 {len(missing)} 条 ...", flush=True)
        got = translate_map(
            key, missing,
            "You translate Chinese one-line descriptions of AI tools into concise, natural English for a tool directory. "
            "Keep product names, model names and technical terms (LLM, API, MCP, PDF, OCR, Agent, Excel, PPT) as-is. "
            "Each value must be English only, at most 150 characters, no quotes. "
            "Return a JSON object with exactly the same keys as the input.",
            batch=40, label="tools",
            on_batch=lambda got: json.dump({**tools_en, **got}, open(tools_en_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True),
        )
        tools_en.update(got)
        json.dump(tools_en, open(tools_en_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
        print(f"✓ tools.en.json → {len(tools_en)} 条", flush=True)

    missing_tags = {g: g for g in tags_all if g not in tags_en}
    if missing_tags:
        print(f"翻译标签 {len(missing_tags)} 个 ...", flush=True)
        got = translate_map(
            key, missing_tags,
            "You translate Chinese tags for an AI tool directory into short English tag labels (1-3 words each). "
            "Keep acronyms and technical terms (AI, API, MCP, LLM, PDF, OCR, Excel, 3D) as-is; if a tag is already English, return it unchanged. "
            "Return a JSON object with exactly the same keys as the input.",
            batch=120, label="tags",
            on_batch=lambda got: json.dump({**tags_en, **got}, open(tags_en_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True),
        )
        tags_en.update(got)
        json.dump(tags_en, open(tags_en_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
        print(f"✓ tags.en.json → {len(tags_en)} 个", flush=True)

    print("done")


if __name__ == "__main__":
    main()
