"""xAI console signup via API:
DARI AI UNTUK AI
"""

from __future__ import annotations

import argparse
import json
import random
import re
import string
import sys
import time
from urllib.parse import quote

from curl_cffi import requests as cffi_requests
import requests as std_requests

BASE = "https://console.x.ai"
SEND_URL = f"{BASE}/api/auth/send-verification-code"
VERIFY_URL = f"{BASE}/api/auth/sign-up/verify-email"
CREATE_URL = f"{BASE}/api/auth/sign-up/create-account"

EMAIL_DOMAIN = "domain.kalian"
GENERATOR_BASE = "https://generator.email"
_CACHED_DOMAIN = None
DEFAULT_PASSWORD = "Jancok1927"

TURNSTILE_SITEKEY = "0x4AAAAAAAhr9JGVDZbrZOo0"
TURNSTILE_PAGE_URL = f"{BASE}/login?mode=sign-up"
TURNSTILE_SOLVER_BASE = ""  # empty = use camoufox by default; set to solver URL to use external

ROUTER_BASE = "http://localhost:20128"
ROUTER_AUTH_TOKEN = ""  # auto-generated dynamically from ~/.9router/jwt-secret
OTP_FALSE_POSITIVE = {
    "FAFAFA", "ABCDEF", "123456", "000000", "111111", "989898",
    "FFFFFF", "AAAAAA", "QQQQQQ", "XXXXXX", "SCRIPT", "STYLE",
    "BUTTON", "OBJECT", "WINDOW", "DOCUMENT", "NUMBER", "STRING",
    "RETURN", "IMPORT", "EXPORT", "LENGTH", "SOURCE", "TARGET",
}

API_HEADERS = {
    "accept": "*/*",
    "accept-language": "en-US,en;q=0.9",
    "content-type": "application/json",
    "origin": BASE,
    "referer": f"{BASE}/login",
    "sec-fetch-dest": "empty",
    "sec-fetch-mode": "cors",
    "sec-fetch-site": "same-origin",
}

FIRST_NAMES = [
    "James", "Oliver", "Liam", "Noah", "Ethan", "Mason", "Logan", "Lucas",
    "Aiden", "Jackson", "Sebastian", "Mateo", "Jack", "Owen", "Theodore",
    "Emma", "Olivia", "Ava", "Sophia", "Isabella", "Mia", "Charlotte",
    "Amelia", "Harper", "Evelyn", "Abigail", "Emily", "Luna", "Sofia", "Ella",
    "Ahmad", "Rafi", "Dimas", "Budi", "Andi", "Sari", "Putri", "Dewi",
]

LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller",
    "Davis", "Wilson", "Moore", "Taylor", "Anderson", "Thomas", "Jackson",
    "White", "Harris", "Martin", "Thompson", "Robinson", "Clark", "Lewis",
    "Young", "Walker", "Hall", "Allen", "King", "Wright", "Scott", "Green",
    "Udin", "Pratama", "Saputra", "Wijaya", "Nugraha", "Santoso",
]


def get_active_email_domain() -> str:
    global _CACHED_DOMAIN
    if _CACHED_DOMAIN:
        return _CACHED_DOMAIN
    if EMAIL_DOMAIN and EMAIL_DOMAIN != "domain.kalian":
        _CACHED_DOMAIN = EMAIL_DOMAIN
        return _CACHED_DOMAIN
    try:
        r = std_requests.get(GENERATOR_BASE, timeout=10)
        raw_domains = re.findall(
            r"([a-zA-Z0-9.-]+\.(?:com|net|org|site|online|tech|xyz|store|live|me|co|info|biz|io))",
            r.text,
        )
        ignored = {
            "jsdelivr.net",
            "google-analytics.com",
            "googlesyndication.com",
            "googletagmanager.com",
            "generator.email",
            "w3.org",
        }
        candidates = [d for d in dict.fromkeys(raw_domains) if not any(ig in d for ig in ignored)]
        for d in candidates:
            try:
                chk = std_requests.post(
                    f"{GENERATOR_BASE}/check_adres_validation3.php",
                    data={"usr": "chktest", "dmn": d},
                    headers={"user-agent": "Mozilla/5.0", "x-requested-with": "XMLHttpRequest"},
                    timeout=5,
                )
                if '"status":"good"' in chk.text or '"status": "good"' in chk.text:
                    _CACHED_DOMAIN = d
                    return _CACHED_DOMAIN
            except Exception:
                continue
    except Exception:
        pass
    _CACHED_DOMAIN = "steadyhabithub.com"
    return _CACHED_DOMAIN


