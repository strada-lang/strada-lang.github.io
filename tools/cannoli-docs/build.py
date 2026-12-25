#!/usr/bin/env python3
"""Assemble the Cannoli section of the Strada site (docs/cannoli/) from
page fragments.

    pip install markdown
    python3 tools/cannoli-docs/build.py .            # from the site's root

Fragments are in pages/NAME.html (the order is PAGES below). A fragment is
HTML; <pre lang="strada|ini|sh|text">...</pre> holds raw code, which is
escaped and highlighted here. <!--md "START HEADING" "END HEADING"-->
includes that part of Cannoli's docs/configuration.md (the settings,
directive and variable tables), so the site follows the repository: set
CANNOLI_DOC to its path, or keep a cannoli checkout next to this one.
Edit the fragments, not the generated docs/cannoli/*.html.
"""
import html, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PAGES = [
    ("index", "Overview"),
    ("getting-started", "Getting Started"),
    ("applications", "Writing Applications"),
    ("request-response", "The Request Object"),
    ("libraries", "Handler Libraries"),
    ("realtime", "Streaming & WebSockets"),
    ("configuration", "Configuration File"),
    ("routing", "Virtual Hosts & Locations"),
    ("static", "Static Files"),
    ("proxy", "Proxying & Load Balancing"),
    ("caching", "Caching"),
    ("fastcgi-cgi", "FastCGI & CGI"),
    ("security", "Authentication & Access"),
    ("protocols", "TLS, HTTP/2 & HTTP/3"),
    ("deployment", "Deployment & Operations"),
    ("reference", "Reference"),
]
GROUPS = [
    ("Cannoli", ["index", "getting-started"]),
    ("Applications", ["applications", "request-response", "libraries", "realtime"]),
    ("The Server", ["configuration", "routing", "static", "proxy", "caching", "fastcgi-cgi"]),
    ("Security & Protocols", ["security", "protocols"]),
    ("Operations", ["deployment", "reference"]),
]
TITLE = dict(PAGES)

KW = r"\b(func|fn|my|return|if|elsif|else|while|foreach|for|last|next|use|package|try|catch|die|undef|defined|exists|delete|push|keys|scalar|ref|length|index|substr|split|join)\b"
TYPES = {"int", "str", "num", "scalar", "array", "hash", "void"}

def hl_strada(code):
    out = []
    i = 0
    tok = re.compile(r'(#[^\n]*)|("(?:\\.|[^"\\])*")|([$@%][A-Za-z_][A-Za-z0-9_]*)|((?:[A-Za-z_][A-Za-z0-9_]*::)*[A-Za-z_][A-Za-z0-9_]*)(?=\s*\()|(\b\d+(?:\.\d+)?\b)|([A-Za-z_][A-Za-z0-9_]*)')
    pos = 0
    for m in tok.finditer(code):
        out.append(html.escape(code[pos:m.start()]))
        t = m.group(0)
        e = html.escape(t)
        if m.group(1): out.append('<span class="comment">%s</span>' % e)
        elif m.group(2): out.append('<span class="string">%s</span>' % e)
        elif m.group(3): out.append('<span class="sigil">%s</span>' % e)
        elif m.group(4):
            if t in ("if", "elsif", "while", "foreach", "for", "return", "my", "defined", "exists", "keys", "push", "length", "index", "substr", "split", "join", "die", "scalar", "ref", "delete"):
                out.append('<span class="keyword">%s</span>' % e)
            elif t == "func" or t == "fn":
                out.append('<span class="keyword">%s</span>' % e)
            else:
                out.append('<span class="func">%s</span>' % e)
        elif m.group(5): out.append('<span class="number">%s</span>' % e)
        elif m.group(6):
            if t in TYPES: out.append('<span class="type">%s</span>' % e)
            elif re.fullmatch(KW, t): out.append('<span class="keyword">%s</span>' % e)
            else: out.append(e)
        pos = m.end()
    out.append(html.escape(code[pos:]))
    return "".join(out)

def hl_ini(code):
    lines = []
    for line in code.split("\n"):
        m = re.match(r'^(\s*)(\[[^\]]*(?:\][^\]]*)*\])(\s*)(#.*)?$', line)
        if m:
            lines.append(html.escape(m.group(1)) + '<span class="keyword">%s</span>' % html.escape(m.group(2)) + html.escape(m.group(3)) + ('<span class="comment">%s</span>' % html.escape(m.group(4)) if m.group(4) else ""))
            continue
        if re.match(r'^\s*#', line):
            lines.append('<span class="comment">%s</span>' % html.escape(line)); continue
        m = re.match(r'^(\s*)([^=#\s][^=]*?)(\s*=\s*)(.*?)((?:\s+#.*)?)$', line)
        if m:
            val = html.escape(m.group(4))
            val = re.sub(r'(\$[A-Za-z_][A-Za-z0-9_]*)', r'<span class="sigil">\1</span>', val)
            lines.append(html.escape(m.group(1)) + '<span class="func">%s</span>' % html.escape(m.group(2)) + html.escape(m.group(3)) + val + ('<span class="comment">%s</span>' % html.escape(m.group(5)) if m.group(5) else ""))
            continue
        m = re.match(r'^(\s*)(.*?)((?:\s+#.*)?)$', line)
        lines.append(html.escape(m.group(1) + m.group(2)) + ('<span class="comment">%s</span>' % html.escape(m.group(3)) if m.group(3) else ""))
    return "\n".join(lines)

