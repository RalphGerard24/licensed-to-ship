"""Builds the static blog from content/paper.md.

Run from anywhere:  python tools/build.py
Outputs index.html, chapter-1.html … chapter-5.html, references.html and
assets/refs.js into the project root. The paper text is copied verbatim;
only headings, lists, tables and citations are given structure.
"""
import html
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
LINES = (ROOT / "content" / "paper.md").read_text(encoding="utf-8").splitlines()

TITLE = "Intellectual Property Violations and Professional Ethics in Software Development"
SCENARIO = ("A Philippine software development company discovers that its developers have used "
            "unlicensed software, copied proprietary source code, and incorporated open-source "
            "libraries without complying with their licensing requirements to meet a project deadline.")
AUTHORS = ["Afable, Victor A.", "Calawod, Stephanie Niccole", "Collado, Brenan Williard M.",
           "Duenas, Ralph Gerard", "Ferrer, Jlhan Rosse P.", "Gabayno, Christopher M.",
           "Grijaldo, Jan Andrei Peter", "Singayan, Jechris Z.", "Urtola, Ron Russel L.",
           "Villacarlos, Paula Michelle N."]

CHAPTERS = [
    (1, "Introduction, Background, and Problem Statement",
     "Why licensing matters, the background of the case, and the five questions this study answers."),
    (2, "Related Concepts, Ethical Principles, and Applicable Laws",
     "Copyright, piracy, plagiarism and open-source licensing; the ACM and PCS codes; and the Philippine laws that apply."),
    (3, "Case Study Presentation and Analysis",
     "The three acts, the stakeholders, the ethical issues, and the social, economic and technological impact."),
    (4, "Proposed Solutions and Recommendations",
     "Containment, corrective measures for each violation, accountability, an implementation schedule, and release checks."),
    (5, "Conclusion and Lessons for Future IT Professionals",
     "What the case shows, six lessons for future IT professionals, and a final reflection."),
]

# The five research questions (Section 1.3) and the chapter that answers each.
QUESTIONS = [
    ("What intellectual property violations were committed in the case?",
     "Copyright infringement, software piracy, source code plagiarism, and open-source license violations.", 2),
    ("What Philippine laws, ethical principles, and professional responsibilities of IT practitioners apply?",
     "RA 8293 as amended by RA 10372, RA 10175, the ACM Code, and the PCS Code.", 2),
    ("Who are the stakeholders in the case, and what ethical issues arise from their actions?",
     "Developers, supervisors, management, the client, rights owners, open-source authors, and end users.", 3),
    ("What are the consequences of these violations?",
     "Social, economic, and technological impact.", 3),
    ("What ethical, legal, and practical solutions may be proposed to prevent similar violations?",
     "Containment, correction, accountability, and prevention.", 4),
]

# References, deduplicated from the paper's list. URLs are the ones written in each entry's text.
REFS = [
    ("abscbn", "ABS-CBN News. (2022, July 16). When is plagiarism punishable by law—a lawyer specializing on copyright tells us.",
     ["https://news.abs-cbn.com/ancx/culture/spotlight/07/16/22/when-is-plagiarism-punishable-by-lawa-lawyer-tells-us"]),
    ("acm-plag", "Association for Computing Machinery. (n.d.). ACM policy on plagiarism, misrepresentation, and falsification.",
     ["https://www.acm.org/publications/policies/plagiarism"]),
    ("acm", "Association for Computing Machinery. (2018). ACM code of ethics and professional conduct.",
     ["https://www.acm.org/code-of-ethics", "https://www.acm.org/binaries/content/assets/about/acm-code-of-ethics-booklet.pdf"]),
    ("blackduck", "Black Duck. (2026). 2026 open source security and risk analysis report.",
     ["https://www.blackduck.com/resources/analyst-reports/open-source-security-risk-analysis.html"]),
    ("cotton", "Cotton, B. (n.d.). What is copyleft? Opensource.com.",
     ["https://opensource.com/resources/what-is-copyleft"]),
    ("disini", "Disini v. Secretary of Justice, G.R. No. 203335 (Phil. 2014).",
     ["https://www.icj.org/wp-content/uploads/2014/02/Philippines-Cybercrime-Prevention-Act-Supreme-Court-decision-2014-eng.pdf"]),
    ("fsf", "Free Software Foundation. (n.d.). What is copyleft? GNU Project.",
     ["https://www.gnu.org/licenses/copyleft.en.html"]),
    ("golubev", "Golubev, Y., Eliseeva, M., Povarov, N., & Bryksin, T. (2020). A study of potential code borrowing and license violations in Java projects on GitHub. Proceedings of the 17th International Conference on Mining Software Repositories, 54–64.",
     ["https://doi.org/10.1145/3379597.3387455"]),
    ("ipophl", "Intellectual Property Office of the Philippines. (n.d.). How to perform and play songs in public the legal way.",
     ["https://ipophil.gov.ph/?p=5305"]),
    ("malaya", "Malaya Business Insight. (2023, November 22). BSA cautions against use of unlicensed design software.",
     ["https://malaya.com.ph/business-news/bsa-cautions-against-use-of-unlicensed-design-software"]),
    ("osi-faq", "Open Source Initiative. (n.d.-a). Frequently answered questions.", ["https://opensource.org/faq"]),
    ("osi-mit", "Open Source Initiative. (n.d.-b). The MIT license.", ["https://opensource.org/license/mit"]),
    ("osi-osd", "Open Source Initiative. (n.d.). The open source definition.", ["https://opensource.org/osd"]),
    ("pcs", "Philippine Computer Society. (2017). Application for individual membership form 1 [Form that includes the Code of Ethics of the Filipino Computing and Information Technology Professional].",
     ["https://www.philippinecomputersociety.org/wp-content/uploads/2017/06/PCS-Application-for-Individual-Membership-Form-1-To-be-filled-up-by-individual-s.2017.doc"]),
    ("ra8293", "Republic Act No. 8293. (1997). An act prescribing the Intellectual Property Code and establishing the Intellectual Property Office, providing for its powers and functions, and for other purposes (Intellectual Property Code of the Philippines).",
     ["https://www.wipo.int/wipolex/es/text/129342", "https://www.wipo.int/wipolex/en/legislation/details/18399",
      "https://elibrary.judiciary.gov.ph/thebookshelf/showdocs/2/4371"]),
    ("ra10175", "Republic Act No. 10175. (2012). Cybercrime Prevention Act of 2012. WIPO Lex.",
     ["https://www.wipo.int/wipolex/en/legislation/details/12951"]),
    ("ra10372", "Republic Act No. 10372. (2013). An act amending certain provisions of Republic Act No. 8293. Senate of the Philippines.",
     ["https://issuances-library.senate.gov.ph/legislative-issuance/republic-act-no-10372", "https://www.wipo.int/wipolex/en/legislation/details/12953"]),
    ("revenera", "Revenera. (n.d.). Software piracy.", ["https://revenera.com/software-monetization/glossary/software-piracy"]),
    ("spdx", "SPDX Project. (n.d.). Handling license info.", ["https://spdx.dev/learn/handling-license-info/"]),
    ("stevenson", "Stevenson, C., & Lee, V. (2024, March 5). Wake-up call for open source users: French court awards damages for GPL violations in Entr’Ouvert v. Orange. DLA Piper.",
     ["https://dlapiper.com/insights/publications/2024/03/wakeup-call-for-open-source-users-french-court-awards-damages-for-gpl-violations"]),
    ("thales", "Thales. (n.d.). Software piracy: What it is and how to protect from it.",
     ["https://cpl.thalesgroup.com/software-monetization/software-licensing-basics/software-piracy"]),
    ("wipo-a", "World Intellectual Property Organization. (n.d.-a). What is intellectual property?", ["https://www.wipo.int/about-ip/en/"]),
    ("wipo-b", "World Intellectual Property Organization. (n.d.-b). Frequently asked questions: Copyright.",
     ["https://www.wipo.int/en/web/copyright/faq-copyright"]),
    ("wipo-2020", "World Intellectual Property Organization. (2020). What is intellectual property? (WIPO Publication No. 450).",
     ["https://tind.wipo.int/record/42176/files/wipo_pub_450_2020.pdf"]),
]
REF_IDS = {r[0] for r in REFS}

