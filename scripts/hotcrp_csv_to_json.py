#!/usr/bin/env python3
"""
Build a HotCRP-style JSON export from HotCRP's CSV downloads.

Use this when HotCRP's own JSON download fails (as it did for QIP 2027: HTTP 500
on "Download → JSON" and on /api/paper). The output is read by
sanitize_hotcrp_json.py exactly like a real JSON export.

    python3 hotcrp_csv_to_json.py \\
        --papers private_data/hotcrp-papers.csv --authors private_data/hotcrp-authors.csv \\
        [--papers more-papers.csv --authors more-authors.csv] \\
        [--check-list private_data/accepted-talks.md] \\
        [--corrections private_data/hotcrp-corrections.json] \\
        -o private_data/hotcrp.json

Inputs (download them with hotcrp_export_csv.js, see README.md):
  --papers   CSV from Search → Download → CSV, with the columns
             ID, Title, Decision, Abstract, Topics and optionally Tags and an
             arXiv column (any column whose name contains "arxiv").
  --authors  CSV from Search → Download → Authors (paper, given_name,
             family_name, email, affiliation, country, iscontact). Contacts who
             are not authors are dropped; e-mail and country are never copied.

--check-list  a Markdown list of the accepted talks, as the chairs sent it:
                ## Plenary talks            (section names are free; a section
                1. **Title**                 whose name contains "plenary"
                    Author One, Author Two   marks plenary talks)
                2. **2 merged submissions**
                    **Title A**
                    Authors of A
                    **Title B**
                    Authors of B
              Titles are matched to HotCRP ids (ignoring case, punctuation and
              LaTeX), and the script reports papers missing on either side,
              differing author lists and plenary/merge mismatches. Merged
              entries become HotCRP tags "merge-<pid>-<pid>", which
              sanitize_hotcrp_json.py turns into "mergedwith". Papers whose
              decision HotCRP hides from you (a conflict: "Unspecified") get
              their decision from the list, e.g. "AcceptMergePlenary", and
              "decision_source": "check-list".

--corrections  JSON with fixes for errors in HotCRP, keyed by paper id:
                 {"25":   {"title": "Corrected title"},
                  "949":  {"authors": {"0": {"first": "Gilad", "last": "Gour"}}},
                  "1471": {"authors": {"*": {"affiliation": "IonQ Inc."}}},
                  "1155": {"replace": {"\\new ": "\\neq "}}}
               Author keys are 0-based positions, or "*" for every author.
               "replace" replaces text in the title and abstract, e.g. a
               macro from the authors' own preamble that MathJax does not know.
"""
import argparse
import csv
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path


def norm(s):
    """Comparison key: no case, accents, punctuation or LaTeX commands."""
    s = re.sub(r"\\math(bb|cal|rm|bf|sf|frak)", "", s)
    s = unicodedata.normalize("NFKD", s.replace("\\", ""))
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", s.lower())


def read_papers(paths):
    papers = {}
    for path in paths:
        for row in csv.DictReader(open(path, encoding="utf-8")):
            arxiv = next((v for k, v in row.items() if k and "arxiv" in k.lower()), "")
            pid = int(row["ID"])
            papers[pid] = {
                "object": "paper",
                "pid": pid,
                "title": row.get("Title", "").strip(),
                "abstract": row.get("Abstract", "").strip(),
                "authors": [],
                "arxiv_number_url": (arxiv or "").strip(),
                "topics": [t.strip() for t in (row.get("Topics") or "").split(";") if t.strip()],
                "decision": (row.get("Decision") or "").strip(),
                "tags": [{"tag": t.lstrip("#"), "value": 0} for t in (row.get("Tags") or "").split()],
            }
    return papers


def read_authors(paths, papers):
    for path in paths:
        rows = csv.reader(open(path, encoding="utf-8"))
        header = next(rows)
        col = {name: i for i, name in enumerate(header)}
        for row in rows:
            get = lambda name: row[col[name]].strip() if col.get(name, 99) < len(row) else ""
            if get("iscontact") == "nonauthor":
                continue
            pid = int(get("paper"))
            if pid not in papers:
                print(f"warning: authors for unknown paper #{pid}", file=sys.stderr)
                continue
            papers[pid]["authors"].append({"first": get("given_name"), "last": get("family_name"),
                                           "affiliation": get("affiliation")})


def parse_check_list(path):
    """-> [{"section", "number", "papers": [(title, [author names])]}]"""
    entries, section, cur, title = [], "", None, None
    for line in open(path, encoding="utf-8"):
        s = line.strip()
        if s.startswith("#"):
            section = s.lstrip("#").strip()
            continue
        m = re.match(r"^(\d+)\.\s+\*\*(.+)\*\*$", s)
        if m:
            cur = {"section": section, "number": int(m.group(1)), "papers": []}
            entries.append(cur)
            title = None if re.fullmatch(r"\d+ merged submissions", m.group(2)) else m.group(2)
            continue
        m = re.match(r"^\*\*(.+)\*\*$", s)
        if m and cur is not None:
            title = m.group(1)
            continue
        if s and cur is not None and title is not None:
            cur["papers"].append((title, [a.strip() for a in s.split(",")]))
            title = None
    return entries


def names(paper):
    return [f"{a['first']} {a['last']}".strip() for a in paper["authors"]]


