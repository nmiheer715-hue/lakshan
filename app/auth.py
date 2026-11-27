"""Doctor accounts and login sessions (standard library only).

- Passwords are stored as salted PBKDF2-SHA256 hashes, never in plain text.
- A session is a random token in an HttpOnly, SameSite=Strict cookie, kept in memory
  (everyone logs in again after a restart) and expiring after 12 hours.
- Five wrong passwords from one address lock that address out for 5 minutes.

Add a doctor from the command line:
    python -m app.auth add <username> "<Display name>" [department]
"""

import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from pathlib import Path

DOCTORS_FILE = Path(os.environ.get("LAKSHAN_DOCTORS", Path(__file__).resolve().parent.parent / "data" / "doctors.json"))
SESSION_HOURS = 12
ITERATIONS = 200_000
MAX_FAILURES, LOCKOUT_SECONDS = 5, 300
COOKIE = "lakshan_session"

# Demo accounts so judges can open the doctor view without any setup.
# Created only when no doctor accounts exist yet, and only if LAKSHAN_DEMO_LOGINS is not "0".
DEMO_DOCTORS = [
    ("dr.kavya", "Dr. Kavya Rao", "General OPD", "lakshan-demo"),
    ("dr.arun", "Dr. Arun Das", "General OPD", "lakshan-demo"),
]

_lock = threading.Lock()
_sessions = {}  # token -> {"username", "expires"}
_failures = {}  # ip -> [count, first_failure_time]


def hash_password(password, salt=None):
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${salt.hex()}${digest.hex()}"


def check_password(password, stored):
    try:
        _, iterations, salt_hex, digest_hex = stored.split("$")
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iterations))
    except (ValueError, AttributeError):
        return False
    return hmac.compare_digest(digest.hex(), digest_hex)


def load_doctors():
    if DOCTORS_FILE.exists():
        try:
            return json.loads(DOCTORS_FILE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return {}
    return {}


def save_doctors(doctors):
    DOCTORS_FILE.parent.mkdir(parents=True, exist_ok=True)
    DOCTORS_FILE.write_text(json.dumps(doctors, ensure_ascii=False, indent=1), encoding="utf-8")


def add_doctor(username, display_name, password, department=""):
    username = username.strip().lower()
    if not username or len(password) < 8:
        raise ValueError("Username needed and password must be at least 8 characters")
    with _lock:
        doctors = load_doctors()
        doctors[username] = {"name": display_name.strip(), "department": department.strip(),
                             "password": hash_password(password)}
        save_doctors(doctors)


def ensure_demo_doctors():
    """Create the demo accounts on first start, so the app works with no setup."""
    if os.environ.get("LAKSHAN_DEMO_LOGINS", "1") == "0" or load_doctors():
        return False
    for username, name, dept, password in DEMO_DOCTORS:
        add_doctor(username, name, password, dept)
    return True


def public(username):
    d = load_doctors().get(username)
    return {"username": username, "name": d["name"], "department": d.get("department", "")} if d else None


def _locked_out(ip):
    count, first = _failures.get(ip, (0, 0))
    if count >= MAX_FAILURES and time.time() - first < LOCKOUT_SECONDS:
        return True
    if time.time() - first >= LOCKOUT_SECONDS:
        _failures.pop(ip, None)
    return False


def login(username, password, ip):
    """Returns a session token, or raises ValueError with a message safe to show."""
    with _lock:
        if _locked_out(ip):
            raise ValueError("Too many attempts. Wait 5 minutes and try again.")
        doctor = load_doctors().get((username or "").strip().lower())
        if not doctor or not check_password(password or "", doctor["password"]):
            count, first = _failures.get(ip, (0, time.time()))
            _failures[ip] = [count + 1, first]
            raise ValueError("Wrong username or password.")
        _failures.pop(ip, None)
        return _new_session(username)


def _new_session(username):
    token = secrets.token_urlsafe(32)
    _sessions[token] = {"username": username.strip().lower(), "expires": time.time() + SESSION_HOURS * 3600}
    return token


def demo_accounts():
    """Demo doctors that can be picked on the login page.

    Only while demo logins are on, and only accounts that still have the demo
    password: once someone changes a demo account's password, it disappears here.
    """
    if os.environ.get("LAKSHAN_DEMO_LOGINS", "1") == "0":
        return []
    doctors = load_doctors()
    out = []
    for username, _, _, password in DEMO_DOCTORS:
        d = doctors.get(username)
        if d and check_password(password, d["password"]):
            out.append(public(username))
    return out


def demo_login(username):
    """Log in as a demo doctor without typing the password (demo mode only)."""
    if username not in {d["username"] for d in demo_accounts()}:
        raise ValueError("That demo account is not available.")
    with _lock:
        return _new_session(username)


def logout(token):
    with _lock:
        _sessions.pop(token, None)


def user_for(token):
    """The logged-in doctor's public details, or None."""
    session = _sessions.get(token or "")
    if not session:
        return None
    if session["expires"] < time.time():
        logout(token)
        return None
    return public(session["username"])


def token_from_cookie(header):
    for part in (header or "").split(";"):
        name, _, value = part.strip().partition("=")
        if name == COOKIE:
            return value
    return None


def session_cookie(token, max_age=SESSION_HOURS * 3600):
    secure = "; Secure" if os.environ.get("LAKSHAN_HTTPS") == "1" else ""
    return f"{COOKIE}={token}; Path=/; HttpOnly; SameSite=Strict; Max-Age={max_age}{secure}"


if __name__ == "__main__":
    import getpass
    import sys

    if len(sys.argv) >= 4 and sys.argv[1] == "add":
        pw = getpass.getpass(f"Password for {sys.argv[2]}: ")
        add_doctor(sys.argv[2], sys.argv[3], pw, sys.argv[4] if len(sys.argv) > 4 else "")
        print(f"Added {sys.argv[2]}.")
    elif len(sys.argv) == 2 and sys.argv[1] == "list":
        for u, d in load_doctors().items():
            print(f"{u:15s} {d['name']}  ({d.get('department', '')})")
    else:
        print(__doc__)
