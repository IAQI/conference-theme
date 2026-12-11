"""Tests for the pipeline scripts. Run with:  python3 -m unittest discover tests"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import fetch_videos  # noqa: E402
import sanitize_hotcrp_json  # noqa: E402

PAPERS = [
    {"pid": 7, "title": "A rigorous and complete security proof of decoy-state BB84",
     "authors": [{"first": "Ada", "last": "Lovelace"}]},
    {"pid": 8, "title": "Uncloneable encryption from decoupling", "mergedwith": 100,
     "authors": [{"first": "Bob", "last": "Builder"}]},
    {"pid": 100, "title": "The uncloneable bit exists", "authors": []},
    {"pid": 63, "title": "Compressed Permutation Oracles",
     "authors": [{"first": "Joseph", "last": "Carolan"}]},
]

PROGRAM = """day,time,end,session,title,format,tags,location,chair,papers,speakers,note
2026-08-24,08:15,09:00,,Coffee Break,break,break,"Main Lobby",,,,
2026-08-24,9:00,9:20,,,contributed,,Room 140,Jane Chair,7,,
2026-08-24,09:20,09:40,contributed/8,Uncloneable encryption & the bit,contributed,,Room 140,,8,,
2026-08-24,09:40,10:00,invited/Goldin,,invited,,Room 140,,,Goldin,
2026-08-25,10:30,11:00,,Coffee Break,break,break,Main Lobby,,,,
"""


def run(script, *args, cwd):
    return subprocess.run([sys.executable, str(SCRIPTS / script), *args], cwd=cwd,
                          capture_output=True, text=True, check=True).stdout


class Site:
    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "data").mkdir()
        (self.root / "data" / "accepted-papers-2026.json").write_text(json.dumps(PAPERS))
        page = self.root / "content" / "2026" / "sessions" / "invited" / "Goldin.md"
        page.parent.mkdir(parents=True)
        page.write_text('---\ntitle: "Invited Talk: Less is More"\nchair: None\nvideoId: null\n---\n\nBio text.\n')
        (self.root / "program.csv").write_text(PROGRAM)


class GenerateScheduleTest(unittest.TestCase):
    def setUp(self):
        self.site = Site()
        self.addCleanup(self.site.tmp.cleanup)
        self.root = self.site.root
        self.out = run("generate_schedule.py", "--year", "2026", "--program", "program.csv", cwd=self.root)

    def test_schedule_file(self):
        text = (self.root / "data" / "schedule-2026.yml").read_text()
        self.assertIn("time: '09:00'", text)  # times are always quoted
        schedule = yaml.safe_load(text)
        self.assertEqual([d["day"] for d in schedule], ["2026-08-24", "2026-08-25"])
        first = schedule[0]["sessions"]
        self.assertEqual([s["session"] for s in first],
                         ["stuff/coffee-break", "contributed/7", "contributed/8", "invited/Goldin"])
        self.assertEqual(first[1], {"session": "contributed/7", "time": "09:00", "end": "09:20",
                                    "location": "room-140"})

    def test_session_pages(self):
        page = (self.root / "content/2026/sessions/contributed/7.md").read_text()
        front = yaml.safe_load(page.split("---")[1])
        self.assertEqual(front["title"], PAPERS[0]["title"])  # taken from the paper
        self.assertEqual(front["papers"], [7])
        self.assertEqual(front["chair"], "Jane Chair")
        # existing page: body and unmanaged keys kept
        goldin = (self.root / "content/2026/sessions/invited/Goldin.md").read_text()
        self.assertIn("Bio text.", goldin)
        self.assertIn("videoId", goldin)
        self.assertIn("Goldin", yaml.safe_load(goldin.split("---")[1])["speakers"])

    def test_report_and_idempotent(self):
        self.assertIn("paper #63", self.out)        # accepted but not scheduled
        self.assertNotIn("paper #100", self.out)    # merged into #8, so it is fine
        again = run("generate_schedule.py", "--year", "2026", "--program", "program.csv", cwd=self.root)
        self.assertIn("everything up to date", again)

    def test_locations(self):
        locations = yaml.safe_load((self.root / "data/locations-2026.yml").read_text())
        self.assertEqual([l["key"] for l in locations], ["main-lobby", "room-140"])


class FetchVideosTest(unittest.TestCase):
    def test_matching(self):
        site = Site()
        self.addCleanup(site.tmp.cleanup)
        run("generate_schedule.py", "--year", "2026", "--program", "program.csv", cwd=site.root)
        playlist = {"entries": [
            {"id": "aaa", "title": "Compressed Permutation Oracles: Joseph Carolan"},
            {"id": "bbb", "title": "[QCrypt2026] Ada Lovelace: A rigorous and complete security proof of decoy state BB84"},
            {"id": "ccc", "title": "Invited Talk: Less is More"},
            {"id": "ddd", "title": "Uncloneable encryption & the bit"},
            {"id": "eee", "title": "Something else entirely"},
        ]}
        (site.root / "pl.json").write_text(json.dumps(playlist))
        (site.root / "data" / "videos-overrides-2026.yml").write_text('papers:\n  "100": {id: zzz}\n')
        out = run("fetch_videos.py", "--year", "2026", "--from-json", "pl.json", cwd=site.root)
        videos = yaml.safe_load((site.root / "data/videos-2026.yml").read_text())
        self.assertEqual(videos["papers"]["63"]["id"], "aaa")
        self.assertEqual(videos["papers"]["63"]["presenter"], "Joseph Carolan")
        self.assertEqual(videos["papers"]["7"]["presenter"], "Ada Lovelace")
        self.assertEqual(videos["sessions"]["invited/Goldin"]["id"], "ccc")
        self.assertEqual(videos["sessions"]["contributed/8"]["id"], "ddd")
        self.assertEqual(videos["papers"]["100"]["id"], "zzz")  # override
        self.assertIn("eee", out)  # reported, not linked

    def test_match_by_speaker(self):
        sessions = [("tutorial_aharonov", ["aharonov"]), ("tutorial_lami", ["Ludovico Lami"]),
                    ("panel", ["Ludovico Lami", "Someone Else"])]
        self.assertEqual(fetch_videos.match_by_speaker("QIP 2026 Tutorials: Dorit Aharonov", sessions),
                         "tutorial_aharonov")
        self.assertIsNone(fetch_videos.match_by_speaker("Tutorial: Ludovico Lami", sessions))  # ambiguous
        self.assertIsNone(fetch_videos.match_by_speaker("Tutorial: Nobody", sessions))

    def test_clean_title(self):
        self.assertEqual(fetch_videos.clean_title("Invited Talk: On obfuscation"), "On obfuscation")
        self.assertEqual(fetch_videos.clean_title("Contributed Talk: #8/#100 Uncloneable"), "Uncloneable")
        self.assertEqual(fetch_videos.clean_title("[QCrypt2025] Jian-Wei Pan: (Public Lecture) Dream"),
                         "Jian-Wei Pan: Dream")


class QuantumDBPresentersTest(unittest.TestCase):
    def test_presenters(self):
        site = Site()
        self.addCleanup(site.tmp.cleanup)
        export = {"publications": [
            {"title": "Compressed permutation oracles", "paper_type": "regular", "youtube_id": "aaa",
             "authors": [{"name": "Joseph Carolan", "is_presenter": True}]},
            {"title": "A rigorous and complete security proof of decoy-state BB84", "paper_type": "regular",
             "authors": [{"name": "Ada M. Lovelace", "is_presenter": True}]},
            {"title": "Something not accepted at all", "paper_type": "regular",
             "authors": [{"name": "X Y", "is_presenter": True}]},
            {"title": "Invited Talk: Less is More", "paper_type": "invited",
             "authors": [{"name": "Eli Goldin", "is_presenter": True}]},
        ]}
        (site.root / "qdb.json").write_text(json.dumps(export))
        (site.root / "data" / "presenters-overrides-2026.yml").write_text('"8": ["Bob Builder"]\n')
        out = run("quantumdb_presenters.py", "--venue", "qcrypt", "--year", "2026", "--from-json", "qdb.json",
                  cwd=site.root)
        presenters = yaml.safe_load((site.root / "data/presenters-2026.yml").read_text())
        self.assertEqual(presenters["63"], ["Joseph Carolan"])
        self.assertEqual(presenters["7"], ["Ada Lovelace"])     # our spelling
        self.assertEqual(presenters["8"], ["Bob Builder"])      # override
        self.assertEqual(len(presenters), 3)
        self.assertIn("Something not accepted", out)            # reported
        self.assertNotIn("Less is More", out)                   # invited talks are not papers


# posters from a separate poster-only HotCRP: ids 7 and 8 are also talk ids
POSTERS = [
    {"pid": 7, "title": "Quantum money from lattices", "authors": [{"first": "Carol", "last": "Poster"}]},
    {"pid": 8, "title": "Error correction on a budget", "authors": [{"first": "Dan", "last": "Poster"}]},
    {"pid": 9, "title": "Entanglement witnesses in practice", "authors": [{"first": "Eve", "last": "Poster"}]},
    {"pid": 12, "title": "Noisy channels and their capacities", "authors": [{"first": "Fay", "last": "Poster"}]},
]


class PostersTest(unittest.TestCase):
    """Talks and posters may share ids; posters can belong to poster sessions."""

    def setUp(self):
        self.site = Site()
        self.addCleanup(self.site.tmp.cleanup)
        self.root = self.site.root
        (self.root / "data" / "posters-2026.json").write_text(json.dumps(POSTERS))

    def test_mark_presenters_keeps_talks_and_posters_apart(self):
        (self.root / "reg.csv").write_text(
            "First name,Last name,Will you be presenting?,Title of presentation\n"
            "Ada,Lovelace,oral,A rigorous and complete security proof of decoy-state BB84\n"
            "Carol,Poster,poster,Quantum money from lattices\n")
        (self.root / "data" / "presenters-overrides-2026.yml").write_text(
            '"poster-8": ["Dan Poster"]\n"63": ["Joseph Carolan"]\n')
        run("mark_presenters.py", "--year", "2026", "--registrations", "reg.csv", cwd=self.root)
        text = (self.root / "data/presenters-2026.yml").read_text()
        presenters = yaml.safe_load(text)
        self.assertEqual(presenters["7"], ["Ada Lovelace"])          # talk #7
        self.assertEqual(presenters["poster-7"], ["Carol Poster"])   # poster #7, same id
        self.assertEqual(presenters["poster-8"], ["Dan Poster"])     # override for a poster
        self.assertEqual(presenters["63"], ["Joseph Carolan"])       # override for a talk
        self.assertNotIn("8", presenters)
        keys = [line.split(":")[0] for line in text.splitlines() if not line.startswith("#")]
        self.assertEqual(keys, ['"7"', '"63"', '"poster-7"', '"poster-8"'])  # talks, then posters

    def test_mark_presenters_rejects_bad_override_keys(self):
        (self.root / "data" / "presenters-overrides-2026.yml").write_text('"talk-7": ["Ada Lovelace"]\n')
        result = subprocess.run([sys.executable, str(SCRIPTS / "mark_presenters.py"), "--year", "2026"],
                                cwd=self.root, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("talk-7", result.stderr)

    def test_quantumdb_presenters_keeps_talks_and_posters_apart(self):
        export = {"publications": [
            {"title": "A rigorous and complete security proof of decoy-state BB84", "paper_type": "regular",
             "authors": [{"name": "Ada Lovelace", "is_presenter": True}]},
            {"title": "Quantum money from lattices", "paper_type": "poster",
             "authors": [{"name": "Carol Poster", "is_presenter": True}]},
        ]}
        (self.root / "qdb.json").write_text(json.dumps(export))
        run("quantumdb_presenters.py", "--venue", "qcrypt", "--year", "2026", "--from-json", "qdb.json",
            cwd=self.root)
        presenters = yaml.safe_load((self.root / "data/presenters-2026.yml").read_text())
        self.assertEqual(presenters, {"7": ["Ada Lovelace"], "poster-7": ["Carol Poster"]})

    def test_poster_sessions(self):
        program = PROGRAM + ("2026-08-24,16:00,17:30,poster/odd,Poster session A,poster,,Lobby,,,,,odd\n"
                             "2026-08-25,16:00,17:30,poster/even,Poster session B,poster,,Lobby,,,,,8-10\n")
        (self.root / "program.csv").write_text(program.replace(
            "papers,speakers,note\n", "papers,speakers,note,posters\n", 1))
        out = run("generate_schedule.py", "--year", "2026", "--program", "program.csv", cwd=self.root)
        odd = yaml.safe_load((self.root / "content/2026/sessions/poster/odd.md").read_text().split("---")[1])
        even = yaml.safe_load((self.root / "content/2026/sessions/poster/even.md").read_text().split("---")[1])
        self.assertEqual(odd["posters"], [7, 9])
        self.assertEqual(even["posters"], [8, 9])     # a poster may be in two sessions
        self.assertNotIn("papers", odd)
        self.assertIn("1 poster(s) in no poster session: #12", out)
        self.assertNotIn("paper #8 is not", out)   # poster ids are not checked against the talks

    def test_poster_column_errors(self):
        program = PROGRAM.replace("papers,speakers,note\n", "papers,speakers,note,posters\n", 1) \
            + "2026-08-24,16:00,17:30,poster/a,Posters,poster,,Lobby,,,,,99 100-200\n"
        (self.root / "program.csv").write_text(program)
        out = run("generate_schedule.py", "--year", "2026", "--program", "program.csv", "--check",
                  cwd=self.root)
        self.assertIn("poster #99 is not in the posters file", out)
        self.assertIn("no poster in 100-200", out)

    def test_program_without_posters_column(self):
        out = run("generate_schedule.py", "--year", "2026", "--program", "program.csv", cwd=self.root)
        self.assertNotIn("poster", out)    # no poster sessions: posters are not reported
        page = (self.root / "content/2026/sessions/contributed/7.md").read_text()
        self.assertNotIn("posters", page)


class SanitizeTest(unittest.TestCase):
    def test_sanitize(self):
        with tempfile.TemporaryDirectory() as d:
            raw = [
                {"pid": 1, "title": "A", "decision": "Accept (talk)", "status": "accepted",
                 "some_new_hotcrp_field": "secret",
                 "authors": [{"first": "X", "last": "Y", "email": "x@y.org", "orcid": "0000"}],
                 "tags": [{"tag": "merge-1-2"}], "arxiv_number_url": "https://arxiv.org/abs/2503.19125v2"},
                {"pid": 2, "title": "B", "decision": "Accept (talk)", "authors": [], "tags": [{"tag": "merge-1-2"}]},
                {"pid": 3, "title": "C", "decision": "Reject", "authors": []},
            ]
            Path(d, "raw.json").write_text(json.dumps(raw))
            # an export with decisions needs --decision or --all
            self.assertEqual(sanitize_hotcrp_json.main([str(Path(d, "raw.json")), "-o", str(Path(d, "x.json"))]), 1)
            self.assertFalse(Path(d, "x.json").exists())
            sanitize_hotcrp_json.main([str(Path(d, "raw.json")), "-o", str(Path(d, "out.json")),
                                       "--decision", "accept", "--talk-type-from-decision"])
            out = json.loads(Path(d, "out.json").read_text())
        self.assertEqual([p["pid"] for p in out], [1, 2])          # rejected one dropped
        self.assertNotIn("email", json.dumps(out))
        self.assertNotIn("secret", json.dumps(out))   # unknown fields are dropped
        self.assertEqual(out[0]["authors"], [{"first": "X", "last": "Y"}])
        self.assertNotIn("decision", out[0])
        self.assertEqual(out[0]["mergedwith"], 2)
        self.assertEqual(out[1]["mergedwith"], 1)
        self.assertEqual(out[0]["options"]["arxiv-id"], "2503.19125")
        self.assertEqual(out[0]["options"]["talk-type"], "talk")

    def test_latex_to_text(self):
        f = sanitize_hotcrp_json.latex_to_text
        self.assertEqual(f(r"Brand\~{a}o and G\"odel and Jamio\l{}kowski")[0],
                         "Brandão and Gödel and Jamiołkowski")
        self.assertEqual(f(r"a \emph{new} ``quantum-inspired'' {\em first} approach")[0],
                         "a new “quantum-inspired” first approach")
        self.assertEqual(f(r"Aaronson~\cite{a2018} and \href{https://x.org}{Phys. Rev. A \textbf{49}}")[0],
                         "Aaronson and Phys. Rev. A 49")
        self.assertEqual(f(r"rate~20\% and Choi--Jamio")[0], "rate 20% and Choi–Jamio")
        # maths is left for MathJax; stray maths commands are wrapped in $...$
        self.assertEqual(f(r"keep $\lambda_{i}$ and \(\vec{v}\) -- and $$a$$")[0],
                         "keep $\\lambda_{i}$ and \\(\\vec{v}\\) – and $$a$$")
        self.assertEqual(f(r"NP\not\subseteq BQP and QMA \neq QMA(2)"),
                         ("NP$\\not\\subseteq$ BQP and QMA $\\neq$ QMA(2)", ["\\not\\subseteq", "\\neq"]))
        self.assertEqual(f(r"minorants of \sqrt{x} on [0,1]")[0], "minorants of $\\sqrt{x}$ on [0,1]")
        self.assertEqual(f("{Causality} and plain text")[0], "Causality and plain text")
        self.assertEqual(f("Plain text.")[0], "Plain text.")

    def test_latex_to_html(self):
        f = lambda s: sanitize_hotcrp_json.latex_to_text(s, html=True)[0]
        self.assertEqual(f(r"the \emph{label-symmetric} and {\bf bold} $a<b$ class"),
                         "the <em>label-symmetric</em> and <strong>bold</strong> $a&lt;b$ class")
        self.assertEqual(f(r"\href{https://doi.org/10.1/x~y--z}{Phys. Rev. \textbf{49}}"),
                         '<a href="https://doi.org/10.1/x~y--z" target="_blank" rel="noopener nofollow">'
                         'Phys. Rev. <strong>49</strong></a>')
        # everything else is escaped, and only http(s) addresses become links
        self.assertEqual(f(r"<script>x</script> \href{javascript:alert(1)}{click} A&B"),
                         "&lt;script&gt;x&lt;/script&gt; click A&amp;B")
        self.assertNotIn('"onmouseover', f(r'\href{https://a.org/"onmouseover="x}{y}'))
        self.assertEqual(f("no LaTeX <b> here"), "no LaTeX &lt;b&gt; here")
        a = '<a href="https://arxiv.org/abs/%s" target="_blank" rel="noopener nofollow">%s</a>'
        self.assertEqual(f("bounds of [Dupuis, arXiv:2105.05342] and (arXiv: quant-ph/9605043v2)."),
                         "bounds of [Dupuis, %s] and (%s)." % (
                             a % ("2105.05342", "arXiv:2105.05342"),
                             a % ("quant-ph/9605043v2", "arXiv: quant-ph/9605043v2")))
        self.assertEqual(f("see https://example.org/x_y. Next"),
                         'see <a href="https://example.org/x_y" target="_blank" rel="noopener nofollow">'
                         'https://example.org/x_y</a>. Next')
        # not twice inside \href and \url
        self.assertEqual(f(r"\href{https://arxiv.org/abs/2105.05342}{arXiv:2105.05342}").count("<a "), 1)
        self.assertEqual(f(r"\url{https://example.org}").count("<a "), 1)

    def test_abstract_html_field(self):
        with tempfile.TemporaryDirectory() as d:
            raw = [{"pid": 1, "title": "T", "abstract": r"An \emph{important} result~\cite{x}."},
                   {"pid": 2, "title": "U", "abstract": "Nothing special."}]
            Path(d, "raw.json").write_text(json.dumps(raw))
            sanitize_hotcrp_json.main([str(Path(d, "raw.json")), "-o", str(Path(d, "out.json")),
                                       "--latex-to-text"])
            out = json.loads(Path(d, "out.json").read_text())
        self.assertEqual(out[0]["abstract"], "An important result.")
        self.assertEqual(out[0]["abstract_html"], "An <em>important</em> result.")
        self.assertNotIn("abstract_html", out[1])


HUGO_TOML = """[params]
    currentYear = 2026