def hl_sh(code):
    lines = []
    for line in code.split("\n"):
        m = re.match(r'^(.*?)((?:^|\s)#.*)?$', line)
        body, com = m.group(1), m.group(2) or ""
        if line.lstrip().startswith("#"):
            lines.append('<span class="comment">%s</span>' % html.escape(line)); continue
        lines.append(html.escape(body) + ('<span class="comment">%s</span>' % html.escape(com) if com else ""))
    return "\n".join(lines)

def code_block(m):
    lang, code = m.group(1), m.group(2)
    code = code.strip("\n")
    code = html.unescape(code) if "&lt;" in code or "&gt;" in code or "&amp;" in code else code
    f = {"strada": hl_strada, "ini": hl_ini, "sh": hl_sh}.get(lang, html.escape)
    return '<pre><code>%s</code></pre>' % f(code)

def sidebar(active):
    s = ['        <aside class="sidebar">']
    for g, names in GROUPS:
        s.append('            <h3>%s</h3>' % g)
        s.append('            <ul>')
        for n in names:
            cls = ' class="active"' if n == active else ''
            s.append('                <li><a href="%s.html"%s>%s</a></li>' % (n, cls, TITLE[n]))
        s.append('            </ul>')
    s.append('            <h3>Strada</h3>')
    s.append('            <ul>')
    s.append('                <li><a href="../index.html">Documentation</a></li>')
    s.append('                <li><a href="../gelato.html">Gelato Web Framework</a></li>')
    s.append('                <li><a href="../forma.html">Forma Templates</a></li>')
    s.append('                <li><a href="../dbi.html">DBI Database Interface</a></li>')
    s.append('                <li><a href="https://github.com/strada-lang/cannoli">Cannoli on GitHub</a></li>')
    s.append('            </ul>')
    s.append('        </aside>')
    return "\n".join(s)

MD_SOURCE = os.environ.get("CANNOLI_DOC", os.path.join(HERE, "..", "..", "..", "cannoli", "docs", "configuration.md"))
SECTION_LINKS = [
    (r"§2\.1", "routing.html#vhost-selection"), (r"§2\.2", "routing.html#location-search"), (r"§2\.3", "routing.html#nested"),
    (r"§2\.4", "routing.html#inside"), (r"§2\.1–2\.3", "routing.html"), (r"§4\.1", "routing.html#vhosts"),
    (r"§4\.2\.1", "fastcgi-cgi.html#cgi-scripts"), (r"§4\.2\.2", "security.html#client-certs"), (r"§4\.2\.3", "security.html#auth-request"),
    (r"§4\.2", "reference.html#directives"), (r"§5", "reference.html#variables"), (r"§6", "configuration.html#reloading"),
]

def md_section(m):
    """<!--md "START HEADING" "END HEADING"-->: that part of configuration.md."""
    import markdown
    start, end = m.group(1), m.group(2)
    lines = open(MD_SOURCE).read().split("\n")
    i = lines.index(start) + 1
    j = lines.index(end, i) if end else len(lines)
    text = "\n".join(lines[i:j]).strip()
    text = re.sub(r"^---\s*$", "", text, flags=re.M)
    h = markdown.markdown(text, extensions=["tables", "fenced_code"])
    h = h.replace("\\|", "|")          # escaped pipes in table cells
    h = h.replace("Reverse proxy (below)", 'Reverse proxy (<a href="proxy.html">targets and behaviour</a>)')
    h = re.sub(r'<pre><code class="language-(\w+)">(.*?)</code></pre>', lambda x: '<pre lang="%s">%s</pre>' % (x.group(1), x.group(2)), h, flags=re.S)
    h = re.sub(r'<pre><code>(.*?)</code></pre>', lambda x: '<pre lang="text">%s</pre>' % x.group(1), h, flags=re.S)
    # headings one level down inside a page
    h = re.sub(r"<h([1-5])>", lambda x: "<h%d>" % (int(x.group(1)) + 1), h)
    h = re.sub(r"</h([1-5])>", lambda x: "</h%d>" % (int(x.group(1)) + 1), h)
    parts = re.split(r'(<pre lang="\w+">.*?</pre>)', h, flags=re.S)
    for k, part in enumerate(parts):
        if part.startswith("<pre"):
            parts[k] = re.sub(r"\s*\(§[0-9.–]+\)", "", part)      # no section numbers in code
            continue
        for pat, url in sorted(SECTION_LINKS, key=lambda t: -len(t[0])):
            part = re.sub(r"\(" + pat + r"\)", '(<a href="%s">more</a>)' % url, part)
            part = re.sub(pat + r"(?![.0-9])", '<a href="%s">%s</a>' % (url, "the details"), part)
        parts[k] = part
    h = "".join(parts)
    ids = {"2.1": "vhost-selection", "2.2": "location-search", "2.3": "nested", "2.4": "inside", "4.1": "vhosts",
           "4.2": "directives", "4.2.1": "cgi-scripts", "4.2.2": "client-certs", "4.2.3": "auth-request", "4.3": "upstreams",
           "4.4": "cache-zones", "4.5": "limit-zones", "4.6": "maps", "4.7": "streams"}
    def heading(x):
        lvl, num, rest = x.group(1), x.group(2), x.group(3)
        hid = ids.get(num, "")
        return '<h%s%s>%s</h%s>' % (lvl, (' id="%s"' % hid) if hid else "", rest, lvl)
    h = re.sub(r"<h([2-6])>((?:\d+\.)*\d+)\.? (.*?)</h\1>", heading, h)
    return h