def random_email(domain: str | None = None, length: int = 8) -> str:
    if not domain or domain == "domain.kalian":
        domain = get_active_email_domain()
    chars = string.ascii_lowercase + string.digits
    username = "".join(random.choices(chars, k=length))
    return f"{username}@{domain}"


def random_name() -> tuple[str, str]:
    return random.choice(FIRST_NAMES), random.choice(LAST_NAMES)


def parse_email(email: str) -> tuple[str, str]:
    if "@" not in email:
        raise ValueError(f"invalid email: {email}")
    user, domain = email.rsplit("@", 1)
    return user, domain


class TempEmail:
    def __init__(self, email: str, proxy: str | None = None):
        self.username, self.domain = parse_email(email)
        self.email = email
        self.session = std_requests.Session()
        self.proxies = {"http": proxy, "https": proxy} if proxy else None

    def _headers(self) -> dict:
        return {
            "user-agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/136.0.0.0 Safari/537.36"
            ),
            "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "accept-language": "en-US,en;q=0.9",
        }

    def warm(self) -> None:
        inbox_url = f"{GENERATOR_BASE}/{self.domain}/{self.username}"
        self.session.get(GENERATOR_BASE, headers=self._headers(), timeout=20, proxies=self.proxies)
        self.session.get(inbox_url, headers=self._headers(), timeout=20, proxies=self.proxies)

    def get_inbox_page(self) -> str:
        inbox_url = f"{GENERATOR_BASE}/{self.domain}/{self.username}"
        resp = self.session.get(
            inbox_url,
            headers=self._headers(),
            timeout=20,
            proxies=self.proxies,
        )
        return resp.text if resp.status_code == 200 else ""

    @staticmethod
    def _normalize_code(code: str) -> str:
        return code.strip().upper().replace("-", "").replace(" ", "")

    @staticmethod
    def _is_plausible_code(code: str) -> bool:
        """xAI email codes are always 6 alnum after removing dash, e.g. CMF-EAX -> CMFEAX."""
        c = TempEmail._normalize_code(code)
        if len(c) != 6 or not c.isalnum():
            return False
        if c in OTP_FALSE_POSITIVE:
            return False
        if c.startswith("20"):
            return False
        # reject pure words / pure junk; allow all-letter codes like CMFEAX
        if c.isalpha() and c in OTP_FALSE_POSITIVE:
            return False
        if len(set(c)) <= 2:
            return False
        return True

    @staticmethod
    def _strip_noise(html: str) -> str:
        html = re.sub(r"(?is)<script\b[^>]*>.*?</script>", " ", html)
        html = re.sub(r"(?is)<style\b[^>]*>.*?</style>", " ", html)
        html = re.sub(r"(?is)<!--.*?-->", " ", html)
        return html

    def extract_code(self, text: str) -> str | None:
        """Only accept codes from the actual xAI confirmation email subject.

        Real subject example:
          SpaceXAI confirmation code: CMF-EAX
        Never scan random page tokens (PER100, SCRIPT, CSS crumbs, ads).
        """
        if not text:
            return None

        text = self._strip_noise(text)

        # 1) exact confirmation/verification subject patterns (dashed preferred)
        patterns = [
            r"SpaceXAI\s+confirmation code[:\s]+([A-Z0-9]{3}-[A-Z0-9]{3})",
            r"confirmation code[:\s]+([A-Z0-9]{3}-[A-Z0-9]{3})",
            r"verification code[:\s]+([A-Z0-9]{3}-[A-Z0-9]{3})",
            r"SpaceXAI\s+confirmation code[:\s]+([A-Z0-9]{6})",
            r"confirmation code[:\s]+([A-Z0-9]{6})",
            r"verification code[:\s]+([A-Z0-9]{6})",
        ]
        for pat in patterns:
            matches = re.findall(pat, text, re.IGNORECASE)
            for m in reversed(matches):
                if self._is_plausible_code(m):
                    return self._normalize_code(m)

        # 2) generator.email subject div only
        for block in re.findall(
            r'class="[^"]*subj_div[^"]*"[^>]*>(.*?)</div>',
            text,
            re.IGNORECASE | re.DOTALL,
        ):
            m = re.search(
                r"(?:confirmation|verification)\s+code[:\s]+([A-Z0-9]{3}-[A-Z0-9]{3}|[A-Z0-9]{6})",
                block,
                re.I,
            )
            if m and self._is_plausible_code(m.group(1)):
                return self._normalize_code(m.group(1))
            # subject is literally just the code form
            m = re.search(r"\b([A-Z0-9]{3}-[A-Z0-9]{3})\b", block, re.I)
            if m and self._is_plausible_code(m.group(1)):
                return self._normalize_code(m.group(1))

        # Do NOT scan whole HTML for bare 6-char tokens (caused PER100/SCRIPT)
        return None

    def wait_for_code(self, max_retries: int = 25, delay: int = 4) -> str | None:
        for attempt in range(1, max_retries + 1):
            try:
                code = self.extract_code(self.get_inbox_page())
            except Exception as e:
                print(f"  ... inbox error ({attempt}/{max_retries}): {e}")
                code = None
            if code:
                print()  # finish the waiting line cleanly
                return code
            if attempt < max_retries:
                print(f"  ... waiting OTP ({attempt}/{max_retries})   ", end="\r", flush=True)
                time.sleep(delay)
        print()
        return None


