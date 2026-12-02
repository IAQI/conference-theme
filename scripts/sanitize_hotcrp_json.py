#!/usr/bin/env python3
"""
Turn HotCRP JSON exports into the public accepted-papers / posters data files.

    python3 sanitize_hotcrp_json.py export.json [more.json ...] -o data/accepted-papers-2026.json

Step 1 of the pipeline (see README.md). The raw exports contain e-mail
addresses, conflicts, decisions, tags and other private fields: keep them out
of the repository (e.g. in a git-ignored private_data/ folder) and only commit
the sanitized output.

What it does, per submission:
  * keeps only submissions whose decision matches --decision (if given),
    so rejected papers in a full export cannot leak into the public file;
  * records merged submissions: a HotCRP tag "merge-108-377" becomes
    "mergedwith": 377 on #108 (a list for three or more);
  * turns an "arxiv_number_url" field into options."arxiv-id";
  * --talk-type-from-decision: stores options."talk-type" (long-plenary /
    plenary / talk) derived from the decision, for QIP-style talk lists;
  * --search-arxiv: looks up submissions without an arXiv id on arXiv
    (by title and first author, one request every 3 seconds);
  * --latex-to-text: turns LaTeX text commands in titles and abstracts into
    plain text (\\emph, \\cite, \\href, accents, ``quotes'', --, ~); maths in
    $...$ stays for MathJax (params.math). An abstract with emphasis or links
    also gets "abstract_html": the same text, HTML-escaped, with only <em>,
    <strong> and http(s) <a> tags added (also for arXiv:2105.05342 references
    and bare addresses); the paper template shows it;
  * keeps only the public fields listed in PUBLIC_FIELDS / PUBLIC_AUTHOR_FIELDS
    (title, abstract, author names and affiliations, topics, ...); everything
    else is dropped, unless kept with --keep (see --list-kept-fields).
    New HotCRP fields are therefore private until someone decides otherwise.
If the export contains decisions, --decision (or --all) is required, so that
a full export never ends up public by accident.
Several input files are concatenated, e.g. the talk and the poster-only
HotCRP instances (shift the ids of the second with adjust_pids.py first).
"""
import argparse
import json
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

# Allowlists: only these fields are published.
PUBLIC_FIELDS = ["object", "pid", "title", "abstract", "authors", "topics"]
PUBLIC_AUTHOR_FIELDS = ["first", "last", "affiliation", "contact"]
PUBLIC_OPTIONS = ["arxiv-id", "talk-type"]

ARXIV_ID = re.compile(r"\b(\d{4}\.\d{4,5})(?:v\d+)?\b")


def normalize_arxiv_id(value):
    """Return the arXiv id(s) found in a string: one id, a list of ids, or None."""
    if not isinstance(value, str):
        return None
    ids = list(dict.fromkeys(ARXIV_ID.findall(value)))
    if not ids:
        return None
    return ids if len(ids) > 1 else ids[0]


def search_arxiv(title, authors=None):
    """Find the arXiv id of a paper by title (and first author), or None."""
    query = [f'ti:"{title}"']
    if authors:
        name = f"{authors[0].get('first', '')} {authors[0].get('last', '')}".strip()
        if name:
            query.append(f'au:"{name}"')
    url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode(
        {"search_query": " AND ".join(query), "max_results": "1"})
    try:
        time.sleep(3)  # arXiv asks for at most one request every 3 seconds
        with urllib.request.urlopen(url, timeout=15) as response:
            root = ET.fromstring(response.read())
        entry = root.find("{http://www.w3.org/2005/Atom}entry")
        if entry is not None:
            return normalize_arxiv_id(entry.findtext("{http://www.w3.org/2005/Atom}id") or "")
    except Exception as e:  # network trouble must not stop the export
        print(f"  arXiv search failed for '{title[:50]}': {e}", file=sys.stderr)
    return None