def page(name, title, body, prev, nxt):
    body = re.sub(r'<!--md "([^"]*)" "([^"]*)"-->', md_section, body)
    body = re.sub(r'<pre lang="(\w+)">(.*?)</pre>', code_block, body, flags=re.S)
    def add_id(m):
        tag, attrs, inner = m.group(1), m.group(2), m.group(3)
        if "id=" in attrs: return m.group(0)
        slug = re.sub(r"<[^>]+>", "", inner).lower()
        slug = re.sub(r"&[a-z]+;", "", slug)
        slug = re.sub(r"[^a-z0-9]+", "-", slug).strip("-")
        return '<%s id="%s"%s>%s</%s>' % (tag, slug, attrs, inner, tag)
    body = re.sub(r"<(h[23])((?:\s[^>]*)?)>(.*?)</\1>", add_id, body, flags=re.S)
    nav = ['            <div class="page-nav">']
    if prev:
        nav.append('                <a href="%s.html">\n                    <span class="label">&larr; Previous</span>\n                    <span class="title">%s</span>\n                </a>' % (prev, TITLE[prev]))
    else:
        nav.append('                <a href="../index.html">\n                    <span class="label">&larr; Back to</span>\n                    <span class="title">Strada Documentation</span>\n                </a>')
    if nxt:
        nav.append('                <a href="%s.html" class="next">\n                    <span class="label">Next &rarr;</span>\n                    <span class="title">%s</span>\n                </a>' % (nxt, TITLE[nxt]))
    nav.append('            </div>')
    crumb = '<a href="../../index.html">Home</a> / <a href="../index.html">Docs</a> / ' + ('Cannoli' if name == "index" else '<a href="index.html">Cannoli</a> / ' + html.escape(title))
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{html.escape(title)} - Cannoli - Strada Documentation</title>
    <link rel="stylesheet" href="../style.css">
    <style>
        .content table {{ width: 100%; border-collapse: collapse; margin: 1rem 0 1.5rem; font-size: 0.92rem; }}
        .content th, .content td {{ text-align: left; vertical-align: top; padding: 0.45rem 0.6rem; border-bottom: 1px solid var(--border, #2a2f3a); }}
        .content td code, .content th code {{ white-space: normal; overflow-wrap: anywhere; }}
        .content td:first-child {{ width: 38%; }}
        .flow {{ font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 0.85rem; line-height: 1.45; }}
    </style>
</head>
<body>
    <nav>
        <a href="../../index.html" class="logo">Strada<span>Lang</span></a>
        <ul>
            <li><a href="../quickstart.html">QuickStart</a></li>
            <li><a href="../index.html">Docs</a></li>
            <li><a href="index.html">Cannoli</a></li>
            <li><a href="https://github.com/strada-lang/cannoli">GitHub</a></li>
        </ul>
    </nav>

    <div class="container">
{sidebar(name)}

        <main class="content">
            <div class="breadcrumb">
                {crumb}
            </div>

{body.strip()}

{chr(10).join(nav)}
        </main>
    </div>

    <footer>
        <p><a href="../../index.html">Strada</a> - A strongly-typed language inspired by Perl &middot; <a href="https://github.com/strada-lang/cannoli">Cannoli</a> is GPLv2</p>
    </footer>
</body>
</html>
'''

def main():
    out = os.path.join(sys.argv[1], "docs", "cannoli")
    os.makedirs(out, exist_ok=True)
    names = [n for n, _ in PAGES]
    for i, (n, t) in enumerate(PAGES):
        src = os.path.join(HERE, "pages", n + ".html")
        if not os.path.exists(src):
            print("missing", n); continue
        body = open(src).read()
        prev = names[i - 1] if i > 0 else None
        nxt = names[i + 1] if i + 1 < len(names) else None
        open(os.path.join(out, n + ".html"), "w").write(page(n, t, body, prev, nxt))
        print("wrote", n)

main()