def make_session(impersonate: str, proxy: str | None) -> cffi_requests.Session:
    session = cffi_requests.Session(impersonate=impersonate)
    if proxy:
        session.proxies = {"http": proxy, "https": proxy}
    return session


def warmup(session: cffi_requests.Session) -> None:
    session.get(
        f"{BASE}/login",
        headers={
            "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "accept-language": "en-US,en;q=0.9",
            "sec-fetch-dest": "document",
            "sec-fetch-mode": "navigate",
            "sec-fetch-site": "none",
            "sec-fetch-user": "?1",
            "upgrade-insecure-requests": "1",
        },
        timeout=30,
        allow_redirects=True,
    )


def send_code(session: cffi_requests.Session, email: str) -> cffi_requests.Response:
    return session.post(SEND_URL, headers=API_HEADERS, json={"email": email}, timeout=30)


def verify_email(session: cffi_requests.Session, email: str, code: str) -> cffi_requests.Response:
    return session.post(
        VERIFY_URL,
        headers=API_HEADERS,
        json={"email": email, "code": code},
        timeout=30,
    )


def create_account(
    session: cffi_requests.Session,
    email: str,
    password: str,
    given_name: str,
    family_name: str,
    email_code: str,
    turnstile_token: str,
) -> cffi_requests.Response:
    payload = {
        "email": email,
        "password": password,
        "givenName": given_name,
        "familyName": family_name,
        "emailValidationCode": email_code,
        "turnstileToken": turnstile_token,
    }
    return session.post(CREATE_URL, headers=API_HEADERS, json=payload, timeout=45)


