# -*- coding: utf-8 -*-
"""从 APNIC delegated 文件生成中国大陆 IPv4 段清单（离线，供 /api/geo.ashx 与 submit.ashx 判断 IP 归属）。

用法：
  python scripts/build_cn_ranges.py                 # 下载 APNIC delegated-apnic-latest 并生成
  python scripts/build_cn_ranges.py --file <path>   # 用已经下载好的文件
输出：scripts/server/cn-ipv4.txt，每行 "startInt,count"（按 startInt 升序）。
"""
import ipaddress
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "scripts", "server", "cn-ipv4.txt")
URL = "https://ftp.apnic.net/stats/apnic/delegated-apnic-latest"


def main():
    src = None
    if "--file" in sys.argv:
        src = sys.argv[sys.argv.index("--file") + 1]
    if src:
        text = open(src, encoding="utf-8", errors="ignore").read()
    else:
        print("⬇️  下载", URL, flush=True)
        req = urllib.request.Request(URL, headers={"User-Agent": "tagindex-geo/1.0"})
        text = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "ignore")

    rows = []
    for line in text.splitlines():
        if line.startswith("#") or not line.strip():
            continue
        p = line.split("|")
        if len(p) < 5:
            continue
        if p[1] != "CN" or p[2] != "ipv4":
            continue
        try:
            start = int(ipaddress.IPv4Address(p[3]))
            count = int(p[4])
        except Exception:
            continue
        rows.append((start, count))
    rows.sort()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="ascii", newline="\n") as f:
        for s, c in rows:
            f.write(f"{s},{c}\n")
    print(f"✓ {len(rows)} 段 → {OUT}（{os.path.getsize(OUT)} 字节）")

    # 自检
    def is_cn(ip):
        v = int(ipaddress.IPv4Address(ip))
        lo, hi = 0, len(rows) - 1
        while lo <= hi:
            mid = (lo + hi) // 2
            s, c = rows[mid]
            if v < s:
                hi = mid - 1
            elif v >= s + c:
                lo = mid + 1
            else:
                return True
        return False

    for ip in ("223.5.5.5", "114.114.114.114", "8.8.8.8", "1.1.1.1"):
        print(f"  {ip}: {'CN' if is_cn(ip) else 'non-CN'}")


if __name__ == "__main__":
    main()
