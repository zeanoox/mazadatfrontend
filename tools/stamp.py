"""Stamp a build version into the client's asset URLs.

    python3 -I tools/stamp.py            # stamp with today's date + a letter
    python3 -I tools/stamp.py 20261215c  # stamp with an explicit value

Why this exists: the art is served under stable filenames (/art/coin.webp),
so when a render changes, the URL does not. A browser that visited before the
change keeps serving the OLD image from cache indefinitely — the site looks
un-deployed even though it is live. Same for /app.js and /style.css.

Run this before every deploy that changes art, JS or CSS.
"""
import datetime
import re
import sys
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = os.path.join(ROOT, "public", "index.html")
APP = os.path.join(ROOT, "public", "app.js")


def next_stamp():
    today = datetime.date.today().strftime("%Y%m%d")
    cur = ""
    if os.path.exists(APP):
        m = re.search(r"const BUILD = '([^']*)'", open(APP, encoding="utf-8").read())
        cur = m.group(1) if m else ""
    if cur.startswith(today) and len(cur) > 8:
        return today + chr(ord(cur[8]) + 1)
    return today + "a"


def main():
    stamp = sys.argv[1] if len(sys.argv) > 1 else next_stamp()

    app = open(APP, encoding="utf-8").read()
    if "const BUILD =" in app:
        app = re.sub(r"const BUILD = '[^']*'", "const BUILD = '%s'" % stamp, app)
    else:
        app = app.replace("const ART = '/art/';",
                          "const BUILD = '%s';\nconst ART = '/art/';" % stamp, 1)
    open(APP, "w", encoding="utf-8").write(app)

    html = open(HTML, encoding="utf-8").read()
    html = re.sub(r'(href="/style\.css)(\?v=[^"]*)?"', r'\1?v=%s"' % stamp, html)
    html = re.sub(r'(src="/app\.js)(\?v=[^"]*)?"', r'\1?v=%s"' % stamp, html)
    html = re.sub(r'(href="/art/([a-z_]+)\.webp)(\?v=[^"]*)?"', r'\1?v=%s"' % stamp, html)
    html = re.sub(r'(src="/art/([a-z_]+)\.webp)(\?v=[^"]*)?"', r'\1?v=%s"' % stamp, html)
    open(HTML, "w", encoding="utf-8").write(html)

    print("stamped build %s" % stamp)
    return 0


if __name__ == "__main__":
    sys.exit(main())
