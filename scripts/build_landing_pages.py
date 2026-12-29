#!/usr/bin/env python3
"""Build the SavingsRE segment landing pages from data/landing-segments.json.

    python3 scripts/build_landing_pages.py          # build everything
    python3 scripts/build_landing_pages.py --check  # build, then fail if any live page is stale

Writes:
  listings/<slug>/index.html   one landing page per segment
  listings/index.html          the hub page linking every segment
  weekly/<old>.html            redirect stubs for the retired /weekly/ pages
  sitemap.xml                  the block between the LANDING markers

Nothing here is edited by hand except data/landing-segments.json (copy, criteria,
weekly numbers, commentary) and data/landing-config.json (form + site settings).
The weekly refresh only ever touches each segment's "weekly" object.
No third-party dependencies: standard library only.
"""
import datetime as dt
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "landing-segments.json"
CONFIG = ROOT / "data" / "landing-config.json"
HEADER = ROOT / "_templates" / "site-header.html"
OUT = ROOT / "listings"
SITE = "https://savingsre.com"

CATEGORIES = [
    ("commercial-lease", "Commercial Space for Lease"),
    ("commercial-sale", "Commercial Property for Sale"),
    ("multifamily", "Multifamily & Income Property"),
    ("residential-sale", "Homes & Condos for Sale"),
    ("residential-lease", "Homes for Rent"),
]
CAT_LABEL = dict(CATEGORIES)

e = html.escape


def money_date(d):
    """2026-10-31 -> October 31, 2026"""
    x = dt.date.fromisoformat(d)
    return f"{x:%B} {x.day}, {x.year}"


def page_url(seg):
    return f"{SITE}/listings/{seg['slug']}/" if seg["slug"] else f"{SITE}/listings/"


IMG_DIR = "/assets/img/listings/"
IMG_NOTE = "Illustration only, not a listed property."


def hero_figure(img, eager=True):
    """Optional illustrative hero image: {"file": "warehouse.svg", "alt": "..."} in the segment data."""
    if not img:
        return ""
    load = 'fetchpriority="high"' if eager else 'loading="lazy"'
    return (f'\n    <figure class="landing-figure"><img src="{IMG_DIR}{e(img["file"])}" alt="{e(img["alt"])}" '
            f'width="1200" height="450" {load} decoding="async"><figcaption>{IMG_NOTE}</figcaption></figure>')


DEFAULT_AREA = "Palm Beach · Broward · Miami-Dade"
DEFAULT_PLACE = "Palm Beach, Broward and Miami-Dade Counties, Florida"

# City hubs (/listings/<city>/), Wave 1 2026-12-23. A segment joins its city's hub by its
# "city" field; CITY_EXTRA adds older city-specific pages that have no city field.
CITIES = {
    "boca-raton": ("Boca Raton", "Palm Beach County"),
    "delray-beach": ("Delray Beach", "Palm Beach County"),
    "boynton-beach": ("Boynton Beach", "Palm Beach County"),
    "west-palm-beach": ("West Palm Beach", "Palm Beach County"),
    "palm-beach-gardens": ("Palm Beach Gardens", "Palm Beach County"),
    "jupiter": ("Jupiter", "Palm Beach County"),
    "deerfield-beach": ("Deerfield Beach", "Broward County"),
    "pompano-beach": ("Pompano Beach", "Broward County"),
    "fort-lauderdale": ("Fort Lauderdale", "Broward County"),
    "hollywood": ("Hollywood", "Broward County"),
}
CITY_EXTRA = {
    "boca-raton": ["homes-for-sale-west-boca-raton-high-school-zone", "homes-for-sale-spanish-river-high-school-zone",
                   "homes-for-sale-boca-raton-high-school-zone", "boca-raton-delray-beach-home-values"],
    "delray-beach": ["boca-raton-delray-beach-home-values"],
    "west-palm-beach": ["west-palm-beach-multifamily-for-sale"],
    "jupiter": ["homes-for-sale-jupiter-high-school-zone"],
}
INTENT_ORDER = {"buy": 0, "rent": 1, "invest": 2}


def city_url(city):
    return f"{SITE}/listings/{city}/"


def note_href(seg):
    """Market Note for a segment, if one exists: blog/<slug>-<month>-<year>.html via seg["note"]."""
    n = seg.get("note")
    return f"/blog/{n}.html" if n and (ROOT / "blog" / f"{n}.html").is_file() else ""


def has_figures(seg):
    """Counted and dated, but no FlexMLS public link yet (a new search before its first refresh)."""
    w = seg.get("weekly") or {}
    return not is_live(seg) and w.get("result_count") is not None and bool(w.get("date"))


def area_label(seg):
    """Hero badge text. Town, school-zone and statewide pages set their own."""
    return seg.get("area_label") or DEFAULT_AREA


def is_live(seg):
    w = seg.get("weekly") or {}
    return bool(w.get("mls_url")) and w.get("result_count") is not None and bool(w.get("date"))


def is_alerts_only(seg):
    """A published page with no MLS feed behind it (e.g. hotels/motels): no listings or
    counts, just the weekly-alert sign-up and a "tell us your buy box" inquiry. Indexed,
    in the sitemap and on the hub, dated by seg["updated"]."""
    return (bool(seg.get("alerts_only")) or bool(seg.get("info_card"))) and bool(seg.get("updated"))


def is_published(seg):
    return is_live(seg) or is_alerts_only(seg)


def jsonld(seg, cfg):
    url = page_url(seg)
    graph = [
        {
            "@type": "CollectionPage",
            "@id": url + "#page",
            "url": url,
            "name": seg["title"],
            "description": seg["description"],
            "inLanguage": "en-US",
            "isPartOf": {"@id": SITE + "/#website"},
            "about": {"@type": "Place", "name": seg.get("place_name") or DEFAULT_PLACE},
            "provider": {"@id": SITE + "/#agent"},
            "breadcrumb": {"@id": url + "#breadcrumb"},
        },
        {
            "@type": "BreadcrumbList",
            "@id": url + "#breadcrumb",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
                {"@type": "ListItem", "position": 2, "name": "Listings", "item": SITE + "/listings/"},
            ] + ([{"@type": "ListItem", "position": 3, "name": CITIES[seg["city"]][0] + " Real Estate",
                   "item": city_url(seg["city"])}] if seg.get("city") in CITIES else []) + [
                {"@type": "ListItem", "position": 4 if seg.get("city") in CITIES else 3, "name": seg["h1"], "item": url},
            ],
        },
        cfg["agent_jsonld"],
    ]
    w = seg.get("weekly") or {}
    if w.get("date"):
        graph[0]["dateModified"] = w["date"]
    elif is_alerts_only(seg):
        graph[0]["dateModified"] = seg["updated"]
    if seg.get("faqs"):
        graph.append({
            "@type": "FAQPage",
            "@id": url + "#faq",
            "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                for q, a in seg["faqs"]
            ],
        })
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, indent=1, ensure_ascii=False)


