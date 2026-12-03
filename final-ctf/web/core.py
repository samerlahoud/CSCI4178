"""CampusSwap lab state and intentionally vulnerable application primitives.

Python standard library only. The marketplace database is separate from mission
state so the deliberately injectable login does not expose scoring tables.
"""
import base64
import hashlib
import hmac
import json
import re
import secrets
import sqlite3
import time
import unicodedata
from contextlib import contextmanager
from pathlib import Path

FLAGS = {
    1: "CS{the_migration_was_not_finished}",
    2: "CS{a_quote_is_not_a_credential}",
    3: "CS{the_token_chose_its_own_rules}",
    4: "CS{a_picture_is_not_a_pickup_address}",
    6: "CS{the_forgotten_service_still_answers}",
}
CHALLENGES = {
    1: {"title": "Old baggage", "tag": "RECON", "points": 100, "level": "Warm-up", "url": "/marketplace", "objective": "Find what the migration accidentally left public.", "hints": [
        "A crawler may be told about paths that the navigation never mentions.",
        "Read /robots.txt. A disallowed path is an instruction to crawlers, not an access control.",
        "Open /migration/ and inspect the archived member export. The recovery receipt is a flag."]},
    2: {"title": "Seller's side of the story", "tag": "SQL INJECTION", "points": 150, "level": "Approachable", "url": "/login", "objective": "Open riley's private seller workspace without knowing the password.", "hints": [
        "Try a small probe in the seller login and read the response carefully.",
        "The legacy login builds a SQLite query from the form fields. Can you end the username string and comment out the password condition?",
        "Username: riley' -- followed by a space. Use any password. Open the seller workspace and read the support receipt."]},
    3: {"title": "Moderator, apparently", "tag": "IDENTITY", "points": 200, "level": "Intermediate", "url": "/account", "objective": "Turn the supplied ordinary member session into moderator access.", "hints": [
        "Create the demo member session. Inspect the cs_token cookie; use your browser's developer tools.",
        "A signed JWT has a header, claims and a signature. Editing the role alone should fail. What if the verifier accepts an unsigned algorithm?",
        "Base64url-encode header {\"alg\":\"none\",\"typ\":\"JWT\"}. Keep the original claims but change role to moderator. Use header.payload. with an empty signature. Replace cs_token, then open /moderator."]},
    4: {"title": "A moment out of time", "tag": "PHOTO", "points": 250, "level": "Investigation", "url": "/pickup", "objective": "Find the month and year this photograph was taken.", "hints": [
        "Look for clues in the exhibition stands and the building. Who took the photograph?",
        "Samer Lahoud's personal website may help connect the photograph to a conference visit.",
        "Find the EuCNC & 6G Summit held in Málaga, then check its dates against Samer Lahoud's conference activity."]},
    6: {"title": "Still listening", "tag": "NETWORK SERVICE BONUS", "points": 300, "level": "Optional stretch", "url": "/network", "objective": "Find the forgotten service and recover its flag.", "hints": [
        "The portal is not the only listener. Inspect only 127.0.0.1 TCP ports 8100–8105 in this lab; compare the HTTP responses.",
        "The sync service's /status response names a manifest. Follow it, distinguish report data from ordinary inventory, and download the compressed export.",
        "Default ports: nmap -sT -sV -p 8100-8105 127.0.0.1. Open http://127.0.0.1:8103/status, follow manifest to /exports/index.json, then decompress reports-closed.csv.gz and inspect the CS-1847 row. If nmap is unavailable, the handout describes a Python alternative."]},
}
TOKEN_KEY = b"campusswap-legacy-session-signing-key"
CORE_CHALLENGES = frozenset({1, 2, 3, 4})


def b64u(raw):
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def b64decode(raw):
    return base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4))


def issue_token(user, role):
    header = b64u(b'{"alg":"HS256","typ":"JWT"}')
    payload = b64u(json.dumps({"user": user, "role": role, "iss": "campusswap"}, separators=(",", ":")).encode())
    sig = b64u(hmac.new(TOKEN_KEY, f"{header}.{payload}".encode(), hashlib.sha256).digest())
    return f"{header}.{payload}.{sig}"


