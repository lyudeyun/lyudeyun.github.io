#!/usr/bin/env python3
"""Generate index.html from content.yaml + template.html.

Usage:
    python3 build.py            # writes index.html
    python3 build.py --check    # only validates content.yaml, writes nothing

Requires PyYAML (`pip3 install pyyaml`).
"""
import datetime
import html
import json
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("PyYAML is missing. Install it with:  pip3 install pyyaml")

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content.yaml"
TEMPLATE = ROOT / "template.html"
OUTPUT = ROOT / "index.html"

# Publication groups: (type key, section heading, filter label, badge css class)
PUB_GROUPS = [
    ("conference", "Conference Papers", "Conference", "conf"),
    ("journal", "Journal Papers", "Journal", "jour"),
    ("workshop", "Workshop and Competition Papers", "Workshop & Competition", "work"),
    ("patent", "Patents", "Patents", "pat"),
]

# Link buttons under a publication/talk: (yaml key, icon class, label)
BUTTONS = [
    ("pdf", "fa-solid fa-file-pdf", "PDF"),
    ("code", "fa-brands fa-github", "Code"),
    ("doi", "fa-solid fa-arrow-up-right-from-square", "DOI"),
    ("paper", "fa-solid fa-arrow-up-right-from-square", "Paper"),
    ("slides", "fa-solid fa-person-chalkboard", "Slides"),
    ("poster", "fa-solid fa-file-pdf", "Poster"),
    ("video", "fa-brands fa-youtube", "Video"),
]


# --------------------------------------------------------------------------
# Inline formatting
# --------------------------------------------------------------------------
_AMP = re.compile(r"&(?!#?\w+;)")
_LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
_BOLD = re.compile(r"\*\*(.+?)\*\*")


def is_external_or_pdf(url):
    u = str(url or "").strip().lower()
    return u.startswith(("http://", "https://", "//")) or u.split("?", 1)[0].split("#", 1)[0].endswith(".pdf")


def md(text):
    """Tiny markup: [text](url), **bold**, raw HTML passes through."""
    if text is None:
        return ""
    s = _AMP.sub("&amp;", str(text).strip())
    def _repl(m):
        url, label = m.group(2), m.group(1)
        extra = ' target="_blank" rel="noopener noreferrer"' if is_external_or_pdf(url) else ""
        return '<a href="%s"%s>%s</a>' % (url, extra, label)
    s = _LINK.sub(_repl, s)
    s = _BOLD.sub(r"<strong>\1</strong>", s)
    return s


def attr(value):
    return html.escape(str(value), quote=True)


def link(url, inner, cls=None):
    c = ' class="%s"' % cls if cls else ""
    extra = ' target="_blank" rel="noopener noreferrer"' if is_external_or_pdf(url) else ""
    return '<a%s href="%s"%s>%s</a>' % (c, attr(url), extra, inner)


def buttons(item, cls=None):
    out = []
    for key, icon, label in BUTTONS:
        if item.get(key):
            out.append(link(item[key], '<i class="%s"></i> %s' % (icon, label), cls))
    return out


# --------------------------------------------------------------------------
# Validation
# --------------------------------------------------------------------------
class ContentError(Exception):
    pass


def require(item, keys, where):
    missing = [k for k in keys if not item.get(k)]
    if missing:
        raise ContentError("%s is missing: %s\n  -> %r" % (where, ", ".join(missing), item))