def head(title, desc, canonical, robots, extra=""):
    t, d = e(title), e(desc)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <!-- Google Tag Manager -->
  <script>(function(w,d,s,l,i){{w[l]=w[l]||[];w[l].push({{'gtm.start':
  new Date().getTime(),event:'gtm.js'}});var f=d.getElementsByTagName(s)[0],
  j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src=
  'https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);
  }})(window,document,'script','dataLayer','GTM-K4HVBNM');</script>
  <!-- End Google Tag Manager -->
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{t}</title>
  <meta name="description" content="{d}">
  <link rel="canonical" href="{canonical}">
  <meta name="robots" content="{robots}">
  <meta property="og:title" content="{t}">
  <meta property="og:description" content="{d}">
  <meta property="og:type" content="website">
  <meta property="og:url" content="{canonical}">
  <meta property="og:image" content="{SITE}/assets/savingsre-og-default_v01.png">
  <meta property="og:site_name" content="SavingsRE">
  <meta property="og:locale" content="en_US">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{t}">
  <meta name="twitter:description" content="{d}">
  <meta name="twitter:image" content="{SITE}/assets/savingsre-og-default_v01.png">
  <meta name="geo.region" content="US-FL">
  <link rel="preload" href="/assets/fonts/cormorant-garamond-latin-74db058f.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="preload" href="/assets/fonts/montserrat-latin-a5ec5492.woff2" as="font" type="font/woff2" crossorigin>
  <link href="/assets/css/fonts.css" rel="stylesheet">
  <link rel="icon" href="/favicon.ico" sizes="48x48">
  <link rel="icon" href="/assets/img/savingsre-icon-192_v01.png" type="image/png" sizes="192x192">
  <link rel="apple-touch-icon" href="/apple-touch-icon.png">
  <link rel="stylesheet" href="/assets/css/site.css?v=20261015">
  <link rel="stylesheet" href="/assets/css/landing.css?v=20261220">
  <script defer src="/assets/js/site.js?v=20261015"></script>
{extra}</head>
<body>
  <!-- Google Tag Manager (noscript) -->
  <noscript><iframe src="https://www.googletagmanager.com/ns.html?id=GTM-K4HVBNM"
  height="0" width="0" style="display:none;visibility:hidden"></iframe></noscript>
  <!-- End Google Tag Manager (noscript) -->
"""


def footer(cfg):
    return f"""<footer>
  <div class="footer-inner">
    <div class="footer-brand">
      <div class="footer-logo">Savings<span>RE</span></div>
      <div class="footer-info">5550 Glades Road · Boca Raton, FL 33431<br>FL License #3333692 · MLS ID 276537152</div>
    </div>
    <div class="footer-links">
      <a href="/index.html">Home</a>
      <a href="/listings/">All Listings</a>
      <a href="/investor-hub.html">Investors</a>
      <a href="/market/">Market Intel</a>
      <a href="/luxury-listings.html">List for 1.5%</a>
      <a href="mailto:bill@savingsre.com">Contact</a>
      <a href="/privacy/">Privacy</a>
      <a href="/terms/">Terms</a>
    </div>
  </div>
  <div class="footer-legal">
    {e(cfg['disclaimer'])}<br>
    William Spencer Seery Jr, PA · United Realty Group · FL License #3333692 · MLS ID 276537152. SavingsRE is a brand of William Spencer Seery Jr, PA. © {dt.date.today().year} SavingsRE. All rights reserved.
  </div>