# Margin notes, keyed by the section id they sit beside. Text is drawn from the paper.
NOTES = {
    "s-1-1": [
        ("stat", "68", "%", "of 947 commercial codebases audited contained license conflicts, up from 56% the year before.", "blackduck"),
        ("stat", "9.4", "%", "of examined code blocks in popular Java projects on GitHub could potentially violate their original licenses.", "golubev"),
        ("law", "RA 8293 · as amended by RA 10372", "Computer programs are protected by copyright",
         "Unauthorized reproduction or distribution of software may give rise to legal liability."),
    ],
    "s-1-2": [("law", "Proposed scenario", "Not a real company",
               "The case is a proposed realistic scenario and does not refer to any actual company.")],
    "s-2-1-1": [
        ("law", "RA 8293 · Sec. 172.1", "Computer programs are protected works",
         "Listed among the literary and artistic works protected by copyright."),
        ("law", "RA 8293 · Sec. 175", "Ideas are not protected",
         "Ideas, procedures, systems, methods of operation, and concepts are excluded."),
    ],
    "s-2-1-4": [("law", "Two license families", "Copyleft and permissive",
                 "Copyleft licenses pass the same rights on to derivative works; permissive licenses do not.")],
    "s-2-2-2": [("law", "ACM Code · 1.3 · 1.5 · 2.3", "Honest, respectful, rule-aware",
                 "Be honest and trustworthy, respect the work behind creative works, and know and respect existing rules.")],
    "s-2-2-3": [("law", "PCS Code of Ethics", "Abide by IP laws",
                 "Comply with and strictly abide by the intellectual property laws, patent laws, and other laws relevant to computing.")],
    "s-2-3-1": [("law", "RA 8293 · Sec. 177", "Economic rights",
                 "The owner may authorize or prevent reproduction of the work or a substantial portion of it.")],
    "s-2-3-2": [("penalty",)],
    "s-2-3-3": [("law", "RA 10175 · Sec. 6", "One degree higher",
                 "Crimes committed through ICT carry a penalty one degree higher. The paper presents this as a possible added exposure, not a settled rule.")],
    "s-3-presentation-of-the-case": [("law", "Proposed scenario", "Not a real company",
                                      "The case is a proposed realistic scenario and does not refer to any actual company.")],
    "s-3-economic-impact": [("stat", "500,000", "€", "in compensatory damages ordered against Orange for violating an open-source license (Paris, 2024).", "stevenson")],
    "s-3-technological-impact": [
        ("stat", "68", "%", "of commercial codebases in a 2026 audit had license conflicts.", "blackduck"),
        ("law", "BSA · 2023", "A public-safety risk",
         "Unlicensed design software in public works projects poses a significant risk to public safety."),
    ],
    "s-4-1": [("law", "RA 8293 · Secs. 172, 177", "Rights reserved to owners",
               "Reproduction, adaptation, and distribution rights belong to copyright owners, subject to statutory limits.")],
    "s-4-2": [("law", "MIT License", "Keep the notice",
               "Requires retention of its copyright and permission notices.")],
    "s-4-3": [
        ("law", "SPDX identifiers", "Records, not permission",
         "They standardize license records but do not replace license obligations or establish ownership."),
        ("law", "ACM Code · 1.3 · 1.5 · 2.4 · 3.4", "Honesty, respect, review, leadership",
         "Honesty, respect for creators, professional review, and responsible organizational leadership."),
    ],
    "s-4-5": [("law", "Release gate", "Unknown means blocked",
               "An unknown license or unresolved ownership claim should block the affected release until reviewed.")],
    "s-5-1": [("law", "RA 8293", "Authorization first",
               "Developers and organizations must obtain proper authorization before using protected software and source code.")],
}

ICON = {
    "arrow": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 17 17 7M9 7h8v8"/></svg>',
    "right": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
    "left": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M19 12H5M11 6l-6 6 6 6"/></svg>',
    "list": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h10"/></svg>',
}


# ---------------------------------------------------------------- inline text

def unescape_md(s):
    return re.sub(r"\\(.)", r"\1", s)


CITE_RE = re.compile(r"\(([^()]*?(?:(?:19|20)\d{2}\b|n\.d\.)[^()]*)\)")


def ref_key(part, before):
    p = part.lower()
    ctx = (before[-60:] + " " + part).lower()
    def has(*words):
        return any(w in p for w in words)
    if has("black duck"): return "blackduck"
    if has("golubev"): return "golubev"
    if has("abs-cbn"): return "abscbn"
    if has("ipophl", "intellectual property office"): return "ipophl"
    if has("wipo", "world intellectual"):
        if "n.d.-a" in p: return "wipo-a"
        if "n.d.-b" in p: return "wipo-b"
        return "wipo-2020"
    if has("10372"): return "ra10372"
    if has("10175"): return "ra10175"
    if has("8293"): return "ra8293"
    if has("acm", "association for computing"):
        return "acm-plag" if "n.d." in p else "acm"
    if has("revenera"): return "revenera"
    if has("thales"): return "thales"
    if has("cotton"): return "cotton"
    if has("free software"): return "fsf"
    if has("spdx"): return "spdx"
    if has("malaya"): return "malaya"
    if has("stevenson"): return "stevenson"
    if has("osi", "open source initiative"):
        if "n.d.-a" in p: return "osi-faq"
        if "n.d.-b" in p: return "osi-mit"
        return "osi-osd"
    if has("pcs", "philippine computer"): return "pcs"
    # Bare year: resolve from the words just before the parenthesis.
    for key, words in (("disini", ["disini"]), ("abscbn", ["abs-cbn"]), ("ra8293", ["8293"])):
        if any(w in ctx for w in words):
            return key
    return None