# --------------------------------------------------------------------------
# Sections
# --------------------------------------------------------------------------
def render_profile(p):
    require(p, ["name"], "profile")
    lines = ['  <aside class="profile">']
    if p.get("photo"):
        cap = ""
        if p.get("photo_caption"):
            cap = '<figcaption><i class="fa-solid fa-location-dot"></i> %s</figcaption>' % md(p["photo_caption"])
        lines.append('    <figure class="avatar"><img src="%s" alt="%s" width="900" height="1200" />%s</figure>'
                     % (attr(p["photo"]), attr(p.get("photo_alt", p["name"])), cap))
    lines.append('    <div class="profile-text">')
    lines.append('      <h1 class="name">%s</h1>' % md(p["name"]))
    if p.get("role"):
        lines.append('      <p class="role">%s</p>' % md(p["role"]))
    org = md(p.get("org"))
    if p.get("org_url"):
        org = link(p["org_url"], org)
    if p.get("city") and not p.get("address"):
        org += "<br />" + md(p["city"])
    if org:
        lines.append('      <p class="org">%s</p>' % org)
    if p.get("address"):
        addr = p["address"] if isinstance(p["address"], list) else [p["address"]]
        text = "<br />".join(md(a) for a in addr)
        if p.get("map_url"):
            text = link(p["map_url"], text)
        lines.append('      <p class="address"><i class="fa-solid fa-location-dot"></i><span>%s</span></p>' % text)
    if p.get("status"):
        lines.append('      <p class="status"><span class="dot"></span>%s</p>' % md(p["status"]))

    socials = []
    for key, icon, label in [
        ("scholar", "fa-solid fa-graduation-cap", "Google Scholar"),
        ("dblp", None, "DBLP"),
        ("orcid", "fa-brands fa-orcid", "ORCID"),
        ("github", "fa-brands fa-github", "GitHub"),
        ("linkedin", "fa-brands fa-linkedin-in", "LinkedIn"),
        ("twitter", "fa-brands fa-x-twitter", "X / Twitter"),
    ]:
        if p.get(key):
            if icon:
                socials.append('<a href="%s" target="_blank" rel="noopener noreferrer" title="%s" aria-label="%s"><i class="%s"></i></a>'
                               % (attr(p[key]), label, label, icon))
            else:
                socials.append('<a class="social-text" href="%s" target="_blank" rel="noopener noreferrer" title="%s" aria-label="%s">%s</a>'
                               % (attr(p[key]), label, label, label.lower()))
    if socials:
        lines.append('      <div class="social">%s</div>' % "".join(socials))
    if p.get("cv"):
        lines.append('      <a class="cv-button" href="%s" target="_blank" rel="noopener noreferrer"><i class="fa-regular fa-file-pdf"></i> Curriculum Vitae (PDF)</a>'
                     % attr(p["cv"]))
    if p.get("email"):
        lines.append('      <p class="email"><a href="mailto:%s"><i class="fa-regular fa-envelope"></i> %s</a></p>'
                     % (attr(p["email"]), md(p["email"])))
    lines.append("    </div>")
    lines.append("  </aside>")
    return "\n".join(lines)


def inline_svg(path, where):
    f = ROOT / path
    if not f.exists():
        raise ContentError("%s: figure file not found: %s" % (where, path))
    svg = f.read_text(encoding="utf-8")
    svg = re.sub(r"<\?xml[^>]*\?>", "", svg).strip()
    return svg


def render_about_block(b, where):
    """One block of the About section: lead / p / figures / steps."""
    if "lead" in b:
        return '<p class="lead">%s</p>' % md(b["lead"])
    if "p" in b:
        return "<p>%s</p>" % md(b["p"])
    if "figures" in b:
        figs = []
        for j, fig in enumerate(b["figures"]):
            require(fig, ["svg"], "%s figure #%d" % (where, j + 1))
            svgs = inline_svg(fig["svg"], where)
            if fig.get("svg_mobile"):
                svgs += "\n" + inline_svg(fig["svg_mobile"], where)
            cap = "<figcaption>%s</figcaption>" % md(fig["caption"]) if fig.get("caption") else ""
            figs.append('<figure class="diagram">%s%s</figure>' % (svgs, cap))
        return '<div class="diagrams cols-%d">\n%s\n</div>' % (len(figs), "\n".join(figs))
    if "steps" in b:
        cards = []
        for j, st in enumerate(b["steps"]):
            require(st, ["title", "text"], "%s step #%d" % (where, j + 1))
            icon = '<i class="fa-solid fa-%s"></i>' % attr(st["icon"]) if st.get("icon") else ""
            ref = '<p class="step-ref">%s</p>' % md(st["ref"]) if st.get("ref") else ""
            cards.append('<div class="step"><div class="step-head"><span class="step-num">%d</span>%s<h4>%s</h4></div>'
                         '<p>%s</p>%s</div>' % (j + 1, icon, md(st["title"]), md(st["text"]), ref))
        return '<div class="steps">\n%s\n</div>' % "\n".join(cards)
    raise ContentError("%s: unknown block (use lead, p, figures, or steps): %r" % (where, b))