</footer>
</body>
</html>
"""


# Phone consent notice (2026-12-23, Bill). Exact wording; do not edit without Bill. Shown under every
# phone field. The submit handlers add the consent-* Agile tags only when a number is entered.
PHONE_CONSENT_VERSION = "20261223"
PHONE_CONSENT = ("By entering your phone number and submitting this form, you agree that Bill Seery of "
                 "Savings RE / United Realty Group may call and text you at that number about your search, "
                 "including by automated dialing and prerecorded messages. Consent is not a condition of "
                 "buying or renting any property. Message and data rates may apply. Reply STOP to opt out.")


def inquiry_form(seg, cfg):
    """The page's single call to action. Posts to Agile CRM when the form is
    configured in data/landing-config.json; otherwise shows phone and email."""
    a = cfg.get("agile") or {}
    # campaign_tag fires the Agile trigger that enrolls the contact in the website-inquiry welcome campaign.
    tags = ",".join(t for t in ["website-inquiry", "landing-page", seg["agile_tag"],
                                a.get("campaign_tag", "")] if t)
    heading = e(seg.get("form_heading") or f"Ask Bill about {seg['short'].lower()}")
    intro = e(cfg["form_intro"])
    # form_consent may contain {privacy} and {terms}; they become links after escaping.
    consent = e(cfg["form_consent"]).format(
        privacy='<a href="/privacy/">Privacy Policy</a>', terms='<a href="/terms/">Terms</a>')
    if a.get("api_key") and a.get("form_name"):
        fields = f"""
      <form class="inquiry-form" id="inquiry-form" action="https://{e(a['domain'])}.agilecrm.com/formsubmit" method="GET" data-segment="{e(seg['slug'])}">
        <input type="hidden" name="_agile_form_name" value="{e(a['form_name'])}">
        <input type="hidden" name="_agile_domain" value="{e(a['domain'])}">
        <input type="hidden" name="_agile_api" value="{e(a['api_key'])}">
        <input type="hidden" name="_agile_form_id" value="{e(a.get('form_id', ''))}">
        <input type="hidden" name="_agile_redirect_url" value="{e(page_url(seg))}?inquiry=sent#inquiry">
        <input type="hidden" name="_agile_document_url" value="{e(page_url(seg))}">
        <input type="hidden" name="_agile_confirmation_msg" value="Thanks. Bill will be in touch shortly.">
        <input type="hidden" name="tags" value="{e(tags)}">
        <input type="hidden" name="{e(a.get('segment_field', 'segment'))}" value="{e(seg['h1'])}">
        <div class="form-row">
          <div class="form-group"><label for="f-first">First name</label><input id="f-first" name="first_name" autocomplete="given-name" required></div>
          <div class="form-group"><label for="f-last">Last name</label><input id="f-last" name="last_name" autocomplete="family-name"></div>
        </div>
        <div class="form-row">
          <div class="form-group"><label for="f-email">Email</label><input id="f-email" type="email" name="email" autocomplete="email" required></div>
          <div class="form-group"><label for="f-phone">Phone</label><input id="f-phone" type="tel" name="phone" autocomplete="tel" aria-describedby="phone-consent"></div>
        </div>
        <p class="phone-consent" id="phone-consent">{e(PHONE_CONSENT)}</p>
        <div class="form-group"><label for="f-msg">What are you looking for?</label><textarea id="f-msg" name="{e(a.get('message_field', 'note'))}" rows="4" placeholder="{e(seg['form_placeholder'])}"></textarea></div>
        <p class="form-consent">{consent}</p>
        <button type="submit" class="form-submit">Send My Inquiry</button>
        <div class="form-success" id="inquiry-sent" hidden>Thanks. Your inquiry is in, and Bill will be in touch shortly.</div>
      </form>"""
    else:
        fields = """
      <div class="pending-state inquiry-fallback">
        <p>Call or text <a href="tel:+15612200402" data-cta onclick="trackPhone()">+1 (561) 220-0402</a> or email <a href="mailto:bill@savingsre.com">bill@savingsre.com</a>.</p>
      </div>"""
    return f"""
  <section class="inquiry" id="inquiry" aria-labelledby="inquiry-h">
    <div class="inquiry-inner">
      <h2 id="inquiry-h">{heading}</h2>
      <p class="inquiry-intro">{intro}</p>{fields}
    </div>
  </section>"""



def alerts_box(seg, cfg, compact=False):
    """Email-only weekly listing-alerts sign-up (the site's best converter), placed in the
    hero so it sits in the first mobile screen. On every segment page and the hub. Same
    Agile web form as the inquiry form, but tagged listing-alerts + listing-alerts-<slug>
    (plus any seg["alerts_tags"], e.g. SR-Hotel) ONLY, so a sign-up never joins the
    website-inquiry welcome campaign. The submit handler lives in assets/js/site.js
    (shared with the home page, investor hub and blog posts)."""
    la = cfg.get("listing_alerts") or {}
    a = cfg.get("agile") or {}
    if not (a.get("api_key") and a.get("form_name")) or seg.get("no_alerts"):
        return ""
    key = seg["slug"] or "listings-hub"
    tags = ",".join(["listing-alerts", f"listing-alerts-{key}"] + list(seg.get("alerts_tags", [])))
    heading = (la.get("labels") or {}).get(key) or la["heading"]
    consent = e(la["consent"]).format(privacy='<a href="/privacy/">Privacy Policy</a>')
    cls = "alerts alerts-compact" if compact else "alerts"
    return f"""
    <section class="{cls}" id="alerts" aria-labelledby="alerts-h">
      <div class="alerts-inner">
        <h2 id="alerts-h">{e(heading)}</h2>
        <form class="alerts-form" id="alerts-form" action="https://{e(a['domain'])}.agilecrm.com/formsubmit" method="GET" data-segment="{e(key)}">
          <input type="hidden" name="_agile_form_name" value="{e(a['form_name'])}">
          <input type="hidden" name="_agile_domain" value="{e(a['domain'])}">
          <input type="hidden" name="_agile_api" value="{e(a['api_key'])}">
          <input type="hidden" name="_agile_form_id" value="{e(a.get('form_id', ''))}">
          <input type="hidden" name="_agile_redirect_url" value="{e(page_url(seg))}?alerts=on#alerts">
          <input type="hidden" name="_agile_document_url" value="{e(page_url(seg))}">
          <input type="hidden" name="_agile_confirmation_msg" value="You're signed up for weekly listings.">
          <input type="hidden" name="tags" value="{e(tags)}">
          <div class="alerts-row">
            <div class="form-group"><label for="a-email">Email</label><input id="a-email" type="email" name="email" autocomplete="email" required></div>
            <button type="submit" class="form-submit alerts-submit">Send Me Weekly Listings</button>
          </div>
          <p class="form-consent">{consent}</p>
          <div class="form-success" id="alerts-on" hidden>You're signed up. New listings for this search will come to your inbox weekly.</div>
        </form>
      </div>
    </section>"""


def info_card(seg):
    """Seller / landlord pages: a short card with sourced figures and a jump to the form.
    seg["info_card"] = {"heading", "paras": [...], "figures": [{label, value, source}], "cta"}."""
    c = seg["info_card"]
    paras = "\n".join(f"      <p>{e(p)}</p>" for p in c.get("paras") or [])
    return f"""
  <div class="search-card week-card info-card">
    <div class="search-card-header"><h2>{e(c['heading'])}</h2></div>
    <div class="search-card-body">
{paras}{figures_table(c.get('figures'), c.get('figures_summary', "Sources for these figures"))}
      <div class="listings-link-wrap">
        <a href="#inquiry" class="listings-link">{e(c.get('cta') or 'Ask Bill')} &darr;</a>
      </div>
    </div>
  </div>"""


def figures_table(figs, summary="Sources for this week's figures"):
    if not figs:
        return ""
    rows = "\n".join(
        f"          <tr><td>{e(f['label'])}</td><td>{e(f['value'])}</td><td>{e(f['source'])}</td></tr>"
        for f in figs)
    return f"""
      <details class="figures">
        <summary>{e(summary)}</summary>
        <table>
          <thead><tr><th>Figure</th><th>Value</th><th>Source</th></tr></thead>
          <tbody>
{rows}
          </tbody>
        </table>
      </details>"""


def buy_box_card(seg):
    """Alerts-only pages: no listings or counts, a prompt to describe the buy box instead."""
    paras = "\n".join(f"      <p>{e(p)}</p>" for p in seg.get("buy_box") or [])
    return f"""
  <div class="search-card week-card buy-box-card">
    <div class="search-card-header"><h2>Tell Us Your Buy Box</h2></div>
    <div class="search-card-body">
{paras}
      <div class="listings-link-wrap">
        <a href="#inquiry" class="listings-link">Describe what you want to buy &darr;</a>
      </div>
    </div>
  </div>"""


def this_week(seg, cfg):
    w = seg.get("weekly") or {}
    if has_figures(seg):
        n = int(w["result_count"])
        noun = "listing" if n == 1 else "listings"
        paras = "\n".join(f"      <p>{e(p)}</p>" for p in w.get("commentary") or [])
        return f"""
  <div class="search-card week-card">
    <div class="search-card-header">
      <h2>This Week's Market Update</h2>
      <div class="search-meta">
        <div class="search-meta-item">Updated: <span><time datetime="{e(w['date'])}">{e(money_date(w['date']))}</time></span></div>
        <div class="search-meta-item">Active {noun}: <span>{n:,}</span></div>
        <div class="search-meta-item">Source: <span>FlexMLS</span></div>
      </div>
    </div>
    <div class="search-card-body">
{paras}{figures_table(w.get("figures"))}
      <div class="listings-link-wrap">
        <a href="#inquiry" class="listings-link">Ask Bill for the full list &darr;</a>
        <div class="mls-note">The direct link to every listing in this search is added with the next weekly update. Until then, use the form and Bill will send the list.</div>
      </div>
    </div>
  </div>"""
    if not is_live(seg):
        return """
  <div class="search-card week-card">
    <div class="search-card-header"><h2>This Week's Market Update</h2></div>
    <div class="search-card-body"><div class="pending-state"><p>This search is being set up. Use the form below and Bill will send you the current active listings directly.</p></div></div>
  </div>"""
    n = int(w["result_count"])
    prior = w.get("prior_count")
    delta = ""
    if isinstance(prior, int):
        diff = n - prior
        delta = f' <span class="delta">({"+" if diff > 0 else ""}{diff} vs. last week)</span>' if diff else ' <span class="delta">(unchanged vs. last week)</span>'
    paras = "\n".join(f"      <p>{e(p)}</p>" for p in w.get("commentary") or [])
    figs = figures_table(w.get("figures"))
    noun = "listing" if n == 1 else "listings"
    url = w["mls_url"]
    rep = ""
    br = cfg.get("buyer_rep") or {}
    if br.get("notice") and br.get("url") and seg["category"] in br.get("categories", []):
        rep = (f'\n        <div class="mls-note buyer-rep-note">{e(br["notice"])} '
               f'<a href="{e(br["url"])}" target="_blank" rel="noopener">Read the agreement</a>.</div>')
    return f"""
  <div class="search-card week-card">
    <div class="search-card-header">
      <h2>This Week's Market Update</h2>
      <div class="search-meta">
        <div class="search-meta-item">Updated: <span><time datetime="{e(w['date'])}">{e(money_date(w['date']))}</time></span></div>
        <div class="search-meta-item">Active {noun}: <span>{n:,}</span>{delta}</div>
        <div class="search-meta-item">Source: <span>FlexMLS</span></div>
      </div>
    </div>
    <div class="search-card-body">
{paras}{figs}
{search_gate(seg, cfg, url, n, noun, w, rep)}
    </div>
  </div>"""


def search_gate(seg, cfg, url, n, noun, w, rep):
    """The full FlexMLS search sits behind a short sign-up (Bill, 2026-12-20). The page
    text, counts and figures stay public for search engines. The form posts to the same
    Agile web form, tagged search-gate + search-gate-<slug> (and listing-alerts, so they
    get the weekly email); the click-to-subscription task turns each sign-up into a
    FlexMLS Monday subscription for this search. Once a visitor has signed up on any page,
    the link shows directly (per-browser flag). Without JavaScript the link shows as before.
    Set "gate": false on a segment to keep its link open."""
    a = cfg.get("agile") or {}
    slug = seg["slug"]
    open_link = (f'<a href="{e(url)}" class="listings-link listings-link-secondary" target="_blank" rel="noopener nofollow" '
                 f'onclick="trackMLS(\'{e(slug)}\')">View all {n:,} active {noun} on FlexMLS &rarr;</a>')
    note = (f'<div class="mls-note">Opens FlexMLS in a new tab: full listing details and photos, no login needed. '
            f'Link refreshed {e(money_date(w["link_generated"]))}.</div>')
    if seg.get("gate") is False or not (a.get("api_key") and a.get("form_name")):
        return f"""      <div class="listings-link-wrap">
        {open_link}
        {note}{rep}
      </div>"""
    tag_list = ["search-gate", f"search-gate-{slug}", "listing-alerts", f"listing-alerts-{slug}",
                "landing-page", seg["agile_tag"]]
    # City and intent tags (Wave 1, 2026-12-23): city-<city>, intent-buy | intent-rent | intent-invest.
    if seg.get("city"):
        tag_list.append(f"city-{seg['city']}")
    if seg.get("intent"):
        tag_list.append(f"intent-{seg['intent']}")
    tags = ",".join(tag_list)
    consent = e(cfg["form_consent"]).format(
        privacy='<a href="/privacy/">Privacy Policy</a>', terms='<a href="/terms/">Terms</a>')
    return f"""      <div class="listings-link-wrap search-gate" id="search-gate" data-segment="{e(slug)}">
        <button type="button" class="listings-link gate-open" aria-expanded="false" aria-controls="gate-form" hidden>See all {n:,} active {noun} &rarr;</button>
        <form class="inquiry-form gate-form" id="gate-form" action="https://{e(a['domain'])}.agilecrm.com/formsubmit" method="GET" data-segment="{e(slug)}" hidden>
          <p class="gate-intro">Where should we send the full list? You'll get every active listing in this search now, with photos and details, and new matches every Monday.</p>
          <input type="hidden" name="_agile_form_name" value="{e(a['form_name'])}">
          <input type="hidden" name="_agile_domain" value="{e(a['domain'])}">
          <input type="hidden" name="_agile_api" value="{e(a['api_key'])}">
          <input type="hidden" name="_agile_form_id" value="{e(a.get('form_id', ''))}">
          <input type="hidden" name="_agile_redirect_url" value="{e(page_url(seg))}?gate=open#search-gate">
          <input type="hidden" name="_agile_document_url" value="{e(page_url(seg))}">
          <input type="hidden" name="_agile_confirmation_msg" value="Thanks. Your listings are on the way.">
          <input type="hidden" name="tags" value="{e(tags)}">
          <input type="hidden" name="{e(a.get('segment_field', 'segment'))}" value="{e(seg['h1'])}">
          <div class="form-row">
            <div class="form-group"><label for="g-first">First name</label><input id="g-first" name="first_name" autocomplete="given-name"></div>
            <div class="form-group"><label for="g-email">Email</label><input id="g-email" type="email" name="email" autocomplete="email" required></div>
          </div>
          <div class="form-group"><label for="g-phone">Phone (optional)</label><input id="g-phone" type="tel" name="phone" autocomplete="tel" aria-describedby="g-phone-consent"></div>
          <p class="phone-consent" id="g-phone-consent">{e(PHONE_CONSENT)}</p>
          <p class="form-consent">{consent}</p>
          <button type="submit" class="form-submit">Show Me the Listings</button>
        </form>
        <div class="gate-done" id="gate-done" data-href="{e(url)}">
          {open_link}
          {note}{rep}
        </div>
      </div>"""


def city_crumb(seg):
    if seg.get("city") not in CITIES:
        return ""
    return f'<a href="/listings/{seg["city"]}/">{e(CITIES[seg["city"]][0])}</a> <span aria-hidden="true">›</span> '


def landing_page(seg, cfg, by_slug, header_html):
    live = is_published(seg)
    robots = "index,follow,max-image-preview:large" if live else "noindex,follow"
    extra = f'  <script type="application/ld+json">\n{jsonld(seg, cfg)}\n  </script>\n'
    out = [head(seg["title"], seg["description"], page_url(seg), robots, extra), header_html]
    out.append(f"""
<section class="hero landing-hero">
  <div class="hero-content">
    <nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> <span aria-hidden="true">›</span> <a href="/listings/">Listings</a> <span aria-hidden="true">›</span> {city_crumb(seg)}<span aria-current="page">{e(seg['short'])}</span></nav>
    <div class="hero-badge"><span class="hero-badge-pill">{e(CAT_LABEL[seg['category']])}</span><span class="hero-badge-dot"></span><span>{e(area_label(seg))}</span></div>
    <h1>{e(seg['h1'])}</h1>
    <p class="hero-sub">{e(seg['subhead'])}</p>{alerts_box(seg, cfg, compact=True)}{hero_figure(seg.get('image'))}
  </div>
</section>
<main class="main landing-main">""")
    if seg.get("info_card") and is_alerts_only(seg):
        out.append(info_card(seg))
    else:
        out.append(buy_box_card(seg) if is_alerts_only(seg) else this_week(seg, cfg))
    intro = "\n".join(f"    <p>{e(p)}</p>" for p in seg["intro"])
    crit = "\n".join(
        f'      <div class="spec"><div class="spec-val">{e(v)}</div><div class="spec-lbl">{e(k)}</div></div>'
        for k, v in seg["criteria"])
    out.append(f"""
  <section class="detail-section" aria-labelledby="about-h">
    <h2 id="about-h">{e(seg.get('about_heading') or 'About This Search')}</h2>
{intro}
    <div class="specs-grid">
{crit}
    </div>
  </section>""")
    if seg.get("faqs"):
        qa = "\n".join(
            f"    <details class=\"faq\"><summary>{e(q)}</summary><p>{e(a)}</p></details>"
            for q, a in seg["faqs"])
        out.append(f"""
  <section class="detail-section" aria-labelledby="faq-h">
    <h2 id="faq-h">Frequently Asked Questions</h2>
{qa}
  </section>""")
    out.append(inquiry_form(seg, cfg))
    rel = [by_slug[s] for s in seg.get("related", []) if s in by_slug]
    if rel:
        links = "\n".join(f'      <li><a href="/listings/{r["slug"]}/">{e(r["h1"])}</a></li>' for r in rel)
        if seg.get("city") in CITIES:
            links += f'\n      <li><a href="/listings/{seg["city"]}/">All {e(CITIES[seg["city"]][0])} real estate</a></li>'
        if note_href(seg):
            links += f'\n      <li><a href="{note_href(seg)}">Read the market note: {e(seg["short"])}</a></li>'
        # Optional extra links (2026-12-29): seg["more_links"] = [[href, label], ...], e.g. a city hub or an answer page.
        for href, label in seg.get("more_links", []):
            links += f'\n      <li><a href="{e(href)}">{e(label)}</a></li>'
        out.append(f"""
  <nav class="related" aria-labelledby="related-h">
    <h2 id="related-h">Related Searches</h2>
    <ul>
{links}
      <li><a href="/listings/">All property searches &rarr;</a></li>
    </ul>
  </nav>""")
    out.append(f"""
  <aside class="attribution" aria-label="Listing data attribution">
    <p>{e(cfg['attribution'])}</p>
  </aside>
</main>
{inquiry_script()}""")
    out.append(footer(cfg))
    return "".join(out)


def inquiry_script():
    """Inquiry-form submit handler shared by segment pages and the hub: GTM lead event +
    inline confirmation. (The listing-alerts handler is in assets/js/site.js.)"""
    return SCRIPT


SCRIPT = """<script>
(function () {
  // Phone consent (2026-12-23): when a number is entered, tag the submission with the call/text
  // consent tags and the notice version. No number, no tags. Runs before the form data is read.
  window.sreConsentTags = function (f) {
    var p = f.querySelector('[name=phone]'), t = f.querySelector('[name=tags]');
    if (!p || !t) return;
    var keep = t.value.split(',').filter(function (x) { return x && x !== 'consent-call-text-web' && x.indexOf('consent-v') !== 0; });
    if (/\\d/.test(p.value)) keep.push('consent-call-text-web', 'consent-v20261223');
    t.value = keep.join(',');
  };
})();
(function () {
  // Search gate (2026-12-20): the FlexMLS link shows after a short sign-up.
  var g = document.getElementById('search-gate');
  if (g) {
    var KEY = 'sre_gate_ok', btn = g.querySelector('.gate-open'), gf = document.getElementById('gate-form'),
        done = document.getElementById('gate-done');
    var ok = false;
    try { ok = localStorage.getItem(KEY) === '1'; } catch (x) {}
    if (location.search.indexOf('gate=open') > -1) ok = true;
    function unlock(fromForm) {
      try { localStorage.setItem(KEY, '1'); } catch (x) {}
      if (btn) btn.hidden = true;
      if (gf) gf.hidden = true;
      done.hidden = false;
      if (fromForm) { var a = done.querySelector('a'); if (a) a.focus(); }
    }
    if (ok) { done.hidden = false; }
    else if (btn && gf) {
      done.hidden = true; btn.hidden = false;
      btn.addEventListener('click', function () {
        gf.hidden = false; btn.setAttribute('aria-expanded', 'true'); btn.hidden = true;
        var em = document.getElementById('g-email'); if (em) em.focus();
      });
      gf.addEventListener('submit', function (ev) {
        window.sreConsentTags(gf);
        window.dataLayer = window.dataLayer || [];
        window.dataLayer.push({ event: 'generate_lead', form_name: 'search_gate', segment: gf.getAttribute('data-segment') });
        if (!window.fetch || !window.URLSearchParams || !window.FormData) return;
        ev.preventDefault();
        var sb = gf.querySelector('[type=submit]');
        if (sb) { sb.disabled = true; sb.textContent = 'Sending…'; }
        var url = gf.action + '?' + new URLSearchParams(new FormData(gf)).toString();
        var shown = false;
        function fin() { if (shown) return; shown = true; unlock(true); }
        var t = setTimeout(fin, 2500);
        fetch(url, { method: 'GET', mode: 'no-cors', credentials: 'omit', keepalive: true })
          .then(fin)
          .catch(function () { clearTimeout(t); if (!shown) gf.submit(); });
      });
    }
  }
})();
(function () {
  var f = document.getElementById('inquiry-form');
  if (location.search.indexOf('inquiry=sent') > -1) {
    var ok = document.getElementById('inquiry-sent'); if (ok) ok.hidden = false;
  }
  if (!f) return;
  f.addEventListener('submit', function (ev) {
    window.sreConsentTags(f);
    window.dataLayer = window.dataLayer || [];
    window.dataLayer.push({ event: 'generate_lead', form_name: 'landing_inquiry', segment: f.getAttribute('data-segment') });
    // Send in the background and confirm on this page, so visitors are not left on
    // Agile's unbranded thank-you page. Without fetch, the normal GET submit still works.
    if (!window.fetch || !window.URLSearchParams || !window.FormData) return;
    ev.preventDefault();
    var btn = f.querySelector('[type=submit]');
    if (btn) { btn.disabled = true; btn.textContent = 'Sending…'; }
    var url = f.action + '?' + new URLSearchParams(new FormData(f)).toString();
    var shown = false;
    function done() {
      if (shown) return; shown = true;
      var ok = document.getElementById('inquiry-sent');
      Array.prototype.forEach.call(f.children, function (c) { if (c !== ok) c.hidden = true; });
      if (ok) { ok.hidden = false; ok.setAttribute('tabindex', '-1'); ok.focus(); }
    }
    // Agile can take 10+ seconds to answer. keepalive lets the request finish even if the
    // visitor leaves, so confirm after 2.5s or on the response, whichever comes first.
    var timer = setTimeout(done, 2500);
    fetch(url, { method: 'GET', mode: 'no-cors', credentials: 'omit', keepalive: true })
      .then(done)
      .catch(function () { clearTimeout(timer); if (!shown) f.submit(); });
  });
})();
</script>
"""

def hub_page(segs, cfg, header_html):
    title = "South Florida Property Searches: Sale & Lease | SavingsRE"
    desc = ("Weekly-updated searches for commercial, multifamily and residential property for sale "
            "and lease in Palm Beach, Broward and Miami-Dade.")
    live = [s for s in segs if is_published(s)]
    items = [{"@type": "ListItem", "position": i + 1, "url": page_url(s), "name": s["h1"]}
             for i, s in enumerate(live)]
    ld = json.dumps({"@context": "https://schema.org", "@graph": [
        {"@type": "CollectionPage", "@id": SITE + "/listings/#page", "url": SITE + "/listings/",
         "name": title, "description": desc, "provider": {"@id": SITE + "/#agent"},
         "mainEntity": {"@type": "ItemList", "itemListElement": items}},
        cfg["agent_jsonld"]]}, indent=1, ensure_ascii=False)
    out = [head(title, desc, SITE + "/listings/", "index,follow",
                f'  <script type="application/ld+json">\n{ld}\n  </script>\n'), header_html]
    out.append(f"""
<section class="hero landing-hero">
  <div class="hero-content">
    <div class="hero-badge"><span class="hero-badge-pill">Updated Weekly</span><span class="hero-badge-dot"></span><span>Palm Beach · Broward · Miami-Dade</span></div>
    <h1>South Florida Property Searches</h1>
    <p class="hero-sub">Commercial, multifamily and residential property for sale and for lease, refreshed every week with a short market note.</p>{alerts_box({"slug": ""}, cfg, compact=True)}{hero_figure(cfg.get('hub_image'))}
  </div>
</section>
<main class="main landing-main">""")
    for cat, label in CATEGORIES:
        group = [s for s in segs if s["category"] == cat and is_published(s)]
        extra = [x for x in cfg.get("hub_extra", []) if x["category"] == cat]
        if not group and not extra:
            continue
        cards = []
        for s in group:
            w = s.get("weekly") or {}
            meta = (f'{int(w["result_count"]):,} active · updated {e(money_date(w["date"]))}' if is_live(s)
                    else e(s.get("hub_meta") or "Weekly alerts · tell us your buy box"))
            thumb = (f'<img class="hub-thumb" src="{IMG_DIR}{e(s["image"]["file"])}" alt="" width="1200" height="450" loading="lazy" decoding="async">'
                     if s.get("image") else "")
            cards.append(f"""      <a class="hub-card" href="/listings/{s['slug']}/">{thumb}
        <span class="hub-title">{e(s['h1'])}</span>
        <span class="hub-sub">{e(s['subhead'])}</span>
        <span class="hub-meta">{meta}</span>
      </a>""")
        for x in extra:
            xthumb = (f'<img class="hub-thumb" src="{IMG_DIR}{e(x["image"])}" alt="" width="1200" height="450" loading="lazy" decoding="async">'
                      if x.get("image") else "")
            cards.append(f"""      <a class="hub-card" href="{e(x['href'])}">{xthumb}
        <span class="hub-title">{e(x['title'])}</span>
        <span class="hub-sub">{e(x['sub'])}</span>
        <span class="hub-meta">Updated weekly</span>
      </a>""")
        out.append(f"""
  <section class="hub-group" aria-labelledby="h-{cat}">
    <h2 id="h-{cat}">{e(label)}</h2>
    <div class="hub-grid">
{chr(10).join(cards)}
    </div>
  </section>""")
    cities = hub_cities(segs)
    if cities:
        li = "\n".join(f'      <li><a href="/listings/{c}/">{e(CITIES[c][0])}</a></li>' for c in cities)
        out.append(f"""
  <nav class="related" aria-labelledby="h-cities">
    <h2 id="h-cities">Browse by City</h2>
    <ul>
{li}
    </ul>
  </nav>""")
    hub_seg = {"slug": "", "short": "South Florida property", "h1": "General inquiry (listings hub)",
               "agile_tag": "seg-general", "form_heading": "Not sure which search fits? Ask Bill",
               "form_placeholder": "e.g. what you want to buy, sell or lease, where, and your budget"}
    out.append(inquiry_form(hub_seg, cfg))
    out.append(f"""
  <aside class="attribution" aria-label="Listing data attribution"><p>{e(cfg['attribution'])}</p></aside>
</main>
{inquiry_script()}""")
    out.append(footer(cfg))
    return "".join(out)


def city_hub_page(city, segs, by_slug, cfg, header_html):
    """/listings/<city>/: every page for one city (buy, rent, invest, plus CITY_EXTRA), its
    Market Notes, and the county-wide searches. Wave 1, 2026-12-23."""
    name, county = CITIES[city]
    own = sorted((s for s in segs if s.get("city") == city), key=lambda s: INTENT_ORDER.get(s.get("intent"), 9))
    own += [by_slug[x] for x in CITY_EXTRA.get(city, []) if x in by_slug]
    url = city_url(city)
    offer = city_offer(city, segs)
    title = f"{name} Real Estate: " + ("Homes for Sale, Rentals & Investment" if "income" in offer
                                        else "Homes for Sale & Rentals")
    if len(title) > 65:
        title = f"{name} Real Estate: Sale, Rent & Investment"
    desc = f"{name}, FL {offer} in one place, each search updated weekly from the MLS."
    ld = json.dumps({"@context": "https://schema.org", "@graph": [
        {"@type": "CollectionPage", "@id": url + "#page", "url": url, "name": title, "description": desc,
         "inLanguage": "en-US", "isPartOf": {"@id": SITE + "/#website"},
         "about": {"@type": "Place", "name": f"{name}, Florida"}, "provider": {"@id": SITE + "/#agent"},
         "breadcrumb": {"@id": url + "#breadcrumb"}},
        {"@type": "BreadcrumbList", "@id": url + "#breadcrumb", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Listings", "item": SITE + "/listings/"},
            {"@type": "ListItem", "position": 3, "name": f"{name} Real Estate", "item": url}]},
        cfg["agent_jsonld"]]}, indent=1, ensure_ascii=False)
    out = [head(title, desc, url, "index,follow", f'  <script type="application/ld+json">\n{ld}\n  </script>\n'),
           header_html]
    out.append(f"""
<section class="hero landing-hero">
  <div class="hero-content">
    <nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> <span aria-hidden="true">›</span> <a href="/listings/">Listings</a> <span aria-hidden="true">›</span> <span aria-current="page">{e(name)}</span></nav>
    <div class="hero-badge"><span class="hero-badge-pill">City Guide</span><span class="hero-badge-dot"></span><span>{e(name)}, {e(county)}</span></div>
    <h1>{e(name)} Real Estate</h1>
    <p class="hero-sub">{e(offer[0].upper() + offer[1:])} in {e(name)}, each search updated every week from the MLS.</p>{alerts_box({"slug": city}, cfg, compact=True)}
  </div>
</section>
<main class="main landing-main">""")
    cards = []
    for sg in own:
        w = sg.get("weekly") or {}
        if is_live(sg) or has_figures(sg):
            meta = f'{int(w["result_count"]):,} active · {e(money_date(w["date"]))}'
        elif is_alerts_only(sg):
            meta = e(sg.get("hub_meta") or "Updated " + money_date(sg["updated"]))
        else:
            meta = "Being set up"
        cards.append(f"""      <a class="hub-card" href="/listings/{sg['slug']}/">
        <span class="hub-title">{e(sg['h1'])}</span>
        <span class="hub-sub">{e(sg['subhead'])}</span>
        <span class="hub-meta">{meta}</span>
      </a>""")
    out.append(f"""
  <section class="hub-group" aria-labelledby="h-city">
    <h2 id="h-city">Searches in {e(name)}</h2>
    <div class="hub-grid">
{chr(10).join(cards)}
    </div>
  </section>""")
    notes = [(sg, note_href(sg)) for sg in own if note_href(sg)]
    if notes:
        li = "\n".join(f'      <li><a href="{h}">{e(sg["short"])}: this month\'s market note</a></li>' for sg, h in notes)
        out.append(f"""
  <nav class="related" aria-labelledby="notes-h">
    <h2 id="notes-h">{e(name)} Market Notes</h2>
    <ul>
{li}
      <li><a href="/blog/">All Market Notes &rarr;</a></li>
    </ul>
  </nav>""")
    others = [c for c in CITIES if c != city and CITIES[c][1] == county]
    li = "\n".join(f'      <li><a href="/listings/{c}/">{e(CITIES[c][0])} real estate</a></li>' for c in others)
    out.append(f"""
  <nav class="related" aria-labelledby="near-h">
    <h2 id="near-h">More in {e(county)}</h2>
    <ul>
{li}
      <li><a href="/listings/">All South Florida property searches &rarr;</a></li>
    </ul>
  </nav>""")
    hub_seg = {"slug": city, "short": f"{name} real estate", "h1": f"{name} Real Estate (city page)",
               "agile_tag": f"seg-city-{city}", "form_heading": f"Buying, renting or investing in {name}? Ask Bill",
               "form_placeholder": f"e.g. what you want to buy or rent in {name}, and your budget"}
    out.append(inquiry_form(hub_seg, cfg))
    out.append(f"""
  <aside class="attribution" aria-label="Listing data attribution"><p>{e(cfg['attribution'])}</p></aside>
</main>
{inquiry_script()}""")
    out.append(footer(cfg))
    return "".join(out)


def city_offer(city, segs):
    """What a city's searches cover, for its hub copy: only the intents that have a page."""
    have = {s.get("intent") for s in segs if s.get("city") == city}
    if city in CITY_EXTRA and "west-palm-beach-multifamily-for-sale" in CITY_EXTRA[city]:
        have.add("invest")
    parts = [t for k, t in (("buy", "homes for sale"), ("rent", "annual rentals"), ("invest", "income property"))
             if k in have]
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]