def solve_turnstile_camoufox(
    sitekey: str = TURNSTILE_SITEKEY,
    page_url: str = TURNSTILE_PAGE_URL,
    proxy: str | None = None,
    timeout_ms: int = 60_000,
) -> str:
    """Solve Turnstile using camoufox.

    CSP blocks page.evaluate/wait_for_function, so we:
    1) serve a minimal same-origin HTML page (route fulfill) with Turnstile explicit render
    2) read token from DOM via locator (no eval)
    Never intercept challenges.cloudflare.com iframe documents.
    """
    from urllib.parse import urlparse
    from camoufox.sync_api import Camoufox

    prefs: dict = {"security.csp.enable": False}
    launch_kw: dict = {"headless": True}
    if proxy:
        p = urlparse(proxy)
        pcfg: dict = {"server": f"{p.scheme}://{p.hostname}:{p.port}"}
        if p.username:
            pcfg["username"] = p.username
        if p.password:
            pcfg["password"] = p.password
        launch_kw["proxy"] = pcfg
        launch_kw["geoip"] = True
        launch_kw["firefox_user_prefs"] = prefs
    else:
        prefs["network.proxy.type"] = 0
        launch_kw["firefox_user_prefs"] = prefs

    parsed = urlparse(page_url)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    # Same-origin path so sitekey domain checks pass; route will fulfill this URL.
    solve_url = f"{origin}/__xai_turnstile_solve"

    page_html = f"""<!doctype html>
<html><head><meta charset="utf-8"><title>ts</title>
<script src="https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit" async></script>
</head><body>
<div id="xai-ts-token"></div>
<div id="xai-ts-error"></div>
<div id="cf-widget"></div>
<script>
(function(){{
  function write(id,v){{ var el=document.getElementById(id); if(el) el.textContent=v||''; }}
  function boot(){{
    if(!window.turnstile){{ setTimeout(boot,150); return; }}
    try {{
      window.turnstile.render('#cf-widget', {{
        sitekey: '{sitekey}',
        callback: function(t){{ write('xai-ts-token', t); }},
        'error-callback': function(){{ write('xai-ts-error','turnstile error-callback'); }},
        'expired-callback': function(){{ write('xai-ts-error','turnstile expired'); }}
      }});
      setTimeout(function(){{
        if(!document.getElementById('xai-ts-token').textContent)
          write('xai-ts-error','turnstile timeout');
      }}, {int(timeout_ms)});
    }} catch(e){{ write('xai-ts-error', String(e && e.message ? e.message : e)); }}
  }}
  boot();
}})();
</script>
</body></html>"""

    token = None
    try:
        with Camoufox(**launch_kw) as browser:
            page = browser.new_page()

            def _on_route(route):
                req = route.request
                # Only fulfill our solver page; never touch CF challenge iframes.
                if req.url.startswith(solve_url) or req.url.rstrip("/") == solve_url:
                    route.fulfill(
                        status=200,
                        content_type="text/html; charset=utf-8",
                        body=page_html,
                    )
                    return
                route.continue_()

            page.route("**/*", _on_route)
            page.goto(solve_url, wait_until="domcontentloaded", timeout=30_000)

            deadline = time.time() + max(timeout_ms / 1000.0, 30)
            while time.time() < deadline:
                try:
                    t = (page.locator("#xai-ts-token").first.text_content() or "").strip()
                    if t and len(t) >= 40:
                        token = t
                        break
                    err = (page.locator("#xai-ts-error").first.text_content() or "").strip()
                    if err and err != "turnstile timeout":
                        # keep waiting through soft errors; hard stop only on explicit fail
                        if "error-callback" in err or "expired" in err:
                            raise RuntimeError(err)
                    if err == "turnstile timeout":
                        raise RuntimeError(err)
                except RuntimeError:
                    raise
                except Exception:
                    pass
                time.sleep(0.4)
    except Exception as e:
        if proxy and ("PROXY" in str(e).upper() or "REFUSED" in str(e).upper()):
            return solve_turnstile_camoufox(
                sitekey=sitekey, page_url=page_url, proxy=None, timeout_ms=timeout_ms
            )
        raise e

    if not token or len(token) < 40:
        raise RuntimeError(f"camoufox turnstile bad token: {token!r}")
    return token


