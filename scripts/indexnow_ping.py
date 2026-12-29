#!/usr/bin/env python3
"""Tell IndexNow (Bing, Yandex, Seznam, Naver...) about new or changed savingsre.com pages.

Bill, 2026-12-29: "Add the new pages to the indexing automatically as well."

Runs from .github/workflows/indexnow.yml after each push to main. A URL is sent only if it is in
sitemap.xml, so held/noindex pages (e.g. a landing page still waiting for its FlexMLS link) are
never pinged; they are pinged on the push that adds them to the sitemap.

Usage: python3 scripts/indexnow_ping.py <before-sha> <after-sha> [--dry-run]
       python3 scripts/indexnow_ping.py --all [--dry-run]   (every sitemap URL; manual re-submit)
Google does not use IndexNow; it reads sitemap.xml (listed in robots.txt and Search Console).
"""
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = "savingsre.com"
SITE = f"https://{HOST}"
ENDPOINT = "https://api.indexnow.org/indexnow"


def key():
    keys = [p.stem for p in ROOT.glob("*.txt") if re.fullmatch(r"[0-9a-f]{32}", p.stem)
            and p.read_text().strip() == p.stem]
    if len(keys) != 1:
        sys.exit(f"expected exactly one IndexNow key file at the repo root, found {len(keys)}")
    return keys[0]


def sitemap_urls(text):
    return set(re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", text))


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout


def path_to_url(path):
    if not path.endswith(".html"):
        return None
    if path.endswith("index.html"):
        path = path[: -len("index.html")]
    return f"{SITE}/{path}"


def changed_urls(before, after):
    now = sitemap_urls((ROOT / "sitemap.xml").read_text())
    if not before or set(before) == {"0"}:
        return sorted(now)
    old = sitemap_urls(git("show", f"{before}:sitemap.xml"))
    files = git("diff", "--name-only", "--diff-filter=AM", before, after).split()
    urls = {u for u in (path_to_url(f) for f in files) if u}
    urls |= now - old                      # newly listed (e.g. a page that just got its link)
    return sorted(u for u in urls if u in now)


def main(argv):
    dry = "--dry-run" in argv
    argv = [a for a in argv if a != "--dry-run"]
    if argv[:1] == ["--all"]:
        urls = sorted(sitemap_urls((ROOT / "sitemap.xml").read_text()))
    elif len(argv) == 2:
        urls = changed_urls(*argv)
    else:
        sys.exit(__doc__)
    if not urls:
        print("IndexNow: nothing new or changed in the sitemap.")
        return 0
    k = key()
    body = {"host": HOST, "key": k, "keyLocation": f"{SITE}/{k}.txt", "urlList": urls[:10000]}
    print(f"IndexNow: {len(urls)} URL(s)")
    for u in urls[:50]:
        print("  ", u)
    if dry:
        return 0
    req = urllib.request.Request(ENDPOINT, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print("IndexNow response:", r.status)
    except urllib.error.HTTPError as e:      # 202 = accepted; 4xx is logged, never fails the site
        print("IndexNow response:", e.code, e.read()[:200])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
