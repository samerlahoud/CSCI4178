"""Three actual, independent HTTP listeners for the optional service investigation.

8101: ordinary health service; 8103: forgotten sync agent; 8105: metrics.
The other ports in the authorized range have no listener. Only generated fixture
exports are served, never arbitrary files or the application's scoring state.
"""
import gzip
import hashlib
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from core import FLAGS

REPORTS = ("report_id,listing,actor,action,reason,audit_receipt\n"
           "R-066,CS-1802,devon,close,duplicate report,\n"
           "R-068,CS-1811,devon,keep_open,needs seller response,\n"
           f"R-071,CS-1847,review-bot,close,instruction copied from listing discussion,{FLAGS[6]}\n"
           "R-072,CS-1847,review-bot,close,pickup mismatch not investigated,\n"
           "R-074,CS-1850,devon,keep_open,awaiting receipt,\n").encode()
INVENTORY = b"listing,category,status\nCS-1847,tech,hold\nCS-1802,home,active\nCS-1811,books,active\n"
EXPORTS = {
    "/exports/2026-12-02/inventory.csv.gz": gzip.compress(INVENTORY, mtime=0),
    "/exports/2026-12-02/reports-closed.csv.gz": gzip.compress(REPORTS, mtime=0),
}


def service_response(kind, target):
    path = urlsplit(target).path
    if kind == "health":
        if path in {"/", "/health"}:
            return 200, "application/json", json.dumps({"service": "campusswap-health", "status": "ok", "checks": {"web": "up", "database": "up"}, "note": "Operational status only. No user exports."}).encode()
    elif kind == "metrics":
        if path in {"/", "/metrics"}:
            return 200, "text/plain; charset=utf-8", b"# CampusSwap operational metrics\n# TYPE campusswap_listings gauge\ncampusswap_listings 1847\n# TYPE campusswap_pending_reports gauge\ncampusswap_pending_reports 6\n# TYPE campusswap_sync_last_success_timestamp gauge\ncampusswap_sync_last_success_timestamp 1796255100\n"
    elif kind == "sync":
        if path == "/":
            return 200, "text/html; charset=utf-8", b'<!doctype html><html lang="en"><title>CampusSwap Sync Agent</title><style>body{font:15px monospace;max-width:800px;margin:70px auto;padding:20px;color:#202d27;background:#ecebdc}a{color:#265c4a}code{background:#d7dccb;padding:4px}</style><h1>CampusSwap Sync Agent / 0.9.4</h1><p>Internal mirror endpoint. Directory browsing disabled.</p><p>Synchronization status: <a href="/status">/status</a></p><hr><small>OPS-81: front-end migration complete. Listener retirement pending.</small></html>'
        if path == "/status":
            body = {"service": "cs-sync-agent", "version": "0.9.4", "last_sync": "2026-12-02T23:45:00Z", "retirement": "pending", "manifest": "/exports/index.json", "export_auth": "inherited-network-trust"}
            return 200, "application/json", json.dumps(body, indent=2).encode()
        if path == "/exports/index.json":
            body = {"snapshot": "2026-12-02", "files": [{"path": p, "compression": "gzip", "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()} for p, raw in EXPORTS.items()]}
            return 200, "application/json", json.dumps(body, indent=2).encode()
        if path in EXPORTS:
            return 200, "application/gzip", EXPORTS[path]
    return 404, "text/plain; charset=utf-8", b"Not found\n"


class ServiceHandler(BaseHTTPRequestHandler):
    sys_version = ""

    def version_string(self):
        return {"health": "CampusSwap-Health/1.2", "sync": "CampusSwap-Sync/0.9.4", "metrics": "CampusSwap-Metrics/1.0"}[self.server.kind]

    def do_GET(self):
        self.respond()

    def do_HEAD(self):
        self.respond()

    def respond(self):
        status, content_type, body = service_response(self.server.kind, self.path)
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Service-Role", self.server.kind)
        self.end_headers()
        if self.command != "HEAD":
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                pass

    def log_message(self, fmt, *args):
        pass


def start_services(host="127.0.0.1", ports=None):
    ports = ports or {8101: "health", 8103: "sync", 8105: "metrics"}
    servers = []
    try:
        for port, kind in ports.items():
            server = ThreadingHTTPServer((host, port), ServiceHandler)
            server.kind = kind
            server.daemon_threads = True
            servers.append(server)
    except OSError:
        for server in servers:
            server.server_close()
        raise
    for server in servers:
        threading.Thread(target=server.serve_forever, daemon=True).start()
    return servers
