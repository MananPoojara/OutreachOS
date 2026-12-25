"""Read public company websites and keep short plain-text evidence."""
import http.client
import ipaddress
import re
import socket
import ssl
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from urllib.parse import unquote, urljoin, urlsplit

from . import core

MAX_BYTES = 1_500_000
AGENT = "Mozilla/5.0 (compatible; company-site-check/1.0)"


PHONE = re.compile(r"(?<![\d.])(?:\+|\(?0\d|\(?[2-9]\d\d\)?[ .-])[\d ().-]{6,16}\d(?!\d)")


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text, self.links, self.skip = [], [], 0
        self.mobile = self.form = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("script", "style", "svg", "noscript"):
            self.skip += 1
        self.mobile |= tag == "meta" and (attrs.get("name") or "").lower() == "viewport"
        self.form |= tag in ("form", "iframe")  # booking tools often sit in an iframe
        if tag == "a" and attrs.get("href"):
            self.links.append(attrs["href"])
        if tag == "meta" and (attrs.get("name") or "").lower() == "description":
            self.text.append(attrs.get("content") or "")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "svg", "noscript") and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip and data.strip():
            self.text.append(core.squash(data))


def public_address(host, port):
    """Scraped links are untrusted: never let one reach this computer or the home network."""
    addresses = {info[4][0] for info in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)}
    if not addresses or any(not ipaddress.ip_address(a).is_global for a in addresses):
        raise OSError("not a public address")
    return sorted(addresses, key=lambda a: ":" in a)[0]


def host_header(parts):
    default = {"http": 80, "https": 443}[parts.scheme]
    return parts.hostname if parts.port in (None, default) else f"{parts.hostname}:{parts.port}"


def fetch(url, redirects=4):
    for _ in range(redirects + 1):
        parts = urlsplit(url)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            raise OSError("unsupported link")
        port = parts.port or (443 if parts.scheme == "https" else 80)
        # Connect to the address that was checked, so DNS cannot change in between.
        sock = socket.create_connection((public_address(parts.hostname, port), port), timeout=10)
        conn = http.client.HTTPConnection(parts.hostname, port, timeout=10)
        try:
            if parts.scheme == "https":
                sock = ssl.create_default_context().wrap_socket(sock, server_hostname=parts.hostname)
            conn.sock = sock
            path = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
            # Without this, http.client sends "host:443" and many sites redirect forever.
            conn.request("GET", path, headers={"Host": host_header(parts), "User-Agent": AGENT, "Accept": "text/html"})
            res = conn.getresponse()
            if res.status in (301, 302, 303, 307, 308) and res.getheader("Location"):
                url = urljoin(url, res.getheader("Location"))
                continue
            if res.status != 200:
                raise OSError(f"HTTP {res.status}")
            if "html" not in (res.getheader("Content-Type") or "").lower():
                raise OSError("not a web page")
            charset = res.headers.get_content_charset() or "utf-8"
            body = res.read(MAX_BYTES)
            try:
                return url, body.decode(charset, "replace")
            except LookupError:
                return url, body.decode("utf-8", "replace")
        finally:
            sock.close()
    raise OSError("too many redirects")


def problems(final, pages):
    """Things a script can prove. The person still looks before saying anything about them."""
    out = []
    if not pages[0].mobile:
        out.append("The home page is not set up for phones.")
    if not any(p.form for p in pages):
        out.append("We did not see a form on the pages we read.")
    if final.startswith("http:"):
        out.append("The website has no secure connection (https).")
    return out or ["The quick check found no problem."]


def read_site(website, check=False):
    """Return (status, evidence, possible phone numbers). Email addresses are left alone on purpose."""
    try:
        final, html = fetch(website)
        home = Page()
        home.feed(html)
        parts = [f"[Home {final}]\n" + "\n".join(home.text)[:2500]]
        host, seen, read = urlsplit(final).hostname, set(), [home]
        for word in ("about", "team", "service", "contact"):
            for href in home.links:
                link = urljoin(final, href).split("#")[0]
                if word in urlsplit(link).path.lower() and urlsplit(link).hostname == host \
                        and link not in seen and link != final:
                    seen.add(link)
                    try:
                        page = Page()
                        page.feed(fetch(link)[1])
                        read.append(page)
                        if word != "contact":
                            parts.append(f"[{word.title()} {link}]\n" + "\n".join(page.text)[:2000])
                    except (OSError, http.client.HTTPException, ValueError):
                        pass
                    break
        phones = [unquote(h[4:]) for p in read for h in p.links if h.lower().startswith("tel:")]
        phones += [m for p in read for t in p.text for m in PHONE.findall(t)]
        if check:
            parts.insert(0, "[Site check]\n" + "\n".join(problems(final, read)))
        return "ok", "\n\n".join(parts), phones
    except (OSError, http.client.HTTPException, ValueError) as err:
        return f"failed: {err}"[:200], "", []


def check_sites(limit=50, retry=True):
    with core.connect() as db:
        rows = [tuple(r) for r in db.execute(
            "SELECT id, website, evidence, country, niche FROM leads WHERE stage = 'new' AND site_status != 'ok' AND (? OR site_status = '')"
            " AND website != '' ORDER BY site_status != '', id LIMIT ?", (retry, limit))]
    ok = 0
    with ThreadPoolExecutor(12) as pool:
        for (lead_id, _, old, country, _), (status, text, phones) in zip(rows, pool.map(lambda r: read_site(r[1], r[4] == "trades"), rows)):
            with core.connect() as db:
                db.execute("UPDATE leads SET site_status = ?, evidence = ? WHERE id = ?",
                           (status, f"{old}\n\n{text}".strip(), lead_id))
                phone = next(filter(None, (core.phone_of(p, country) for p in phones)), "")
                db.execute("UPDATE leads SET phone = ? WHERE id = ? AND phone = ''"
                           " AND NOT EXISTS (SELECT 1 FROM leads WHERE phone = ?)", (phone, lead_id, phone))
            ok += status == "ok"
    return {"checked": len(rows), "ok": ok, "failed": len(rows) - ok}