def render_about(c):
    a = c.get("about") or {}
    out = []
    for i, b in enumerate(a.get("blocks") or []):
        out.append(render_about_block(b, "about.blocks #%d" % (i + 1)))
    if a.get("interests"):
        chips = []
        for it in a["interests"]:
            if isinstance(it, str):
                it = {"text": it}
            icon = '<i class="fa-solid fa-%s"></i> ' % attr(it["icon"]) if it.get("icon") else ""
            chips.append("<li>%s%s</li>" % (icon, md(it["text"])))
        out.append('<h3 class="sub-title">Research Interests</h3>')
        out.append('<ul class="chips">%s</ul>' % "".join(chips))
    if a.get("callout"):
        out.append('<div class="callout"><i class="fa-solid fa-comments"></i><p>%s</p></div>' % md(a["callout"]))
    return "\n".join(out)


def render_news(c):
    items = c.get("news") or []
    rows = []
    for i, n in enumerate(items):
        require(n, ["date", "text"], "news item #%d" % (i + 1))
        tag = '<span class="new">New</span>' if n.get("new") else ""
        icon = '<i class="fa-solid fa-%s news-icon"></i>' % attr(n["icon"]) if n.get("icon") else ""
        rows.append("<li><time>%s</time><p>%s%s%s</p></li>" % (md(n["date"]), tag, icon, md(n["text"])))
    visible = int(c.get("news_visible") or 6)
    return ('<ul class="news" id="newsList" data-visible="%d">\n%s\n</ul>\n'
            '<button class="more-button" id="newsToggle" type="button" hidden>Show all news '
            '<i class="fa-solid fa-chevron-down"></i></button>' % (visible, "\n".join(rows)))


def render_pub(p, me_re, badge_cls):
    badge = str(p["badge"]).strip()
    name, _, sub = badge.rpartition(" ")
    if not name:
        name, sub = sub, ""
    title = md(p["title"])
    title_url = p.get("url") or p.get("doi") or p.get("paper")
    if title_url:
        title = link(title_url, title)
    authors = md(p.get("authors"))
    if me_re:
        authors = me_re.sub(lambda m: '<b class="me">%s</b>' % m.group(0), authors)
    where = md(p.get("venue"))
    if p.get("status"):
        where += " <em>(%s)</em>" % md(p["status"])
    btns = buttons(p)
    year = str(p.get("year") or "")
    if not year:
        m = re.search(r"\b(19|20)\d{2}\b", badge + " " + str(p.get("venue") or ""))
        year = m.group(0) if m else ""
    return "\n".join([
        '<article class="pub" data-type="%s" data-year="%s">' % (attr(p["type"]), attr(year)),
        '  <div class="venue %s">%s<span>%s</span></div>' % (badge_cls, md(name), md(sub)),
        '  <div class="pub-body">',
        "    <h4>%s</h4>" % title,
        '    <p class="authors">%s</p>' % authors if authors else "",
        '    <p class="where">%s</p>' % where if where else "",
        '    <div class="links">%s</div>' % "".join(btns) if btns else "",
        "  </div>",
        "</article>",
    ])


def render_publications(c):
    pubs = c.get("publications") or []
    me = (c.get("site") or {}).get("me")
    me_re = re.compile(re.escape(me) + "†?") if me else None
    known = {g[0] for g in PUB_GROUPS}
    for i, p in enumerate(pubs):
        require(p, ["type", "badge", "title"], "publication #%d" % (i + 1))
        if p["type"] not in known:
            raise ContentError("publication #%d has unknown type %r (use one of: %s)"
                               % (i + 1, p["type"], ", ".join(sorted(known))))

    groups, filters = [], ['<button type="button" class="filter active" data-filter="all">All</button>']
    for key, heading, label, cls in PUB_GROUPS:
        members = [p for p in pubs if p["type"] == key]
        if not members:
            continue
        filters.append('<button type="button" class="filter" data-filter="%s">%s</button>' % (key, md(label)))
        groups.append('<div class="pub-group" data-type="%s">\n<h3 class="sub-title">%s</h3>\n%s\n</div>'
                      % (key, heading, "\n".join(render_pub(p, me_re, cls) for p in members)))

    note = '<p class="note">† denotes co-first authorship.</p>\n'
    toggle = ('<div class="view-toggle" role="group" aria-label="Group publications">'
              '<button type="button" class="active" data-view="type">By type</button>'
              '<button type="button" data-view="year">By year</button></div>')
    return (note + '<div class="filters-row"><div class="filters" role="group" aria-label="Filter publications">%s</div>%s</div>\n'
            % ("".join(filters), toggle)
            + '<div id="pubsByType">\n%s\n</div>' % "\n".join(groups))