def verify_token(token, allow_unsigned=True):
    try:
        h, p, sig = token.split(".")
        header, claims = json.loads(b64decode(h)), json.loads(b64decode(p))
        if not isinstance(header, dict) or not isinstance(claims, dict):
            return {}
        if claims.get("iss") != "campusswap" or not all(isinstance(claims.get(k), str) for k in ("user", "role")):
            return {}
        algorithm = header.get("alg")
        # INTENTIONAL teaching vulnerability, only for the member/moderator token.
        if allow_unsigned and algorithm == "none" and sig == "":
            return claims
        if algorithm == "HS256":
            expected = b64u(hmac.new(TOKEN_KEY, f"{h}.{p}".encode(), hashlib.sha256).digest())
            if hmac.compare_digest(expected, sig):
                return claims
    except (ValueError, TypeError, AttributeError, UnicodeError):
        pass
    return {}


class State:
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.market = self.root / "market.db"
        self.mission = self.root / "missions.db"
        with self.db(self.market) as db:
            db.executescript("""
              CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, username TEXT, password TEXT, role TEXT);
              INSERT OR IGNORE INTO users VALUES (1,'riley','v7!BridgeLamp29','seller');
              INSERT OR IGNORE INTO users VALUES (2,'mara','demo-member','member');
              INSERT OR IGNORE INTO users VALUES (3,'devon','N0tAnActualCampusAccount!','moderator');
            """)
        with self.db(self.mission) as db:
            db.executescript("""
              CREATE TABLE IF NOT EXISTS teams (
                id TEXT PRIMARY KEY, code TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
                started REAL, finished REAL, found TEXT NOT NULL DEFAULT '[]',
                hints TEXT NOT NULL DEFAULT '{}', evidence TEXT NOT NULL DEFAULT '{}',
                hint_views TEXT NOT NULL DEFAULT '{}',
                review_state TEXT NOT NULL DEFAULT 'hold', reports_closed INTEGER NOT NULL DEFAULT 0,
                trace TEXT NOT NULL DEFAULT '[]', defended INTEGER NOT NULL DEFAULT 0);
              CREATE TABLE IF NOT EXISTS comments (id INTEGER PRIMARY KEY, team TEXT NOT NULL, author TEXT NOT NULL, text TEXT NOT NULL);
            """)
            columns = {r[1] for r in db.execute("PRAGMA table_info(teams)")}
            if "hint_views" not in columns:
                db.execute("ALTER TABLE teams ADD COLUMN hint_views TEXT NOT NULL DEFAULT '{}'")
        keypath = self.root / "receipt.key"
        if not keypath.exists():
            try:
                with keypath.open("xb") as fh:
                    fh.write(secrets.token_bytes(32))
            except FileExistsError:
                pass
        self.receipt_key = keypath.read_bytes()

    @contextmanager
    def db(self, path=None):
        conn = sqlite3.connect(path or self.mission, timeout=15)
        conn.row_factory = sqlite3.Row
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def team(self, team_id=None):
        with self.db() as db:
            row = db.execute("SELECT * FROM teams WHERE id=?", (team_id or "",)).fetchone()
            if not row:
                team_id = secrets.token_hex(24)
                code = secrets.token_hex(6).upper()
                db.execute("INSERT INTO teams(id,code,name) VALUES (?,?,?)", (team_id, code, "Your team"))
                row = db.execute("SELECT * FROM teams WHERE id=?", (team_id,)).fetchone()
            return dict(row)

    def update(self, team_id, **fields):
        allowed = {"name", "started", "finished", "found", "hints", "evidence", "review_state", "reports_closed", "trace", "defended"}
        if not fields or not set(fields) <= allowed:
            raise ValueError("invalid team fields")
        with self.db() as db:
            db.execute("UPDATE teams SET " + ",".join(k + "=?" for k in fields) + " WHERE id=?", (*fields.values(), team_id))

    def start(self, team_id, name):
        with self.db() as db:
            db.execute("UPDATE teams SET name=?, started=COALESCE(started,?) WHERE id=?", (name.strip()[:40] or "Your team", time.time(), team_id))

    def join(self, code):
        with self.db() as db:
            row = db.execute("SELECT * FROM teams WHERE code=?", (code.strip().upper(),)).fetchone()
            return dict(row) if row else None

    def submit(self, team_id, flag):
        hit = next((n for n, text in FLAGS.items() if n in CHALLENGES and text == flag.strip()), None)
        if not hit:
            return "That receipt does not match a challenge. Check the complete CS{…} string.", False
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM teams WHERE id=?", (team_id,)).fetchone()
            if not row["started"]:
                return "Start your team clock before submitting receipts.", False
            found = set(json.loads(row["found"]))
            if hit in found:
                return "Already recorded. Your score has not changed.", True
            found.add(hit)
            finished = row["finished"]
            if CORE_CHALLENGES <= found and finished is None:
                finished = time.time()
            db.execute("UPDATE teams SET found=?,finished=? WHERE id=?", (json.dumps(sorted(found)), finished, team_id))
        return f"Evidence accepted · {CHALLENGES[hit]['title']} complete.", True

    def hint(self, team_id, n, level):
        if n not in CHALLENGES or level not in (1, 2, 3):
            raise ValueError("invalid hint")
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM teams WHERE id=?", (team_id,)).fetchone()
            hints = json.loads(row["hints"])
            views = json.loads(row["hint_views"])
            views[str(n)] = max(level, views.get(str(n), 0))
            # Once submitted, earned points are frozen; hints remain readable.
            if n not in json.loads(row["found"]):
                hints[str(n)] = max(level, hints.get(str(n), 0))
            db.execute("UPDATE teams SET hints=?,hint_views=? WHERE id=?", (json.dumps(hints), json.dumps(views), team_id))

    def save_evidence(self, team_id, data):
        self.update(team_id, evidence=json.dumps(data))

    def comments(self, team_id):
        seeds = [
            {"id": 0, "author": "Jess", "text": "Seller asked for a $40 deposit before I could inspect the laptop. Is that normal?"},
            {"id": -1, "author": "Owen", "text": "I found a conference photograph among the attachments. Does anyone recognize it?"},
            {"id": -2, "author": "Riley", "text": "Moving out. Lots of interest. Deposit holds it. Please do not ask about the missing keys."},
        ]
        with self.db() as db:
            return seeds + [dict(r) for r in db.execute("SELECT id,author,text FROM comments WHERE team=? ORDER BY id", (team_id,))]

    def comment(self, team_id, author, text):
        with self.db() as db:
            count = db.execute("SELECT COUNT(*) FROM comments WHERE team=?", (team_id,)).fetchone()[0]
            if count >= 50:
                return False
            db.execute("INSERT INTO comments(team,author,text) VALUES (?,?,?)", (team_id, author[:40] or "Anonymous member", text[:2000]))
        return True

    def remove_comment(self, team_id, comment_id):
        with self.db() as db:
            db.execute("DELETE FROM comments WHERE team=? AND id=?", (team_id, comment_id))

    def seller_login(self, username, password):
        # INTENTIONAL SQL injection, confined to the marketplace database.
        query = f"SELECT username,role FROM users WHERE username='{username}' AND password='{password}'"
        with self.db(self.market) as db:
            return db.execute(query).fetchone()

    def receipt(self, team):
        found = sorted(n for n in json.loads(team["found"]) if n in CHALLENGES)
        elapsed = int((team["finished"] or time.time()) - team["started"]) if team["started"] else 0
        data = {"team": team["name"], "completed": found, "score": score(team), "hints": json.loads(team["hints"]), "elapsed_seconds": elapsed, "core_complete": CORE_CHALLENGES <= set(found)}
        data["receipt"] = hmac.new(self.receipt_key, json.dumps(data, sort_keys=True).encode(), hashlib.sha256).hexdigest()[:12].upper()
        return data


def available_points(team, n):
    level = json.loads(team["hints"]).get(str(n), 0)
    return CHALLENGES[n]["points"] * (100 - {0: 0, 1: 0, 2: 10, 3: 25}[level]) // 100


def score(team):
    return sum(available_points(team, n) for n in json.loads(team["found"]) if n in CHALLENGES)


def normalized(text):
    return re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()).strip()


def validate_photo_date(month, year):
    return normalized(str(month)) in {"6", "06", "jun", "june", "juin"} and str(year).strip() == "2026"