def emph(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\*\w])\*(?!\s)(.+?)(?<!\s)\*(?![\*\w])", r"<em>\1</em>", s)
    return s


def fmt(s, cites=True):
    s = unescape_md(s).strip()
    if not cites:
        return emph(s)
    out, last = [], 0
    for m in CITE_RE.finditer(s):
        parts = [p.strip() for p in m.group(1).split(";")]
        keys = [ref_key(p, s[:m.start()]) for p in parts]
        if not any(keys):
            continue
        out.append(emph(s[last:m.start()]))
        chips = []
        for p, k in zip(parts, keys):
            label = html.escape(p, quote=False)
            if k:
                chips.append(f'<a class="cite" href="references.html#ref-{k}" data-ref="{k}">{label}</a>')
            else:
                chips.append(label)
        out.append('<span class="cites">' + "".join(chips) + "</span>")
        last = m.end()
    out.append(emph(s[last:]))
    return "".join(out)


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


# ---------------------------------------------------------------- blocks

def chapter_lines(n):
    starts = [i for i, l in enumerate(LINES) if l.startswith("**CHAPTER ")]
    end_refs = next(i for i, l in enumerate(LINES) if l.startswith("**References:**"))
    start = starts[n - 1] + 2  # skip CHAPTER n and its title line
    end = starts[n] if n < len(starts) else end_refs
    return LINES[start:end]


def parse(lines, chap):
    blocks, i = [], 0
    while i < len(lines):
        raw = lines[i]
        s = unescape_md(raw).strip()
        if not s or re.fullmatch(r"#+\s*", s):
            i += 1
            continue
        if s.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            blocks.append(("table", rows))
            continue
        m = re.match(r"^(#+)\s*(.*)$", s)
        hashes = len(m.group(1)) if m else 0
        text = m.group(2).strip() if m else s
        whole_bold = re.fullmatch(r"\*\*(.+?)\*\*", text)
        if m or whole_bold:
            t = re.sub(r"\*\*", "", text).strip()
            n3 = re.match(r"^(\d+\.\d+\.\d+)\s+(.*)$", t)
            n2 = re.match(r"^(\d+\.\d+)\s+(.*)$", t)
            if n3:
                blocks.append(("h3", n3.group(1), n3.group(2)))
            elif n2:
                blocks.append(("h2", n2.group(1), n2.group(2)))
            else:
                level = "h2" if (chap == 3 and hashes == 3) or (chap != 3 and hashes <= 2 and hashes) else "h3"
                blocks.append((level, "", t))
            i += 1
            continue
        if chap == 5 and re.match(r"^\d\.\s+[A-Z][^.]{5,70}$", s):
            num, t = s.split(".", 1)
            blocks.append(("h3", num, t.strip()))
            i += 1
            continue
        if re.match(r"^(\s*)(\d+\.|\*)\s+", unescape_md(raw)):
            items = []
            while i < len(lines) and re.match(r"^(\s*)(\d+\.|\*)\s+", unescape_md(lines[i])):
                lm = re.match(r"^(\s*)(\d+\.|\*)\s+(.*)$", unescape_md(lines[i]))
                depth = 1 if len(lm.group(1)) >= 2 else 0
                ordered = lm.group(2) != "*"
                if depth and items:
                    items[-1]["sub"].append(lm.group(3))
                else:
                    items.append({"text": lm.group(3), "sub": [], "ordered": ordered})
                i += 1
            blocks.append(("list", items))
            continue
        if re.match(r"^Table \d+\.", s):
            blocks.append(("caption", s))
            i += 1
            continue
        blocks.append(("p", raw))
        i += 1
    return blocks


def render_table(rows, caption=None):
    head = "".join(f"<th scope=\"col\">{fmt(c)}</th>" for c in rows[0])
    body = "".join("<tr>" + "".join(f"<td>{fmt(c)}</td>" for c in r) + "</tr>" for r in rows[1:])
    cap = f"<caption>{fmt(caption)}</caption>" if caption else ""
    return (f'<div class="table-wrap" tabindex="0" role="region" aria-label="{html.escape(caption or "Table")}">'
            f"<table>{cap}<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>")


def render_note(note):
    kind = note[0]
    if kind == "stat":
        _, value, unit, label, ref = note
        num = value.replace(",", "")
        pre = unit if unit == "€" else ""
        post = unit if unit != "€" else ""
        return (f'<aside class="note glass" data-reveal><p class="stat"><span class="stat-pre">{pre}</span>'
                f'<span class="stat-num" data-count="{num}">{value}</span><span class="stat-unit">{post}</span></p>'
                f'<p class="note-body">{html.escape(label)}</p>'
                f'<p class="note-src"><a class="cite" href="references.html#ref-{ref}" data-ref="{ref}">Source</a></p></aside>')
    if kind == "penalty":
        return ('<aside class="note glass penalty" data-reveal data-penalty>'
                '<p class="note-sec">RA 8293 · Sec. 217</p><p class="note-title">Penalty by offense</p>'
                '<div class="seg" role="radiogroup" aria-label="Offense">'
                '<span class="seg-thumb" aria-hidden="true"></span>'
                '<button type="button" role="radio" aria-checked="true" data-i="0">First</button>'
                '<button type="button" role="radio" aria-checked="false" data-i="1">Second</button>'
                '<button type="button" role="radio" aria-checked="false" data-i="2">Third+</button></div>'
                '<dl class="penalty-out" aria-live="polite"><div><dt>Imprisonment</dt><dd data-f="0">1 year to 3 years</dd></div>'
                '<div><dt>Fine</dt><dd data-f="1">₱50,000 to ₱150,000</dd></div></dl></aside>')
    _, sec, title, body = note
    return (f'<aside class="note glass" data-reveal><p class="note-sec">{html.escape(sec)}</p>'
            f'<p class="note-title">{html.escape(title)}</p><p class="note-body">{html.escape(body)}</p></aside>')