def solve_turnstile(
    sitekey: str = TURNSTILE_SITEKEY,
    page_url: str = TURNSTILE_PAGE_URL,
    solver_base: str = TURNSTILE_SOLVER_BASE,
    max_wait: int = 180,
    poll_every: float = 2.0,
    proxy: str | None = None,
) -> str:
    """Try external solver first; fall back to camoufox if it fails/times out."""
    if not solver_base:
        return solve_turnstile_camoufox(sitekey=sitekey, page_url=page_url, proxy=proxy)

    create_url = (
        f"{solver_base.rstrip('/')}/turnstile"
        f"?url={quote(page_url, safe='')}"
        f"&sitekey={quote(sitekey, safe='')}"
    )
    try:
        create_resp = std_requests.get(create_url, timeout=15)
        create_resp.raise_for_status()
        create_data = create_resp.json()
    except Exception:
        return solve_turnstile_camoufox(sitekey=sitekey, page_url=page_url, proxy=proxy)

    task_id = create_data.get("task_id") or create_data.get("id")
    if not task_id:
        return solve_turnstile_camoufox(sitekey=sitekey, page_url=page_url, proxy=proxy)

    result_url = f"{solver_base.rstrip('/')}/result?id={quote(str(task_id), safe='')}"
    deadline = time.time() + max_wait
    attempt = 0
    while time.time() < deadline:
        attempt += 1
        try:
            resp = std_requests.get(result_url, timeout=15)
        except Exception:
            time.sleep(poll_every)
            continue
        text = resp.text.strip()
        try:
            data = resp.json()
        except Exception:
            data = None

        token = None
        status = None
        if isinstance(data, dict):
            status = str(data.get("status", "")).lower()
            nested = data.get("data")
            nested_token = None
            if isinstance(nested, dict):
                nested_token = nested.get("token") or nested.get("value") or nested.get("result")
            elif isinstance(nested, str):
                nested_token = nested
            token = (
                data.get("token")
                or data.get("turnstileToken")
                or data.get("value")
                or data.get("result")
                or nested_token
            )
            if isinstance(token, dict):
                token = token.get("token") or token.get("value")
        elif isinstance(data, str) and len(data) > 40:
            token = data
        elif text and "status" not in text.lower() and len(text) > 40 and " " not in text:
            token = text.strip('"')

        if token and isinstance(token, str) and len(token) > 40:
            return token

        if status in {"failed", "error", "fail"}:
            return solve_turnstile_camoufox(sitekey=sitekey, page_url=page_url, proxy=proxy)

        time.sleep(poll_every)

    return solve_turnstile_camoufox(sitekey=sitekey, page_url=page_url, proxy=proxy)


def print_resp(label: str, resp: cffi_requests.Response, verbose: bool = False) -> None:
    body = resp.text
    ok = resp.status_code < 400
    icon = "✓" if ok else "✗"
    if "cloudflare" in body.lower() and len(body) > 400:
        tag = "BLOCKED" if "Sorry, you have been blocked" in body else "CF-HTML"
        print(f"  {icon} [{label}] {resp.status_code} {tag}")
        return
    if verbose or not ok:
        try:
            j = resp.json()
            print(f"  {icon} [{label}] {resp.status_code} {json.dumps(j)}")
        except Exception:
            print(f"  {icon} [{label}] {resp.status_code} {body[:300]}")
    else:
        print(f"  {icon} [{label}] {resp.status_code} ok")


import base64
import hashlib
import hmac
from pathlib import Path


def get_9router_auth_token() -> str:
    """Generate dynamic JWT auth token for local 9router using ~/.9router/jwt-secret or Windows %APPDATA%."""
    possible_paths = [
        Path.home() / ".9router" / "jwt-secret",
        Path.home() / "AppData" / "Roaming" / "9router" / "jwt-secret",
        Path.home() / "AppData" / "Local" / "9router" / "jwt-secret",
    ]
    for secret_path in possible_paths:
        if secret_path.exists():
            try:
                secret = secret_path.read_text().strip()
                if not secret:
                    continue
                header = {"alg": "HS256", "typ": "JWT"}
                payload = {
                    "authenticated": True,
                    "iat": int(time.time()),
                    "exp": int(time.time()) + 86400 * 365,
                }

                def b64url(data: bytes) -> str:
                    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

                header_b64 = b64url(json.dumps(header).encode())
                payload_b64 = b64url(json.dumps(payload).encode())
                sig_input = f"{header_b64}.{payload_b64}".encode()
                sig = hmac.new(secret.encode(), sig_input, hashlib.sha256).digest()
                return f"{header_b64}.{payload_b64}.{b64url(sig)}"
            except Exception:
                pass
    return ROUTER_AUTH_TOKEN


def _session_cookie(session: cffi_requests.Session, name: str) -> str | None:
    """Read cookie value from curl_cffi/requests session across jar shapes."""
    try:
        jar = getattr(session.cookies, "jar", None)
        if jar is not None:
            for c in jar:
                if getattr(c, "name", None) == name and getattr(c, "value", None):
                    return c.value
    except Exception:
        pass
    try:
        val = session.cookies.get(name)
        if val:
            return val
    except Exception:
        pass
    try:
        for c in session.cookies:
            if getattr(c, "name", None) == name and getattr(c, "value", None):
                return c.value
    except Exception:
        pass
    return None


