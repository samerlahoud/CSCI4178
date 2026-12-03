"""CampusSwap classroom investigation lab. Python standard library only."""
import html
import json
import mimetypes
import os
import re
import sqlite3
import time
from dataclasses import dataclass, field
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from string import Template
from urllib.parse import parse_qs, urlsplit

from core import CHALLENGES, CORE_CHALLENGES, FLAGS, State, available_points, issue_token, score, validate_photo_date, verify_token

HERE = Path(__file__).parent
BASE = (HERE / "templates/base.html").read_text(encoding="utf-8")


def esc(value):
    return html.escape(str(value), quote=True)


def badge(text, kind=""):
    return f'<span class="badge {kind}">{esc(text)}</span>'


def note(text, good=False):
    return f'<div class="notice {"success" if good else "warning"}" role="status">{esc(text)}</div>'


def flag_card(n, explanation="Audit receipt"):
    return f'<aside class="evidence"><span class="eyebrow">Flag found · {esc(explanation)}</span><code>{FLAGS[n]}</code><form method="post" action="/mission/submit"><input type="hidden" name="flag" value="{FLAGS[n]}"><button class="button small">Record flag & return to challenges →</button></form></aside>'


def product_art(kind="laptop"):
    # Local vector product illustrations, not photographs of actual sale items.
    if kind == "laptop":
        shapes = '<rect x="58" y="25" width="204" height="126" rx="9" fill="#192f35" stroke="#61858c" stroke-width="4"/><rect x="68" y="35" width="184" height="106" rx="4" fill="#314c52"/><path d="M125 141L199 35h53v106" fill="#5d7771" opacity=".45"/><path d="M37 162h246l-19 14H56z" fill="#b7b4a0"/><rect x="131" y="161" width="58" height="4" rx="2" fill="#657b79"/><circle cx="160" cy="30" r="2" fill="#a6b3a7"/>'
    elif kind == "bike":
        shapes = '<g fill="none" stroke="#e4c474" stroke-width="6"><circle cx="78" cy="128" r="42"/><circle cx="245" cy="128" r="42"/><path d="M78 128l49-73 48 73H78l29-48h109l29 48-36-92h23M111 55h31"/></g>'
    elif kind == "book":
        shapes = '<path d="M83 35l143-9v143l-143 12z" fill="#b76b50"/><path d="M95 44l120-8v121l-120 11z" fill="#eadfc4"/><path d="M95 44v124l-12 13V35z" fill="#91513d"/><g stroke="#6d7d70" stroke-width="4"><path d="M114 73l78-5M114 88l78-5M114 103l54-4"/></g><text x="112" y="139" font-size="14" fill="#654d43">NO HIGHLIGHTS*</text>'
    else:
        shapes = '<path d="M80 83l48-43h64l48 43-27 37-21-18v76h-64v-76l-21 18z" fill="#648e75" stroke="#a3bea6" stroke-width="3"/><path d="M140 42q20 35 40 0" fill="none" stroke="#d8ddc9" stroke-width="5"/><text x="139" y="119" font-size="24" fill="#e5ead3">CS</text>'
    return f'<svg viewBox="0 0 320 200" aria-hidden="true" class="product-art">{shapes}</svg>'


@dataclass
class Response:
    body: object = ""
    status: int = 200
    headers: list = field(default_factory=list)

    def cookie(self, key, value, http_only=False):
        jar = SimpleCookie()
        jar[key] = value
        jar[key]["path"] = "/"
        jar[key]["samesite"] = "Lax"
        if http_only:
            jar[key]["httponly"] = True
        self.headers.append(("Set-Cookie", jar[key].OutputString()))
        return self