[params.2026]
  city = "Ottawa"
  themeColor = "#ac191c"
  [params.2026.logos]
    jumbo = "/images/2026/logo.png"
    header = "/images/2026/logo.png"
    banner = "/images/2026/missing.jpg"
    social = "/images/2026/logo.png"
  [params.2026.event]
    name = "Example 2026"
    startDate = "2026-01-05"
    venue = "Example Hall"
    [[params.2026.event.deadlines]]
      label = "Submission"
      date = "2025-10-01"

[params.logos]
    footer = "/images/netlify.svg"

[menu]
  [[menu.2026]]
    name = "Home"
    pageRef = '/2026'
  [[menu.2026]]
    name = "Sponsors"
    pageRef = "/2026/partners"

[languages]
"""

PAGES = {
    "_index.md": '---\ntitle: Home\nyear: 2026\n---\n'
                 '{{% jumbo img="/images/2026/Ottawa.jpg" imgLabel="Ottawa"\n'
                 '    logo="/images/2026/logo.png" %}}\n'
                 '{{% partners categories="gold" year=2026 %}}\n'
                 '{{% home-location\n    image="/images/2026/venue.jpg"\n    address="Ottawa" %}}\n'
                 '[history](/2026/history), [old banner](/images/2026/missing.jpg) '
                 'and ![logo](/images/2026/logo.png)\n',
    "venue/_index.html": '---\ntitle: Venue\nyear: 2026\n---\n<p>Ottawa</p>\n',
    "code-of-conduct.md": '---\naliases:\n  - /2026/attend/code-of-conduct/\ntitle: CoC\nyear: 2026\n---\n',
    "attend/registration.md": '---\ntitle: Registration\nyear: 2026\ndraft: false\nmenu:\n    2026:\n'
                              '        parent: attend\n---\n'
                              'Write to 2026@qcrypt.net or pcchairs2026@qcrypt.net in August 2026.\n',
    "speakers/_index.md": '---\ntitle: Speakers\nyear: 2026\n---\n{{< speakers types="invited" year="2026" >}}\n',
    "speakers/invited/Goldin.md": '---\ntitle: Goldin\n---\n',
    "team/org/Alice.md": '---\ntitle: Alice\n---\n',
    "team/_index.md": '---\ntitle: Team\n---\n',
}


class NewYearTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for rel, text in PAGES.items():
            page = self.root / "content" / "2026" / rel
            page.parent.mkdir(parents=True, exist_ok=True)
            page.write_text(text)
        (self.root / "static/images/2026").mkdir(parents=True)
        (self.root / "static/images/2026/logo.png").write_bytes(b"png")
        (self.root / "hugo.toml").write_text(HUGO_TOML)
        (self.root / "data").mkdir()
        (self.root / "assets/style").mkdir(parents=True)
        (self.root / "assets/style/theme-2026.scss").write_text(
            '@use "theme";\n:root {\n    --primary: #ac191c; // Ottawa red\n'
            '    --primary-txt: #ffffff;\n}\n.year-2026 { color: red; }\n')
        self.out = run("new_year.py", "--year", "2027", cwd=self.root)
        self.new = self.root / "content" / "2027"

    def test_pages_copied(self):
        copied = sorted(str(p.relative_to(self.new)) for p in self.new.rglob("*") if p.is_file())
        # plain folders (attend/) are copied, pages inside sections (speakers/, team/) are not
        self.assertEqual(copied, ["_index.md", "attend/registration.md", "code-of-conduct.md",
                                  "speakers/_index.md", "team/_index.md", "venue/_index.html"])

    def test_stand_ins(self):
        home = (self.new / "_index.md").read_text()
        self.assertIn('{{% jumbo img="/images/placeholder/background.svg" imgLabel="Ottawa"\n'
                      '    logo="/images/placeholder/logo.svg" %}}', home)
        self.assertIn('{{% home-location\n    address="Ottawa" %}}', home)  # no venue picture
        params = (self.root / "hugo.toml").read_text().split("[params.2027]")[1].split("[params.logos]")[0]
        self.assertIn('header = "/images/placeholder/header-logo.svg"', params)
        self.assertIn('banner = "/images/placeholder/banner.svg"', params)
        self.assertIn('jumbo = "/images/placeholder/background.svg"', params)
        self.assertIn('social = "/images/2026/logo.png"', params)  # not a stand-in: kept
        self.assertIn('themeColor = "#660038"', params)
        style = (self.root / "assets/style/theme-2027.scss").read_text()
        self.assertIn("--primary: #660038; // stand-in (IAQI maroon)", style)
        self.assertNotIn("Ottawa red", style)
        self.assertIn("--primary-txt: #ffffff;", style)      # the rest stays
        self.assertIn(".year-2027 { color: red; }", style)
        self.assertIn("/images/placeholder/", self.out)       # in the checklist

    def test_page_contents(self):
        home = (self.new / "_index.md").read_text()
        self.assertIn("year: 2027", home)
        self.assertIn("draft: true", home)
        self.assertIn('year=2027 %}}', home)
        self.assertIn("![logo](/images/2026/logo.png)", home)  # existing file: kept
        self.assertIn("(/2027/history)", home)                 # page link: moved
        self.assertIn("(/images/2027/missing.jpg)", home)      # no such file: moved
        self.assertIn('year="2027"', (self.new / "speakers/_index.md").read_text())
        reg = (self.new / "attend/registration.md").read_text()
        self.assertIn("2027@qcrypt.net or pcchairs2027@qcrypt.net in August 2026.", reg)
        self.assertIn("    2027:\n        parent: attend", reg)
        self.assertIn("draft: true", reg)
        self.assertIn("- /2027/attend/code-of-conduct/", (self.new / "code-of-conduct.md").read_text())

    def test_config_blocks_next_to_old_year(self):
        cfg = (self.root / "hugo.toml").read_text()
        self.assertIn("currentYear = 2026", cfg)
        self.assertLess(cfg.index("[params.2027]"), cfg.index("[params.logos]"))
        self.assertLess(cfg.index("[params.2026.logos]"), cfg.index("[params.2027]"))
        self.assertLess(cfg.rindex("[[menu.2026]]"), cfg.index("[[menu.2027]]"))
        self.assertLess(cfg.index("[[menu.2027]]"), cfg.index("[languages]"))
        self.assertIn("pageRef = '/2027'", cfg)
        self.assertIn('pageRef = "/2027/partners"', cfg)

    def test_event_facts_not_copied(self):
        cfg = (self.root / "hugo.toml").read_text()
        self.assertIn('venue = "Example Hall"', cfg)            # the old year keeps them
        self.assertEqual(cfg.count('venue = "Example Hall"'), 1)
        self.assertNotIn("[params.2027.event", cfg)
        self.assertEqual(cfg.count('date = "2025-10-01"'), 1)
        self.assertIn("[params.2027.event]", self.out)            # in the checklist


if __name__ == "__main__":
    unittest.main()