def connect_to_router(
    session: cffi_requests.Session,
    router_base: str = ROUTER_BASE,
    router_token: str = ROUTER_AUTH_TOKEN,
    proxy: str | None = None,
    principal_id: str | None = None,
) -> bool:
    """Authorize new xAI account to 9router via pure device-code API (no browser/CSP)."""
    print("\n[+] Menghubungkan akun ke 9router...")
    if router_token == ROUTER_AUTH_TOKEN:
        router_token = get_9router_auth_token()
    if not router_token:
        print("  ✗ JWT 9router kosong (cek ~/.9router/jwt-secret)")
        return False

    sso_cookie = _session_cookie(session, "sso")
    sso_rw_cookie = _session_cookie(session, "sso-rw")
    if not sso_cookie:
        print("  ✗ Cookie SSO tidak ditemukan di session (create-account belum login?)")
        return False

    # Ensure cookies present for auth.x.ai host as well
    try:
        session.cookies.set("sso", sso_cookie, domain=".x.ai", path="/")
        if sso_rw_cookie:
            session.cookies.set("sso-rw", sso_rw_cookie, domain=".x.ai", path="/")
    except Exception:
        pass

    # Step 1: device code from 9router
    try:
        resp = std_requests.get(
            f"{router_base.rstrip('/')}/api/oauth/grok-cli/device-code",
            cookies={"auth_token": router_token},
            headers={"Accept": "*/*"},
            timeout=15,
        )
        if resp.status_code != 200:
            err_msg = resp.text[:200] if resp.text else "No response body"
            print(f"  ✗ 9router device-code gagal ({resp.status_code}): {err_msg}")
            return False
        data = resp.json()
    except Exception as e:
        print(f"  ✗ 9router tidak dapat dijangkau: {e}")
        return False

    device_code = data.get("device_code") or data.get("deviceCode")
    code_verifier = data.get("codeVerifier") or data.get("code_verifier")
    user_code = data.get("user_code") or data.get("userCode")
    if not device_code or not user_code or not code_verifier:
        print(f"  ✗ 9router response tidak lengkap: {data}")
        return False

    auth_headers = {
        "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "content-type": "application/x-www-form-urlencoded",
        "origin": "https://accounts.x.ai",
        "referer": f"https://accounts.x.ai/oauth2/device?user_code={user_code}",
        "sec-fetch-dest": "document",
        "sec-fetch-mode": "navigate",
        "sec-fetch-site": "same-site",
    }

    # Step 2: verify (Continue)
    try:
        r1 = session.post(
            "https://auth.x.ai/oauth2/device/verify",
            data=f"user_code={quote(user_code)}",
            headers=auth_headers,
            timeout=20,
            allow_redirects=True,
        )
        print(f"  · verify: {r1.status_code}")
    except Exception as e:
        print(f"  ✗ Gagal verify device code: {e}")
        return False

    # Step 3: approve (Allow)
    principal = (principal_id or "").strip()
    approve_body = (
        f"user_code={quote(user_code)}"
        f"&action=allow"
        f"&principal_type=User"
        f"&principal_id={quote(principal)}"
    )
    auth_headers["referer"] = f"https://accounts.x.ai/oauth2/device/consent?user_code={user_code}"
    try:
        r2 = session.post(
            "https://auth.x.ai/oauth2/device/approve",
            data=approve_body,
            headers=auth_headers,
            timeout=20,
            allow_redirects=True,
        )
        print(f"  · approve: {r2.status_code}")
    except Exception as e:
        print(f"  ✗ Gagal approve device code: {e}")
        return False

    # Step 4: poll 9router (pending/slow_down retries)
    poll_payload = {
        "deviceCode": device_code,
        "codeVerifier": code_verifier,
        "extraData": None,
    }
    poll_headers = {"Accept": "*/*", "Content-Type": "application/json"}
    poll_cookies = {"auth_token": router_token}

    for attempt in range(12):
        try:
            poll_resp = std_requests.post(
                f"{router_base.rstrip('/')}/api/oauth/grok-cli/poll",
                json=poll_payload,
                cookies=poll_cookies,
                headers=poll_headers,
                timeout=20,
            )
            try:
                poll_data = poll_resp.json()
            except Exception:
                print(f"  ✗ Poll non-JSON ({poll_resp.status_code}): {poll_resp.text[:200]}")
                return False

            if poll_data.get("success"):
                print("  ✓ Akun berhasil terhubung ke 9router!")
                return True

            err = str(poll_data.get("error") or "")
            pending = bool(poll_data.get("pending")) or err in {
                "authorization_pending",
                "slow_down",
            }
            if pending:
                wait = 5 if err == "slow_down" else 2
                print(f"  · poll pending ({attempt+1}/12): {err or 'authorization_pending'}")
                time.sleep(wait)
                continue

            print(f"  ✗ Koneksi 9router gagal: {poll_data}")
            return False
        except Exception as e:
            print(f"  ✗ Poll error: {e}")
            if attempt < 11:
                time.sleep(2)
                continue
            return False

    print("  ✗ Koneksi 9router gagal: timeout poll")
    return False