class Application:
    def __init__(self, data_dir=None):
        self.state = State(data_dir or os.environ.get("CAMPUSSWAP_DATA", str(HERE / "data")))

    def page(self, title, body, team, section="market", status=200, challenge=None):
        found = json.loads(team["found"])
        content = Template(BASE).substitute(
            title=esc(title), body=body, section=esc(section),
            points=score(team), progress=sum(n in found for n in CORE_CHALLENGES),
            team=esc(team["name"]),
            task_tools=self.task_tools(team, challenge) if challenge else "",
        )
        return Response(content, status, [("Content-Type", "text/html; charset=utf-8")])

    def hints(self, team, n, return_to="/mission", opened=False):
        level = json.loads(team["hint_views"]).get(str(n), 0)
        solved = n in json.loads(team["found"])
        content = ""
        for h, text in enumerate(CHALLENGES[n]["hints"], 1):
            if h <= level:
                content += f'<div class="revealed-hint"><b>Hint {h}</b><p>{esc(text)}</p></div>'
            else:
                cost = "No cost · already solved" if solved else ("Free", "10% deduction", "25% deduction")[h-1]
                content += f'<form method="post" action="/mission/hint/{n}/{h}#hints-{n}"><input type="hidden" name="return_to" value="{esc(return_to)}"><button class="hint-button" {"disabled" if not team["started"] else ""}>Reveal hint {h}<span>{cost}</span></button></form>'
        if not team["started"]:
            content = '<p><a href="/mission">Start your team on the challenge page</a> to use hints.</p>' + content
        return f'<details class="hints" id="hints-{n}" {"open" if opened and level else ""}><summary>Hints <span>{level}/3 used</span></summary>{content}</details>'

    def task_tools(self, team, n):
        found = json.loads(team["found"])
        links = "".join(f'<a href="{c["url"]}" {"aria-current=page" if k==n else ""}>{"✓ " if k in found else ""}{"Bonus" if k==6 else k} {esc(c["title"])}</a>' for k,c in CHALLENGES.items())
        label = "Bonus" if n == 6 else f"Challenge {n}"
        return f'<nav class="task-nav" aria-label="Switch challenge">{links}</nav><section class="task-help"><div><span class="eyebrow">{label} · {available_points(team,n)} pts available</span><p>{esc(CHALLENGES[n]["objective"])}</p></div>{self.hints(team,n,CHALLENGES[n]["url"],True)}</section>'

    @staticmethod
    def redirect(path):
        return Response("", 303, [("Location", path)])

    def handle(self, method, target, form=None, cookies=None):
        form, cookies = form or {}, cookies or {}
        path = urlsplit(target).path
        if path.startswith("/static/"):
            candidate = (HERE / "static" / path.removeprefix("/static/")).resolve()
            if candidate.parent != (HERE / "static").resolve() or not candidate.is_file():
                return Response("Not found", 404)
            return Response(candidate.read_bytes(), headers=[("Content-Type", mimetypes.guess_type(candidate.name)[0] or "application/octet-stream")])
        team = self.state.team(cookies.get("cs_mission"))
        if method not in {"GET", "POST", "HEAD"}:
            result = Response("Method not allowed", 405)
        else:
            result = self.route(method, path, form, cookies, team)
        if cookies.get("cs_mission") != team["id"] and not any(k == "Set-Cookie" and v.startswith("cs_mission=") for k, v in result.headers):
            result.cookie("cs_mission", team["id"], True)
        result.headers += [("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"), ("Referrer-Policy", "same-origin")]
        return result

    def route(self, method, path, f, cookies, team):
        if path == "/marketplace":
            return self.home(team)
        if path in {"/", "/scoreboard", "/mission"}:
            return self.mission(team)
        if path == "/mission/start" and method == "POST":
            self.state.start(team["id"], f.get("team", ""))
            return self.redirect("/mission")
        if path == "/mission/join" and method == "POST":
            joined = self.state.join(f.get("code", ""))
            if not joined:
                return self.mission(team, "No team matches that join code. Check the code on your teammate's Mission Control.")
            return self.redirect("/mission").cookie("cs_mission", joined["id"], True)
        if path == "/mission/submit" and method == "POST":
            text, good = self.state.submit(team["id"], f.get("flag", ""))
            return self.mission(self.state.team(team["id"]), text, good)
        if path == "/mission/receipt":
            return Response(json.dumps(self.state.receipt(team), indent=2), headers=[("Content-Type", "application/json"), ("Content-Disposition", 'attachment; filename="campusswap-receipt.json"')])
        match = re.fullmatch(r"/mission/hint/([1-6])/([1-3])", path)
        if match and int(match.group(1)) in CHALLENGES and method == "POST":
            n, level = map(int, match.groups())
            if not team["started"]:
                return self.mission(team, "Start your team clock before requesting hints.")
            self.state.hint(team["id"], n, level)
            updated = self.state.team(team["id"])
            target = f.get("return_to", "/mission")
            if target == CHALLENGES[n]["url"]:
                return self.route("GET", target, {}, cookies, updated)
            return self.mission(updated, f"Hint {level} revealed for {CHALLENGES[n]['title']}.", True, open_hint=n)
        if path == "/robots.txt":
            return Response("User-agent: *\nDisallow: /migration/\nDisallow: /moderator\nAllow: /\n", headers=[("Content-Type", "text/plain; charset=utf-8")])
        if path in {"/migration", "/migration/"}:
            return self.archive(team)
        if path == "/migration/members-2025.csv.bak":
            return Response(f"username,display_name,role\nriley,Riley,seller\nmara,Mara,member\ndevon,Devon,moderator\n\n# Migration batch M-12: import succeeded.\n# Recovery receipt: {FLAGS[1]}\n", headers=[("Content-Type", "text/plain; charset=utf-8")])
        if path == "/migration/deploy-notes.txt":
            return Response("M-12 handover, 2026-11-28\nMarketplace moved; seller authentication still uses the legacy SQLite handler.\nMember sessions and seller sessions are separate.\nRemove the migration directory after verification.\nTicket OPS-81: old sync listeners were not included in the front-end migration.\n", headers=[("Content-Type", "text/plain; charset=utf-8")])
        if path == "/login":
            return self.login(team, method, f)
        if path == "/seller":
            claims = verify_token(cookies.get("cs_seller", ""), allow_unsigned=False)
            if claims.get("user") != "riley" or claims.get("role") != "seller":
                return self.login(team, "GET", {}, "Sign in as the listing's seller to view this workspace.")
            return self.seller(team)
        if path == "/account/demo" and method == "POST":
            return self.redirect("/account").cookie("cs_token", issue_token("mara", "member"))
        if path == "/account":
            return self.account(team, cookies)
        if path in {"/moderator", "/staff"}:
            return self.moderator(team, cookies)
        if path in {"/listing/1847", "/comments"}:
            return self.listing(team)
        if path == "/comment" and method == "POST":
            text = f.get("text", "").strip()
            if not text:
                return self.listing(team, "Write a comment before posting.")
            if not self.state.comment(team["id"], f.get("author", "Member"), text):
                return self.listing(team, "Discussion limit reached. Remove one of your test comments first.")
            return self.redirect("/listing/1847#discussion")
        if path == "/comment/remove" and method == "POST":
            try:
                self.state.remove_comment(team["id"], int(f.get("id", "0")))
            except ValueError:
                pass
            return self.redirect("/listing/1847#discussion")
        if path == "/pickup":
            return self.pickup(team, method, f)
        if path == "/network":
            return self.network(team)
        return self.page("Page not found", '<div class="empty"><span class="eyebrow">404 / wrong turn</span><h1>Nothing listed here.</h1><p>Try the marketplace or pick another lead.</p><a class="button" href="/">Back to browsing</a></div>', team, status=404)

    def home(self, team):
        body = f'''<h1>CampusSwap marketplace</h1><p class="muted">Student listings · Halifax</p><section class="panel compact-listing"><div>{product_art()}</div><div><h2>ThinkPad. Works. Mostly.</h2><p><b>$150 · Riley · South End</b></p><p>Moving out. Charger included if I can find it. Three keys missing, but not the important ones.</p><blockquote>“$40 deposit holds it. Meet by the campus gate.”</blockquote></div></section><p>The marketplace was recently migrated. Some older files may still be publicly accessible.</p>'''
        return self.page("Marketplace", body, team, challenge=1)

    def archive(self, team):
        body = '''<div class="directory"><h1>Index of /migration/</h1><p class="muted">CampusSwap static mirror · last synchronized 2026-11-28</p><table><tr><th>Name</th><th>Last modified</th><th>Size</th></tr><tr><td><a href="/">../</a></td><td>—</td><td>—</td></tr><tr><td><a href="/migration/members-2025.csv.bak">members-2025.csv.bak</a></td><td>2026-11-28 02:14</td><td>281 B</td></tr><tr><td><a href="/migration/deploy-notes.txt">deploy-notes.txt</a></td><td>2026-11-28 02:19</td><td>312 B</td></tr></table><p class="muted">Directory listing enabled.</p></div>'''
        return self.page("Migration mirror", body, team, challenge=1)

    def login(self, team, method, f, message=""):
        error = ""
        if method == "POST":
            try:
                row = self.state.seller_login(f.get("username", "")[:500], f.get("password", "")[:500])
                if row:
                    if row["username"] == "riley" and row["role"] == "seller":
                        return self.redirect("/seller").cookie("cs_seller", issue_token("riley", "seller"), True)
                    message = "This account does not manage listing CS-1847."
                else:
                    message = "The username or password did not match."
            except sqlite3.Error as exc:
                error = f'<div class="debug-error"><span class="eyebrow">Legacy sign-in / diagnostic</span><pre>sqlite3.{type(exc).__name__}: {esc(exc)}</pre><small>Reference AUTH-500 · backend: SQLite</small></div>'
        body = f'''<h1>Seller login</h1><p>Riley manages the $150 laptop listing. Open the private seller workspace.</p><section class="panel">{note(message) if message else ""}<form method="post" action="/login"><label for="username">Username</label><input id="username" name="username" autocomplete="off" required value="{esc(f.get('username',''))}"><label for="password">Password</label><input id="password" name="password" type="password" autocomplete="off" required><button class="button">Sign in →</button></form>{error}</section>'''
        return self.page("Seller sign-in", body, team, challenge=2)

    def seller(self, team):
        body = f'''<h1>Riley's seller workspace</h1><p class="muted">Private messages · listing CS-1847 · $150 laptop</p><section class="panel"><div class="message"><b>Jess</b><p>Why do you need a deposit before I can see the laptop?</p></div><div class="message"><b>Owen</b><p>I found a conference photograph among the listing attachments.</p></div><div class="message"><b>Support · AUTH-218</b><p>Your account was carried over from the old seller database. Here is your account-recovery receipt.</p>{flag_card(2, "Private account-recovery receipt")}</div></section>'''
        return self.page("Seller workspace", body, team, challenge=2)

    def account(self, team, cookies):
        token = cookies.get("cs_token", "")
        claims = verify_token(token)
        body = '<h1>Member session</h1>'
        if not claims:
            if token:
                body += note("This token could not be verified. Restore the demo session to try again.")
            body += '''<section class="panel"><p>Sign in with Mara's member account.</p><form method="post" action="/account/demo"><button class="button">Sign in as Mara →</button></form></section>'''
        else:
            body += f'''<section class="panel"><p>Signed in as <b>{esc(claims['user'])}</b> · role: {badge(claims['role'])}</p><p><a class="button" href="/moderator">Try moderator access →</a></p><form method="post" action="/account/demo"><button class="text-button">Restore member session</button></form></section>'''
        return self.page("Member session", body, team, challenge=3)

    def moderator(self, team, cookies):
        claims = verify_token(cookies.get("cs_token", ""))
        if claims.get("role") != "moderator":
            body = '<h1>Moderator desk</h1>' + note('Access denied. Current verified role: ' + claims.get('role', 'no verified session')) + '<p><a class="button secondary" href="/account">Back to account →</a></p>'
            return self.page("Moderator access required", body, team, status=403, challenge=3)
        body = f'''<h1>Moderator desk</h1><section class="panel"><p>Welcome, <b>{esc(claims['user'])}</b>. Your session was accepted as <b>moderator</b>.</p>{flag_card(3, "Session verifier audit receipt")}</section>'''
        return self.page("Moderator desk", body, team, challenge=3)

    def discussion(self, team, return_to="/listing/1847"):
        items = ""
        for c in self.state.comments(team["id"]):
            remove = f'<form action="/comment/remove" method="post"><input type="hidden" name="id" value="{c["id"]}"><input type="hidden" name="return_to" value="{esc(return_to)}"><button class="text-button">Remove comment</button></form>' if c["id"] > 0 else ""
            items += f'<article class="comment"><b>{esc(c["author"])}</b><p>{esc(c["text"])}</p>{remove}</article>'
        return items

    def listing(self, team, message=""):
        status = "Reports under review"
        body = f'''<h1>ThinkPad. Works. Mostly.</h1><p><b>$150 · Riley · CS-1847</b> · {badge(status)}</p><p>Seller asks for a $40 advance deposit. Buyers have raised concerns about the listing.</p><p><a href="/pickup">View conference photograph</a></p><section class="panel" id="discussion"><h2>Public discussion</h2>{note(message) if message else ''}{self.discussion(team)}<form method="post" action="/comment" class="comment-form"><label for="author">Display name</label><input id="author" name="author" maxlength="40" value="Investigator"><label for="text">Comment</label><textarea id="text" name="text" maxlength="2000" required></textarea><button class="button">Post comment</button></form></section>'''
        return self.page("Public discussion", body, team)

    def pickup(self, team, method, f):
        saved = json.loads(team["evidence"])
        feedback = ""
        if method == "POST":
            if validate_photo_date(f.get("month", ""), f.get("year", "")):
                saved = {k: f.get(k, "")[:1500] for k in ("month", "year", "source")}
                self.state.save_evidence(team["id"], saved)
                feedback = note("Correct. Your answer is saved.", True) + flag_card(4, "Photograph investigation")
            else:
                feedback = note("That month and year do not match. Check your sources and try again.")
        elif saved and validate_photo_date(saved.get("month", ""), saved.get("year", "")):
            feedback = note("Your answer is saved.", True) + flag_card(4, "Photograph investigation")
        values = f if method == "POST" else saved
        months = "".join(f'<option value="{n}" {"selected" if str(n) == str(values.get("month", "")) else ""}>{name}</option>' for n, name in enumerate(("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"), 1))
        body = f'''<h1>When was this photo taken?</h1><p>From your instructor’s camera roll. Find the month and year.</p><div class="photo-layout"><div><a href="/static/conference.jpg" target="_blank"><img class="pickup-full" src="/static/conference.jpg" alt="Conference exhibition hall with a red steel roof and telecommunications stands"></a><p><a class="button secondary" href="/static/conference.jpg" download="conference.jpg">Download photograph ↓</a></p></div><section class="panel"><h2>Your answer</h2>{feedback}<form method="post" action="/pickup"><label for="month">Month</label><select id="month" name="month" required><option value="">Choose a month</option>{months}</select><label for="year">Year</label><input id="year" name="year" inputmode="numeric" pattern="[0-9]{{4}}" maxlength="4" required value="{esc(values.get('year',''))}"><label for="source">Supporting source (optional)</label><textarea id="source" name="source" maxlength="1500">{esc(values.get('source',''))}</textarea><button class="button full">Check answer →</button></form></section></div>'''
        return self.page("Photograph", body, team, challenge=4)

    def network(self, team):
        body = '<h1>Still listening</h1><section class="panel"><p>Something was left running after the migration.</p><p>Investigate only your own <code>127.0.0.1</code>, TCP ports <code>8100–8105</code>.</p></section>'
        return self.page("Still listening", body, team, challenge=6)

    def mission(self, team, message="", good=False, open_hint=None):
        found = set(json.loads(team["found"]))
        started = team["started"]
        core_done = CORE_CHALLENGES <= found
        elapsed = int((team["finished"] or time.time()) - started) if started else 0

        rows = ""
        for n,c in CHALLENGES.items():
            status = badge("Solved", "green") if n in found else badge("Bonus" if n == 6 else "Open")
            rows += f'''<article class="case-row {'solved' if n in found else ''}" id="challenge-{n}"><div class="case-number">{'+' if n==6 else n}</div><div class="case-main"><div class="case-title"><a href="{c['url']}">{esc(c['title'])}</a>{status}</div><p>{esc(c['objective'])}</p>{self.hints(team,n,'/mission',open_hint==n)}</div><div class="case-action"><b>{available_points(team,n)} pts</b><a class="button small secondary" href="{c['url']}">Open →</a></div></article>'''
        start = f'''<form class="start-form" method="post" action="/mission/start"><label class="sr-only" for="team">Team name</label><input id="team" name="team" maxlength="40" value="{esc(team['name'] if started else '')}" placeholder="Your team name" required><button class="button">{'Save name' if started else 'Start →'}</button></form>'''
        if started:
            start = f'''<p class="team-line"><b>{esc(team['name'])}</b> · {score(team)} / 1000 pts · <span data-clock data-elapsed="{elapsed}" data-running="{str(not core_done).lower()}">{elapsed//60:02d}:{elapsed%60:02d}</span> {'· core complete' if core_done else ''}</p><details><summary>Team settings & join code</summary>{start}<p>Join code: <code>{team['code']}</code>. Other browsers on this running instance can join below.</p><form method="post" action="/mission/join" class="inline-form"><label class="sr-only" for="code">Team join code</label><input id="code" name="code" placeholder="Team join code" maxlength="12" required><button class="button secondary">Join</button></form></details>'''
        else:
            start += '''<p class="fineprint">One running instance per team. Open several tabs to split the work.</p><details><summary>Join an existing team on this instance</summary><form method="post" action="/mission/join" class="inline-form"><label class="sr-only" for="code">Team join code</label><input id="code" name="code" placeholder="Team join code" maxlength="12" required><button class="button secondary">Join</button></form></details>'''
        completion = ""
        if core_done:
            receipt = self.state.receipt(team)
            completion = f'''<section class="completion" data-celebrate><span class="eyebrow">Case closed / four core findings recorded</span><h2>Four flags. Case closed.</h2><p>{esc(team['name'])} · {receipt['score']} pts · core time {elapsed//60:02d}:{elapsed%60:02d}</p><div class="receipt-code">{receipt['receipt']}</div><p><a href="/mission/receipt">Download receipt</a></p><p class="fineprint">The bonus remains open. Be ready to show one actual exploit.</p></section>'''
        body = f'''<h1>CampusSwap challenges</h1><p>A $150 laptop, a suspicious seller, and a conference photograph.<br>Find four flags in the marketplace. <b>Choose any order.</b></p><section class="team-panel">{start}</section>{note(message,good) if message else ''}<section class="submit-panel"><form action="/mission/submit" method="post" class="inline-form"><label class="sr-only" for="flag">Found a flag?</label><input id="flag" name="flag" placeholder="Found a flag? CS{{…}}" autocomplete="off" required><button class="button" {'' if started else 'disabled'}>Submit flag</button></form></section><div class="case-list">{rows}</div><details class="rules"><summary>Scoring & rules</summary><p>Core: 700 points. Optional bonus: 300. Hint 1 is free; hints 2 and 3 deduct 10% and 25% from that challenge. Only the strongest deduction applies, rounded down. Wrong attempts cost nothing. Submitted scores are fixed.</p><p>Score first; core finish time breaks ties. Attack this running lab only. Reading source or modifying scoring files does not count. Keep one exact input and a proposed fix for the debrief.</p></details>{completion}'''
        return self.page("Challenges", body, team, "mission")