def render_talks(c):
    rows = []
    for i, t in enumerate(c.get("talks") or []):
        require(t, ["title"], "talk #%d" % (i + 1))
        title = link(t["url"], md(t["title"])) if t.get("url") else "<strong>%s</strong>" % md(t["title"])
        extra = ""
        if t.get("tag"):
            extra += ' <span class="tag">%s</span>' % md(t["tag"])
        btns = buttons(t, "mini-link")
        if btns:
            extra += " " + " ".join(btns)
        desc = "<p>%s</p>" % md(t["desc"]) if t.get("desc") else ""
        rows.append("<li><time>%s</time><div>%s%s%s</div></li>" % (md(t.get("date")), title, extra, desc))
    return '<ul class="talks">\n%s\n</ul>' % "\n".join(rows)


def render_experience(c):
    out = []
    if c.get("experience"):
        items = []
        for e in c["experience"]:
            items.append('<li><span class="when">%s</span><h4>%s</h4><p>%s</p></li>'
                         % (md(e.get("when")), md(e.get("title")), md(e.get("where"))))
        out.append('<ol class="timeline">\n%s\n</ol>' % "\n".join(items))
    if c.get("research_experience"):
        cards = []
        for r in c["research_experience"]:
            title = link(r["url"], md(r["title"])) if r.get("url") else md(r["title"])
            bullets = "".join("<li>%s</li>" % md(b) for b in r.get("bullets") or [])
            cards.append('<div class="card"><h4>%s</h4><p class="card-meta">%s</p>%s</div>'
                         % (title, md(r.get("meta")), "<ul>%s</ul>" % bullets if bullets else ""))
        out.append('<h3 class="sub-title">Research Experience</h3>')
        out.append('<div class="cards">\n%s\n</div>' % "\n".join(cards))
    if c.get("teaching"):
        out.append('<h3 class="sub-title">Teaching Assistantships</h3>')
        out.append('<ul class="plain">%s</ul>' % "".join("<li>%s</li>" % md(t) for t in c["teaching"]))
    return "\n".join(out)


def render_service_list(items, badge_cls, where, default_role=""):
    rows = []
    for i, x in enumerate(items):
        require(x, ["abbr", "name"], "%s #%d" % (where, i + 1))
        role = x.get("role") or default_role
        role_html = '<span class="svc-role">%s</span> · ' % md(role) if role else ""
        rows.append('<li><div class="venue %s">%s<span>%s</span></div>'
                    '<p class="svc-line">%s<span class="svc-name">%s</span></p></li>'
                    % (badge_cls, md(x["abbr"]), md(x.get("years")), role_html, md(x["name"])))
    return '<ul class="svc">\n%s\n</ul>' % "\n".join(rows)


def render_service(c):
    s = c.get("service") or {}
    out = []
    if s.get("conference"):
        out.append('<h3 class="sub-title">Conferences &amp; Workshops</h3>')
        out.append(render_service_list(s["conference"], "conf", "service.conference"))
    if s.get("journals"):
        out.append('<h3 class="sub-title">Journals</h3>')
        out.append(render_service_list(s["journals"], "jour", "service.journals", "Reviewer"))
    if s.get("shadow"):
        out.append('<p class="svc-note"><span>Shadow Reviewer:</span> %s</p>'
                   % ", ".join(md(x) for x in s["shadow"]))
    return "\n".join(out)


def render_awards(c):
    out = []
    if c.get("awards"):
        rows = "".join("<li><time>%s</time><div>%s</div></li>" % (md(a.get("year")), md(a.get("text")))
                       for a in c["awards"])
        out.append('<ul class="awards">%s</ul>' % rows)
    if c.get("grants"):
        out.append('<h3 class="sub-title">Research Grants</h3>')
        cards = []
        for g in c["grants"]:
            cards.append('<div class="card grant"><h4>%s</h4><p class="card-meta">%s</p><p>%s</p></div>'
                         % (md(g.get("title")), md(g.get("meta")), md(g.get("text"))))
        out.append('<div class="cards">\n%s\n</div>' % "\n".join(cards))
    return "\n".join(out)


