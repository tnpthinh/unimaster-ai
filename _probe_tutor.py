# -*- coding: utf-8 -*-
"""Probe: kiem tra ban deploy tren GitHub Pages da chua code moi chua."""
import json
import re
import sqlite3
import urllib.request

LIVE = "https://tnpthinh.github.io/unimaster-ai/"

def check_live():
    req = urllib.request.Request(LIVE, headers={"Cache-Control": "no-cache", "User-Agent": "probe"})
    html = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "ignore")
    print(f"LIVE size: {len(html):,} chars")
    for marker in [
        "questionContext",
        "Các phương án lựa chọn",
        "Cơ sở lý thuyết / Lời giải gốc chuẩn mực",
        "Đáp án chuẩn chính xác",
    ]:
        print(f"  [{'OK' if marker in html else 'MISSING'}] {marker}")
    m = re.search(r"askAiAboutCurrentExamQuestion", html)
    print(f"  askAiAboutCurrentExamQuestion present: {bool(m)}")

def check_db():
    con = sqlite3.connect("unimaster.db")
    cur = con.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    tables = [r[0] for r in cur.fetchall()]
    print(f"tables: {tables}")
    for t in tables:
        if "question" in t.lower() or "exam" in t.lower():
            cur.execute(f"SELECT COUNT(*) FROM {t}")
            print(f"  {t}: {cur.fetchone()[0]} rows")

def check_offline_snapshot():
    """Kiem tra snapshot nhung trong index.html co du option_a..d khong."""
    with open("index.html", encoding="utf-8") as f:
        html = f.read()
    m = re.search(r"window\.__UNIMASTER_OFFLINE_DB__\s*=\s*", html)
    print(f"offline DB marker: {bool(m)}")
    if not m:
        return
    start = m.end()
    depth = 0
    end = start
    in_str = False
    esc = False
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
    snap = json.loads(html[start:end])
    print(f"snapshot keys: {list(snap.keys())[:12]}")
    subs = snap.get("subjects") or []
    print(f"subjects: {len(subs)}")
    # tim subject OOP C#
    target = None
    for s in subs:
        code = str(s.get("code") or "")
        name = str(s.get("name") or "")
        if "OOP" in code.upper() or "C#" in name or "HƯỚNG ĐỐI TƯỢNG" in name.upper():
            target = s
            break
    print(f"OOP subject found: {target.get('id') if target else None} {target.get('name') if target else ''}")

if __name__ == "__main__":
    check_db()
    check_offline_snapshot()
    print("-" * 60)
    check_live()
