# -*- coding: utf-8 -*-
"""Probe 2: kiem tra cache CDN GitHub Pages va xac dinh ban dang duoc serve."""
import re
import time
import urllib.request

URLS = [
    "https://tnpthinh.github.io/unimaster-ai/?cb=" + str(int(time.time())),
    "https://tnpthinh.github.io/unimaster-ai/index.html?cb=" + str(int(time.time())),
]

MARKERS = [
    "questionContext",
    "Các phương án lựa chọn",
    "Cơ sở lý thuyết / Lời giải gốc chuẩn mực",
    "Đáp án chuẩn chính xác",
    "Mã nguồn liên quan",
]

for u in URLS:
    try:
        req = urllib.request.Request(u, headers={"Cache-Control": "no-cache", "Pragma": "no-cache", "User-Agent": "Mozilla/5.0 probe"})
        r = urllib.request.urlopen(req, timeout=90)
        html = r.read().decode("utf-8", "ignore")
        print(f"\n== {u}")
        print(f"   status={r.status} bytes={len(html):,}")
        for h in ("last-modified", "etag", "age", "cache-control", "x-served-by", "via"):
            v = r.headers.get(h)
            if v:
                print(f"   {h}: {v}")
        for m in MARKERS:
            print(f"   [{'OK' if m in html else 'MISSING'}] {m}")
        # tim prompt builder thuc te trong ban serve
        i = html.find("const fullPrompt = `")
        if i != -1:
            print("   --- fullPrompt snippet ---")
            print("   " + html[i:i + 300].replace("\n", "\n   "))
    except Exception as e:
        print(f"\n== {u}\n   ERROR: {e}")