# (id, nav label, section title, renderer, yaml keys that make it non-empty)
SECTIONS = [
    ("about", "About", "About", render_about, ["about"]),
    ("news", "News", "News", render_news, ["news"]),
    ("publications", "Publications", "Publications", render_publications, ["publications"]),
    ("talks", "Talks", "Invited Talks, Presentations &amp; Posters", render_talks, ["talks"]),
    ("experience", "Experience", "Experience", render_experience, ["experience", "research_experience", "teaching"]),
    ("service", "Service", "Professional Service", render_service, ["service"]),
    ("awards", "Awards", "Awards &amp; Funding", render_awards, ["awards", "grants"]),
]


# --------------------------------------------------------------------------
def build(check_only=False):
    with CONTENT.open(encoding="utf-8") as f:
        try:
            c = yaml.safe_load(f) or {}
        except yaml.YAMLError as e:
            raise ContentError("content.yaml is not valid YAML:\n%s" % e)

    site = c.get("site") or {}
    p = c.get("profile") or {}
    profile_html = render_profile(p)

    nav, sections = [], []
    for sid, label, title, fn, keys in SECTIONS:
        if not any(c.get(k) for k in keys):
            continue
        nav.append('      <a href="#%s">%s</a>' % (sid, label))
        sections.append('    <section id="%s" class="section">\n<h2 class="section-title">%s</h2>\n%s\n    </section>'
                        % (sid, title, fn(c)))

    if check_only:
        return None

    url = site.get("url", "")
    same_as = [p[k] for k in ("scholar", "github", "linkedin", "orcid", "dblp", "twitter") if p.get(k)]
    jsonld = {"@context": "https://schema.org", "@type": "Person", "name": p["name"], "url": url}
    if p.get("role"):
        jsonld["jobTitle"] = p["role"]
    if p.get("org"):
        jsonld["affiliation"] = {"@type": "Organization", "name": p["org"]}
    if p.get("photo"):
        jsonld["image"] = url + p["photo"]
    if same_as:
        jsonld["sameAs"] = same_as

    visitors = ""
    if site.get("visitor_map"):
        visitors = ('      <div class="visitors"><script type="text/javascript" id="mapmyvisitors" '
                    'src="//mapmyvisitors.com/map.js?d=%s&amp;cl=ffffff&amp;w=250"></script></div>'
                    % attr(site["visitor_map"]))

    analytics = ""
    sc = site.get("statcounter") or {}
    if sc.get("project") and sc.get("security"):
        proj, sec = attr(sc["project"]), attr(sc["security"])
        analytics = (
            '<!-- Statcounter (invisible) -->\n'
            '<script>var sc_project=%s; var sc_invisible=1; var sc_security="%s";</script>\n'
            '<script src="https://www.statcounter.com/counter/counter.js" async></script>\n'
            '<noscript><img src="https://c.statcounter.com/%s/0/%s/1/" alt="" width="1" height="1" '
            'style="position:absolute;left:-9999px" referrerpolicy="no-referrer-when-downgrade" /></noscript>'
            % (proj, sec, proj, sec))
    elif sc.get("project") or sc.get("security"):
        raise ContentError("site.statcounter needs both `project` and `security`")

    now = datetime.datetime.now()
    values = {
        "name": attr(p["name"]),
        "description": attr(site.get("description", "")),
        "url": attr(url),
        "og_image": attr(url + p.get("photo", "")),
        "jsonld": json.dumps(jsonld, ensure_ascii=False, indent=2),
        "nav": "\n".join(nav),
        "profile": profile_html,
        "sections": "\n\n".join(sections),
        "visitors": visitors,
        "analytics": analytics,
        "year": str(now.year),
        "updated": now.strftime("%b %Y"),
        "version": now.strftime("%Y%m%d%H%M"),
    }
    out = TEMPLATE.read_text(encoding="utf-8")
    for k, v in values.items():
        out = out.replace("{{%s}}" % k, v)
    leftover = re.findall(r"\{\{\w+\}\}", out)
    if leftover:
        raise ContentError("template.html has unknown placeholders: %s" % ", ".join(sorted(set(leftover))))
    OUTPUT.write_text(out, encoding="utf-8")
    return OUTPUT


if __name__ == "__main__":
    check = "--check" in sys.argv
    try:
        result = build(check_only=check)
    except ContentError as e:
        sys.exit("Error: %s" % e)
    print("content.yaml OK" if check else "Built %s" % result.relative_to(ROOT))