def apply_check_list(papers, path, say):
    entries = parse_check_list(path)
    say(f"check list: {len(entries)} entries, {sum(len(e['papers']) for e in entries)} papers")
    by_title = defaultdict(list)
    for pid, p in papers.items():
        by_title[norm(p["title"])].append(pid)
    seen = set()
    for e in entries:
        pids = []
        for title, authors in e["papers"]:
            n = norm(title)
            cands = by_title.get(n, [])
            if len(cands) != 1:
                cands = [pid for t, ps in by_title.items() for pid in ps if n and (n in t or t in n)]
            if len(cands) != 1:
                say(f"NOT IN HOTCRP ({e['section']} {e['number']}): {title!r} candidates={cands}")
                continue
            pid = cands[0]
            if pid in seen:
                say(f"matched twice: #{pid} {title!r}")
            seen.add(pid)
            pids.append(pid)
            if [norm(x) for x in names(papers[pid])] != [norm(x) for x in authors]:
                say(f"authors differ #{pid}:\n    hotcrp: {', '.join(names(papers[pid]))}\n"
                    f"    list:   {', '.join(authors)}")
        plenary = "plenary" in e["section"].lower()
        merged = len(pids) > 1
        for pid in pids:
            p = papers[pid]
            if p["decision"] in ("", "Unspecified"):
                p["decision"] = "Accept" + ("Merge" if merged else "") + ("Plenary" if plenary else "")
                p["decision_source"] = "check-list"
                say(f"#{pid} decision hidden (conflict?) -> {p['decision']} from the list")
            if ("plenary" in p["decision"].lower()) != plenary:
                say(f"plenary mismatch #{pid}: decision {p['decision']}, list section {e['section']!r}")
            if merged and "merge" not in p["decision"].lower():
                say(f"merged in the list but decision {p['decision']}: #{pid}")
        if merged:
            tag = "merge-" + "-".join(str(p) for p in sorted(pids))
            for pid in pids:
                tags = papers[pid]["tags"]
                if not any(t["tag"].startswith("merge-") for t in tags):
                    tags.append({"tag": tag, "value": 0})
    for pid in sorted(set(papers) - seen):
        say(f"NOT IN LIST: #{pid} {papers[pid]['decision']} {papers[pid]['title']!r}")
    for pid, p in sorted(papers.items()):
        if "merge" in p["decision"].lower() and not any(t["tag"].startswith("merge-") for t in p["tags"]):
            say(f"#{pid} decision {p['decision']} but in no merged group")


def apply_corrections(papers, path, say):
    for key, fix in json.loads(Path(path).read_text(encoding="utf-8")).items():
        pid = int(key)
        if pid not in papers:
            say(f"correction for unknown paper #{pid}")
            continue
        p = papers[pid]
        for field, value in fix.items():
            if field == "authors":
                for pos, changes in value.items():
                    targets = p["authors"] if pos == "*" else [p["authors"][int(pos)]]
                    for a in targets:
                        a.update(changes)
            elif field == "replace":
                for old, new in value.items():
                    found = [k for k in ("title", "abstract") if old in p[k]]
                    if not found:
                        say(f"#{pid}: {old!r} not found in title or abstract")
                    for k in found:
                        p[k] = p[k].replace(old, new)
            else:
                p[field] = value
        say(f"corrected #{pid}: {', '.join(fix)}")


def report(papers, say):
    say("decisions: " + json.dumps(Counter(p["decision"] for p in papers.values())))
    merged = [p for p in papers.values() if any(t["tag"].startswith("merge-") for t in p["tags"])]
    say(f"merged: {len(merged)} papers")
    for pid, p in sorted(papers.items()):
        if not p["authors"]:
            say(f"#{pid} has no authors")
        missing = [f"{a['first']} {a['last']}" for a in p["authors"] if not a["affiliation"]]
        if missing:
            say(f"#{pid} without affiliation: {', '.join(missing)}")
        upper = [n for n in names(p) if n.isupper() and len(n) > 4]
        if upper:
            say(f"#{pid} names in capitals: {', '.join(upper)}")
        if not p["arxiv_number_url"]:
            say(f"#{pid} no arXiv link: {p['title'][:70]}")
        if re.search(r"[{}]", re.sub(r"\$[^$]*\$", "", p["title"])):
            say(f"#{pid} stray brace in title: {p['title'][:70]!r}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--papers", action="append", required=True, metavar="CSV")
    parser.add_argument("--authors", action="append", required=True, metavar="CSV")
    parser.add_argument("--check-list", metavar="MD")
    parser.add_argument("--corrections", metavar="JSON")
    parser.add_argument("-o", "--output", required=True, metavar="OUT.json")
    args = parser.parse_args(argv)

    lines = []
    say = lambda s: (lines.append(s), print(s))
    papers = read_papers(args.papers)
    read_authors(args.authors, papers)
    say(f"{len(papers)} papers, {sum(len(p['authors']) for p in papers.values())} authors")
    if args.check_list:
        apply_check_list(papers, args.check_list, say)
    if args.corrections:
        apply_corrections(papers, args.corrections, say)
    report(papers, say)
    result = [papers[pid] for pid in sorted(papers)]
    Path(args.output).write_text(json.dumps(result, indent=4, ensure_ascii=False) + "\n",
                                 encoding="utf-8")
    print(f"wrote {len(result)} papers to {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