import threading as _threading
import datetime as _dt


def _print_lock_fn():
    """Return a module-level print lock (created once)."""
    if not hasattr(_print_lock_fn, "_lock"):
        _print_lock_fn._lock = _threading.Lock()
    return _print_lock_fn._lock


def _safe_print(*a, **kw):
    with _print_lock_fn():
        print(*a, **kw)


def register_one(args, worker_id: int = 0) -> bool:
    """Buat satu akun. Return True jika berhasil."""
    prefix = f"[#{worker_id}] " if worker_id else ""

    email = random_email()
    given_name = random.choice(FIRST_NAMES)
    family_name = random.choice(LAST_NAMES)

    _safe_print(f"\n{prefix}📧 {email}  👤 {given_name} {family_name}")

    # inbox
    mail = TempEmail(email, proxy=None)
    try:
        mail.warm()
    except Exception:
        pass

    # session
    session = make_session(args.impersonate, args.proxy)
    if not args.no_warmup:
        try:
            warmup(session)
        except Exception:
            pass

    # 1) send code
    try:
        send_resp = send_code(session, email)
    except Exception as e:
        _safe_print(f"{prefix}  ✗ Gagal mengirim kode: {e}")
        return False
    if send_resp.status_code >= 400:
        try:
            err = send_resp.json().get("error") or send_resp.text[:80]
        except Exception:
            err = send_resp.text[:80]
        _safe_print(f"{prefix}  ✗ Email ditolak: {err}")
        return False
    _safe_print(f"{prefix}  [1/4] Kode verifikasi terkirim!")

    # 2) OTP
    code = mail.wait_for_code(max_retries=args.otp_retries, delay=args.otp_delay)
    if not code:
        _safe_print(f"{prefix}  ✗ Kode OTP tidak diterima")
        return False
    _safe_print(f"{prefix}  [2/4] Kode OTP diterima: {code}")

    # 3) verify email
    try:
        verify_resp = verify_email(session, email, code)
    except Exception as e:
        _safe_print(f"{prefix}  ✗ Gagal verifikasi: {e}")
        return False
    if verify_resp.status_code >= 400:
        _safe_print(f"{prefix}  ✗ Kode tidak valid")
        return False
    _safe_print(f"{prefix}  [3/4] Email terverifikasi, melewati keamanan...")

    # 4) turnstile
    try:
        token = solve_turnstile(
            sitekey=args.sitekey,
            page_url=TURNSTILE_PAGE_URL,
            solver_base=args.solver,
            max_wait=args.turnstile_wait,
            proxy=args.proxy,
        )
    except Exception as e:
        _safe_print(f"{prefix}  ✗ Verifikasi keamanan gagal: {e}")
        return False

    # 5) create account
    try:
        create_resp = create_account(
            session=session,
            email=email,
            password=args.password,
            given_name=given_name,
            family_name=family_name,
            email_code=code,
            turnstile_token=token,
        )
    except Exception as e:
        _safe_print(f"{prefix}  ✗ Gagal membuat akun: {e}")
        return False

    if create_resp.status_code >= 400:
        try:
            res_j = create_resp.json()
            err = res_j.get("error") or res_j.get("message") or create_resp.text[:120]
        except Exception:
            err = create_resp.text[:120]
        _safe_print(f"{prefix}  ✗ Gagal membuat akun (status {create_resp.status_code}): {err}")
        return False

    try:
        uid = create_resp.json().get("session", {}).get("userId", "-")
    except Exception:
        uid = "-"
    _safe_print(f"{prefix}  [4/4] ✅ Akun berhasil dibuat!")

    # Normalize auth cookies to .x.ai so device approve works on auth.x.ai
    try:
        jar = getattr(session.cookies, "jar", session.cookies)
        pairs = []
        for c in jar:
            name = getattr(c, "name", None)
            value = getattr(c, "value", None)
            if name and value:
                pairs.append((name, value))
        for name, value in pairs:
            if name in {"sso", "sso-rw"} or name.startswith("sso"):
                try:
                    session.cookies.set(name, value, domain=".x.ai", path="/")
                except Exception:
                    pass
    except Exception:
        pass

    # 6) 9router
    router_status = "-"
    if args.router:
        ok = connect_to_router(
            session=session,
            router_base=args.router_base,
            router_token=args.router_token,
            proxy=args.proxy,
            principal_id=None if uid == "-" else uid,
        )
        router_status = "connected" if ok else "failed"

    # simpan ke accounts.txt
    ts = _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"{email}|{args.password}|{given_name} {family_name}|{uid}|router={router_status}|{ts}\n"
    with _print_lock_fn():
        with open("accounts.txt", "a", encoding="utf-8") as f:
            f.write(line)
    _safe_print(f"{prefix}  💾 Tersimpan → accounts.txt")
    return True


