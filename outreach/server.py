"""Dashboard server. It listens on this computer only."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import auto, core, licences

STATIC = Path(__file__).parent / "static"


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, body, kind="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src data:; style-src 'unsafe-inline';"
                         " script-src 'unsafe-inline'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(data)

    def local(self):
        # Other websites open in the browser must not be able to read or change leads.
        port = self.server.server_address[1]
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        origin = self.headers.get("Origin")
        return self.headers.get("Host") in hosts and (not origin or origin in {f"http://{h}" for h in hosts})

    def do_GET(self):
        if not self.local():
            return self.reply(403, {"error": "Open this on the computer that runs it"})
        path = self.path.split("?")[0]
        if path == "/":
            return self.reply(200, (STATIC / "index.html").read_bytes(), "text/html")
        if path == "/font.woff2":
            return self.reply(200, (STATIC / "font.woff2").read_bytes(), "font/woff2")
        if path != "/api/state":
            return self.reply(404, {"error": "Not found"})
        with core.connect() as db:
            state = {"leads": core.board(db), "stats": core.stats(db), "auto": auto.state(db),
                     "niches": {k: {f: n[f] for f in ("label", "check", "answers")}
                                for k, n in core.CONFIG["niches"].items()},
                     "counties": list(licences.COUNTIES), "call_hours": core.CONFIG["call_hours"],
                     "me": {k: core.get_setting(db, f"me_{k}") for k in ("name", "address")}}
        self.reply(200, state)

    def do_POST(self):
        if not self.local() or self.headers.get("Content-Type") != "application/json":
            return self.reply(403, {"error": "Not allowed"})
        try:
            size = int(self.headers.get("Content-Length") or 0)
            if size > 100_000:
                raise core.RuleError("Too much data")
            d = json.loads(self.rfile.read(size))
            with core.connect() as db:
                if self.path == "/api/act":
                    core.act(db, d["id"], d["kind"], str(d.get("note") or ""), str(d.get("when") or ""),
                             str(d.get("email") or ""))
                elif self.path == "/api/edit":
                    core.update(db, d["id"], d["fields"])
                elif self.path == "/api/me":
                    core.set_setting(db, "me_name", core.squash(d["name"])[:80])
                    core.set_setting(db, "me_address", core.squash(d["address"])[:200])
                elif self.path == "/api/undo":
                    core.undo(db, d["id"])
                elif self.path == "/api/auto":
                    auto.set_on(db, d["on"] is True)
                elif self.path == "/api/place":
                    auto.add_place(db, str(d["place"]), str(d.get("type") or "agency"))
                elif self.path == "/api/add":
                    fields = {k: str(d.get(k) or "") for k in
                              ("company", "website", "country", "city", "tz", "phone", "contact_name", "niche")}
                    if fields["phone"] and not core.phone_of(fields["phone"], fields["country"]):
                        raise core.RuleError("That phone number does not look right. Start with + and the country code.")
                    if not core.add_lead(db, source="added by hand", **fields):
                        raise core.RuleError("This company is already in your list")
                else:
                    return self.reply(404, {"error": "Not found"})
            auto.wake.set()
            self.reply(200, {"ok": True})
        except core.RuleError as err:
            self.reply(400, {"error": str(err)})
        except (KeyError, TypeError, ValueError, AttributeError):
            self.reply(400, {"error": "The request was not understood"})

    def log_message(self, *args):
        pass


def serve(port):
    httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    auto.start()
    print(f"Dashboard: http://127.0.0.1:{port}  (Ctrl+C to stop)", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
