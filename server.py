r"""
UniMaster AI v7.0 - High-Performance Async Backend Server (aiohttp)
Equipped with:
- Multi-API Key Auto-Failover Pool & Concurrent Health Check
- Universal Document Ingestion (.pdf, .pptx, .ppt, .docx, .doc, .xlsx, .csv, images, code)
- STEM Subjects (Math, Physics, Chemistry, Biology) + Smart Decimal Grading (2,24 == 2.24)
- Rich AI Action Endpoints: Concept Recall, Mistake Diagnosis, 5s Mnemonic, Flashcard Distiller,
  1-Click Curriculum Bank Expander, 4-Persona Tutor, Essay Grader & Complete 5-Day Study Roadmap
- Multi-Device Wi-Fi QR Sync & Standalone Offline App Exporter
"""
import os
import re
import json
import functools
import time
import hmac
import base64
import socket
import hashlib
import secrets
import random
import asyncio
import sqlite3
import tempfile
from datetime import datetime, timezone
from urllib.parse import urlparse
import aiohttp
from aiohttp import web
import database as db
import ai_service as ai
import document_parser as doc_parser
import catalog_seed
import stem_seed
import seed_hoasinh_ctump
import seed_dieuduong_coban
import extensions
import code_engine

# Ensure .env is loaded even if imported outside __main__
db.load_env_file()

# Cloud hosts (Render / Railway / Fly.io / Hugging Face) inject PORT; fallback 8080 for local PC
PORT = int(os.environ.get("PORT", "8080"))
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
_SERVER_START_TS = time.time()

# ==========================================
# Online Access Protection & Security Fortress (v56.0)
# Đặt biến môi trường APP_PASSWORD để bật màn hình đăng nhập.
# Không đặt -> chạy chế độ nội bộ (PC / Wi-Fi gia đình) như cũ.
# ==========================================
APP_PASSWORD = os.environ.get("APP_PASSWORD", "").strip()
REQUIRE_AUTH = os.environ.get("REQUIRE_AUTH", "").strip().lower() in ("1", "true", "yes", "on")
AUTH_ENABLED = bool(APP_PASSWORD or REQUIRE_AUTH)
SESSION_COOKIE = "um_session"
SESSION_DAYS = 30
_SESSION_KEY_CACHE = None
_LOGIN_FAILS = {}  # ip -> [fail_count, locked_until]
_RATE_LIMIT_BUCKETS = {}  # (bucket, ip) -> [timestamps]
_REVOKED_TOKENS = {}  # sha256(token) -> expires_ts
_SESSION_VER_CACHE = {}  # user_id -> (session_version, fetched_ts)
_SECURITY_TELEMETRY = {
    "csrf_blocked": 0,
    "rate_limited": 0,
    "login_lockouts": 0,
    "sql_blocked": 0,
    "revoked_sessions": 0,
    "upload_blocked": 0,
}

# Pre-serialized Hot-Path Cache + ETag telemetry (sub-millisecond reads for 7,600+ questions)
_HOT_CACHE = {}  # key -> {"bytes": bytes, "etag": str, "ts": float, "subject_id": int|None}
_PERF_STATS = {
    "cache_hits": 0,
    "cache_misses": 0,
    "req_count": 0,
    "latency_sum_ms": 0.0,
}

AUTH_EXEMPT_PATHS = {
    "/login", "/api/login", "/api/auth/login", "/api/auth/register",
    "/manifest.json", "/icon.svg", "/sw.js", "/healthz",
    "/ws/arena", "/api/export/anki", "/api/export/printable-exam"
}

ALLOWED_UPLOAD_EXTS = {
    ".pdf", ".pptx", ".ppt", ".docx", ".doc", ".xlsx", ".xls", ".csv",
    ".txt", ".md", ".json", ".py", ".cs", ".cpp", ".c", ".h", ".java",
    ".js", ".ts", ".html", ".css", ".sql", ".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"
}


def _get_session_key() -> bytes:
    """Return 256-bit HMAC signing key backed by SESSION_SECRET env or persisted SQLite random secret."""
    global _SESSION_KEY_CACHE
    if _SESSION_KEY_CACHE is not None:
        return _SESSION_KEY_CACHE
    env_secret = os.environ.get("SESSION_SECRET", "").strip()
    if env_secret:
        seed_mat = f"{env_secret}|{APP_PASSWORD}|unimaster-v56"
    else:
        persisted = db.get_or_create_signing_secret()
        seed_mat = f"{persisted}|{APP_PASSWORD}|unimaster-v56"
    _SESSION_KEY_CACHE = hashlib.sha256(seed_mat.encode("utf-8")).digest()
    return _SESSION_KEY_CACHE


def _get_cached_session_version(user_id: int) -> int:
    now = time.time()
    cached = _SESSION_VER_CACHE.get(user_id)
    if cached and (now - cached[1]) < 5.0:
        return cached[0]
    try:
        ver = db.get_user_session_version(user_id)
    except Exception:
        ver = 1
    _SESSION_VER_CACHE[user_id] = (ver, now)
    return ver


def _revoke_token(token: str):
    if not token:
        return
    now = time.time()
    digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    _REVOKED_TOKENS[digest] = now + SESSION_DAYS * 86400
    if len(_REVOKED_TOKENS) > 5000:
        stale = [k for k, exp in _REVOKED_TOKENS.items() if exp <= now]
        for k in stale:
            _REVOKED_TOKENS.pop(k, None)


def _is_token_revoked(token: str) -> bool:
    if not token or not _REVOKED_TOKENS:
        return False
    digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    exp = _REVOKED_TOKENS.get(digest)
    if not exp:
        return False
    if exp <= time.time():
        _REVOKED_TOKENS.pop(digest, None)
        return False
    return True


def _make_session_token(user_id=1, role="admin", session_version=1):
    expires = int(time.time()) + SESSION_DAYS * 86400
    nonce = secrets.token_hex(10)
    payload = f"v2.{int(user_id)}.{role}.{int(session_version or 1)}.{expires}.{nonce}"
    sig = hmac.new(_get_session_key(), payload.encode(), hashlib.sha256).hexdigest()
    return f"{payload}.{sig}"


def _parse_session_token(token: str):
    if not token or _is_token_revoked(token):
        return None
    try:
        key = _get_session_key()
        parts = token.split(".")
        if len(parts) == 7 and parts[0] == "v2":
            _, uid, role, ver, expires, nonce, sig = parts
            payload = f"v2.{uid}.{role}.{ver}.{expires}.{nonce}"
            expected = hmac.new(key, payload.encode(), hashlib.sha256).hexdigest()
            if hmac.compare_digest(sig, expected) and int(expires) > time.time():
                uid_int = int(uid)
                ver_int = int(ver)
                if ver_int < _get_cached_session_version(uid_int):
                    return None
                return {"id": uid_int, "role": role, "session_version": ver_int}
        elif len(parts) == 5:
            uid, role, expires, nonce, sig = parts
            payload = f"{uid}.{role}.{expires}.{nonce}"
            expected = hmac.new(key, payload.encode(), hashlib.sha256).hexdigest()
            if hmac.compare_digest(sig, expected) and int(expires) > time.time():
                uid_int = int(uid)
                if _get_cached_session_version(uid_int) > 1:
                    return None
                return {"id": uid_int, "role": role, "session_version": 1}
        elif len(parts) == 3:
            expires, nonce, sig = parts
            expected = hmac.new(key, f"{expires}.{nonce}".encode(), hashlib.sha256).hexdigest()
            if hmac.compare_digest(sig, expected) and int(expires) > time.time():
                if _get_cached_session_version(1) > 1:
                    return None
                return {"id": 1, "role": "admin", "session_version": 1}
    except Exception:
        pass
    return None


def _hot_cache_get(request, cache_key: str, max_age: float = 300.0):
    entry = _HOT_CACHE.get(cache_key)
    if not entry:
        _PERF_STATS["cache_misses"] += 1
        return None
    if (time.time() - entry["ts"]) > max_age:
        _HOT_CACHE.pop(cache_key, None)
        _PERF_STATS["cache_misses"] += 1
        return None
    _PERF_STATS["cache_hits"] += 1
    inm = (request.headers.get("If-None-Match") or "").strip()
    if inm and inm == entry["etag"]:
        return web.Response(status=304, headers={"ETag": entry["etag"], "X-UniMaster-Cache": "HIT-304"})
    return web.Response(
        body=entry["bytes"],
        content_type="application/json",
        charset="utf-8",
        headers={"ETag": entry["etag"], "X-UniMaster-Cache": "HIT"},
    )


def _hot_cache_set(cache_key: str, payload_obj, subject_id=None):
    raw_bytes = _FAST_JSON_DUMPS(payload_obj).encode("utf-8")
    etag = f'W/"{hashlib.sha1(raw_bytes).hexdigest()[:16]}"'
    if len(_HOT_CACHE) > 256:
        # Evict oldest 64 entries
        oldest = sorted(_HOT_CACHE.items(), key=lambda kv: kv[1]["ts"])[:64]
        for k, _ in oldest:
            _HOT_CACHE.pop(k, None)
    _HOT_CACHE[cache_key] = {"bytes": raw_bytes, "etag": etag, "ts": time.time(), "subject_id": subject_id}
    return web.Response(
        body=raw_bytes,
        content_type="application/json",
        charset="utf-8",
        headers={"ETag": etag, "X-UniMaster-Cache": "MISS"},
    )


def _invalidate_hot_cache(subject_id=None):
    if subject_id is None:
        _HOT_CACHE.clear()
        return
    try:
        sid = int(subject_id)
    except (TypeError, ValueError):
        _HOT_CACHE.clear()
        return
    drop_keys = [
        k for k, v in _HOT_CACHE.items()
        if v.get("subject_id") is None or v.get("subject_id") == sid
    ]
    for k in drop_keys:
        _HOT_CACHE.pop(k, None)


def _valid_session_token(token: str) -> bool:
    return _parse_session_token(token) is not None


def _client_ip(request):
    return (
        request.headers.get("CF-Connecting-IP")
        or request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
        or request.remote
        or "unknown"
    )


def _is_https(request):
    return request.secure or request.headers.get("X-Forwarded-Proto", "").lower() == "https"


def _storage_is_ephemeral() -> bool:
    """True nếu dữ liệu (tài khoản + nhật ký đăng nhập) sẽ MẤT khi Render khởi động lại/deploy lại.

    Render free không có ổ đĩa bền vững: mọi thứ ghi ngoài ổ đĩa gắn kèm (vd /tmp) bị xóa
    mỗi lần container ngủ dậy hoặc deploy -> database quay về bản seed (không có user, không có lịch sử).
    """
    path = os.path.abspath(db.DB_PATH).replace("\\", "/")
    on_cloud = bool(os.environ.get("RENDER") or os.environ.get("RAILWAY_ENVIRONMENT") or os.environ.get("FLY_APP_NAME"))
    return on_cloud and (path.startswith("/tmp") or not os.environ.get("DATA_DIR", "").strip())


# Chống ghi DB quá dày: mỗi người dùng chỉ được "chạm" tối đa 1 lần / 5 phút (trong RAM)
_SEEN_THROTTLE = {}


def _note_user_activity(request, user_info):
    """Ghi nhận người dùng quay lại bằng cookie phiên (không cần nhập lại mật khẩu).

    Cookie phiên sống 30 ngày -> phần lớn người dùng không đăng nhập lại, nên nếu chỉ log lúc
    nhập mật khẩu thì lịch sử trông như 'không ai đăng nhập'.
    """
    uid = user_info.get("id") if user_info else None
    if not uid or user_info.get("role") == "guest":
        return
    now = time.time()
    if now - _SEEN_THROTTLE.get(uid, 0) < 300:
        return
    _SEEN_THROTTLE[uid] = now
    try:
        if db.touch_user_seen(uid, 0):
            db.record_login_event(uid, _client_ip(request), request.headers.get("User-Agent", ""), "session")
    except Exception as exc:  # nhật ký không bao giờ được làm hỏng request chính
        print(f"⚠️ Không ghi được hoạt động người dùng: {exc}")


def _check_rate_limit(request, bucket: str = "ai_test", limit: int = 15, window_sec: int = 60) -> tuple[bool, int]:
    """Sliding-window rate limiter per (bucket, ip) protecting AI probe endpoints."""
    now = time.time()
    ip = _client_ip(request)
    key = (bucket, ip)
    recent = [ts for ts in _RATE_LIMIT_BUCKETS.get(key, []) if (now - ts) < window_sec]
    if len(recent) >= limit:
        _RATE_LIMIT_BUCKETS[key] = recent
        oldest = recent[0] if recent else now
        retry_after = max(1, int(window_sec - (now - oldest)))
        return False, retry_after
    recent.append(now)
    if len(_RATE_LIMIT_BUCKETS) > 1000:
        stale = [k for k, arr in _RATE_LIMIT_BUCKETS.items() if not arr or (now - arr[-1]) >= window_sec]
        for k in stale:
            _RATE_LIMIT_BUCKETS.pop(k, None)
    _RATE_LIMIT_BUCKETS[key] = recent
    return True, 0


def _require_admin_if_auth(request):
    """When APP_PASSWORD/REQUIRE_AUTH is active, require authenticated admin for server key/config actions."""
    if not AUTH_ENABLED:
        return None
    user_info = request.get("user") or {}
    if not request.get("_authenticated"):
        return json_resp({"success": False, "error": "Phiên đăng nhập đã hết hạn. Hãy đăng nhập lại.", "auth_required": True}, 401)
    if user_info.get("role") != "admin":
        return json_resp({"success": False, "error": "Chỉ Quản trị viên mới có quyền thao tác cấu hình API Key / 9Router trên server."}, 403)
    return None


def _is_same_origin(request, origin_header: str) -> bool:
    """Validate that an Origin header matches this server's Host/X-Forwarded-Host (CSRF defense)."""
    if not origin_header or origin_header.lower() == "null":
        return True
    try:
        parsed = urlparse(origin_header)
        origin_host = (parsed.netloc or "").lower()
        if not origin_host:
            return False
        req_host = (request.headers.get("X-Forwarded-Host") or request.host or "").split(",")[0].strip().lower()
        if origin_host == req_host:
            return True
        # Match bare hostname when reverse proxies strip default ports (80/443)
        o_name = (parsed.hostname or "").lower()
        r_name = req_host.split(":")[0]
        if o_name and o_name == r_name:
            return True
        # Allow local loopback equivalence (localhost <-> 127.0.0.1)
        if o_name in ("localhost", "127.0.0.1") and r_name in ("localhost", "127.0.0.1"):
            return True
    except Exception:
        return False
    return False


@web.middleware
async def security_guard_middleware(request, handler):
    """Defense-in-depth middleware: CSRF Origin/Fetch-Metadata guard, adaptive rate limits & latency metrics."""
    t0 = time.perf_counter()
    path = request.path or ""
    method = (request.method or "GET").upper()

    # 1. CSRF Cross-Origin Protection on state-changing /api/* routes
    if method in ("POST", "PUT", "DELETE", "PATCH") and path.startswith("/api/"):
        sec_fetch_site = (request.headers.get("Sec-Fetch-Site") or "").strip().lower()
        origin = (request.headers.get("Origin") or "").strip()
        if sec_fetch_site == "cross-site":
            _SECURITY_TELEMETRY["csrf_blocked"] += 1
            return json_resp({"success": False, "error": "Yêu cầu bị từ chối bởi lớp bảo vệ CSRF (cross-site)."}, 403)
        if origin and not _is_same_origin(request, origin):
            _SECURITY_TELEMETRY["csrf_blocked"] += 1
            return json_resp({"success": False, "error": "Nguồn truy cập (Origin) không khớp với máy chủ."}, 403)

    # 2. Adaptive Per-IP Rate Limiting on sensitive/expensive routes
    if method in ("POST", "PUT", "DELETE") and path.startswith("/api/"):
        rl_rule = None
        if path == "/api/auth/register":
            rl_rule = ("auth_register", 10, 600)
        elif path in ("/api/auth/change-password", "/api/auth/revoke-sessions"):
            rl_rule = ("auth_sec", 10, 600)
        elif path in ("/api/code/run", "/api/code/test"):
            rl_rule = ("code_exec", 25, 60)
        elif path == "/api/sql/sandbox-execute":
            rl_rule = ("sql_sandbox", 35, 60)
        elif path == "/api/upload-document":
            rl_rule = ("doc_upload", 20, 300)
        elif path == "/api/admin/backup/upload":
            rl_rule = ("db_restore", 5, 600)
        elif path == "/api/admin/publish-github":
            rl_rule = ("git_publish", 8, 300)
        elif path.startswith("/api/ai/") and not path.startswith("/api/ai/history"):
            rl_rule = ("ai_api", 50, 60)

        if rl_rule:
            bucket, limit, win = rl_rule
            ok, retry_after = _check_rate_limit(request, bucket=bucket, limit=limit, window_sec=win)
            if not ok:
                _SECURITY_TELEMETRY["rate_limited"] += 1
                resp = json_resp({
                    "success": False,
                    "error": f"Bạn thao tác quá nhanh. Vui lòng thử lại sau {retry_after} giây.",
                    "retry_after": retry_after,
                }, 429)
                resp.headers["Retry-After"] = str(retry_after)
                return resp

    try:
        resp = await handler(request)
        return resp
    finally:
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        if path.startswith("/api/"):
            _PERF_STATS["req_count"] += 1
            _PERF_STATS["latency_sum_ms"] += elapsed_ms
            if _PERF_STATS["req_count"] > 50000:
                _PERF_STATS["req_count"] = 1000
                _PERF_STATS["latency_sum_ms"] = elapsed_ms * 1000.0


@web.middleware
async def auth_middleware(request, handler):
    token = request.cookies.get(SESSION_COOKIE, "")
    if not token and request.headers.get("Authorization", "").startswith("Bearer "):
        token = request.headers.get("Authorization", "").split(" ", 1)[1].strip()

    user_info = _parse_session_token(token)
    if user_info:
        request["user"] = user_info
        request["_authenticated"] = True
        if request.path.startswith("/api/"):
            _note_user_activity(request, user_info)
    else:
        request["_authenticated"] = False
        request["user"] = {"id": 1, "role": "admin" if not AUTH_ENABLED else "guest"}

    if not AUTH_ENABLED or request.path in AUTH_EXEMPT_PATHS or request.path.startswith("/static/"):
        return await handler(request)

    if user_info:
        return await handler(request)

    if request.path.startswith("/api/") or request.path.startswith("/ws/"):
        return json_resp({"success": False, "error": "Phiên đăng nhập đã hết hạn. Hãy đăng nhập lại.", "auth_required": True}, 401)
    raise web.HTTPFound("/login")


LOGIN_PAGE_HTML = """<!DOCTYPE html>
<html lang="vi" class="dark">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
<meta name="theme-color" content="#090a0f" />
<title>UniMaster AI Pro • Đăng Nhập & Tạo Tài Khoản</title>
<link rel="icon" href="/icon.svg" />
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>
  *{box-sizing:border-box;margin:0;padding:0}
  body{
    min-height:100vh;display:flex;align-items:center;justify-content:center;padding:24px 16px;
    font-family:'Plus Jakarta Sans',system-ui,-apple-system,sans-serif;
    background:#08090d;color:#f3f4f6;
    background-image:
      radial-gradient(circle at 20% 15%, rgba(99,102,241,0.18), transparent 45%),
      radial-gradient(circle at 80% 85%, rgba(16,185,129,0.12), transparent 45%);
    background-attachment:fixed;
  }
  .card{
    width:100%;max-width:440px;background:#0f1118;
    border:1px solid rgba(255,255,255,0.08);border-radius:28px;
    padding:36px 32px;
    box-shadow:0 30px 80px -15px rgba(0,0,0,0.8), 0 0 1px 1px rgba(255,255,255,0.05);
    animation:cardIn .4s cubic-bezier(0.16, 1, 0.3, 1);
  }
  @keyframes cardIn{from{opacity:0;transform:translateY(16px) scale(0.97)}to{opacity:1;transform:none}}
  .logo-wrap{display:flex;align-items:center;gap:12px;margin-bottom:24px}
  .logo-icon{
    width:48px;height:48px;border-radius:16px;
    background:linear-gradient(135deg,#6366f1,#8b5cf6);
    display:flex;align-items:center;justify-content:center;
    font-size:22px;font-weight:800;color:#fff;
    box-shadow:0 10px 25px -5px rgba(99,102,241,0.45);
  }
  .logo-text h1{font-size:20px;font-weight:800;letter-spacing:-0.02em;color:#fff}
  .logo-text p{font-size:12px;color:#94a3b8;font-weight:500}
  
  .tabs{
    display:flex;background:#161922;padding:4px;border-radius:14px;
    margin-bottom:24px;border:1px solid rgba(255,255,255,0.05);
  }
  .tab-btn{
    flex:1;padding:10px 0;text-align:center;font-size:13px;font-weight:700;
    border:0;background:transparent;color:#94a3b8;border-radius:10px;cursor:pointer;
    transition:all .18s ease;
  }
  .tab-btn.active{background:#232736;color:#fff;box-shadow:0 2px 8px rgba(0,0,0,0.3)}
  
  .form-group{margin-bottom:16px}
  label{display:block;font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:0.05em;color:#94a3b8;margin-bottom:6px}
  input{
    width:100%;padding:13px 16px;border-radius:14px;
    border:1px solid rgba(255,255,255,0.1);background:#141721;
    color:#fff;font-size:14px;font-family:inherit;outline:none;transition:all .18s;
  }
  input:focus{border-color:#818cf8;box-shadow:0 0 0 3px rgba(129,140,248,0.2)}
  
  .btn-submit{
    width:100%;padding:14px;border:0;border-radius:14px;margin-top:8px;
    background:linear-gradient(135deg,#6366f1,#4f46e5);color:#fff;
    font-size:14px;font-weight:700;cursor:pointer;transition:all .18s;
    box-shadow:0 10px 20px -5px rgba(99,102,241,0.4);
  }
  .btn-submit:hover{opacity:.95;transform:translateY(-1px)}
  .btn-submit:active{transform:translateY(0)}
  
  .btn-admin{
    width:100%;padding:11px;border:1px solid rgba(255,255,255,0.08);border-radius:12px;margin-top:14px;
    background:transparent;color:#cbd5e1;font-size:12px;font-weight:600;cursor:pointer;transition:all .18s;
    display:flex;align-items:center;justify-content:center;gap:6px;
  }
  .btn-admin:hover{background:rgba(255,255,255,0.04);border-color:rgba(255,255,255,0.16)}
  
  .alert{
    padding:12px 14px;border-radius:12px;font-size:12px;font-weight:600;margin-bottom:18px;
    display:none;animation:cardIn .25s ease;
  }
  .alert-err{background:rgba(239,68,68,0.12);border:1px solid rgba(239,68,68,0.3);color:#fca5a5}
  .alert-ok{background:rgba(16,185,129,0.12);border:1px solid rgba(16,185,129,0.3);color:#6ee7b7}
  
  .hint{font-size:11px;color:#64748b;text-align:center;margin-top:20px;line-height:1.5}
</style>
</head>
<body>
  <div class="card">
    <div class="logo-wrap">
      <div class="logo-icon">U</div>
      <div class="logo-text">
        <h1>UniMaster AI Pro</h1>
        <p>Hệ thống Ôn thi & Thực hành Đại học</p>
      </div>
    </div>

    <!-- Mode Tabs -->
    <div class="tabs">
      <button type="button" class="tab-btn active" id="tab-login" onclick="switchAuthTab('login')">Đăng Nhập</button>
      <button type="button" class="tab-btn" id="tab-register" onclick="switchAuthTab('register')">Tạo Tài Khoản Mới</button>
    </div>

    <div id="alert-box" class="alert alert-err"></div>

    <!-- Login Form -->
    <form id="form-login" onsubmit="handleLoginSubmit(event)">
      <div class="form-group">
        <label>Tên đăng nhập (hoặc để trống nếu là Quản trị)</label>
        <input type="text" id="login-username" placeholder="admin hoặc tên tài khoản" autocomplete="username" />
      </div>
      <div class="form-group">
        <label>Mật khẩu truy cập</label>
        <input type="password" id="login-password" placeholder="Nhập mật khẩu..." required autocomplete="current-password" />
      </div>
      <button type="submit" class="btn-submit" id="btn-login-submit">Đăng Nhập Ngay</button>
      <button type="button" class="btn-admin" onclick="fillAdminDefault()">
        <span>👑</span> Đăng nhập nhanh Quản Trị Viên (Admin)
      </button>
    </form>

    <!-- Register Form -->
    <form id="form-register" style="display:none" onsubmit="handleRegisterSubmit(event)">
      <div class="form-group">
        <label>Họ và tên sinh viên</label>
        <input type="text" id="reg-fullname" placeholder="VD: Nguyễn Văn A" required />
      </div>
      <div class="form-group">
        <label>Tên đăng nhập (viết liền không dấu)</label>
        <input type="text" id="reg-username" placeholder="VD: nguyen_a_ctump" required autocomplete="username" />
      </div>
      <div class="form-group">
        <label>Mật khẩu (tối thiểu 4 ký tự)</label>
        <input type="password" id="reg-password" placeholder="Nhập mật khẩu riêng..." required autocomplete="new-password" />
      </div>
      <button type="submit" class="btn-submit" id="btn-reg-submit" style="background:linear-gradient(135deg,#10b981,#059669)">Tạo Tài Khoản Sinh Viên</button>
    </form>

    <div class="hint">
      🔒 Phân quyền bảo mật: Chỉ có Quản trị viên tối cao mới có quyền quản lý hệ thống. Sinh viên sở hữu hồ sơ và tiến độ thi riêng biệt.
    </div>
  </div>

<script>
let currentMode = 'login';

function switchAuthTab(mode) {
  currentMode = mode;
  document.getElementById('tab-login').classList.toggle('active', mode === 'login');
  document.getElementById('tab-register').classList.toggle('active', mode === 'register');
  document.getElementById('form-login').style.display = (mode === 'login') ? 'block' : 'none';
  document.getElementById('form-register').style.display = (mode === 'register') ? 'block' : 'none';
  hideAlert();
}

function showAlert(msg, isOk = false) {
  const el = document.getElementById('alert-box');
  el.textContent = msg;
  el.className = isOk ? 'alert alert-ok' : 'alert alert-err';
  el.style.display = 'block';
}

function hideAlert() {
  document.getElementById('alert-box').style.display = 'none';
}

function fillAdminDefault() {
  document.getElementById('login-username').value = 'admin';
  document.getElementById('login-password').value = 'uni-5292';
  document.getElementById('login-password').focus();
}

async function handleLoginSubmit(e) {
  e.preventDefault();
  hideAlert();
  const btn = document.getElementById('btn-login-submit');
  const u = document.getElementById('login-username').value.trim();
  const p = document.getElementById('login-password').value;
  btn.disabled = true;
  btn.textContent = 'Đang xác thực...';

  try {
    const res = await fetch('/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username: u, password: p })
    });
    const data = await res.json();
    if (data.success) {
      showAlert('✅ Đăng nhập thành công! Đang chuyển hướng...', true);
      setTimeout(() => { window.location.href = '/'; }, 400);
    } else {
      showAlert(data.error || 'Sai thông tin đăng nhập');
      btn.disabled = false;
      btn.textContent = 'Đăng Nhập Ngay';
    }
  } catch (err) {
    showAlert('Lỗi kết nối máy chủ: ' + err.message);
    btn.disabled = false;
    btn.textContent = 'Đăng Nhập Ngay';
  }
}

async function handleRegisterSubmit(e) {
  e.preventDefault();
  hideAlert();
  const btn = document.getElementById('btn-reg-submit');
  const fn = document.getElementById('reg-fullname').value.trim();
  const u = document.getElementById('reg-username').value.trim();
  const p = document.getElementById('reg-password').value;
  btn.disabled = true;
  btn.textContent = 'Đang khởi tạo tài khoản...';

  try {
    const res = await fetch('/api/auth/register', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username: u, password: p, full_name: fn })
    });
    const data = await res.json();
    if (data.success) {
      showAlert('🎉 Tạo tài khoản thành công! Đang vào hệ thống...', true);
      setTimeout(() => { window.location.href = '/'; }, 600);
    } else {
      showAlert(data.error || 'Không thể tạo tài khoản');
      btn.disabled = false;
      btn.textContent = 'Tạo Tài Khoản Sinh Viên';
    }
  } catch (err) {
    showAlert('Lỗi kết nối máy chủ: ' + err.message);
    btn.disabled = false;
    btn.textContent = 'Tạo Tài Khoản Sinh Viên';
  }
}
</script>
</body>
</html>"""



async def login_page(request):
    if not AUTH_ENABLED or _valid_session_token(request.cookies.get(SESSION_COOKIE, "")):
        raise web.HTTPFound("/")
    return web.Response(text=LOGIN_PAGE_HTML, content_type="text/html", charset="utf-8")


async def login_api(request):
    return await auth_login_api(request)


async def auth_login_api(request):
    ip = _client_ip(request)
    fails, locked_until = _LOGIN_FAILS.get(ip, [0, 0])
    now = time.time()
    if locked_until > now:
        return json_resp({"success": False, "error": f"Nhập sai quá nhiều lần. Thử lại sau {int(locked_until - now)} giây."}, 429)

    data = await safe_get_json(request)
    username = str(data.get("username", "")).strip().lower()
    pw = str(data.get("password") or data.get("code") or "").strip()

    user = None
    # Quick Admin access: if username is 'admin' or blank
    if username in ["admin", ""]:
        user = db.verify_user("admin", pw)
        if not user and APP_PASSWORD and hmac.compare_digest(pw.encode("utf-8"), APP_PASSWORD.encode("utf-8")):
            db.ensure_admin_user(pw)
            user = db.verify_user("admin", pw)

    if not user and username:
        user = db.verify_user(username, pw)

    if user:
        _LOGIN_FAILS.pop(ip, None)
        db.record_login_event(user["id"], ip, request.headers.get("User-Agent", ""), "login", username=user.get("username", ""))
        _SEEN_THROTTLE[user["id"]] = time.time()
        try:
            db.touch_user_seen(user["id"], 0)
        except Exception:
            pass
        token = _make_session_token(user["id"], user["role"], user.get("session_version", 1))
        resp = json_resp({"success": True, "user": user, "token": token})
        resp.set_cookie(
            SESSION_COOKIE, token, max_age=SESSION_DAYS * 86400,
            httponly=True, samesite="Lax", secure=_is_https(request), path="/"
        )
        return resp

    fails += 1
    lock = now + min(300, 15 * (2 ** (fails - 5))) if fails >= 5 else 0
    if lock > now:
        _SECURITY_TELEMETRY["login_lockouts"] += 1
    _LOGIN_FAILS[ip] = [fails, lock]
    # Ghi cả lần đăng nhập SAI (không lưu mật khẩu) để admin phát hiện người lạ dò mật khẩu
    try:
        db.record_login_event(0, ip, request.headers.get("User-Agent", ""), "login_failed",
                              username=username or "admin", success=False)
    except Exception as exc:
        print(f"⚠️ Không ghi được đăng nhập sai: {exc}")
    return json_resp({"success": False, "error": "Tên đăng nhập hoặc mật khẩu không chính xác."}, 401)


async def auth_register_api(request):
    data = await safe_get_json(request)
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", "")).strip()
    full_name = str(data.get("full_name", "")).strip() or username
    try:
        user = db.create_user(username, password, full_name, role="student")
        db.record_login_event(user["id"], _client_ip(request), request.headers.get("User-Agent", ""), "register", username=user.get("username", ""))
        _SEEN_THROTTLE[user["id"]] = time.time()  # tránh ghi thêm 1 sự kiện 'session' thừa ngay sau khi đăng ký
        try:
            db.touch_user_seen(user["id"], 0)
        except Exception:
            pass
        token = _make_session_token(user["id"], user["role"], user.get("session_version", 1))
        resp = json_resp({"success": True, "user": user, "token": token})
        resp.set_cookie(
            SESSION_COOKIE, token, max_age=SESSION_DAYS * 86400,
            httponly=True, samesite="Lax", secure=_is_https(request), path="/"
        )
        return resp
    except ValueError as e:
        return json_resp({"success": False, "error": str(e)}, 400)
    except Exception as e:
        print(f"⚠️ auth_register_api error: {e}")
        return json_resp({"success": False, "error": "Không thể khởi tạo tài khoản lúc này. Vui lòng thử lại."}, 500)


async def auth_logout_api(request):
    token = request.cookies.get(SESSION_COOKIE, "")
    if not token and request.headers.get("Authorization", "").startswith("Bearer "):
        token = request.headers.get("Authorization", "").split(" ", 1)[1].strip()
    if token:
        _revoke_token(token)
    user_info = request.get("user") or {}
    if user_info.get("id") and user_info.get("role") != "guest":
        try:
            db.record_login_event(user_info["id"], _client_ip(request), request.headers.get("User-Agent", ""), "logout")
        except Exception:
            pass
    resp = json_resp({"success": True})
    resp.del_cookie(SESSION_COOKIE, path="/")
    return resp


async def auth_change_password_api(request):
    """Đổi mật khẩu an toàn: PBKDF2-SHA256 260k + tăng session_version để đá mọi thiết bị khác."""
    user_info = request.get("user") or {}
    uid = int(user_info.get("id") or 0)
    if not uid or user_info.get("role") == "guest":
        return json_resp({"success": False, "error": "Vui lòng đăng nhập để đổi mật khẩu."}, 401)
    data = await safe_get_json(request)
    cur_pw = str(data.get("current_password") or "")
    new_pw = str(data.get("new_password") or "")
    try:
        updated = await asyncio.to_thread(db.change_user_password, uid, cur_pw, new_pw)
        _SESSION_VER_CACHE[uid] = (updated["session_version"], time.time())
        _SECURITY_TELEMETRY["revoked_sessions"] += 1
        db.record_login_event(uid, _client_ip(request), request.headers.get("User-Agent", ""), "password_changed", username=updated.get("username", ""))
        token = _make_session_token(uid, updated["role"], updated["session_version"])
        resp = json_resp({
            "success": True,
            "message": "Đã đổi mật khẩu thành công (PBKDF2 260.000 vòng) và thu hồi toàn bộ phiên cũ trên thiết bị khác!",
            "session_version": updated["session_version"],
        })
        resp.set_cookie(
            SESSION_COOKIE, token, max_age=SESSION_DAYS * 86400,
            httponly=True, samesite="Lax", secure=_is_https(request), path="/"
        )
        return resp
    except ValueError as e:
        return json_resp({"success": False, "error": str(e)}, 400)
    except Exception as e:
        print(f"⚠️ auth_change_password_api error: {e}")
        return json_resp({"success": False, "error": "Không thể đổi mật khẩu lúc này."}, 500)


async def auth_revoke_sessions_api(request):
    """Thu hồi mọi phiên đăng nhập cũ trên tất cả thiết bị khác (1-click Panic Logout)."""
    user_info = request.get("user") or {}
    uid = int(user_info.get("id") or 0)
    if not uid or user_info.get("role") == "guest":
        return json_resp({"success": False, "error": "Chưa đăng nhập."}, 401)
    try:
        new_ver = await asyncio.to_thread(db.bump_user_session_version, uid)
        _SESSION_VER_CACHE[uid] = (new_ver, time.time())
        _SECURITY_TELEMETRY["revoked_sessions"] += 1
        db.record_login_event(uid, _client_ip(request), request.headers.get("User-Agent", ""), "sessions_revoked")
        # Đóng các kết nối WebSocket đồng bộ khác đang mở của tài khoản này
        closed_ws = 0
        for peer in list(_SYNC_WS_CLIENTS.get(uid) or ()):
            try:
                await peer.close(code=4001, message=b"Session revoked")
                closed_ws += 1
            except Exception:
                pass
        role = user_info.get("role") or "student"
        token = _make_session_token(uid, role, new_ver)
        resp = json_resp({
            "success": True,
            "session_version": new_ver,
            "disconnected_devices": closed_ws,
            "message": f"Đã thu hồi toàn bộ phiên đăng nhập cũ (phiên bản #{new_ver})!",
        })
        resp.set_cookie(
            SESSION_COOKIE, token, max_age=SESSION_DAYS * 86400,
            httponly=True, samesite="Lax", secure=_is_https(request), path="/"
        )
        return resp
    except Exception as e:
        print(f"⚠️ auth_revoke_sessions_api error: {e}")
        return json_resp({"success": False, "error": "Không thể thu hồi phiên đăng nhập."}, 500)


async def api_security_status(request):
    """Trạng thái lá chắn bảo mật & thiết bị đang hoạt động cho Security Center UI."""
    user_info = request.get("user") or {}
    uid = int(user_info.get("id") or 1)
    is_https = _is_https(request)
    ws_count = len(_SYNC_WS_CLIENTS.get(uid) or ())
    total_ws = sum(len(s) for s in _SYNC_WS_CLIENTS.values())
    recent_events = []
    try:
        recent_events = await asyncio.to_thread(db.get_login_events, uid, 12)
    except Exception:
        pass
    checks = [
        {"id": "csp", "label": "Content-Security-Policy (Chống XSS/Inject)", "active": True},
        {"id": "csrf", "label": "CSRF Origin & Sec-Fetch-Site Shield", "active": True},
        {"id": "rate_limit", "label": "Adaptive Multi-Bucket Rate Limiter", "active": True},
        {"id": "pbkdf2", "label": "PBKDF2-HMAC-SHA256 (260.000 vòng)", "active": True},
        {"id": "cookie", "label": "HttpOnly + SameSite=Lax + Token Revocation", "active": True},
        {"id": "sql_sandbox", "label": "SQLite Read-Only Authorizer + DoS Guard", "active": True},
        {"id": "https", "label": "Kết nối mã hóa HTTPS / TLS + HSTS", "active": is_https},
        {"id": "auth", "label": "Khóa đăng nhập đa tài khoản (AUTH_ENABLED)", "active": AUTH_ENABLED},
    ]
    active_core = sum(1 for c in checks[:6] if c["active"])
    score = int(round((active_core / 6) * 85 + (10 if is_https else 5) + (5 if AUTH_ENABLED else 3)))
    grade = "A+" if score >= 95 else ("A" if score >= 88 else "B+")
    return json_resp({
        "success": True,
        "security_score": min(100, score),
        "grade": grade,
        "auth_enabled": AUTH_ENABLED,
        "https_active": is_https,
        "ephemeral_storage": _storage_is_ephemeral(),
        "online_devices": ws_count,
        "total_ws_connections": total_ws,
        "revoked_tokens_tracked": len(_REVOKED_TOKENS),
        "telemetry": dict(_SECURITY_TELEMETRY),
        "checks": checks,
        "recent_events": recent_events,
    })


async def api_system_metrics(request):
    """Bảng đo hiệu năng hệ thống thời gian thực (SQLite WAL/Indexes, Hot-Cache, Latency)."""
    db_metrics = await asyncio.to_thread(db.get_db_health_metrics)
    hits = _PERF_STATS["cache_hits"]
    misses = _PERF_STATS["cache_misses"]
    total_lookups = hits + misses
    hit_rate = round((hits / total_lookups) * 100.0, 1) if total_lookups > 0 else 100.0
    reqs = _PERF_STATS["req_count"]
    avg_ms = round(_PERF_STATS["latency_sum_ms"] / reqs, 2) if reqs > 0 else 0.0
    uptime_s = max(1, int(time.time() - _SERVER_START_TS))
    total_ws = sum(len(s) for s in _SYNC_WS_CLIENTS.values())
    return json_resp({
        "success": True,
        "version": "56.0",
        "uptime_seconds": uptime_s,
        "db": db_metrics,
        "cache": {
            "entries": len(_HOT_CACHE),
            "hits": hits,
            "misses": misses,
            "hit_rate_pct": hit_rate,
        },
        "api": {
            "requests_counted": reqs,
            "avg_latency_ms": avg_ms,
            "ws_clients": total_ws,
        },
        "security_blocks": sum(_SECURITY_TELEMETRY.values()),
    })


async def api_system_cache_clear(request):
    """Dọn bộ nhớ đệm máy chủ & chạy PRAGMA optimize để duy trì tốc độ tối đa."""
    cleared = len(_HOT_CACHE)
    _invalidate_hot_cache(None)
    _SESSION_VER_CACHE.clear()
    try:
        def _opt():
            conn = db.get_connection()
            try:
                conn.execute("PRAGMA optimize")
            finally:
                conn.close()
        await asyncio.to_thread(_opt)
    except Exception:
        pass
    return json_resp({
        "success": True,
        "cleared_entries": cleared,
        "message": f"Đã làm sạch {cleared} mục cache máy chủ và tối ưu chỉ mục SQLite!",
    })


async def auth_me_api(request):
    user_info = request.get("user")
    if not user_info or user_info.get("role") == "guest":
        return json_resp({"success": False, "error": "Chưa đăng nhập", "auth_required": True}, 401)
    full_user = await asyncio.to_thread(db.get_user_by_id, user_info["id"])
    if not full_user and AUTH_ENABLED:
        # Cookie còn hạn nhưng tài khoản không còn trong DB (vd. Render khởi động lại làm DB về bản seed).
        # Xóa cookie để người dùng đăng nhập/đăng ký lại thay vì bị "đăng nhập ma".
        resp = json_resp({"success": False, "error": "Tài khoản không còn tồn tại trên máy chủ. Hãy đăng nhập lại.", "auth_required": True}, 401)
        resp.del_cookie(SESSION_COOKIE, path="/")
        return resp
    return json_resp({"success": True, "user": full_user or user_info})


async def auth_login_history_api(request):
    user_info = request.get("user")
    if not user_info or user_info.get("role") == "guest":
        return json_resp({"success": False, "error": "Chưa đăng nhập"}, 401)
    return json_resp({"success": True, "events": db.get_login_events(user_info["id"])})


async def admin_login_events_api(request):
    """Nhật ký đăng nhập toàn hệ thống — chỉ admin."""
    user_info = request.get("user", {})
    if user_info.get("role") != "admin":
        return json_resp({"success": False, "error": "Chỉ Quản trị viên mới xem được nhật ký đăng nhập toàn hệ thống."}, 403)
    try:
        limit = int(request.query.get("limit", "100"))
    except ValueError:
        limit = 100
    only_failed = request.query.get("failed", "") in ("1", "true", "yes")
    return json_resp({
        "success": True,
        "events": db.get_all_login_events(limit, only_failed),
        "summary": db.get_login_summary(),
        "ephemeral_storage": _storage_is_ephemeral(),
        "db_path": os.path.basename(os.path.dirname(os.path.abspath(db.DB_PATH))) or "",
    })


async def admin_get_users_api(request):
    user_info = request.get("user", {})
    if user_info.get("role") != "admin":
        return json_resp({"success": False, "error": "Chỉ Quản trị viên mới có quyền xem danh sách người dùng."}, 403)
    users = db.get_all_users()
    return json_resp({"success": True, "users": users})


async def admin_delete_user_api(request):
    user_info = request.get("user", {})
    if user_info.get("role") != "admin":
        return json_resp({"success": False, "error": "Chỉ Quản trị viên mới có quyền xóa người dùng."}, 403)
    target_id = int(request.match_info["id"])
    try:
        db.delete_user(target_id)
        return json_resp({"success": True})
    except ValueError as e:
        return json_resp({"success": False, "error": str(e)}, 400)
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def logout_api(request):
    resp = json_resp({"success": True})
    resp.del_cookie(SESSION_COOKIE, path="/")
    return resp


async def healthz(request):
    return web.Response(text="ok")


@web.middleware
async def no_cache_static_middleware(request, handler):
    style_token = None
    if request.path.startswith("/api/ai/"):
        b64_style = (request.headers.get("X-AI-Style-B64") or "").strip()
        if b64_style:
            try:
                decoded_style = base64.b64decode(b64_style.encode("ascii")).decode("utf-8", errors="ignore").strip()
                if decoded_style:
                    style_token = ai.set_request_ai_style_override(decoded_style)
            except Exception:
                pass
    try:
        resp = await handler(request)
        raised = None
    except web.HTTPException as exc:
        resp = exc
        raised = exc
    finally:
        if style_token is not None:
            ai.reset_request_ai_style_override(style_token)

    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    resp.headers.setdefault("Permissions-Policy", "camera=(self), microphone=(self), geolocation=(), payment=(), usb=()")
    resp.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
    resp.headers.setdefault("X-Permitted-Cross-Domain-Policies", "none")
    if _is_https(request):
        resp.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    if (
        not request.path.startswith("/api/")
        and not request.path.startswith("/ws/")
        and not isinstance(resp, web.WebSocketResponse)
    ):
        resp.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.tailwindcss.com https://cdn.jsdelivr.net https://cdnjs.cloudflare.com https://unpkg.com; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://cdn.jsdelivr.net https://cdnjs.cloudflare.com; "
            "font-src 'self' data: https://fonts.gstatic.com https://cdn.jsdelivr.net https://cdnjs.cloudflare.com; "
            "img-src 'self' data: blob: https:; "
            "connect-src 'self' ws: wss: https:; "
            "media-src 'self' data: blob:; "
            "worker-src 'self' blob:; "
            "object-src 'none'; "
            "base-uri 'self'; "
            "frame-ancestors 'self'"
        )

    if (
        isinstance(resp, web.StreamResponse)
        and not isinstance(resp, web.WebSocketResponse)
        and not resp.prepared
    ):
        ctype = (getattr(resp, "content_type", "") or "").lower()
        if (
            request.path == "/"
            or request.path.startswith("/static/")
            or any(t in ctype for t in ("json", "javascript", "css", "html", "svg", "text"))
        ):
            if not any(request.path.lower().endswith(ext) for ext in (".png", ".jpg", ".jpeg", ".webp", ".gif", ".woff2", ".mp3")):
                try:
                    resp.enable_compression()
                except Exception:
                    pass

    if request.path.startswith("/static/") and "v=" in (request.query_string or ""):
        resp.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    elif (
        request.path == "/"
        or request.path.startswith("/static/")
        or request.path.startswith("/api/ai/")
        or request.path in ("/api/settings", "/api/progress", "/api/sync/vault")
        or request.path.startswith("/api/progress/")
    ):
        resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"

    if raised is not None:
        raise raised
    return resp


_FAST_JSON_DUMPS = functools.partial(json.dumps, separators=(',', ':'), ensure_ascii=False, default=str)

def json_resp(data, status=200):
    return web.json_response(data, status=status, dumps=_FAST_JSON_DUMPS)


async def safe_get_json(request):
    try:
        return await request.json()
    except Exception:
        try:
            raw = await request.read()
            if not raw:
                return {}
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                text = raw.decode("latin-1", errors="replace")
            text = text.strip()
            if not text:
                return {}
            parsed = json.loads(text)
            return parsed if isinstance(parsed, dict) else {}
        except Exception:
            return {}


# ==========================================
# Handlers: Môn học (v56.0 Hot-Cache + ETag 304)
# ==========================================
async def get_subjects(request):
    cache_key = "subjects:all"
    cached = _hot_cache_get(request, cache_key, max_age=300.0)
    if cached is not None:
        return cached
    subjects = await asyncio.to_thread(db.get_all_subjects)
    return _hot_cache_set(cache_key, {"success": True, "subjects": subjects}, subject_id=None)


async def create_subject(request):
    try:
        data = await safe_get_json(request)
        code = data.get("code", "").strip().upper()
        name = data.get("name", "").strip()
        icon = data.get("icon", "📚")
        category = data.get("category", "Đại cương")
        description = data.get("description", "")

        if not code or not name:
            return json_resp({"success": False, "error": "Mã môn và tên môn không được để trống"}, 400)

        sid = await asyncio.to_thread(db.add_subject, code, name, icon, category, description)
        _invalidate_hot_cache(None)
        return json_resp({"success": True, "id": sid, "subject_id": sid, "message": "Thêm môn học thành công!"})
    except Exception as e:
        print(f"⚠️ create_subject error: {e}")
        return json_resp({"success": False, "error": "Không thể tạo môn học (mã môn có thể đã tồn tại)."}, 400)


async def delete_subject(request):
    try:
        sid = int(request.match_info["id"])
        await asyncio.to_thread(db.delete_subject, sid)
        _invalidate_hot_cache(None)
        return json_resp({"success": True, "message": "Đã xóa môn học"})
    except Exception as e:
        print(f"⚠️ delete_subject error: {e}")
        return json_resp({"success": False, "error": "Không thể xóa môn học này."}, 500)


# ==========================================
# Handlers: Câu hỏi Đa Định Dạng & Thi Thử
# ==========================================
async def get_questions(request):
    try:
        sid = int(request.match_info["id"])
        limit = request.query.get("limit")
        random_order = request.query.get("random") == "1"
        q_type = request.query.get("type", "all")
        difficulty = request.query.get("difficulty", "all")
        topic_tag = request.query.get("topic_tag") or request.query.get("chapter")

        cache_key = None
        if not random_order:
            cache_key = f"q:{sid}:{q_type}:{difficulty}:{limit or ''}:{topic_tag or ''}"
            cached = _hot_cache_get(request, cache_key, max_age=300.0)
            if cached is not None:
                return cached

        def _fetch():
            return db.get_questions_by_subject(
                sid, q_type=q_type, limit=limit, random_order=random_order, topic_tag=topic_tag, difficulty=difficulty
            )

        questions = await asyncio.to_thread(_fetch)
        payload = {"success": True, "questions": questions}
        if cache_key:
            return _hot_cache_set(cache_key, payload, subject_id=sid)
        return json_resp(payload)
    except Exception as e:
        print(f"⚠️ get_questions error: {e}")
        return json_resp({"success": False, "error": "Không thể tải danh sách câu hỏi."}, 500)


async def create_question(request):
    try:
        sid = int(request.match_info["id"])
        data = await safe_get_json(request)
        qid = db.add_question(
            subject_id=sid,
            question_text=data["question_text"],
            code_snippet=data.get("code_snippet", ""),
            option_a=data.get("option_a", ""),
            option_b=data.get("option_b", ""),
            option_c=data.get("option_c", ""),
            option_d=data.get("option_d", ""),
            correct_option=data["correct_option"],
            explanation=data.get("explanation", ""),
            difficulty=data.get("difficulty", "medium"),
            q_type=data.get("q_type", "mcq"),
            image_url=data.get("image_url", ""),
            topic_tag=data.get("topic_tag", "")
        )
        _invalidate_hot_cache(sid)
        return json_resp({"success": True, "id": qid})
    except Exception as e:
        print(f"⚠️ create_question error: {e}")
        return json_resp({"success": False, "error": "Không thể lưu câu hỏi mới."}, 500)


_GITHUB_PUBLISH_LOCK = asyncio.Lock()


def _sync_ddcb_json_if_needed(old_q: dict, updated_q: dict):
    """If a Điều Dưỡng Cơ Bản question is edited, keep seed/dieuduong_coban_600.json in sync too."""
    try:
        sub_id = int(updated_q.get("subject_id") or 0)
        subs = db.get_all_subjects()
        sub = next((s for s in subs if int(s["id"]) == sub_id), None)
        if not sub or str(sub.get("code") or "").upper() != "DIEUDUONG_CB":
            return False
        json_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "seed", "dieuduong_coban_600.json")
        if not os.path.isfile(json_path):
            return False
        with open(json_path, "r", encoding="utf-8") as f:
            items = json.load(f)
        if not isinstance(items, list):
            return False
        old_txt = (old_q.get("question_text") or "").strip()
        changed = False
        for item in items:
            if (item.get("question_text") or "").strip() == old_txt:
                item["question_text"] = updated_q.get("question_text", item["question_text"])
                item["option_a"] = updated_q.get("option_a", item.get("option_a", ""))
                item["option_b"] = updated_q.get("option_b", item.get("option_b", ""))
                item["option_c"] = updated_q.get("option_c", item.get("option_c", ""))
                item["option_d"] = updated_q.get("option_d", item.get("option_d", ""))
                item["correct_option"] = updated_q.get("correct_option", item.get("correct_option", "A"))
                item["explanation"] = updated_q.get("explanation", item.get("explanation", ""))
                item["difficulty"] = updated_q.get("difficulty", item.get("difficulty", "medium"))
                item["topic_tag"] = updated_q.get("topic_tag", item.get("topic_tag", ""))
                changed = True
                break
        if changed:
            tmp = json_path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(items, f, ensure_ascii=False, indent=2)
            os.replace(tmp, json_path)
        return changed
    except Exception as exc:
        print(f"⚠️ _sync_ddcb_json_if_needed error: {exc}")
        return False


async def get_question_detail_api(request):
    try:
        qid = int(request.match_info["id"])
        row = await asyncio.to_thread(db.get_question_by_id, qid)
        if not row:
            return json_resp({"success": False, "error": "Không tìm thấy câu hỏi."}, 404)
        return json_resp({"success": True, "question": row})
    except Exception as e:
        print(f"⚠️ get_question_detail_api error: {e}")
        return json_resp({"success": False, "error": "Không thể tải câu hỏi."}, 500)


async def update_question_api(request):
    """Cho phép sửa trực tiếp nội dung câu hỏi, đáp án A/B/C/D, đáp án đúng & lời giải."""
    try:
        qid = int(request.match_info["id"])
        data = await safe_get_json(request)
        old_q = await asyncio.to_thread(db.get_question_by_id, qid)
        if not old_q:
            return json_resp({"success": False, "error": "Không tìm thấy câu hỏi cần sửa."}, 404)

        q_text = str(data.get("question_text", old_q.get("question_text", ""))).strip()
        if not q_text:
            return json_resp({"success": False, "error": "Nội dung câu hỏi không được để trống."}, 400)

        q_type = str(data.get("q_type") or old_q.get("q_type") or "mcq").strip()
        corr = str(data.get("correct_option", old_q.get("correct_option", "A"))).strip()
        if q_type == "mcq":
            corr = corr.upper()[:1]
            if corr not in ("A", "B", "C", "D"):
                return json_resp({"success": False, "error": "Đáp án đúng trắc nghiệm phải là A, B, C hoặc D."}, 400)

        fields = {
            "question_text": q_text,
            "option_a": data.get("option_a", old_q.get("option_a", "")),
            "option_b": data.get("option_b", old_q.get("option_b", "")),
            "option_c": data.get("option_c", old_q.get("option_c", "")),
            "option_d": data.get("option_d", old_q.get("option_d", "")),
            "correct_option": corr,
            "explanation": data.get("explanation", old_q.get("explanation", "")),
            "difficulty": data.get("difficulty", old_q.get("difficulty", "medium")),
            "topic_tag": data.get("topic_tag", old_q.get("topic_tag", "")),
            "code_snippet": data.get("code_snippet", old_q.get("code_snippet", "")),
            "q_type": q_type,
        }
        updated = await asyncio.to_thread(db.update_question, qid, fields)
        if not updated:
            return json_resp({"success": False, "error": "Không thể cập nhật câu hỏi."}, 500)

        _invalidate_hot_cache(updated.get("subject_id"))
        await asyncio.to_thread(_sync_ddcb_json_if_needed, old_q, updated)
        return json_resp({"success": True, "question": updated, "message": f"Đã lưu sửa đổi cho câu hỏi #{qid}!"})
    except Exception as e:
        print(f"⚠️ update_question_api error: {e}")
        return json_resp({"success": False, "error": "Lỗi khi cập nhật câu hỏi."}, 500)


async def delete_question_api(request):
    try:
        qid = int(request.match_info["id"])
        deleted = await asyncio.to_thread(db.delete_question, qid)
        if not deleted:
            return json_resp({"success": False, "error": "Không tìm thấy câu hỏi cần xóa."}, 404)
        _invalidate_hot_cache(deleted.get("subject_id"))
        return json_resp({"success": True, "deleted": deleted, "message": f"Đã xóa câu hỏi #{qid}."})
    except Exception as e:
        print(f"⚠️ delete_question_api error: {e}")
        return json_resp({"success": False, "error": "Không thể xóa câu hỏi."}, 500)


async def admin_publish_github_api(request):
    """Tạo bản seed sạch (xóa toàn bộ API key & dữ liệu cá nhân) rồi commit & push lên GitHub."""
    auth_err = _require_admin_if_auth(request)
    if auth_err:
        return auth_err

    data = await safe_get_json(request)
    raw_note = re.sub(r"[\r\n\t\"`$|;&<>]+", " ", str(data.get("commit_message") or "")).strip()[:100]
    commit_msg = raw_note or "fix(questions): cập nhật câu hỏi & đáp án từ UniMaster AI"

    def _run_git_publish():
        import subprocess
        import make_cloud_seed

        root_dir = os.path.dirname(os.path.abspath(__file__))
        seed_info = make_cloud_seed.build_clean_seed()

        if not os.path.isdir(os.path.join(root_dir, ".git")):
            return {
                "success": True,
                "pushed": False,
                "cloud_only": True,
                "seed_questions": seed_info.get("questions", 0),
                "message": "Đã lưu thay đổi vào CSDL máy chủ Cloud! (Đẩy lên GitHub chỉ chạy được từ máy PC có kho Git cục bộ).",
            }

        files_to_stage = ["seed/unimaster_seed.db"]
        ddcb_rel = "seed/dieuduong_coban_600.json"
        if os.path.isfile(os.path.join(root_dir, ddcb_rel)):
            files_to_stage.append(ddcb_rel)

        add_res = subprocess.run(
            ["git", "add", *files_to_stage],
            cwd=root_dir, capture_output=True, text=True, timeout=15
        )
        if add_res.returncode != 0:
            return {"success": False, "error": f"Lỗi git add: {(add_res.stderr or add_res.stdout).strip()[:200]}"}

        diff_check = subprocess.run(
            ["git", "diff", "--cached", "--quiet"],
            cwd=root_dir, capture_output=True, text=True, timeout=10
        )
        if diff_check.returncode == 0:
            return {
                "success": True,
                "pushed": False,
                "no_changes": True,
                "seed_questions": seed_info.get("questions", 0),
                "message": "Bản seed trên GitHub đã khớp mới nhất — không có thay đổi mới cần đẩy.",
            }

        commit_res = subprocess.run(
            ["git", "commit", "-m", commit_msg],
            cwd=root_dir, capture_output=True, text=True, timeout=20
        )
        if commit_res.returncode != 0:
            return {"success": False, "error": f"Lỗi git commit: {(commit_res.stderr or commit_res.stdout).strip()[:200]}"}

        push_res = subprocess.run(
            ["git", "push", "origin", "main"],
            cwd=root_dir, capture_output=True, text=True, timeout=30
        )
        if push_res.returncode != 0:
            return {"success": False, "error": f"Đã commit nhưng lỗi git push: {(push_res.stderr or push_res.stdout).strip()[:240]}"}

        sha_res = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=root_dir, capture_output=True, text=True, timeout=10
        )
        commit_sha = (sha_res.stdout or "").strip()
        return {
            "success": True,
            "pushed": True,
            "commit": commit_sha,
            "seed_questions": seed_info.get("questions", 0),
            "message": f"Đã tạo seed sạch & đẩy lên GitHub thành công (commit {commit_sha})! Render Cloud sẽ tự cập nhật sau ~1-2 phút.",
        }

    try:
        async with _GITHUB_PUBLISH_LOCK:
            result = await asyncio.to_thread(_run_git_publish)
        return json_resp(result, 200 if result.get("success") else 500)
    except Exception as e:
        print(f"⚠️ admin_publish_github_api error: {e}")
        return json_resp({"success": False, "error": "Không thể đẩy lên GitHub lúc này. Hãy kiểm tra kết nối mạng / Git."}, 500)


def answers_match_short(user_ans: str, expected_ans: str) -> bool:
    u_raw = str(user_ans or "").strip()
    c_raw = str(expected_ans or "").strip()
    if not u_raw or not c_raw:
        return False
    u_norm = re.sub(r"\s+", " ", u_raw.lower())
    c_norm = re.sub(r"\s+", " ", c_raw.lower())
    if u_norm == c_norm:
        return True
    # Smart numeric comparison supporting Vietnamese comma decimal (e.g. "2,24" == "2.24")
    try:
        u_num = float(u_norm.replace(",", ".").replace(" ", ""))
        c_num = float(c_norm.replace(",", ".").replace(" ", ""))
        return abs(u_num - c_num) <= 1e-6
    except ValueError:
        return False


def _extract_account_id(request, data=None) -> str:
    acc = ""
    if isinstance(data, dict):
        acc = str(data.get("account_id") or "").strip()
    if not acc:
        acc = str(request.query.get("account_id") or "").strip()
    if not acc:
        acc = str(request.headers.get("X-Account-Id") or "").strip()
    return db._sanitize_account_id(acc)


async def submit_exam(request):
    """
    Chấm điểm chính xác toàn bộ đề thi (bao gồm câu chưa làm, câu xáo trộn đáp án,
    trắc nghiệm, đúng/sai, trả lời ngắn và tự luận).
    """
    try:
        data = await safe_get_json(request)
        subject_id = int(data.get("subject_id", 1))
        user_answers = data.get("answers", {})
        question_ids = data.get("question_ids", [])
        custom_correct_map = data.get("correct_map", {})
        essay_ai_scores = data.get("essay_ai_scores", {})
        time_spent = int(data.get("time_spent_seconds", 0))
        exam_type = data.get("exam_type", "mixed")
        draft_key = str(data.get("draft_key") or "").strip()
        acc_id = _extract_account_id(request, data)
        uid = (request.get("user") or {"id": 1}).get("id", 1)

        def _score_and_persist():
            target_ids = [str(qid) for qid in question_ids] if question_ids else list(user_answers.keys())
            if target_ids:
                matching_qs = db.get_questions_by_ids(target_ids)
            else:
                matching_qs = db.get_questions_by_subject(subject_id)
            q_map = {str(q["id"]): q for q in matching_qs}

            correct_count = 0.0
            total_questions = len(target_ids)
            detail_results = []
            idx_map = {
                "0": "A", "1": "B", "2": "C", "3": "D",
                "TRUE": "A", "ĐÚNG": "A", "FALSE": "B", "SAI": "B",
            }

            for q_id_str in target_ids:
                if q_id_str not in q_map:
                    continue
                q = q_map[q_id_str]
                q_type = q.get("q_type", "mcq")
                user_ans = user_answers.get(q_id_str, "")
                expected_correct = custom_correct_map.get(q_id_str, q["correct_option"])

                if user_ans is None or str(user_ans).strip() == "":
                    is_correct = False
                elif q_type in ["mcq", "true_false"]:
                    c_opt = idx_map.get(str(expected_correct).strip().upper(), str(expected_correct).strip().upper())
                    u_ans = idx_map.get(str(user_ans).strip().upper(), str(user_ans).strip().upper())
                    is_correct = (u_ans == c_opt)
                elif q_type == "short_answer":
                    is_correct = answers_match_short(user_ans, expected_correct)
                else:
                    if q_id_str in essay_ai_scores:
                        ai_sc = float(essay_ai_scores[q_id_str])
                        is_correct = ai_sc >= 5.0
                    else:
                        is_correct = len(str(user_ans).strip()) >= 10

                if is_correct:
                    correct_count += 1

                detail_results.append({
                    "question_id": q["id"],
                    "question_text": q["question_text"],
                    "code_snippet": q.get("code_snippet", ""),
                    "image_url": q.get("image_url", ""),
                    "topic_tag": q.get("topic_tag", ""),
                    "q_type": q_type,
                    "difficulty": q.get("difficulty", "medium"),
                    "user_answer": user_ans,
                    "correct_option": expected_correct,
                    "is_correct": is_correct,
                    "explanation": q["explanation"],
                })

            int_correct = int(round(correct_count))
            score = round((correct_count / total_questions * 10), 1) if total_questions > 0 else 0
            res_id = db.save_exam_result(
                subject_id=subject_id,
                total_questions=total_questions,
                correct_answers=int_correct,
                score=score,
                time_spent_seconds=time_spent,
                detail_json=json.dumps(detail_results, ensure_ascii=False),
                exam_type=exam_type,
                user_id=uid,
            )
            draft_cleared = False
            if draft_key:
                draft_cleared = db.delete_study_progress(acc_id, draft_key)
            return {
                "success": True,
                "result_id": res_id,
                "score": score,
                "correct_count": int_correct,
                "total_questions": total_questions,
                "draft_cleared": draft_cleared,
                "details": detail_results,
            }

        result_payload = await asyncio.to_thread(_score_and_persist)
        _hot_cache_invalidate("stats:")
        try:
            snap = await asyncio.to_thread(_build_server_vault_snapshot, uid)
            _notify_realtime_sync_clients(uid, {"type": "vault_updated", "sender_cid": "", **snap})
            _schedule_auto_cloud_bridge_sync(uid)
        except Exception:
            pass
        return json_resp(result_payload)
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


# ==========================================
# Handlers: Lưu & Tiếp Tục Tiến Trình Học (Save & Resume)
# ==========================================
async def list_progress_handler(request):
    try:
        acc = _extract_account_id(request)
        ptype = request.query.get("progress_type")
        sid = request.query.get("subject_id")
        lim = int(request.query.get("limit", "50") or 50)
        only_acc = request.query.get("only_account") == "1"

        def _fetch_progress():
            acc_drafts = db.list_study_progress(account_id=acc, progress_type=ptype, subject_id=sid, limit=lim)
            if only_acc:
                return acc_drafts
            global_drafts = db.list_all_study_progress_global(progress_type=ptype, limit=lim)
            if sid:
                global_drafts = [d for d in global_drafts if str(d.get("subject_id") or "") == str(sid)]
            by_key = {}
            for d in acc_drafts + global_drafts:
                dk = d.get("draft_key")
                if not dk:
                    continue
                prev = by_key.get(dk)
                if not prev or (d.get("updated_at_ms") or 0) >= (prev.get("updated_at_ms") or 0):
                    by_key[dk] = d
            return sorted(by_key.values(), key=lambda x: x.get("updated_at_ms") or 0, reverse=True)[:lim]

        drafts = await asyncio.to_thread(_fetch_progress)
        return json_resp({"success": True, "account_id": acc, "drafts": drafts})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def get_progress_item_handler(request):
    try:
        acc = _extract_account_id(request)
        draft_key = request.match_info.get("draft_key", "").strip()
        if not draft_key:
            return json_resp({"success": False, "error": "draft_key is required"}, 400)

        def _fetch_one():
            d = db.get_study_progress(acc, draft_key)
            if d:
                return d
            for item in db.list_all_study_progress_global(limit=100):
                if item.get("draft_key") == draft_key:
                    return item
            return None

        draft = await asyncio.to_thread(_fetch_one)
        if not draft:
            return json_resp({"success": False, "error": "Draft not found"}, 404)
        return json_resp({"success": True, "draft": draft})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def save_progress_handler(request):
    try:
        data = await safe_get_json(request)
        if not isinstance(data, dict):
            return json_resp({"success": False, "error": "JSON object expected"}, 400)
        acc = _extract_account_id(request, data)
        draft_key = str(data.get("draft_key") or "").strip()
        if not draft_key:
            return json_resp({"success": False, "error": "draft_key is required"}, 400)
        draft = await asyncio.to_thread(
            db.upsert_study_progress,
            account_id=acc,
            draft_key=draft_key,
            progress_type=data.get("progress_type", "exam"),
            subject_id=data.get("subject_id"),
            chapter_tag=data.get("chapter_tag", ""),
            title=data.get("title", ""),
            payload=data.get("payload"),
            payload_json=data.get("payload_json"),
            current_index=data.get("current_index", 0),
            total_items=data.get("total_items", 0),
            answered_count=data.get("answered_count", 0),
        )
        uid = (request.get("user") or {}).get("id", 1)
        sender_cid = (request.headers.get("X-Sync-Client-Id") or (data.get("sender_cid") if isinstance(data, dict) else "") or "").strip()
        _notify_realtime_sync_clients(uid, {"type": "draft_updated", "draft": draft, "sender_cid": sender_cid})
        _schedule_auto_cloud_bridge_sync(uid)
        return json_resp({"success": True, "draft": draft})
    except ValueError as ve:
        return json_resp({"success": False, "error": str(ve)}, 400)
    except json.JSONDecodeError:
        return json_resp({"success": False, "error": "Invalid JSON body"}, 400)
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def delete_progress_handler(request):
    try:
        data = {}
        if request.method == "POST" or request.can_read_body:
            try:
                raw_data = await safe_get_json(request)
                if isinstance(raw_data, dict):
                    data = raw_data
            except Exception:
                data = {}
        acc = _extract_account_id(request, data)
        draft_key = (
            request.match_info.get("draft_key")
            or data.get("draft_key")
            or request.query.get("draft_key")
            or ""
        ).strip()
        if not draft_key:
            return json_resp({"success": False, "error": "draft_key is required"}, 400)
        deleted = await asyncio.to_thread(db.delete_study_progress, acc, draft_key)
        uid = (request.get("user") or {}).get("id", 1)
        sender_cid = (request.headers.get("X-Sync-Client-Id") or (data.get("sender_cid") if isinstance(data, dict) else "") or "").strip()
        _notify_realtime_sync_clients(uid, {"type": "draft_deleted", "draft_key": draft_key, "sender_cid": sender_cid})
        _schedule_auto_cloud_bridge_sync(uid)
        return json_resp({"success": True, "deleted": deleted, "account_id": acc, "draft_key": draft_key})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


# ==========================================
# Handlers: Bài Tập Lớn & Flashcards
# ==========================================

async def get_exam_detail(request):
    try:
        eid = int(request.match_info["id"])
        res = db.get_exam_result(eid)
        if not res:
            return json_resp({"success": False, "error": "Exam result not found"}, status=404)
        if res.get("detail_json"):
            try:
                res["details"] = json.loads(res["detail_json"])
            except Exception:
                res["details"] = []
        return json_resp({"success": True, "exam": res})
    except Exception as e:
        return json_resp({"success": False, "error": str(e)}, status=500)


def _inject_playground_exercise(exercises, sid):
    """Them bai Playground ao (id=9999) vao danh sach bai tap.

    Ho tro 3 mon thuc hanh code:
      - Mon 5  : Lap trinh huong doi tuong (C#)
      - Mon 22 : Ngon ngu lap trinh 1 (Python)
      - Mon 82 : Giai Thuat & CTDL (Python 3 + Benchmark)
    """
    if sid not in (5, 22, 82):
        return exercises

    has_play = any(e.get("id") == 9999 or "[TỰ DO]" in str(e.get("title", "")) for e in exercises)
    if not has_play:
        lang = "csharp" if sid == 5 else "python"
        if sid == 5:
            sample = """using System;
using System.Collections.Generic;
using System.Linq;

// 🚀 PLAYGROUND C# (.NET) - TỰ DO SÁNG TẠO & THỰC THI CODE
public class Program {
    public static void Main(string[] args) {
        Console.WriteLine("=== UniMaster C# Sandbox ===");
        string input = Console.ReadLine();
        string user = string.IsNullOrWhiteSpace(input) ? "Kỹ Sư Phần Mềm C#" : input.Trim();
        Console.WriteLine($"Xin chào, {user}! Môi trường C# .NET đang thực thi hoàn hảo.");
    }
}"""
            exp_out = "=== UniMaster C# Sandbox ===\nXin chào, UniMaster! Môi trường C# .NET đang thực thi hoàn hảo."
            title_txt = "🚀 [TỰ DO] Playground Lập Trình C# & Python (Code Tùy Thích)"
        elif sid == 82:
            sample = """# ⚡ PLAYGROUND GIẢI THUẬT & CTDL (Heap, BFS/DFS, Binary Search, DP)
import sys
import bisect
import heapq
from collections import deque, Counter

def main():
    print("=== UniMaster Algorithms Sandbox ===")
    line = sys.stdin.readline().strip()
    tag = line if line else "Algorithms Pro"
    arr = [42, 7, 19, 88, 3, 25]
    arr.sort()
    idx = bisect.bisect_left(arr, 19)
    print(f"Xin chào, {tag}! Binary Search tìm 19 tại chỉ số {idx} trên {arr}.")

if __name__ == '__main__':
    main()
"""
            exp_out = "=== UniMaster Algorithms Sandbox ===\nXin chào, UniMaster! Binary Search tìm 19 tại chỉ số 2 trên [3, 7, 19, 25, 42, 88]."
            title_txt = "⚡ [TỰ DO] Playground Giải Thuật & Đo Phức Tạp Big-O"
        else:
            sample = """# 🚀 PLAYGROUND PYTHON 3 - TỰ DO SÁNG TẠO & XỬ LÝ DỮ LIỆU
import sys
import math
from collections import Counter

def main():
    print("=== UniMaster Python Sandbox ===")
    line = sys.stdin.readline().strip()
    user = line if line else "Python Developer"
    print(f"Xin chào, {user}! Môi trường Python 3 sẵn sàng thực thi.")

if __name__ == '__main__':
    main()
"""
            exp_out = "=== UniMaster Python Sandbox ===\nXin chào, UniMaster! Môi trường Python 3 sẵn sàng thực thi."
            title_txt = "🚀 [TỰ DO] Playground Lập Trình Python 3 (Code Tùy Thích)"

        play_ex = {
            "id": 9999,
            "subject_id": sid,
            "title": title_txt,
            "difficulty": "easy",
            "language": lang,
            "problem": "Không gian thực hành tự do không giới hạn: Bạn có thể viết bất kỳ thuật toán, bài toán thực tế, cấu trúc dữ liệu hoặc class OOP nào bằng C# (.NET) hoặc Python 3. Bạn có thể tự do nhập STDIN, bấm Chạy Thử, xem kết quả console, hoặc dùng AI để tự động sửa lỗi và nâng cấp code theo chuẩn kiến trúc.",
            "specs": [
                "Tự do chọn ngôn ngữ: C# (.NET) hoặc Python 3 (Native).",
                "Tự do nhập dữ liệu đầu vào (STDIN) bất kỳ trong tab Console.",
                "Sử dụng nút 'AI Sửa Lỗi & Nâng Cấp' để AI chẩn đoán lỗi, giải thích bài học và refactor tối ưu."
            ],
            "starter_code": sample,
            "sample_code": sample,
            "solution_code": sample,
            "test_cases": [
                {"input": "UniMaster", "expected_output": exp_out, "is_hidden": False}
            ]
        }
        return [play_ex] + list(exercises)
    return exercises


async def get_exercises(request):
    try:
        sid = int(request.match_info["id"])
        exercises = db.get_exercises_by_subject(sid)
        exercises = _inject_playground_exercise(exercises, sid)
        return json_resp({"success": True, "exercises": exercises})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def get_exercises_by_query(request):
    """Alias: /api/exercises?subject_id=N (query-param style used by frontend/tests)."""
    try:
        sid = int(request.rel_url.query.get("subject_id", 0))
        exercises = db.get_exercises_by_subject(sid)
        exercises = _inject_playground_exercise(exercises, sid)
        return json_resp({"success": True, "exercises": exercises})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def get_exercise_detail(request):
    """GET /api/exercises/{id} — trả chi tiết 1 bài tập (hỗ trợ cả Playground 9999)."""
    try:
        ex_id = int(request.match_info["id"])
        raw_sid = request.rel_url.query.get("subject_id")
        sid = int(raw_sid) if raw_sid and str(raw_sid).isdigit() else 5
        if ex_id == 9999:
            injected = _inject_playground_exercise([], sid if sid in (5, 22, 82) else 5)
            if injected:
                return json_resp({"success": True, "exercise": injected[0]})
        ex = db.get_exercise_by_id(ex_id)
        if ex:
            return json_resp({"success": True, "exercise": ex})
        return json_resp({"success": False, "error": f"Không tìm thấy bài tập #{ex_id}"}, 404)
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def get_flashcards(request):
    try:
        sid = int(request.match_info["id"])
        cards = db.get_flashcards_by_subject(sid)
        return json_resp({"success": True, "flashcards": cards})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def get_flashcards_by_query(request):
    """Alias: /api/flashcards?subject_id=N (query-param style used by frontend/tests)."""
    try:
        sid = int(request.rel_url.query.get("subject_id", 0))
        cards = db.get_flashcards_by_subject(sid)
        return json_resp({"success": True, "flashcards": cards})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def _build_keys_status_payload() -> dict:
    summary, router_status = await asyncio.gather(
        asyncio.to_thread(ai.get_pool_summary),
        asyncio.to_thread(ai.get_router_public_status),
    )
    return {
        "success": True,
        "secured_on_server": True,
        "has_gemini_key": summary["has_gemini_key"],
        "key_count": summary["total_count"],
        "total_count": summary["total_count"],
        "ready_count": summary["ready_count"],
        "active_count": summary["active_count"],
        "cooldown_count": summary["cooldown_count"],
        "invalid_count": summary["invalid_count"],
        "disabled_count": summary.get("disabled_count", 0),
        "masked_key": summary["masked_key"],
        "keys": summary["keys"],
        "pool": summary["keys"],
        "router": router_status,
        "openai": router_status,
        "gateway_local_hint": ai.get_gateway_local_hint(),
    }


async def api_ai_key_status(request):
    """GET /api/ai/key-status — trả trạng thái pool Gemini (đã che) và 9Router/OpenAI."""
    payload = await _build_keys_status_payload()
    summary_total = payload["total_count"]
    router_info = payload["router"]
    payload.update({
        "gemini_keys": summary_total,
        "openai_configured": bool(router_info.get("has_key")),
        "openai_base": router_info.get("base_url", ""),
    })
    return json_resp(payload)


async def api_ai_keys_handler(request):
    """GET /api/ai/keys — danh sách API Key & 9Router được bảo vệ trên server (chỉ trả bản che masked)."""
    return json_resp(await _build_keys_status_payload())


async def api_ai_keys_add(request):
    """POST /api/ai/keys/add — gắn 1 hoặc nhiều Gemini API Key an toàn, kiểm tra định dạng & deduplicate."""
    auth_err = _require_admin_if_auth(request)
    if auth_err:
        return auth_err
    try:
        data = await safe_get_json(request)
        if not isinstance(data, dict):
            return json_resp({"success": False, "error": "JSON object expected"}, 400)

        auto_test = bool(data.get("auto_test", False))
        if auto_test:
            allowed, retry_after = _check_rate_limit(request, "ai_test", limit=15, window_sec=60)
            if not allowed:
                return json_resp(
                    {"success": False, "error": f"Quá nhiều lượt kiểm tra key. Thử lại sau {retry_after}s.", "retry_after": retry_after},
                    429,
                )

        raw_keys = (
            data.get("keys")
            or data.get("api_keys")
            or data.get("gemini_api_keys")
            or data.get("key")
            or ""
        )
        res = await ai.add_gemini_keys_to_pool(raw_keys, auto_test=auto_test, sync_env=True)
        if not res.get("success"):
            return json_resp(res, 400)
        return json_resp(res)
    except json.JSONDecodeError:
        return json_resp({"success": False, "error": "Invalid JSON body"}, 400)
    except Exception as e:
        return json_resp({"success": False, "error": ai._sanitize_error_text(str(e))}, 500)


async def api_ai_keys_delete(request):
    """POST /api/ai/keys/delete hoặc DELETE /api/ai/keys/{index} — xóa Gemini API Key khỏi pool & .env."""
    auth_err = _require_admin_if_auth(request)
    if auth_err:
        return auth_err
    try:
        data = {}
        if request.method != "DELETE" and request.can_read_body:
            try:
                raw_data = await safe_get_json(request)
                if isinstance(raw_data, dict):
                    data = raw_data
            except Exception:
                data = {}

        idx_param = request.match_info.get("index")
        raw_idx = idx_param if idx_param is not None else data.get("index")
        index_val = int(raw_idx) if raw_idx is not None and str(raw_idx).strip().lstrip("-").isdigit() else None
        key_id = data.get("id") or data.get("key_id")
        if key_id is not None:
            try:
                key_id = int(key_id)
            except (TypeError, ValueError):
                key_id = None
        masked_key = str(data.get("masked_key") or "").strip() or None
        zero_idx = data.get("zero_index")
        if zero_idx is not None:
            try:
                zero_idx = int(zero_idx)
            except (TypeError, ValueError):
                zero_idx = None

        res = await asyncio.to_thread(
            ai.delete_gemini_key_from_pool,
            index=index_val,
            key_id=key_id,
            masked_key=masked_key,
            zero_index=zero_idx,
            sync_env=True,
        )
        if not res.get("deleted"):
            return json_resp(res, 404)
        return json_resp(res)
    except Exception as e:
        return json_resp({"success": False, "error": ai._sanitize_error_text(str(e))}, 500)


async def api_ai_keys_toggle(request):
    """POST /api/ai/keys/toggle — tạm tắt hoặc bật lại 1 Gemini key trong pool."""
    auth_err = _require_admin_if_auth(request)
    if auth_err:
        return auth_err
    try:
        data = await safe_get_json(request)
        if not isinstance(data, dict):
            return json_resp({"success": False, "error": "JSON object expected"}, 400)
        raw_idx = data.get("index")
        index_val = int(raw_idx) if raw_idx is not None and str(raw_idx).strip().lstrip("-").isdigit() else None
        key_id = data.get("id") or data.get("key_id")
        if key_id is not None:
            try:
                key_id = int(key_id)
            except (TypeError, ValueError):
                key_id = None
        masked_key = str(data.get("masked_key") or "").strip() or None
        enabled = data.get("enabled") if "enabled" in data else None
        if enabled is not None:
            enabled = bool(enabled)

        res = await asyncio.to_thread(
            ai.toggle_gemini_key_in_pool,
            index=index_val,
            key_id=key_id,
            masked_key=masked_key,
            enabled=enabled,
        )
        if not res.get("success"):
            return json_resp(res, 404)
        return json_resp(res)
    except Exception as e:
        return json_resp({"success": False, "error": ai._sanitize_error_text(str(e))}, 500)


async def api_ai_9router_config(request):
    """POST /api/ai/9router — lưu cấu hình 9Router / FOSTA / OpenAI-compatible với kiểm tra SSRF & bảo toàn mask."""
    auth_err = _require_admin_if_auth(request)
    if auth_err:
        return auth_err
    try:
        data = await safe_get_json(request)
        if not isinstance(data, dict):
            return json_resp({"success": False, "error": "JSON object expected"}, 400)

        base_url = data.get("base_url") if "base_url" in data else data.get("router_base_url")
        if base_url is None and "openai_base_url" in data:
            base_url = data.get("openai_base_url")

        if "api_key" in data:
            api_key = data.get("api_key")
        elif "key" in data:
            api_key = data.get("key")
        elif "router_api_key" in data:
            api_key = data.get("router_api_key")
        elif "openai_api_key" in data:
            api_key = data.get("openai_api_key")
        else:
            api_key = None

        model = data.get("model") if "model" in data else data.get("router_model")
        if model is None and "openai_model" in data:
            model = data.get("openai_model")

        priority = data.get("priority") if "priority" in data else data.get("ai_provider_priority")
        clear_key = bool(data.get("clear_key") or data.get("clear_openai_key"))

        ok, router_pub, msg = await asyncio.to_thread(
            ai.save_router_config,
            base_url=base_url,
            api_key=api_key,
            model=model,
            priority=priority,
            clear_key=clear_key,
        )
        if not ok:
            return json_resp({"success": False, "error": msg, "router": router_pub, "openai": router_pub}, 400)
        return json_resp({"success": True, "router": router_pub, "openai": router_pub, "message": msg})
    except json.JSONDecodeError:
        return json_resp({"success": False, "error": "Invalid JSON body"}, 400)
    except Exception as e:
        return json_resp({"success": False, "error": ai._sanitize_error_text(str(e))}, 500)


async def api_network_qr_info(request):
    """GET /api/network/qr-info — trả URL LAN và tunnel để hiển thị QR."""
    import ai_service as ai
    info = await get_network_info(request)
    return info


async def api_battle_leaderboard(request):
    """GET /api/battle/leaderboard — bảng xếp hạng đấu trường từ lịch sử thi & người dùng."""
    try:
        conn = db.get_connection()
        rows = conn.execute(
            """
            SELECT u.username, u.full_name, u.avatar_emoji,
                   COUNT(e.id) AS exams_count,
                   ROUND(AVG(e.score), 2) AS avg_score,
                   SUM(e.correct_count) AS total_correct
            FROM users u
            LEFT JOIN exam_history e ON e.user_id = u.id
            GROUP BY u.id
            ORDER BY total_correct DESC, avg_score DESC
            LIMIT 20
            """
        ).fetchall()
        conn.close()
        leaderboard = [
            {
                "rank": idx + 1,
                "username": r["username"],
                "name": r["full_name"] or r["username"],
                "avatar": r["avatar_emoji"] or "🎓",
                "exams_count": int(r["exams_count"] or 0),
                "avg_score": float(r["avg_score"] or 0.0),
                "score": int(r["total_correct"] or 0) * 100,
            }
            for idx, r in enumerate(rows)
        ]
        return json_resp({"success": True, "leaderboard": leaderboard})
    except Exception:
        return json_resp({"success": True, "leaderboard": []})


async def api_stem_reference(request):
    """GET /api/stem/reference — bảng giá trị tham chiếu Y khoa & STEM chuẩn."""
    items = [
        {"category": "Hóa sinh máu", "name": "Glucose máu lúc đói", "normal_range": "3.9 – 5.6 mmol/L (70 – 100 mg/dL)", "clinical_note": "≥ 7.0 mmol/L (126 mg/dL) gợi ý Đái tháo đường"},
        {"category": "Hóa sinh máu", "name": "HbA1c", "normal_range": "4.0 – 5.6 %", "clinical_note": "≥ 6.5% chẩn đoán Đái tháo đường; 5.7 – 6.4% tiền ĐTĐ"},
        {"category": "Chức năng thận", "name": "Creatinin huyết thanh", "normal_range": "Nam: 62 – 115 µmol/L | Nữ: 53 – 97 µmol/L", "clinical_note": "Tăng trong suy thận cấp/mạn; dùng tính eGFR / CrCl"},
        {"category": "Chức năng thận", "name": "Ure huyết (BUN)", "normal_range": "2.5 – 7.5 mmol/L", "clinical_note": "Tăng trước thận (mất nước, XHTH), tại thận, sau thận"},
        {"category": "Chức năng thận", "name": "Acid Uric máu", "normal_range": "Nam: 210 – 420 µmol/L | Nữ: 150 – 350 µmol/L", "clinical_note": "Tăng trong bệnh Gout, suy thận, hội chứng ly giải u"},
        {"category": "Gan mật", "name": "AST (GOT) & ALT (GPT)", "normal_range": "< 35 – 40 U/L (ở 37°C)", "clinical_note": "Tăng cao trong hoại tử tế bào gan cấp; De Ritis (AST/ALT) > 2 gợi ý viêm gan rượu"},
        {"category": "Gan mật", "name": "Bilirubin toàn phần", "normal_range": "3.4 – 17.1 µmol/L (0.2 – 1.0 mg/dL)", "clinical_note": "> 34 µmol/L (2 mg/dL) biểu hiện vàng da trên lâm sàng"},
        {"category": "Mỡ máu (Lipid)", "name": "Cholesterol toàn phần", "normal_range": "< 5.2 mmol/L (< 200 mg/dL)", "clinical_note": "Công thức Friedewald: LDL-C = TC - HDL-C - (TG / 2.2) mmol/L (khi TG < 4.5 mmol/L)"},
        {"category": "Lập trình C# OOP", "name": "4 Tính chất OOP", "normal_range": "Đóng gói, Kế thừa, Đa hình, Trừu tượng", "clinical_note": "virtual/override dùng cho đa hình động (Runtime Polymorphism)"},
        {"category": "Lập trình Python", "name": "Độ phức tạp cấu trúc dữ liệu", "normal_range": "dict/set lookup: O(1) | list sort: O(n log n)", "clinical_note": "Sử dụng list comprehension và generator để tối ưu bộ nhớ"},
        {"category": "Toán Rời Rạc", "name": "Định lý Euler & Đồ thị phẳng", "normal_range": "Chu trình Euler ⇔ mọi đỉnh bậc chẵn | V - E + R = 2", "clinical_note": "Cây N đỉnh có N - 1 cạnh; Cayley: n^(n-2) cây khung trên K_n"},
        {"category": "Giải Thuật & CTDL", "name": "Master Theorem & Đường đi ngắn nhất", "normal_range": "T(n)=aT(n/b)+f(n) vs n^(log_b a) | Build-Heap: O(n)", "clinical_note": "Dijkstra (w >= 0): O((V+E)log V) | Bellman-Ford (cạnh âm): O(V*E) | AVL: O(log n)"},
        {"category": "Giải Tích & ĐSTT", "name": "Cực trị, Tích phân & Trị riêng", "normal_range": "det(A - λI) = 0 | dim(ker f) + dim(Im f) = dim(V)", "clinical_note": "Tích phân suy rộng ∫(1..∞) dx/x^p hội tụ ⇔ p > 1 | Đổi cực Jacobi: r dr dφ"},
        {"category": "Vật Lý & Hóa Học", "name": "Nhiệt động học & Huyết động Poiseuille", "normal_range": "ΔG = ΔH - TΔS | Q = π·ΔP·r^4 / (8ηL)", "clinical_note": "pH đệm Henderson-Hasselbalch = pKa + log([A-]/[HA]) | Carnot: η = 1 - T_lạnh/T_nóng"}
    ]
    return json_resp({"success": True, "references": items, "items": items})


async def api_omnisearch_handler(request):
    """GET /api/omnisearch?q=... — tìm kiếm tức thì toàn hệ thống trên câu hỏi, thẻ nhớ & bài code."""
    q = (request.rel_url.query.get("q") or "").strip()
    limit = max(3, min(20, int(request.rel_url.query.get("limit") or 10)))
    if len(q) < 2:
        return json_resp({"success": True, "query": q, "questions": [], "flashcards": [], "exercises": []})

    def _query_db():
        conn = db.get_connection()
        like_pat = f"%{q}%"
        q_rows = conn.execute(
            """
            SELECT q.id, q.subject_id, q.question_text, q.option_a, q.option_b, q.option_c, q.option_d,
                   q.correct_option, q.explanation, q.topic_tag, q.difficulty,
                   s.name AS subject_name, s.icon AS subject_icon
            FROM questions q
            JOIN subjects s ON s.id = q.subject_id
            WHERE q.question_text LIKE ? OR q.topic_tag LIKE ? OR q.explanation LIKE ?
               OR q.option_a LIKE ? OR q.option_b LIKE ? OR q.option_c LIKE ? OR q.option_d LIKE ?
            ORDER BY CASE WHEN q.topic_tag LIKE ? THEN 0 WHEN q.question_text LIKE ? THEN 1 ELSE 2 END, q.id DESC
            LIMIT ?
            """,
            (like_pat, like_pat, like_pat, like_pat, like_pat, like_pat, like_pat, like_pat, like_pat, limit),
        ).fetchall()
        fc_rows = conn.execute(
            """
            SELECT f.id, f.subject_id, f.front, f.back,
                   s.name AS subject_name, s.icon AS subject_icon
            FROM flashcards f
            JOIN subjects s ON s.id = f.subject_id
            WHERE f.front LIKE ? OR f.back LIKE ?
            LIMIT 6
            """,
            (like_pat, like_pat),
        ).fetchall()
        ex_rows = conn.execute(
            """
            SELECT e.id, e.subject_id, e.title, e.difficulty,
                   s.name AS subject_name, s.icon AS subject_icon
            FROM exercises e
            JOIN subjects s ON s.id = e.subject_id
            WHERE e.title LIKE ? OR e.problem LIKE ?
            LIMIT 5
            """,
            (like_pat, like_pat),
        ).fetchall()
        conn.close()
        return [dict(r) for r in q_rows], [dict(r) for r in fc_rows], [dict(r) for r in ex_rows]

    try:
        questions, flashcards, exercises = await asyncio.to_thread(_query_db)
        return json_resp({
            "success": True,
            "query": q,
            "questions": questions,
            "flashcards": flashcards,
            "exercises": exercises,
        })
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


def _quine_mccluskey_minimize(num_vars: int, minterms: list, vars_names: list):
    """Exact Quine-McCluskey + minimal prime implicant cover for 2..4 variables."""
    total_rows = 1 << num_vars
    mset = sorted({m for m in minterms if 0 <= m < total_rows})
    if not mset:
        return "0", []
    if len(mset) == total_rows:
        return "1", [{"mask": "-" * num_vars, "term": "1", "covered": mset}]

    groups = {}
    for m in mset:
        bits = format(m, f"0{num_vars}b")
        groups.setdefault(bits.count("1"), {})[bits] = frozenset([m])

    prime_implicants = {}
    while groups:
        next_groups = {}
        used = set()
        keys = sorted(groups.keys())
        for idx, k in enumerate(keys):
            for pat1, cov1 in groups[k].items():
                if idx + 1 < len(keys) and keys[idx + 1] == k + 1:
                    for pat2, cov2 in groups[k + 1].items():
                        diffs = [i for i in range(num_vars) if pat1[i] != pat2[i]]
                        if len(diffs) == 1 and pat1[diffs[0]] != "-" and pat2[diffs[0]] != "-":
                            d = diffs[0]
                            merged = pat1[:d] + "-" + pat1[d + 1 :]
                            ones = merged.count("1")
                            prev_cov = next_groups.setdefault(ones, {}).get(merged, frozenset())
                            next_groups[ones][merged] = prev_cov | cov1 | cov2
                            used.add(pat1)
                            used.add(pat2)
                if pat1 not in used:
                    prime_implicants[pat1] = prime_implicants.get(pat1, frozenset()) | cov1
        groups = next_groups

    pi_list = sorted(prime_implicants.items(), key=lambda kv: (len(kv[0].replace("-", "")), kv[0]))

    def _pat_to_term(pat: str) -> str:
        parts = []
        for ch, v in zip(pat, vars_names):
            if ch == "1":
                parts.append(v)
            elif ch == "0":
                parts.append(f"{v}'")
        return "".join(parts) if parts else "1"

    from itertools import combinations

    chosen = pi_list
    target = frozenset(mset)
    for r in range(1, len(pi_list) + 1):
        best_combo = None
        best_lits = 10**9
        for combo in combinations(pi_list, r):
            union_cov = frozenset().union(*(c[1] for c in combo))
            if union_cov == target:
                lits = sum(len(c[0].replace("-", "")) for c in combo)
                if lits < best_lits:
                    best_lits = lits
                    best_combo = combo
        if best_combo is not None:
            chosen = list(best_combo)
            break

    implicant_objs = [
        {"mask": pat, "term": _pat_to_term(pat), "covered": sorted(cov)}
        for pat, cov in chosen
    ]
    expr = " + ".join(item["term"] for item in implicant_objs)
    return expr, implicant_objs


def _eval_bool_expression_safe(expr: str, env: dict) -> bool:
    """Safe recursive-descent Boolean evaluator supporting ->, <->, |, ^, &, !, ', 0, 1."""
    s = expr
    replacements = [
        ("<->", " ↔ "), ("<=>", " ↔ "), ("≡", " ↔ "),
        ("->", " → "), ("=>", " → "),
        ("&&", " & "), ("∧", " & "), ("*", " & "),
        ("||", " | "), ("∨", " | "), ("+", " | "),
        ("⊕", " ^ "),
        ("¬", " ! "), ("~", " ! "),
    ]
    for old, new in replacements:
        s = s.replace(old, new)
    s = re.sub(r"\bNOT\b", " ! ", s, flags=re.I)
    s = re.sub(r"\bAND\b", " & ", s, flags=re.I)
    s = re.sub(r"\bXOR\b", " ^ ", s, flags=re.I)
    s = re.sub(r"\bOR\b", " | ", s, flags=re.I)
    s = re.sub(r"\bTRUE\b", " 1 ", s, flags=re.I)
    s = re.sub(r"\bFALSE\b", " 0 ", s, flags=re.I)

    raw_tokens = re.findall(r"[A-Za-z]|0|1|[()!&|^→↔']", s)
    tokens = []
    for tok in raw_tokens:
        if tokens:
            prev = tokens[-1]
            prev_is_val = prev in ("0", "1", ")", "'") or prev.isalpha()
            cur_is_start = tok in ("0", "1", "(", "!") or tok.isalpha()
            if prev_is_val and cur_is_start and tok != "'":
                tokens.append("&")
        tokens.append(tok)

    pos = [0]

    def peek():
        return tokens[pos[0]] if pos[0] < len(tokens) else None

    def consume():
        t = peek()
        pos[0] += 1
        return t

    def parse_iff():
        val = parse_imp()
        while peek() == "↔":
            consume()
            rhs = parse_imp()
            val = (val == rhs)
        return val

    def parse_imp():
        val = parse_or()
        if peek() == "→":
            consume()
            rhs = parse_imp()
            val = (not val) or rhs
        return val

    def parse_or():
        val = parse_xor()
        while peek() == "|":
            consume()
            rhs = parse_xor()
            val = val or rhs
        return val

    def parse_xor():
        val = parse_and()
        while peek() == "^":
            consume()
            rhs = parse_and()
            val = (val != rhs)
        return val

    def parse_and():
        val = parse_unary()
        while peek() == "&":
            consume()
            rhs = parse_unary()
            val = val and rhs
        return val

    def parse_unary():
        if peek() == "!":
            consume()
            val = not parse_unary()
        else:
            val = parse_atom()
        while peek() == "'":
            consume()
            val = not val
        return val

    def parse_atom():
        t = peek()
        if t == "(":
            consume()
            val = parse_iff()
            if peek() == ")":
                consume()
            return val
        if t in ("0", "1"):
            consume()
            return t == "1"
        if t and t.isalpha():
            consume()
            return bool(env.get(t.upper(), False))
        raise ValueError(f"Cú pháp biểu thức không hợp lệ tại '{t}'")

    res = parse_iff()
    if pos[0] != len(tokens):
        raise ValueError(f"Dư ký tự '{tokens[pos[0]]}' trong biểu thức")
    return bool(res)


async def api_math_logic_kmap_handler(request):
    """POST /api/math/logic-kmap — Bảng chân trị, DNF/CNF & Tối thiểu hóa Bìa Karnaugh 2-4 biến."""
    try:
        body = await request.json()
    except Exception:
        body = {}

    expr = str(body.get("expression") or "").strip()
    custom_minterms = body.get("minterms")
    req_vars = body.get("variables")

    try:
        if isinstance(custom_minterms, list):
            vars_list = [str(v).upper() for v in (req_vars or ["A", "B", "C", "D"])][:4]
            if len(vars_list) < 2:
                vars_list = ["A", "B"]
            n = len(vars_list)
            mset = {int(x) for x in custom_minterms if isinstance(x, (int, float)) or str(x).isdigit()}
            table = []
            for idx in range(1 << n):
                bits = [(idx >> (n - 1 - b)) & 1 for b in range(n)]
                table.append({"index": idx, "bits": bits, "result": 1 if idx in mset else 0})
        else:
            if not expr:
                expr = "A'B + BC + AB'C'"
            cleaned_words = re.sub(r"\b(AND|OR|NOT|XOR|TRUE|FALSE)\b", " ", expr, flags=re.I)
            found_vars = sorted({ch.upper() for ch in re.findall(r"[A-Za-z]", cleaned_words)})
            if not found_vars:
                found_vars = ["A", "B"]
            if len(found_vars) == 1:
                found_vars = [found_vars[0], "B" if found_vars[0] != "B" else "A"]
            if len(found_vars) > 4:
                return json_resp({"success": False, "error": "Bìa Karnaugh hỗ trợ tối đa 4 biến độc lập (VD: A, B, C, D hoặc P, Q, R, S)."}, 400)
            vars_list = found_vars
            n = len(vars_list)
            table = []
            for idx in range(1 << n):
                bits = [(idx >> (n - 1 - b)) & 1 for b in range(n)]
                env = {vars_list[b]: bool(bits[b]) for b in range(n)}
                val = 1 if _eval_bool_expression_safe(expr, env) else 0
                table.append({"index": idx, "bits": bits, "result": val})

        minterms = [r["index"] for r in table if r["result"] == 1]
        maxterms = [r["index"] for r in table if r["result"] == 0]

        if len(minterms) == (1 << n):
            classification = "tautology"
            class_label = "Hằng đúng (Tautology — Luôn đúng với mọi phép gán)"
        elif len(minterms) == 0:
            classification = "contradiction"
            class_label = "Hằng sai / Mâu thuẫn (Contradiction)"
        else:
            classification = "contingency"
            class_label = "Tiếp ngẫu (Contingency — Phụ thuộc giá trị biến)"

        dnf_terms = [
            "".join(vars_list[i] if r["bits"][i] == 1 else f"{vars_list[i]}'" for i in range(n))
            for r in table if r["result"] == 1
        ]
        cnf_terms = [
            "(" + "+".join(vars_list[i] if r["bits"][i] == 0 else f"{vars_list[i]}'" for i in range(n)) + ")"
            for r in table if r["result"] == 0
        ]
        canonical_dnf = " + ".join(dnf_terms) if dnf_terms else "0"
        canonical_cnf = "".join(cnf_terms) if cnf_terms else "1"
        minimal_sop, implicants = _quine_mccluskey_minimize(n, minterms, vars_list)

        return json_resp({
            "success": True,
            "variables": vars_list,
            "truth_table": table,
            "classification": classification,
            "classification_label": class_label,
            "minterms": minterms,
            "maxterms": maxterms,
            "canonical_dnf": canonical_dnf,
            "canonical_cnf": canonical_cnf,
            "minimal_sop": minimal_sop,
            "prime_implicants": implicants,
        })
    except Exception as e:
        return json_resp({"success": False, "error": str(e)}, 400)


async def api_clinical_abg_handler(request):
    """POST /api/clinical/abg-analyzer — Giải mã Khí máu động mạch ABG, Winter, Anion Gap & Delta Ratio."""
    try:
        b = await request.json()
    except Exception:
        b = {}

    try:
        ph = float(b.get("ph", 7.22))
        paco2 = float(b.get("paco2", 24.0))
        hco3 = float(b.get("hco3", 10.0))
        na = float(b.get("na", 138.0))
        cl = float(b.get("cl", 100.0))
        alb = float(b.get("albumin", 4.0))
        lactate = float(b.get("lactate", 1.8))
        is_chronic = bool(b.get("chronic", False))

        ag = round(na - (cl + hco3), 2)
        ag_corr = round(ag + 2.5 * (4.0 - alb), 2)

        if ph < 7.35:
            ph_state = "Nhiễm toan máu (Acidemia, pH < 7.35)"
        elif ph > 7.45:
            ph_state = "Nhiễm kiềm máu (Alkalemia, pH > 7.45)"
        else:
            ph_state = "pH máu trong giới hạn tham chiếu (7.35 – 7.45)"

        comp_detail = ""
        if (ph < 7.40 and paco2 > 45) or (ph <= 7.40 and paco2 > 45 and hco3 >= 22):
            mode_lbl = "Mạn tính" if is_chronic else "Cấp tính"
            primary = f"Toan hô hấp nguyên phát ({mode_lbl} — Respiratory Acidosis)"
            delta_co2 = paco2 - 40.0
            exp_hco3 = round(24.0 + (0.35 if is_chronic else 0.10) * delta_co2, 1)
            tol = 3.0 if is_chronic else 2.0
            if hco3 > exp_hco3 + tol:
                comp_detail = f"Với ΔPaCO₂ = +{delta_co2:.1f} mmHg ({mode_lbl.lower()}), HCO₃⁻ bù thận dự kiến ≈ {exp_hco3} ± {tol:.0f} mmol/L, thực tế {hco3} mmol/L cao hơn → KÈM KIỀM CHUYỂN HÓA PHỐI HỢP."
            elif hco3 < exp_hco3 - tol:
                comp_detail = f"Với ΔPaCO₂ = +{delta_co2:.1f} mmHg ({mode_lbl.lower()}), HCO₃⁻ bù thận dự kiến ≈ {exp_hco3} ± {tol:.0f} mmol/L, thực tế {hco3} mmol/L thấp hơn → KÈM TOAN CHUYỂN HÓA PHỐI HỢP (hoặc đợt cấp trên nền mạn chưa bù đủ)."
            else:
                comp_detail = f"Bù chuyển hóa thận phù hợp: với ΔPaCO₂ = +{delta_co2:.1f} mmHg ({mode_lbl.lower()}), HCO₃⁻ dự kiến ≈ {exp_hco3} mmol/L (thực tế {hco3} mmol/L)."
        elif (ph < 7.40 and hco3 < 22) or (hco3 < 20 and paco2 <= 45):
            primary = "Toan chuyển hóa nguyên phát (Metabolic Acidosis)"
            exp_paco2 = round(1.5 * hco3 + 8.0, 1)
            low_p, high_p = round(exp_paco2 - 2.0, 1), round(exp_paco2 + 2.0, 1)
            if paco2 > high_p:
                comp_detail = f"Công thức Winter dự đoán PaCO₂ = {low_p}–{high_p} mmHg, thực tế {paco2} mmHg cao hơn → KÈM TOAN HÔ HẤP PHỐI HỢP (giảm thông khí/mệt cơ hô hấp)!"
            elif paco2 < low_p:
                comp_detail = f"Công thức Winter dự đoán PaCO₂ = {low_p}–{high_p} mmHg, thực tế {paco2} mmHg thấp hơn → KÈM KIỀM HÔ HẤP PHỐI HỢP (VD: ngộ độc Salicylate, nhiễm trùng huyết)!"
            else:
                comp_detail = f"Bù hô hấp phù hợp theo công thức Winter (PaCO₂ dự đoán {low_p}–{high_p} mmHg, thực tế {paco2} mmHg)."
        elif (ph > 7.40 and hco3 > 26) or (ph >= 7.40 and hco3 > 28 and paco2 >= 35):
            primary = "Kiềm chuyển hóa nguyên phát (Metabolic Alkalosis)"
            exp_paco2 = round(0.7 * (hco3 - 24.0) + 40.0, 1)
            low_p, high_p = round(exp_paco2 - 5.0, 1), round(exp_paco2 + 5.0, 1)
            if paco2 > high_p:
                comp_detail = f"PaCO₂ dự đoán bù = {low_p}–{high_p} mmHg, thực tế {paco2} mmHg → KÈM TOAN HÔ HẤP PHỐI HỢP."
            elif paco2 < low_p:
                comp_detail = f"PaCO₂ dự đoán bù = {low_p}–{high_p} mmHg, thực tế {paco2} mmHg → KÈM KIỀM HÔ HẤP PHỐI HỢP."
            else:
                comp_detail = f"Bù giảm thông khí phế nang phù hợp (PaCO₂ dự đoán {low_p}–{high_p} mmHg)."
        elif paco2 < 35:
            mode_lbl = "Mạn tính" if is_chronic else "Cấp tính"
            primary = f"Kiềm hô hấp nguyên phát ({mode_lbl} — Respiratory Alkalosis)"
            delta_co2 = 40.0 - paco2
            exp_hco3 = round(24.0 - (0.50 if is_chronic else 0.20) * delta_co2, 1)
            comp_detail = f"Với ΔPaCO₂ = -{delta_co2:.1f} mmHg ({mode_lbl.lower()}), HCO₃⁻ bù thận dự kiến ≈ {exp_hco3} mmol/L (thực tế {hco3} mmol/L)."
        else:
            primary = "Cân bằng Kiềm - Toan bình thường (hoặc rối loạn hỗn hợp bù trừ kín đáo)"
            comp_detail = "PaCO₂ (35–45 mmHg) và HCO₃⁻ (22–26 mmol/L) nằm trong khoảng sinh lý, vẫn cần kiểm tra Anion Gap để không bỏ sót toan tăng AG ẩn!"

        delta_ratio = None
        delta_verdict = "Anion Gap hiệu chỉnh ≤ 12 mEq/L (Không tăng Anion Gap)"
        if ag_corr > 12.0:
            denom = 24.0 - hco3
            if denom > 0.5:
                delta_ratio = round((ag_corr - 12.0) / denom, 2)
                if delta_ratio < 1.0:
                    delta_verdict = f"Tỷ số ΔAG/ΔHCO₃⁻ = {delta_ratio} (< 1.0) → Toan chuyển hóa TĂNG AG phối hợp Toan chuyển hóa AG BÌNH THƯỜNG (tăng Cl⁻ máu, VD: tiêu chảy kèm sốc/DKA giai đoạn hồi sức NaCl 0.9%)."
                elif delta_ratio <= 2.0:
                    delta_verdict = f"Tỷ số ΔAG/ΔHCO₃⁻ = {delta_ratio} (1.0 – 2.0) → Toan chuyển hóa TĂNG ANION GAP đơn thuần điển hình (DKA, Toan Lactate, Suy thận cấp, Ngộ độc)."
                else:
                    delta_verdict = f"Tỷ số ΔAG/ΔHCO₃⁻ = {delta_ratio} (> 2.0) → Toan chuyển hóa TĂNG AG kèm KIỀM CHUYỂN HÓA ẨN (VD: DKA có nôn ói nhiều hoặc dùng lợi tiểu) hoặc bù thận của Toan hô hấp mạn!"
            else:
                delta_verdict = f"AG hiệu chỉnh tăng ({ag_corr} mEq/L) nhưng HCO₃⁻ không giảm ({hco3} mmol/L) → RỐI LOẠN KÉP: Toan chuyển hóa tăng AG + Kiềm chuyển hóa đồng thời triệt tiêu pH!"

        causes = []
        if ag_corr > 12:
            if lactate >= 2.5:
                causes.append(f"Toan Lactic (Lactate = {lactate} mmol/L tăng cao: thiếu oxy mô, sốc nhiễm trùng, suy tuần hoàn)")
            causes.append("Nhiễm toan Ceton đái tháo đường / rượu / nhịn đói (Ketoacidosis: β-hydroxybutyrate & acetoacetate)")
            causes.append("Hội chứng Urê huyết cao / Suy thận nặng giảm thải H⁺ & acid hữu cơ; hoặc Ngộ độc Methanol, Ethylene glycol, Salicylate (GOLDMARK)")
        elif hco3 < 22 and ph <= 7.40:
            causes.append("Toan chuyển hóa tăng Clo máu (Normal AG): Tiêu chảy cấp mất HCO₃⁻, Dò tụy/mật, hoặc Toan hóa ống thận (RTA type 1, 2, 4)")
        elif hco3 > 26 and ph >= 7.40:
            causes.append("Kiềm chuyển hóa: Nôn ói dịch vị HCl (hẹp môn vị), hút dịch dạ dày, dùng lợi tiểu quai/Thiazide hoặc cường Aldosterone")
        elif paco2 > 45:
            causes.append("Giảm thông khí phế nang: Đợt cấp COPD, hen phế quản nguy kịch, ức chế trung tâm hô hấp (Opioid/an thần), nhược cơ")
        elif paco2 < 35:
            causes.append("Tăng thông khí phế nang: Thuyên tắc phổi, thiếu oxy mô sớm, sốt cao, kích thích trung tâm hô hấp, lo âu")
        else:
            causes.append("Các chỉ số khí máu và khoảng trống Anion nằm trong giới hạn sinh lý bình thường.")

        return json_resp({
            "success": True,
            "ph_state": ph_state,
            "primary": primary,
            "compensation": comp_detail,
            "ag": ag,
            "ag_corrected": ag_corr,
            "delta_ratio": delta_ratio,
            "delta_verdict": delta_verdict,
            "causes": causes,
        })
    except Exception as e:
        return json_resp({"success": False, "error": str(e)}, 400)


async def api_exam_ctump_parts(request):
    """GET /api/exam/ctump-parts — trả danh sách phần thi CTUMP từ DB."""
    try:
        subjects = db.get_all_subjects()
        keywords = ("ctump", "hóa sinh", "hoa sinh", "biochem")
        ctump = [
            s for s in subjects
            if any(kw in str(s.get("name", "")).lower() for kw in keywords)
        ]
        return json_resp({"success": True, "parts": ctump, "total": len(ctump)})
    except Exception as e:
        return json_resp({"success": True, "parts": [], "total": 0, "note": str(e)})


async def create_flashcard(request):
    try:
        sid = int(request.match_info["id"])
        data = await safe_get_json(request)
        cid = db.add_flashcard(
            subject_id=sid,
            front=data["front"],
            back=data["back"],
            hint=data.get("hint", "")
        )
        return json_resp({"success": True, "id": cid})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def review_flashcard(request):
    try:
        cid = int(request.match_info["id"])
        data = await safe_get_json(request)
        rating = int(data.get("rating", 2))
        res = db.update_flashcard_review(cid, rating)
        return json_resp({"success": True, "result": res})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


# ==========================================
# Handlers: Universal Document Upload (.pdf, .pptx, .docx, .xlsx, images)
# ==========================================
def _sanitize_upload_filename(raw_name: str) -> str:
    base = os.path.basename(str(raw_name or "document.txt").replace("\\", "/"))
    base = re.sub(r"[\x00-\x1f\x7f]+", "", base).strip()
    if not base or base in (".", ".."):
        base = "document.txt"
    return base[:160]


def _validate_upload_ext(filename: str) -> bool:
    ext = os.path.splitext(filename.lower())[1]
    return bool(ext and ext in ALLOWED_UPLOAD_EXTS)


async def upload_document_handler(request):
    """
    Nhận 1 hoặc nhiều file tài liệu (.pdf, .pptx, .ppt, .docx, .doc, .xlsx, .csv, ảnh đề cương...)
    và trích xuất văn bản sạch (tự động OCR qua Gemini Vision nếu là ảnh hoặc PDF scan).
    """
    try:
        parsed_files = []
        combined_blocks = []
        all_extracted_images = []
        all_direct_questions = []
        max_files = 15

        if request.content_type and request.content_type.startswith("multipart/"):
            reader = await request.multipart()
            while True:
                part = await reader.next()
                if part is None:
                    break
                if len(parsed_files) >= max_files:
                    break
                raw_filename = part.filename
                if not raw_filename:
                    continue
                filename = _sanitize_upload_filename(raw_filename)
                if not _validate_upload_ext(filename):
                    _SECURITY_TELEMETRY["upload_blocked"] += 1
                    return json_resp({"success": False, "error": f"Định dạng tệp '{filename}' không nằm trong danh sách an toàn."}, 400)
                raw_bytes = await part.read(decode=False)
                if not raw_bytes:
                    continue
                info = await doc_parser.parse_uploaded_file(filename, raw_bytes, ai_module=ai)
                parsed_files.append({
                    "filename": info["filename"],
                    "summary_badge": info["summary_badge"],
                    "char_count": info["char_count"],
                    "used_vision_ocr": info["used_vision_ocr"],
                    "image_count": len(info.get("extracted_images", [])),
                    "direct_question_count": len(info.get("direct_questions", []))
                })
                all_extracted_images.extend(info.get("extracted_images", []))
                all_direct_questions.extend(info.get("direct_questions", []))
                if info["content"]:
                    combined_blocks.append(f"=== Tài liệu: {info['filename']} ({info['summary_badge']}) ===\n{info['content']}")
        else:
            data = await safe_get_json(request)
            for fitem in (data.get("files") or [])[:max_files]:
                fname = _sanitize_upload_filename(fitem.get("filename", "document.txt"))
                if not _validate_upload_ext(fname):
                    _SECURITY_TELEMETRY["upload_blocked"] += 1
                    return json_resp({"success": False, "error": f"Định dạng tệp '{fname}' không nằm trong danh sách an toàn."}, 400)
                b64_str = fitem.get("base64", "")
                if not b64_str:
                    continue
                raw_bytes = base64.b64decode(b64_str)
                info = await doc_parser.parse_uploaded_file(fname, raw_bytes, ai_module=ai)
                parsed_files.append({
                    "filename": info["filename"],
                    "summary_badge": info["summary_badge"],
                    "char_count": info["char_count"],
                    "used_vision_ocr": info["used_vision_ocr"],
                    "image_count": len(info.get("extracted_images", [])),
                    "direct_question_count": len(info.get("direct_questions", []))
                })
                all_extracted_images.extend(info.get("extracted_images", []))
                all_direct_questions.extend(info.get("direct_questions", []))
                if info["content"]:
                    combined_blocks.append(f"=== Tài liệu: {info['filename']} ({info['summary_badge']}) ===\n{info['content']}")

        combined_text = "\n\n".join(combined_blocks).strip()
        if not parsed_files:
            return json_resp({"success": False, "error": "Chưa nhận được tệp tin tải lên."}, 400)

        return json_resp({
            "success": True,
            "files": parsed_files,
            "combined_content": combined_text,
            "total_chars": len(combined_text),
            "extracted_images": all_extracted_images,
            "direct_questions": all_direct_questions,
            "direct_question_count": len(all_direct_questions)
        })
    except Exception as e:
        print(f"⚠️ upload_document_handler error: {e}")
        return json_resp({"success": False, "error": "Không thể đọc tệp tin tải lên. Hãy kiểm tra lại định dạng file."}, 500)


async def import_direct_questions_handler(request):
    """Lưu trực tiếp toàn bộ danh sách câu hỏi trích xuất nguyên bản từ PDF/DOCX vào môn học đã chọn"""
    try:
        data = await safe_get_json(request)
        subject_id = int(data.get("subject_id") or 5)
        questions = data.get("questions", [])
        saved_count = 0
        for q in questions:
            q_txt = str(q.get("question_text", "")).strip()
            if not q_txt:
                continue
            db.add_question(
                subject_id=subject_id,
                question_text=q_txt,
                code_snippet=q.get("code_snippet", ""),
                option_a=q.get("option_a", ""),
                option_b=q.get("option_b", ""),
                option_c=q.get("option_c", ""),
                option_d=q.get("option_d", ""),
                correct_option=q.get("correct_option", "A"),
                explanation=q.get("explanation", ""),
                difficulty=q.get("difficulty", "medium"),
                q_type=q.get("q_type", "mcq"),
                image_url=q.get("image_url", ""),
                topic_tag=q.get("topic_tag", "")
            )
            saved_count += 1
        _invalidate_hot_cache(subject_id)
        return json_resp({
            "success": True,
            "saved_count": saved_count,
            "message": f"Đã nhập nguyên bản {saved_count} câu hỏi vào Ngân hàng đề!"
        })
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def ai_generate_image_question_handler(request):
    """Dùng Gemini Vision (hoặc bộ tạo thông minh) để sinh câu hỏi trắc nghiệm từ hình ảnh và lưu vào môn học"""
    try:
        data = await safe_get_json(request)
        subject_id = int(data.get("subject_id") or 5)
        image_url = str(data.get("image_url", "")).strip()
        label = str(data.get("label", "")).strip()
        subs = db.get_all_subjects()
        found = next((s for s in subs if s["id"] == subject_id), None)
        subject_name = data.get("subject_name") or (found["name"] if found else "Đại học")

        if not image_url or not image_url.startswith("/static/"):
            return json_resp({"success": False, "error": "Đường dẫn hình ảnh không hợp lệ."}, 400)

        rel_path = image_url.lstrip("/").replace("/", os.sep)
        abs_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), rel_path)
        if not os.path.exists(abs_path):
            return json_resp({"success": False, "error": "Không tìm thấy tệp ảnh trên máy chủ."}, 404)

        with open(abs_path, "rb") as f:
            raw_bytes = f.read()
        ext = os.path.splitext(abs_path)[1].lower()
        mime_map = {".png": "image/png", ".webp": "image/webp", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
        q_obj = await ai.ai_generate_image_question(subject_name, mime_map.get(ext, "image/jpeg"), raw_bytes, hint_label=label)

        qid = db.add_question(
            subject_id=subject_id,
            question_text=q_obj.get("question", f"[Hình ảnh] Câu hỏi nhận diện ({label})"),
            option_a=q_obj.get("a", "Phương án A"),
            option_b=q_obj.get("b", "Phương án B"),
            option_c=q_obj.get("c", "Phương án C"),
            option_d=q_obj.get("d", "Phương án D"),
            correct_option=q_obj.get("correct", "A"),
            explanation=q_obj.get("explanation", ""),
            difficulty="medium",
            q_type="mcq",
            image_url=image_url,
            topic_tag="Câu hỏi Hình ảnh Minh họa"
        )
        return json_resp({
            "success": True,
            "id": qid,
            "question": {
                "id": qid,
                "subject_id": subject_id,
                "question_text": q_obj.get("question", ""),
                "option_a": q_obj.get("a", ""),
                "option_b": q_obj.get("b", ""),
                "option_c": q_obj.get("c", ""),
                "option_d": q_obj.get("d", ""),
                "correct_option": q_obj.get("correct", "A"),
                "explanation": q_obj.get("explanation", ""),
                "image_url": image_url
            }
        })
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def ai_grade_handwritten_handler(request):
    """Chấm bài tự luận viết tay, giấy nháp hoặc phiếu xét nghiệm qua ảnh chụp Camera điện thoại / tải lên"""
    try:
        data = await safe_get_json(request)
        subject_name = str(data.get("subject_name") or "Thực Hành Hóa Sinh & Y Khoa").strip()
        question_text = str(data.get("question_text") or "").strip()
        student_note = str(data.get("student_note") or "").strip()
        image_b64 = str(data.get("image_base64") or "").strip()
        mime_type = str(data.get("mime_type") or "image/jpeg").strip()

        if not image_b64:
            return json_resp({"success": False, "error": "Chưa có ảnh bài làm để chấm."}, 400)

        if "," in image_b64 and image_b64.startswith("data:"):
            header, image_b64 = image_b64.split(",", 1)
            m = re.search(r"data:([^;]+);base64", header)
            if m:
                mime_type = m.group(1)

        import base64
        raw_bytes = base64.b64decode(image_b64)
        grading = await ai.ai_grade_handwritten_image(
            subject_name=subject_name,
            question_text=question_text,
            mime_type=mime_type,
            raw_bytes=raw_bytes,
            student_note=student_note
        )
        return json_resp({"success": True, "grading": grading})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def get_question_discussions_handler(request):
    try:
        qid = int(request.match_info["id"])
        comments = db.get_discussions_by_question(qid)
        return json_resp({"success": True, "comments": comments, "discussions": comments})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def add_question_discussion_handler(request):
    try:
        qid = int(request.match_info["id"])
        data = await safe_get_json(request)
        author = str(data.get("author_name", "Sinh viên ẩn danh")).strip() or "Sinh viên ẩn danh"
        content = str(data.get("content", "")).strip()
        role = str(data.get("author_role", "student")).strip()
        if not content:
            return json_resp({"success": False, "error": "Nội dung bình luận không được để trống."}, 400)
        is_ver = 1 if role in ("ta", "ai_verified") else 0
        cid = db.add_discussion_comment(qid, author, content, author_role=role, is_verified=is_ver)
        comments = db.get_discussions_by_question(qid)
        return json_resp({"success": True, "id": cid, "comments": comments})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def upvote_discussion_handler(request):
    try:
        cid = int(request.match_info["id"])
        upvotes = db.upvote_discussion_comment(cid)
        return json_resp({"success": True, "upvotes": upvotes})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


# ==========================================
# Handlers: AI Features & Multi-Key Gemini Engine
# ==========================================
async def _resolve_subject_name_async(subject_id, subject_name: str = "") -> str:
    sname = str(subject_name or "").strip()
    if sname:
        return sname
    if subject_id is not None and str(subject_id).strip().isdigit():
        sid = int(subject_id)
        subs = await asyncio.to_thread(db.get_all_subjects)
        found = next((s for s in subs if s["id"] == sid), None)
        if found:
            return found["name"]
    return "Đại học tổng hợp"


async def _handle_tutor_assist_common(request, default_mode: str = "explain"):
    data = await safe_get_json(request)
    if not isinstance(data, dict):
        return json_resp({"success": False, "error": "JSON object expected"}, 400)

    subject_name = await _resolve_subject_name_async(data.get("subject_id"), data.get("subject_name", ""))
    message = str(data.get("message") or data.get("query") or "").strip()
    mode = str(data.get("mode") or default_mode).strip()
    persona = str(data.get("persona") or "feynman").strip()
    tutor_style_prompt = str(data.get("tutor_style_prompt") or "").strip()
    question_text = str(data.get("question_text") or "").strip()
    options = data.get("options")
    correct_answer = str(data.get("correct_answer") or data.get("correct_option") or "").strip()
    selected_answer = str(data.get("selected_answer") or data.get("user_wrong_answer") or "").strip()
    question_image_hint = str(data.get("question_image_hint") or "").strip()
    code_snippet = str(data.get("code_snippet") or "").strip()
    selected_term = str(data.get("selected_term") or "").strip()
    image_base64 = str(data.get("image_base64") or "").strip()
    image_mime = str(data.get("image_mime") or data.get("mime_type") or "image/jpeg").strip()
    response_length = str(data.get("response_length") or "concise").strip()
    chat_history = data.get("chat_history") if isinstance(data.get("chat_history"), list) else data.get("history")

    res = await ai.ai_tutor_assist(
        subject_name=subject_name,
        message=message,
        mode=mode,
        persona=persona,
        tutor_style_prompt=tutor_style_prompt,
        question_text=question_text,
        options=options,
        correct_answer=correct_answer,
        selected_answer=selected_answer,
        question_image_hint=question_image_hint,
        code_snippet=code_snippet,
        selected_term=selected_term,
        chat_history=chat_history if isinstance(chat_history, list) else None,
        image_base64=image_base64,
        image_mime=image_mime,
        response_length=response_length,
    )

    session_id = str(data.get("session_id") or "").strip()
    save_history = bool(data.get("save_history")) or bool(session_id)
    res["history_saved"] = False
    if save_history:
        acc_id = _extract_account_id(request, data)
        ctx_meta = {
            k: v
            for k, v in {
                "question_id": data.get("question_id"),
                "question_text": question_text[:400] if question_text else "",
                "selected_answer": selected_answer,
                "correct_answer": correct_answer,
                "selected_term": selected_term,
            }.items()
            if v not in (None, "")
        }
        turns_to_save = []
        user_txt = message or question_text or selected_term
        if user_txt:
            turns_to_save.append({"role": "user", "content": user_txt, "mode": res["mode"], "context": ctx_meta})
        if res.get("reply"):
            turns_to_save.append({
                "role": "model",
                "content": res["reply"],
                "mode": res["mode"],
                "context": ctx_meta,
                "provider_used": res.get("provider_used", ""),
                "model_used": res.get("model_used", ""),
                "masked_key": res.get("masked_key", ""),
                "latency_ms": res.get("latency_ms"),
            })
        if turns_to_save:
            try:
                auto_title = str(data.get("title") or "").strip()
                if not auto_title:
                    topic_snippet = re.sub(r"\s+", " ", (question_text or selected_term or message)).strip()
                    if topic_snippet:
                        auto_title = (f"{subject_name} — {topic_snippet}" if subject_name else topic_snippet)[:120]
                saved = await asyncio.to_thread(
                    _append_tutor_turns,
                    acc_id,
                    session_id or None,
                    auto_title,
                    data.get("subject_id"),
                    subject_name,
                    res["mode"],
                    persona,
                    turns_to_save,
                )
                res["session_id"] = saved["session_id"]
                res["history_saved"] = True
            except Exception:
                if session_id:
                    res["session_id"] = session_id

    return res


def _append_tutor_turns(
    account_id: str,
    session_id: str,
    title: str,
    subject_id,
    subject_name: str,
    mode: str,
    persona: str,
    turns: list,
) -> dict:
    last_sess = None
    sid = session_id
    for t in turns:
        last_sess = db.save_tutor_chat_turn(
            account_id=account_id,
            session_id=sid,
            title=title,
            subject_id=subject_id,
            subject_name=subject_name,
            mode=t.get("mode", mode),
            persona=persona,
            role=t.get("role", "user"),
            content=t.get("content", ""),
            context=t.get("context"),
            provider_used=t.get("provider_used", ""),
            model_used=t.get("model_used", ""),
            masked_key=t.get("masked_key", ""),
            latency_ms=t.get("latency_ms"),
        )
        sid = last_sess["session_id"]
    return last_sess or {"session_id": sid or ""}


async def test_key_handler(request):
    auth_err = _require_admin_if_auth(request)
    if auth_err:
        return auth_err
    allowed, retry_after = _check_rate_limit(request, "ai_test", limit=15, window_sec=60)
    if not allowed:
        return json_resp(
            {"success": False, "error": f"Quá nhiều lượt kiểm tra key. Thử lại sau {retry_after}s.", "retry_after": retry_after},
            429,
        )
    try:
        data = await safe_get_json(request)
        key = str(data.get("api_key") or "").strip() if isinstance(data, dict) else ""
        if not key or ai._is_masked_placeholder(key):
            pool = await asyncio.to_thread(ai.get_api_keys_pool)
            idx = None
            if isinstance(data, dict) and data.get("index") is not None:
                try:
                    idx = int(data["index"]) - 1
                except (TypeError, ValueError):
                    idx = None
            if idx is not None and 0 <= idx < len(pool):
                key = pool[idx]["key"]
            else:
                key = await asyncio.to_thread(ai.get_api_key)
        res = await ai.test_api_key(key)
        res["secured_on_server"] = True
        res["pool"] = await asyncio.to_thread(ai.get_pool_status)
        return json_resp(res)
    except Exception as e:
        return json_resp({"success": False, "message": ai._sanitize_error_text(str(e))}, 500)


async def test_all_keys_handler(request):
    auth_err = _require_admin_if_auth(request)
    if auth_err:
        return auth_err
    allowed, retry_after = _check_rate_limit(request, "ai_test", limit=15, window_sec=60)
    if not allowed:
        return json_resp(
            {"success": False, "error": f"Quá nhiều lượt kiểm tra dàn key. Thử lại sau {retry_after}s.", "retry_after": retry_after},
            429,
        )
    try:
        keys_override = None
        if request.can_read_body:
            try:
                data = await safe_get_json(request)
                if isinstance(data, dict):
                    keys_override = data.get("keys") or data.get("gemini_api_keys") or data.get("api_keys")
            except Exception:
                keys_override = None
        res = await ai.test_all_pool_keys(keys_input=keys_override)
        return json_resp(res)
    except Exception as e:
        return json_resp({"success": False, "message": ai._sanitize_error_text(str(e))}, 500)


async def ai_hint_handler(request):
    try:
        out = await _handle_tutor_assist_common(request, default_mode="socratic")
        if isinstance(out, web.Response):
            return out
        if not out.get("success"):
            out["hint"] = (
                "Hãy xác định công thức/định nghĩa trọng tâm của câu hỏi, kiểm tra điều kiện áp dụng "
                "và loại trừ ngay 2 phương án trái bản chất."
            )
            out["reply"] = out.get("reply") or out["hint"]
            out["fallback_used"] = True
            out["success"] = True
        else:
            out["hint"] = out["reply"]
        return json_resp(out)
    except Exception as e:
        return json_resp({"success": False, "error": ai._sanitize_error_text(str(e))}, 500)


async def ai_global_style_get_handler(request):
    """GET /api/ai/global-style — lấy cấu hình phong cách AI toàn hệ thống (mặc định Feynman)."""
    try:
        cfg = await asyncio.to_thread(ai.get_global_ai_style_config)
        return json_resp({"success": True, "style": cfg})
    except Exception as e:
        return json_resp({"success": False, "error": str(e)}, 500)


async def ai_global_style_set_handler(request):
    """POST /api/ai/global-style — lưu phong cách AI áp dụng cho toàn bộ tính năng AI."""
    try:
        data = await safe_get_json(request)
        presets = data.get("presets") if isinstance(data.get("presets"), list) else []
        custom_text = str(data.get("custom_text") or "").strip()
        compiled_prompt = str(data.get("compiled_prompt") or "").strip()
        saved = await asyncio.to_thread(ai.set_global_ai_style_config, presets, custom_text, compiled_prompt)
        return json_resp({"success": True, "style": saved})
    except Exception as e:
        return json_resp({"success": False, "error": str(e)}, 500)


async def ai_deep_analysis_handler(request):
    """
    Phân tích câu hỏi chuyên sâu với Cache-Aside đa chế độ & Auto-Persistence.
    Hỗ trợ 5 lăng kính học thuật: standard, feynman, exam_trap, socratic, stem_clinical.
    Nếu question_id + mode đã có bài phân tích trước đó và force_refresh=False: Trả về tức thì từ DB.
    """
    try:
        data = await safe_get_json(request)
        q_text = data.get("question_text", "")
        options_text = data.get("options_text", "")
        correct_opt = data.get("correct_option", "")
        explanation = data.get("explanation", "")
        code = data.get("code_snippet", "")
        q_id = data.get("question_id")
        sub_id = data.get("subject_id")
        source_type = data.get("source_type", "exam")
        force_refresh = bool(data.get("force_refresh", False))
        mode = data.get("mode") or data.get("analysis_mode") or "feynman"
        active_style = ai.get_active_ai_style_instruction()
        style_sig = hashlib.md5(active_style.encode("utf-8")).hexdigest()[:8] if active_style else ""
        effective_mode = f"{mode}__{style_sig}" if style_sig else mode

        # 1. Tối ưu Cache-Aside: Kiểm tra lịch sử đã có cho câu hỏi + chế độ + phong cách AI này
        if q_id and not force_refresh:
            try:
                cached = db.get_ai_analysis_by_question(int(q_id), analysis_mode=effective_mode)
                if cached and cached.get("analysis"):
                    return json_resp({
                        "success": True,
                        "analysis": cached["analysis"],
                        "cached": True,
                        "history_id": cached["id"],
                        "analysis_mode": mode,
                        "created_at": cached.get("created_at")
                    })
            except Exception as e:
                logger.warning(f"Cache-aside lookup failed for question {q_id}: {e}")

        # 2. Gọi AI Deep Analysis với chế độ chỉ định
        full_q_text = f"{q_text}\n{options_text}".strip() if options_text else q_text
        analysis = await ai.ai_deep_analysis(full_q_text, correct_opt, explanation, code, mode=mode)

        # 3. Tự động lưu bền vững vào SQLite kèm effective_mode (lăng kính + phong cách AI)
        history_id = None
        try:
            history_id = db.save_ai_analysis(
                question_text=q_text,
                analysis=analysis,
                question_id=int(q_id) if q_id else None,
                subject_id=int(sub_id) if sub_id else None,
                correct_option=correct_opt,
                explanation=explanation,
                code_snippet=code,
                source_type=source_type,
                analysis_mode=effective_mode
            )
        except Exception as e:
            logger.warning(f"Auto-save deep analysis history failed: {e}")

        return json_resp({
            "success": True,
            "analysis": analysis,
            "cached": False,
            "analysis_mode": mode,
            "history_id": history_id
        })
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def ai_deep_analysis_followup_handler(request):
    """Xử lý câu hỏi phản biện / hỏi sâu trực tiếp vào bài phân tích chuyên sâu."""
    try:
        data = await safe_get_json(request)
        q_text = data.get("question_text", "")
        correct_opt = data.get("correct_option", "")
        analysis_ctx = data.get("analysis_context", "")
        student_query = data.get("student_query", "").strip()
        code = data.get("code_snippet", "")

        if not student_query:
            return json_resp({"success": False, "error": "Vui lòng nhập câu hỏi của bạn."}, 400)

        reply = await ai.ai_deep_analysis_followup(
            question_text=q_text,
            correct_option=correct_opt,
            analysis_context=analysis_ctx,
            student_query=student_query,
            code_snippet=code
        )
        return json_resp({"success": True, "reply": reply, "answer": reply})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def ai_deep_analysis_mindmap_handler(request):
    """Trích xuất sơ đồ Mermaid.js tư duy từ bài phân tích chuyên sâu."""
    try:
        data = await safe_get_json(request)
        q_text = data.get("question_text", "")
        analysis_ctx = data.get("analysis_context", "")
        if not analysis_ctx:
            return json_resp({"success": False, "error": "Thiếu nội dung phân tích."}, 400)

        result = await ai.ai_generate_mindmap(q_text, analysis_ctx)
        return json_resp({"success": True, **result})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def ai_deep_analysis_history_list_handler(request):
    """Lấy danh sách lịch sử phân tích AI với tìm kiếm keyword, lọc theo môn học và chế độ."""
    try:
        sub_str = request.query.get("subject_id")
        sub_id = int(sub_str) if sub_str and sub_str.isdigit() else None
        search = request.query.get("search", "").strip() or None
        mode = request.query.get("mode") or request.query.get("analysis_mode") or None
        limit = min(int(request.query.get("limit", 50)), 200)
        offset = max(int(request.query.get("offset", 0)), 0)

        items = db.get_ai_analysis_history(subject_id=sub_id, search=search, analysis_mode=mode, limit=limit, offset=offset)
        total = db.count_ai_analysis_history(subject_id=sub_id, search=search, analysis_mode=mode)
        return json_resp({"success": True, "items": items, "total": total, "limit": limit, "offset": offset})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def ai_deep_analysis_history_save_handler(request):
    """Lưu bài phân tích thủ công từ client."""
    try:
        data = await safe_get_json(request)
        q_text = data.get("question_text", "")
        analysis = data.get("analysis", "")
        if not q_text or not analysis:
            return json_resp({"success": False, "error": "Thiếu question_text hoặc analysis"}, 400)
        
        q_id = data.get("question_id")
        sub_id = data.get("subject_id")
        corr = data.get("correct_option", "")
        exp = data.get("explanation", "")
        code = data.get("code_snippet", "")
        src = data.get("source_type", "exam")
        
        hid = db.save_ai_analysis(
            question_text=q_text,
            analysis=analysis,
            question_id=int(q_id) if q_id else None,
            subject_id=int(sub_id) if sub_id else None,
            correct_option=corr,
            explanation=exp,
            code_snippet=code,
            source_type=src
        )
        return json_resp({"success": True, "history_id": hid})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def ai_deep_analysis_history_delete_handler(request):
    """Xóa một bản ghi lịch sử phân tích."""
    try:
        item_id = int(request.match_info.get("id", 0))
        success = db.delete_ai_analysis_item(item_id)
        return json_resp({"success": True, "deleted": success})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def ai_deep_analysis_history_clear_handler(request):
    """Xóa toàn bộ lịch sử phân tích (hoặc theo subject_id)."""
    try:
        data = await safe_get_json(request)
        sub_str = data.get("subject_id")
        sub_id = int(sub_str) if sub_str and str(sub_str).isdigit() else None
        count = db.clear_all_ai_analysis_history(subject_id=sub_id)
        return json_resp({"success": True, "cleared_count": count})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def ai_similar_handler(request):
    try:
        data = await safe_get_json(request)
        q_text = data.get("question_text", "")
        code = data.get("code_snippet", "")
        similar = await ai.ai_generate_similar(q_text, code)
        return json_resp({"success": True, "similar": similar})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def ai_custom_qa_handler(request):
    try:
        data = await safe_get_json(request)
        q_text = data.get("question_text", "")
        correct_text = data.get("correct_text", "")
        query = data.get("query", "")
        code = data.get("code_snippet", "")
        answer = await ai.ai_custom_qa(q_text, correct_text, query, code)
        return json_resp({"success": True, "answer": answer})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def ai_grade_essay_handler(request):
    try:
        data = await safe_get_json(request)
        q_text = data.get("question_text", "")
        expected = data.get("expected_barem", "")
        student_ans = data.get("student_answer", "")
        grading = await ai.ai_grade_essay(q_text, expected, student_ans)
        return json_resp({"success": True, "grading": grading})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def ai_roadmap_handler(request):
    try:
        data = await safe_get_json(request)
        subject_id = int(data.get("subject_id") or 5)
        subject_name = data.get("subject_name", "")
        subs = db.get_all_subjects()
        if not subject_name:
            found = next((s for s in subs if s["id"] == subject_id), None)
            subject_name = found["name"] if found else "Đại học tổng hợp"

        mistake_questions = data.get("mistake_questions", [])
        if not mistake_questions and data.get("mistake_ids"):
            m_ids = [int(x) for x in data.get("mistake_ids", []) if str(x).isdigit()]
            if m_ids:
                mistake_qs = await asyncio.to_thread(db.get_questions_by_ids, m_ids)
                mistake_questions = [q["question_text"] for q in mistake_qs]

        stats_summary = await asyncio.to_thread(db.get_stats)
        roadmap = await ai.ai_personalized_roadmap(subject_name, stats_summary, mistake_questions)
        return json_resp({"success": True, "roadmap": roadmap})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def ai_evaluate_exam_handler(request):
    try:
        data = await safe_get_json(request)
        subject_name = data.get("subject_name", "Môn học")
        total = int(data.get("total", 0))
        correct = int(data.get("correct", 0))
        wrong_qs = data.get("wrong_questions", [])
        topic_tags = data.get("topic_tags", [])
        eval_md = await ai.ai_evaluate_exam(subject_name, total, correct, wrong_qs, topic_tags)
        return json_resp({"success": True, "evaluation": eval_md})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def ai_explain_exercise_handler(request):
    try:
        data = await safe_get_json(request)
        title = data.get("title", "")
        problem = data.get("problem", "")
        sample_code = data.get("sample_code", "")
        md = await ai.ai_explain_exercise(title, problem, sample_code)
        return json_resp({"success": True, "explanation": md})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def ai_chat(request):
    try:
        out = await _handle_tutor_assist_common(request, default_mode="explain")
        if isinstance(out, web.Response):
            return out
        return json_resp(out)
    except json.JSONDecodeError:
        return json_resp({"success": False, "error": "Invalid JSON body"}, 400)
    except Exception as e:
        return json_resp({"success": False, "error": ai._sanitize_error_text(str(e))}, 500)


async def ai_tutor_assist_handler(request):
    try:
        out = await _handle_tutor_assist_common(request, default_mode="explain")
        if isinstance(out, web.Response):
            return out
        return json_resp(out)
    except json.JSONDecodeError:
        return json_resp({"success": False, "error": "Invalid JSON body"}, 400)
    except Exception as e:
        return json_resp({"success": False, "error": ai._sanitize_error_text(str(e))}, 500)


async def ai_explain_handler(request):
    try:
        out = await _handle_tutor_assist_common(request, default_mode="explain")
        if isinstance(out, web.Response):
            return out
        out["explanation"] = out.get("reply", "")
        return json_resp(out)
    except json.JSONDecodeError:
        return json_resp({"success": False, "error": "Invalid JSON body"}, 400)
    except Exception as e:
        return json_resp({"success": False, "error": ai._sanitize_error_text(str(e))}, 500)


async def api_ai_history_list(request):
    """GET /api/ai/history — lấy các phiên hội thoại AI (đang mở hoặc đã lưu trữ khi xóa màn hình)."""
    try:
        acc = _extract_account_id(request)
        archived = request.query.get("archived", "all")
        q_str = request.query.get("q", "")
        session_id = request.query.get("session_id") or None
        try:
            limit = int(request.query.get("limit", "50"))
        except (TypeError, ValueError):
            limit = 50
        res = await asyncio.to_thread(
            db.list_tutor_chat_sessions,
            account_id=acc,
            archived=archived,
            query=q_str,
            session_id=session_id,
            limit=limit,
        )
        res["success"] = True
        return json_resp(res)
    except Exception as e:
        return json_resp({"success": False, "error": ai._sanitize_error_text(str(e))}, 500)


async def api_ai_history_save(request):
    """POST /api/ai/history — lưu lượt hỏi/đáp hoặc toàn bộ phiên chat gia sư AI."""
    try:
        data = await safe_get_json(request)
        if not isinstance(data, dict):
            return json_resp({"success": False, "error": "JSON object expected"}, 400)
        acc = _extract_account_id(request, data)
        messages = data.get("messages") if isinstance(data.get("messages"), list) else None
        content = str(data.get("content") or "").strip()
        if not messages and not content:
            return json_resp({"success": False, "error": "Cần content hoặc danh sách messages để lưu lịch sử."}, 400)

        sess = await asyncio.to_thread(
            db.save_tutor_chat_turn,
            account_id=acc,
            session_id=data.get("session_id"),
            title=str(data.get("title") or "").strip(),
            subject_id=data.get("subject_id"),
            subject_name=str(data.get("subject_name") or "").strip(),
            mode=str(data.get("mode") or "explain").strip(),
            persona=str(data.get("persona") or "professor").strip(),
            role=str(data.get("role") or "user").strip(),
            content=content,
            context=data.get("context") if isinstance(data.get("context"), dict) else None,
            provider_used=str(data.get("provider_used") or "").strip(),
            model_used=str(data.get("model_used") or "").strip(),
            masked_key=str(data.get("masked_key") or "").strip(),
            latency_ms=data.get("latency_ms"),
            messages=messages,
            replace=bool(data.get("replace", False)),
        )
        return json_resp({"success": True, "account_id": acc, "session_id": sess["session_id"], "session": sess})
    except json.JSONDecodeError:
        return json_resp({"success": False, "error": "Invalid JSON body"}, 400)
    except Exception as e:
        return json_resp({"success": False, "error": ai._sanitize_error_text(str(e))}, 500)


async def api_ai_history_archive(request):
    """POST /api/ai/history/archive — Xóa màn hình (lưu trữ mềm is_archived=1) hoặc khôi phục lại."""
    try:
        data = await safe_get_json(request)
        if not isinstance(data, dict):
            return json_resp({"success": False, "error": "JSON object expected"}, 400)
        acc = _extract_account_id(request, data)
        restore = bool(data.get("restore", False))
        archive_all = bool(data.get("archive_all_active", False))
        sid = data.get("session_id")
        sids = data.get("session_ids") if isinstance(data.get("session_ids"), list) else None
        updated = await asyncio.to_thread(
            db.archive_tutor_chat_sessions,
            account_id=acc,
            session_id=sid,
            session_ids=sids,
            archive_all_active=archive_all,
            restore=restore,
        )
        return json_resp({
            "success": True,
            "account_id": acc,
            "updated_count": updated,
            "restored": restore,
        })
    except json.JSONDecodeError:
        return json_resp({"success": False, "error": "Invalid JSON body"}, 400)
    except Exception as e:
        return json_resp({"success": False, "error": ai._sanitize_error_text(str(e))}, 500)


async def api_ai_history_delete(request):
    """DELETE /api/ai/history/{session_id} hoặc POST /api/ai/history/delete — xóa vĩnh viễn phiên trong kho lưu trữ."""
    try:
        data = {}
        if request.method == "POST" and request.can_read_body:
            try:
                raw_data = await safe_get_json(request)
                if isinstance(raw_data, dict):
                    data = raw_data
            except Exception:
                data = {}
        acc = _extract_account_id(request, data)
        sid = (
            request.match_info.get("session_id")
            or data.get("session_id")
            or request.query.get("session_id")
            or ""
        ).strip()
        if not sid:
            return json_resp({"success": False, "error": "session_id is required"}, 400)
        deleted = await asyncio.to_thread(db.delete_tutor_chat_session, acc, sid)
        if not deleted:
            return json_resp({"success": False, "deleted": False, "error": "Không tìm thấy phiên hội thoại"}, 404)
        return json_resp({"success": True, "deleted": True, "account_id": acc, "session_id": sid})
    except Exception as e:
        return json_resp({"success": False, "error": ai._sanitize_error_text(str(e))}, 500)


async def ai_concept_recall_handler(request):
    try:
        data = await safe_get_json(request)
        subject_name = data.get("subject_name", "Môn học")
        q_text = data.get("question_text", "")
        code = data.get("code_snippet", "")
        concept = await ai.ai_concept_recall(subject_name, q_text, code)
        return json_resp({"success": True, "concept": concept})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def ai_explain_mistake_handler(request):
    try:
        data = await safe_get_json(request)
        subject_name = data.get("subject_name", "Môn học")
        q_text = data.get("question_text", "")
        wrong_ans = data.get("user_wrong_answer", "")
        correct_ans = data.get("correct_answer", "")
        expl = data.get("explanation", "")
        code = data.get("code_snippet", "")
        diagnosis = await ai.ai_explain_mistake(subject_name, q_text, wrong_ans, correct_ans, expl, code)
        return json_resp({"success": True, "diagnosis": diagnosis})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def ai_mnemonic_handler(request):
    try:
        data = await safe_get_json(request)
        subject_name = data.get("subject_name", "Môn học")
        q_text = data.get("question_text", "")
        correct_ans = data.get("correct_answer", "")
        expl = data.get("explanation", "")
        mnemonic = await ai.ai_mnemonic_trick(subject_name, q_text, correct_ans, expl)
        return json_resp({"success": True, "mnemonic": mnemonic})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def ai_make_flashcard_handler(request):
    try:
        data = await safe_get_json(request)
        subject_id = int(data.get("subject_id") or 5)
        subject_name = data.get("subject_name", "")
        if not subject_name:
            subs = db.get_all_subjects()
            found = next((s for s in subs if s["id"] == subject_id), None)
            subject_name = found["name"] if found else "Môn học"
        q_text = data.get("question_text", "")
        correct_ans = data.get("correct_answer", "")
        expl = data.get("explanation", "")
        card = await ai.ai_question_to_flashcard(subject_name, q_text, correct_ans, expl)
        cid = db.add_flashcard(
            subject_id=subject_id,
            front=card.get("front", q_text[:200]),
            back=card.get("back", correct_ans),
            hint=card.get("hint", "")
        )
        return json_resp({"success": True, "id": cid, "flashcard": card})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def ai_explain_flashcard_handler(request):
    try:
        data = await safe_get_json(request)
        subject_name = data.get("subject_name", "Môn học")
        front = data.get("front", "")
        back = data.get("back", "")
        explanation = await ai.ai_explain_flashcard(subject_name, front, back)
        return json_resp({"success": True, "explanation": explanation})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def ai_expand_bank_handler(request):
    """Sinh nhanh thêm câu hỏi hoặc thẻ Flashcard cho môn học bất kỳ từ chương trình chuẩn (không cần tải file)"""
    try:
        data = await safe_get_json(request)
        subject_id = int(data.get("subject_id") or 5)
        kind = data.get("kind", "questions")
        count = max(1, min(15, int(data.get("count", 5))))
        q_type = data.get("q_type", "mcq")
        cognitive_level = data.get("cognitive_level", "mixed")

        subs = db.get_all_subjects()
        found = next((s for s in subs if s["id"] == subject_id), None)
        subject_name = data.get("subject_name") or (found["name"] if found else "Đại học")

        if kind == "flashcards":
            generated = await ai.ai_generate_flashcards(subject_name, "", count=count)
            saved_cards = []
            for item in generated:
                cid = db.add_flashcard(
                    subject_id=subject_id,
                    front=item.get("front", ""),
                    back=item.get("back", ""),
                    hint=item.get("hint", "")
                )
                saved_cards.append({"id": cid, **item})
            return json_resp({
                "success": True,
                "generated_count": len(saved_cards),
                "cards": saved_cards
            })

        generated = await ai.ai_generate_questions(subject_name, "", count=count, q_type=q_type, cognitive_level=cognitive_level)
        saved_questions = []
        for item in generated:
            q_text = item.get("question", "")
            code_snip = item.get("code_snippet", "")
            opt_a = item.get("a", "")
            opt_b = item.get("b", "")
            opt_c = item.get("c", "")
            opt_d = item.get("d", "")
            corr = item.get("correct", "A")
            expl = item.get("explanation", "")
            diff = item.get("difficulty", "medium")
            qt = item.get("q_type", q_type if q_type != "all" else "mcq")

            qid = db.add_question(
                subject_id=subject_id,
                question_text=q_text,
                code_snippet=code_snip,
                option_a=opt_a,
                option_b=opt_b,
                option_c=opt_c,
                option_d=opt_d,
                correct_option=corr,
                explanation=expl,
                difficulty=diff,
                q_type=qt
            )
            saved_questions.append({
                "id": qid,
                "subject_id": subject_id,
                "q_type": qt,
                "question_text": q_text,
                "code_snippet": code_snip,
                "option_a": opt_a,
                "option_b": opt_b,
                "option_c": opt_c,
                "option_d": opt_d,
                "correct_option": corr,
                "explanation": expl,
                "difficulty": diff
            })

        _invalidate_hot_cache(subject_id)
        return json_resp({
            "success": True,
            "generated_count": len(saved_questions),
            "saved_questions": saved_questions
        })
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def ai_generate_quiz(request):
    try:
        data = await safe_get_json(request)
        subject_id = int(data.get("subject_id") or 5)
        subject_name = data.get("subject_name", "Môn học")
        content = data.get("content", "")
        count = int(data.get("count", 5))
        q_type = data.get("q_type", "mcq")
        cognitive_level = data.get("cognitive_level", "mixed")

        generated = await ai.ai_generate_questions(subject_name, content, count, q_type, cognitive_level=cognitive_level)
        saved_questions = []
        for item in generated:
            q_text = item.get("question", "")
            code_snip = item.get("code_snippet", "")
            opt_a = item.get("a", "")
            opt_b = item.get("b", "")
            opt_c = item.get("c", "")
            opt_d = item.get("d", "")
            corr = item.get("correct", "A")
            expl = item.get("explanation", "")
            diff = item.get("difficulty", "medium")
            qt = item.get("q_type", q_type if q_type != "all" else "mcq")

            qid = db.add_question(
                subject_id=subject_id,
                question_text=q_text,
                code_snippet=code_snip,
                option_a=opt_a,
                option_b=opt_b,
                option_c=opt_c,
                option_d=opt_d,
                correct_option=corr,
                explanation=expl,
                difficulty=diff,
                q_type=qt
            )
            saved_questions.append({
                "id": qid,
                "subject_id": subject_id,
                "q_type": qt,
                "question_text": q_text,
                "code_snippet": code_snip,
                "option_a": opt_a,
                "option_b": opt_b,
                "option_c": opt_c,
                "option_d": opt_d,
                "correct_option": corr,
                "explanation": expl,
                "difficulty": diff
            })

        _invalidate_hot_cache(subject_id)
        return json_resp({
            "success": True,
            "generated_count": len(saved_questions),
            "questions": generated,
            "saved_questions": saved_questions,
            "data": {"questions": generated, "saved_count": len(saved_questions)}
        })
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def ai_generate_cards(request):
    try:
        data = await safe_get_json(request)
        subject_id = int(data.get("subject_id") or 5)
        subject_name = data.get("subject_name", "Môn học")
        content = data.get("content", "")
        count = int(data.get("count", 5))

        generated = await ai.ai_generate_flashcards(subject_name, content, count)
        saved_count = 0
        for item in generated:
            db.add_flashcard(
                subject_id=subject_id,
                front=item.get("front", ""),
                back=item.get("back", ""),
                hint=item.get("hint", "")
            )
            saved_count += 1

        return json_resp({
            "success": True,
            "generated_count": saved_count,
            "cards": generated,
            "data": generated
        })
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def ai_cheat_sheet(request):
    try:
        data = await safe_get_json(request)
        subject_name = data.get("subject_name", "Môn học")
        content = data.get("content", "")
        sheet = await ai.ai_summarize_cheat_sheet(subject_name, content)
        return json_resp({
            "success": True,
            "cheat_sheet": sheet,
            "data": {"markdown": sheet}
        })
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


# ==========================================
# Handlers: Stats & Multi-Key Pool Settings
# ==========================================

async def api_archive_save(request):
    try:
        data = await safe_get_json(request)
        htype = str(data.get("history_type", "exam"))
        item_id = str(data.get("item_id", "item_" + str(int(time.time()))))
        payload = json.dumps(data.get("payload", {}), ensure_ascii=False)
        db.save_archived_item(htype, item_id, payload)
        return json_resp({"success": True})
    except Exception as e:
        return json_resp({"success": False, "error": str(e)}, status=500)

async def api_archive_list(request):
    try:
        htype = request.query.get("type", None)
        items = db.get_archived_items(htype)
        for it in items:
            try:
                it["payload"] = json.loads(it["payload_json"])
            except Exception:
                it["payload"] = {}
        return json_resp({"success": True, "items": items})
    except Exception as e:
        return json_resp({"success": False, "error": str(e)}, status=500)


async def get_stats(request):
    stats = await asyncio.to_thread(db.get_stats)
    return json_resp({"success": True, "stats": stats})


async def handle_ai_gateway_diag(request):
    """Chẩn đoán đường đi AI: cấu hình hiện tại + khả năng dò Cloudflare Tunnel."""
    info = {
        "code_version": "gateway-diag-v2",
        "discovery_env_set": bool(os.environ.get("AI_GATEWAY_DISCOVERY_URL", "").strip()),
        "discovery_url_used": ai.gateway_discovery_url(),
        "secret_required_by_client": bool(ai.gateway_secret()),
        "is_local_runtime": ai._is_local_runtime(),
    }
    try:
        cfg = await asyncio.to_thread(ai.get_openai_settings)
        info["configured_base_url"] = cfg.get("base_url", "")
        info["configured_model"] = cfg.get("model", "")
        info["provider_type"] = cfg.get("provider_type", "")
        info["has_key"] = bool(cfg.get("key"))
        info["masked_key"] = ai.mask_key(cfg.get("key", "")) if cfg.get("key") else ""
    except Exception as exc:
        info["settings_error"] = ai._sanitize_error_text(str(exc))

    resolved = ""
    try:
        resolved = await ai.resolve_gateway_base_url(info.get("configured_base_url", ""))
        info["resolved_base_url"] = resolved
    except Exception as exc:
        info["resolve_error"] = ai._sanitize_error_text(str(exc))

    if resolved and resolved.startswith("http"):
        ok_u, norm_u, _ = ai.validate_router_base_url(resolved)
        if ok_u:
            root = norm_u[:-3] if norm_u.endswith("/v1") else norm_u.rstrip("/")
            try:
                session = await ai._get_http_session()
                async with session.get(f"{root}/healthz", timeout=aiohttp.ClientTimeout(total=12)) as resp:
                    info["gateway_health_status"] = resp.status
                    info["gateway_reachable"] = resp.status == 200
            except Exception as exc:
                info["gateway_reachable"] = False
                info["gateway_health_error"] = ai._sanitize_error_text(str(exc))

    ok = bool(info.get("gateway_reachable"))
    info["success"] = ok
    info["verdict"] = (
        "Tunnel OK - Gateway phản hồi bình thường."
        if ok
        else "Gateway/Tunnel chưa phản hồi. Kiểm tra dịch vụ 9Router / start_ai_gateway đang chạy hay chưa."
    )
    return json_resp(info)


async def handle_test_openai_key(request):
    """POST /api/ai/test_9router (and /api/ai/test-9router, /api/ai/test-openai)."""
    auth_err = _require_admin_if_auth(request)
    if auth_err:
        return auth_err
    allowed, retry_after = _check_rate_limit(request, "ai_test", limit=15, window_sec=60)
    if not allowed:
        return json_resp(
            {"success": False, "error": f"Quá nhiều lượt kiểm tra 9Router/OpenAI. Thử lại sau {retry_after}s.", "retry_after": retry_after},
            429,
        )
    try:
        data = await safe_get_json(request)
        if not isinstance(data, dict):
            return json_resp({"success": False, "message": "JSON object expected"}, 400)
        key = str(data.get("api_key") or data.get("key") or "").strip()
        base_url = str(data.get("base_url") or data.get("router_base_url") or "").strip()
        model = str(data.get("model") or data.get("router_model") or "").strip()
        res = await ai.test_9router_endpoint(key=key, base_url=base_url, model=model)
        status_code = 400 if res.get("status_code") == 400 else 200
        return json_resp(res, status=status_code)
    except json.JSONDecodeError:
        return json_resp({"success": False, "message": "Invalid JSON body"}, 400)
    except Exception as e:
        return json_resp({"success": False, "message": ai._sanitize_error_text(str(e))}, status=500)


async def get_settings(request):
    return json_resp(await _build_keys_status_payload())


async def save_settings(request):
    auth_err = _require_admin_if_auth(request)
    if auth_err:
        return auth_err
    try:
        data = await safe_get_json(request)
        if not isinstance(data, dict):
            return json_resp({"success": False, "error": "JSON object expected"}, 400)

        def _apply_gemini_updates():
            current_pool = ai.get_api_keys_pool()
            if data.get("clear_all_keys"):
                ai.save_api_keys_pool([])
            elif "remove_key_index" in data:
                rm_idx = int(data["remove_key_index"])
                ai.delete_gemini_key_from_pool(zero_index=rm_idx, sync_env=True)
            elif "add_api_keys" in data:
                raw_new = data["add_api_keys"]
                tokens = ai._parse_key_tokens(raw_new) if isinstance(raw_new, str) else [
                    str(x).strip()
                    for x in (raw_new or [])
                    if str(x).strip() and not ai._is_masked_placeholder(str(x).strip())
                ]
                existing_set = {item["key"] for item in current_pool}
                added_any = False
                for nk in tokens:
                    ok_fmt, _ = ai.validate_gemini_key_format(nk)
                    if ok_fmt and nk not in existing_set:
                        existing_set.add(nk)
                        current_pool.append({"key": nk, "label": f"Key #{len(current_pool) + 1}"})
                        added_any = True
                if added_any:
                    ai.save_api_keys_pool(current_pool)
            elif "gemini_api_keys" in data:
                raw_val = data["gemini_api_keys"]
                parsed_tokens = ai._parse_key_tokens(raw_val) if isinstance(raw_val, str) else [
                    str(x).strip()
                    for x in (raw_val or [])
                    if str(x).strip() and not ai._is_masked_placeholder(str(x).strip())
                ]
                valid_tokens = [t for t in parsed_tokens if ai.validate_gemini_key_format(t)[0]]
                if valid_tokens:
                    ai.save_api_keys_pool(valid_tokens)
            elif "gemini_api_key" in data:
                single_k = str(data["gemini_api_key"] or "").strip()
                if single_k and not ai._is_masked_placeholder(single_k):
                    ok_fmt, _ = ai.validate_gemini_key_format(single_k)
                    if ok_fmt:
                        existing_set = {item["key"] for item in current_pool}
                        if single_k not in existing_set:
                            current_pool.append({"key": single_k, "label": f"Key #{len(current_pool) + 1}"})
                            ai.save_api_keys_pool(current_pool)

        await asyncio.to_thread(_apply_gemini_updates)

        has_router_fields = any(
            k in data
            for k in (
                "clear_openai_key",
                "clear_router_key",
                "openai_api_key",
                "router_api_key",
                "openai_base_url",
                "router_base_url",
                "openai_model",
                "router_model",
                "ai_provider_priority",
                "priority",
            )
        )
        if has_router_fields:
            base_url = data.get("router_base_url") if "router_base_url" in data else data.get("openai_base_url")
            if "router_api_key" in data:
                api_key = data.get("router_api_key")
            elif "openai_api_key" in data:
                api_key = data.get("openai_api_key")
            else:
                api_key = None
            model = data.get("router_model") if "router_model" in data else data.get("openai_model")
            priority = data.get("ai_provider_priority") if "ai_provider_priority" in data else data.get("priority")
            clear_key = bool(data.get("clear_openai_key") or data.get("clear_router_key"))

            ok_r, _, err_r = await asyncio.to_thread(
                ai.save_router_config,
                base_url=base_url,
                api_key=api_key,
                model=model,
                priority=priority,
                clear_key=clear_key,
            )
            if not ok_r:
                return json_resp({"success": False, "error": err_r}, 400)

        payload = await _build_keys_status_payload()
        payload["message"] = (
            f"Đã cập nhật dàn {payload['total_count']} Gemini API Key (được bảo mật trên server) và cấu hình AI Gateway!"
        )
        return json_resp(payload)
    except json.JSONDecodeError:
        return json_resp({"success": False, "error": "Invalid JSON body"}, 400)
    except Exception as e:
        return json_resp({"success": False, "error": ai._sanitize_error_text(str(e))}, 500)


def get_lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.5)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        try:
            return socket.gethostbyname(socket.gethostname())
        except Exception:
            return "127.0.0.1"


def _read_active_tunnel_url() -> str:
    tunnel_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "online_tunnel.json")
    if not os.path.exists(tunnel_file):
        return os.environ.get("PUBLIC_URL", "").strip()
    try:
        with open(tunnel_file, encoding="utf-8") as f:
            info = json.load(f)
        # Chỉ dùng nếu được cập nhật trong 12 giờ gần nhất
        if time.time() - float(info.get("updated_at", 0)) < 43200:
            return str(info.get("public_url", "")).strip()
    except Exception:
        pass
    return os.environ.get("PUBLIC_URL", "").strip()


async def get_network_info(request):
    ip = get_lan_ip()
    lan_url = f"http://{ip}:{PORT}"
    # Khi truy cập qua Internet (Cloudflare Tunnel / Render / Railway...), trả về đúng địa chỉ công khai
    host = request.headers.get("X-Forwarded-Host") or request.host or ""
    hostname = host.split(":")[0]
    is_public = bool(hostname) and hostname not in ("localhost", "127.0.0.1", ip) and not re.match(
        r"^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)", hostname
    )
    public_url = (
        f"{'https' if _is_https(request) else 'http'}://{host}"
        if is_public
        else _read_active_tunnel_url()
    )
    return json_resp({
        "success": True,
        "lan_ip": ip,
        "port": PORT,
        "lan_url": public_url or lan_url,
        "local_wifi_url": lan_url,
        "public_url": public_url,
        "permanent_gateway_url": "https://ntfy.sh/unimaster_ctump_5292",
        "is_online": bool(public_url),
        "auth_enabled": AUTH_ENABLED
    })


async def get_user_state(request):
    uid = request.get("user", {}).get("id", 1)
    state = db.get_user_sync_state(uid)
    return json_resp({"success": True, "state": state})


_VAULT_SYNC_LOCK = asyncio.Lock()


async def save_user_state(request):
    try:
        uid = request.get("user", {}).get("id", 1)
        incoming = await safe_get_json(request)
        async with _VAULT_SYNC_LOCK:
            saved = await asyncio.to_thread(db.save_user_sync_state, uid, incoming)
        sender_cid = (request.headers.get("X-Sync-Client-Id") or (incoming.get("sender_cid") if isinstance(incoming, dict) else "") or "").strip()
        _notify_realtime_sync_clients(uid, {"type": "state_updated", "user_state": saved, "sender_cid": sender_cid})
        return json_resp({"success": True, "state": saved})
    except Exception as e:
        print(f"⚠️ save_user_state error: {e}")
        return json_resp({"success": False, "error": "Không thể lưu trạng thái đồng bộ lúc này."}, 500)


def _safe_int(val, default=0) -> int:
    try:
        if val is None or val == "":
            return default
        return int(float(val))
    except (TypeError, ValueError):
        return default


def _merge_user_states(cur: dict, inc: dict) -> dict:
    if not isinstance(cur, dict):
        cur = {}
    if not isinstance(inc, dict):
        return cur
    cur_ts = _safe_int(cur.get("updated_at_ms"), 0)
    inc_ts = _safe_int(inc.get("updated_at_ms"), int(time.time() * 1000))
    inc_is_newer = inc_ts >= cur_ts

    merged = dict(cur)
    if inc_is_newer:
        merged.update(inc)
    else:
        for k, v in inc.items():
            if k not in merged or merged.get(k) in (None, "", [], {}):
                merged[k] = v

    # Smart union / max merge so neither device loses bookmarks, notes, XP, daily goal, exam history, or code drafts
    for arr_key in ("bookmarks", "mistakes", "examArchive", "tutorArchive"):
        a = cur.get(arr_key) if isinstance(cur.get(arr_key), list) else []
        b = inc.get(arr_key) if isinstance(inc.get(arr_key), list) else []
        dedup = {}
        ordered = (a + b) if inc_is_newer else (b + a)
        for x in ordered:
            if x is None:
                continue
            if isinstance(x, dict):
                k = f"id:{x['id']}" if "id" in x else f"json:{json.dumps(x, sort_keys=True, ensure_ascii=False)}"
                prev = dedup.get(k)
                if prev is None:
                    dedup[k] = x
                else:
                    merged_item = {**prev, **x}
                    if "fail_count" in prev or "fail_count" in x:
                        merged_item["fail_count"] = max(_safe_int(prev.get("fail_count"), 0), _safe_int(x.get("fail_count"), 0))
                    if "streak" in prev or "streak" in x:
                        merged_item["streak"] = max(_safe_int(prev.get("streak"), 0), _safe_int(x.get("streak"), 0))
                    dedup[k] = merged_item
            else:
                dedup[f"prim:{type(x).__name__}:{x}"] = x
        merged[arr_key] = list(dedup.values())

    for dict_key in ("notes", "plannerDone", "exercisesCode", "exercisesLang", "tutorPrefs"):
        da = cur.get(dict_key) if isinstance(cur.get(dict_key), dict) else {}
        db_inc = inc.get(dict_key) if isinstance(inc.get(dict_key), dict) else {}
        merged[dict_key] = {**da, **db_inc} if inc_is_newer else {**db_inc, **da}

    for num_key in ("xp", "streakDays", "blitzBest"):
        va = cur.get(num_key)
        vb = inc.get(num_key)
        nums = [n for n in (va, vb) if isinstance(n, (int, float))]
        if nums:
            merged[num_key] = max(nums)

    # Merge Daily Goal Ring (v56+)
    dg_a = cur.get("dailyGoalV56") if isinstance(cur.get("dailyGoalV56"), dict) else {}
    dg_b = inc.get("dailyGoalV56") if isinstance(inc.get("dailyGoalV56"), dict) else {}
    if dg_a or dg_b:
        if dg_a.get("date") == dg_b.get("date") and dg_a.get("date"):
            merged["dailyGoalV56"] = {
                "date": dg_a.get("date"),
                "target": _safe_int((dg_b if inc_is_newer else dg_a).get("target"), 40) or 40,
                "answered": max(_safe_int(dg_a.get("answered"), 0), _safe_int(dg_b.get("answered"), 0)),
                "correct": max(_safe_int(dg_a.get("correct"), 0), _safe_int(dg_b.get("correct"), 0)),
                "streak": max(_safe_int(dg_a.get("streak"), 1), _safe_int(dg_b.get("streak"), 1)),
            }
        elif (dg_b.get("date") or "") >= (dg_a.get("date") or ""):
            merged["dailyGoalV56"] = dg_b
        else:
            merged["dailyGoalV56"] = dg_a

    # Merge Local Exam History across devices (deduplicated by id or signature)
    hist_a = cur.get("localExamHistory") if isinstance(cur.get("localExamHistory"), list) else []
    hist_b = inc.get("localExamHistory") if isinstance(inc.get("localExamHistory"), list) else []
    if hist_a or hist_b:
        seen_hist = {}
        for item in (hist_b + hist_a if inc_is_newer else hist_a + hist_b):
            if not isinstance(item, dict):
                continue
            hid = str(item.get("id") or f"{item.get('subjectId')}_{item.get('total')}_{item.get('correct')}_{str(item.get('timestamp') or '')[:8]}")
            if hid not in seen_hist:
                seen_hist[hid] = item
        merged["localExamHistory"] = sorted(
            seen_hist.values(),
            key=lambda x: _safe_int(x.get("timestamp"), 0),
            reverse=True,
        )[:40]

    # Merge Per-Question Mastery & Coverage Map (v71.0 Unseen-First Engine)
    qm_a = cur.get("questionMastery") if isinstance(cur.get("questionMastery"), dict) else {}
    qm_b = inc.get("questionMastery") if isinstance(inc.get("questionMastery"), dict) else {}
    if qm_a or qm_b:
        merged_qm = {}
        for qk in set(qm_a.keys()) | set(qm_b.keys()):
            va = qm_a.get(qk) if isinstance(qm_a.get(qk), dict) else {}
            vb = qm_b.get(qk) if isinstance(qm_b.get(qk), dict) else {}
            merged_qm[str(qk)] = {
                "sid": _safe_int(vb.get("sid") or va.get("sid"), 0),
                "r": max(_safe_int(va.get("r"), 0), _safe_int(vb.get("r"), 0)),
                "w": max(_safe_int(va.get("w"), 0), _safe_int(vb.get("w"), 0)),
                "t": max(_safe_int(va.get("t"), 0), _safe_int(vb.get("t"), 0)),
            }
        merged["questionMastery"] = merged_qm

    merged["updated_at_ms"] = max(cur_ts, inc_ts, int(time.time() * 1000))
    return merged


def _is_running_on_cloud_instance() -> bool:
    return bool(
        os.environ.get("RENDER")
        or os.environ.get("RENDER_SERVICE_ID")
        or os.environ.get("DATA_DIR", "").startswith("/tmp")
    )


def _get_effective_remote_bridge_url() -> str:
    explicit = str(db.get_setting("remote_cloud_bridge_url", "") or "").strip()
    if explicit:
        return explicit
    if not _is_running_on_cloud_instance() and db.get_setting("remote_cloud_bridge_disabled", "") != "1":
        return _DEFAULT_RENDER_ONLINE_URL
    return ""


def _build_server_vault_snapshot(uid: int = 1) -> dict:
    state_global = db.get_user_sync_state(1) or {}
    state_user = db.get_user_sync_state(uid) or {} if uid != 1 else state_global
    state = _merge_user_states(state_global, state_user) if (state_global and state_user and uid != 1) else (state_user or state_global or {})
    drafts = db.list_all_study_progress_global(limit=60)
    tutor_sessions = db.list_all_tutor_sessions_global(limit=25)
    exam_results = db.list_recent_exam_results_for_sync(limit=40)

    # Auto-restore from rolling JSON backup if DB woke up empty (e.g., fresh DATA_DIR)
    if not state and not drafts and not tutor_sessions:
        disk_bak = db.read_rolling_vault_backup()
        if disk_bak:
            if isinstance(disk_bak.get("user_state"), dict) and disk_bak["user_state"]:
                state = db.save_user_sync_state(1, disk_bak["user_state"])
                if uid != 1:
                    db.save_user_sync_state(uid, state)
            if isinstance(disk_bak.get("exam_results"), list) and disk_bak["exam_results"]:
                db.sync_exam_results_batch(disk_bak["exam_results"])
                exam_results = db.list_recent_exam_results_for_sync(limit=40)
            for d in (disk_bak.get("drafts") or [])[:40]:
                if isinstance(d, dict) and d.get("draft_key"):
                    try:
                        db.upsert_study_progress(
                            account_id=d.get("account_id") or "acc_default",
                            draft_key=d["draft_key"],
                            progress_type=d.get("progress_type", "exam"),
                            subject_id=d.get("subject_id"),
                            chapter_tag=d.get("chapter_tag", ""),
                            title=d.get("title", ""),
                            payload=d.get("payload") or {},
                            current_index=d.get("current_index", 0),
                            total_items=d.get("total_items", 0),
                            answered_count=d.get("answered_count", 0),
                        )
                    except Exception:
                        pass
            drafts = db.list_all_study_progress_global(limit=60)

    remote_url = _get_effective_remote_bridge_url()
    stats_summary = db.get_stats()
    return {
        "server_time_ms": int(time.time() * 1000),
        "ephemeral_storage": bool(os.environ.get("DATA_DIR", "").startswith("/tmp")),
        "remote_bridge_url": remote_url,
        "user_state": state or {},
        "drafts": drafts,
        "tutor_sessions": tutor_sessions,
        "exam_results": exam_results,
        "stats_summary": stats_summary,
    }


def _apply_incoming_vault_sync(uid: int, data: dict) -> dict:
    cur_global = db.get_user_sync_state(1) or {}
    cur_user = db.get_user_sync_state(uid) or {} if uid != 1 else cur_global
    cur_state = _merge_user_states(cur_global, cur_user) if (cur_global and cur_user and uid != 1) else (cur_user or cur_global or {})
    inc_state = data.get("user_state") if isinstance(data.get("user_state"), dict) else {}
    if inc_state:
        merged_state = _merge_user_states(cur_state, inc_state)
        db.save_user_sync_state(1, merged_state)
        if uid != 1:
            db.save_user_sync_state(uid, merged_state)

    # Sync exam_results from peer server or browser localExamHistory
    inc_exams = []
    if isinstance(data.get("exam_results"), list):
        inc_exams.extend(data["exam_results"])
    if isinstance(inc_state.get("localExamHistory"), list):
        inc_exams.extend(inc_state["localExamHistory"])
    if inc_exams:
        inserted_cnt = db.sync_exam_results_batch(inc_exams)
        if inserted_cnt > 0:
            _hot_cache_invalidate("stats:")

    deleted_keys = data.get("deleted_draft_keys")
    if isinstance(deleted_keys, list):
        for dk in deleted_keys[:50]:
            if dk:
                db.delete_study_progress("acc_default", str(dk))

    existing_drafts = {d["draft_key"]: d for d in db.list_all_study_progress_global(limit=100)}
    inc_drafts = data.get("drafts")
    if isinstance(inc_drafts, list):
        del_set = set(str(x) for x in (deleted_keys or []))
        for d in inc_drafts[:50]:
            if not isinstance(d, dict) or not d.get("draft_key"):
                continue
            dkey = str(d["draft_key"]).strip()
            if not dkey or dkey in del_set:
                continue
            inc_ms = _safe_int(d.get("updated_at_ms"), 0)
            ex = existing_drafts.get(dkey)
            ex_ms = _safe_int(ex.get("updated_at_ms"), 0) if ex else 0
            if not ex or inc_ms >= ex_ms:
                try:
                    db.upsert_study_progress(
                        account_id=d.get("account_id") or _extract_account_id_from_dict(data),
                        draft_key=dkey,
                        progress_type=d.get("progress_type", "exam"),
                        subject_id=d.get("subject_id"),
                        chapter_tag=d.get("chapter_tag", ""),
                        title=d.get("title", ""),
                        payload=d.get("payload") if isinstance(d.get("payload"), dict) else {},
                        current_index=d.get("current_index", 0),
                        total_items=d.get("total_items", 0),
                        answered_count=d.get("answered_count", 0),
                    )
                except Exception:
                    pass

    inc_sessions = data.get("tutor_sessions")
    if isinstance(inc_sessions, list):
        existing_sess = {s["session_id"]: s for s in db.list_all_tutor_sessions_global(limit=50)}
        for s in inc_sessions[:20]:
            if not isinstance(s, dict) or not s.get("session_id"):
                continue
            sid = str(s["session_id"]).strip()
            msgs = s.get("messages") if isinstance(s.get("messages"), list) else []
            if not msgs:
                continue
            ex_s = existing_sess.get(sid)
            if not ex_s or len(msgs) >= int(ex_s.get("message_count") or 0):
                try:
                    db.save_tutor_chat_turn(
                        account_id=s.get("account_id") or "acc_default",
                        session_id=sid,
                        title=s.get("title") or "",
                        subject_id=s.get("subject_id"),
                        subject_name=s.get("subject_name") or "",
                        mode=s.get("mode") or "explain",
                        persona=s.get("persona") or "professor",
                        messages=msgs[-60:],
                        replace=True,
                    )
                except Exception:
                    pass

    snap = _build_server_vault_snapshot(uid)
    db.write_rolling_vault_backup(snap)
    return snap


def _extract_account_id_from_dict(data: dict) -> str:
    if isinstance(data, dict) and data.get("account_id"):
        return db._sanitize_account_id(str(data["account_id"]))
    return "acc_default"


def _validate_public_bridge_url(raw_url: str) -> str:
    u = str(raw_url or "").strip().rstrip("/")
    if not u:
        return ""
    import urllib.parse
    import ipaddress
    parsed = urllib.parse.urlparse(u)
    if parsed.scheme not in ("https",):
        raise ValueError("Cầu nối Cloud chỉ hỗ trợ địa chỉ https:// công khai (ví dụ link Render).")
    host = (parsed.hostname or "").strip().lower()
    if not host or host in ("localhost", "127.0.0.1", "0.0.0.0", "::1"):
        raise ValueError("Không thể trỏ cầu nối Cloud vào localhost.")
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            raise ValueError("Địa chỉ IP nội bộ không được phép làm cầu nối Cloud.")
    except ValueError as ve:
        if "Cầu nối" in str(ve) or "Địa chỉ" in str(ve):
            raise
    return f"{parsed.scheme}://{parsed.netloc}"


_BRIDGE_TOKEN_CACHE: dict[str, tuple[str, float]] = {}
_LAST_BRIDGE_PULL_TS: float = 0.0
_AUTO_BRIDGE_TASK: asyncio.Task | None = None


async def _push_or_pull_remote_bridge(bridge_url: str, local_vault: dict, bridge_password: str = "") -> dict:
    clean_url = _validate_public_bridge_url(bridge_url)
    if not clean_url:
        return {"synced": False}
    pw_to_use = (
        str(bridge_password or "").strip()
        or str(os.environ.get("APP_PASSWORD") or "").strip()
        or "uni-5292"
    )
    timeout = aiohttp.ClientTimeout(total=8)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        cached_tok, exp_ts = _BRIDGE_TOKEN_CACHE.get(clean_url, ("", 0.0))
        token = cached_tok if (cached_tok and exp_ts > time.time()) else ""

        async def _login_for_token() -> str:
            try:
                async with session.post(
                    f"{clean_url}/api/auth/login",
                    json={"username": "admin", "password": pw_to_use},
                    headers={"Origin": clean_url},
                ) as lresp:
                    if lresp.status == 200:
                        ldata = await lresp.json()
                        tok = str(ldata.get("token") or "").strip()
                        if tok:
                            _BRIDGE_TOKEN_CACHE[clean_url] = (tok, time.time() + 600.0)
                            return tok
            except Exception:
                pass
            return ""

        if not token:
            token = await _login_for_token()

        req_headers = {"Origin": clean_url}
        if token:
            req_headers["Authorization"] = f"Bearer {token}"

        async with session.post(f"{clean_url}/api/sync/vault", json=local_vault, headers=req_headers) as resp:
            if resp.status == 401:
                _BRIDGE_TOKEN_CACHE.pop(clean_url, None)
                token = await _login_for_token()
                if token:
                    req_headers["Authorization"] = f"Bearer {token}"
                    async with session.post(f"{clean_url}/api/sync/vault", json=local_vault, headers=req_headers) as resp2:
                        if resp2.status == 200:
                            remote_data = await resp2.json()
                            return {"synced": True, "remote": remote_data}
                return {"synced": False, "error": "Cloud yêu cầu mật khẩu đăng nhập (hãy nhập mật khẩu App Render ở mục Cầu nối)."}
            if resp.status != 200:
                return {"synced": False, "error": f"Cloud trả về HTTP {resp.status}"}
            remote_data = await resp.json()
            return {"synced": True, "remote": remote_data}


_SYNC_WS_CLIENTS: dict[int, set] = {}
_LAST_VAULT_MUTATION_MS: dict[int, int] = {}
_GLOBAL_LAST_VAULT_MUTATION_MS: int = 0
_DEFAULT_RENDER_ONLINE_URL = os.environ.get("PUBLIC_CLOUD_URL", "https://unimaster-ai.onrender.com").strip().rstrip("/")
_CLOUDFLARED_PROC_LOCK = asyncio.Lock()


def _total_online_sync_devices() -> int:
    return sum(len(s) for s in _SYNC_WS_CLIENTS.values())


def _notify_realtime_sync_clients(uid: int, message: dict, exclude_ws=None):
    global _GLOBAL_LAST_VAULT_MUTATION_MS
    now_ms = int(time.time() * 1000)
    mut_ms = max(now_ms, int(message.get("server_time_ms") or 0))
    _LAST_VAULT_MUTATION_MS[uid] = mut_ms
    _LAST_VAULT_MUTATION_MS[1] = mut_ms
    _GLOBAL_LAST_VAULT_MUTATION_MS = mut_ms

    all_peers = [ws for peer_set in _SYNC_WS_CLIENTS.values() for ws in list(peer_set)]
    if not all_peers:
        return
    payload = _FAST_JSON_DUMPS({**message, "server_time_ms": mut_ms, "online_devices": len(all_peers)})

    async def _broadcast():
        for ws in all_peers:
            if ws is exclude_ws or ws.closed:
                continue
            try:
                await ws.send_str(payload)
            except Exception:
                pass

    try:
        loop = asyncio.get_running_loop()
        loop.create_task(_broadcast())
    except RuntimeError:
        pass


def _schedule_auto_cloud_bridge_sync(uid: int = 1):
    global _AUTO_BRIDGE_TASK
    if _is_running_on_cloud_instance():
        return
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return
    if _AUTO_BRIDGE_TASK and not _AUTO_BRIDGE_TASK.done():
        return

    async def _run():
        await asyncio.sleep(0.6)
        try:
            remote_url = await asyncio.to_thread(_get_effective_remote_bridge_url)
            if not remote_url:
                return
            bridge_pw = await asyncio.to_thread(db.get_setting, "remote_cloud_bridge_pw", "")
            snap = await asyncio.to_thread(_build_server_vault_snapshot, uid)
            await _safe_bg_bridge_push(remote_url, {**snap, "_from_bridge": True}, bridge_pw, uid)
        except Exception:
            pass

    _AUTO_BRIDGE_TASK = loop.create_task(_run())


async def websocket_sync_handler(request):
    ws = web.WebSocketResponse(heartbeat=25.0, max_msg_size=4 * 1024 * 1024)
    await ws.prepare(request)
    uid = (request.get("user") or {}).get("id", 1)
    client_id = str(request.query.get("cid") or "")[:40]
    peers = _SYNC_WS_CLIENTS.setdefault(uid, set())
    peers.add(ws)

    try:
        await ws.send_str(_FAST_JSON_DUMPS({
            "type": "hello",
            "server_time_ms": _LAST_VAULT_MUTATION_MS.get(uid) or int(time.time() * 1000),
            "online_devices": len(peers),
        }))
        async for msg in ws:
            if msg.type == aiohttp.WSMsgType.TEXT:
                try:
                    data = json.loads(msg.data)
                except Exception:
                    continue
                if not isinstance(data, dict):
                    continue
                mtype = data.get("type")
                if mtype == "ping":
                    await ws.send_str(_FAST_JSON_DUMPS({
                        "type": "pong",
                        "server_time_ms": _LAST_VAULT_MUTATION_MS.get(uid) or int(time.time() * 1000),
                        "online_devices": len(_SYNC_WS_CLIENTS.get(uid) or ()),
                    }))
                elif mtype == "draft_push":
                    d = data.get("draft")
                    if isinstance(d, dict) and d.get("draft_key"):
                        saved_draft = await asyncio.to_thread(
                            db.upsert_study_progress,
                            account_id=d.get("account_id") or _extract_account_id_from_dict(data),
                            draft_key=str(d["draft_key"]).strip(),
                            progress_type=d.get("progress_type", "exam"),
                            subject_id=d.get("subject_id"),
                            chapter_tag=d.get("chapter_tag", ""),
                            title=d.get("title", ""),
                            payload=d.get("payload") if isinstance(d.get("payload"), dict) else {},
                            current_index=d.get("current_index", 0),
                            total_items=d.get("total_items", 0),
                            answered_count=d.get("answered_count", 0),
                        )
                        _notify_realtime_sync_clients(
                            uid,
                            {"type": "draft_updated", "draft": saved_draft, "sender_cid": client_id},
                            exclude_ws=ws,
                        )
                        await ws.send_str(_FAST_JSON_DUMPS({
                            "type": "ack",
                            "server_time_ms": _LAST_VAULT_MUTATION_MS.get(uid),
                        }))
                elif mtype == "vault_push":
                    vault_data = data.get("vault") if isinstance(data.get("vault"), dict) else data
                    snap = await asyncio.to_thread(_apply_incoming_vault_sync, uid, vault_data)
                    _notify_realtime_sync_clients(
                        uid,
                        {"type": "vault_updated", "sender_cid": client_id, **snap},
                        exclude_ws=ws,
                    )
                    await ws.send_str(_FAST_JSON_DUMPS({
                        "type": "ack",
                        "server_time_ms": _LAST_VAULT_MUTATION_MS.get(uid),
                    }))
            elif msg.type in (aiohttp.WSMsgType.ERROR, aiohttp.WSMsgType.CLOSE):
                break
    finally:
        if uid in _SYNC_WS_CLIENTS:
            _SYNC_WS_CLIENTS[uid].discard(ws)
    return ws


async def get_sync_vault(request):
    global _LAST_BRIDGE_PULL_TS
    try:
        uid = (request.get("user") or {}).get("id", 1)
        try:
            since_ms = int(request.query.get("since") or 0)
        except (TypeError, ValueError):
            since_ms = 0

        # When running locally, periodically pull & merge from Render Cloud in background (every 6s)
        now_s = time.time()
        if not _is_running_on_cloud_instance() and (now_s - _LAST_BRIDGE_PULL_TS >= 6.0):
            _LAST_BRIDGE_PULL_TS = now_s
            _schedule_auto_cloud_bridge_sync(uid)

        last_mut = max(_GLOBAL_LAST_VAULT_MUTATION_MS, _LAST_VAULT_MUTATION_MS.get(uid, 0))
        if since_ms > 0 and last_mut > 0 and since_ms >= last_mut:
            return json_resp({
                "success": True,
                "unchanged": True,
                "server_time_ms": last_mut,
                "online_devices": _total_online_sync_devices(),
            })
        snap = await asyncio.to_thread(_build_server_vault_snapshot, uid)
        if not _LAST_VAULT_MUTATION_MS.get(uid):
            _LAST_VAULT_MUTATION_MS[uid] = snap["server_time_ms"]
        return json_resp({
            "success": True,
            "online_devices": _total_online_sync_devices(),
            **snap,
        })
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def save_sync_vault(request):
    try:
        uid = (request.get("user") or {}).get("id", 1)
        data = await safe_get_json(request)
        if not isinstance(data, dict):
            return json_resp({"success": False, "error": "JSON object expected"}, 400)
        async with _VAULT_SYNC_LOCK:
            snap = await asyncio.to_thread(_apply_incoming_vault_sync, uid, data)
        sender_cid = (request.headers.get("X-Sync-Client-Id") or data.get("sender_cid") or "").strip()
        _notify_realtime_sync_clients(uid, {"type": "vault_updated", "sender_cid": sender_cid, **snap})

        # Automatic background mirror to Remote Cloud Bridge (e.g. localhost <-> Render)
        remote_url = snap.get("remote_bridge_url") or ""
        if remote_url and not data.get("_from_bridge"):
            bridge_pw = await asyncio.to_thread(db.get_setting, "remote_cloud_bridge_pw", "")
            payload_copy = {**snap, "_from_bridge": True}
            asyncio.create_task(_safe_bg_bridge_push(remote_url, payload_copy, bridge_pw, uid))

        return json_resp({
            "success": True,
            "online_devices": _total_online_sync_devices(),
            **snap,
        })
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


def _read_local_tunnel_info_sync() -> dict:
    root_dir = os.path.dirname(os.path.abspath(__file__))
    tjson = os.path.join(root_dir, "online_tunnel.json")
    cf_exe = os.path.join(root_dir, "tools", "cloudflared.exe")
    tunnel_url = ""
    if os.path.exists(tjson):
        try:
            with open(tjson, encoding="utf-8") as f:
                tdata = json.load(f)
            tunnel_url = str(tdata.get("public_url") or "").strip().rstrip("/")
        except Exception:
            tunnel_url = ""
    return {
        "tunnel_url": tunnel_url,
        "has_cloudflared": os.path.exists(cf_exe),
        "cf_exe": cf_exe,
        "tjson": tjson,
        "cf_log": os.path.join(root_dir, "cloudflared.log"),
    }


async def _probe_public_url_health(url: str, timeout_sec: float = 2.6) -> bool:
    if not url or not url.startswith("https://"):
        return False
    try:
        timeout = aiohttp.ClientTimeout(total=timeout_sec)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(f"{url.rstrip('/')}/healthz") as resp:
                return resp.status == 200
    except Exception:
        return False


async def api_online_info_handler(request):
    info = await asyncio.to_thread(_read_local_tunnel_info_sync)
    host = (request.host or "").lower()
    is_local_host = any(h in host for h in ("localhost", "127.0.0.1", "0.0.0.0", "192.168.", "10.", "172."))
    tunnel_url = info["tunnel_url"]
    tunnel_live = await _probe_public_url_health(tunnel_url, 2.2) if (is_local_host and tunnel_url) else False
    lan_ip = await asyncio.to_thread(get_lan_ip)
    return json_resp({
        "success": True,
        "render_url": _DEFAULT_RENDER_ONLINE_URL,
        "tunnel_url": tunnel_url if tunnel_live else "",
        "tunnel_active": tunnel_live,
        "can_start_tunnel": bool(is_local_host and info["has_cloudflared"]),
        "lan_url": f"http://{lan_ip}:{PORT}" if is_local_host else "",
        "is_local_origin": is_local_host,
        "current_origin": f"{'https' if _is_https(request) else 'http'}://{request.host}",
    })


async def api_online_start_handler(request):
    """Khởi chạy ngay đường hầm HTTPS công khai (Cloudflare Quick Tunnel) từ máy chủ nội bộ."""
    host = (request.host or "").lower()
    if not any(h in host for h in ("localhost", "127.0.0.1", "0.0.0.0", "192.168.", "10.", "172.")):
        return json_resp({
            "success": True,
            "tunnel_url": f"https://{request.host}",
            "render_url": _DEFAULT_RENDER_ONLINE_URL,
            "tunnel_active": True,
            "message": "Bạn đang truy cập trực tiếp trên máy chủ Online!",
        })

    async with _CLOUDFLARED_PROC_LOCK:
        info = await asyncio.to_thread(_read_local_tunnel_info_sync)
        if info["tunnel_url"] and await _probe_public_url_health(info["tunnel_url"], 2.5):
            return json_resp({
                "success": True,
                "tunnel_url": info["tunnel_url"],
                "render_url": _DEFAULT_RENDER_ONLINE_URL,
                "tunnel_active": True,
                "message": "Đường truyền Online đang hoạt động ổn định!",
            })
        if not info["has_cloudflared"]:
            return json_resp({
                "success": True,
                "tunnel_url": "",
                "render_url": _DEFAULT_RENDER_ONLINE_URL,
                "tunnel_active": False,
                "message": f"Dùng trực tiếp bản Cloud 24/7 tại {_DEFAULT_RENDER_ONLINE_URL}",
            })

        def _spawn_cf():
            import subprocess
            creationflags = 0
            if os.name == "nt":
                creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000) | getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
            log_f = open(info["cf_log"], "w", encoding="utf-8", errors="ignore")
            subprocess.Popen(
                [info["cf_exe"], "tunnel", "--url", f"http://127.0.0.1:{PORT}", "--no-autoupdate"],
                stdout=log_f,
                stderr=subprocess.STDOUT,
                creationflags=creationflags,
                close_fds=False,
            )

        await asyncio.to_thread(_spawn_cf)
        url_pattern = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")
        found_url = ""
        for _ in range(28):
            await asyncio.sleep(0.35)
            try:
                with open(info["cf_log"], encoding="utf-8", errors="ignore") as f:
                    txt = f.read()
                m = url_pattern.search(txt)
                if m:
                    found_url = m.group(0)
                    break
            except Exception:
                pass

        if found_url:
            def _save_tjson():
                with open(info["tjson"], "w", encoding="utf-8") as f:
                    json.dump({
                        "public_url": found_url,
                        "permanent_gateway_url": "https://ntfy.sh/unimaster_ctump_5292",
                        "updated_at": time.time(),
                    }, f, indent=2)
            await asyncio.to_thread(_save_tjson)
            return json_resp({
                "success": True,
                "tunnel_url": found_url,
                "render_url": _DEFAULT_RENDER_ONLINE_URL,
                "tunnel_active": True,
                "message": f"🌐 Đã mở cổng Online thành công: {found_url}",
            })

        return json_resp({
            "success": False,
            "render_url": _DEFAULT_RENDER_ONLINE_URL,
            "error": f"Đang khởi tạo đường hầm... Bạn có thể mở ngay Cloud 24/7: {_DEFAULT_RENDER_ONLINE_URL}",
        })


async def _safe_bg_bridge_push(remote_url: str, payload: dict, bridge_pw: str, uid: int):
    try:
        res = await _push_or_pull_remote_bridge(remote_url, payload, bridge_pw)
        if not res.get("synced") and any(code in str(res.get("error") or "") for code in ("500", "502", "503", "504", "timeout")):
            await asyncio.sleep(3.0)
            res = await _push_or_pull_remote_bridge(remote_url, payload, bridge_pw)
        if res.get("synced") and isinstance(res.get("remote"), dict):
            rem = res["remote"]
            if rem.get("drafts") or rem.get("user_state") or rem.get("exam_results"):
                async with _VAULT_SYNC_LOCK:
                    merged_snap = await asyncio.to_thread(_apply_incoming_vault_sync, uid, {**rem, "_from_bridge": True})
                _notify_realtime_sync_clients(uid, {"type": "vault_updated", "sender_cid": "cloud_bridge", **merged_snap})
    except Exception:
        pass


async def _cloud_bridge_keeper_loop():
    await asyncio.sleep(4.0)
    while True:
        try:
            remote_url = await asyncio.to_thread(_get_effective_remote_bridge_url)
            if remote_url:
                bridge_pw = await asyncio.to_thread(db.get_setting, "remote_cloud_bridge_pw", "")
                snap = await asyncio.to_thread(_build_server_vault_snapshot, 1)
                await _safe_bg_bridge_push(remote_url, {**snap, "_from_bridge": True}, bridge_pw, 1)
        except asyncio.CancelledError:
            break
        except Exception:
            pass
        await asyncio.sleep(180.0)


async def _start_cloud_bridge_keeper(_app):
    if not _is_running_on_cloud_instance():
        _app["_cloud_bridge_keeper_task"] = asyncio.create_task(_cloud_bridge_keeper_loop())


async def _stop_cloud_bridge_keeper(_app):
    t = _app.get("_cloud_bridge_keeper_task")
    if t:
        t.cancel()


async def sync_remote_bridge_handler(request):
    try:
        uid = (request.get("user") or {}).get("id", 1)
        data = await safe_get_json(request)
        raw_url = str(data.get("remote_url") or "").strip()
        bridge_pw = str(data.get("password") or "").strip()

        if data.get("clear"):
            await asyncio.to_thread(db.set_setting, "remote_cloud_bridge_url", "")
            await asyncio.to_thread(db.set_setting, "remote_cloud_bridge_pw", "")
            await asyncio.to_thread(db.set_setting, "remote_cloud_bridge_disabled", "1")
            return json_resp({"success": True, "remote_bridge_url": "", "message": "Đã ngắt cầu nối Cloud."})

        await asyncio.to_thread(db.set_setting, "remote_cloud_bridge_disabled", "0")
        clean_url = _validate_public_bridge_url(raw_url) if raw_url else await asyncio.to_thread(_get_effective_remote_bridge_url)
        if not clean_url:
            return json_resp({"success": False, "error": "Hãy nhập địa chỉ https:// của máy chủ Render."}, 400)

        await asyncio.to_thread(db.set_setting, "remote_cloud_bridge_url", clean_url)
        if bridge_pw:
            await asyncio.to_thread(db.set_setting, "remote_cloud_bridge_pw", bridge_pw)
        else:
            bridge_pw = await asyncio.to_thread(db.get_setting, "remote_cloud_bridge_pw", "")

        local_snap = await asyncio.to_thread(_build_server_vault_snapshot, uid)
        res = await _push_or_pull_remote_bridge(clean_url, {**local_snap, "_from_bridge": True}, bridge_pw)
        if not res.get("synced"):
            return json_resp({"success": False, "error": res.get("error") or "Không thể đồng bộ tới Cloud."}, 400)

        async with _VAULT_SYNC_LOCK:
            merged_snap = await asyncio.to_thread(_apply_incoming_vault_sync, uid, {**(res.get("remote") or {}), "_from_bridge": True})
        _notify_realtime_sync_clients(uid, {"type": "vault_updated", "sender_cid": "cloud_bridge", **merged_snap})
        return json_resp({
            "success": True,
            "remote_bridge_url": clean_url,
            "message": f"Đã đồng bộ 2 chiều thành công với {clean_url}!",
            **merged_snap,
        })
    except ValueError as ve:
        return json_resp({"success": False, "error": str(ve)}, 400)
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


def _image_url_to_base64(img_url: str, cache: dict) -> str:
    if not img_url or not img_url.startswith("/static/"):
        return img_url
    if img_url in cache:
        return cache[img_url]
    try:
        import base64
        base_dir = os.path.dirname(os.path.abspath(__file__))
        rel = img_url.lstrip("/").replace("/", os.sep)
        abs_p = os.path.join(base_dir, rel)
        if os.path.exists(abs_p):
            ext = os.path.splitext(abs_p)[1].lower()
            mime = {".png": "image/png", ".webp": "image/webp", ".gif": "image/gif"}.get(ext, "image/jpeg")
            with open(abs_p, "rb") as f:
                b64 = base64.b64encode(f.read()).decode("ascii")
            data_uri = f"data:{mime};base64,{b64}"
            cache[img_url] = data_uri
            return data_uri
    except Exception:
        pass
    return img_url


def build_full_snapshot(include_api_key=False, embed_images_base64=False):
    subjects = db.get_all_subjects()
    questions_by_sub = {}
    exercises_by_sub = {}
    flashcards_by_sub = {}
    img_cache = {}
    for s in subjects:
        sid = str(s["id"])
        q_list = db.get_questions_by_subject(s["id"])
        if embed_images_base64:
            enriched = []
            for q in q_list:
                q_copy = dict(q)
                if q_copy.get("image_url"):
                    q_copy["image_url"] = _image_url_to_base64(q_copy["image_url"], img_cache)
                enriched.append(q_copy)
            questions_by_sub[sid] = enriched
        else:
            questions_by_sub[sid] = q_list
        exercises_by_sub[sid] = db.get_exercises_by_subject(s["id"])
        flashcards_by_sub[sid] = db.get_flashcards_by_subject(s["id"])

    raw_state = db.get_setting("user_sync_state", "{}")
    try:
        user_state = json.loads(raw_state) if raw_state else {}
        if isinstance(user_state, dict):
            for secret_k in ("gemini_api_key", "gemini_api_keys", "gemini_api_keys_pool", "openai_api_key"):
                user_state.pop(secret_k, None)
    except Exception:
        user_state = {}

    snap = {
        "version": "46.0",
        "subjects": subjects,
        "questions_by_subject": questions_by_sub,
        "exercises_by_subject": exercises_by_sub,
        "flashcards_by_subject": flashcards_by_sub,
        "essay_prompts": db.get_essay_prompts(),
        "stats": db.get_stats(),
        "user_state": user_state,
        "image_base64_map": img_cache,
        "ai_keys_secured_on_server": True,
        "ai_key_count": len(ai.get_api_keys_pool()),
    }
    return snap


async def get_offline_snapshot(request):
    """Trả về gói dữ liệu đầy đủ (kèm ảnh Base64, không bao giờ gắn API key thô) để trình duyệt lưu vào IndexedDB chạy khi tắt PC"""
    snap = await asyncio.to_thread(build_full_snapshot, include_api_key=False, embed_images_base64=True)
    return json_resp({"success": True, "snapshot": snap})


async def export_backup(request):
    def _build():
        snap = build_full_snapshot(include_api_key=False)
        return json.dumps(snap, ensure_ascii=False, indent=2)

    body = await asyncio.to_thread(_build)
    return web.Response(
        text=body,
        content_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="UniMaster_Backup.json"'},
    )


async def import_backup(request):
    auth_err = _require_admin_if_auth(request)
    if auth_err:
        return auth_err
    try:
        data = await safe_get_json(request)

        def _do_import():
            if "user_state" in data and isinstance(data["user_state"], dict):
                db.set_setting("user_sync_state", json.dumps(data["user_state"], ensure_ascii=False))

            existing_codes = {s["code"]: s["id"] for s in db.get_all_subjects()}
            imported_q = 0
            for s in data.get("subjects", []):
                code = s.get("code", "")
                old_sid = str(s.get("id", ""))
                if code and code not in existing_codes:
                    new_sid = db.add_subject(code, s.get("name", code), s.get("icon", "📘"), s.get("category", ""), s.get("description", ""))
                    existing_codes[code] = new_sid
                    for q in data.get("questions_by_subject", {}).get(old_sid, []):
                        db.add_question(
                            new_sid, q.get("question_text", ""), q.get("option_a", ""), q.get("option_b", ""),
                            q.get("option_c", ""), q.get("option_d", ""), q.get("correct_option", "A"),
                            q.get("explanation", ""), q.get("difficulty", "medium"), q.get("q_type", "mcq"),
                            q.get("code_snippet", "")
                        )
                        imported_q += 1
            return imported_q

        imported_q = await asyncio.to_thread(_do_import)
        _invalidate_hot_cache(None)
        return json_resp({"success": True, "imported_questions": imported_q, "message": "Đã khôi phục dữ liệu thành công!"})
    except Exception as e:
        print(f"⚠️ import_backup error: {e}")
        return json_resp({"success": False, "error": "Không thể khôi phục dữ liệu từ tệp sao lưu."}, 500)


async def admin_upload_backup(request):
    """Nhận file .db từ Admin để khôi phục dữ liệu an toàn (kiểm tra SQLite magic header + giới hạn 50MB)."""
    user_info = request.get("user", {})
    if user_info.get("role") != "admin":
        return json_resp({"success": False, "error": "Chỉ Quản trị viên mới có quyền tải lên cơ sở dữ liệu."}, 403)

    reader = await request.multipart()
    field = await reader.next()
    if not field or field.name != 'file':
        return json_resp({"success": False, "error": "Không tìm thấy file tải lên."}, 400)

    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp_path = tmp.name
    tmp.close()
    max_db_bytes = 50 * 1024 * 1024
    try:
        total_written = 0
        header_buf = b""
        with open(tmp_path, 'wb') as f:
            while True:
                chunk = await field.read_chunk()
                if not chunk:
                    break
                if len(header_buf) < 16:
                    header_buf += chunk[: 16 - len(header_buf)]
                total_written += len(chunk)
                if total_written > max_db_bytes:
                    _SECURITY_TELEMETRY["upload_blocked"] += 1
                    return json_resp({"success": False, "error": "File cơ sở dữ liệu vượt quá giới hạn an toàn 50MB."}, 413)
                f.write(chunk)

        if not header_buf.startswith(b"SQLite format 3\x00"):
            _SECURITY_TELEMETRY["upload_blocked"] += 1
            return json_resp({"success": False, "error": "Tệp tải lên không phải cơ sở dữ liệu SQLite hợp lệ."}, 400)

        def _verify_and_restore():
            conn = sqlite3.connect(tmp_path)
            cur = conn.cursor()
            cur.execute("PRAGMA integrity_check;")
            res = cur.fetchone()
            conn.close()
            if not res or res[0] != "ok":
                return False, f"File SQLite không hợp lệ hoặc bị hỏng ({res[0] if res else 'unknown'})."
            target_conn = sqlite3.connect(db.DB_PATH)
            source_conn = sqlite3.connect(tmp_path)
            source_conn.backup(target_conn)
            target_conn.close()
            source_conn.close()
            db.init_db()
            return True, ""

        ok, err_msg = await asyncio.to_thread(_verify_and_restore)
        if not ok:
            return json_resp({"success": False, "error": err_msg}, 400)
        _invalidate_hot_cache(None)
        _SESSION_VER_CACHE.clear()
        return json_resp({"success": True, "message": "Đã khôi phục cơ sở dữ liệu thành công!"})
    except Exception as e:
        print(f"⚠️ admin_upload_backup error: {e}")
        return json_resp({"success": False, "error": "Lỗi khi khôi phục cơ sở dữ liệu."}, 500)
    finally:
        try:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
        except OSError:
            pass


async def admin_download_backup(request):
    """Cho phép Admin tải về file .db hiện tại với dữ liệu nhất quán."""
    user_info = request.get("user", {})
    if user_info.get("role") != "admin":
        return json_resp({"success": False, "error": "Chỉ Quản trị viên mới có quyền tải về."}, 403)

    if not os.path.exists(db.DB_PATH):
        return json_resp({"success": False, "error": "Không tìm thấy file dữ liệu."}, 404)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

    def _snapshot_db_bytes():
        tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        tmp_path = tmp.name
        tmp.close()
        try:
            src = sqlite3.connect(db.DB_PATH)
            dst = sqlite3.connect(tmp_path)
            src.backup(dst)
            src.close()
            dst.close()
            with open(tmp_path, "rb") as f:
                return f.read()
        finally:
            try:
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)
            except OSError:
                pass

    content = await asyncio.to_thread(_snapshot_db_bytes)
    return web.Response(
        body=content,
        content_type="application/x-sqlite3",
        headers={"Content-Disposition": f'attachment; filename="unimaster-{stamp}.db"'},
    )


def generate_standalone_html_string() -> str:
    with open(os.path.join(STATIC_DIR, "index.html"), encoding="utf-8") as f:
        html = f.read()
    with open(os.path.join(STATIC_DIR, "style.css"), encoding="utf-8") as f:
        css = f.read()
    with open(os.path.join(STATIC_DIR, "app.js"), encoding="utf-8") as f:
        js = f.read()

    snap = build_full_snapshot(include_api_key=False, embed_images_base64=True)
    snap["user_state"] = {}
    snap["ai_key_count"] = 0
    snap_json = json.dumps(snap, ensure_ascii=False).replace("</script>", "<\\/script>")

    html = re.sub(
        r'<link\s+rel="stylesheet"\s+href="/static/style\.css[^"]*"\s*/?>',
        lambda _: f"<style>\n{css}\n</style>",
        html
    )
    html = re.sub(
        r'<link\s+rel="stylesheet"\s+href="/static/minimal\.css[^"]*"\s*/?>',
        "",
        html
    )
    # Proxy AI: chỉ nhúng URL công khai của Worker, KHÔNG nhúng key.
    # Đặt biến môi trường AI_PROXY_URL khi build (vd. trên GitHub Actions) để bản online dùng sẵn proxy.
    proxy_url = (os.environ.get("AI_PROXY_URL") or "").strip().rstrip("/")
    proxy_snippet = ""
    if proxy_url:
        if not re.match(r"^https?://", proxy_url):
            raise ValueError("AI_PROXY_URL phải bắt đầu bằng http:// hoặc https://")
        proxy_snippet = f'<script>window.__UNIMASTER_AI_PROXY__ = {json.dumps(proxy_url)};</script>\n'
    html = re.sub(
        r'<script\s+src="/static/app\.js[^"]*"></script>',
        lambda _: f'<script>window.__UNIMASTER_OFFLINE_DB__ = {snap_json};</script>\n{proxy_snippet}<script>\n{js}\n</script>',
        html
    )
    if re.search(r"(AQ\.Ab[A-Za-z0-9._-]{16,}|AIzaSy[A-Za-z0-9_-]{16,}|sk-[A-Za-z0-9_-]{20,})", html):
        raise ValueError("Security check failed: raw API key detected in standalone HTML output")
    return html


async def export_standalone_html(request):
    """Tạo 1 file HTML siêu độc lập chứa trọn bộ Ngân hàng câu hỏi + Ảnh Base64 + Offline chạy mọi nơi khi TẮT PC"""
    try:
        html = await asyncio.to_thread(generate_standalone_html_string)
        return web.Response(
            text=html,
            content_type="text/html",
            charset="utf-8",
            headers={"Content-Disposition": 'attachment; filename="UniMaster_Chay_Moi_Noi_Khong_Can_PC.html"'},
        )
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def pwa_manifest(request):
    manifest = {
        "name": "UniMaster AI Pro v10.0",
        "short_name": "UniMaster",
        "description": "Hệ thống ôn thi Đại học thông minh tích hợp AI — Chạy mọi nơi kể cả khi tắt PC",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#000000",
        "theme_color": "#7c3aed",
        "icons": [
            {"src": "icon.svg", "sizes": "any", "type": "image/svg+xml", "purpose": "any maskable"}
        ]
    }
    return json_resp(manifest)


async def pwa_icon_svg(request):
    svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
      <defs>
        <linearGradient id="g" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stop-color="#7c3aed"/>
          <stop offset="100%" stop-color="#ec4899"/>
        </linearGradient>
      </defs>
      <rect width="256" height="256" rx="56" fill="url(#g)"/>
      <text x="128" y="172" font-family="Arial,sans-serif" font-size="136" font-weight="900" text-anchor="middle" fill="#ffffff">U</text>
    </svg>"""
    return web.Response(text=svg, content_type="image/svg+xml")


async def pwa_sw(request):
    sw_code = """
    const CACHE_NAME = 'unimaster-pwa-v72-0';
    const CORE_ASSETS = [
      '/static/style.css?v=56.4',
      '/static/minimal.css?v=54.1',
      '/static/app.js?v=56.5',
      '/manifest.json',
      '/icon.svg'
    ];
    self.addEventListener('install', (e) => {
      e.waitUntil(
        caches.open(CACHE_NAME).then((cache) => cache.addAll(CORE_ASSETS)).catch(() => {})
      );
      self.skipWaiting();
    });
    self.addEventListener('activate', (e) => {
      e.waitUntil(
        caches.keys().then((keys) => Promise.all(
          keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k))
        )).then(() => self.clients.claim())
      );
    });
    self.addEventListener('fetch', (e) => {
      if (e.request.method !== 'GET') return;
      const url = new URL(e.request.url);
      if (url.pathname.startsWith('/api/') || url.pathname.startsWith('/ws/') || url.pathname === '/login' || url.pathname === '/logout') {
        return;
      }
      e.respondWith(
        fetch(e.request)
          .then((resp) => {
            if (resp && resp.status === 200 && !resp.redirected && url.pathname.startsWith('/static/')) {
              const clone = resp.clone();
              caches.open(CACHE_NAME).then((c) => c.put(e.request, clone)).catch(() => {});
            }
            return resp;
          })
          .catch(() => caches.match(e.request))
      );
    });
    """
    return web.Response(text=sw_code, content_type="application/javascript")


# ==========================================
# App Factory & Routes
# ==========================================

# =========================================================================
# MODULE 1 & 2 & 3: CODE RUNNER, ESSAY GRADER & TIMED EXAM HANDLERS
# =========================================================================
async def api_code_run(request):
    try:
        data = await safe_get_json(request)
        lang = data.get("language", "cpp")
        code = data.get("code", "")
        inp = data.get("input_data")
        if inp is None:
            inp = data.get("input", data.get("stdin", ""))
        res = await code_engine.execute_code(lang, code, str(inp or ""))
        return json_resp(res)
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)

async def api_code_test(request):
    try:
        data = await safe_get_json(request)
        ex_id = int(data.get("exercise_id", 0))
        lang = data.get("language", "cpp")
        code = data.get("code", "")
        raw_sid = data.get("subject_id")
        try:
            sid = int(raw_sid) if raw_sid is not None else None
        except (TypeError, ValueError):
            sid = None
        res = await code_engine.test_code_against_cases(ex_id, lang, code, subject_id=sid)
        return json_resp(res)
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)

async def api_code_ai_review(request):
    try:
        data = await safe_get_json(request)
        title = data.get("title", "")
        problem = data.get("problem", "")
        code = data.get("code", "")
        lang = data.get("language", "cpp")
        res = await code_engine.ai_review_code_advanced(title, problem, code, lang)
        return json_resp({"success": True, "review": res})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)

async def api_code_fix_and_upgrade(request):
    try:
        data = await safe_get_json(request)
        code = data.get("code", "")
        lang = data.get("language", "csharp")
        # Frontend gui "problem_title" (khong phai "title") -> phai doc ca 2 key.
        title = data.get("problem_title") or data.get("title", "")
        # Frontend gui "current_error" -> truoc day server chi doc "error",
        # nen AI KHONG BAO GIO nhan duoc loi compile/test can sua.
        error = data.get("current_error") or data.get("error", "")
        res = await code_engine.fix_and_upgrade_code(code, lang, problem_title=title, current_error=error)
        return json_resp(res)
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def api_code_suggest(request):
    try:
        data = await safe_get_json(request)
        code = data.get("code", "")
        lang = data.get("language", "csharp")
        line = int(data.get("line", data.get("line_number", 1)))
        col = int(data.get("column", 1))
        title = data.get("problem_title", data.get("title", ""))
        res = await code_engine.ai_suggest_next_code(code, lang, line_number=line, column=col, problem_title=title)
        inner = res.get("data", {}) if isinstance(res, dict) else {}
        sug_text = inner.get("suggestion", "")
        expl_text = inner.get("explanation", "")
        return json_resp({
            "ok": True,
            "success": True,
            "suggestion": sug_text,
            "explanation": expl_text,
            "data": inner
        })
    except Exception as e:
        return json_resp({"ok": False, "success": False, "error": str(e)}, 500)

async def api_code_inspect_line(request):
    try:
        data = await safe_get_json(request)
        code = data.get("code", "")
        lang = data.get("language", "csharp")
        raw_line_num = data.get("line_number")
        raw_line = data.get("line")
        line = 1
        if raw_line_num is not None and str(raw_line_num).strip().lstrip("-").isdigit():
            line = max(1, int(str(raw_line_num).strip()))
            if isinstance(raw_line, str) and not raw_line.strip().isdigit() and not code.strip():
                code = raw_line
        elif raw_line is not None and str(raw_line).strip().lstrip("-").isdigit():
            line = max(1, int(str(raw_line).strip()))
        elif isinstance(raw_line, str) and raw_line.strip() and not code.strip():
            code = raw_line
            line = 1
        action = data.get("action", "explain")
        title = data.get("problem_title", data.get("title", ""))
        error = data.get("current_error", data.get("error", ""))
        res = await code_engine.ai_inspect_line(code, lang, line_number=line, action=action, problem_title=title, current_error=error)
        inner = res.get("data", {}) if isinstance(res, dict) else {}
        return json_resp({
            "ok": True,
            "success": True,
            "line_number": line,
            "target_line_text": inner.get("target_code", inner.get("target_line_text", "")),
            "explanation": inner.get("detailed_explanation", inner.get("explanation", "")),
            "patched_line": inner.get("fixed_line", inner.get("patched_line", "")),
            "patched_code": inner.get("full_fixed_code", inner.get("patched_code", "")),
            "learning_points": inner.get("learning_points", []),
            "quick_tip": inner.get("quick_tip", ""),
            "data": inner
        })
    except Exception as e:
        return json_resp({"ok": False, "success": False, "error": str(e)}, 500)

async def api_get_essay_prompts(request):
    try:
        sid = request.query.get("subject_id")
        subject_id = int(sid) if sid and sid.isdigit() else None
        prompts = db.get_essay_prompts(subject_id)
        return json_resp({"success": True, "prompts": prompts})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)

async def api_grade_essay_advanced(request):
    try:
        data = await safe_get_json(request)
        prompt_id = data.get("prompt_id", "")
        student_answer = data.get("student_answer", "")
        question_text = data.get("question_text", "")
        rubric = data.get("rubric", {})
        res = await code_engine.grade_essay_advanced(prompt_id, student_answer, question_text, json.dumps(rubric) if isinstance(rubric, dict) else str(rubric))
        return json_resp({"success": True, "result": res})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)

async def api_timed_exam_start(request):
    try:
        sid = int(request.query.get("subject_id", 5))
        count = int(request.query.get("count", 40))
        duration = int(request.query.get("duration", 60))
        res = await asyncio.to_thread(code_engine.start_timed_exam, sid, count=count, duration_minutes=duration)
        return json_resp(res)
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def api_timed_exam_submit(request):
    try:
        data = await safe_get_json(request)
        sid = int(data.get("subject_id", 5))
        answers = data.get("answers", {})
        time_spent = int(data.get("time_spent_seconds", 0))
        draft_key = str(data.get("draft_key") or "").strip()
        user_info = request.get("user") or {"id": 1}
        user_id = user_info.get("id", 1)
        acc_id = _extract_account_id(request, data)

        def _submit():
            out = code_engine.submit_timed_exam(sid, answers, time_spent, user_id=user_id)
            if draft_key:
                out["draft_cleared"] = db.delete_study_progress(acc_id, draft_key)
            return out

        res = await asyncio.to_thread(_submit)
        return json_resp(res)
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


# =========================================================================
# UNIMASTER v15.0 SPECIAL EXAM HANDLERS
# =========================================================================
async def api_validate_oop_structure(request):
    try:
        data = await safe_get_json(request)
        code = data.get("code", "")
        req = data.get("requirements", {})
        res = await asyncio.to_thread(code_engine.validate_csharp_oop_structure, code, req)
        return json_resp(res)
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def api_exam_shuffle(request):
    try:
        sid = int(request.query.get("subject_id", 5))
        count = int(request.query.get("count", 40))

        def _shuffle():
            all_qs = db.get_questions_by_subject(sid)
            selected = random.sample(all_qs, count) if len(all_qs) > count else all_qs
            return code_engine.fisher_yates_shuffle_exam(selected)

        shuffled = await asyncio.to_thread(_shuffle)
        return json_resp({"success": True, "questions": shuffled})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def api_sm2_review(request):
    try:
        data = await safe_get_json(request)
        card_id = int(data.get("card_id", 0))
        rating = data.get("rating", "good")
        res = await asyncio.to_thread(code_engine.calculate_sm2, card_id, rating)
        return json_resp(res)
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)


async def api_sm2_due_today(request):
    try:
        sid = request.query.get("subject_id")
        subject_id = int(sid) if sid and sid.isdigit() else None

        def _due():
            conn = db.get_connection()
            try:
                c = conn.cursor()
                if subject_id:
                    c.execute(
                        """
                        SELECT * FROM flashcards
                        WHERE subject_id = ? AND (next_review <= datetime('now') OR next_review IS NULL OR next_review = '')
                        ORDER BY interval_days ASC LIMIT 150
                        """,
                        (subject_id,),
                    )
                else:
                    c.execute(
                        """
                        SELECT * FROM flashcards
                        WHERE next_review <= datetime('now') OR next_review IS NULL OR next_review = ''
                        ORDER BY interval_days ASC LIMIT 150
                        """
                    )
                return [dict(r) for r in c.fetchall()]
            finally:
                conn.close()

        rows = await asyncio.to_thread(_due)
        return json_resp({"success": True, "count": len(rows), "cards": rows})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)

async def api_validate_essay_steps(request):
    try:
        data = await safe_get_json(request)
        q_text = data.get("question_text", "")
        proof = data.get("student_proof", "")
        topic = data.get("topic", "Toán Rời Rạc")
        res = await code_engine.validate_essay_step_by_step(q_text, proof, topic)
        return json_resp({"success": True, "validation": res})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)

async def api_rubber_duck(request):
    try:
        data = await safe_get_json(request)
        code = data.get("code", "")
        lang = data.get("language", "csharp")
        err = data.get("error_trace", "")
        reply = await code_engine.rubber_duck_critique(code, lang, err)
        return json_resp({"success": True, "reply": reply})
    except Exception as e:
        print(f"⚠️ API error: {e}")
        return json_resp({"success": False, "error": "Máy chủ đang bận, vui lòng thử lại sau giây lát."}, 500)

async def _telegram_backup_once():
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_BACKUP_CHAT_ID", "").strip()
    if not token or not chat_id or not os.path.exists(db.DB_PATH):
        return False
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    try:
        source = sqlite3.connect(db.DB_PATH)
        target = sqlite3.connect(tmp.name)
        source.backup(target)
        target.close(); source.close()
        with open(tmp.name, "rb") as backup:
            form = aiohttp.FormData()
            form.add_field("chat_id", chat_id)
            form.add_field("document", backup, filename=f"unimaster-{stamp}.db", content_type="application/octet-stream")
            async with aiohttp.ClientSession() as session:
                async with session.post(f"https://api.telegram.org/bot{token}/sendDocument", data=form, timeout=60) as response:
                    return response.status == 200
    finally:
        try: os.unlink(tmp.name)
        except OSError: pass

async def _telegram_backup_loop():
    hours = max(1, int(os.environ.get("TELEGRAM_BACKUP_INTERVAL_HOURS", "24")))
    while True:
        try:
            await _telegram_backup_once()
        except Exception as exc:
            print(f"⚠️ Telegram backup failed: {exc}")
        await asyncio.sleep(hours * 3600)


# ------------------------------------------------------------------------------
# UNIMASTER AI v41.0 — VIVA VOCE, FEYNMAN STUDIO, MINDMAP & UML/MEMORY ANALYZER
# ------------------------------------------------------------------------------

VIVA_QUESTION_BANK = {
    "biochem": [
        {
            "id": "viva_bio_1",
            "topic": "Chu trình Krebs & Chuỗi hô hấp tế bào",
            "question": "Tại sao chu trình Krebs được gọi là con đường chuyển hóa lưỡng dụng (amphibolic pathway)? Nếu thiếu hụt vitamin B1 (Thiamin), những enzyme nào bị đình trệ và hậu quả lâm sàng là gì?",
            "keywords": ["dị hóa", "đồng hóa", "pyruvate dehydrogenase", "alpha-ketoglutarate dehydrogenase", "TPP", "nhiễm toan lactic", "ATP"],
            "model_answer": "Chu trình Krebs là con đường lưỡng dụng vì vừa đóng vai trò DỊ HÓA (oxy hóa Acetyl-CoA tạo NADH, FADH2, GTP để sinh năng lượng) vừa đóng vai trò ĐỒNG HÓA (cung cấp các chất trung gian như Citrate tổng hợp acid béo, alpha-Ketoglutarate và Oxaloacetate tổng hợp acid amin, Succinyl-CoA tổng hợp Heme). Khi thiếu Vitamin B1 (tiền chất của coenzyme TPP - Thiamin pyrophosphate), hai phức hợp enzyme khử carboxyl oxy hóa là Pyruvate dehydrogenase và alpha-Ketoglutarate dehydrogenase bị ức chế, dẫn đến ứ đọng Pyruvate chuyển thành Lactate gây nhiễm toan lactic và thiếu hụt ATP nghiêm trọng ở mô thần kinh, cơ tim (bệnh Beri-beri).",
            "follow_up": "Nếu tế bào lấy quá nhiều Oxaloacetate ra khỏi chu trình Krebs để tân tạo đường (Gluconeogenesis), phản ứng bù (anaplerotic reaction) quan trọng nhất để nạp lại Oxaloacetate là phản ứng nào và do enzyme gì xúc tác?"
        },
        {
            "id": "viva_bio_2",
            "topic": "Động học Enzyme & Chất ức chế",
            "question": "Hãy phân biệt cơ chế của chất ức chế cạnh tranh (Competitive) và ức chế không cạnh tranh (Non-competitive) dựa trên giá trị Km, Vmax và đồ thị nghịch đảo kép Lineweaver-Burk.",
            "keywords": ["Km", "Vmax", "trung tâm hoạt động", "dị lập thể", "Lineweaver-Burk", "tăng Km", "giảm Vmax"],
            "model_answer": "1) Ức chế cạnh tranh: Chất ức chế có cấu trúc giống cơ chất, gắn thuận nghịch vào trung tâm hoạt động của enzyme tự do (E). Khi tăng nồng độ cơ chất [S] thật cao có thể đẩy chất ức chế ra, nên Vmax KHÔNG ĐỔI nhưng Km biểu kiến TĂNG (giảm ái lực). Trên đồ thị Lineweaver-Burk, các đường thẳng cắt nhau trên trục tung (1/Vmax). 2) Ức chế không cạnh tranh: Chất ức chế gắn vào vị trí dị lập thể trên cả E và phức hợp ES, làm bất hoạt xúc tác mà không cản cơ chất gắn vào, do đó Km KHÔNG ĐỔI nhưng Vmax biểu kiến GIẢM. Trên đồ thị Lineweaver-Burk, các đường thẳng cắt nhau trên trục hoành (-1/Km).",
            "follow_up": "Ứng dụng lâm sàng: Khi bệnh nhân ngộ độc Methanol, tại sao truyền Ethanol tĩnh mạch lại cứu sống được bệnh nhân khỏi mù lòa và toan chuyển hóa?"
        },
        {
            "id": "viva_bio_3",
            "topic": "Chuyển hóa Bilirubin & Vàng da",
            "question": "Trên lâm sàng, làm thế nào để phân biệt vàng da trước gan (tan máu), vàng da tại gan và vàng da sau gan (tắc mật) dựa vào Bilirubin tự do, Bilirubin liên hợp, Urobilinogen nước tiểu và Stercobilin phân?",
            "keywords": ["tự do", "gián tiếp", "liên hợp", "trực tiếp", "UDP-glucuronyl transferase", "urobilinogen", "phân bạc màu"],
            "model_answer": "- Trước gan (Tan máu): Tăng mạnh Bilirubin tự do (gián tiếp) trong máu (không qua được cầu thận nên nước tiểu không có bilirubin), tăng Urobilinogen nước tiểu và tăng Stercobilin làm phân sẫm màu.\n- Tại gan (Viêm gan): Tăng cả Bilirubin tự do (do giảm bắt giữ/liên hợp) và Bilirubin liên hợp (do tổn thương tiểu quản mật tràn vào máu), nước tiểu sậm màu (có Bilirubin liên hợp).\n- Sau gan (Tắc mật hoàn toàn): Tăng cao Bilirubin liên hợp (trực tiếp) tràn vào máu và ra nước tiểu (nước tiểu vàng sậm như nước trà đặc), nhưng mật không xuống ruột được nên Urobilinogen âm tính và phân bạc màu như đất sét.",
            "follow_up": "Tại sao trẻ sơ sinh thiếu tháng rất dễ bị vàng da nhân não (Kernicterus) và liệu pháp chiếu đèn xanh hoạt động theo cơ chế hóa sinh nào?"
        }
    ],
    "csharp_oop": [
        {
            "id": "viva_cs_1",
            "topic": "4 Trụ cột OOP & Đa hình (Polymorphism) trong C#",
            "question": "Sự khác biệt bản chất giữa cơ chế nạp chồng (Method Overloading) và ghi đè (Method Overriding - từ khóa virtual/override) trong C# là gì? Khi nào trình biên dịch quyết định hàm được gọi ở Compile-time và khi nào ở Runtime (V-Table)?",
            "keywords": ["Overloading", "Overriding", "virtual", "override", "Compile-time", "Runtime", "V-Table", "new"],
            "model_answer": "- Overloading (Đa hình tĩnh / Compile-time): Các phương thức cùng tên trong cùng một lớp nhưng khác danh sách tham số (số lượng hoặc kiểu dữ liệu). Trình biên dịch xác định chính xác hàm nào được gọi ngay lúc biên dịch.\n- Overriding (Đa hình động / Runtime): Lớp cha khai báo phương thức với `virtual` hoặc `abstract`, lớp con định nghĩa lại với `override`. Khi gọi qua biến tham chiếu kiểu lớp cha trỏ tới đối tượng lớp con (`HinhHoc h = new HinhTron()`), CLR tra bảng phương thức ảo (Virtual Method Table - V-Table) tại thời điểm chạy (Runtime) để gọi đúng hàm của `HinhTron`.",
            "follow_up": "Nếu ở lớp con ta dùng từ khóa `new` thay vì `override` (Method Hiding), điều gì xảy ra khi gọi phương thức thông qua biến tham chiếu kiểu lớp cha?"
        },
        {
            "id": "viva_cs_2",
            "topic": "Abstract Class vs Interface trong .NET",
            "question": "Trong thiết kế hướng đối tượng C#, khi nào bạn chọn `abstract class` và khi nào chọn `interface`? Một lớp trong C# có thể kế thừa nhiều `abstract class` cùng lúc không và tại sao?",
            "keywords": ["abstract class", "interface", "IS-A", "CAN-DO", "đa kế thừa", "Diamond Problem", "constructor", "field"],
            "model_answer": "- `abstract class` thể hiện quan hệ bản chất 'IS-A' (là một), có thể chứa thuộc tính dữ liệu (fields), hàm khởi tạo (constructor), access modifiers và code dùng chung. C# chỉ cho phép ĐƠN KẾ THỪA lớp (`class`) để tránh bài toán Kim cương (Diamond Problem).\n- `interface` thể hiện bản hợp đồng hành vi 'CAN-DO' (có khả năng làm gì), một lớp có thể thực thi ĐA INTERFACE cùng lúc (VD: `class SinhVien : Nguoi, IComparable, IDisposable`), giúp tách biệt giao diện khỏi cài đặt (Loose Coupling & Dependency Injection).",
            "follow_up": "Nếu một lớp thực thi 2 interface có cùng chữ ký phương thức `void Draw()`, làm thế nào để cài đặt tách biệt hành vi cho từng interface trong C#?"
        },
        {
            "id": "viva_cs_3",
            "topic": "Quản lý bộ nhớ Stack vs Heap & Garbage Collector",
            "question": "Hãy giải thích sự khác biệt giữa Value Type (`struct`, `int`, `double`) và Reference Type (`class`, `string`, `List<T>`) trên bộ nhớ Stack và Managed Heap. Hiện tượng Boxing và Unboxing gây ảnh hưởng hiệu năng như thế nào?",
            "keywords": ["Stack", "Heap", "Value Type", "Reference Type", "Boxing", "Unboxing", "Garbage Collector", "con trỏ"],
            "model_answer": "- Value Type lưu trực tiếp giá trị tại chỗ (thường trên Stack Frame nếu là biến cục bộ), khi gán biến sẽ sao chép toàn bộ giá trị độc lập.\n- Reference Type lưu đối tượng thực sự trên Managed Heap (do Garbage Collector quản lý), còn biến trên Stack chỉ giữ địa chỉ tham chiếu (con trỏ) trỏ tới vùng nhớ Heap.\n- Boxing là quá trình đóng gói một Value Type trên Stack thành một đối tượng `object` cấp phát mới trên Heap (tốn thời gian cấp phát + tăng tải cho GC). Unboxing là ép kiểu ngược từ `object` trên Heap về Value Type trên Stack.",
            "follow_up": "Tại sao kiểu `string` trong C# là Reference Type nhưng lại mang tính bất biến (Immutable), và tại sao nối chuỗi trong vòng lặp lớn nên dùng `StringBuilder`?"
        }
    ],
    "discrete_math": [
        {
            "id": "viva_dm_1",
            "topic": "Đồ thị Euler, Đường đi Hamilton & Cây khung",
            "question": "Phân biệt điều kiện cần và đủ để một đa đồ thị vô hướng liên thông có Chu trình Euler và Đường đi Euler. Tại sao bài toán Chu trình Euler thuộc lớp P còn Chu trình Hamilton thuộc lớp NP-Complete?",
            "keywords": ["bậc chẵn", "bậc lẻ", "Euler", "Hamilton", "NP-Complete", "Hierholzer", "Kruskal", "Prim"],
            "model_answer": "Theo định lý Euler: Đồ thị vô hướng liên thông có Chu trình Euler khi và chỉ khi MỌI ĐỈNH đều có bậc chẵn; có Đường đi Euler (không khép kín) khi và chỉ khi có 0 hoặc ĐÚNG 2 ĐỈNH bậc lẻ. Vì chỉ cần đếm bậc các đỉnh trong thời gian tuyến tính O(V + E), bài toán Euler thuộc lớp P. Ngược lại, Chu trình Hamilton yêu cầu đi qua mỗi ĐỈNH đúng một lần, không có đặc trưng bậc cục bộ đơn giản nên thuộc lớp NP-Complete.",
            "follow_up": "Chứng minh bổ đề bắt tay (Handshaking Lemma): Tại sao trong mọi đồ thị vô hướng, số đỉnh có bậc lẻ luôn là một số chẵn?"
        },
        {
            "id": "viva_dm_2",
            "topic": "Logic Mệnh đề, Hệ đếm & Quan hệ Tương đương",
            "question": "Phát biểu 3 tính chất cần có của một Quan hệ Tương đương (Equivalence Relation) và sự khác biệt cốt lõi so với Quan hệ Thứ tự Bộ phận (Partial Order)?",
            "keywords": ["phản xạ", "đối xứng", "phản đối xứng", "bắc cầu", "lớp tương đương", "Hasse", "phân hoạch"],
            "model_answer": "- Quan hệ R trên tập A là Quan hệ Tương đương nếu thỏa mãn: Phản xạ (aRa), ĐỐI XỨNG (aRb -> bRa) và Bắc cầu (aRb & bRc -> aRc); nó phân hoạch A thành các lớp tương đương rời nhau.\n- Quan hệ Thứ tự Bộ phận (ví dụ quan hệ chia hết hoặc tập con) thay tính Đối xứng bằng PHẢN ĐỐI XỨNG (aRb & bRa -> a = b).",
            "follow_up": "Áp dụng định lý Đếm phần bù và Bao hàm – Loại trừ (Inclusion-Exclusion) cho 3 tập hợp A, B, C như thế nào?"
        }
    ],
    "algorithms": [
        {
            "id": "viva_algo_1",
            "topic": "Thuật toán Dijkstra, Bellman-Ford & Trọng số Âm",
            "question": "Tại sao thuật toán Dijkstra (sử dụng chiến lược Tham lam - Greedy) lại chạy sai khi đồ thị có cạnh trọng số âm, và thuật toán nào giải quyết được bài toán này?",
            "keywords": ["Dijkstra", "trọng số âm", "Greedy", "Bellman-Ford", "chu trình âm", "O(V*E)"],
            "model_answer": "Dijkstra giả định khi đỉnh u có khoảng cách d[u] nhỏ nhất được chốt (visited), không thể có đường đi nào khác qua đỉnh chưa xét làm giảm d[u] (vì mọi cạnh >= 0). Khi có cạnh âm, đường đi vòng ở bước sau có thể giảm tổng trọng số nhỏ hơn đỉnh đã chốt, phá vỡ tính tham lam. Để xử lý cạnh âm và phát hiện chu trình âm, ta dùng Bellman-Ford với độ phức tạp O(V * E).",
            "follow_up": "Nếu cài Dijkstra bằng Binary Heap (PriorityQueue) trên đồ thị thưa E << V^2 thì độ phức tạp là bao nhiêu?"
        },
        {
            "id": "viva_algo_2",
            "topic": "QuickSort vs MergeSort & Cây Cân Bằng AVL",
            "question": "So sánh độ phức tạp thời gian/không gian của QuickSort và MergeSort trong trường hợp trung bình vs xấu nhất. Tại sao cây BST thông thường cần nâng cấp lên cây AVL?",
            "keywords": ["O(n log n)", "O(n^2)", "pivot", "in-place", "O(log n)", "AVL", "xoay cây"],
            "model_answer": "- MergeSort luôn đạt O(n log n) ở mọi trường hợp (tốn O(n) bộ nhớ phụ), ổn định (stable). QuickSort trung bình O(n log n) và O(log n) stack (nhanh thực tế nhờ cache locality), nhưng trường hợp xấu nhất khi chọn pivot lệch đạt O(n^2).\n- Cây BST thông thường khi chèn dãy đã sắp xếp sẽ suy biến thành danh sách liên kết cao O(n), nên cây AVL dùng phép xoay đơn/kép giữ hiệu chiều cao <= 1 để bảo toàn thao tác tìm/chèn/xóa ở O(log n).",
            "follow_up": "Khi cây AVL mất cân bằng dạng Left-Right (L-R), ta thực hiện hai phép xoay nào theo thứ tự nào?"
        }
    ],
    "python": [
        {
            "id": "viva_py_1",
            "topic": "Cấu trúc dữ liệu & Độ phức tạp Big-O trong Python",
            "question": "Tại sao thao tác kiểm tra phần tử `x in my_collection` trên `set` hoặc `dict` trong Python có độ phức tạp trung bình O(1), trong khi trên `list` lại là O(n)? Điều kiện để một đối tượng làm được khóa (key) của `dict` là gì?",
            "keywords": ["Hash Table", "O(1)", "O(n)", "hashable", "immutable", "__hash__", "__eq__", "tuple", "list"],
            "model_answer": "`set` và `dict` trong Python được cài đặt bên dưới bằng Bảng băm (Hash Table). Khi tìm `x`, Python tính hàm băm `hash(x)` để nhảy trực tiếp tới ô nhớ (bucket) trong thời gian O(1), còn `list` là mảng động phải duyệt tuần tự từng phần tử từ đầu đến cuối mất O(n). Để làm key trong `dict` hoặc phần tử trong `set`, đối tượng phải là Hashable (bất biến - Immutable, cài đặt `__hash__()` và `__eq__()`), ví dụ `int`, `str`, `tuple` (chứa các phần tử bất biến), còn `list` hay `dict` là Mutable nên không thể làm key.",
            "follow_up": "Sự khác biệt giữa tham chiếu nông `copy.copy()` (Shallow Copy) và sao chép sâu `copy.deepcopy()` (Deep Copy) với danh sách lồng nhau `[[1, 2], [3, 4]]` là gì?"
        }
    ]
}


async def api_viva_simulator_handler(request):
    try:
        data = await request.json()
    except Exception:
        data = {}

    action = data.get("action", "start")
    domain = data.get("domain", "biochem")
    persona = data.get("persona", "strict_prof")
    difficulty = data.get("difficulty", "medium")
    question_id = data.get("question_id", "")

    domain_alias = {
        "csharp": "csharp_oop",
        "discrete": "discrete_math",
        "toan_rr": "discrete_math",
        "ctdl_gt": "algorithms",
        "ctdl": "algorithms",
        "algo": "algorithms"
    }.get(domain, domain)
    bank = VIVA_QUESTION_BANK.get(domain_alias, VIVA_QUESTION_BANK["biochem"])

    if action in ("start", "next_question"):
        import random
        candidates = [q for q in bank if q["id"] != question_id] or bank
        chosen = random.choice(candidates)
        persona_intro = {
            "strict_prof": "👨‍🏫 [Giáo sư Hội đồng]: Trình bày ngắn gọn, đi thẳng vào bản chất cơ chế và thuật ngữ chuẩn!",
            "socratic_mentor": "🧙‍♂️ [Giảng viên Socratic]: Hãy suy luận từng bước từ nguyên lý gốc nhé, thầy sẽ gợi mở cùng em.",
            "tech_lead": "💻 [Tech Lead / Bác sĩ Nội trú]: Tập trung vào hiệu năng thực tế, xử lý tình huống và các góc khuất (edge cases)!"
        }.get(persona, "👨‍🏫 [Giám khảo AI]: Hãy trả lời câu hỏi vấn đáp dưới đây:")

        return web.json_response({
            "ok": True,
            "question_id": chosen["id"],
            "topic": chosen["topic"],
            "question": chosen["question"],
            "persona_intro": persona_intro,
            "keywords_hint_count": len(chosen["keywords"]),
            "difficulty": difficulty
        })

    user_answer = (data.get("answer") or "").strip()
    question_text = (data.get("question") or "").strip()
    matched_item = next((q for q in bank if q["id"] == question_id or q["question"] == question_text), bank[0])

    if not user_answer:
        return web.json_response({"ok": False, "error": "Vui lòng nhập hoặc nói câu trả lời của bạn trước khi nộp chấm!"}, status=400)

    ans_lower = user_answer.lower()
    keywords = matched_item.get("keywords", [])
    hit_keywords = [kw for kw in keywords if kw.lower() in ans_lower]
    missing_keywords = [kw for kw in keywords if kw.lower() not in ans_lower]

    kw_ratio = len(hit_keywords) / max(1, len(keywords))
    word_count = len(user_answer.split())
    length_factor = min(1.0, word_count / 35.0)

    accuracy_score = min(100, int(round((kw_ratio * 0.75 + length_factor * 0.25) * 100)))
    depth_score = min(100, int(round((length_factor * 0.6 + kw_ratio * 0.4) * 100)))
    terminology_score = min(100, int(round(kw_ratio * 100)))
    clarity_score = min(100, max(55, int(round((0.5 + length_factor * 0.5) * 95))))
    total_score = int(round(accuracy_score * 0.35 + depth_score * 0.25 + terminology_score * 0.25 + clarity_score * 0.15))

    grade_rank = "Xuất sắc (A+)" if total_score >= 85 else ("Khá Giỏi (B+)" if total_score >= 70 else ("Đạt yêu cầu (C)" if total_score >= 50 else "Cần củng cố gấp (D)"))

    feedback = (
        f"Bạn đã nêu trúng {len(hit_keywords)}/{len(keywords)} từ khóa cốt lõi ({', '.join(hit_keywords) if hit_keywords else 'chưa dùng đúng thuật ngữ chuyên ngành'}). "
        f"Độ dài lập luận: {word_count} từ."
    )
    if missing_keywords:
        feedback += f" Để đạt điểm tối đa 10/10 trước hội đồng, bạn cần bổ sung phân tích về: {', '.join(missing_keywords)}."

    try:
        if ai.has_active_key():
            prompt = (
                f"Đóng vai giám khảo thi vấn đáp đại học ({persona}).\n"
                f"Câu hỏi: {question_text}\n"
                f"Câu trả lời của sinh viên: {user_answer}\n"
                f"Đáp án chuẩn tham khảo: {matched_item.get('model_answer', '')}\n"
                f"Hãy nhận xét ngắn gọn, sắc bén (3-4 câu tiếng Việt) về ưu điểm và điểm cần sửa trong câu trả lời của sinh viên."
            )
            ai_comment = await asyncio.wait_for(ai._call_gemini_text(prompt, temperature=0.3), timeout=8.0)
            if ai_comment and len(ai_comment.strip()) > 20:
                feedback = ai_comment.strip()
    except Exception:
        pass

    return web.json_response({
        "ok": True,
        "total_score": total_score,
        "grade_rank": grade_rank,
        "rubric": {
            "accuracy": accuracy_score,
            "depth": depth_score,
            "terminology": terminology_score,
            "clarity": clarity_score
        },
        "hit_keywords": hit_keywords,
        "missing_keywords": missing_keywords,
        "feedback": feedback,
        "model_answer": matched_item.get("model_answer", ""),
        "follow_up_question": matched_item.get("follow_up", "")
    })


async def api_feynman_evaluate_handler(request):
    try:
        data = await request.json()
    except Exception:
        data = {}

    concept = (data.get("concept") or "").strip()
    explanation = (data.get("explanation") or "").strip()
    subject = (data.get("subject") or "Tổng hợp").strip()

    if not concept or not explanation:
        return web.json_response({"ok": False, "error": "Vui lòng nhập tên khái niệm và lời giải thích của bạn!"}, status=400)

    words = explanation.split()
    word_count = len(words)
    has_analogy = any(w in explanation.lower() for w in ["giống như", "tưởng tượng", "ví dụ", "như là", "ví như", "analogy", "nhà máy", "chìa khóa", "ổ khóa", "bản thiết kế"])
    has_structure = any(w in explanation.lower() for w in ["bởi vì", "do đó", "kết quả là", "bước 1", "đầu tiên", "tiếp theo", "tóm lại"])

    simplicity_score = min(100, max(45, 65 + (20 if has_analogy else 0) + (15 if 20 <= word_count <= 180 else 5)))
    accuracy_score = min(100, max(50, 60 + min(30, word_count // 3) + (10 if has_structure else 0)))
    clarity_score = int(round(simplicity_score * 0.55 + accuracy_score * 0.45))

    gaps = []
    if not has_analogy:
        gaps.append("Chưa sử dụng hình ảnh ẩn dụ đời thường (Analogy) — trái tim của phương pháp Feynman để người mới nghe hiểu ngay.")
    if word_count < 25:
        gaps.append("Lời giải thích còn quá ngắn, chưa làm rõ mối quan hệ Nhân - Quả (Tại sao cơ chế này diễn ra?).")
    if not has_structure:
        gaps.append("Nên chia luồng giải thích theo trình tự: Định nghĩa cực ngắn -> Ẩn dụ đời sống -> Ví dụ thực tế.")
    if not gaps:
        gaps.append("Cách diễn đạt rất mạch lạc! Hãy thử thách bản thân bằng cách giải thích thêm các trường hợp ngoại lệ (Edge Cases).")

    feynman_rewrite = (
        f"💡 [Bản chuẩn Feynman cho '{concept}']: Hãy tưởng tượng '{concept}' giống như một quy trình điều phối thông minh trong đời sống. "
        f"Thay vì học thuộc lòng định nghĩa khô khan, bản chất của nó gồm 3 ý: (1) Nó giải quyết bài toán gì? "
        f"(2) Cơ chế cốt lõi hoạt động ra sao khi có tác nhân kích thích? và (3) Nếu thành phần này bị lỗi/thiếu hụt thì hệ thống sẽ sụp đổ ở khâu nào?"
    )
    child_question = f"Nếu em là một học sinh 12 tuổi và hỏi: 'Tại sao ta không thể bỏ qua {concept} mà lại bắt buộc phải dùng nó?', bạn sẽ trả lời thế nào trong 2 câu?"

    try:
        if ai.has_active_key():
            prompt = (
                f"Sinh viên đang luyện phương pháp Feynman cho khái niệm: '{concept}' (Môn: {subject}).\n"
                f"Lời giải thích của sinh viên: '{explanation}'\n"
                f"Hãy viết lại 1 đoạn giải thích chuẩn Feynman cực kỳ dễ hiểu kèm hình ảnh ẩn dụ thú vị (tối đa 4 câu tiếng Việt)."
            )
            ai_rewrite = await asyncio.wait_for(ai._call_gemini_text(prompt, temperature=0.4), timeout=8.0)
            if ai_rewrite and len(ai_rewrite.strip()) > 25:
                feynman_rewrite = ai_rewrite.strip()
    except Exception:
        pass

    return web.json_response({
        "ok": True,
        "concept": concept,
        "clarity_score": clarity_score,
        "simplicity_score": simplicity_score,
        "accuracy_score": accuracy_score,
        "has_analogy": has_analogy,
        "word_count": word_count,
        "knowledge_gaps": gaps,
        "feynman_rewrite": feynman_rewrite,
        "child_question": child_question
    })


MINDMAP_PRESETS = {
    "krebs": {
        "root": "Chu trình Krebs & Hô hấp Tế bào",
        "subtitle": "Trung tâm chuyển hóa năng lượng tại Chất nền Ty thể (Mitochondrial Matrix)",
        "branches": [
            {
                "id": "b1",
                "title": "1. Khởi phát: Pyruvate -> Acetyl-CoA",
                "color": "#ec4899",
                "summary": "Xúc tác bởi phức hợp Pyruvate Dehydrogenase (PDH) cần 5 coenzyme: TPP (B1), FAD (B2), NAD+ (B3), CoA-SH (B5), Acid Lipoic.",
                "formula": "Pyruvate + NAD+ + CoA-SH -> Acetyl-CoA + NADH + CO2",
                "exam_trap": "Bẫy thi: Phản ứng PDH là bước cầu nối, KHÔNG nằm trong 8 phản ứng chính thức của chu trình Krebs nhưng quyết định đầu vào!",
                "subnodes": ["5 Coenzyme (B1, B2, B3, B5, Lipoic)", "Ức chế bởi Acetyl-CoA & NADH cao", "Sinh 1 NADH (2.5 ATP)"]
            },
            {
                "id": "b2",
                "title": "2. 3 Điểm Điều Hòa Không Thuận Nghịch",
                "color": "#8b5cf6",
                "summary": "3 enzyme điều hòa tốc độ chu trình Krebs: Citrate Synthase, Isocitrate Dehydrogenase (quan trọng nhất), và alpha-Ketoglutarate Dehydrogenase.",
                "formula": "Isocitrate + NAD+ -> alpha-Ketoglutarate + CO2 + NADH",
                "exam_trap": "Bẫy thi: ADP và Ca2+ KÍCH THÍCH mạnh Isocitrate dehydrogenase; còn ATP và NADH ỨC CHẾ nó.",
                "subnodes": ["Citrate Synthase (Mở đầu)", "Isocitrate Dehydrogenase (Rate-limiting)", "a-KG Dehydrogenase (Cần B1)"]
            },
            {
                "id": "b3",
                "title": "3. Bảng Cân Bằng Năng Lượng (1 vòng)",
                "color": "#10b981",
                "summary": "Mỗi phân tử Acetyl-CoA đi qua 1 vòng Krebs tạo ra: 3 NADH, 1 FADH2, 1 GTP (ATP) và giải phóng 2 phân tử CO2.",
                "formula": "3 NADH (7.5 ATP) + 1 FADH2 (1.5 ATP) + 1 GTP (1 ATP) = 10 ATP",
                "exam_trap": "Bẫy thi: Quy ước mới tính 1 NADH = 2.5 ATP (cũ là 3), 1 FADH2 = 1.5 ATP (cũ là 2) -> Tổng 10 ATP (hoặc 12 ATP theo quy ước cũ).",
                "subnodes": ["3 NADH tại bước 3, 4, 8", "1 FADH2 tại Succinate DH (Phức hợp II)", "1 GTP tại Succinyl-CoA Synthetase"]
            },
            {
                "id": "b4",
                "title": "4. Vai Trò Lưỡng Dụng (Amphibolic)",
                "color": "#f59e0b",
                "summary": "Cung cấp tiền chất cho tổng hợp Lipid, Acid amin, Porphyrin (Heme) và Tân tạo đường.",
                "formula": "Pyruvate + CO2 + ATP -> Oxaloacetate + ADP + Pi (Pyruvate Carboxylase)",
                "exam_trap": "Bẫy thi: Succinate Dehydrogenase là enzyme DUY NHẤT của chu trình Krebs gắn trên màng trong ty thể!",
                "subnodes": ["Citrate -> Tổng hợp Acid béo", "Succinyl-CoA + Glycine -> Heme", "Oxaloacetate -> Tân tạo Glucose"]
            }
        ]
    },
    "csharp_oop": {
        "root": "4 Trụ Cột OOP & Kiến Trúc C# (.NET)",
        "subtitle": "Nền tảng thiết kế Hướng đối tượng & Quản lý bộ nhớ CLR",
        "branches": [
            {
                "id": "c1",
                "title": "1. Đóng Gói (Encapsulation)",
                "color": "#06b6d4",
                "summary": "Che giấu dữ liệu nội bộ (`private` fields) và kiểm soát truy cập thông qua Properties (`get`/`set`).",
                "formula": "public int Tuoi { get => _tuoi; set => _tuoi = value >= 0 ? value : 0; }",
                "exam_trap": "Bẫy thi: `protected` cho phép lớp con truy cập kể cả khác assembly, còn `internal` chỉ trong cùng một project/assembly.",
                "subnodes": ["Access Modifiers (private/protected/public)", "Auto-Implemented Properties", "Data Validation trong Setter"]
            },
            {
                "id": "c2",
                "title": "2. Kế Thừa (Inheritance)",
                "color": "#8b5cf6",
                "summary": "Tái sử dụng mã nguồn từ lớp cha (`base`), gọi constructor lớp cha bằng `: base(...)`.",
                "formula": "public class BacSi : NhanVienYTe { public BacSi(string ten) : base(ten) {} }",
                "exam_trap": "Bẫy thi: Constructor lớp cha LUÔN chạy trước Constructor lớp con! Từ khóa `sealed` ngăn không cho kế thừa tiếp.",
                "subnodes": ["Đơn kế thừa Class (: BaseClass)", "Từ khóa base() & this()", "Sealed Class chống kế thừa"]
            },
            {
                "id": "c3",
                "title": "3. Đa Hình (Polymorphism)",
                "color": "#ec4899",
                "summary": "Cùng một lời gọi phương thức nhưng hành vi khác nhau tùy thuộc vào kiểu đối tượng thực tế lúc chạy (Runtime V-Table).",
                "formula": "virtual (Lớp cha) ---> override (Lớp con) vs new (Che khuất hàm)",
                "exam_trap": "Bẫy thi: Nếu lớp con dùng `new` thay vì `override`, biến tham chiếu kiểu lớp cha sẽ gọi hàm của LỚP CHA chứ không phải lớp con!",
                "subnodes": ["Overloading (Compile-time)", "Overriding (virtual / override)", "Method Hiding (từ khóa new)"]
            },
            {
                "id": "c4",
                "title": "4. Trừu Tượng (Abstraction)",
                "color": "#10b981",
                "summary": "Tách biệt bản thiết kế (What) khỏi cách thực thi (How) thông qua `abstract class` và `interface`.",
                "formula": "public abstract double TinhLuong(); // Bắt buộc lớp con override",
                "exam_trap": "Bẫy thi: Không thể khởi tạo trực tiếp `new AbstractClass()` hay `new IInterface()`, nhưng có thể khai báo biến tham chiếu của chúng!",
                "subnodes": ["Abstract Class (Quan hệ IS-A)", "Interface (Hợp đồng CAN-DO)", "Đa thực thi Interface"]
            }
        ]
    },
    "graph_theory": {
        "root": "Lý Thuyết Đồ Thị & Thuật Toán Cốt Lõi",
        "subtitle": "Toán Rời Rạc: Duyệt đồ thị, Đường đi ngắn nhất & Cây khung",
        "branches": [
            {
                "id": "g1",
                "title": "1. Biểu Diễn & Duyệt Đồ Thị (BFS / DFS)",
                "color": "#3b82f6",
                "summary": "BFS dùng Hàng đợi (Queue - FIFO) tìm đường ngắn nhất theo số cạnh; DFS dùng Ngăn xếp (Stack / Đệ quy) xét tính liên thông, chu trình.",
                "formula": "Độ phức tạp: O(V + E) với Danh sách kề | O(V^2) với Ma trận kề",
                "exam_trap": "Bẫy thi: Khi liệt kê thứ tự đỉnh thăm, phải tuân thủ thứ tự từ điển (A->Z hoặc 1->N) của đề bài!",
                "subnodes": ["BFS -> Queue (Lan truyền theo lớp)", "DFS -> Stack / Đệ quy (Đi sâu)", "Đếm thành phần liên thông"]
            },
            {
                "id": "g2",
                "title": "2. Đường Đi Ngắn Nhất (Dijkstra & Bellman-Ford)",
                "color": "#f59e0b",
                "summary": "Dijkstra dùng chiến lược tham lam cho trọng số không âm; Bellman-Ford nới lỏng cạnh V-1 lần xử lý được trọng số âm.",
                "formula": "Relax: d[v] = min(d[v], d[u] + w(u, v))",
                "exam_trap": "Bẫy thi: Dijkstra SAI khi có cạnh âm! Nếu bước thứ V của Bellman-Ford vẫn giảm được d[v] thì đồ thị có chu trình âm.",
                "subnodes": ["Dijkstra: O((V+E) log V)", "Bellman-Ford: O(V * E)", "Floyd-Warshall mọi cặp đỉnh: O(V^3)"]
            },
            {
                "id": "g3",
                "title": "3. Cây Khung Nhỏ Nhất (Prim & Kruskal)",
                "color": "#10b981",
                "summary": "Cây khung của đồ thị liên thông N đỉnh luôn có đúng N-1 cạnh và không có chu trình.",
                "formula": "Số cạnh cây khung = |V| - 1 | Định lý Cayley: K_n có n^(n-2) cây khung",
                "exam_trap": "Bẫy thi: Kruskal chọn cạnh nhỏ nhất toàn cục (dùng Union-Find chống chu trình); Prim phát triển từ 1 cây liên thông duy nhất.",
                "subnodes": ["Kruskal (Sắp xếp cạnh tăng dần)", "Prim (Mở rộng đỉnh kề gần nhất)", "Union-Find (Disjoint Set)"]
            },
            {
                "id": "g4",
                "title": "4. Chu Trình Euler & Hamilton",
                "color": "#ec4899",
                "summary": "Euler đi qua MỌI CẠNH đúng 1 lần; Hamilton đi qua MỌI ĐỈNH đúng 1 lần.",
                "formula": "Euler: Mọi đỉnh bậc chẵn | Đường đi Euler: Đúng 2 đỉnh bậc lẻ",
                "exam_trap": "Bẫy thi: Định lý Dirac (mọi đỉnh bậc >= n/2 thì có Hamilton) chỉ là điều kiện ĐỦ, không phải điều kiện cần!",
                "subnodes": ["Chu trình Euler (Bậc chẵn)", "Đường đi Euler (2 đỉnh bậc lẻ)", "Chu trình Hamilton (Định lý Dirac/Ore)"]
            }
        ]
    }
}


async def api_mindmap_generate_handler(request):
    try:
        data = await request.json()
    except Exception:
        data = {}

    topic_key = (data.get("preset") or "krebs").strip().lower()
    custom_topic = (data.get("topic") or "").strip()

    if not custom_topic and topic_key in MINDMAP_PRESETS:
        return web.json_response({"ok": True, "mindmap": MINDMAP_PRESETS[topic_key]})

    title = custom_topic or "Chủ đề Học thuật Đại học"
    generated = {
        "root": title,
        "subtitle": "Sơ đồ tư duy phân nhánh thông minh — Bấm vào từng nhánh để xem chi tiết & bẫy thi cử",
        "branches": [
            {
                "id": "m1",
                "title": f"1. Bản chất & Định nghĩa của {title}",
                "color": "#8b5cf6",
                "summary": f"Khái niệm nền tảng, vai trò sinh lý/kỹ thuật và vị trí của {title} trong chương trình học.",
                "formula": "Nguyên lý gốc: Đầu vào (Input/Cơ chất) ---> Cơ chế xử lý ---> Đầu ra (Output/Sản phẩm)",
                "exam_trap": "Bẫy thi: Thường hỏi phân biệt khái niệm này với các cơ chế có tên gọi tương tự.",
                "subnodes": ["Khái niệm cốt lõi", "Điều kiện hoạt động", "Ý nghĩa thực tiễn"]
            },
            {
                "id": "m2",
                "title": "2. Cơ chế & Các bước thực hiện",
                "color": "#06b6d4",
                "summary": f"Trình tự các bước biến đổi hoặc thuật toán xử lý của {title}.",
                "formula": "Bước 1 (Khởi tạo) -> Bước 2 (Điều hòa giới hạn tốc độ) -> Bước 3 (Hoàn tất)",
                "exam_trap": "Bẫy thi: Chú ý bước giới hạn tốc độ (Rate-limiting step) hoặc trường hợp biên (Edge case).",
                "subnodes": ["Giai đoạn khởi phát", "Bước quyết định tốc độ", "Kết quả thu được"]
            },
            {
                "id": "m3",
                "title": "3. Điều hòa & Các yếu tố ảnh hưởng",
                "color": "#10b981",
                "summary": "Các tác nhân kích thích (Activators), chất ức chế (Inhibitors) hoặc độ phức tạp tài nguyên.",
                "formula": "Tối ưu hóa hiệu suất & Cơ chế phản hồi ngược (Feedback Inhibition)",
                "exam_trap": "Bẫy thi: Nhầm lẫn chiều tác động (tăng hay giảm) khi thay đổi nồng độ/tham số đầu vào.",
                "subnodes": ["Yếu tố kích thích / Tối ưu", "Yếu tố ức chế / Giới hạn", "Cơ chế tự điều chỉnh"]
            },
            {
                "id": "m4",
                "title": "4. Ứng dụng Lâm sàng / Thực chiến Code",
                "color": "#f59e0b",
                "summary": f"Vận dụng {title} vào giải quyết ca lâm sàng hoặc bài tập lập trình thực tế.",
                "formula": "Lý thuyết chuẩn + Phân tích dữ kiện đề bài => Đáp án chính xác 100%",
                "exam_trap": "Bẫy thi: Đề bài thường cài dữ kiện nhiễu, hãy gạch chân từ khóa quyết định!",
                "subnodes": ["Ca bệnh / Bài toán điển hình", "Dấu hiệu nhận biết nhanh", "Tổng kết công thức nhớ nhanh"]
            }
        ]
    }
    return web.json_response({"ok": True, "mindmap": generated})


async def api_code_uml_memory_analyzer(request):
    try:
        data = await request.json()
    except Exception:
        data = {}

    code = data.get("code") or ""
    language = (data.get("language") or "csharp").lower()

    classes = []
    stack_frames = []
    heap_objects = []

    if language in ("csharp", "cs", "c#"):
        class_pattern = re.compile(
            r"(?:public|internal|private|protected)?\s*(abstract|sealed|static)?\s*(class|interface|struct)\s+(\w+)(?:\s*:\s*([^{]+))?",
            re.MULTILINE
        )
        for match in class_pattern.finditer(code):
            modifier, kind, cname, inherits_raw = match.groups()
            parents = [p.strip() for p in (inherits_raw or "").split(",") if p.strip()]
            start_pos = match.end()
            brace_depth = 0
            body_chars = []
            started = False
            for ch in code[start_pos:]:
                if ch == "{":
                    brace_depth += 1
                    started = True
                    if brace_depth == 1:
                        continue
                elif ch == "}":
                    brace_depth -= 1
                    if brace_depth == 0 and started:
                        break
                if started and brace_depth >= 1:
                    body_chars.append(ch)
            body = "".join(body_chars)

            fields = []
            methods = []
            for line in body.splitlines():
                s = line.strip()
                if not s or s.startswith("//"):
                    continue
                vis = "+" if "public" in s else ("-" if "private" in s else ("#" if "protected" in s else "~"))
                prop_m = re.match(r"(?:public|private|protected|internal)\s+(?:virtual|override|abstract|static\s+)?([\w<>[\]]+)\s+(\w+)\s*\{\s*get", s)
                if prop_m:
                    fields.append(f"{vis} {prop_m.group(2)} : {prop_m.group(1)} {{get; set;}}")
                    continue
                meth_m = re.match(r"(?:public|private|protected|internal)?\s*(?:virtual|override|abstract|static\s+)?([\w<>[\]]+)\s+(\w+)\s*\(([^)]*)\)", s)
                if meth_m and meth_m.group(2) not in ("if", "for", "while", "switch", "catch"):
                    ret_type, mname, params = meth_m.groups()
                    tag = " «ctor»" if mname == cname else ""
                    methods.append(f"{vis} {mname}({params.strip()}) : {ret_type}{tag}")
                    continue
                field_m = re.match(r"(?:public|private|protected|internal)\s+(?:readonly\s+|static\s+)?([\w<>[\]]+)\s+(\w+)\s*(?:=|;)", s)
                if field_m:
                    fields.append(f"{vis} {field_m.group(2)} : {field_m.group(1)}")

            stereotype = "«interface»" if kind == "interface" else ("«abstract»" if modifier == "abstract" else ("«struct»" if kind == "struct" else "«class»"))
            classes.append({
                "name": cname,
                "stereotype": stereotype,
                "parents": parents,
                "fields": fields[:8],
                "methods": methods[:8]
            })

        alloc_pattern = re.compile(r"([\w<>[\]]+)\s+(\w+)\s*=\s*new\s+([\w<>[\]]+)\s*\(([^)]*)\)")
        addr_counter = 0x7F8A10
        for m in alloc_pattern.finditer(code):
            decl_type, var_name, obj_type, args = m.groups()
            addr = f"0x{addr_counter:06X}"
            addr_counter += 0x48
            stack_frames.append({
                "name": var_name,
                "declared_type": decl_type,
                "kind": "Reference (Con trỏ Stack -> Heap)",
                "value": f"Ref -> {addr}",
                "target_addr": addr
            })
            heap_objects.append({
                "address": addr,
                "type": obj_type,
                "args": args.strip(),
                "polymorphic": decl_type != obj_type,
                "note": f"Đa hình: Biến `{decl_type}` trỏ tới đối tượng `{obj_type}` trên Heap" if decl_type != obj_type else f"Đối tượng `{obj_type}` cấp phát trên Managed Heap"
            })

        val_pattern = re.compile(r"\b(int|double|float|bool|char|decimal|long)\s+(\w+)\s*=\s*([^;]+);")
        for m in val_pattern.finditer(code):
            vtype, vname, vval = m.groups()
            if "new " not in vval:
                stack_frames.append({
                    "name": vname,
                    "declared_type": vtype,
                    "kind": "Value Type (Lưu trực tiếp trên Stack)",
                    "value": vval.strip()[:28],
                    "target_addr": None
                })
    else:
        for m in re.finditer(r"class\s+(\w+)(?:\(([^)]*)\))?:", code):
            cname, parents_raw = m.groups()
            parents = [p.strip() for p in (parents_raw or "").split(",") if p.strip()]
            classes.append({
                "name": cname,
                "stereotype": "«python class»",
                "parents": parents,
                "fields": ["+ self.* (Dynamic Attributes)"],
                "methods": [f"+ {fn}()" for fn in re.findall(r"def\s+(\w+)\s*\(", code)[:6]]
            })
        addr_counter = 0x10A400
        for m in re.finditer(r"^\s*(\w+)\s*=\s*([^\n#]+)", code, re.MULTILINE):
            vname, expr = m.group(1), m.group(2).strip()
            if vname in ("self", "return", "if", "for", "while"):
                continue
            addr = f"0x{addr_counter:06X}"
            addr_counter += 0x30
            stack_frames.append({
                "name": vname,
                "declared_type": "PyObject*",
                "kind": "Name Binding (Tham chiếu Python)",
                "value": f"Ref -> {addr}",
                "target_addr": addr
            })
            heap_objects.append({
                "address": addr,
                "type": "PyObject",
                "args": expr[:36],
                "polymorphic": False,
                "note": f"Đối tượng Python trên Private Heap: `{expr[:36]}`"
            })

    if not classes:
        classes.append({
            "name": "Program",
            "stereotype": "«entry»",
            "parents": [],
            "fields": [],
            "methods": ["+ Main() : void"]
        })

    return web.json_response({
        "ok": True,
        "language": language,
        "classes": classes,
        "stack_frames": stack_frames[:12],
        "heap_objects": heap_objects[:12]
    })


async def api_gamification_quests_handler(request):
    exam_count = 0
    card_count = 0
    mistake_count = 0
    try:
        conn = db.get_connection()
        c = conn.cursor()
        try:
            exam_count = c.execute("SELECT COUNT(*) FROM exam_results").fetchone()[0]
        except Exception:
            try:
                exam_count = c.execute("SELECT COUNT(*) FROM exam_history").fetchone()[0]
            except Exception:
                exam_count = 0
        try:
            card_count = c.execute("SELECT COUNT(*) FROM flashcards").fetchone()[0]
        except Exception:
            card_count = 0
        conn.close()
    except Exception:
        pass

    quests = [
        {
            "id": "q_exam",
            "title": "Chiến thần Phòng Thi",
            "desc": "Hoàn thành ít nhất 1 đề luyện tập hoặc thi thực chiến",
            "progress": min(1, exam_count),
            "target": 1,
            "xp": 150,
            "icon": "🎯",
            "action_view": "exam"
        },
        {
            "id": "q_code",
            "title": "Kiến trúc sư OOP & Thuật toán",
            "desc": "Chạy thử hoặc chấm Test Case 1 bài tập C# / Python + xem sơ đồ UML/Heap",
            "progress": 1 if exam_count > 0 else 0,
            "target": 1,
            "xp": 200,
            "icon": "💻",
            "action_view": "exercises"
        },
        {
            "id": "q_viva",
            "title": "Bản lĩnh Vấn đáp & Feynman",
            "desc": "Thực hành 1 câu hỏi tại Phòng Vấn Đáp AI hoặc Feynman Studio",
            "progress": 0,
            "target": 1,
            "xp": 250,
            "icon": "🎙️",
            "action_view": "viva"
        },
        {
            "id": "q_lab",
            "title": "Nhà nghiên cứu Phòng Lab",
            "desc": "Mô phỏng Động học Enzyme Michaelis-Menten hoặc Thuật toán Đồ thị",
            "progress": 0,
            "target": 1,
            "xp": 180,
            "icon": "🧬",
            "action_view": "lab"
        }
    ]
    total_xp = exam_count * 120 + card_count * 10
    level = max(1, total_xp // 500 + 1)
    return web.json_response({
        "ok": True,
        "level": level,
        "total_xp": total_xp,
        "next_level_xp": level * 500,
        "unresolved_mistakes": mistake_count,
        "quests": quests
    })


# ----------------------------------------------------------------------------
# UNIMASTER AI v42.0: DEVIL'S ADVOCATE ARENA, EBBINGHAUS CURVE & POLYGLOT CODE
# ----------------------------------------------------------------------------

DEVILS_ADVOCATE_BANK = {
    "biochem": [
        {
            "id": "da_bio_1",
            "topic": "Đái tháo đường Tuýp 1 & Tân tạo đường (Gluconeogenesis)",
            "fallacy_claim": "Ở bệnh nhân Đái tháo đường tuýp 1 không điều trị, nồng độ Glucose trong máu đang cực kỳ cao (hyperglycemia), nên tế bào gan nhận thấy cơ thể đã dư thừa đường và sẽ Tắt hoàn toàn quá trình Tân tạo đường (Gluconeogenesis) cũng như Phân giải Glycogen.",
            "trap_type": "Ngụy biện Ngoại suy Trực giác (Nồng độ ngoại bào vs Tín hiệu nội bào)",
            "keywords": ["insulin", "glucagon", "nội bào", "tăng tân tạo đường", "cơ chất", "Fructose-2,6-bisphosphate", "nhiễm toan ceton"],
            "truth_explanation": "NHẬN ĐỊNH TRÊN HOÀN TOÀN SAI! Dù Glucose trong máu (ngoại bào) rất cao, nhưng do thiếu hụt tuyệt đối Insulin và tăng cao tỷ lệ Glucagon/Insulin, các mô phụ thuộc GLUT4 (cơ vân, mô mỡ) không đưa được glucose vào trong tế bào ('đói giữa biển đường'). Tại gan, tỷ lệ Glucagon/Insulin cao làm giảm Fructose-2,6-bisphosphate, kích hoạt mạnh mẽ các enzyme tân tạo đường (PEPCK, Fructose-1,6-bisphosphatase, Glucose-6-phosphatase) và phân giải glycogen, khiến gan tiếp tục bơm thêm Glucose vào máu làm đường huyết càng tăng kịch trần kèm sinh thể ceton.",
            "challenge_followup": "Tại sao ở bệnh nhân này, nồng độ Malonyl-CoA trong tế bào chất của gan lại giảm mạnh và điều đó ảnh hưởng thế nào đến enzyme CPT-I (Carnitine Palmitoyltransferase I)?"
        },
        {
            "id": "da_bio_2",
            "topic": "Ngộ độc Cyanide (CN-) / CO và Thuốc giải ghép cặp DNP",
            "fallacy_claim": "Khi bệnh nhân bị ngộ độc Cyanide (CN-) làm khóa chặt Phức hợp IV (Cytochrome c oxidase) khiến chuỗi hô hấp ngừng tạo ATP, ta có thể truyền chất giải ghép cặp 2,4-Dinitrophenol (DNP) để mở đường vòng cho proton H+ đi qua màng trong ty thể nhằm khôi phục lại quá trình tổng hợp ATP!",
            "trap_type": "Ngụy biện Cơ chế Hóa thẩm (Chemiosmotic Coupling Fallacy)",
            "keywords": ["gradient proton", "F0F1-ATP synthase", "tỏa nhiệt", "ức chế phức hợp IV", "NADH", "giải ghép cặp"],
            "truth_explanation": "SAI LẦM CHẾT NGƯỜI! Thứ nhất, DNP là chất giải ghép cặp (uncoupler) làm rò rỉ H+ qua màng trong ty thể, làm TRIỆT TIÊU chênh lệch điện hóa proton (proton-motive force) nên năng lượng chỉ giải phóng dưới dạng NHIỆT chứ hoàn toàn KHÔNG đi qua F0F1-ATP synthase để tạo ATP. Thứ hai, khi Phức hợp IV đã bị CN- khóa chặt, dòng vận chuyển điện tử bị tắc nghẽn ở cuối nguồn nên các phức hợp I, III cũng không thể bơm H+ ra khoảng gian màng.",
            "challenge_followup": "Phác đồ hóa sinh đúng đắn để cấp cứu ngộ độc Cyanide bằng Amyl nitrite / Sodium nitrite + Sodium thiosulfate hoạt động dựa trên sự chuyển dạng nào của Hemoglobin?"
        }
    ],
    "csharp_oop": [
        {
            "id": "da_cs_1",
            "topic": "Struct (Value Type) & Thực thi Interface trong C#",
            "fallacy_claim": "Trong C# (.NET), vì `struct` là kiểu giá trị (Value Type) nằm trên vùng nhớ Stack chứ không phải trên Managed Heap như `class`, nên `struct` tuyệt đối KHÔNG BAO GIỜ có thể thực thi (implement) một `interface` như `IComparable` hay `IDisposable`.",
            "trap_type": "Ngụy biện Đồng nhất Kế thừa Lớp với Thực thi Hợp đồng Interface",
            "keywords": ["implement interface", "boxing", "IComparable", "IDisposable", "không kế thừa class", "ValueType"],
            "truth_explanation": "SAI HOÀN TOÀN! Trong C#, `struct` không thể kế thừa từ một `class` hay `struct` khác (vì bản thân nó đã ngầm kế thừa `System.ValueType`), nhưng `struct` HOÀN TOÀN CÓ THỂ thực thi bất kỳ số lượng `interface` nào (ví dụ `int` là `System.Int32` struct thực thi `IComparable<int>`, `IEquatable<int>`). Tuy nhiên cần lưu ý: khi ép kiểu một biến `struct` sang kiểu tham chiếu `interface` (như `IComparable c = myStruct;`), CLR sẽ thực hiện **Boxing** (đóng gói bản sao của struct lên Managed Heap) trừ khi dùng Generic có ràng buộc `where T : IComparable<T>`!",
            "challenge_followup": "Tại sao sử dụng phương thức Generic `void Sort<T>(T item) where T : IComparable<T>` với `struct` lại giúp tránh hoàn toàn hiện tượng Boxing?"
        },
        {
            "id": "da_cs_2",
            "topic": "Từ khóa `readonly` với Kiểu Tham Chiếu (Reference Type)",
            "fallacy_claim": "Khi khai báo `public readonly List<string> DanhSach = new List<string>();` trong một lớp C#, từ khóa `readonly` biến danh sách này thành bất biến tuyệt đối (Immutable), nên mọi lệnh gọi `DanhSach.Add(\"SV01\")` bên ngoài constructor đều sẽ báo lỗi biên dịch!",
            "trap_type": "Ngụy biện Bất biến Tham chiếu (Reference Immutability) vs Bất biến Trạng thái Đối tượng (Object Mutability)",
            "keywords": ["con trỏ", "tham chiếu", "Add", "mutate", "new List", "IReadOnlyList", "bất biến"],
            "truth_explanation": "SAI! Với kiểu tham chiếu (Reference Type), từ khóa `readonly` chỉ khóa chặt **địa chỉ con trỏ trên biến trường** (nghĩa là ngoài constructor bạn không thể gán lại `DanhSach = new List<string>();` sang vùng nhớ mới), nhưng đối tượng `List<string>` nằm trên Heap mà nó trỏ tới vẫn hoàn toàn CÓ THỂ bị thay đổi nội dung bên trong bằng `DanhSach.Add(...)` hoặc `DanhSach.Clear()`! Để bảo vệ dữ liệu thực sự, phải trả về `IReadOnlyList<string>` hoặc `AsReadOnly()`.",
            "challenge_followup": "Sự khác biệt cốt lõi giữa hằng số biên dịch `const` và trường chỉ đọc `readonly` trong C# là gì?"
        }
    ],
    "discrete_math": [
        {
            "id": "da_dm_1",
            "topic": "Điều kiện Chu trình Euler & Đồ thị Hai phía (Bipartite)",
            "fallacy_claim": "Nếu một đồ thị vô hướng G có tổng số bậc của các đỉnh là một số CHẴN và mọi đỉnh đều có bậc >= 2, thì G chắc chắn tồn tại một Chu trình Euler!",
            "trap_type": "Ngụy biện Điều kiện Cần (Tổng Bậc Chẵn) vs Điều kiện Đủ (Từng Đỉnh Bậc Chẵn & Liên Thông)",
            "keywords": ["liên thông", "từng đỉnh bậc chẵn", "bậc lẻ", "2 đỉnh bậc lẻ", "bổ đề bắt tay"],
            "truth_explanation": "SAI! Theo Bổ đề bắt tay $\\sum \\deg(v) = 2|E|$, MỌI đồ thị đều có tổng bậc là số chẵn (không phân biệt có Euler hay không)! Điều kiện đủ để có Chu trình Euler là đồ thị phải LIÊN THÔNG và **TẤT CẢ TỪNG ĐỈNH** đều phải có bậc chẵn (không được có đỉnh bậc lẻ nào). Ngoài ra, đồ thị không liên thông (nhiều thành phần rời có cạnh) dù mọi đỉnh bậc chẵn vẫn không có một Chu trình Euler đơn nhất.",
            "challenge_followup": "Một đồ thị đơn vô hướng liên thông có 6 đỉnh với dãy bậc (2, 2, 3, 3, 4, 4) có Chu trình Euler hay Đường đi Euler?"
        }
    ],
    "algorithms": [
        {
            "id": "da_dm_1",
            "topic": "Thuật toán Dijkstra với Trọng số Âm bằng Phép Cộng Hằng Số",
            "fallacy_claim": "Nếu đồ thị có cạnh trọng số âm (nhưng không có chu trình âm), ví dụ cạnh nhỏ nhất là -5, ta chỉ cần cộng thêm +6 vào TẤT CẢ các cạnh của đồ thị để mọi cạnh đều dương (> 0), sau đó chạy thuật toán Dijkstra thì chắc chắn tìm được đúng đường đi ngắn nhất của đồ thị ban đầu!",
            "trap_type": "Ngụy biện Bảo toàn Thứ tự Đường đi khi Dịch chuyển Trọng số Cạnh",
            "keywords": ["số cạnh", "đường đi nhiều cạnh", "Bellman-Ford", "cộng thêm k*C", "không bảo toàn"],
            "truth_explanation": r"BẪY KINH ĐIỂN TRONG ĐỀ THI GIẢI THUẬT! Khi cộng hằng số dương $C$ vào mỗi cạnh, một đường đi gồm $k$ cạnh sẽ bị cộng thêm $k \cdot C$ chứ không phải một hằng số cố định! Do đó, đường đi $P_1$ có ít cạnh hơn (ví dụ 1 cạnh trọng số 5 $\to 5 + 6 = 11$) sẽ được thiên vị bất công so với đường đi $P_2$ có nhiều cạnh hơn nhưng tổng ban đầu nhỏ hơn (ví dụ 3 cạnh tổng $2 + 2 + (-5) = -1$, sau khi cộng $+6$ mỗi cạnh lại biến thành $8 + 8 + 1 = 17 > 11$). Để xử lý cạnh âm đúng chuẩn phải dùng **Bellman-Ford** hoặc **Thuật toán Johnson** (trọng số lại bằng hàm thế vị $w'(u,v) = w(u,v) + h(u) - h(v)$).",
            "challenge_followup": "Tại sao phép biến đổi trọng số của thuật toán Johnson $w'(u,v) = w(u,v) + h(u) - h(v)$ lại bảo toàn chính xác thứ tự mọi đường đi ngắn nhất giữa hai đỉnh $s$ và $t$?"
        }
    ],
    "python": [
        {
            "id": "da_py_1",
            "topic": "Tham số Mặc định Khả biến (Mutable Default Arguments) trong Python",
            "fallacy_claim": "Trong Python, khi định nghĩa hàm `def them_sinh_vien(ten, ds=[]): ds.append(ten); return ds`, mỗi lần ta gọi `them_sinh_vien('An')` rồi `them_sinh_vien('Bình')` mà không truyền tham số thứ hai, Python sẽ tự động tạo mới một danh sách rỗng `[]` cho từng lần gọi hàm.",
            "trap_type": "Ngụy biện Thời điểm Khởi tạo Tham số Mặc định (Definition-time vs Call-time Evaluation)",
            "keywords": ["def", "một lần duy nhất", "None", "__defaults__", "chia sẻ cùng đối tượng", "mutable"],
            "truth_explanation": "SAI! Trong Python, giá trị mặc định của tham số hàm (`ds=[]`) chỉ được khởi tạo **ĐÚNG MỘT LẦN DUY NHẤT** tại thời điểm câu lệnh `def` được biên dịch (lưu trong thuộc tính `them_sinh_vien.__defaults__`), chứ KHÔNG tạo lại mỗi khi gọi hàm! Vì vậy lần gọi thứ hai `them_sinh_vien('Bình')` sẽ nối tiếp vào chính danh sách cũ và trả về `['An', 'Bình']`. Cách viết chuẩn Pythonic bắt buộc là `def them_sinh_vien(ten, ds=None): if ds is None: ds = []`.",
            "challenge_followup": "Tương tự, điều gì xảy ra khi bạn khởi tạo ma trận 2 chiều bằng cú pháp `matrix = [[0] * 3] * 3` rồi gán `matrix[0][0] = 99`?"
        }
    ]
}


async def api_devils_advocate_handler(request):
    try:
        data = await request.json()
    except Exception:
        data = {}

    action = data.get("action", "challenge")
    domain = data.get("domain", "biochem")
    challenge_id = data.get("challenge_id", "")

    domain_alias = {
        "csharp": "csharp_oop",
        "discrete": "discrete_math",
        "toan_rr": "discrete_math",
        "ctdl_gt": "algorithms",
        "ctdl": "algorithms",
        "algo": "algorithms"
    }.get(domain, domain)
    bank = DEVILS_ADVOCATE_BANK.get(domain_alias, DEVILS_ADVOCATE_BANK["biochem"])

    if action in ("challenge", "next", "next_challenge"):
        import random
        candidates = [item for item in bank if item["id"] != challenge_id] or bank
        chosen = random.choice(candidates)
        return web.json_response({
            "ok": True,
            "challenge_id": chosen["id"],
            "topic": chosen["topic"],
            "ai_claim": chosen["fallacy_claim"],
            "fallacy_claim": chosen["fallacy_claim"],
            "trap_type": chosen["trap_type"],
            "hint": f"Loại bẫy: {chosen['trap_type']}. Hãy chú ý các từ khóa: {', '.join(chosen['keywords'][:3])}...",
            "hint_keywords_count": len(chosen["keywords"])
        })

    rebuttal = (data.get("rebuttal") or "").strip()
    if not rebuttal:
        return web.json_response({"ok": False, "error": "Hãy nhập lập luận phản biện của bạn để bóc trần lỗi sai của AI!"}, status=400)

    matched = next((item for item in bank if item["id"] == challenge_id), bank[0])
    reb_lower = rebuttal.lower()
    keywords = matched.get("keywords", [])
    hit_kw = [kw for kw in keywords if kw.lower() in reb_lower]
    missed_kw = [kw for kw in keywords if kw.lower() not in reb_lower]

    has_refutation_tone = any(w in reb_lower for w in ["sai", "không đúng", "ngược lại", "bởi vì", "thực tế", "tuy nhiên", "nhầm", "vì"])
    word_count = len(rebuttal.split())
    kw_ratio = len(hit_kw) / max(1, len(keywords))
    len_ratio = min(1.0, word_count / 30.0)

    critical_score = min(100, int(round((kw_ratio * 0.65 + len_ratio * 0.25 + (0.10 if has_refutation_tone else 0)) * 100)))
    critical_score = max(45 if has_refutation_tone else 30, critical_score)

    badge = (
        "🏆 Đại Kiện Tướng Phản Biện (S-Rank)" if critical_score >= 85
        else ("⚔️ Thợ Săn Ngụy Biện (A-Rank)" if critical_score >= 70
        else ("🛡️ Người Gác Đền Tư Duy (B-Rank)" if critical_score >= 55
        else "🔍 Cần Sắc Bén Hơn (C-Rank)"))
    )

    ai_verdict = (
        f"Bạn đã bóc tách trúng {len(hit_kw)}/{len(keywords)} luận điểm cốt lõi ({', '.join(hit_kw) if hit_kw else 'chưa điểm trúng tử huyệt cơ chế'}). "
        f"Loại bẫy ngụy biện của câu này là: {matched['trap_type']}."
    )

    try:
        if ai.has_active_key():
            prompt = (
                f"Trong trò chơi Phản biện Học thuật (Devil's Advocate), AI đưa ra nhận định sai có chủ đích:\n'{matched['fallacy_claim']}'\n"
                f"Sinh viên phản biện lại:\n'{rebuttal}'\n"
                f"Sự thật khoa học: '{matched['truth_explanation']}'\n"
                f"Hãy nhận xét ngắn gọn, hào hứng (3 câu tiếng Việt) xem sinh viên đã bắt trúng chỗ sai chưa và khen/góp ý điểm nào."
            )
            ai_text = await asyncio.wait_for(ai._call_gemini_text(prompt, temperature=0.35), timeout=8.0)
            if ai_text and len(ai_text.strip()) > 20:
                ai_verdict = ai_text.strip()
    except Exception:
        pass

    return web.json_response({
        "ok": True,
        "score": critical_score,
        "critical_score": critical_score,
        "rank": badge,
        "badge": badge,
        "trap_type": matched["trap_type"],
        "hit_keywords": hit_kw,
        "missed_keywords": missed_kw,
        "missing_keywords": missed_kw,
        "ai_response": ai_verdict,
        "ai_verdict": ai_verdict,
        "fallacy_exposed": f"[{matched['trap_type']}] Câu hỏi mở rộng: {matched['challenge_followup']}",
        "scientific_truth": matched["truth_explanation"],
        "truth_explanation": matched["truth_explanation"],
        "challenge_followup": matched["challenge_followup"]
    })


async def api_forgetting_curve_handler(request):
    import math
    exam_count = 0
    avg_score = 7.2
    card_count = 0
    reviewed_cards = 0
    try:
        conn = db.get_connection()
        c = conn.cursor()
        try:
            row = c.execute("SELECT COUNT(*), AVG(score) FROM exam_results").fetchone()
            exam_count = int(row[0] or 0)
            if row[1] is not None:
                avg_score = float(row[1])
        except Exception:
            pass
        try:
            card_count = int(c.execute("SELECT COUNT(*) FROM flashcards").fetchone()[0] or 0)
            reviewed_cards = int(c.execute("SELECT COUNT(*) FROM flashcards WHERE repetitions > 0").fetchone()[0] or 0)
        except Exception:
            pass
        conn.close()
    except Exception:
        pass

    base_stability = 2.6 + min(4.5, exam_count * 0.25 + reviewed_cards * 0.05)
    days = list(range(0, 15))
    unreviewed_curve = []
    spaced_curve = []

    current_s = base_stability
    last_review_day = 0
    review_checkpoints = {1, 3, 7, 14}

    for d in days:
        r_unrev = round(100.0 * math.exp(-d / 2.5), 1)
        unreviewed_curve.append({"day": d, "retention": r_unrev})

        if d == 0:
            spaced_curve.append({"day": 0, "retention": 100.0, "is_review": True})
        elif d in review_checkpoints:
            current_s *= 1.85
            last_review_day = d
            spaced_curve.append({"day": d, "retention": 98.0, "is_review": True})
        else:
            dt = d - last_review_day
            r_sp = round(98.0 * math.exp(-dt / current_s), 1)
            spaced_curve.append({"day": d, "retention": max(45.0, r_sp), "is_review": False})

    predicted_score = round(min(9.8, max(5.5, avg_score * 0.7 + min(3.0, (exam_count * 0.15 + 1.8)))), 1)
    ci_margin = round(max(0.2, 0.85 - min(0.55, exam_count * 0.04)), 1)
    readiness_pct = min(98, max(42, int(round(predicted_score * 10))))

    combined_curve = []
    for idx, d in enumerate(days):
        combined_curve.append({
            "day": d,
            "label": f"D{d}",
            "natural_retention": unreviewed_curve[idx]["retention"],
            "spaced_retention": spaced_curve[idx]["retention"],
            "is_review_checkpoint": spaced_curve[idx]["is_review"]
        })

    advice_text = (
        f"Với độ bền trí nhớ S = {round(base_stability, 2)}, nếu không ôn ngắt quãng, sau 7 ngày bạn sẽ quên {round(100 - unreviewed_curve[7]['retention'], 1)}% kiến thức. "
        f"Hãy kích hoạt 4 mốc ôn tập Vàng (Ngày 1 - Ngày 3 - Ngày 7 - Ngày 14) để giữ tỷ lệ nhớ trên 91% vào ngày thi!"
    )

    return web.json_response({
        "ok": True,
        "exam_count": exam_count,
        "exam_attempts": exam_count,
        "avg_exam_pct": round(avg_score * 10, 1),
        "card_count": card_count,
        "total_flashcards": card_count,
        "reviewed_cards": reviewed_cards,
        "due_flashcards": max(0, card_count - reviewed_cards),
        "stability_index": round(base_stability, 2),
        "memory_strength_s": round(base_stability, 2),
        "predicted_score": predicted_score,
        "predicted_exam_score_10": predicted_score,
        "confidence_interval": f"{predicted_score} ± {ci_margin}",
        "confidence_interval_95": [round(max(0.0, predicted_score - ci_margin), 1), round(min(10.0, predicted_score + ci_margin), 1)],
        "readiness_pct": readiness_pct,
        "current_retention_pct": readiness_pct,
        "curve": combined_curve,
        "unreviewed_curve": unreviewed_curve,
        "spaced_curve": spaced_curve,
        "review_days": sorted(list(review_checkpoints)),
        "recommendation": advice_text,
        "strategy_advice": advice_text
    })


POLYGLOT_PRESETS = {
    "linq_filter": {
        "title": "Lọc, Sắp xếp & Ánh xạ Dữ liệu (LINQ vs List Comprehension vs SQL)",
        "time_complexity": "O(N log N)",
        "space_complexity": "O(N)",
        "active_curve": "nlogn",
        "csharp": (
            "// C# (.NET LINQ Method & Query Syntax)\n"
            "var topStudents = students\n"
            "    .Where(s => s.Gpa >= 8.0 && s.IsActive)\n"
            "    .OrderByDescending(s => s.Gpa)\n"
            "    .Select(s => new { s.Id, s.FullName, Rank = \"Giỏi\" })\n"
            "    .ToList();"
        ),
        "python": (
            "# Python 3 (List Comprehension + sorted key lambda)\n"
            "filtered = [s for s in students if s.gpa >= 8.0 and s.is_active]\n"
            "filtered.sort(key=lambda s: s.gpa, reverse=True)\n"
            "top_students = [\n"
            "    {\"id\": s.id, \"full_name\": s.full_name, \"rank\": \"Giỏi\"}\n"
            "    for s in filtered\n"
            "]"
        ),
        "sql_pseudo": (
            "-- SQL Tương đương & Bản chất Giải thuật\n"
            "SELECT id, full_name, 'Giỏi' AS rank\n"
            "FROM students\n"
            "WHERE gpa >= 8.0 AND is_active = 1\n"
            "ORDER BY gpa DESC;\n"
            "-- Độ phức tạp: Lọc tuyến tính O(N) + TimSort/QuickSort O(N log N)"
        ),
        "notes": "Trong C#, LINQ sử dụng cơ chế **Deferred Execution** (trì hoãn thực thi) cho đến khi gọi `.ToList()` hoặc duyệt `foreach`. Trong Python, List Comprehension thực thi tức thời (Eager), còn nếu dùng `(s for s in ...)` sẽ tạo Generator tương đương với `IEnumerable<T>` của C#!"
    },
    "hash_lookup": {
        "title": "Đếm Tần Suất & Tra cứu Bảng Băm O(1) (Dictionary vs dict/Counter)",
        "time_complexity": "O(N)",
        "space_complexity": "O(U) (U là số phần tử phân biệt)",
        "active_curve": "n",
        "csharp": (
            "// C# (Dictionary<TKey, TValue> - Hash Table O(1) Lookup)\n"
            "var freq = new Dictionary<string, int>();\n"
            "foreach (string word in words)\n"
            "{\n"
            "    freq[word] = freq.GetValueOrDefault(word, 0) + 1;\n"
            "}"
        ),
        "python": (
            "# Python 3 (collections.Counter hoặc dict.get)\n"
            "from collections import Counter\n"
            "freq = Counter(words)\n"
            "# Hoặc thủ công:\n"
            "# freq = {}\n"
            "# for w in words: freq[w] = freq.get(w, 0) + 1"
        ),
        "sql_pseudo": (
            "-- SQL Aggregation / Mã giả Bảng băm\n"
            "SELECT word, COUNT(*) AS freq\n"
            "FROM word_list\n"
            "GROUP BY word;\n"
            "-- Thay vì 2 vòng lặp lồng nhau O(N^2), Bảng băm giảm thời gian xuống O(N)!"
        ),
        "notes": "Nếu dùng 2 vòng lặp `for` lồng nhau để đếm tần suất hoặc tìm cặp tổng bằng $K$ (Two-Sum), độ phức tạp là $O(N^2)$. Khi thay bằng `Dictionary<K,V>` (C#) hoặc `dict`/`set` (Python), mỗi phép tra cứu `ContainsKey` / `in` chỉ tốn $O(1)$ trung bình nên toàn bộ thuật toán giảm xuống $O(N)$!"
    },
    "binary_search": {
        "title": "Tìm Kiếm Nhị Phân Chia Để Trị (Binary Search O(log N))",
        "time_complexity": "O(log N)",
        "space_complexity": "O(1)",
        "active_curve": "logn",
        "csharp": (
            "// C# (Chống tràn số nguyên với left + (right - left) / 2)\n"
            "int BinarySearch(int[] arr, int target)\n"
            "{\n"
            "    int left = 0, right = arr.Length - 1;\n"
            "    while (left <= right)\n"
            "    {\n"
            "        int mid = left + (right - left) / 2;\n"
            "        if (arr[mid] == target) return mid;\n"
            "        if (arr[mid] < target) left = mid + 1;\n"
            "        else right = mid - 1;\n"
            "    }\n"
            "    return -1;\n"
            "}"
        ),
        "python": (
            "# Python 3 (Module chuẩn bisect hoặc cài đặt 2 con trỏ)\n"
            "def binary_search(arr: list[int], target: int) -> int:\n"
            "    left, right = 0, len(arr) - 1\n"
            "    while left <= right:\n"
            "        mid = (left + right) // 2\n"
            "        if arr[mid] == target:\n"
            "            return mid\n"
            "        elif arr[mid] < target:\n"
            "            left = mid + 1\n"
            "        else:\n"
            "            right = mid - 1\n"
            "    return -1"
        ),
        "sql_pseudo": (
            "-- Hệ thức truy hồi Master Theorem:\n"
            "T(N) = T(N / 2) + O(1)  ===>  T(N) = O(log2(N))\n"
            "-- Với N = 1,000,000 phần tử đã sắp xếp:\n"
            "-- Duyệt tuần tự O(N) mất tối đa 1,000,000 bước.\n"
            "-- Tìm kiếm nhị phân O(log N) chỉ mất tối đa 20 bước!"
        ),
        "notes": "Trong C#/Java/C++, công thức `(left + right) / 2` có thể gây **tràn số nguyên 32-bit (Integer Overflow)** nếu `left + right > 2,147,483,647`. Công thức an toàn tuyệt đối là `left + (right - left) / 2`. Trong Python, kiểu `int` có độ lớn tùy ý (Arbitrary-precision) nên không bao giờ tràn số!"
    },
    "oop_polymorphism": {
        "title": "Kế Thừa, Lớp Trừu Tượng & Đa Hình (C# OOP vs Python ABC)",
        "time_complexity": "O(1) (Tra cứu V-Table)",
        "space_complexity": "O(1)",
        "active_curve": "const",
        "csharp": (
            "// C# (abstract class + virtual/override)\n"
            "public abstract class NhanVien\n"
            "{\n"
            "    public string HoTen { get; set; }\n"
            "    protected NhanVien(string ten) => HoTen = ten;\n"
            "    public abstract double TinhLuong();\n"
            "}\n"
            "public class BacSi : NhanVien\n"
            "{\n"
            "    public int SoCaTruc { get; set; }\n"
            "    public BacSi(string ten, int ca) : base(ten) => SoCaTruc = ca;\n"
            "    public override double TinhLuong() => 15000000 + SoCaTruc * 500000;\n"
            "}"
        ),
        "python": (
            "# Python 3 (abc.ABC + @abstractmethod + super())\n"
            "from abc import ABC, abstractmethod\n\n"
            "class NhanVien(ABC):\n"
            "    def __init__(self, ho_ten: str):\n"
            "        self.ho_ten = ho_ten\n"
            "    @abstractmethod\n"
            "    def tinh_luong(self) -> float:\n"
            "        pass\n\n"
            "class BacSi(NhanVien):\n"
            "    def __init__(self, ten: str, so_ca_truc: int):\n"
            "        super().__init__(ten)\n"
            "        self.so_ca_truc = so_ca_truc\n"
            "    def tinh_luong(self) -> float:\n"
            "        return 15_000_000 + self.so_ca_truc * 500_000"
        ),
        "sql_pseudo": (
            "-- So sánh Cơ chế Liên kết Động (Dynamic Dispatch):\n"
            "C# (.NET): Mặc định phương thức là NON-VIRTUAL. Muốn đa hình phải khai báo\n"
            "           rõ từ khóa `virtual`/`abstract` ở lớp cha và `override` ở lớp con.\n"
            "Python:    MỌI phương thức đều là `virtual` (Duck Typing & Dynamic Lookup)."
        ),
        "notes": "Điểm khác biệt hay hỏi thi nhất giữa C# và Python/Java: Trong C#, nếu không có từ khóa `virtual`/`override`, lời gọi hàm được gắn cứng lúc biên dịch (**Early Binding**). Trong Python, mọi lời gọi phương thức đều được phân giải động lúc chạy theo thứ tự **MRO (Method Resolution Order)**."
    },
    "dijkstra_pq": {
        "title": "Thuật toán Dijkstra với Hàng Đợi Ưu Tiên (PriorityQueue / heapq)",
        "time_complexity": "O((V + E) log V)",
        "space_complexity": "O(V + E)",
        "active_curve": "O(N log N)",
        "csharp": (
            "// C# (.NET 6+ PriorityQueue<TElement, TPriority>)\n"
            "var dist = Enumerable.Repeat(int.MaxValue, n).ToArray();\n"
            "var pq = new PriorityQueue<int, int>();\n"
            "dist[src] = 0;\n"
            "pq.Enqueue(src, 0);\n"
            "while (pq.TryDequeue(out int u, out int d))\n"
            "{\n"
            "    if (d > dist[u]) continue;\n"
            "    foreach (var (v, w) in adj[u])\n"
            "        if (dist[u] + w < dist[v])\n"
            "            pq.Enqueue(v, dist[v] = dist[u] + w);\n"
            "}"
        ),
        "python": (
            "# Python 3 (heapq Min-Heap Priority Queue)\n"
            "import heapq\n"
            "dist = [float('inf')] * n\n"
            "dist[src] = 0\n"
            "pq = [(0, src)]\n"
            "while pq:\n"
            "    d, u = heapq.heappop(pq)\n"
            "    if d > dist[u]: continue\n"
            "    for v, w in adj[u]:\n"
            "        if dist[u] + w < dist[v]:\n"
            "            dist[v] = dist[u] + w\n"
            "            heapq.heappush(pq, (dist[v], v))"
        ),
        "sql_pseudo": (
            "-- Mã giả Chuẩn Giáo trình Lý thuyết Đồ thị:\n"
            "1. Khởi tạo d[s] = 0, d[v] = ∞ (v ≠ s), Min-Heap Q = {(0, s)}\n"
            "2. Lặp khi Q ≠ Ø: Lấy đỉnh u có d[u] nhỏ nhất (O(log V))\n"
            "3. Nới lỏng (Relax) mọi cạnh kề (u, v): nếu d[u] + w(u,v) < d[v]\n"
            "   thì cập nhật d[v] và đẩy vào Min-Heap."
        ),
        "notes": "Sử dụng Binary Min-Heap (`PriorityQueue` trong C# hoặc `heapq` trong Python) giúp giảm thời gian tìm đỉnh có khoảng cách nhỏ nhất từ $O(V^2)$ xuống $O((V + E) \\log V)$!"
    },
    "dp_knapsack": {
        "title": "Quy Hoạch Động: Bài Toán Balo 0/1 (0/1 Knapsack DP)",
        "time_complexity": "O(N * W)",
        "space_complexity": "O(W)",
        "active_curve": "O(N^2)",
        "csharp": (
            "// C# (Quy hoạch động mảng 1 chiều tối ưu bộ nhớ O(W))\n"
            "int[] dp = new int[W + 1];\n"
            "for (int i = 0; i < n; i++)\n"
            "    for (int w = W; w >= weights[i]; w--)\n"
            "        dp[w] = Math.Max(dp[w], dp[w - weights[i]] + values[i]);\n"
            "return dp[W];"
        ),
        "python": (
            "# Python 3 (1D Dynamic Programming duyệt ngược trọng lượng)\n"
            "dp = [0] * (W + 1)\n"
            "for w_i, v_i in zip(weights, values):\n"
            "    for w in range(W, w_i - 1, -1):\n"
            "        dp[w] = max(dp[w], dp[w - w_i] + v_i)\n"
            "return dp[W]"
        ),
        "sql_pseudo": (
            "-- Công thức Truy hồi Bellman:\n"
            "dp[i][w] = max( dp[i-1][w], dp[i-1][w - weight[i]] + value[i] )\n"
            "-- Mẹo tối ưu không gian từ O(N*W) xuống O(W):\n"
            "Duyệt w giảm dần từ W về weight[i] để không ghi đè trạng thái hàng i-1!"
        ),
        "notes": "Tại sao phải duyệt `w` lùi từ `W` về `weights[i]`? Vì nếu duyệt tiến từ nhỏ đến lớn, cùng một đồ vật thứ `i` sẽ bị chọn nhiều lần (biến thành bài toán **Unbounded Knapsack**)."
    },
    "two_sum_hash": {
        "title": "Truy Vấn Cặp Phần Tử & Bảng Băm O(N) (C# Dictionary / LINQ vs Python Dict)",
        "time_complexity": "O(N)",
        "space_complexity": "O(N)",
        "active_curve": "O(N)",
        "csharp": (
            "// C# (Dictionary<int, int> tra cứu phần bù O(1))\n"
            "var seen = new Dictionary<int, int>();\n"
            "for (int i = 0; i < nums.Length; i++)\n"
            "{\n"
            "    int comp = target - nums[i];\n"
            "    if (seen.TryGetValue(comp, out int idx)) return new[] { idx, i };\n"
            "    seen[nums[i]] = i;\n"
            "}"
        ),
        "python": (
            "# Python 3 (dict hash table O(1) average lookup)\n"
            "seen: dict[int, int] = {}\n"
            "for i, x in enumerate(nums):\n"
            "    if (target - x) in seen:\n"
            "        return [seen[target - x], i]\n"
            "    seen[x] = i"
        ),
        "sql_pseudo": (
            "-- SQL Self-Join vs Hash Join:\n"
            "SELECT a.idx, b.idx\n"
            "FROM nums a JOIN nums b ON a.val + b.val = :target AND a.idx < b.idx;\n"
            "-- Hash Table giảm từ O(N^2) vét cạn xuống O(N) duyệt 1 lần!"
        ),
        "notes": "Sử dụng `TryGetValue` trong C# chỉ băm khóa (hash key) **đúng 1 lần**, nhanh gấp đôi so với việc gọi `ContainsKey(k)` rồi lại truy cập `seen[k]`."
    }
}


async def api_polyglot_transpile_handler(request):
    try:
        data = await request.json()
    except Exception:
        data = {}

    preset_key = (data.get("preset") or "binary_search").strip()
    custom_code = (data.get("custom_code") or "").strip()

    item = POLYGLOT_PRESETS.get(preset_key) or POLYGLOT_PRESETS["binary_search"]
    custom_analysis = None

    if custom_code:
        for_count = len(re.findall(r"\b(for|foreach|while)\b", custom_code))
        has_sort = any(w in custom_code.lower() for w in [".sort", "orderby", "sorted("])
        if for_count >= 2:
            est_comp = "O(N^2)"
        elif has_sort:
            est_comp = "O(N log N)"
        elif for_count == 1:
            est_comp = "O(N)"
        else:
            est_comp = "O(1)"
        custom_analysis = {
            "detected_loops": for_count,
            "estimated_complexity": est_comp
        }

    return web.json_response({
        "ok": True,
        "title": item["title"],
        "time_complexity": item["time_complexity"],
        "space_complexity": item["space_complexity"],
        "active_curve": item["active_curve"],
        "csharp": item["csharp"],
        "python": item["python"],
        "sql_or_pseudo": item["sql_pseudo"],
        "complexity_note": item["notes"],
        "custom_analysis": custom_analysis,
        "result": item
    })


# ==============================================================================
# UNIMASTER AI v43.0 QUANTUM NEURO-LEARNING & ENGINEERING SUITE HANDLERS
# 1. Interactive SQL Sandbox & Execution Plan / LINQ Transpiler (/api/sql/sandbox-execute)
# 2. Step-by-Step Algorithm Time-Travel & Call-Stack Visualizer (/api/algo/step-visualizer)
# 3. AI Cornell Note-Taking Studio & Active Recall Generator (/api/ai/cornell-studio)
# 4. 6-Axis Competency Radar & 7-Day Exam Cramming Roadmap (/api/ai/cram-roadmap)
# ==============================================================================

def _seed_in_memory_sql_sandbox(conn):
    cur = conn.cursor()
    cur.executescript("""
        CREATE TABLE SinhVien (
            ma_sv TEXT PRIMARY KEY,
            ho_ten TEXT NOT NULL,
            khoa TEXT NOT NULL,
            lop TEXT NOT NULL,
            gpa REAL NOT NULL,
            nam_hoc INTEGER NOT NULL
        );
        INSERT INTO SinhVien VALUES
            ('SV01', 'Nguyễn Minh Khoa', 'CNTT', 'K48-CNTT1', 3.78, 2),
            ('SV02', 'Trần Ngọc Bảo Trâm', 'Y Dược', 'K48-YK1', 3.92, 2),
            ('SV03', 'Lê Hoàng Nam', 'CNTT', 'K48-CNTT1', 3.15, 2),
            ('SV04', 'Phạm Thị Thảo Vy', 'Y Dược', 'K48-DK1', 3.64, 2),
            ('SV05', 'Võ Quốc Huy', 'CNTT', 'K48-CNTT2', 2.85, 2),
            ('SV06', 'Đặng Khánh Linh', 'Y Dược', 'K48-YK1', 3.48, 2),
            ('SV07', 'Bùi Tuấn Kiệt', 'Kỹ Thuật Phần Mềm', 'K48-KTPM1', 3.55, 2);

        CREATE TABLE MonHoc (
            ma_mh TEXT PRIMARY KEY,
            ten_mh TEXT NOT NULL,
            so_tin_chi INTEGER NOT NULL,
            bo_mon TEXT NOT NULL
        );
        INSERT INTO MonHoc VALUES
            ('CS102', 'Lập trình Hướng đối tượng C#', 4, 'Công Nghệ Phần Mềm'),
            ('MA201', 'Toán Rời Rạc & Lý Thuyết Đồ Thị', 3, 'Toán Tin'),
            ('BC301', 'Hóa Sinh Y Học CTUMP', 4, 'Y Cơ Sở'),
            ('ST202', 'Xác Suất Thống Kê Y Sinh', 3, 'Toán Ứng Dụng'),
            ('PY105', 'Lập Trình Python Khoa Học', 3, 'Khoa Học Dữ Liệu');

        CREATE TABLE DiemThi (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ma_sv TEXT NOT NULL,
            ma_mh TEXT NOT NULL,
            diem_qt REAL NOT NULL,
            diem_thi REAL NOT NULL,
            diem_tk REAL NOT NULL,
            hoc_ky TEXT NOT NULL
        );
        INSERT INTO DiemThi (ma_sv, ma_mh, diem_qt, diem_thi, diem_tk, hoc_ky) VALUES
            ('SV01', 'CS102', 9.5, 9.0, 9.2, '2026-HK1'),
            ('SV01', 'MA201', 8.5, 8.8, 8.7, '2026-HK1'),
            ('SV01', 'PY105', 9.0, 9.4, 9.2, '2026-HK1'),
            ('SV02', 'BC301', 9.8, 9.5, 9.6, '2026-HK1'),
            ('SV02', 'ST202', 9.0, 9.2, 9.1, '2026-HK1'),
            ('SV03', 'CS102', 7.5, 6.8, 7.1, '2026-HK1'),
            ('SV03', 'MA201', 8.0, 7.5, 7.7, '2026-HK1'),
            ('SV04', 'BC301', 8.5, 8.8, 8.7, '2026-HK1'),
            ('SV04', 'ST202', 8.2, 8.0, 8.1, '2026-HK1'),
            ('SV05', 'CS102', 6.5, 5.8, 6.1, '2026-HK1'),
            ('SV06', 'BC301', 8.0, 8.4, 8.2, '2026-HK1'),
            ('SV07', 'CS102', 8.8, 8.6, 8.7, '2026-HK1');

        CREATE TABLE XetNghiemHoaSinh (
            ma_bn TEXT PRIMARY KEY,
            ten_bn TEXT NOT NULL,
            glucose_mmol REAL NOT NULL,
            hba1c_pct REAL NOT NULL,
            ast_ul INTEGER NOT NULL,
            alt_ul INTEGER NOT NULL,
            creatinin_umol INTEGER NOT NULL,
            chan_doan TEXT NOT NULL
        );
        INSERT INTO XetNghiemHoaSinh VALUES
            ('BN01', 'Lê Văn An', 11.4, 8.6, 32, 35, 92, 'Đái tháo đường Type 2'),
            ('BN02', 'Trần Thị Bình', 5.1, 5.4, 245, 310, 78, 'Viêm gan cấp tính'),
            ('BN03', 'Nguyễn Văn Cường', 5.6, 5.7, 28, 24, 285, 'Suy thận mạn độ 3'),
            ('BN04', 'Phạm Ngọc Dung', 4.9, 5.1, 22, 19, 68, 'Bình thường'),
            ('BN05', 'Hoàng Minh Đức', 14.2, 9.8, 40, 44, 165, 'ĐTĐ biến chứng thận'),
            ('BN06', 'Vũ Thị Mai', 5.3, 5.5, 180, 95, 81, 'Tổn thương gan do rượu (AST > ALT)');

        -- Aliases for English Presets
        CREATE VIEW students AS
            SELECT ma_sv AS student_id, ho_ten AS full_name, khoa AS major, lop AS class_name, gpa, nam_hoc AS academic_year
            FROM SinhVien;

        CREATE VIEW courses AS
            SELECT ma_mh AS course_id, ten_mh AS course_title, so_tin_chi AS credits, bo_mon AS course_dept
            FROM MonHoc;

        CREATE VIEW enrollments AS
            SELECT id, ma_sv AS student_id, ma_mh AS course_id, diem_qt AS midterm_score, diem_thi AS exam_score, diem_tk AS score,
                   CASE WHEN diem_tk >= 4.0 THEN 'Passed' ELSE 'Failed' END AS status
            FROM DiemThi;
    """)
    conn.commit()


def _analyze_sql_execution_and_linq(sql_text):
    up = sql_text.upper()
    join_type = "SINGLE_TABLE"
    if "LEFT JOIN" in up or "LEFT OUTER JOIN" in up:
        join_type = "LEFT_JOIN"
    elif "RIGHT JOIN" in up or "RIGHT OUTER JOIN" in up:
        join_type = "RIGHT_JOIN"
    elif "FULL JOIN" in up or "FULL OUTER JOIN" in up:
        join_type = "FULL_JOIN"
    elif "CROSS JOIN" in up:
        join_type = "CROSS_JOIN"
    elif "JOIN" in up:
        join_type = "INNER_JOIN"

    steps = []
    steps.append({
        "step": 1,
        "clause": "FROM & JOIN",
        "active": "FROM" in up,
        "desc": "Định vị các bảng nguồn và tạo tích Descartes / nối bảng theo điều kiện ON trước tiên."
    })
    if "WHERE" in up:
        steps.append({
            "step": 2,
            "clause": "WHERE",
            "active": True,
            "desc": "Lọc từng dòng dữ liệu thô thỏa điều kiện (chạy TRƯỚC khi gom nhóm GROUP BY, không dùng được hàm gộp ở đây)."
        })
    if "GROUP BY" in up:
        steps.append({
            "step": 3,
            "clause": "GROUP BY",
            "active": True,
            "desc": "Gom các dòng có cùng giá trị khóa thành từng cụm (bucket) để tính COUNT, AVG, SUM, MAX."
        })
    if "HAVING" in up:
        steps.append({
            "step": 4,
            "clause": "HAVING",
            "active": True,
            "desc": "Lọc các nhóm SAU khi đã GROUP BY (có thể dùng hàm gộp như AVG(diem_tk) >= 8.0)."
        })
    steps.append({
        "step": 5,
        "clause": "SELECT",
        "active": True,
        "desc": "Chiếu (Project) các cột cần lấy, tính biểu thức CASE WHEN hoặc Window Functions (RANK, ROW_NUMBER)."
    })
    if "ORDER BY" in up:
        steps.append({
            "step": 6,
            "clause": "ORDER BY",
            "active": True,
            "desc": "Sắp xếp tập kết quả cuối cùng theo thứ tự ASC / DESC (chạy gần cuối nên dùng được bí danh Alias ở SELECT)."
        })
    if "LIMIT" in up:
        steps.append({
            "step": 7,
            "clause": "LIMIT / OFFSET",
            "active": True,
            "desc": "Cắt lấy đúng số dòng đầu tiên sau khi đã sắp xếp hoàn tất."
        })

    # Generate smart C# LINQ equivalent hint
    if "GROUP BY" in up:
        linq_code = (
            "// التمثيل tương đương trong C# LINQ (Method & Query Syntax):\n"
            "var query = db.SinhViens\n"
            "    .Join(db.DiemThis, sv => sv.MaSv, d => d.MaSv, (sv, d) => new { sv, d })\n"
            "    .GroupBy(x => new { x.sv.MaSv, x.sv.HoTen, x.sv.Khoa })\n"
            "    .Select(g => new {\n"
            "        g.Key.MaSv,\n"
            "        g.Key.HoTen,\n"
            "        SoMon = g.Count(),\n"
            "        DiemTB = Math.Round(g.Average(x => x.d.DiemTk), 2)\n"
            "    })\n"
            "    .OrderByDescending(r => r.DiemTB)\n"
            "    .ToList();"
        )
    elif "LEFT JOIN" in up:
        linq_code = (
            "// C# LINQ Left Outer Join (GroupJoin + DefaultIfEmpty):\n"
            "var query = from sv in db.SinhViens\n"
            "            join d in db.DiemThis on sv.MaSv equals d.MaSv into svDiem\n"
            "            from d in svDiem.DefaultIfEmpty()\n"
            "            select new {\n"
            "                sv.MaSv,\n"
            "                sv.HoTen,\n"
            "                MaMh = d != null ? d.MaMh : \"(Chưa đăng ký)\",\n"
            "                DiemTk = d != null ? d.DiemTk : 0.0\n"
            "            };"
        )
    elif "XETNGHIEMHOASINH" in up:
        linq_code = (
            "// C# LINQ truy vấn Lâm sàng Hóa Sinh:\n"
            "var caBenh = db.XetNghiemHoaSinhs\n"
            "    .Where(bn => bn.GlucoseMmol >= 7.0 || bn.AstUl > 100 || bn.CreatininUmol > 130)\n"
            "    .OrderByDescending(bn => bn.GlucoseMmol)\n"
            "    .Select(bn => new { bn.MaBn, bn.TenBn, bn.GlucoseMmol, bn.ChanDoan })\n"
            "    .ToList();"
        )
    else:
        linq_code = (
            "// C# LINQ Inner Join + Filter + OrderBy:\n"
            "var query = db.DiemThis\n"
            "    .Join(db.SinhViens, d => d.MaSv, sv => sv.MaSv, (d, sv) => new { d, sv })\n"
            "    .Join(db.MonHocs, x => x.d.MaMh, mh => mh.MaMh, (x, mh) => new {\n"
            "        x.sv.MaSv, x.sv.HoTen, mh.TenMh, x.d.DiemTk\n"
            "    })\n"
            "    .Where(r => r.DiemTk >= 8.0)\n"
            "    .OrderByDescending(r => r.DiemTk)\n"
            "    .ToList();"
        )

    return join_type, steps, linq_code


async def api_sql_sandbox_execute_handler(request):
    try:
        data = await request.json()
    except Exception:
        data = {}

    sql = (data.get("sql") or "").strip()
    if not sql:
        sql = (
            "SELECT sv.ma_sv, sv.ho_ten, sv.khoa, mh.ten_mh, d.diem_tk\n"
            "FROM SinhVien sv\n"
            "INNER JOIN DiemThi d ON sv.ma_sv = d.ma_sv\n"
            "INNER JOIN MonHoc mh ON d.ma_mh = mh.ma_mh\n"
            "WHERE d.diem_tk >= 8.0\n"
            "ORDER BY d.diem_tk DESC;"
        )

    if len(sql) > 8000:
        _SECURITY_TELEMETRY["sql_blocked"] += 1
        return web.json_response({"ok": False, "error": "Truy vấn SQL quá dài (tối đa 8.000 ký tự)."}, status=400)

    # Security guard: allow only read-only queries in sandbox (Layer 1 regex + Layer 2 SQLite Authorizer + Layer 3 DoS timer)
    forbidden = re.search(r"\b(ATTACH|DETACH|PRAGMA|DROP|ALTER|VACUUM|LOAD_EXTENSION|INSERT|UPDATE|DELETE|REPLACE|CREATE)\b", sql, re.IGNORECASE)
    if forbidden:
        _SECURITY_TELEMETRY["sql_blocked"] += 1
        return web.json_response({
            "ok": False,
            "error": f"Lệnh '{forbidden.group(1)}' bị khóa trong môi trường Sandbox để đảm bảo an toàn."
        }, status=400)

    def _run_safe_sql():
        conn = sqlite3.connect(":memory:")
        try:
            _seed_in_memory_sql_sandbox(conn)
            allowed_actions = {
                sqlite3.SQLITE_SELECT,
                sqlite3.SQLITE_READ,
                sqlite3.SQLITE_FUNCTION,
                getattr(sqlite3, "SQLITE_RECURSIVE", 33),
            }
            def _authorizer(action, arg1, arg2, dbname, source):
                if action in allowed_actions:
                    return sqlite3.SQLITE_OK
                return sqlite3.SQLITE_DENY

            conn.set_authorizer(_authorizer)
            start_ts = time.perf_counter()
            op_budget = [0]
            def _progress():
                op_budget[0] += 1
                if op_budget[0] > 300 or (time.perf_counter() - start_ts) > 0.6:
                    return 1
                return 0
            conn.set_progress_handler(_progress, 500)

            cur = conn.cursor()
            t0 = time.perf_counter()
            cur.execute(sql)
            rows_raw = cur.fetchall()
            elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
            columns = [desc[0] for desc in (cur.description or [])]
            rows = [list(r) for r in rows_raw[:100]]

            plan_lines = []
            try:
                cur.execute(f"EXPLAIN QUERY PLAN {sql}")
                for pr in cur.fetchall():
                    plan_lines.append(str(pr[-1]))
            except Exception:
                plan_lines = ["SCAN TABLE (Sequential Table Scan in Memory)"]

            join_type, exec_steps, linq_code = _analyze_sql_execution_and_linq(sql)
            return {
                "ok": True,
                "sql": sql,
                "columns": columns,
                "rows": rows,
                "row_count": len(rows),
                "elapsed_ms": elapsed_ms,
                "join_type": join_type,
                "execution_steps": exec_steps,
                "query_plan": plan_lines,
                "linq_equivalent": linq_code,
            }
        finally:
            conn.close()

    try:
        result = await asyncio.to_thread(_run_safe_sql)
        return web.json_response(result)
    except sqlite3.OperationalError as e:
        err_s = str(e)
        if "interrupted" in err_s.lower():
            _SECURITY_TELEMETRY["sql_blocked"] += 1
            return web.json_response({"ok": False, "error": "Truy vấn bị ngắt do vượt quá giới hạn thời gian/CPU Sandbox (chống vòng lặp vô hạn)."}, status=400)
        return web.json_response({"ok": False, "error": f"Lỗi cú pháp hoặc quyền truy vấn SQL: {err_s}"})
    except Exception as e:
        return web.json_response({"ok": False, "error": f"Lỗi thực thi SQL Sandbox: {str(e)}"})


async def api_algo_step_visualizer_handler(request):
    try:
        data = await request.json()
    except Exception:
        data = {}

    algo = (data.get("algo") or "binary_search").strip()
    target = int(data.get("target") or 58)

    if algo == "binary_search":
        arr = [4, 9, 15, 22, 31, 45, 58, 67, 81, 94]
        frames = []
        low, high = 0, len(arr) - 1
        step_no = 1
        frames.append({
            "step": 0,
            "title": "Khởi tạo biên tìm kiếm",
            "array": arr,
            "pointers": {"low": low, "high": high},
            "active_indices": list(range(low, high + 1)),
            "eliminated_indices": [],
            "found_index": -1,
            "call_stack": [f"BinarySearch(arr, target={target}, low=0, high=9)"],
            "explanation": f"Khởi tạo con trỏ low = 0 (giá trị {arr[0]}) và high = {high} (giá trị {arr[high]}). Mảng đã được sắp xếp tăng dần."
        })
        eliminated = set()
        found_idx = -1
        while low <= high:
            mid = low + (high - low) // 2
            mid_val = arr[mid]
            if mid_val == target:
                found_idx = mid
                frames.append({
                    "step": step_no,
                    "title": f"Bước {step_no}: Tìm thấy đích tại mid = {mid}!",
                    "array": arr,
                    "pointers": {"low": low, "mid": mid, "high": high},
                    "active_indices": [mid],
                    "eliminated_indices": sorted(list(eliminated)),
                    "found_index": mid,
                    "call_stack": [
                        f"BinarySearch(target={target})",
                        f"mid = {low} + ({high}-{low})/2 = {mid}",
                        f"arr[{mid}] == {target} -> RETURN {mid}"
                    ],
                    "explanation": f"Tính mid = {mid}. Giá trị arr[{mid}] = {mid_val} khớp chính xác với target = {target}! Thuật toán kết thúc sau {step_no} bước (O(log2 N))."
                })
                break
            elif mid_val < target:
                for k in range(low, mid + 1):
                    eliminated.add(k)
                frames.append({
                    "step": step_no,
                    "title": f"Bước {step_no}: So sánh tại mid = {mid} (arr[{mid}] = {mid_val} < {target})",
                    "array": arr,
                    "pointers": {"low": low, "mid": mid, "high": high},
                    "active_indices": list(range(mid + 1, high + 1)),
                    "eliminated_indices": sorted(list(eliminated)),
                    "found_index": -1,
                    "call_stack": [
                        f"BinarySearch(low={low}, high={high})",
                        f"mid = {mid} (arr[mid]={mid_val} < {target})",
                        f"Dịch biên trái: low = mid + 1 = {mid + 1}"
                    ],
                    "explanation": f"Tại mid = {mid}, arr[{mid}] = {mid_val} nhỏ hơn {target}. Loại bỏ toàn bộ nửa bên trái từ chỉ số {low} đến {mid}, cập nhật low = {mid + 1}."
                })
                low = mid + 1
            else:
                for k in range(mid, high + 1):
                    eliminated.add(k)
                frames.append({
                    "step": step_no,
                    "title": f"Bước {step_no}: So sánh tại mid = {mid} (arr[{mid}] = {mid_val} > {target})",
                    "array": arr,
                    "pointers": {"low": low, "mid": mid, "high": high},
                    "active_indices": list(range(low, mid)),
                    "eliminated_indices": sorted(list(eliminated)),
                    "found_index": -1,
                    "call_stack": [
                        f"BinarySearch(low={low}, high={high})",
                        f"mid = {mid} (arr[mid]={mid_val} > {target})",
                        f"Dịch biên phải: high = mid - 1 = {mid - 1}"
                    ],
                    "explanation": f"Tại mid = {mid}, arr[{mid}] = {mid_val} lớn hơn {target}. Loại bỏ toàn bộ nửa bên phải từ chỉ số {mid} đến {high}, cập nhật high = {mid - 1}."
                })
                high = mid - 1
            step_no += 1

        if found_idx == -1:
            frames.append({
                "step": step_no,
                "title": "Kết thúc: Không tìm thấy phần tử (low > high)",
                "array": arr,
                "pointers": {"low": low, "high": high},
                "active_indices": [],
                "eliminated_indices": list(range(len(arr))),
                "found_index": -1,
                "call_stack": [f"low ({low}) > high ({high}) -> RETURN -1"],
                "explanation": f"Con trỏ low ({low}) đã vượt qua high ({high}). Kết luận phần tử {target} không tồn tại trong mảng, trả về -1."
            })

        return web.json_response({
            "ok": True,
            "algo": "binary_search",
            "name": "Tìm Kiếm Nhị Phân (Binary Search - O(log N))",
            "complexity": {"time": "O(log2 N)", "space": "O(1) Iterative"},
            "frames": frames
        })

    elif algo == "quicksort":
        arr = [38, 17, 49, 12, 65, 24, 30]
        frames = []
        pivot = arr[-1]
        i = -1
        frames.append({
            "step": 0,
            "title": f"Khởi tạo Phân hoạch Lomuto (Pivot = arr[6] = {pivot})",
            "array": list(arr),
            "pointers": {"i": i, "j": 0, "pivot": len(arr) - 1},
            "active_indices": [len(arr) - 1],
            "eliminated_indices": [],
            "found_index": len(arr) - 1,
            "call_stack": [
                "QuickSort(arr, low=0, high=6)",
                f"Partition(low=0, high=6) -> chọn pivot = {pivot} tại cuối mảng"
            ],
            "explanation": f"Chọn phần tử cuối cùng làm chốt (pivot = {pivot}). Con trỏ i = -1 đánh dấu ranh giới vùng các phần tử <= pivot."
        })
        step_no = 1
        for j in range(len(arr) - 1):
            cur_val = arr[j]
            if cur_val <= pivot:
                i += 1
                arr[i], arr[j] = arr[j], arr[i]
                frames.append({
                    "step": step_no,
                    "title": f"Bước {step_no}: arr[{j}] = {cur_val} <= pivot ({pivot}) -> Tăng i={i} & Hoán vị!",
                    "array": list(arr),
                    "pointers": {"i": i, "j": j, "pivot": len(arr) - 1},
                    "active_indices": [i, j],
                    "eliminated_indices": [],
                    "found_index": len(arr) - 1,
                    "call_stack": [
                        f"j = {j}: arr[{j}] ({cur_val}) <= {pivot}",
                        f"i++ -> i = {i}",
                        f"Swap(arr[{i}], arr[{j}])"
                    ],
                    "explanation": f"Vì arr[{j}] = {cur_val} <= pivot ({pivot}), ta tăng i lên {i} và hoán đổi arr[{i}] với arr[{j}] để gom phần tử nhỏ về vùng bên trái."
                })
            else:
                frames.append({
                    "step": step_no,
                    "title": f"Bước {step_no}: arr[{j}] = {cur_val} > pivot ({pivot}) -> Giữ nguyên",
                    "array": list(arr),
                    "pointers": {"i": i, "j": j, "pivot": len(arr) - 1},
                    "active_indices": [j],
                    "eliminated_indices": [],
                    "found_index": len(arr) - 1,
                    "call_stack": [
                        f"j = {j}: arr[{j}] ({cur_val}) > {pivot}",
                        f"Bỏ qua hoán vị, giữ i = {i}"
                    ],
                    "explanation": f"Vì arr[{j}] = {cur_val} lớn hơn pivot ({pivot}), nó thuộc vùng bên phải nên không cần hoán đổi, chỉ dịch j sang phải."
                })
            step_no += 1

        arr[i + 1], arr[-1] = arr[-1], arr[i + 1]
        pivot_final = i + 1
        frames.append({
            "step": step_no,
            "title": f"Bước cuối Partition: Đưa Pivot ({pivot}) về đúng vị trí chuẩn i+1 = {pivot_final}!",
            "array": list(arr),
            "pointers": {"pivot_fixed": pivot_final},
            "active_indices": [pivot_final],
            "eliminated_indices": [],
            "found_index": pivot_final,
            "call_stack": [
                f"Swap(arr[i+1={pivot_final}], arr[high=6])",
                f"RETURN pivot_index = {pivot_final} (Giá trị {pivot} đã cố định!)"
            ],
            "explanation": f"Hoán đổi pivot ({pivot}) vào chỉ số i+1 = {pivot_final}. Mọi phần tử bên trái ({arr[:pivot_final]}) đều <= {pivot}, và bên phải ({arr[pivot_final+1:]}) đều > {pivot}!"
        })

        return web.json_response({
            "ok": True,
            "algo": "quicksort",
            "name": "Phân Hoạch QuickSort Lomuto (O(N log N))",
            "complexity": {"time": "O(N log N) Avg", "space": "O(log N) Call Stack"},
            "frames": frames
        })

    elif algo == "recursion_fib":
        frames = [
            {
                "step": 0,
                "title": "Gọi hàm gốc: Fib(4) đẩy khung nhớ đầu tiên vào Call Stack",
                "array": [0, 1, "?", "?", "?"],
                "pointers": {"n": 4},
                "active_indices": [4],
                "eliminated_indices": [],
                "found_index": -1,
                "call_stack": ["[Frame #1] Fib(4) -> chờ Fib(3) + Fib(2)"],
                "explanation": "Khi gọi Fib(4), CPU cấp phát Stack Frame #1. Để tính Fib(4), hàm phải gọi đệ quy nhánh trái Fib(3) trước."
            },
            {
                "step": 1,
                "title": "Đào sâu nhánh trái: PUSH Fib(3) rồi PUSH Fib(2)",
                "array": [0, 1, "?", "?", "?"],
                "pointers": {"n": 2},
                "active_indices": [2, 3, 4],
                "eliminated_indices": [],
                "found_index": -1,
                "call_stack": [
                    "[Frame #1] Fib(4) -> chờ Fib(3)",
                    "[Frame #2] Fib(3) -> chờ Fib(2)",
                    "[Frame #3] Fib(2) -> gọi Fib(1) + Fib(0)"
                ],
                "explanation": "Ngăn xếp tăng lên 3 tầng theo nguyên lý LIFO (Vào sau - Ra trước). Fib(2) tiếp tục gọi xuống trường hợp cơ sở (Base Case)."
            },
            {
                "step": 2,
                "title": "Chạm điều kiện dừng (Base Case): Fib(1) = 1 và Fib(0) = 0",
                "array": [0, 1, 1, "?", "?"],
                "pointers": {"base": 1},
                "active_indices": [0, 1, 2],
                "eliminated_indices": [],
                "found_index": 2,
                "call_stack": [
                    "[Frame #1] Fib(4) -> chờ Fib(3)",
                    "[Frame #2] Fib(3) -> nhận Fib(2) = 1",
                    "[POP] Fib(2) = Fib(1) + Fib(0) = 1 + 0 = 1"
                ],
                "explanation": "Chạm Base Case n <= 1! Fib(2) hoàn tất với giá trị 1, giải phóng (POP) Frame #3 khỏi bộ nhớ Stack và trả kết quả về cho Fib(3)."
            },
            {
                "step": 3,
                "title": "Hoàn tất Fib(3) = 2 -> Quay lui tính nhánh phải Fib(2) của Fib(4)",
                "array": [0, 1, 1, 2, "?"],
                "pointers": {"n": 3},
                "active_indices": [3],
                "eliminated_indices": [],
                "found_index": 3,
                "call_stack": [
                    "[Frame #1] Fib(4) -> đã có Fib(3)=2, đang gọi Fib(2)",
                    "[Frame #2 - Mới] Fib(2) -> tính lại từ đầu (Overlapping Subproblem!)"
                ],
                "explanation": "Chú ý: Đệ quy thuần túy phải tính lại Fib(2) lần thứ 2 (Gối nhau bài toán con - gây độ phức tạp O(2^N)). Dùng Quy hoạch động / Memoization sẽ tra bảng ngay trong O(1)!"
            },
            {
                "step": 4,
                "title": "Tổng hợp kết quả cuối tại đỉnh gốc: Fib(4) = 2 + 1 = 3!",
                "array": [0, 1, 1, 2, 3],
                "pointers": {"result": 4},
                "active_indices": [4],
                "eliminated_indices": [],
                "found_index": 4,
                "call_stack": [
                    "[RETURN] Fib(4) = Fib(3) [2] + Fib(2) [1] = 3 (Stack trống hoàn toàn!)"
                ],
                "explanation": "Hàm gốc Fib(4) nhận đủ 2 nhánh (2 + 1 = 3), thu hồi Stack Frame cuối cùng và trả kết quả 3 về hàm Main()."
            }
        ]
        return web.json_response({
            "ok": True,
            "algo": "recursion_fib",
            "name": "Mô Phỏng Khung Ngăn Xếp Đệ Quy (Call Stack LIFO & Memoization)",
            "complexity": {"time": "O(2^N) Đệ quy / O(N) DP", "space": "O(N) Độ sâu Stack"},
            "frames": frames
        })

    else:
        # knapsack_dp
        frames = [
            {
                "step": 0,
                "title": "Khởi tạo mảng Quy hoạch động dp[0..4] = [0, 0, 0, 0, 0]",
                "array": [0, 0, 0, 0, 0],
                "pointers": {"W_max": 4},
                "active_indices": [0, 1, 2, 3, 4],
                "eliminated_indices": [],
                "found_index": -1,
                "call_stack": ["Khởi tạo dp[w] = 0 với mọi sức chứa w từ 0..4"],
                "explanation": "Bài toán Balo 0/1 với sức chứa tối đa W = 4kg và 3 vật phẩm: Vật 1 (1kg, $15), Vật 2 (2kg, $25), Vật 3 (3kg, $40)."
            },
            {
                "step": 1,
                "title": "Xét Vật 1 (nặng 1kg, giá trị 15): Cập nhật lùi w từ 4 về 1",
                "array": [0, 15, 15, 15, 15],
                "pointers": {"item": 1, "weight": 1},
                "active_indices": [1, 2, 3, 4],
                "eliminated_indices": [],
                "found_index": -1,
                "call_stack": [
                    "Vật #1 (w=1, v=15)",
                    "dp[w] = max(dp[w], dp[w-1] + 15) -> [0, 15, 15, 15, 15]"
                ],
                "explanation": "Với mọi sức chứa từ 1kg đến 4kg, ta đều bỏ vừa Vật 1 (1kg) và thu được giá trị 15."
            },
            {
                "step": 2,
                "title": "Xét Vật 2 (nặng 2kg, giá trị 25): Cập nhật lùi w từ 4 về 2",
                "array": [0, 15, 25, 40, 40],
                "pointers": {"item": 2, "weight": 2},
                "active_indices": [2, 3, 4],
                "eliminated_indices": [],
                "found_index": 3,
                "call_stack": [
                    "Vật #2 (w=2, v=25)",
                    "Tại w=3: max(dp[3]=15, dp[3-2] + 25 = 15 + 25 = 40)",
                    "Tại w=2: max(dp[2]=15, dp[0] + 25 = 25)"
                ],
                "explanation": "Tại w = 3kg: Kết hợp Vật 1 (1kg, $15) + Vật 2 (2kg, $25) đạt tổng giá trị 40! Duyệt lùi giúp không dùng lặp Vật 2 hai lần."
            },
            {
                "step": 3,
                "title": "Xét Vật 3 (nặng 3kg, giá trị 40): Tìm ra nghiệm tối ưu dp[4] = 55!",
                "array": [0, 15, 25, 40, 55],
                "pointers": {"item": 3, "optimal_W": 4},
                "active_indices": [4],
                "eliminated_indices": [],
                "found_index": 4,
                "call_stack": [
                    "Vật #3 (w=3, v=40)",
                    "Tại w=4: max(dp[4]=40, dp[4-3] + 40 = dp[1] + 40 = 15 + 40 = 55)",
                    "RETURN dp[4] = 55 (Chọn Vật 1 + Vật 3)"
                ],
                "explanation": "Tại sức chứa W = 4kg: So sánh giữ nguyên phương án cũ ($40) hay lấy Vật 3 (3kg, $40) + dp[1] ($15) = $55. Chọn phương án tối ưu $55!"
            }
        ]
        return web.json_response({
            "ok": True,
            "algo": "knapsack_dp",
            "name": "Quy Hoạch Động Balo 0/1 (0/1 Knapsack DP Table)",
            "complexity": {"time": "O(N * W)", "space": "O(W) 1D Array"},
            "frames": frames
        })


CORNELL_PRESETS = {
    "biochem_enzyme": {
        "title": "Động Học Enzyme & Các Cơ Chế Chất Ức Chế (Hóa Sinh CTUMP)",
        "subject": "Hóa Sinh Y Học (322 Câu CTUMP)",
        "cues": [
            {
                "cue_question": "1. Hằng số Michaelis $K_m$ có ý nghĩa sinh học gì?",
                "key_term": "Ái lực Enzyme - Cơ chất ($K_m$)",
                "note_detail": "$K_m$ là nồng độ cơ chất $[S]$ mà tại đó tốc độ phản ứng bằng một nửa tốc độ cực đại ($v_0 = V_{\\max}/2$). $K_m$ là hằng số đặc trưng cho mỗi cặp enzyme-cơ chất, KHÔNG phụ thuộc nồng độ enzyme $[E]$.",
                "formula_or_code": "v0 = (Vmax * [S]) / (Km + [S])  |  Km nhỏ <=> Ái lực CAO",
                "exam_trap": "Bẫy thi kinh điển: Tăng nồng độ enzyme [E] làm tăng Vmax nhưng KHÔNG làm thay đổi Km!"
            },
            {
                "cue_question": "2. Phân biệt Ức chế Cạnh tranh vs Không cạnh tranh?",
                "key_term": "Competitive vs Non-competitive",
                "note_detail": "• Ức chế cạnh tranh (I giống S, tranh TTHĐ): $V_{\\max}$ KHÔNG ĐỔI, $K_m$ TĂNG (giải độc được bằng cách tăng $[S]$ thật cao, ví dụ truyền Ethanol giải độc Methanol).\n• Ức chế không cạnh tranh (I gắn vào vị trí dị lập thể): $K_m$ KHÔNG ĐỔI, $V_{\\max}$ GIẢM.",
                "formula_or_code": "Cạnh tranh: Km' = α.Km, Vmax' = Vmax\nKhông cạnh tranh: Km' = Km, Vmax' = Vmax / α",
                "exam_trap": "Trên đồ thị Lineweaver-Burk: Cạnh tranh cắt nhau trên trục tung (1/Vmax); Không cạnh tranh cắt nhau trên trục hoành (-1/Km)!"
            },
            {
                "cue_question": "3. Isoenzyme LDH và CK dùng chẩn đoán nhồi máu cơ tim như thế nào?",
                "key_term": "Isoenzyme Tim mạch (CK-MB, LDH1)",
                "note_detail": "Cơ tim giàu **CK-MB** (CK2) và **LDH1 ($H_4$)**. Khi nhồi máu cơ tim cấp, CK-MB tăng sớm (4-6h, đỉnh 24h), còn tỉ lệ **LDH1 > LDH2** (hiện tượng đảo ngược tỉ số LDH1/LDH2 > 1) xuất hiện muộn và kéo dài.",
                "formula_or_code": "Cơ tim: LDH1 (H4) & CK-MB (MB)\nGan & Cơ xương: LDH5 (M4) & CK-MM (MM)",
                "exam_trap": "Bình thường trong huyết tương LDH2 > LDH1. Khi LDH1 > LDH2 gọi là 'Flipped LDH' đặc hiệu cho hoại tử cơ tim hoặc tán huyết!"
            }
        ],
        "summary": "Động học Michaelis-Menten xoay quanh 2 thông số cốt lõi: Km phản ánh nghịch đảo ái lực của enzyme với cơ chất, còn Vmax phản ánh năng lực xúc tác tối đa khi bão hòa. Mọi bài toán chất ức chế trong đề thi CTUMP đều giải quyết được bằng quy tắc: Cạnh tranh làm tăng Km (Vmax giữ nguyên), Không cạnh tranh làm giảm Vmax (Km giữ nguyên), và Phi cạnh tranh làm giảm cả hai theo cùng tỷ lệ.",
        "mini_quiz": [
            {
                "q": "Khi có mặt chất ức chế cạnh tranh, thông số động học nào của enzyme thay đổi?",
                "options": ["Km tăng, Vmax không đổi", "Km giảm, Vmax không đổi", "Km không đổi, Vmax giảm", "Cả Km và Vmax đều giảm"],
                "ans": 0,
                "exp": "Chất ức chế cạnh tranh làm giảm ái lực biểu kiến của enzyme với cơ chất nên Km tăng, nhưng nếu tăng [S] vô cực vẫn đạt lại Vmax ban đầu."
            },
            {
                "q": "Isoenzyme nào của Lactate Dehydrogenase (LDH) chiếm ưu thế đặc trưng ở mô cơ tim và hồng cầu?",
                "options": ["LDH1 (H4)", "LDH3 (H2M2)", "LDH4 (HM3)", "LDH5 (M4)"],
                "ans": 0,
                "exp": "LDH1 gồm 4 chuỗi H (Heart - H4) đặc trưng cho mô hiếu khí như cơ tim và hồng cầu."
            }
        ]
    },
    "csharp_oop_solid": {
        "title": "4 Trụ Cột OOP C# (.NET) & Cơ Chế Đa Hình V-Table",
        "subject": "Lập Trình Hướng Đối Tượng C#",
        "cues": [
            {
                "cue_question": "1. Khi nào dùng từ khóa `virtual`/`override` khác với `new` (Method Hiding)?",
                "key_term": "Runtime Polymorphism vs Method Hiding",
                "note_detail": "• `virtual` + `override`: Liên kết động lúc chạy (Late Binding / V-Table). Khi khai báo kiểu lớp cha `HinhHoc h = new HinhTron()`, gọi `h.TinhDienTich()` sẽ chạy hàm của lớp con `HinhTron`.\n• Từ khóa `new`: Che khuất phương thức (Early Binding), gọi theo kiểu khai báo biến (`HinhHoc`) chứ không theo đối tượng thực tế!",
                "formula_or_code": "Cha p = new Con();\np.HamOverride(); // Chạy của Con (Đa hình thực sự)\np.HamNewHiding(); // Chạy của Cha (Che khuất tĩnh)",
                "exam_trap": "Đề thi C# rất hay hỏi kết quả in ra màn hình khi gán `Base b = new Derived()` rồi gọi hàm đánh dấu `new` thay vì `override`!"
            },
            {
                "cue_question": "2. Phân biệt `abstract class` và `interface` trong C#?",
                "key_term": "Trừu tượng hóa (Abstraction)",
                "note_detail": "• `abstract class`: Quan hệ **IS-A** (Bản chất kế thừa đơn: 1 lớp chỉ kế thừa tối đa 1 lớp cha), có thể chứa biến thành viên (fields), constructor và phương thức có thân.\n• `interface`: Quan hệ **CAN-DO** (Hợp đồng hành vi), một lớp C# có thể thực thi **đa giao diện (Multiple Interfaces)**.",
                "formula_or_code": "public class SinhVienY : Nguoi, IThucTapLamSang, IXetNghiem { ... }",
                "exam_trap": "Trong C#, không thể viết `new HinhHoc()` nếu `HinhHoc` là `abstract class` hoặc `interface` (Lỗi biên dịch CS0144)!"
            },
            {
                "cue_question": "3. Đóng gói (Encapsulation) với Property `get; set;` bảo vệ dữ liệu ra sao?",
                "key_term": "Encapsulation & Validation",
                "note_detail": "Đặt trường dữ liệu là `private _diem` và mở truy cập qua `public double Diem { get; set; }` giúp kiểm tra tính hợp lệ (ví dụ chặn điểm âm `< 0` hoặc `> 10`) trước khi gán vào vùng nhớ đối tượng.",
                "formula_or_code": "public double Diem {\n  get => _diem;\n  set => _diem = (value >= 0 && value <= 10) ? value : throw new ArgumentOutOfRangeException();\n}",
                "exam_trap": "Nếu trong `set` của Property lại viết `Diem = value;` (gọi chính tên Property thay vì biến `_diem`) sẽ gây đệ quy vô tận `StackOverflowException`!"
            }
        ],
        "summary": "Lập trình Hướng đối tượng C# đặt trọng tâm vào 4 tính chất: Đóng gói (che giấu dữ liệu nội bộ bằng private + Property), Kế thừa (tái sử dụng code lớp cha bằng dấu `:`), Đa hình (ghi đè hành vi động qua cặp `virtual/override`), và Trừu tượng (`abstract class` & `interface`). Nắm vững sự khác biệt giữa `override` và `new` là chìa khóa đạt điểm tuyệt đối phần đọc hiểu code.",
        "mini_quiz": [
            {
                "q": "Trong C#, một lớp con có thể kế thừa trực tiếp từ bao nhiêu lớp cha (class) và bao nhiêu giao diện (interface)?",
                "options": ["Tối đa 1 class và nhiều interface", "Nhiều class và 1 interface", "Tối đa 1 class và 1 interface", "Không giới hạn số class cha"],
                "ans": 0,
                "exp": "C# chỉ hỗ trợ đơn kế thừa đối với class để tránh bài toán kim cương (Diamond Problem), nhưng cho phép thực thi không giới hạn số lượng interface."
            }
        ]
    },
    "discrete_graph": {
        "title": "Toán Rời Rạc: Euler, Hamilton, Logic & Cây Khung",
        "subject": "Toán Rời Rạc",
        "cues": [
            {
                "cue_question": "1. Điều kiện cần và đủ để đồ thị vô hướng liên thông có Chu trình Euler và Đường đi Euler?",
                "key_term": "Định lý Euler (Bậc của đỉnh)",
                "note_detail": "• Có **Chu trình Euler** (đi qua mọi CẠNH đúng 1 lần rồi quay về đỉnh xuất phát) $\\iff$ **Tất cả các đỉnh đều có bậc CHẴN**.\n• Có **Đường đi Euler** (không khép kín) $\\iff$ Đồ thị có **đúng 0 hoặc 2 đỉnh bậc LẺ** (xuất phát ở 1 đỉnh bậc lẻ và kết thúc ở đỉnh bậc lẻ còn lại).",
                "formula_or_code": "∑ deg(v) = 2.|E| (Bổ đề bắt tay: Số đỉnh bậc lẻ luôn là một số CHẴN!)",
                "exam_trap": "Nếu đề bài cho đồ thị có 4 đỉnh bậc lẻ -> Kết luận ngay: KHÔNG có chu trình Euler và cũng KHÔNG có đường đi Euler!"
            },
            {
                "cue_question": "2. Tính chất số cạnh và chu trình của Cây (Tree) gồm $n$ đỉnh?",
                "key_term": "Cây & Cây khung nhỏ nhất (MST)",
                "note_detail": "Một đồ thị vô hướng $G$ gồm $n$ đỉnh là một **Cây** khi và chỉ khi nó liên thông, không có chu trình, và có **đúng $n - 1$ cạnh**. Thêm bất kỳ 1 cạnh nào vào cây sẽ tạo ra đúng 1 chu trình đơn.",
                "formula_or_code": "|V| = n  ==>  Số cạnh của Cây |E| = n - 1  |  Số cây khung của Kn là n^(n-2) (Công thức Cayley)",
                "exam_trap": "Đề hỏi: Đồ thị liên thông 12 đỉnh, 18 cạnh cần bỏ đi ít nhất bao nhiêu cạnh để trở thành cây khung? Đáp án: 18 - (12 - 1) = 7 cạnh!"
            }
        ],
        "summary": "Toán Rời Rạc tập trung vào Logic Mệnh đề, Tập hợp & Tổ hợp đếm, Quan hệ tương đương/thứ tự, Bậc đỉnh Euler/Hamilton và số cạnh cây n-1.",
        "mini_quiz": [
            {
                "q": "Một đồ thị liên thông có 10 đỉnh và 15 cạnh. Phải loại bỏ bao nhiêu cạnh để thu được một cây khung (Spanning Tree)?",
                "options": ["6 cạnh", "5 cạnh", "4 cạnh", "9 cạnh"],
                "ans": 0,
                "exp": "Cây khung của 10 đỉnh luôn có đúng n - 1 = 9 cạnh. Do đó số cạnh cần loại bỏ là 15 - 9 = 6 cạnh."
            }
        ]
    },
    "algorithms_ctdl": {
        "title": "Giải Thuật & CTDL: Big-O, Dijkstra, AVL, QuickSort & DP",
        "subject": "Giải Thuật (CTDL & Giải Thuật)",
        "cues": [
            {
                "cue_question": "1. Khi nào thuật toán Dijkstra chạy SAI và cần thay bằng Bellman-Ford?",
                "key_term": "Giới hạn Dijkstra ($O(E \\log V)$) vs Bellman-Ford ($O(V \\cdot E)$)",
                "note_detail": "Thuật toán **Dijkstra** dựa trên chiến lược Tham lam (Greedy): một khi đỉnh $u$ đã được cố định nhãn nhỏ nhất thì không xét lại. Do đó, Dijkstra chỉ đúng khi **mọi trọng số cạnh không âm ($w(u,v) \\ge 0$)**. Nếu có cạnh trọng số âm, bắt buộc phải dùng **Bellman-Ford**.",
                "formula_or_code": "Relax(u, v): if d[u] + w(u,v) < d[v] then d[v] = d[u] + w(u,v)",
                "exam_trap": "Cộng một hằng số C vào mọi cạnh KHÔNG bảo toàn đường đi ngắn nhất vì đường đi nhiều cạnh bị cộng thêm nhiều lần!"
            },
            {
                "cue_question": "2. Phân biệt QuickSort, MergeSort và độ phức tạp Big-O trường hợp xấu nhất?",
                "key_term": "Chia để trị (Divide & Conquer)",
                "note_detail": "**MergeSort** luôn $O(n \\log n)$ ở mọi trường hợp nhưng tốn $O(n)$ RAM phụ. **QuickSort** chạy nhanh tại chỗ ($O(\\log n)$ stack) ở mức $O(n \\log n)$, nhưng sẽ tụt xuống $O(n^2)$ nếu chọn pivot luôn là min/max trên mảng đã sắp xếp.",
                "formula_or_code": "Master Theorem: T(n) = 2T(n/2) + O(n) => Theta(n log n)",
                "exam_trap": "Cây BST không cân bằng khi chèn dãy tăng dần cũng suy biến thành $O(n)$; phải dùng cây AVL ($|h_L - h_R| \\le 1$)."
            }
        ],
        "summary": "Giải Thuật (CTDL & GT) đánh giá tốc độ tăng trưởng Big-O, phân tích đệ quy/DP, sắp xếp QuickSort/MergeSort/HeapSort, tìm đường đi Dijkstra/BFS/DFS và cân bằng cây AVL.",
        "mini_quiz": [
            {
                "q": "Độ phức tạp thời gian trong trường hợp XẤU NHẤT (worst-case) của QuickSort chuẩn và MergeSort lần lượt là gì?",
                "options": ["O(n²) và O(n log n)", "O(n log n) và O(n²)", "O(n) và O(n log n)", "Đều là O(n log n)"],
                "ans": 0,
                "exp": "QuickSort suy biến thành O(n²) khi phân hoạch lệch tối đa, trong khi MergeSort luôn chia đôi đều nên giữ O(n log n)."
            }
        ]
    }
}


async def api_cornell_studio_handler(request):
    try:
        data = await request.json()
    except Exception:
        data = {}

    preset_key = (data.get("preset") or "biochem_enzyme").strip()
    raw_text = (data.get("raw_text") or "").strip()
    custom_title = (data.get("title") or "").strip()

    if raw_text:
        # Parse raw study text into structured Cornell Cues + Notes + Summary
        lines = [ln.strip() for ln in re.split(r"[\n\r]+", raw_text) if ln.strip()]
        cues = []
        chunk_size = max(1, (len(lines) + 2) // 3)
        for idx in range(0, len(lines), chunk_size):
            segment = " ".join(lines[idx:idx + chunk_size])
            first_words = " ".join(segment.split()[:7])
            cues.append({
                "cue_question": f"Câu hỏi trọng tâm #{len(cues)+1}: Bản chất của '{first_words}...' là gì?",
                "key_term": f"Ý cốt lõi #{len(cues)+1}",
                "note_detail": segment,
                "formula_or_code": "📌 Ghi nhớ từ khóa & cơ chế chính trong đoạn trên",
                "exam_trap": "Chú ý các mệnh đề phủ định (KHÔNG, NGOẠI TRỪ) hoặc điều kiện biên khi vào phòng thi!"
            })
        note_obj = {
            "title": custom_title or "Sổ Tay Ghi Chép Cornell Tự Động Từ Tài Liệu",
            "subject": "Tài Liệu Cá Nhân Hóa AI",
            "cues": cues[:5],
            "summary": f"Tóm tắt Cornell: Tài liệu gồm {len(cues)} luận điểm cốt lõi. Hãy bật chế độ 'Che Cột Phải (Active Recall)' và tự trả lời các câu hỏi ở cột trái trước khi lật mở đáp án để tăng 250% khả năng ghi nhớ dài hạn.",
            "mini_quiz": [
                {
                    "q": f"Đâu là nội dung trọng tâm được đề cập ngay đầu ghi chép '{custom_title or 'Tài liệu'}'?",
                    "options": [
                        lines[0][:95] if lines else "Nội dung cốt lõi số 1",
                        "Một giả thuyết ngụy biện không có trong tài liệu",
                        "Thông số ngẫu nhiên không liên quan đến cơ chế",
                        "Đáp án nhiễu dùng để kiểm tra phản xạ"
                    ],
                    "ans": 0,
                    "exp": "Được trích xuất trực tiếp từ luận điểm đầu tiên trong ghi chép Cornell của bạn."
                }
            ]
        }
        return web.json_response({"ok": True, "cornell": note_obj})

    item = CORNELL_PRESETS.get(preset_key) or CORNELL_PRESETS["biochem_enzyme"]
    return web.json_response({"ok": True, "cornell": item})


async def api_cram_roadmap_handler(request):
    stats = db.get_stats()
    history = stats.get("recent_exams") or []
    mistakes = stats.get("mistakes") or []
    subj_stats = stats.get("subject_stats") or []

    total_exams = int(stats.get("total_exams") or 0)
    avg_score = float(stats.get("avg_score") or 72.0)
    due_cards = int(stats.get("due_flashcards") or 12)

    # Calculate 6-axis radar scores (0..100)
    theory_acc = min(98, max(45, int(round(avg_score))))
    code_algo = min(96, max(50, int(round(avg_score * 0.92 + min(12, total_exams * 2)))))
    biochem_clin = min(97, max(48, int(round(avg_score * 0.95 + 4))))
    spaced_mem = min(95, max(42, 100 - min(50, due_cards * 2)))
    exam_speed = min(96, max(55, 74 + min(20, total_exams * 2)))
    trap_immunity = min(95, max(45, 85 - min(35, len(mistakes) * 2)))

    axes = [
        {"key": "theory", "label": "Lý Thuyết Cốt Lõi", "score": theory_acc},
        {"key": "code", "label": "Giải Thuật & Code OOP", "score": code_algo},
        {"key": "biochem", "label": "Cơ Chế Hóa Sinh / Y Sinh", "score": biochem_clin},
        {"key": "memory", "label": "Trí Nhớ Dài Hạn (SM-2)", "score": spaced_mem},
        {"key": "speed", "label": "Tốc Độ Phản Xạ Thi", "score": exam_speed},
        {"key": "trap", "label": "Kháng Bẫy Đề Thi", "score": trap_immunity}
    ]

    priorities = []
    for s in subj_stats[:6]:
        s_avg = float(s.get("avg_score") or 0)
        s_cnt = int(s.get("exam_count") or 0)
        if s_cnt == 0 or s_avg < 65:
            level = "CRITICAL"
            badge = "🔥 ƯU TIÊN SỐ 1"
            advice = "Cần ôn ngay Sổ tay Cornell + Làm đề 20 câu phân tích sâu."
        elif s_avg < 82:
            level = "HIGH"
            badge = "⚡ CẦN Bứt Phá"
            advice = "Tập trung quét sạch Sổ tay câu sai và luyện phản xạ Blitz."
        else:
            level = "STABLE"
            badge = "🛡️ VỮNG VÀNG"
            advice = "Duyệt thẻ nhớ 3D Flashcards 5 phút/ngày để giữ đỉnh đường cong Ebbinghaus."
        priorities.append({
            "subject_id": s.get("id"),
            "name": s.get("name"),
            "exam_count": s_cnt,
            "avg_score": round(s_avg, 1),
            "level": level,
            "badge": badge,
            "advice": advice
        })

    if not priorities:
        priorities = [
            {"subject_id": 5, "name": "Hóa Sinh Y Học CTUMP (322 Câu)", "exam_count": total_exams, "avg_score": round(avg_score, 1), "level": "CRITICAL", "badge": "🔥 ƯU TIÊN SỐ 1", "advice": "Ôn tập 8 chuyên đề Chuyển hóa & Động học Enzyme Michaelis-Menten."},
            {"subject_id": 21, "name": "Toán Rời Rạc", "exam_count": total_exams, "avg_score": round(avg_score, 1), "level": "HIGH", "badge": "⚡ SẮP THI 27/11", "advice": "Ôn Logic mệnh đề, Hệ đếm tổ hợp, Đồ thị Euler/Hamilton & Cây khung MST."},
            {"subject_id": 82, "name": "Giải Thuật (CTDL & Giải Thuật)", "exam_count": total_exams, "avg_score": round(avg_score, 1), "level": "HIGH", "badge": "⚡ CẦN BỨT PHÁ", "advice": "Thực hành phân tích Big-O, QuickSort/MergeSort, Cây AVL và Quy hoạch động."}
        ]

    schedule = [
        {
            "day": "Chặng 1 (Ngày 1 - 2)",
            "title": "Xây Nền Cơ Chế & Ghi Chép Cornell Chủ Động",
            "focus": "Nắm chắc 100% công thức gốc, tránh học vẹt đáp án.",
            "tasks": [
                "Mở Sổ Tay Ghi Chép Cornell AI: Tự nhẩm cột trái (Active Recall) cho Hóa Sinh & OOP C#.",
                "Dùng Phòng Lab Động học Enzyme & Đồ thị Dijkstra để nhìn tận mắt sự dịch chuyển thông số.",
                "Chuyển hóa các câu khó thành Thẻ nhớ SM-2."
            ],
            "cta_label": "Mở Sổ Tay Cornell AI",
            "cta_action": "cornell"
        },
        {
            "day": "Chặng 2 (Ngày 3 - 4)",
            "title": "Thực Chiến Code, Truy Vấn SQL & Gỡ Rối Giải Thuật",
            "focus": "Tối ưu điểm thực hành lập trình và bài tập tự luận tính toán.",
            "tasks": [
                "Chạy Máy Chiếu Thuật Toán (Time-Travel Debugger) để hiểu rõ Binary Search, QuickSort và Call Stack đệ quy.",
                "Thực hành Phòng Lab SQL Trực Quan: Viết truy vấn INNER/LEFT JOIN và GROUP BY HAVING.",
                "Làm 5 bài tập C# / Python có chấm Unit Test tự động."
            ],
            "cta_label": "Mở Phòng Lab SQL & Code",
            "cta_action": "sql_sandbox"
        },
        {
            "day": "Chặng 3 (Ngày 5 - 6)",
            "title": "Diệt Lỗ Hổng Sổ Tay Câu Sai & Phản Biện Socratic",
            "focus": "Kháng hoàn toàn các câu hỏi bẫy phủ định (NGOẠI TRỪ, KHÔNG ĐÚNG).",
            "tasks": [
                f"Quét sạch {len(mistakes)} câu trong Sổ Tay Câu Sai kèm giải thích AI chuyên sâu.",
                "Vào Đấu Trường Săn Ngụy Biện (Devil's Advocate) và Phòng Vấn Đáp 1-1 Viva Voce.",
                "Bật sóng não Gamma 40Hz + Pomodoro 25 phút khi luyện đề tổng hợp."
            ],
            "cta_label": "Vào Phòng Thi Vấn Đáp",
            "cta_action": "viva"
        },
        {
            "day": "Chặng 4 (24 Giờ Trước Giờ G)",
            "title": "Tổng Duyệt Tốc Độ Cao & Giữ Đỉnh Trí Nhớ Ebbinghaus",
            "focus": "Đưa tỷ lệ lưu giữ kiến thức R(t) lên trên 92% đúng giờ vào phòng thi.",
            "tasks": [
                f"Ôn nhanh {due_cards} thẻ Flashcard đến hạn hôm nay (không nhồi thêm kiến thức quá mới).",
                "Kiểm tra Dự báo Điểm thi Ebbinghaus 95% CI và nghỉ ngơi sóng Alpha 10Hz trước khi thi."
            ],
            "cta_label": "Xem Dự Báo Điểm Ebbinghaus",
            "cta_action": "ebbinghaus"
        }
    ]

    return web.json_response({
        "ok": True,
        "axes": axes,
        "priorities": priorities,
        "schedule": schedule,
        "summary": {
            "total_exams": total_exams,
            "avg_score": round(avg_score, 1),
            "mistake_count": len(mistakes),
            "due_cards": due_cards
        }
    })


# ==============================================================================
# UNIMASTER AI v44.0: HYPER-LEARNING & ENGINEERING STUDIO ENGINES
# ==============================================================================

CLINICAL_CASES_DB = {
    "dka": {
        "id": "dka",
        "title": "Toan Ceton Do Đái Tháo Đường (DKA)",
        "patient": "Nguyễn Văn H., 24 tuổi, Nam",
        "chief_complaint": "Mệt lả, lơ mơ, buồn nôn, thở dốc mùi táo chín",
        "history": "Tiền sử ĐTĐ Type 1 từ năm 16 tuổi. 2 ngày trước bị viêm họng sốt nhẹ, tự ý ngưng tiêm Insulin vì nghĩ 'không ăn được nhiều thì không cần tiêm'.",
        "vitals": {"bp": "90/60 mmHg", "hr": "118 l/p", "rr": "28 l/p (Kussmaul)", "temp": "37.6°C", "spo2": "96%", "gcs": "13 điểm"},
        "physical_exam": "Môi khô nứt nẻ, véo da mất rất chậm (> 3 giây), nhãn cầu mềm trũng. Tim nhịp nhanh đều, không âm thổi. Phổi rì rào phế nang êm 2 bên. Bụng mềm, ấn đau nhẹ thượng vị mơ hồ, không có phản ứng thành bụng.",
        "available_labs": {
            "glucose": {
                "name": "Đường huyết mao mạch & tĩnh mạch",
                "val": "32.5 mmol/L",
                "ref": "3.9 - 6.4 mmol/L",
                "status": "critical_high",
                "mechanism": "Thiếu hụt Insulin tuyệt đối làm tế bào không thu nạp được Glucose, đồng thời gan tăng tân tạo và ly giải Glycogen dữ dội."
            },
            "abg": {
                "name": "Khí máu động mạch (ABG)",
                "val": "pH 7.12 | PaCO2 22 mmHg | HCO3- 9.5 mmol/L | PaO2 95 mmHg",
                "ref": "pH 7.35-7.45 | PaCO2 35-45 | HCO3 22-28",
                "status": "critical_low",
                "mechanism": "Toan chuyển hóa tăng Anion Gap do tích tụ axit Acetoacetic và Beta-hydroxybutyric. PaCO2 giảm phản ánh sự bù trừ tối đa qua hô hấp (thở Kussmaul đào thải CO2)."
            },
            "electrolytes": {
                "name": "Điện giải đồ máu (Ion đồ)",
                "val": "Na+ 131 | K+ 5.6 | Cl- 95 mmol/L",
                "ref": "Na: 135-145 | K: 3.5-5.0 | Cl: 98-106",
                "status": "warning",
                "mechanism": "Anion Gap = Na+ - (Cl- + HCO3-) = 131 - (95 + 9.5) = 26.5 mmol/L (Bình thường <= 12). K+ huyết tương tăng giả tạo do toan máu đẩy K+ từ trong tế bào ra ngoài, dù tổng lượng Kali toàn cơ thể đang bị cạn kiệt do bài niệu thẩm thấu!"
            },
            "urine": {
                "name": "Tổng phân tích nước tiểu 10 thông số",
                "val": "Glucose (++++), Ceton (+++), Protein (-), Hồng cầu (-)",
                "ref": "Âm tính",
                "status": "critical_high",
                "mechanism": "Ngưỡng thận đối với Glucose là ~10 mmol/L, nồng độ máu 32.5 khiến Glucose tràn ngập vào ống thận gây bài niệu thẩm thấu mất 5-8 lít nước."
            },
            "ecg": {
                "name": "Điện tâm đồ 12 chuyển đạo (ECG)",
                "val": "Nhịp nhanh xoang 118 ck/p, sóng T nhọn đối xứng ở V2-V4, khoảng PR và QRS bình thường",
                "ref": "Bình thường",
                "status": "warning",
                "mechanism": "Sóng T nhọn đối xứng phản ánh tình trạng tăng nồng độ Kali ngoại bào trên màng tế bào cơ tim."
            }
        },
        "diagnosis_benchmark": {
            "primary": "Nhiễm toan ceton do đái tháo đường (DKA) mức độ nặng / ĐTĐ Type 1",
            "differentials": ["Hôn mê tăng áp lực thẩm thấu (HHS)", "Toan lactic do nhiễm trùng huyết", "Suy thận cấp vô niệu"],
            "golden_management": [
                "1. Bù dịch tích cực đầu tiên: NaCl 0.9% 1000 - 1500 ml trong giờ đầu tiên để khôi phục thể tích tuần hoàn hữu hiệu.",
                "2. Kiểm tra Kali TRƯỚC KHI tiêm Insulin: Nếu K+ < 3.3 mmol/L thì TUYỆT ĐỐI CHƯA ĐƯỢC DÙNG INSULIN (phải bù K+ trước vì Insulin sẽ kéo K+ vào nội bào gây ngừng tim do tụt K+).",
                "3. Liều Insulin Regular: Truyền tĩnh mạch liên tục 0.1 đơn vị/kg/giờ (không cần bolus nếu truyền liên tục).",
                "4. Bù Kali: Duy trì K+ máu từ 4.0 - 5.0 mmol/L ngay khi K+ < 5.2 mmol/L và bệnh nhân có nước tiểu.",
                "5. Khi Glucose máu giảm xuống dưới 14 mmol/L (250 mg/dL): Phải thêm dịch Glucose 5% song song với NaCl để tránh hạ đường huyết và phù não."
            ],
            "clinical_traps": [
                "BẪY TỬ VONG #1: Tiêm ngay liều cao Insulin khi chưa có kết quả điện giải đồ Kali máu. Nếu bệnh nhân bị tụt Kali tiềm ẩn, Insulin làm Kali tụt đột ngột vào tế bào gây rung thất ngừng tuần hoàn!",
                "BẪY THI CỬ #2: Bù Natri Bicarbonate vội vã. Chỉ định bù Bicarbonate cực kỳ hạn chế (chỉ khi pH < 6.9 kéo dài) vì nguy cơ gây toan nội bào nghịch đảo và hạ Kali máu nặng hơn."
            ]
        }
    },
    "stemi": {
        "id": "stemi",
        "title": "Nhồi Máu Cơ Tim Cấp ST Chênh Lên (STEMI)",
        "patient": "Trần Văn B., 58 tuổi, Nam",
        "chief_complaint": "Đau thắt ngực dữ dội sau xương ức lan lên vai trái và hàm dưới kéo dài > 45 phút",
        "history": "Hút thuốc 30 năm (1 gói/ngày), tăng huyết áp 5 năm điều trị không đều. Đang ngồi nghỉ thì xuất hiện cơn đau như bị đá đè, toát mồ hôi lạnh, ngậm 1 viên Nitroglycerin dưới lưỡi không đỡ đau.",
        "vitals": {"bp": "155/95 mmHg", "hr": "92 l/p", "rr": "22 l/p", "temp": "37.0°C", "spo2": "94%", "gcs": "15 điểm"},
        "physical_exam": "Vẻ mặt hoảng hốt, da tái lạnh, vã mồ hôi. T1, T2 rõ, nghe thấy tiếng T4 ở mỏm tim (phản ánh giảm độ giãn thất trái). Không có tiếng cọ màng tim. Phổi đáy 2 bên có ít rale ẩm rải rác (Killip II).",
        "available_labs": {
            "ecg": {
                "name": "Điện tâm đồ khẩn cấp 12 chuyển đạo",
                "val": "ST chênh lên dạng vòm >= 3mm ở V1, V2, V3, V4 kèm sóng Q hoại tử sớm ở V1-V2; ST chênh xuống soi gương ở II, III, aVF",
                "ref": "Bình thường",
                "status": "critical_high",
                "mechanism": "Tắc nghẽn hoàn toàn động mạch liên thất trước (LAD) do nứt vỡ mảng xơ vữa và hình thành huyết khối đỏ bít tắc lòng mạch."
            },
            "troponin": {
                "name": "Troponin I siêu nhạy (hs-cTnI)",
                "val": "3,450 ng/L",
                "ref": "< 14 ng/L",
                "status": "critical_high",
                "mechanism": "Màng tế bào cơ tim hoại tử giải phóng phức hợp Troponin vào tuần hoàn máu. Tăng cao gấp > 200 lần giới hạn trên bình thường."
            },
            "ckmb": {
                "name": "CK-MB khối lượng (CK-MB Mass)",
                "val": "74 ng/mL",
                "ref": "< 5 ng/mL",
                "status": "critical_high",
                "mechanism": "Isoenzyme CK-MB của tế bào cơ tim tăng nhanh từ giờ thứ 4 và đạt đỉnh sau 18-24 giờ."
            },
            "echo": {
                "name": "Siêu âm tim Doppler cấp cứu tại giường",
                "val": "Vô động hoàn toàn vùng mỏm và vách liên thất trước. Phân suất tống máu EF = 40%.",
                "ref": "EF > 55%",
                "status": "warning",
                "mechanism": "Thiếu máu hoại tử diện rộng cơ tim gây rối loạn vận động vùng tương ứng với nhánh động mạch LAD bị tắc."
            },
            "cbc": {
                "name": "Tổng phân tích tế bào máu ngoại vi",
                "val": "WBC 13.5 G/L (Neutrophil 82%), Hb 138 g/L, PLT 235 G/L",
                "ref": "WBC: 4.0-10.0 G/L",
                "status": "warning",
                "mechanism": "Tăng bạch cầu đa nhân trung tính phản ánh phản ứng viêm cấp tính toàn thân do mô cơ tim hoại tử phóng thích cytokine."
            }
        },
        "diagnosis_benchmark": {
            "primary": "Nhồi máu cơ tim cấp có ST chênh lên (STEMI) thành trước rộng giờ thứ 1 - Killip II",
            "differentials": ["Bóc tách động mạch chủ ngực loại A (Stanford A)", "Thuyên tắc động mạch phổi cấp diện rộng", "Tràn khí màng phổi áp lực"],
            "golden_management": [
                "1. KÍCH HOẠT PHÒNG CATHLAB KHẨN CẤP: Chụp và can thiệp mạch vành qua da thì đầu (Primary PCI) với mục tiêu Thời gian Cửa - Bóng (Door-to-Balloon time) < 60-90 phút.",
                "2. Kháng kết tập tiểu cầu kép (DAPT) liều nạp ngay: Aspirin 300mg nhai + Ticagrelor 180mg (hoặc Clopidogrel 600mg).",
                "3. Chống đông: Heparin không phân đoạn tiêm tĩnh mạch bolus 60-70 UI/kg.",
                "4. Giảm đau & giãn mạch: Morphin sulfat 2-4mg tiêm tĩnh mạch chậm; Nitroglycerin (chú ý chống chỉ định nếu nhồi máu thất phải hoặc HA < 90).",
                "5. Statin liều cao sớm: Atorvastatin 80mg hoặc Rosuvastatin 40mg để ổn định mảng xơ vữa và giảm viêm nội mạc."
            ],
            "clinical_traps": [
                "BẪY THI CỬ CHẾT NGƯỜI: Chờ kết quả men tim Troponin rồi mới gọi hội chẩn can thiệp PCI! Khi bệnh nhân có đau ngực điển hình + ST chênh lên trên ECG, đó là STEMI đã đủ tiêu chuẩn chẩn đoán, mỗi phút chậm trễ mất đi hàng triệu tế bào cơ tim ('Time is Muscle').",
                "BẪY DÙNG THUỐC: Cho Nitroglycerin hoặc Nitrate khi bệnh nhân có nhồi máu thất phải (ST chênh lên ở V3R, V4R) gây tụt huyết áp trụy mạch không hồi phục!"
            ]
        }
    },
    "cirrhosis_he": {
        "id": "cirrhosis_he",
        "title": "Bệnh Não Gan & Xơ Gan Mất Bù",
        "patient": "Lê Hoàng D., 52 tuổi, Nam",
        "chief_complaint": "Nói lảm nhảm, chậm chạp, ngày ngủ li bì, đêm thức quậy phá",
        "history": "Tiền sử viêm gan virus B mạn tính 15 năm, xơ gan phát hiện 2 năm. 3 ngày nay bệnh nhân bị táo bón nặng không đi cầu được, ăn nhiều đạm thịt bò, người nhà thấy bệnh nhân phản ứng chậm, nói câu không mạch lạc.",
        "vitals": {"bp": "105/65 mmHg", "hr": "78 l/p", "rr": "18 l/p", "temp": "36.8°C", "spo2": "97%", "gcs": "13 điểm"},
        "physical_exam": "Vàng da, củng mạc mắt vàng sẫm. Ngực có nhiều sao mạch (Spider angioma), lòng bàn tay son. Khám thần kinh: Flapping tremor (run vẩy cánh chim / Asterixis) dương tính rõ khi đưa 2 tay ra trước và duỗi cổ tay. Bụng cổ trướng mức độ trung bình, không sốt, không có đề kháng thành bụng.",
        "available_labs": {
            "ammonia": {
                "name": "Định lượng Amoniac máu tĩnh mạch (NH3)",
                "val": "185 umol/L",
                "ref": "11 - 35 umol/L",
                "status": "critical_high",
                "mechanism": "Gan bị xơ hóa nặng làm suy giảm chu trình Ure (Ornithine cycle), kết hợp tuần hoàn bàng hệ cửa - chủ làm NH3 từ ruột đi tắt thẳng lên tuần hoàn não mà không qua gan chuyển hóa thành Ure."
            },
            "lft": {
                "name": "Men gan & Bilirubin (LFT)",
                "val": "AST 118 U/L | ALT 65 U/L | Bilirubin TP 68 umol/L | Albumin 23 g/L",
                "ref": "AST < 40 | ALT < 40 | Bili < 17 | Alb 35-50",
                "status": "critical_high",
                "mechanism": "Tỷ số De Ritis AST/ALT > 1 điển hình cho xơ gan tiến triển. Albumin giảm nặng phản ánh suy tế bào gan mạn tính."
            },
            "coagulation": {
                "name": "Đông máu toàn bộ (PT, INR, aPTT)",
                "val": "PT 25.4s | INR 2.25 | Fibrinogen 1.4 g/L",
                "ref": "INR 0.85 - 1.15",
                "status": "critical_high",
                "mechanism": "Gan không còn đủ năng lực tổng hợp các yếu tố đông máu phụ thuộc Vitamin K (II, VII, IX, X)."
            },
            "electrolytes": {
                "name": "Điện giải đồ máu",
                "val": "Na+ 128 | K+ 3.1 | Cl- 92 mmol/L",
                "ref": "Na: 135-145 | K: 3.5-5.0",
                "status": "warning",
                "mechanism": "Hạ Natri và hạ Kali máu do dùng thuốc lợi tiểu không kiểm soát. Hạ Kali máu kích thích ống thận tăng tạo NH3, làm nặng thêm bệnh não gan!"
            },
            "ultrasound": {
                "name": "Siêu âm bụng tổng quát",
                "val": "Nhu mô gan thô không đều, bờ răng cưa, tĩnh mạch cửa dãn d = 16 mm, lách to độ II, dịch ổ bụng tự do lượng vừa",
                "ref": "Bình thường",
                "status": "warning",
                "mechanism": "Hình ảnh kinh điển của xơ gan tăng áp lực tĩnh mạch cửa."
            }
        },
        "diagnosis_benchmark": {
            "primary": "Bệnh não gan (Hôn mê gan) độ 2 theo phân độ West Haven / Xơ gan mất bù Child-Pugh C do HBV",
            "differentials": ["Xuất huyết dưới màng cứng mạn tính do ngã", "Hạ đường huyết do suy tế bào gan", "Nhiễm độc thuốc an thần hoặc hội chứng cai rượu"],
            "golden_management": [
                "1. Nhận diện và giải quyết YẾU TỐ KHỞI KÍCH: Táo bón kéo dài làm vi khuẩn ruột phân hủy đạm sinh ra lượng lớn NH3.",
                "2. Thụt tháo hoặc cho uống Lactulose (Duphalac) 20-30g mỗi 2-4 giờ cho đến khi đi ngoài phân mềm 2-3 lần/ngày. Cơ chế: Vi khuẩn ruột lên men Lactulose thành axit hữu cơ làm giảm pH đại tràng, ion hóa NH3 thành ion NH4+ không hấp thu được và bị tống xuất theo phân.",
                "3. Kháng sinh đường ruột không hấp thu: Rifaximin 550mg x 2 lần/ngày để tiêu diệt vi khuẩn sinh men Urease.",
                "4. Bù Kali máu: Đưa K+ lên mức bình thường (> 4.0 mmol/L) để cắt đứt chu trình sản sinh NH3 tại thận.",
                "5. Điều trị căn nguyên: Thuốc kháng virus HBV (Tenofovir/Entecavir) dài hạn."
            ],
            "clinical_traps": [
                "BẪY NGUY HIỂM: Thấy bệnh nhân lú lẫn, mất ngủ về đêm lại kê thuốc an thần Benzodiazepine (Diazepam/Seduxen) -> Thuốc an thần bị gan mất khả năng đào thải sẽ tác động cộng gộp lên thụ thể GABA ở não khiến bệnh nhân rơi thẳng vào hôn mê độ 4 và tử vong!",
                "BẪY ĂN UỐNG: Cắt bỏ hoàn toàn đạm (Protein) khỏi khẩu phần ăn trong thời gian dài -> Gây teo cơ vân dữ dội, trong khi cơ vân là cơ quan phụ trợ quan trọng giúp gan khử độc NH3 thành Glutamine."
            ]
        }
    }
}


async def api_clinical_sim_handler(request):
    try:
        data = await request.json()
    except Exception:
        data = {}

    action = (data.get("action") or "start").strip().lower()
    case_id = (data.get("case_id") or "dka").strip().lower()

    if case_id not in CLINICAL_CASES_DB:
        case_id = "dka"

    current_case = CLINICAL_CASES_DB[case_id]

    if action == "start":
        return json_resp({
            "ok": True,
            "case_id": case_id,
            "title": current_case["title"],
            "patient": current_case["patient"],
            "chief_complaint": current_case["chief_complaint"],
            "history": current_case["history"],
            "vitals": current_case["vitals"],
            "physical_exam": current_case["physical_exam"],
            "available_lab_keys": list(current_case["available_labs"].keys()),
            "cases_list": [{"id": k, "title": v["title"], "patient": v["patient"]} for k, v in CLINICAL_CASES_DB.items()]
        })

    elif action == "order_lab":
        lab_key = (data.get("lab_key") or "").strip().lower()
        if lab_key in current_case["available_labs"]:
            return json_resp({
                "ok": True,
                "case_id": case_id,
                "lab_key": lab_key,
                "result": current_case["available_labs"][lab_key]
            })
        return json_resp({"ok": False, "error": f"Không tìm thấy xét nghiệm '{lab_key}'"}, status=404)

    elif action == "diagnose":
        user_diag = (data.get("user_diagnosis") or "").strip()
        bm = current_case["diagnosis_benchmark"]
        return json_resp({
            "ok": True,
            "case_id": case_id,
            "user_diagnosis": user_diag,
            "benchmark_primary": bm["primary"],
            "differentials": bm["differentials"],
            "golden_management": bm["golden_management"],
            "clinical_traps": bm["clinical_traps"]
        })

    return json_resp({"ok": False, "error": "Action không hợp lệ"})


@functools.lru_cache(maxsize=1024)
def _evaluate_regex_cached(pattern_str: str, flags: int, flags_str: str, test_str: str):
    compiled_regex = re.compile(pattern_str, flags)
    matches = []
    for m in compiled_regex.finditer(test_str):
        matches.append({
            "match": m.group(0),
            "start": m.start(),
            "end": m.end(),
            "groups": list(m.groups()),
            "group_dict": m.groupdict()
        })
    is_full_match = bool(compiled_regex.fullmatch(test_str))

    tokens_expl = []
    if "^" in pattern_str:
        tokens_expl.append({"token": "^", "type": "Anchor", "meaning": "Bắt đầu chuỗi (hoặc dòng nếu có cờ Multiline m)."})
    if "$" in pattern_str:
        tokens_expl.append({"token": "$", "type": "Anchor", "meaning": "Kết thúc chuỗi (hoặc dòng nếu có cờ Multiline m)."})
    if r"\d" in pattern_str:
        tokens_expl.append({"token": r"\d", "type": "CharClass", "meaning": "Khớp đúng 1 ký tự chữ số từ 0 đến 9."})
    if r"\w" in pattern_str:
        tokens_expl.append({"token": r"\w", "type": "CharClass", "meaning": "Khớp 1 ký tự chữ cái, chữ số hoặc gạch dưới [a-zA-Z0-9_]."})
    if r"\s" in pattern_str:
        tokens_expl.append({"token": r"\s", "type": "CharClass", "meaning": "Khớp 1 ký tự khoảng trắng (space, tab, newline)."})
    if "+" in pattern_str:
        tokens_expl.append({"token": "+", "type": "Quantifier", "meaning": "Khớp lặp lại từ 1 lần trở lên (Greedy - Tham lam)."})
    if "*" in pattern_str:
        tokens_expl.append({"token": "*", "type": "Quantifier", "meaning": "Khớp lặp lại từ 0 lần trở lên."})
    if "?" in pattern_str:
        tokens_expl.append({"token": "?", "type": "Quantifier", "meaning": "Khớp 0 hoặc 1 lần (hoặc biến quantifier thành Non-Greedy)."})
    if "(?=" in pattern_str:
        tokens_expl.append({"token": "(?=...)", "type": "Lookaround", "meaning": "Positive Lookahead: Khẳng định phía trước phải khớp điều kiện mà không tiêu thụ ký tự."})

    dfa_nodes = [
        {"id": "q0", "label": "Start (q0)", "is_start": True, "is_accept": False},
        {"id": "q1", "label": "Scanning (q1)", "is_start": False, "is_accept": False},
        {"id": "q2", "label": "Delimiter (q2)", "is_start": False, "is_accept": False},
        {"id": "q_accept", "label": "Accept (q_acc)", "is_start": False, "is_accept": True}
    ]

    return {
        "ok": True,
        "regex": pattern_str,
        "test_str": test_str,
        "flags": flags_str,
        "is_full_match": is_full_match,
        "match_count": len(matches),
        "matches": matches[:50],
        "tokens_explained": tokens_expl,
        "dfa_nodes": dfa_nodes,
        "presets": {
            "email": r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$",
            "phone_vn": r"^(0|\+84)(3|5|7|8|9)[0-9]{8}$",
            "password_strong": r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]{8,}$",
            "csharp_identifier": r"^[a-zA-Z_][a-zA-Z0-9_]*$",
            "sql_injection": r"(?i)\b(SELECT|UNION|INSERT|DROP|UPDATE|DELETE)\b.*--"
        }
    }


async def api_regex_engine_handler(request):
    try:
        data = await request.json()
    except Exception:
        data = {}

    pattern_str = (data.get("regex") or r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$").strip()
    test_str = (data.get("test_str") or "contact_alice@ctump.edu.vn").strip()
    flags_str = (data.get("flags") or "").strip().lower()

    flags = 0
    if "i" in flags_str:
        flags |= re.IGNORECASE
    if "m" in flags_str:
        flags |= re.MULTILINE
    if "s" in flags_str:
        flags |= re.DOTALL

    try:
        res = _evaluate_regex_cached(pattern_str, flags, flags_str, test_str)
        return json_resp(res)
    except re.error as e:
        return json_resp({
            "ok": False,
            "error": f"Lỗi cú pháp biểu thức chính quy (Regex): {str(e)}"
        })
    except Exception as e:
        return json_resp({
            "ok": False,
            "error": f"Lỗi thực thi Regex: {str(e)}"
        }, status=500)


async def api_memory_gc_visualizer_handler(request):
    try:
        data = await request.json()
    except Exception:
        data = {}

    scenario = (data.get("scenario") or "value_vs_ref").strip().lower()

    if scenario == "gc_generations":
        title = "Chu Trình Thu Gom Rác Thế Hệ (GC Generations: Gen 0 -> Gen 1 -> Gen 2)"
        code_snippet = (
            "// C# Managed Heap & Garbage Collection\n"
            "for (int i = 0; i < 1000; i++) {\n"
            "    var temp = new byte[1024]; // Cấp phát ngắn hạn trong Gen 0\n"
            "}\n"
            "var cache = new List<string>(); // GC Root sống lâu năm\n"
            "GC.Collect(0); // Kích hoạt quét rác thế hệ 0 (Gen 0)"
        )
        steps = [
            {
                "step": 0,
                "title": "Khởi tạo: Biến 'cache' được tham chiếu từ Stack sang Heap Gen 0",
                "stack": [{"frame": "Main()", "var": "cache", "type": "List<string>", "val": "ref -> 0x00A1F0"}],
                "gen0": [{"addr": "0x00A1F0", "type": "List<string>", "size": "48 B", "reachable": True}],
                "gen1": [],
                "gen2": [{"addr": "0x000100", "type": "TypeMetadata / StringIntern", "size": "12 KB", "reachable": True}],
                "action": "Cấp phát ban đầu",
                "explanation": "Trong .NET CLR, mọi đối tượng mới khởi tạo (dưới 85,000 bytes) mặc định rơi vào Generation 0."
            },
            {
                "step": 1,
                "title": "Cấp phát 1,000 mảng tạm thời trong vòng lặp làm đầy Gen 0",
                "stack": [{"frame": "Main()", "var": "cache", "type": "List<string>", "val": "ref -> 0x00A1F0"}],
                "gen0": [
                    {"addr": "0x00A1F0", "type": "List<string>", "size": "48 B", "reachable": True},
                    {"addr": "0x00B000", "type": "byte[] (temp #1)", "size": "1024 B", "reachable": False},
                    {"addr": "0x00B400", "type": "byte[] (temp #2)", "size": "1024 B", "reachable": False},
                    {"addr": "0x00B800", "type": "byte[] (temp #999)", "size": "1024 B", "reachable": False}
                ],
                "gen1": [],
                "gen2": [{"addr": "0x000100", "type": "Metadata", "size": "12 KB", "reachable": True}],
                "action": "Ngưỡng bộ nhớ Gen 0 bị vượt quá",
                "explanation": "Các mảng 'temp' sau khi hết phạm vi vòng lặp trở thành 'Unreachable' (không còn con trỏ nào từ GC Roots trỏ tới)."
            },
            {
                "step": 2,
                "title": "GC Chạy Giai Đoạn Đánh Dấu (Mark Phase): Dò từ GC Roots",
                "stack": [{"frame": "Main()", "var": "cache", "type": "List<string>", "val": "ref -> 0x00A1F0"}],
                "gen0": [
                    {"addr": "0x00A1F0", "type": "List<string>", "size": "48 B", "reachable": True, "marked": True},
                    {"addr": "0x00B000", "type": "byte[]", "size": "1024 B", "reachable": False, "marked": False},
                    {"addr": "0x00B400", "type": "byte[]", "size": "1024 B", "reachable": False, "marked": False}
                ],
                "gen1": [],
                "gen2": [{"addr": "0x000100", "type": "Metadata", "size": "12 KB", "reachable": True, "marked": True}],
                "action": "Thuật toán Mark: Duyệt đồ thị đối tượng từ Stack Pointers & Static Roots",
                "explanation": "Chỉ có đối tượng 'cache' được nối với biến cục bộ trên Stack được đánh dấu 'Sống' (Marked). Toàn bộ các mảng temp bị bỏ qua."
            },
            {
                "step": 3,
                "title": "Giai Đoạn Quét & Nén (Sweep & Compact): Thăng hạng lên Gen 1!",
                "stack": [{"frame": "Main()", "var": "cache", "type": "List<string>", "val": "ref -> 0x00A1F0 (promoted)"}],
                "gen0": [],
                "gen1": [{"addr": "0x00C000", "type": "List<string>", "size": "48 B", "reachable": True}],
                "gen2": [{"addr": "0x000100", "type": "Metadata", "size": "12 KB", "reachable": True}],
                "action": "Giải phóng rác Gen 0 và thăng hạng đối tượng sống sót lên Gen 1",
                "explanation": "Toàn bộ rác được thu hồi trong micro-giây. Đối tượng sống sót 'cache' được chuyển lên Gen 1. Gen 0 sạch hoàn toàn để đón các cấp phát mới."
            }
        ]

    elif scenario == "memory_leak_event":
        title = "Rò Rỉ Bộ Nhớ Do Quên Hủy Đăng Ký Sự Kiện (Event Handler Leak)"
        code_snippet = (
            "// C# Memory Leak Antipattern\n"
            "public class EventPublisher {\n"
            "    public event Action OnDataReceived;\n"
            "}\n"
            "public void Process() {\n"
            "    var heavy = new HeavyService();\n"
            "    publisher.OnDataReceived += heavy.HandleData; // Tạo tham chiếu ẩn từ publisher -> heavy!\n"
            "    // Kết thúc hàm: biến heavy trên Stack mất đi, nhưng Heap KHÔNG THỂ BỊ THU GOM!\n"
            "}"
        )
        steps = [
            {
                "step": 0,
                "title": "Cấp phát biến 'heavy' cục bộ trong hàm Process()",
                "stack": [{"frame": "Process()", "var": "heavy", "type": "HeavyService", "val": "ref -> 0x00D500"}],
                "gen0": [{"addr": "0x00D500", "type": "HeavyService", "size": "4.5 MB", "reachable": True}],
                "gen1": [],
                "gen2": [{"addr": "0x001000", "type": "EventPublisher (static/singleton)", "size": "128 B", "reachable": True}],
                "action": "Đăng ký sự kiện: publisher.OnDataReceived += heavy.HandleData",
                "explanation": "Khi đăng ký sự kiện, delegate bên trong Publisher giữ một tham chiếu ngầm (Strong Reference) trỏ trực tiếp tới đối tượng HeavyService."
            },
            {
                "step": 1,
                "title": "Hàm Process() kết thúc -> Stack Frame bị giải phóng",
                "stack": [{"frame": "Main()", "var": "None", "type": "void", "val": "None"}],
                "gen0": [{"addr": "0x00D500", "type": "HeavyService", "size": "4.5 MB", "reachable": True, "leaked": True}],
                "gen1": [],
                "gen2": [{"addr": "0x001000", "type": "EventPublisher", "size": "128 B", "reachable": True}],
                "action": "Bộ nhớ bị rò rỉ (Memory Leak)!",
                "explanation": "Lập trình viên nghĩ rằng hết hàm Process() thì HeavyService sẽ được GC dọn dẹp. NHƯNG KHÔNG! Con trỏ từ Singleton Publisher vẫn đang giữ chặt nó. Mỗi lần gọi Process() sẽ mất thêm 4.5 MB!"
            }
        ]

    else:
        # value_vs_ref
        title = "Kiểu Giá Trị (Stack) vs Kiểu Tham Chiếu (Managed Heap)"
        code_snippet = (
            "// C# Value Type vs Reference Type\n"
            "int age = 21;                     // Cấp phát trực tiếp 4 bytes trên STACK\n"
            "Point pt = new Point(10, 20);     // struct: Cấp phát toàn bộ 8 bytes trên STACK\n"
            "Student s = new Student(\"Khoa\");  // class: Con trỏ 8 bytes trên STACK -> Đối tượng trên HEAP"
        )
        steps = [
            {
                "step": 0,
                "title": "Khai báo biến nguyên thủy 'int age = 21'",
                "stack": [{"frame": "Main()", "var": "age", "type": "int (ValueType)", "val": "21 (4 bytes trực tiếp)"}],
                "gen0": [],
                "gen1": [],
                "gen2": [],
                "action": "Cấp phát Stack O(1)",
                "explanation": "Biến kiểu giá trị (Value Type) nằm trực tiếp bên trong Stack Frame. Không cần thông qua con trỏ và không gây gánh nặng cho Garbage Collector."
            },
            {
                "step": 1,
                "title": "Khai báo struct 'Point pt = new Point(10, 20)'",
                "stack": [
                    {"frame": "Main()", "var": "age", "type": "int", "val": "21"},
                    {"frame": "Main()", "var": "pt", "type": "struct Point (ValueType)", "val": "{X: 10, Y: 20} (8 bytes trực tiếp)"}
                ],
                "gen0": [],
                "gen1": [],
                "gen2": [],
                "action": "Cấp phát Struct trên Stack",
                "explanation": "Dù có từ khóa 'new', nhưng vì Point là một struct nên toàn bộ dữ liệu của nó được nhúng thẳng vào khung ngăn xếp Stack."
            },
            {
                "step": 2,
                "title": "Khởi tạo class 'Student s = new Student(\"Khoa\")'",
                "stack": [
                    {"frame": "Main()", "var": "age", "type": "int", "val": "21"},
                    {"frame": "Main()", "var": "pt", "type": "struct Point", "val": "{X: 10, Y: 20}"},
                    {"frame": "Main()", "var": "s", "type": "Student (RefType)", "val": "Con trỏ địa chỉ 64-bit -> 0x00F83C"}
                ],
                "gen0": [{"addr": "0x00F83C", "type": "Student", "size": "32 B", "reachable": True, "fields": {"Name": "Khoa", "ID": 1}}],
                "gen1": [],
                "gen2": [],
                "action": "Cấp phát Heap & Trả về con trỏ",
                "explanation": "Class là Reference Type: CPU cấp phát 32 bytes trên Managed Heap Gen 0 (bao gồm SyncBlockIndex 8B + TypeHandle 8B + Fields) và lưu con trỏ 8 bytes trên Stack."
            }
        ]

    return json_resp({
        "ok": True,
        "scenario": scenario,
        "title": title,
        "code_snippet": code_snippet,
        "steps": steps
    })


@functools.lru_cache(maxsize=256)
def _calculate_metabolic_atp_cached(substrate: str, shuttle: str, inhibitor: str):
    # Calculations based on modern P/O ratio (1 NADH = 2.5 ATP, 1 FADH2 = 1.5 ATP)
    if substrate == "glucose_anaerobic":
        stages = [
            {"phase": "1. Đường phân yếm khí (Anaerobic Glycolysis)", "atp_direct": 2, "nadh": 0, "fadh2": 0, "subtotal": 2, "desc": "1 Glucose -> 2 Pyruvate (sinh 2 ATP, 2 NADH). 2 NADH này được dùng ngay để khử Pyruvate thành 2 Lactate bởi men LDH!"}
        ]
        total_atp = 2
        formula = "Glucose + 2 ADP + 2 Pi -> 2 Lactate + 2 ATP + 2 H2O"
        clinical = "Xảy ra ở hồng cầu (không có ty thể), cơ vân khi vận động cực độ thiếu oxy, hoặc trong sốc nhiễm trùng gây toan lactic máu."

    elif substrate == "palmitic_acid":
        stages = [
            {"phase": "1. Hoạt hóa Axit Béo (Activation)", "atp_direct": -2, "nadh": 0, "fadh2": 0, "subtotal": -2, "desc": "Palmitate + ATP + CoA -> Palmitoyl-CoA + AMP + PPi (tiêu tốn tương đương 2 liên kết cao năng ATP)."},
            {"phase": "2. 7 Chu kỳ Beta-Oxy hóa", "atp_direct": 0, "nadh": 7, "fadh2": 7, "subtotal": 28, "desc": "7 NADH x 2.5 = 17.5 ATP; 7 FADH2 x 1.5 = 10.5 ATP -> Tổng 28 ATP."},
            {"phase": "3. 8 Phân tử Acetyl-CoA vào Chu trình Krebs", "atp_direct": 8, "nadh": 24, "fadh2": 8, "subtotal": 80, "desc": "Mỗi Acetyl-CoA sinh 10 ATP (3 NADH, 1 FADH2, 1 GTP). 8 x 10 = 80 ATP."}
        ]
        total_atp = 106
        formula = "C16H32O2 + 23 O2 + 106 (ADP + Pi) -> 16 CO2 + 16 H2O + 106 ATP"
        clinical = "Nguồn năng lượng chủ yếu của cơ tim trong điều kiện bình thường (cơ tim sử dụng 60-70% năng lượng từ axit béo)."

    else:
        # glucose_aerobic
        cytosolic_atp = 5.0 if shuttle == "malate_aspartate" else 3.0
        shuttle_name = "Malate-Aspartate (Tim, Gan, Thận - giữ nguyên NADH)" if shuttle == "malate_aspartate" else "Glycerol-3-Phosphate (Não, Cơ xương - chuyển thành FADH2)"

        stages = [
            {"phase": "1. Đường phân (Glycolysis tại bào tương)", "atp_direct": 2, "nadh": 2, "fadh2": 0, "subtotal": 2 + cytosolic_atp, "desc": f"Sinh 2 ATP mức cơ chất + 2 NADH bào tương qua con thoi {shuttle_name} -> {cytosolic_atp} ATP."},
            {"phase": "2. Phức hợp Pyruvate Dehydrogenase (Bên trong Ty thể)", "atp_direct": 0, "nadh": 2, "fadh2": 0, "subtotal": 5.0, "desc": "2 Pyruvate -> 2 Acetyl-CoA + 2 CO2 + 2 NADH ty thể (2 x 2.5 = 5.0 ATP)."},
            {"phase": "3. Chu trình Krebs (TCA Cycle)", "atp_direct": 2, "nadh": 6, "fadh2": 2, "subtotal": 20.0, "desc": "2 Vòng quay: 2 GTP + 6 NADH (15 ATP) + 2 FADH2 (3 ATP) = 20 ATP."},
            {"phase": "4. Chuỗi chuyền Electron & Phosphoryl hóa oxy hóa (OXPHOS)", "atp_direct": 0, "nadh": 0, "fadh2": 0, "subtotal": 0, "desc": "Vận chuyển electron qua 4 phức hợp I-IV tạo chênh lệch thế proton (H+ gradient) quay turbine ATP Synthase."}
        ]
        total_atp = 2 + cytosolic_atp + 5.0 + 20.0
        formula = f"C6H12O6 + 6 O2 + {int(total_atp)} (ADP + Pi) -> 6 CO2 + 6 H2O + {int(total_atp)} ATP"
        clinical = f"Với con thoi {shuttle_name}, 1 phân tử Glucose tạo ra đúng {int(total_atp)} ATP (theo hệ số hiện đại P/O 2.5 và 1.5)."

    # Process Inhibitors
    inhibitor_effect = None
    if inhibitor == "cyanide_co":
        inhibitor_effect = {
            "target": "Phức hợp IV (Cytochrome c oxidase)",
            "mechanism": "Cyanide (CN-) và Carbon monoxide (CO) gắn chặt vào Fe3+ trong Heme a3 của Phức hợp IV, ngăn cản truyền electron cho Oxy.",
            "consequence": "Chuỗi hô hấp ngừng trệ hoàn toàn -> Mất chênh lệch điện thế proton -> Tổng hợp ATP giảm về 0 -> Tử vong nhanh do ngạt mô tế bào!"
        }
        total_atp = 0
    elif inhibitor == "rotenone_amytal":
        inhibitor_effect = {
            "target": "Phức hợp I (NADH-Q oxidoreductase)",
            "mechanism": "Ngăn cản chuyển electron từ trung tâm Fe-S của Phức hợp I sang Ubiquinone (Coenzyme Q).",
            "consequence": "NADH không oxy hóa được, nhưng electron từ Succinate (FADH2) qua Phức hợp II vẫn đi tiếp được một phần."
        }
        total_atp = round(total_atp * 0.3, 1)
    elif inhibitor == "dnp_uncoupler":
        inhibitor_effect = {
            "target": "Chất tách đôi màng trong ty thể (Uncoupling Protein / 2,4-DNP)",
            "mechanism": "Vận chuyển proton H+ thẩm thấu ngược vào chất nền mà không đi qua kênh F0 của ATP Synthase.",
            "consequence": "Chuỗi chuyền electron chạy với tốc độ tối đa, tiêu thụ Oxy cực lớn nhưng KHÔNG TẠO ATP -> Toàn bộ năng lượng thoát ra dạng NHIỆT (Sốt cao ác tính, hủy tế bào)!"
        }
        total_atp = 2  # chỉ còn ATP ở mức cơ chất

    return {
        "ok": True,
        "substrate": substrate,
        "shuttle": shuttle,
        "inhibitor": inhibitor,
        "total_atp": total_atp,
        "formula": formula,
        "stages": stages,
        "inhibitor_effect": inhibitor_effect,
        "clinical_notes": clinical
    }


async def api_metabolic_pathway_handler(request):
    try:
        data = await request.json()
    except Exception:
        data = {}

    substrate = (data.get("substrate") or "glucose_aerobic").strip().lower()
    shuttle = (data.get("shuttle") or "malate_aspartate").strip().lower()
    inhibitor = (data.get("inhibitor") or "none").strip().lower()

    result = _calculate_metabolic_atp_cached(substrate, shuttle, inhibitor)
    return json_resp(result)


def create_app():
    db.init_db()
    # Always repair the catalog first: cloud volumes can start with an empty DB
    # even though the large question-bank seeders below only add 4 newer subjects.
    catalog_seed.ensure_core_subject_catalog()
    db.ensure_admin_user(APP_PASSWORD or "uni-5292")
    stem_seed.ensure_stem_and_math_upgraded()
    seed_hoasinh_ctump.ensure_hoasinh_ctump_seeded()
    seed_dieuduong_coban.ensure_dieuduong_coban_seeded()
    # Raise client_max_size to 30 MB for PDF / PowerPoint / Word / Image uploads
    app = web.Application(
        middlewares=[security_guard_middleware, auth_middleware, no_cache_static_middleware],
        client_max_size=30 * 1024 * 1024
    )

    app.router.add_get("/login", login_page)
    app.router.add_post("/api/login", login_api)
    app.router.add_post("/api/logout", auth_logout_api)
    app.router.add_post("/api/auth/login", auth_login_api)
    app.router.add_post("/api/auth/register", auth_register_api)
    app.router.add_post("/api/auth/logout", auth_logout_api)
    app.router.add_post("/api/auth/change-password", auth_change_password_api)
    app.router.add_post("/api/auth/revoke-sessions", auth_revoke_sessions_api)
    app.router.add_get("/api/auth/me", auth_me_api)
    app.router.add_get("/api/auth/login-history", auth_login_history_api)
    app.router.add_get("/api/security/status", api_security_status)
    app.router.add_get("/api/system/metrics", api_system_metrics)
    app.router.add_post("/api/system/cache-clear", api_system_cache_clear)
    app.router.add_get("/api/admin/users", admin_get_users_api)
    app.router.add_get("/api/admin/login-events", admin_login_events_api)
    app.router.add_delete("/api/admin/users/{id}", admin_delete_user_api)
    app.router.add_get("/healthz", healthz)

    app.router.add_get("/api/subjects", get_subjects)
    app.router.add_post("/api/subjects", create_subject)
    app.router.add_delete("/api/subjects/{id}", delete_subject)

    app.router.add_get("/api/subjects/{id}/questions", get_questions)
    app.router.add_post("/api/subjects/{id}/questions", create_question)
    app.router.add_get("/api/questions/{id}", get_question_detail_api)
    app.router.add_put("/api/questions/{id}", update_question_api)
    app.router.add_post("/api/questions/{id}/update", update_question_api)
    app.router.add_delete("/api/questions/{id}", delete_question_api)
    app.router.add_post("/api/admin/publish-github", admin_publish_github_api)
    app.router.add_get("/api/subjects/{id}/exercises", get_exercises)
    app.router.add_post("/api/exam/submit", submit_exam)
    app.router.add_post("/api/exams/submit", submit_exam)
    app.router.add_get("/api/exam/detail/{id}", get_exam_detail)

    app.router.add_get("/api/progress", list_progress_handler)
    app.router.add_post("/api/progress", save_progress_handler)
    app.router.add_post("/api/progress/delete", delete_progress_handler)
    app.router.add_get("/api/progress/{draft_key}", get_progress_item_handler)
    app.router.add_delete("/api/progress/{draft_key}", delete_progress_handler)

    app.router.add_get("/api/questions/{id}/discussions", get_question_discussions_handler)
    app.router.add_post("/api/questions/{id}/discussions", add_question_discussion_handler)
    app.router.add_post("/api/discussions/{id}/upvote", upvote_discussion_handler)

    app.router.add_get("/api/subjects/{id}/flashcards", get_flashcards)
    app.router.add_post("/api/subjects/{id}/flashcards", create_flashcard)
    app.router.add_post("/api/flashcards/{id}/review", review_flashcard)

    app.router.add_post("/api/upload-document", upload_document_handler)
    app.router.add_post("/api/import-direct-questions", import_direct_questions_handler)
    app.router.add_post("/api/ai/generate-image-question", ai_generate_image_question_handler)
    app.router.add_post("/api/ai/grade-handwritten", ai_grade_handwritten_handler)

    app.router.add_get("/api/ai/keys", api_ai_keys_handler)
    app.router.add_post("/api/ai/keys/add", api_ai_keys_add)
    app.router.add_post("/api/ai/keys/delete", api_ai_keys_delete)
    app.router.add_delete("/api/ai/keys/{index}", api_ai_keys_delete)
    app.router.add_post("/api/ai/keys/toggle", api_ai_keys_toggle)
    app.router.add_post("/api/ai/9router", api_ai_9router_config)
    app.router.add_post("/api/ai/test_keys", test_all_keys_handler)
    app.router.add_post("/api/ai/test-keys", test_all_keys_handler)
    app.router.add_post("/api/ai/test-key", test_key_handler)
    app.router.add_post("/api/ai/test-all-keys", test_all_keys_handler)
    app.router.add_post("/api/ai/test_9router", handle_test_openai_key)
    app.router.add_post("/api/ai/test-9router", handle_test_openai_key)
    app.router.add_post("/api/ai/test-openai", handle_test_openai_key)
    app.router.add_get("/api/ai/gateway-diag", handle_ai_gateway_diag)
    app.router.add_post("/api/ai/hint", ai_hint_handler)
    app.router.add_post("/api/ai/explain", ai_explain_handler)
    app.router.add_post("/api/ai/tutor-assist", ai_tutor_assist_handler)
    app.router.add_post("/api/ai/concept-recall", ai_concept_recall_handler)
    app.router.add_get("/api/ai/global-style", ai_global_style_get_handler)
    app.router.add_post("/api/ai/global-style", ai_global_style_set_handler)
    app.router.add_post("/api/ai/deep-analysis", ai_deep_analysis_handler)
    app.router.add_post("/api/ai/deep-analysis/followup", ai_deep_analysis_followup_handler)
    app.router.add_post("/api/ai/deep-analysis/mindmap", ai_deep_analysis_mindmap_handler)
    app.router.add_get("/api/ai/deep-analysis/history", ai_deep_analysis_history_list_handler)
    app.router.add_post("/api/ai/deep-analysis/history/save", ai_deep_analysis_history_save_handler)
    app.router.add_delete("/api/ai/deep-analysis/history/{id}", ai_deep_analysis_history_delete_handler)
    app.router.add_post("/api/ai/deep-analysis/history/clear", ai_deep_analysis_history_clear_handler)
    app.router.add_post("/api/ai/explain-mistake", ai_explain_mistake_handler)
    app.router.add_post("/api/ai/mnemonic", ai_mnemonic_handler)
    app.router.add_post("/api/ai/make-flashcard", ai_make_flashcard_handler)
    app.router.add_post("/api/ai/explain-flashcard", ai_explain_flashcard_handler)
    app.router.add_post("/api/ai/expand-bank", ai_expand_bank_handler)
    app.router.add_post("/api/ai/similar-question", ai_similar_handler)
    app.router.add_post("/api/ai/custom-qa", ai_custom_qa_handler)
    app.router.add_post("/api/ai/grade-essay", ai_grade_essay_handler)
    app.router.add_post("/api/ai/roadmap", ai_roadmap_handler)
    app.router.add_post("/api/ai/evaluate-exam", ai_evaluate_exam_handler)
    app.router.add_post("/api/ai/explain-exercise", ai_explain_exercise_handler)

    app.router.add_post("/api/ai/chat", ai_chat)
    app.router.add_get("/api/ai/history", api_ai_history_list)
    app.router.add_post("/api/ai/history", api_ai_history_save)
    app.router.add_post("/api/ai/history/archive", api_ai_history_archive)
    app.router.add_delete("/api/ai/history/{session_id}", api_ai_history_delete)
    app.router.add_post("/api/ai/history/delete", api_ai_history_delete)
    app.router.add_post("/api/ai/generate-quiz", ai_generate_quiz)
    app.router.add_post("/api/ai/generate-flashcards", ai_generate_cards)
    app.router.add_post("/api/ai/cheat-sheet", ai_cheat_sheet)

    app.router.add_post("/api/history/archive", api_archive_save)
    app.router.add_get("/api/history/archive", api_archive_list)
    app.router.add_get("/api/stats", get_stats)
    app.router.add_get("/api/settings", get_settings)
    app.router.add_post("/api/settings", save_settings)

    app.router.add_get("/api/network-info", get_network_info)
    app.router.add_get("/api/online-info", api_online_info_handler)
    app.router.add_post("/api/online-start", api_online_start_handler)
    app.router.add_get("/api/user-state", get_user_state)
    app.router.add_post("/api/user-state", save_user_state)
    app.router.add_get("/api/sync/vault", get_sync_vault)
    app.router.add_post("/api/sync/vault", save_sync_vault)
    app.router.add_post("/api/sync/remote-bridge", sync_remote_bridge_handler)
    app.router.add_get("/ws/sync", websocket_sync_handler)
    app.router.add_get("/api/offline-snapshot", get_offline_snapshot)
    app.router.add_get("/api/backup/export", export_backup)
    app.router.add_post("/api/admin/backup/upload", admin_upload_backup)
    app.router.add_get("/api/admin/backup/download", admin_download_backup)
    app.router.add_post("/api/backup/import", import_backup)
    app.router.add_get("/api/export-standalone", export_standalone_html)

    # UniMaster v11.0 Extended Capabilities
    app.router.add_get("/ws/arena", extensions.websocket_arena_handler)
    app.router.add_get("/api/export/anki", extensions.export_anki_handler)
    app.router.add_get("/api/export/printable-exam", extensions.export_printable_exam_handler)
    app.router.add_get("/api/meds/search", extensions.get_drug_database_handler)
    app.router.add_post("/api/meds/calculate-dosing", extensions.calculate_renal_dose_handler)
    app.router.add_post("/api/biostat/calculate", extensions.biostat_calculate_handler)
    app.router.add_get("/api/virtual-patient/cases", extensions.get_virtual_cases_handler)

    # Exam Prep Special Routes (Code Runner, Essay Grader, Timed Exam)
    app.router.add_post("/api/code/run", api_code_run)
    app.router.add_post("/api/code/test", api_code_test)
    app.router.add_post("/api/code/ai-review", api_code_ai_review)
    app.router.add_post("/api/code/fix-and-upgrade", api_code_fix_and_upgrade)
    app.router.add_post("/api/code/suggest", api_code_suggest)
    app.router.add_post("/api/code/inspect-line", api_code_inspect_line)
    app.router.add_get("/api/essay-prompts", api_get_essay_prompts)
    app.router.add_post("/api/ai/grade-essay-advanced", api_grade_essay_advanced)
    app.router.add_get("/api/timed-exam/start", api_timed_exam_start)
    app.router.add_post("/api/timed-exam/submit", api_timed_exam_submit)

    app.router.add_get("/manifest.json", pwa_manifest)
    app.router.add_get("/icon.svg", pwa_icon_svg)
    app.router.add_get("/sw.js", pwa_sw)

    async def index_handler(request):
        return web.FileResponse(os.path.join(STATIC_DIR, "index.html"))

        # Special Exam Routes & Anti-Cheat
    app.router.add_post("/api/code/validate-oop", api_validate_oop_structure)
    app.router.add_get("/api/exam/shuffle", api_exam_shuffle)
    app.router.add_post("/api/flashcards/sm2-review", api_sm2_review)
    app.router.add_get("/api/flashcards/due-today", api_sm2_due_today)
    app.router.add_post("/api/ai/validate-essay-steps", api_validate_essay_steps)
    app.router.add_post("/api/ai/rubber-duck", api_rubber_duck)

    # Alias routes: query-param style (used by frontend & tests)
    app.router.add_get("/api/exercises", get_exercises_by_query)
    app.router.add_get("/api/exercises/{id}", get_exercise_detail)
    app.router.add_get("/api/flashcards", get_flashcards_by_query)

    # Missing endpoints surfaced by test_server_endpoints.py
    app.router.add_get("/api/ai/key-status", api_ai_key_status)
    app.router.add_get("/api/ai/key-health", api_ai_key_status)
    app.router.add_get("/api/network/qr-info", api_network_qr_info)
    app.router.add_get("/api/battle/leaderboard", api_battle_leaderboard)
    app.router.add_get("/api/stem/reference", api_stem_reference)
    app.router.add_get("/api/omnisearch", api_omnisearch_handler)
    app.router.add_post("/api/math/logic-kmap", api_math_logic_kmap_handler)
    app.router.add_post("/api/clinical/abg-analyzer", api_clinical_abg_handler)
    app.router.add_get("/api/exam/ctump-parts", api_exam_ctump_parts)

    # UniMaster AI v41.0, v42.0 & v43.0 Super-Suite Routes
    app.router.add_post("/api/ai/viva-simulator", api_viva_simulator_handler)
    app.router.add_post("/api/ai/feynman-evaluate", api_feynman_evaluate_handler)
    app.router.add_post("/api/ai/mindmap-generate", api_mindmap_generate_handler)
    app.router.add_post("/api/code/uml-memory-analyzer", api_code_uml_memory_analyzer)
    app.router.add_get("/api/gamification/quests", api_gamification_quests_handler)
    app.router.add_post("/api/ai/devils-advocate", api_devils_advocate_handler)
    app.router.add_get("/api/analytics/forgetting-curve", api_forgetting_curve_handler)
    app.router.add_post("/api/code/polyglot-transpile", api_polyglot_transpile_handler)
    app.router.add_post("/api/sql/sandbox-execute", api_sql_sandbox_execute_handler)
    app.router.add_post("/api/algo/step-visualizer", api_algo_step_visualizer_handler)
    app.router.add_post("/api/ai/cornell-studio", api_cornell_studio_handler)
    app.router.add_get("/api/ai/cram-roadmap", api_cram_roadmap_handler)

    # UniMaster AI v44.0 Hyper-Learning & Engineering Studio Routes
    app.router.add_post("/api/clinical/case-sim", api_clinical_sim_handler)
    app.router.add_post("/api/code/regex-engine", api_regex_engine_handler)
    app.router.add_post("/api/code/memory-gc", api_memory_gc_visualizer_handler)
    app.router.add_post("/api/biochem/metabolic-atp", api_metabolic_pathway_handler)

    # Route URLs (/exam/practical, /exam/essay, etc.)
    app.router.add_get("/exam/practical", index_handler)
    app.router.add_get("/exam/essay", index_handler)
    app.router.add_get("/exam/survival", index_handler)
    app.router.add_get("/exam/cheatsheet", index_handler)

    app.router.add_get("/", index_handler)
    app.router.add_static("/static/", STATIC_DIR)
    app.on_cleanup.append(lambda _app: ai.close_http_session())
    if os.environ.get("TELEGRAM_BOT_TOKEN") and os.environ.get("TELEGRAM_BACKUP_CHAT_ID"):
        app.on_startup.append(lambda _app: _start_backup_task(_app))
        app.on_cleanup.append(lambda _app: _stop_backup_task(_app))

    if not _is_running_on_cloud_instance():
        app.on_startup.append(_start_cloud_bridge_keeper)
        app.on_cleanup.append(_stop_cloud_bridge_keeper)

    return app


async def _start_backup_task(app):
    app["telegram_backup_task"] = asyncio.create_task(_telegram_backup_loop())

async def _stop_backup_task(app):
    task = app.pop("telegram_backup_task", None)
    if task:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)

if __name__ == "__main__":
    app = create_app()
    lan_ip = get_lan_ip()
    print(f"🚀 UniMaster AI v10.0 running on PC: http://localhost:{PORT} | Mobile/iPad Wi-Fi: http://{lan_ip}:{PORT}")
    print(f"🔐 Bảo vệ truy cập: {'BẬT' if AUTH_ENABLED else 'TẮT (chế độ nội bộ)'} | 💾 Dữ liệu: {db.DB_PATH}")
    web.run_app(app, host="0.0.0.0", port=PORT)