def main() -> int:
    args = argparse.Namespace(
        email=None,
        proxy=None,
        impersonate="chrome136",
        password=DEFAULT_PASSWORD,
        given_name=None,
        family_name=None,
        code=None,
        turnstile_token=None,
        solver=TURNSTILE_SOLVER_BASE,
        sitekey=TURNSTILE_SITEKEY,
        no_warmup=False,
        send_only=False,
        verify_only=False,
        otp_retries=25,
        otp_delay=4,
        turnstile_wait=180,
        router=True,
        router_token=ROUTER_AUTH_TOKEN,
        router_base=ROUTER_BASE,
        verbose=False,
        count=None,
        threads=None,
    )

    if args.count is None:
        try:
            args.count = int(input("Berapa banyak akun yang ingin dibuat? "))
        except (ValueError, EOFError):
            args.count = 1
    if args.threads is None:
        try:
            args.threads = int(input("Berapa thread (proses paralel)? [1 = satu-satu] "))
        except (ValueError, EOFError):
            args.threads = 1
    if args.proxy is None:
        try:
            pakai = input("Mau pakai proxy? (y/n) ").strip().lower()
            if pakai == "y":
                args.proxy = input("Masukkan proxy (http://user:pass@host:port): ").strip() or None
        except EOFError:
            pass

    args.count = max(1, args.count)
    args.threads = max(1, min(args.threads, args.count))

    print(f"\n🚀 Membuat {args.count} akun dengan {args.threads} thread...")
    print("─" * 46)

    results = {"ok": 0, "fail": 0}
    lock = _threading.Lock()
    start_time = _dt.datetime.now()

    def worker(wid: int):
        ok = register_one(args, worker_id=wid)
        with lock:
            if ok:
                results["ok"] += 1
            else:
                results["fail"] += 1

    pending = list(range(1, args.count + 1))
    while pending:
        batch = pending[: args.threads]
        pending = pending[args.threads :]
        threads = [_threading.Thread(target=worker, args=(wid,), daemon=True) for wid in batch]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

    elapsed = _dt.datetime.now() - start_time
    total_sec = int(elapsed.total_seconds())
    menit, detik = divmod(total_sec, 60)

    print("\n" + "─" * 46)
    print(f"✅ Berhasil : {results['ok']}")
    if results["fail"]:
        print(f"❌ Gagal    : {results['fail']}")
    print(f"⏱ Waktu    : {menit} menit {detik} detik")
    print(f"📄 Lihat akun di: accounts.txt")
    return 0 if results["fail"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