def render_chapter_body(n, blocks):
    """Groups blocks into chunks (one per heading) so margin notes sit beside their section."""
    chunks, cur = [], {"id": f"s-{n}-intro", "head": None, "blocks": []}
    for b in blocks:
        if b[0] in ("h2", "h3"):
            if cur["head"] or cur["blocks"]:
                chunks.append(cur)
            num = b[1]
            sid = f"s-{num.replace('.', '-')}" if num and "." in num else (
                f"s-{n}-lesson-{num}" if num else f"s-{n}-{slug(b[2])}")
            cur = {"id": sid, "head": b, "blocks": []}
        else:
            cur["blocks"].append(b)
    chunks.append(cur)

    rail, out = [], []
    for c in chunks:
        parts = []
        h = c["head"]
        if h:
            lvl, num, text = h
            num_html = f'<span class="sec-num">{num}</span>' if num else ""
            parts.append(f'<{lvl} class="sec-head">{num_html}<span>{fmt(text, cites=False)}</span></{lvl}>')
            rail.append((c["id"], lvl, num, text))
        caption = None
        for b in c["blocks"]:
            if b[0] == "p":
                parts.append(f"<p>{fmt(b[1])}</p>")
            elif b[0] == "caption":
                caption = b[1]
            elif b[0] == "table":
                parts.append(render_table(b[1], caption))
                caption = None
            elif b[0] == "list":
                ordered = b[1][0]["ordered"]
                tag = "ol" if ordered else "ul"
                lis = []
                for it in b[1]:
                    sub = ""
                    if it["sub"]:
                        sub = '<ol class="sub" type="a">' + "".join(f"<li>{fmt(x)}</li>" for x in it["sub"]) + "</ol>"
                    lis.append(f"<li>{fmt(it['text'])}{sub}</li>")
                parts.append(f'<{tag} class="list">{"".join(lis)}</{tag}>')
        notes = NOTES.get(c["id"], [])
        if notes:
            parts.append(f'<div class="callouts n{len(notes)}">' + "".join(render_note(x) for x in notes) + "</div>")
        inner = "".join(parts)
        if h:
            inner = inner.replace(f'<{h[0]} class="sec-head">', f'<{h[0]} class="sec-head" id="{c["id"]}-h">', 1)
            out.append(f'<section class="chunk" id="{c["id"]}" aria-labelledby="{c["id"]}-h">{inner}</section>')
        else:
            out.append(f'<section class="chunk" id="{c["id"]}">{inner}</section>')
    return "".join(out), rail


def words_in(blocks):
    n = 0
    for b in blocks:
        if b[0] == "p":
            n += len(b[1].split())
        elif b[0] == "table":
            n += sum(len(" ".join(r).split()) for r in b[1])
        elif b[0] == "list":
            n += sum(len(it["text"].split()) + sum(len(x.split()) for x in it["sub"]) for it in b[1])
    return n


# ---------------------------------------------------------------- page shell

def nav(current=None):
    def link(href, label, key):
        cur = ' aria-current="page"' if key == current else ""
        return f'<a class="nav-pill" href="{href}"{cur}>{label}</a>'
    return ('<header class="site-nav"><a class="brand" href="index.html" aria-label="Home">'
            '<span class="brand-mark" aria-hidden="true"><svg viewBox="0 0 64 64" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path stroke-width="4.5" d="M21 21 11 32l10 11M43 21l10 11-10 11"/><path stroke-width="5" d="m26 33 5 5 9-12"/></svg></span><span>Licensed to Ship</span></a>'
            '<nav aria-label="Site">' + link("index.html#check", "Check", "check")
            + link("index.html#pledge", "Pledge", "pledge")
            + link("index.html#research", "Research", "research")
            + link("references.html", "References", "refs") + "</nav></header>")


def page(title, body, desc, body_class=""):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<meta name="theme-color" content="#03050d">
<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<link rel="preload" href="assets/fonts/manrope-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="assets/fonts/onest-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="assets/styles.css">
<script>document.documentElement.classList.add("js")</script>
<script src="assets/refs.js" defer></script>
<script src="assets/app.js" defer></script>
</head>
<body class="{body_class}">
<a class="skip" href="#main">Skip to content</a>
<div class="sky" aria-hidden="true"><div class="horizon"></div></div>
{{nav_placeholder}}
{body}
<footer class="site-foot"><p>{html.escape(TITLE)}</p><p>SPIC Final Project · Submitted 12/17/2026 · A proposed realistic scenario; no actual company is described.</p></footer>
<div class="cite-pop glass" role="dialog" aria-modal="false" hidden></div>
</body>
</html>
"""


def write(name, content, current=None):
    (ROOT / name).write_text(content.replace("{nav_placeholder}", nav(current)), encoding="utf-8")


def split_words(text):
    return " ".join(f'<span class="w" style="--i:{i}">{html.escape(w)}</span>' for i, w in enumerate(text.split()))


# ---------------------------------------------------------------- covers

LESSONS = ["Respect Intellectual Property Rights", "Understand Software Licensing Requirements",
           "Practice Honesty and Academic and Professional Integrity", "Never Sacrifice Ethics for Project Deadlines",
           "Take Responsibility for Professional Decisions", "Promote Accountability and Continuous Learning"]
STAKEHOLDERS = ["Developers", "Supervisors", "Management", "Client", "Rights owners", "Open-source authors", "End users"]
SCHEDULE = [("Days 1–2", "Release hold", 0.16), ("Days 3–7", "Inventory and license findings", 0.42),
            ("Days 8–30", "Corrected, tested builds", 0.78), ("Ongoing", "Training and audits", 1.0)]


def cover(n):
    """Each chapter's cover is a glass widget drawn from that chapter's own content."""
    if n == 1:
        inner = ('<div class="cv-ring" style="--v:.68"><svg viewBox="0 0 120 120"><circle class="ring-bg" cx="60" cy="60" r="52"/>'
                 '<circle class="ring-fg" cx="60" cy="60" r="52" pathLength="100"/></svg>'
                 '<span class="ring-num"><b data-count="68">68</b><i>%</i></span></div>'
                 '<p class="cv-cap">of 947 commercial codebases had license conflicts</p><p class="cv-src">Black Duck, 2026</p>')
    elif n == 2:
        chips = "".join(f'<span style="--i:{i}">{c}</span>' for i, c in enumerate(["RA 8293", "RA 10372", "RA 10175", "ACM Code", "PCS Code"]))
        inner = (f'<p class="cv-law"><span class="cv-sect">§</span>172.1</p>'
                 f'<p class="cv-cap">Computer programs are protected works</p><p class="cv-chips">{chips}</p>')
    elif n == 3:
        nodes = "".join(f'<li style="--i:{i}"><span>{s}</span></li>' for i, s in enumerate(STAKEHOLDERS))
        inner = (f'<div class="cv-orbit"><ol>{nodes}</ol><p class="orbit-core"><b>7</b>stakeholders</p></div>')
    elif n == 4:
        rows = "".join(f'<li style="--w:{w};--i:{i}"><span class="tl-when">{a}</span><span class="tl-bar"><i></i></span>'
                       f'<span class="tl-what">{b}</span></li>' for i, (a, b, w) in enumerate(SCHEDULE))
        inner = f'<ol class="cv-timeline">{rows}</ol>'
    else:
        items = "".join(f'<li style="--i:{i}"><span class="ls-n">{i + 1}</span>{t}</li>' for i, t in enumerate(LESSONS))
        inner = f'<ol class="cv-lessons">{items}</ol>'
    return f'<div class="cover c{n}" aria-hidden="true" style="view-transition-name: cover-{n}"><div class="cv-inner">{inner}</div></div>'


# ---------------------------------------------------------------- chapters

def build_chapters():
    meta = []
    for n, title, summary in CHAPTERS:
        blocks = parse(chapter_lines(n), n)
        _, rail = render_chapter_body(n, blocks)
        minutes = max(1, round(words_in(blocks) / 220))
        meta.append((n, title, summary, minutes, rail))

    for idx, (n, title, summary, minutes, rail) in enumerate(meta):
        blocks = parse(chapter_lines(n), n)
        body_html, _ = render_chapter_body(n, blocks)
        rail_items = "".join(
            f'<li class="rail-{lvl}"><a href="#{sid}" data-spy="{sid}">'
            f'<span class="rail-num">{num or ""}</span><span class="rail-text">{fmt(text, cites=False)}</span></a></li>'
            for sid, lvl, num, text in rail)
        current_attr = ' aria-current="page"'
        chapter_switch = "".join(
            f'<a href="chapter-{m}.html"{current_attr if m == n else ""}>Chapter {m}</a>' for m, *_ in meta)
        if idx > 0:
            p = meta[idx - 1]
            prev_card = (f'<a class="pager glass" href="chapter-{p[0]}.html" rel="prev"><span class="pager-dir">'
                         f'<span class="round">{ICON["left"]}</span>Previous chapter</span>'
                         f'<span class="pager-title">{p[1]}</span></a>')
        else:
            prev_card = (f'<a class="pager glass" href="index.html" rel="prev"><span class="pager-dir">'
                         f'<span class="round">{ICON["left"]}</span>Back to the campaign</span>'
                         f'<span class="pager-title">A deadline is not a license</span></a>')
        if idx < len(meta) - 1:
            q = meta[idx + 1]
            next_card = (f'<a class="pager glass next" href="chapter-{q[0]}.html" rel="next"><span class="pager-dir">'
                         f'Next chapter<span class="round blue">{ICON["right"]}</span></span>'
                         f'<span class="pager-title">{q[1]}</span></a>')
        else:
            next_card = (f'<a class="pager glass next" href="references.html" rel="next"><span class="pager-dir">'
                         f'Sources<span class="round blue">{ICON["right"]}</span></span>'
                         f'<span class="pager-title">References</span></a>')

        body = f"""
