"""
TagIndex.cn 线上健康巡检（给定时任务用，纯标准库，无第三方依赖）
用法:
  python scripts/seo_check.py            # 只在发现问题时输出（静默=一切正常），异常退出码 1
  python scripts/seo_check.py --always   # 无论是否正常都输出完整报告

重要：IIS/边缘节点有时会对任意路径返回「200 + 0 字节」，所以每一页都要求
      状态码 200 且正文字节数达标，才算真的可用（避免巡检假阳性）。

检查项：
  1. HTTPS 是否真的能拿到页面 + 证书剩余天数（<20 天告警，已过期=致命）
  2. http → https、www → 裸域 是否最终归一到 https://tagindex.cn
  4. 关键页面（/、/free、/tools、/compare、/alternatives、/llms.txt、/robots.txt）
  5. 线上 sitemap 是否有效（含 <urlset>）且条数与本地 dist 一致
"""
import os
import re
import ssl
import sys
import json
import socket
import http.client
from datetime import datetime, timezone
from urllib.parse import urlparse

HOST = "tagindex.cn"
WWW = "www.tagindex.cn"
PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(PROJECT, "dist")
ALWAYS = "--always" in sys.argv
TIMEOUT = 15
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) TagIndexCheck/1.2", "Accept": "*/*"}
MIN_BYTES = 200   # 小于这个字节数视为空响应

problems, warnings, info = [], [], []


def cert_days():
    """返回 (剩余天数, 到期日期, CN)。握手失败时抛异常。"""
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    with socket.create_connection((HOST, 443), timeout=TIMEOUT) as raw:
        with ctx.wrap_socket(raw, server_hostname=HOST) as s:
            der = s.getpeercert(binary_form=True)
    pem = ssl.DER_cert_to_PEM_cert(der)
    import tempfile
    path = os.path.join(tempfile.gettempdir(), "tagindex_cert.pem")
    with open(path, "w", encoding="utf-8") as f:
        f.write(pem)
    d = ssl._ssl._test_decode_cert(path)
    expire = datetime.strptime(d["notAfter"], "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
    days = (expire - datetime.now(timezone.utc)).days
    subject = dict(x[0] for x in d.get("subject", ()))
    return days, expire.strftime("%Y-%m-%d"), subject.get("commonName", "?")


def fetch(url, read_bytes=200_000):
    """返回 (状态码, Location, body, 实际字节数)。"""
    u = urlparse(url)
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    if u.scheme == "https":
        conn = http.client.HTTPSConnection(u.hostname, u.port or 443, timeout=TIMEOUT, context=ctx)
    else:
        conn = http.client.HTTPConnection(u.hostname, u.port or 80, timeout=TIMEOUT)
    try:
        conn.request("GET", (u.path or "/") + (f"?{u.query}" if u.query else ""), headers=UA)
        resp = conn.getresponse()
        raw = resp.read(read_bytes)
        return resp.status, resp.getheader("Location"), raw.decode("utf-8", "replace"), len(raw)
    finally:
        conn.close()


def follow(url, max_hops=5):
    """跟随重定向，返回 (最终URL, 最终状态码, 跳转链, body, 字节数)。"""
    chain = [url]
    cur, code, body, size = url, 0, "", 0
    for _ in range(max_hops):
        code, loc, body, size = fetch(cur)
        if code in (301, 302, 303, 307, 308) and loc:
            nxt = loc if loc.startswith("http") else "https://" + (urlparse(cur).hostname or HOST) + loc
            chain.append(nxt)
            cur = nxt
            continue
        return cur, code, chain, body, size
    return cur, code, chain, body, size


def looks_like_html(body):
    head = body[:2000].lower()
    return "<html" in head or "<!doctype" in head


def check():
    # 1) 证书
    cert_ok = True
    try:
        days, expire, cn = cert_days()
        if days < 0:
            cert_ok = False
            problems.append(f"SSL 证书已过期（{expire} 到期，CN={cn}）→ 浏览器/微信直接拦截，https 实际不可用")
        elif days < 20:
            warnings.append(f"SSL 证书 {days} 天后到期（{expire}，CN={cn}）→ 尽快续期")
        else:
            info.append(f"SSL 证书正常，剩余 {days} 天（{expire}）")
    except Exception as e:
        cert_ok = False
        problems.append(f"HTTPS 握手失败：{type(e).__name__}: {e}")

    # 2) https 首页是否真的返回页面（IIS 可能返回 200 + 0 字节）
    https_usable = False
    try:
        _, code, _, body, size = follow(f"https://{HOST}/")
        if code == 200 and size >= MIN_BYTES and looks_like_html(body):
            https_usable = True
            info.append(f"HTTPS 首页正常（{size} 字节）")
        else:
            problems.append(f"HTTPS 首页不可用：状态 {code}，正文 {size} 字节（空响应/证书异常时常见）")
    except Exception as e:
        problems.append(f"HTTPS 首页请求失败：{type(e).__name__}")

    # 3) 协议 / 域名归一
    for start, label in [(f"http://{HOST}/", "http → https"), (f"http://{WWW}/", "www → 裸域")]:
        try:
            final, code, chain, body, size = follow(start)
            host = urlparse(final).hostname
            good = code == 200 and urlparse(final).scheme == "https" and host == HOST and size >= MIN_BYTES
            if good:
                info.append(f"{label} 归一正常（{' → '.join(chain)}）")
            elif code == 200 and size < MIN_BYTES:
                warnings.append(f"{label} 跳转到空响应（{final}，0 字节级响应）—— 通常与证书失效同时出现")
            else:
                warnings.append(f"{label} 未归一到 https://{HOST}/：最终 {final}（{code}）")
        except Exception as e:
            warnings.append(f"{label} 检查失败：{type(e).__name__}")

    # 5) 关键页面（仅当 https 可用时才判定，否则跳过避免噪音）
    keys = ["/", "/free/", "/tools/", "/compare/", "/alternatives/", "/llms.txt", "/robots.txt"]
    if https_usable:
        bad = []
        for p in keys:
            try:
                _, code, _, body, size = follow(f"https://{HOST}{p}")
                if not (code == 200 and size >= MIN_BYTES):
                    bad.append(f"{p}={code}/{size}B")
            except Exception as e:
                bad.append(f"{p}={type(e).__name__}")
        if bad:
            problems.append(f"关键页面异常：{', '.join(bad)}")
        else:
            info.append(f"关键页面 {len(keys)}/{len(keys)} 正常")

    # 6) sitemap
    local_urls = 0
    sm = os.path.join(DIST, "sitemap.xml")
    if os.path.exists(sm):
        local_urls = len(re.findall(r"<loc>", open(sm, encoding="utf-8").read()))
    if https_usable:
        try:
            _, code, _, body, size = follow(f"https://{HOST}/sitemap.xml")
            if code == 200 and "<urlset" in body:
                remote = len(re.findall(r"<loc>", body))
                if local_urls and remote != local_urls:
                    warnings.append(f"sitemap 条数不一致：线上 {remote} vs 本地 {local_urls}（未部署最新构建）")
                else:
                    info.append(f"sitemap 一致：{remote} 条")
            else:
                warnings.append(f"sitemap 异常：状态 {code}，{size} 字节")
        except Exception as e:
            warnings.append(f"sitemap 读取失败：{type(e).__name__}")

    # 7) 本地数据规模
    try:
        tools = json.load(open(os.path.join(PROJECT, "src", "data", "tools.json"), encoding="utf-8"))
        info.append(f"本地收录 {len(tools)} 款工具")
    except Exception:
        pass


def main():
    check()
    lines = [f"{m} {t}" for group, m in ((problems, "❌"), (warnings, "⚠️"), (info, "✅")) for t in group]
    if problems or warnings or ALWAYS:
        print(f"TagIndex 巡检 {datetime.now():%Y-%m-%d %H:%M}")
        print("\n".join(lines))
        if problems:
            print("\n处理建议：证书 → 阿里云续签 DV 证书并在 IIS 重新绑定（同时确认 SAN 覆盖裸域）；"
                  "页面/sitemap 不一致 → 重新构建并部署 dist/。")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