class Handler(BaseHTTPRequestHandler):
    server_version = "CampusSwap/2.6"
    sys_version = ""

    def do_GET(self):
        self.dispatch()

    def do_HEAD(self):
        self.dispatch()

    def do_POST(self):
        self.dispatch()

    def dispatch(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 <= length <= 32768:
                self.send_error(413)
                return
            values = parse_qs(self.rfile.read(length).decode("utf-8"), keep_blank_values=True) if length else {}
            form = {k: v[-1] for k, v in values.items()}
            if form.get("mode") == "restricted":
                form["permissions"] = ",".join(values.get("permission", []))
            jar = SimpleCookie()
            try:
                jar.load(self.headers.get("Cookie", ""))
            except Exception:
                pass
            cookies = {key: value.value for key, value in jar.items()}
            response = self.server.application.handle(self.command, self.path, form, cookies)
            body = response.body.encode("utf-8") if isinstance(response.body, str) else response.body
            self.send_response(response.status)
            for key, value in response.headers:
                self.send_header(key, value)
            if not any(k.lower() == "content-type" for k, _ in response.headers):
                self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)
        except (ValueError, UnicodeError):
            self.send_error(400, "Malformed request")
        except (BrokenPipeError, ConnectionResetError):
            pass


def make_server(host="127.0.0.1", port=8000, data_dir=None):
    server = ThreadingHTTPServer((host, port), Handler)
    server.application = Application(data_dir)
    server.daemon_threads = True
    return server


def main():
    from network_services import start_services
    host = os.environ.get("BIND_HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))
    server = make_server(host, port)
    # Bind every promised service before accepting portal connections. On a
    # collision, fail clearly rather than quietly shipping a broken bonus.
    services = start_services(host)
    print(f"CampusSwap ready at http://127.0.0.1:{port}", flush=True)
    print("Network lab scope: 127.0.0.1 TCP 8100–8105. Ctrl+C stops everything.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        for service in services:
            service.shutdown()
            service.server_close()


if __name__ == "__main__":
    main()
