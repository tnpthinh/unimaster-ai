# -*- coding: utf-8 -*-
"""Probe 3: xem shape cau hoi OOP trong snapshot offline + kiem tra live sau rebuild."""
import json
import re
import time
import urllib.request


def load_snapshot():
    with open("index.html", encoding="utf-8") as f:
        html = f.read()
    m = re.search(r"window\.__UNIMASTER_OFFLINE_DB__\s*=\s*", html)
    start = m.end()
    depth = 0
    in_str = False
    esc = False
    end = start
    for i in range(start, len(html)):
        ch = html[i]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                end = i + 1
                break
    return json.loads(html[start:end])


def main():
    snap = load_snapshot()
    qbs = snap.get("questions_by_subject") or {}
    print("questions_by_subject keys:", list(qbs.keys())[:20])
    for sid, qs in qbs.items():
        if not qs:
            continue
        print(f"\n-- subject {sid}: {len(qs)} questions")
        q = qs[0]
        print("   fields:", sorted(q.keys()))
        for k in ("question_text", "option_a", "option_b", "option_c", "option_d",
                  "options", "correct_option", "code_snippet", "explanation"):
            v = q.get(k)
            if isinstance(v, str):
                print(f"   {k}: {v[:90]!r}")
            else:
                print(f"   {k}: {type(v).__name__} = {v}")
        break


def live_check():
    u = "https://tnpthinh.github.io/unimaster-ai/?cb=" + str(int(time.time()))
    req = urllib.request.Request(u, headers={"Cache-Control": "no-cache", "User-Agent": "Mozilla/5.0 probe"})
    r = urllib.request.urlopen(req, timeout=120)
    html = r.read().decode("utf-8", "ignore")
    print(f"\nLIVE status={r.status} bytes={len(html):,} last-modified={r.headers.get('last-modified')}")
    for m in ("questionContext", "Các phương án lựa chọn", "Mã nguồn liên quan",
              "Cơ sở lý thuyết / Lời giải gốc chuẩn mực"):
        print(f"  [{'OK' if m in html else 'MISSING'}] {m}")


if __name__ == "__main__":
    main()
    live_check()