<main id="main" class="article" data-chapter="{n}" data-title="{html.escape(title)}">
  <span class="read-progress" aria-hidden="true"></span>
  <header class="article-head">
    <nav class="chapter-switch" aria-label="Chapters">{chapter_switch}</nav>
    <h1 class="article-title" style="view-transition-name: title-{n}">{split_words(title)}</h1>
    <p class="article-meta">Chapter {n} of 5<span aria-hidden="true">·</span>{minutes} min read<span aria-hidden="true">·</span>{len(AUTHORS)} authors</p>
  </header>
  <figure class="article-cover">{cover(n)}</figure>
  <div class="mobile-bar glass">
    <button class="mobile-bar-btn" type="button" aria-expanded="false" aria-controls="rail">{ICON["list"]}<span class="mobile-bar-label">On this page</span></button>
    <span class="mobile-progress" aria-hidden="true"></span>
  </div>
  <div class="article-grid">
    <nav class="rail" id="rail" aria-label="On this page">
      <p class="rail-head">On this page</p>
      <span class="rail-thumb" aria-hidden="true"></span>
      <ol>{rail_items}</ol>
    </nav>
    <div class="article-body">{body_html}
      <nav class="pagers" aria-label="Chapter navigation">{prev_card}{next_card}</nav>
    </div>
  </div>