def hub_cities(segs):
    return [c for c in CITIES if any(s.get("city") == c for s in segs)]


def legal_page(slug, cfg, header_html):
    """/privacy/ and /terms/ — body text lives in data/legal/<slug>.html (an HTML fragment)."""
    meta = cfg["legal_pages"][slug]
    body = (ROOT / "data" / "legal" / f"{slug}.html").read_text()
    out = [head(meta["title"], meta["description"], f"{SITE}/{slug}/", "index,follow"), header_html]
    out.append(f"""
<section class="hero landing-hero">
  <div class="hero-content">
    <h1>{e(meta['h1'])}</h1>
    <p class="hero-sub">Last updated {e(money_date(meta['updated']))}</p>
  </div>
</section>
<main class="main landing-main legal">
{body}
</main>
""")
    out.append(footer(cfg))
    return "".join(out)


def redirect_stub(target):
    t = e(target)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <script>location.replace("{t}" + location.search + location.hash);</script>
  <title>Moved | SavingsRE</title>
  <link rel="canonical" href="{t}">
  <meta name="robots" content="noindex,follow">
  <meta http-equiv="refresh" content="0; url={t}">
</head>
<body>
  <p>This search has moved to <a href="{t}">{t}</a>.</p>
</body>
</html>
"""


def update_sitemap(segs):
    path = ROOT / "sitemap.xml"
    xml = path.read_text()
    start, end = "<!-- LANDING:START -->", "<!-- LANDING:END -->"
    today = dt.date.today().isoformat()
    urls = [f"  <url><loc>{SITE}/listings/</loc><lastmod>{today}</lastmod><changefreq>weekly</changefreq><priority>0.8</priority></url>",
            f"  <url><loc>{SITE}/privacy/</loc><changefreq>yearly</changefreq><priority>0.2</priority></url>",
            f"  <url><loc>{SITE}/terms/</loc><changefreq>yearly</changefreq><priority>0.2</priority></url>"]
    for c in hub_cities(segs):
        urls.append(f"  <url><loc>{city_url(c)}</loc><lastmod>{today}</lastmod>"
                    f"<changefreq>weekly</changefreq><priority>0.8</priority></url>")
    for s in segs:
        if is_published(s):
            lastmod = s["weekly"]["date"] if is_live(s) else s["updated"]
            urls.append(f"  <url><loc>{page_url(s)}</loc><lastmod>{lastmod}</lastmod>"
                        f"<changefreq>weekly</changefreq><priority>0.7</priority></url>")
    block = start + "\n" + "\n".join(urls) + "\n  " + end
    if start in xml:
        xml = re.sub(re.escape(start) + r".*?" + re.escape(end), lambda m: block, xml, flags=re.S)
    else:
        xml = xml.replace("</urlset>", "  " + block + "\n</urlset>")
    path.write_text(xml)


def validate(segs):
    problems, seen = [], set()
    for s in segs:
        for k in ("slug", "search_name", "category", "title", "h1", "short", "subhead",
                  "description", "intro", "criteria", "agile_tag", "form_placeholder"):
            if not s.get(k):
                problems.append(f"{s.get('slug', '?')}: missing {k}")
        if s["slug"] in seen:
            problems.append(f"duplicate slug {s['slug']}")
        seen.add(s["slug"])
        img = s.get("image")
        if img and not ((ROOT / IMG_DIR.strip("/") / img.get("file", "")).is_file() and img.get("alt")):
            problems.append(f"{s['slug']}: image needs an existing file under {IMG_DIR} and alt text")
        if s.get("intent") and s["intent"] not in ("buy", "rent", "invest"):
            problems.append(f"{s['slug']}: intent must be buy, rent or invest")
        if bool(s.get("city")) != bool(s.get("intent")):
            problems.append(f"{s['slug']}: city and intent go together")
        if s["category"] not in CAT_LABEL:
            problems.append(f"{s['slug']}: unknown category {s['category']}")
        if len(s["title"]) > 65:
            problems.append(f"{s['slug']}: title {len(s['title'])} chars (keep <= 65)")
        if not 70 <= len(s["description"]) <= 160:
            problems.append(f"{s['slug']}: description {len(s['description'])} chars (70-160)")
        if s.get("alerts_only"):
            if not (s.get("updated") and s.get("buy_box")):
                problems.append(f"{s['slug']}: alerts_only needs updated and buy_box")
            if len(s["title"]) > 60 or len(s["description"]) > 155:
                problems.append(f"{s['slug']}: alerts_only page needs title <= 60 and description <= 155")
        w = s.get("weekly") or {}
        if is_live(s):
            if not w.get("commentary"):
                problems.append(f"{s['slug']}: live but no commentary")
            if not w.get("link_generated"):
                problems.append(f"{s['slug']}: live but no link_generated date")
    return problems


def main():
    data = json.loads(DATA.read_text())
    cfg = json.loads(CONFIG.read_text())
    # "hold": true keeps a drafted segment out of the build until its FlexMLS figures exist.
    segs = [x for x in data["segments"] if not x.get("hold")]
    problems = validate(data["segments"])
    if problems:
        print("Data problems:\n  " + "\n  ".join(problems))
        sys.exit(1)
    header_html = HEADER.read_text()
    by_slug = {s["slug"]: s for s in segs}
    for s in segs:
        d = OUT / s["slug"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(landing_page(s, cfg, by_slug, header_html))
    (OUT / "index.html").write_text(hub_page(segs, cfg, header_html))
    for c in hub_cities(segs):
        (OUT / c).mkdir(parents=True, exist_ok=True)
        (OUT / c / "index.html").write_text(city_hub_page(c, segs, by_slug, cfg, header_html))
    for slug in cfg.get("legal_pages", {}):
        (ROOT / slug).mkdir(exist_ok=True)
        (ROOT / slug / "index.html").write_text(legal_page(slug, cfg, header_html))
    for old, slug in cfg.get("weekly_redirects", {}).items():
        if slug in by_slug:
            (ROOT / "weekly" / old).write_text(redirect_stub(page_url(by_slug[slug])))
    update_sitemap(segs)
    live = sum(is_published(s) for s in segs)
    print(f"Built {len(segs)} landing pages ({live} live, {len(segs) - live} pending) + hub + "
          f"{len(cfg.get('weekly_redirects', {}))} redirects.")
    if "--check" in sys.argv:
        today = dt.date.today()
        stale = [s["slug"] for s in segs if is_live(s)
                 and (today - dt.date.fromisoformat(s["weekly"]["date"])).days > 8]
        if stale:
            print("Stale (over 8 days since the last weekly update): " + ", ".join(stale))
            sys.exit(2)


if __name__ == "__main__":
    main()