MATH = re.compile(r"(\$\$.+?\$\$|(?<!\\)\$.+?(?<!\\)\$|\\\(.+?\\\)|\\\[.+?\\\])", re.S)
ACCENTS = {"`": "\u0300", "'": "\u0301", "^": "\u0302", "~": "\u0303", "=": "\u0304",
           ".": "\u0307", '"': "\u0308", "H": "\u030b", "v": "\u030c", "c": "\u0327",
           "k": "\u0328", "u": "\u0306", "r": "\u030a"}
LETTERS = {"l": "ł", "L": "Ł", "o": "ø", "O": "Ø", "ss": "ß", "aa": "å", "AA": "Å",
           "ae": "æ", "AE": "Æ", "oe": "œ", "OE": "Œ", "i": "ı", "dots": "…", "ldots": "…"}
TEXT_COMMANDS = ("emph", "textit", "textbf", "textsf", "texttt", "textrm", "textsc", "textup",
                 "textsl", "textnormal", "underline", "mbox")
# with html=True these become links (not inside \href{...}{...} or \url{...})
ARXIV_REF = re.compile(r"(?<![{/\w])arXiv\s*:\s*(\d{4}\.\d{4,5}(?:v\d+)?|[a-z-]+(?:\.[A-Z]{2})?/\d{7}(?:v\d+)?)",
                       re.I)
BARE_URL = re.compile(r"(?<![{/\w\"])https?://[^\s<>\"{}\\]+?(?=[.,;:!?)\]]*(?:\s|$|[<{}\\]))")
# with html=True these become tags; otherwise their text is kept
HTML_TAGS = {"emph": "em", "textit": "em", "textsl": "em", "em": "em", "it": "em", "sl": "em",
             "itshape": "em", "textbf": "strong", "bf": "strong", "bfseries": "strong"}