</main>"""
        write(f"chapter-{n}.html", page(f"{title} · IP & Ethics in Software", body, summary, "is-article"))
    return meta


# ---------------------------------------------------------------- home

def card(n, t, s, mins, r, featured=False):
    cls = "card featured" if featured else "card"
    return f"""
      <li><a class="{cls}" href="chapter-{n}.html" data-chapter-link="{n}" data-reveal>
        {cover(n)}
        <span class="card-body">
          <span class="card-title" style="view-transition-name: title-{n}">{t}</span>
          <span class="card-sum">{s}</span>
          <span class="card-meta"><span>Chapter {n}</span><span aria-hidden="true">·</span><span>{mins} min read</span>
            <span class="resume" hidden>Continue reading</span>
            <span class="round blue card-go">{ICON["arrow"]}</span></span>
        </span></a></li>"""


def build_home(meta):
    """The campaign: built from the paper's findings, with the full paper behind it as 'Read the research'."""
    X = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>'
    CHECK = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg>'
    TURN = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12a8 8 0 0 1 14-5.3M20 12a8 8 0 0 1-14 5.3"/><path d="M18 3v4h-4M6 21v-4h4"/></svg>'
    PLUS = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>'

    def cite(k, label):
        return f'<a class="cite" href="references.html#ref-{k}" data-ref="{k}">{label}</a>'

    shortcuts = [
        ("Install the tool without a license", "It was faster than waiting for procurement.",
         "Software piracy", "Using software without a valid license, just to save time or money, is still unauthorized use. Unlicensed copies often cannot be patched and may carry malware.",
         "RA 8293 · Secs. 172.1, 177, 217"),
        ("Copy the code you found", "Someone already solved it. Why write it again?",
         "Copyright infringement and plagiarism", "Reproducing proprietary code without the owner's permission can lead to civil and criminal liability. Presenting it as your own work is plagiarism.",
         "RA 8293 · Secs. 177, 216, 217"),
        ("Add the library, skip the license", "It's open source. It's free, right?",
         "Open-source license violation", "Open source is not the same as no rules. Ignoring conditions such as attribution or source code disclosure takes the use beyond what the owner allowed.",
         "RA 8293 · Sec. 177 + the license terms"),
    ]
    shortcut_html = "".join(f"""
      <li class="flip" data-reveal>
        <button class="flip-btn" type="button" aria-pressed="false">
          <span class="flip-face front glass">
            <span class="flip-n">{i}</span>
            <span class="flip-title">{a}</span>
            <span class="flip-sub">“{b}”</span>
            <span class="flip-hint">{TURN}See what it really is</span>
          </span>
          <span class="flip-face back">
            <span class="flip-kicker">{X}What it really is</span>
            <span class="flip-title">{c}</span>
            <span class="flip-body">{d}</span>
            <span class="flip-law">{e}</span>
          </span>
        </button>
      </li>""" for i, (a, b, c, d, e) in enumerate(shortcuts, 1))

    myths = [
        ("It's open source, so it's free to use.",
         "Open source is not the same as no rules. The code is still protected by copyright, and the license is what gives others permission to use it.", "Chapter 2.1.4"),
        ("It's public on the internet, so I can copy it.",
         "The fact that code can be copied easily, or is publicly visible, does not transfer any right to the person who copies it.", "Chapter 3"),
        ("I renamed the variables, so now it's mine.",
         "Renaming variables or adding a citation does not establish permission to reuse protected code.", "Chapter 4.2"),
        ("We'll buy the license after we ship.",
         "Purchasing a license now should not be assumed to resolve earlier unauthorized use.", "Chapter 4.2"),
        ("Plagiarism isn't a crime in the Philippines.",
         "Plagiarism is not a separate crime, but it becomes punishable when it amounts to copyright infringement.", "Chapter 2.3.3"),
        ("Only the developer who copied it is liable.",
         "Section 217 also reaches anyone who aids or abets the infringement, and supervisors and management share accountability.", "Chapters 2.3.2 and 3"),
        ("The deadline left us no choice.",
         "A deadline that cannot be met lawfully should be raised with supervisors so that the schedule, scope, or resources can be adjusted.", "Chapter 3"),
    ]
    myth_html = "".join(f"""
      <li class="myth" data-reveal>
        <button class="myth-q" type="button" aria-expanded="false" aria-controls="myth-{i}">
          <span class="myth-tag">Myth</span><span class="myth-text">“{q}”</span><span class="myth-icon">{PLUS}</span>
        </button>
        <div class="myth-a" id="myth-{i}" role="region"><div><p><span class="myth-tag fact">Reality</span>{a}</p><p class="myth-src">{s}</p></div></div>
      </li>""" for i, (q, a, s) in enumerate(myths, 1))

    stakeholders = [
        ("Developers", "Installed the unlicensed software, copied the code, and added the libraries", "Disciplinary action, legal liability, and loss of professional reputation"),
        ("Supervisors and project managers", "Set and monitored the schedule; responsible for reviewing the work of the team", "Accountability for weak supervision and unrealistic planning"),
        ("Company management", "Provides licenses, budget, and policies on software and code use", "Legal claims, financial penalties, cost of rework, and loss of clients"),
        ("Client", "Receives and uses the finished system", "Delays, disrupted operations, and risk of using a system it cannot lawfully use"),
        ("Owners of the software and source code", "Hold the rights to the materials used", "Loss of income, recognition, and control over their work"),
        ("Open-source authors and community", "Share code under specific license terms", "Lack of attribution and weakened trust in code sharing"),
        ("End users", "Use the services that rely on the system", "Exposure to security weaknesses and interrupted service"),
    ]
    sh_tabs = "".join(f'<button type="button" role="tab" id="sh-tab-{i}" aria-controls="sh-panel" aria-selected="{"true" if i == 0 else "false"}" '
                      f'tabindex="{0 if i == 0 else -1}" data-role="{html.escape(r)}" data-effect="{html.escape(e)}">{html.escape(n)}</button>'
                      for i, (n, r, e) in enumerate(stakeholders))
    n0, r0, e0 = stakeholders[0]

    checks = [
        "Every tool we use has a valid license covering commercial use, user or device limits, and an active subscription.",
        "We know where every copied snippet came from, and we either have written permission or wrote it ourselves.",
        "The exact license and version of every open-source library is recorded.",
        "Required notices are kept, such as the MIT License's copyright and permission notices.",
        "Direct and transitive dependencies are listed in a component register or software bill of materials.",
        "Code review checks origin, authorization, attribution, and license compatibility.",
        "Our estimate includes time and budget for compliance work.",
        "Nothing in this release has an unknown license or an unresolved ownership claim.",
    ]
    check_html = "".join(f'<li><label class="check"><input type="checkbox" data-check="{i}"><span class="box">{CHECK}</span>'
                         f'<span class="check-text">{html.escape(c)}</span></label></li>' for i, c in enumerate(checks))

    pledges = [
        ("Respect intellectual property rights", "I will make sure I have permission before I use someone else's software, code, or creative work."),
        ("Understand software licensing", "I will read and follow the license of every tool and library I build with."),
        ("Practice honesty and integrity", "I will credit the creators of the work I build on and never present it as my own."),
        ("Never sacrifice ethics for a deadline", "When a deadline can't be met lawfully, I will raise it instead of taking a shortcut."),
        ("Take responsibility", "I will weigh how my technical decisions affect clients, creators, and end users."),
        ("Keep learning", "I will stay informed about IP law, licensing, and professional codes of conduct."),
    ]
    pledge_html = "".join(f'<li><label class="check pledge-item"><input type="checkbox" data-pledge="{i}"><span class="box">{CHECK}</span>'
                          f'<span class="check-text"><b>{html.escape(t)}</b>{html.escape(b)}</span></label></li>' for i, (t, b) in enumerate(pledges))

    first, rest = meta[0], meta[1:]
    research = card(*first, featured=True) + "".join(card(*m) for m in rest)
    authors = "".join(f"<li>{html.escape(a)}</li>" for a in AUTHORS)

    body = f"""
<main id="main" class="home campaign">
  <section class="hero" aria-labelledby="hero-title">
    <div class="float-widgets" aria-hidden="true">
      <div class="fw fw-a glass" data-depth="18"><span class="fw-ring" style="--v:.68"></span><span><b>68%</b>of audited codebases had license conflicts</span></div>
      <div class="fw fw-b glass" data-depth="-14"><span class="fw-label">RA 8293 · Sec. 217</span><b>Up to 9 years</b><span>for third and later offenses</span></div>
      <div class="fw fw-c glass" data-depth="10"><span class="fw-dot"></span><span><b>Release on hold</b>Unknown license found in a dependency</span></div>
      <div class="fw fw-d glass" data-depth="-20"><span class="fw-label">Open source</span><b>≠ no rules</b></div>
    </div>
    <h1 id="hero-title" class="hero-title">{split_words("A deadline is")} <span class="dim">{split_words("not a license.")}</span></h1>
    <p class="hero-sub">Licensed to Ship · an SPIC campaign on IP and ethics in software</p>
    <p class="hero-for">For IT students and software developers</p>
    <p class="hero-lede">In our case study, a Philippine software company met its deadline by using unlicensed software, copying proprietary source code, and ignoring open-source licenses. Every shortcut saved time. Every one of them put the company, its client, and its users at risk.</p>
    <div class="cta-row">
      <a class="btn-white" href="#pledge">Take the pledge</a>
      <a class="round blue big" href="#pledge" aria-label="Take the pledge">{ICON["arrow"]}</a>
      <a class="nav-pill ghost-cta" href="#check">Check your project</a>
    </div>
    <p class="hero-note">A proposed realistic scenario. No actual company is described.</p>
  </section>

  <section class="block" id="shortcuts" aria-labelledby="shortcuts-h">
    <div class="block-head"><h2 id="shortcuts-h" class="block-title">Three shortcuts. Three violations.</h2>
      <p class="block-lede">Each one looked like saving time. Tap a card to see what it really was.</p></div>
    <ol class="flips">{shortcut_html}</ol>
  </section>

  <section class="block" id="numbers" aria-labelledby="numbers-h">
    <div class="block-head"><h2 id="numbers-h" class="block-title">It's not a rare mistake.</h2>
      <p class="block-lede">The case is fictional. The pattern isn't.</p></div>
    <ul class="stats">
      <li class="stat-card glass" data-reveal><p class="big-num"><span data-count="68">68</span><i>%</i></p>
        <p class="stat-text">of 947 commercial codebases audited contained license conflicts, up from 56% the year before.</p>{cite("blackduck", "Black Duck, 2026")}</li>
      <li class="stat-card glass" data-reveal><p class="big-num"><span data-count="9.4">9.4</span><i>%</i></p>
        <p class="stat-text">of examined code blocks in popular Java projects on GitHub could potentially violate their original licenses.</p>{cite("golubev", "Golubev et al., 2020")}</li>
      <li class="stat-card glass" data-reveal><p class="big-num"><i>€</i><span data-count="500000">500,000</span></p>
        <p class="stat-text">in compensatory damages ordered against Orange by the Court of Appeal of Paris for violating an open-source license.</p>{cite("stevenson", "Stevenson &amp; Lee, 2024")}</li>
    </ul>
  </section>

  <section class="block" id="myths" aria-labelledby="myths-h">
    <div class="block-head"><h2 id="myths-h" class="block-title">What we tell ourselves.</h2>
      <p class="block-lede">Seven things developers say under deadline pressure, and what our research found.</p>
      <p class="block-basis">Based on Chapters 2 to 5 of our research. Each answer names its source chapter.</p></div>
    <ol class="myths">{myth_html}</ol>
  </section>

  <section class="block" id="law" aria-labelledby="law-h">
    <div class="block-head"><h2 id="law-h" class="block-title">Know the law.</h2>
      <p class="block-lede">In the Philippines, your code is protected the moment you write it. So is everyone else's.</p></div>
    <div class="law-grid">
      <ul class="law-cards">
        <li class="note glass" data-reveal><p class="note-sec">RA 8293 · Sec. 172.1</p><p class="note-title">Computer programs are protected works</p><p class="note-body">Listed among the literary and artistic works protected by copyright, with no registration needed.</p></li>
        <li class="note glass" data-reveal><p class="note-sec">RA 8293 · Sec. 175</p><p class="note-title">Ideas are free, code is not</p><p class="note-body">Ideas, procedures, and methods are not protected. Writing your own code for a similar feature is fine; copying someone else's actual code is not.</p></li>
        <li class="note glass" data-reveal><p class="note-sec">RA 8293 · Sec. 217</p><p class="note-title">Helping counts too</p><p class="note-body">Anyone who infringes, or aids or abets the infringement, is guilty of a crime.</p></li>
        <li class="note glass" data-reveal><p class="note-sec">RA 10175 · Sec. 6</p><p class="note-title">Possibly one degree higher</p><p class="note-body">Crimes committed through ICT carry a penalty one degree higher. Our paper reads this as a possible added exposure, not a settled rule.</p></li>
      </ul>
      <div class="penalty-big glass" data-reveal data-penalty>
        <p class="note-sec">Penalty explorer · RA 8293 Sec. 217</p>
        <p class="pb-title">If it went to court</p>
        <div class="seg" role="radiogroup" aria-label="Offense">
          <span class="seg-thumb" aria-hidden="true"></span>
          <button type="button" role="radio" aria-checked="true" data-i="0">First offense</button>
          <button type="button" role="radio" aria-checked="false" data-i="1">Second</button>
          <button type="button" role="radio" aria-checked="false" data-i="2">Third+</button>
        </div>
        <dl class="penalty-out" aria-live="polite">
          <div><dt>Imprisonment</dt><dd data-f="0">1 year to 3 years</dd></div>
          <div><dt>Fine</dt><dd data-f="1">₱50,000 to ₱150,000</dd></div>
        </dl>
        <div class="pb-scale" aria-hidden="true"><i></i></div>
        <p class="pb-src">Source: {cite("ipophl", "IPOPHL, n.d.")} {cite("abscbn", "ABS-CBN News, 2022")}</p>
      </div>
    </div>
  </section>

  <section class="block" id="who" aria-labelledby="who-h">
    <div class="block-head"><h2 id="who-h" class="block-title">It never stops at the developer.</h2>
      <p class="block-lede">Seven groups are caught up in one team's shortcut. Pick one.</p></div>
    <div class="who">
      <div class="who-tabs" role="tablist" aria-label="Stakeholders">{sh_tabs}</div>
      <div class="who-panel glass" id="sh-panel" role="tabpanel" aria-labelledby="sh-tab-0" aria-live="polite">
        <p class="who-name">{html.escape(n0)}</p>
        <div class="who-cols"><div><p class="who-k">Role in the case</p><p class="who-v" data-f="role">{html.escape(r0)}</p></div>
        <div><p class="who-k">Possible effect</p><p class="who-v" data-f="effect">{html.escape(e0)}</p></div></div>
      </div>
    </div>
  </section>

  <section class="block" id="check" aria-labelledby="check-h">
    <div class="block-head"><h2 id="check-h" class="block-title">Before you ship, check.</h2>
      <p class="block-lede">Scan your project's dependencies for license problems, then run the eight checks from our recommendations on your capstone, thesis, or next client build.</p></div>
    <div class="scanner glass" data-reveal>
      <div class="scan-head"><p class="note-sec">License scanner · npm projects</p>
        <p class="scan-title">Paste your <code>package.json</code>, or a list of package names.</p></div>
      <div class="guide">
        <button class="guide-btn" type="button" aria-expanded="false" aria-controls="scan-guide"><span>Where do I find my package.json?</span><span class="myth-icon"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg></span></button>
        <div class="guide-panel" id="scan-guide" role="region"><div>
          <ol class="guide-steps">
            <li><b>On your computer</b><p>Open the folder you run <code>npm install</code> in. The file <code>package.json</code> sits at the top level, next to <code>node_modules</code> and <code>package-lock.json</code>. In VS Code, press <kbd>Ctrl</kbd> + <kbd>P</kbd> and type <code>package.json</code>. Open it, select all, copy, and paste it below.</p></li>
            <li><b>On GitHub</b><p>Open your repository and click <code>package.json</code> in the file list. Use the copy icon at the top right of the file view, then paste it below.</p></li>
            <li><b>Only want the direct packages?</b><p>In your project folder, run this and paste the output below.</p>
              <span class="cmd"><code>npm ls --depth=0</code><button class="cmd-copy" type="button" data-copy="npm ls --depth=0">Copy</button></span></li>
            <li><b>No package.json?</b><p>Then it is not an npm project (for example Python or Java), and this scanner cannot read it. Check each library's license on its own project page, and use the eight checks below.</p></li>
          </ol>
          <p class="guide-tip">Tip: remove anything private before pasting. Only the package names are sent to the npm registry.</p>
        </div></div>
      </div>
      <label class="sr-only" for="scan-input">package.json or package names, one per line</label>
      <textarea id="scan-input" class="scan-input" rows="7" spellcheck="false" placeholder='{{ "dependencies": {{ "react": "^18.0.0", "express": "^4.0.0" }} }}&#10;&#10;or one package per line:&#10;react&#10;express'></textarea>
      <div class="scan-actions"><button class="btn-white scan-run" type="button">Scan licenses</button><button class="nav-pill scan-example" type="button">Try an example</button><button class="nav-pill scan-clear" type="button" hidden>Clear</button></div>
      <p class="scan-note">Each package name is looked up on the public npm registry. Nothing else leaves your browser. This is a first-pass check of direct dependencies, not legal advice.</p>
      <div class="scan-out" aria-live="polite" hidden>
        <p class="scan-verdict"></p>
        <ul class="scan-list"></ul>
      </div>
    </div>
    <div class="audit">
      <ul class="checks">{check_html}</ul>
      <aside class="verdict glass" aria-live="polite">
        <div class="v-meter"><svg viewBox="0 0 120 120" aria-hidden="true"><circle class="ring-bg" cx="60" cy="60" r="52"/><circle class="ring-fg" cx="60" cy="60" r="52" pathLength="100"/></svg>
          <p class="v-count"><b>0</b>/{len(checks)}</p></div>
        <p class="v-title">Hold the release</p>
        <p class="v-body">An unknown license or unresolved ownership claim should block the affected release until it is reviewed.</p>
        <button class="v-reset" type="button">Start over</button>
      </aside>
    </div>
  </section>

  <section class="block" id="pledge" aria-labelledby="pledge-h">
    <div class="block-head"><h2 id="pledge-h" class="block-title">Take the pledge.</h2>
      <p class="block-lede">Six commitments, one for each lesson in our paper. Tick all six to sign.</p></div>
    <div class="pledge">
      <ul class="checks pledges">{pledge_html}</ul>
      <form class="pledge-sign glass" novalidate>
        <label class="field"><span>Your name (optional)</span><input name="name" type="text" maxlength="60" autocomplete="name" placeholder="Juan Dela Cruz"></label>
        <button class="btn-white sign-btn" type="submit" disabled>Sign the pledge</button>
        <p class="sign-hint">Tick all six commitments to sign. Your name stays on this device.</p>
      </form>
      <div class="pledge-card" hidden>
        <p class="pc-mark" aria-hidden="true"><svg viewBox="0 0 64 64" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path stroke-width="4.5" d="M21 21 11 32l10 11M43 21l10 11-10 11"/><path stroke-width="5" d="m26 33 5 5 9-12"/></svg></p>
        <p class="pc-title">A deadline is not a license.</p>
        <p class="pc-name"></p>
        <p class="pc-date"></p>
        <div class="pc-actions"><button class="btn-white pc-pdf" type="button">Download certificate (PDF)</button><button class="nav-pill pc-copy" type="button">Copy pledge text</button><button class="nav-pill pc-undo" type="button">Edit</button></div>
      </div>
    </div>
  </section>

  <section class="block" id="research" aria-labelledby="research-h">
    <div class="block-head"><h2 id="research-h" class="block-title">Read the research.</h2>
      <p class="block-lede">This campaign comes from our SPIC final project, a full case study in five chapters with {len(REFS)} sources.</p></div>
    <ol class="cards">{research}
      <li><a class="card refs-card" href="references.html" data-reveal>
        <span class="card-body"><span class="card-title">References</span>
        <span class="card-sum">{len(REFS)} sources cited across the paper, from RA 8293 to the ACM Code of Ethics.</span>
        <span class="card-meta"><span>APA 7th edition</span><span class="round blue card-go">{ICON["arrow"]}</span></span></span></a></li>
    </ol>
  </section>

  <section class="block authors" aria-labelledby="authors-h">
    <h2 id="authors-h" class="block-title">The team</h2>
    <ul class="author-list">{authors}</ul>
    <p class="submitted">{html.escape(TITLE)} · SPIC Final Project · Submitted 12/17/2026</p>
  </section>
</main>"""
    write("index.html", page(f"A deadline is not a license · {TITLE}", body,
                             "A campaign on intellectual property and professional ethics for IT students and developers, from our SPIC research.", "is-home"))


