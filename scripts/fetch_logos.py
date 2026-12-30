#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""抓取收录工具的官方 logo（优先官方来源，拿不到就留空回退 emoji）。

用法：
  python scripts/fetch_logos.py            # 抓取还没 logo 的工具
  python scripts/fetch_logos.py --force    # 全部重抓
  python scripts/fetch_logos.py --only slug1,slug2

来源优先级：
  1. <link rel="apple-touch-icon">            官方站自带的品牌图标
  2. <link rel="manifest"> 里 icons（192/512）  PWA 图标，通常是高清方图
  3. <link rel="icon" ...>  (png/svg/ico)      站点图标
  4. <meta property="og:image">（仅方形）       官网社交卡片图
  5. /apple-touch-icon.png /logo.png /favicon.ico 等默认路径探测
输出：
  public/logos/<slug>.png|svg
  src/data/logos.json  { slug: { file, kind, source, w, h, on_dark, fetched } }
"""
import io
import json
import os
import re
import sys
import datetime
import threading
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, 'src', 'data', 'tools.json')
OUTDIR = os.path.join(ROOT, 'public', 'logos')
META = os.path.join(ROOT, 'src', 'data', 'logos.json')

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0 Safari/537.36'
HEADERS = {'User-Agent': UA, 'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/*,*/*;q=0.8',
           'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8'}
TARGET = 128
MIN_DIM = 48
MAX_BYTES = 4 * 1024 * 1024

local = threading.local()


def sess():
    if not hasattr(local, 's'):
        s = requests.Session()
        s.headers.update(HEADERS)
        local.s = s
    return local.s


def get(url, timeout=12, stream_limit=MAX_BYTES):
    r = sess().get(url, timeout=timeout, allow_redirects=True, stream=True)
    buf = b''
    for chunk in r.iter_content(65536):
        buf += chunk
        if len(buf) > stream_limit:
            break
    r.close()
    return r, buf


def parse_attrs(tag):
    out = {}
    for m in re.finditer(r'([a-zA-Z_:\.-]+)\s*=\s*("([^"]*)"|\'([^\']*)\'|([^\s>]+))', tag):
        out[m.group(1).lower()] = (m.group(3) or m.group(4) or m.group(5) or '').strip()
    return out


def biggest_from_sizes(sizes):
    best = 0
    for part in (sizes or '').split():
        m = re.match(r'(\d+)x(\d+)', part.strip().lower())
        if m:
            best = max(best, int(m.group(1)), int(m.group(2)))
        elif part.strip() == 'any':
            best = max(best, 256)
    return best


def candidates_from_html(base, html):
    """返回候选 [(priority, url, declared_size)] 按优先级从高到低。"""
    cands = []
    for tag in re.findall(r'<link\b[^>]*>', html, flags=re.I):
        a = parse_attrs(tag)
        href = a.get('href')
        if not href:
            continue
        rel = (a.get('rel') or '').lower()
        url = urllib.parse.urljoin(base, href)
        if 'apple-touch-icon' in rel:
            cands.append((1000, url, biggest_from_sizes(a.get('sizes', '')) or 180))
        elif 'icon' in rel.split() or rel in ('icon', 'shortcut icon'):
            t = (a.get('type') or '').lower()
            size = biggest_from_sizes(a.get('sizes', ''))
            if t == 'image/svg+xml' or url.lower().split('?')[0].endswith('.svg'):
                cands.append((820, url, 256))
            else:
                cands.append((850 + min(size, 512) / 10.0, url, size or 32))
        elif 'manifest' in rel.split():
            cands.append((0, url, -1))  # 占位，稍后单独处理
    # manifest / og:image 单独抽
    manifests = []
    for tag in re.findall(r'<link\b[^>]*>', html, flags=re.I):
        a = parse_attrs(tag)
        if 'manifest' in (a.get('rel') or '').lower().split() and a.get('href'):
            manifests.append(urllib.parse.urljoin(base, a['href']))
    for tag in re.findall(r'<meta\b[^>]*>', html, flags=re.I):
        a = parse_attrs(tag)
        if (a.get('property') or a.get('name') or '').lower() in ('og:image', 'twitter:image', 'twitter:image:src'):
            if a.get('content'):
                cands.append((500, urllib.parse.urljoin(base, a['content']), 0))
            break
    cands = [c for c in cands if c[1] != -1]
    # 默认路径探测放最后
    for p, pr in (('/apple-touch-icon.png', 400), ('/apple-touch-icon-precomposed.png', 390),
                  ('/logo.png', 380), ('/icon.png', 370), ('/favicon.ico', 100)):
        cands.append((pr, urllib.parse.urljoin(base, p), 0))
    cands.sort(key=lambda c: -c[0])
    return cands, manifests


def manifest_icons(manifest_url):
    out = []
    try:
        r, buf = get(manifest_url, timeout=10, stream_limit=400 * 1024)
        if r.status_code != 200:
            return out
        data = json.loads(buf.decode('utf-8', 'ignore'))
        for ic in data.get('icons', []) or []:
            src = ic.get('src')
            if not src:
                continue
            size = biggest_from_sizes(ic.get('sizes', ''))
            url = urllib.parse.urljoin(manifest_url, src)
            pr = 900 + min(size, 512) / 10.0 if size >= 96 else 700
            out.append((pr, url, size))
    except Exception:
        pass
    return out


def inspect_image(buf, kind):
    """返回 (fmt, w, h, on_dark)。不可用返回 None。"""
    head = buf[:400].lstrip()
    if head.startswith(b'<svg') or (head.startswith(b'<?xml') and b'<svg' in head) or kind == 'svg':
        low = buf[:2000].lower()
        if b'<svg' not in low:
            return None
        return ('svg', 0, 0, False)
    try:
        im = Image.open(io.BytesIO(buf))
        im.load()
    except Exception:
        return None
    w, h = im.size
    if w < 16 or h < 16:
        return None
    # 平均亮度（只算不透明像素）→ 判断是不是给深色背景用的浅色 logo
    on_dark = False
    try:
        rgba = im.convert('RGBA')
        small = rgba.resize((32, 32))
        px = [p for p in small.getdata() if p[3] > 40]
        if px:
            lum = sum((0.299 * r + 0.587 * g + 0.114 * b) for r, g, b, a in px) / len(px)
            on_dark = lum > 215
    except Exception:
        pass
    return (im.format or 'PNG', w, h, on_dark)


def normalize(buf, slug):
    """输出 (ext, bytes, w, h, on_dark) 。统一存 PNG；SVG 原样保存。"""
    fmt, w, h, on_dark = inspect_image(buf, '')
    if fmt == 'svg':
        return ('svg', buf, 0, 0, False)
    im = Image.open(io.BytesIO(buf))
    try:
        im.seek(0)
    except Exception:
        pass
    im = im.convert('RGBA')
    side = max(im.size)
    if im.size != (side, side):
        canvas = Image.new('RGBA', (side, side), (0, 0, 0, 0))
        canvas.paste(im, ((side - im.size[0]) // 2, (side - im.size[1]) // 2))
        im = canvas
    if side != TARGET:
        im = im.resize((TARGET, TARGET), Image.LANCZOS)
    out = io.BytesIO()
    im.save(out, format='PNG', optimize=True)
    return ('png', out.getvalue(), TARGET, TARGET, on_dark)


def kind_of(pri):
    if pri >= 1000:
        return 'apple-touch-icon'
    if pri >= 900:
        return 'manifest-icon'
    if pri >= 850:
        return 'icon-link'
    if pri >= 500:
        return 'og-image'
    if pri >= 300:
        return 'default-path'
    return 'favicon'


def clean_slug(slug):
    return re.sub(r'[^a-z0-9_-]', '', (slug or '').lower())


def fetch_one(tool):
    slug = clean_slug(tool.get('slug'))
    url = (tool.get('url') or '').strip()
    if not slug or not url:
        return slug, None, 'no-url'
    if not re.match(r'^https?://', url):
        url = 'https://' + url
    html = ''
    base = url
    try:
        r, buf = get(url, timeout=15, stream_limit=3 * 1024 * 1024)
        if r.status_code < 400:
            base = r.url
            html = buf.decode(r.encoding or 'utf-8', 'ignore')
        # 有些站点首页会 403/超时，但默认路径图标仍可能可取：继续走默认探测
    except Exception:
        pass
    cands, manifests = candidates_from_html(base, html) if html else candidates_from_html(base, '')
    for murl in manifests[:2]:
        cands.extend(manifest_icons(murl))
    cands.sort(key=lambda c: -c[0])

    best = None  # (score, kind, url, ext, data, w,h,on_dark)
    seen = set()
    low_fallback = None
    for pri, url_c, size in cands:
        if url_c in seen:
            continue
        seen.add(url_c)
        if len(seen) > 14:
            break
        if not url_c.lower().startswith(('http://', 'https://', 'data:')):
            continue
        if url_c.startswith('data:'):
            continue
        try:
            r, buf = get(url_c, timeout=10, stream_limit=2 * 1024 * 1024)
        except Exception:
            continue
        if r.status_code >= 400 or len(buf) < 100:
            continue
        ctype = (r.headers.get('content-type') or '').lower()
        if 'html' in ctype:
            continue
        ext = 'svg' if ('svg' in ctype or url_c.lower().split('?')[0].endswith('.svg')) else 'png'
        info = inspect_image(buf, ext)
        if not info:
            continue
        fmt, w, h, on_dark = info
        if fmt == 'svg':
            if len(buf) > 200 * 1024:  # 超大 svg（整张插图）不适合当站点图标，继续找位图候选
                continue
            kind = kind_of(pri) if pri >= 850 else 'icon-svg'
            score = pri + 60
            if not best or score > best[0]:
                best = (score, kind, url_c, 'svg', buf, 0, 0, False)
            break  # 官方矢量图标优先，直接收
        if min(w, h) < MIN_DIM:
            if not low_fallback and min(w, h) >= 24:
                try:
                    e, data, nw, nh, od = normalize(buf, slug)
                    low_fallback = (pri, 'favicon-lowres', url_c, e, data, nw, nh, od)
                except Exception:
                    pass
            continue
        if pri == 500:  # og:image 只要方形图，横幅不是 logo
            if not (0.8 <= w / h <= 1.25):
                continue
        kind = kind_of(pri)
        score = pri + min(min(w, h), 512) / 8.0
        if not best or score > best[0]:
            try:
                e, data, nw, nh, od = normalize(buf, slug)
            except Exception:
                continue
            best = (score, kind, url_c, e, data, nw, nh, od)
        if score >= 1000:
            break
    if not best and low_fallback:
        best = low_fallback
    if not best:
        return slug, None, 'not-found'
    score, kind, src, ext, data, nw, nh, on_dark = best
    os.makedirs(OUTDIR, exist_ok=True)
    # 清掉旧的另一种扩展名
    for old in ('.png', '.svg'):
        p = os.path.join(OUTDIR, slug + old)
        if os.path.exists(p):
            os.remove(p)
    path = os.path.join(OUTDIR, slug + '.' + ext)
    with open(path, 'wb') as f:
        f.write(data)
    meta = {
        'file': '/logos/%s.%s' % (slug, ext),
        'kind': kind,
        'source': src,
        'w': nw, 'h': nh,
        'on_dark': bool(on_dark),
        'fetched': datetime.date.today().isoformat(),
    }
    return slug, meta, None


def main():
    args = sys.argv[1:]
    force = '--force' in args
    only = None
    if '--only' in args:
        only = set(x.strip() for x in args[args.index('--only') + 1].split(','))
    tools = json.load(open(TOOLS, encoding='utf-8'))
    meta = {}
    if os.path.exists(META):
        meta = json.load(open(META, encoding='utf-8'))
    todo = []
    for t in tools:
        s = clean_slug(t.get('slug'))
        if only is not None and s not in only:
            continue
        if not force and s in meta and os.path.exists(os.path.join(OUTDIR, os.path.basename(meta[s]['file']))):
            continue
        todo.append(t)
    print('待抓取 %d / 共 %d 个工具' % (len(todo), len(tools)), flush=True)
    ok = fail = 0
    fails = []
    lock = threading.Lock()
    with ThreadPoolExecutor(max_workers=12) as ex:
        futs = {ex.submit(fetch_one, t): t for t in todo}
        for i, fu in enumerate(as_completed(futs), 1):
            t = futs[fu]
            try:
                slug, m, err = fu.result()
            except Exception as e:  # noqa
                slug, m, err = t.get('slug'), None, 'exc:%s' % type(e).__name__
            with lock:
                if m:
                    meta[slug] = m
                    ok += 1
                    print('[%d/%d] OK  %s  %s  %s %dx%d' % (i, len(todo), slug, m['kind'], os.path.basename(m['file']), m['w'], m['h']), flush=True)
                else:
                    fail += 1
                    fails.append((slug, err))
                    print('[%d/%d] --  %s  %s' % (i, len(todo), slug, err), flush=True)
                if i % 20 == 0:
                    json.dump(meta, open(META, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, sort_keys=True)
    json.dump(meta, open(META, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, sort_keys=True)
    print('\n完成：成功 %d，未找到 %d，累计 %d/%d 个工具有 logo' % (ok, fail, len(meta), len(tools)))
    if fails:
        print('未找到：' + ', '.join('%s(%s)' % f for f in fails[:80]))


if __name__ == '__main__':
    main()