def latex_to_text(s, html=False):
    """Text-mode LaTeX outside $...$, \\(...\\), $$...$$, \\[...\\] -> plain Unicode.

    Maths is left alone for MathJax (params.math). \\cite is removed, accents,
    quotes and dashes become characters, ~ a non-breaking space. Formatting is
    dropped and \\href keeps its link text; with html=True the result is HTML
    instead: all text is escaped, \\emph/\\textit/{\\em} become <em>,
    \\textbf/{\\bf} <strong>, and \\href/\\url with an http(s) address a link.
    Commands that are left over outside maths (e.g. \\neq typed without $) are
    wrapped in $...$ so that MathJax shows them.
    Returns (text, list of wrapped commands)."""
    if not isinstance(s, str):
        return s, []
    if not re.search(r"[\\~`{}]|--|''", s) and not (html and (ARXIV_REF.search(s) or BARE_URL.search(s))):
        return (escape_html(s) if html else s), []
    parts = MATH.split(s)
    if html:
        parts = [escape_html(p) for p in parts]
    wrapped, tags = [], []

    def tag(markup):                            # protected from the replacements below
        tags.append(markup)
        return "\x01%d\x01" % (len(tags) - 1)

    def link(url, text):
        url = url.strip()
        if not html or not re.match(r"https?://[^\s\x01]+$", url, re.I):
            return text
        return tag('<a href="%s" target="_blank" rel="noopener nofollow">' % url.replace('"', "&quot;")) \
            + text + tag("</a>")

    def styled(name, text):
        name = HTML_TAGS.get(name) if html else None
        return tag("<%s>" % name) + text + tag("</%s>" % name) if name else text

    for i in range(0, len(parts), 2):           # even parts are text, odd parts maths
        t = parts[i]
        if html:                                # arXiv:2401.12345 and bare addresses
            t = ARXIV_REF.sub(lambda m: link("https://arxiv.org/abs/" + m.group(1), m.group(0)), t)
            t = BARE_URL.sub(lambda m: link(m.group(0), m.group(0)), t)
        t = re.sub(r"\s*~?\\cite[tp]?\*?(\[[^\]]*\])?\{[^}]*\}", "", t)
        for _ in range(3):                      # nested formatting and links, innermost first
            t = re.sub(r"\\href\{([^{}]*)\}\{([^{}]*)\}", lambda m: link(m.group(1), m.group(2)), t)
            t = re.sub(r"\\url\{([^{}]*)\}", lambda m: link(m.group(1), m.group(1)), t)
            t = re.sub(r"\\(%s)\{([^{}]*)\}" % "|".join(TEXT_COMMANDS),
                       lambda m: styled(m.group(1), m.group(2)), t)
            t = re.sub(r"\{\\(em|it|bf|sf|tt|rm|sc|sl|itshape|bfseries)\s+([^{}]*)\}",
                       lambda m: styled(m.group(1), m.group(2)), t)
        accent = lambda m: unicodedata.normalize(
            "NFC", (m.group(2) or m.group(3)) + ACCENTS[m.group(1)])
        t = re.sub(r"\\([`'^~=.\"])(?:\{\\?([A-Za-z])\}|\\?([A-Za-z]))", accent, t)   # \"o, \'{e}
        t = re.sub(r"\\([Hvckur])(?:\{\\?([A-Za-z])\}|\s+([A-Za-z]))", accent, t)      # \H{o}, \c c
        t = re.sub(r"\\(%s)(?![A-Za-z])(\{\})?" % "|".join(sorted(LETTERS, key=len, reverse=True)),
                   lambda m: LETTERS[m.group(1)], t)
        t = t.replace("``", "\u201c").replace("''", "\u201d")
        t = t.replace("---", "\u2014").replace("--", "\u2013")
        t = re.sub(r"(?<!\\)~", "\u00a0", t)
        t = re.sub(r"\\([%&#_{}])", r"\1", t)
        t = re.sub(r"\\\\|\\newline(?![A-Za-z])", " ", t)
        t = re.sub(r"\\[,;:! ]", " ", t)

        def wrap(m):
            cmd = m.group(0).rstrip()
            text, end = m.string, m.start() + len(cmd)
            before = text[m.start() - 1] if m.start() else (parts[i - 1][-1:] if i else "")
            after = text[end] if end < len(text) else (parts[i + 1][:1] if i + 1 < len(parts) else "")
            if "$" in (before, after):            # next to a stray dollar: leave it
                return m.group(0)
            wrapped.append(cmd)
            return "\0%d\0" % (len(wrapped) - 1) + m.group(0)[len(cmd):]
        t = re.sub(r"(?:\\[A-Za-z]+(?:\{[^{}]*\})?\s*)+", wrap, t)
        t = re.sub(r"(?<!\\)[{}]", "", t)       # grouping braces, not in the new maths
        t = re.sub(r"\0(\d+)\0", lambda m: "$" + wrapped[int(m.group(1))] + "$", t)
        t = re.sub(r"\x01(\d+)\x01", lambda m: tags[int(m.group(1))], t)
        parts[i] = t
    return "".join(parts), wrapped