# ---------------------------------------------------------------- references

def build_refs():
    items = []
    for rid, text, urls in REFS:
        links = "".join(f'<a href="{u}" target="_blank" rel="noopener">{html.escape(re.sub(r"^https?://", "", u).split("/")[0])}'
                        f'{ICON["arrow"]}</a>' for u in urls)
        items.append(f'<li id="ref-{rid}" class="ref glass-line"><p>{html.escape(text)}</p><p class="ref-links">{links}</p></li>')
    body = f"""
<main id="main" class="refs-page">
  <header class="article-head">
    <h1 class="article-title">{split_words("References")}</h1>
    <p class="article-meta">{len(REFS)} sources cited across the five chapters · APA 7th edition</p>
  </header>
  <ol class="refs">{"".join(items)}</ol>
</main>"""
    write("references.html", page(f"References · {TITLE}", body, "Sources cited in the paper.", "is-refs"), "refs")
    data = {rid: {"text": text, "url": urls[0]} for rid, text, urls in REFS}
    (ROOT / "assets" / "refs.js").write_text("window.REFS = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n",
                                            encoding="utf-8")


if __name__ == "__main__":
    meta = build_chapters()
    build_home(meta)
    build_refs()
    # Report citations that did not resolve, so nothing is silently unlinked.
    for f in sorted(ROOT.glob("chapter-*.html")):
        t = f.read_text(encoding="utf-8")
        bad = [k for k in re.findall(r'data-ref="([^"]+)"', t) if k not in REF_IDS]
        print(f.name, "citations:", t.count('class="cite"'), "unresolved:", bad)