def escape_html(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def talk_type(decision):
    d = (decision or "").lower()
    if "longplenary" in d.replace(" ", "").replace("-", ""):
        return "long-plenary"
    if "plenary" in d:
        return "plenary"
    return "talk"


def merged_with(tags, pid):
    for tag in tags or []:
        value = tag.get("tag", "") if isinstance(tag, dict) else str(tag)
        if value.startswith("merge-"):
            try:
                others = [int(p) for p in value[len("merge-"):].split("-") if int(p) != pid]
            except ValueError:
                continue
            if others:
                return others[0] if len(others) == 1 else others
    return None


def sanitize_submission(sub, args, keep):
    out = {}
    options = {k: v for k, v in (sub.get("options") or {}).items() if k in PUBLIC_OPTIONS}
    merge = merged_with(sub.get("tags"), sub.get("pid"))
    arxiv = normalize_arxiv_id(sub.get("arxiv_number_url"))
    if arxiv:
        options["arxiv-id"] = arxiv
    if args.talk_type_from_decision:
        options["talk-type"] = talk_type(sub.get("decision"))
    for key in PUBLIC_FIELDS + [k for k in keep if k not in PUBLIC_FIELDS]:
        if key not in sub:
            continue
        if key == "authors":
            out["authors"] = [{k: a[k] for k in PUBLIC_AUTHOR_FIELDS if k in a}
                              for a in sub["authors"] if isinstance(a, dict)]
        else:
            out[key] = sub[key]
    if args.latex_to_text:
        abstract = out.get("abstract")
        for key in ("title", "abstract"):
            if key in out:
                out[key], wrapped = latex_to_text(out[key])
                if wrapped:
                    print(f"  #{out.get('pid')} {key}: put in $...$: {', '.join(wrapped)}")
        # the abstract with emphasis and links as HTML, only when it has some
        if isinstance(abstract, str):
            html = latex_to_text(abstract, html=True)[0]
            if html != escape_html(out["abstract"]):
                out["abstract_html"] = html
    if merge is not None:
        out["mergedwith"] = merge
    if args.search_arxiv and "arxiv-id" not in options and out.get("title"):
        print(f"Searching arXiv for #{out.get('pid')}: {out['title'][:60]}")
        found = search_arxiv(out["title"], out.get("authors"))
        print(f"  {'found ' + str(found) if found else 'not found'}")
        if found:
            options["arxiv-id"] = found
    if options:
        out["options"] = options
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("inputs", nargs="*", metavar="EXPORT.json")
    parser.add_argument("-o", "--output", metavar="OUT.json")
    parser.add_argument("--decision", metavar="REGEX",
                        help="keep only submissions whose decision matches, e.g. 'Accept'")
    parser.add_argument("--all", action="store_true",
                        help="keep every submission even though the export has decisions")
    parser.add_argument("--keep", action="append", default=[], metavar="KEY",
                        help="also publish this top-level field (repeatable)")
    parser.add_argument("--talk-type-from-decision", action="store_true")
    parser.add_argument("--search-arxiv", action="store_true")
    parser.add_argument("--latex-to-text", action="store_true",
                        help="turn LaTeX text commands in titles and abstracts into plain text "
                             "(maths stays for MathJax, see params.math)")
    parser.add_argument("--list-kept-fields", action="store_true")
    args = parser.parse_args(argv)

    if args.list_kept_fields:
        print("submission:", ", ".join(PUBLIC_FIELDS + args.keep))
        print("author:    ", ", ".join(PUBLIC_AUTHOR_FIELDS))
        print("options:   ", ", ".join(PUBLIC_OPTIONS))
        return 0
    if not args.inputs or not args.output:
        parser.error("give one or more input files and -o OUTPUT")

    submissions = []
    for path in args.inputs:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        data = data if isinstance(data, list) else [data]
        print(f"{path}: {len(data)} submissions")
        submissions.extend(data)
    if not args.decision and not args.all and any(s.get("decision") for s in submissions):
        print("Error: the export contains decisions. Pass --decision REGEX (e.g. 'accept') to keep "
              "only accepted submissions, or --all to keep everything.", file=sys.stderr)
        return 1
    if args.decision:
        pattern = re.compile(args.decision, re.I)
        kept = [s for s in submissions if pattern.search(str(s.get("decision", "")))]
        print(f"decision ~ /{args.decision}/: kept {len(kept)} of {len(submissions)}")
        submissions = kept

    pids = [s.get("pid") for s in submissions]
    duplicates = sorted({p for p in pids if pids.count(p) > 1})
    if duplicates:
        print(f"Error: duplicate paper ids {duplicates}; shift one export with adjust_pids.py",
              file=sys.stderr)
        return 1

    result = [sanitize_submission(s, args, args.keep) for s in submissions]
    Path(args.output).write_text(json.dumps(result, indent=4, ensure_ascii=False) + "\n",
                                 encoding="utf-8")
    print(f"wrote {len(result)} submissions to {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
