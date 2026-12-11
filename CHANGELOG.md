# Changelog

Releases are git tags `vX.Y.Z`; a site uses one with
`go get github.com/IAQI/conference-theme@vX.Y.Z`. While the version is 0.x, a
minor release (0.2.0) may need changes in a site; they are listed here under
**Sites must**. Patch releases (0.1.1) never do.

**Every pull request that changes what sites get** (layouts, styles,
shortcodes, i18n, archetypes, data, scripts, `hugo.toml`) adds a line under
*Unreleased* below: what changed, for a site maintainer, with the PR number.
If sites have to change something, add it under **Sites must:**. A GitHub
check reminds you; a maintainer can skip it for changes that sites don't see
with the `no changelog` label.

**To release:** rename *Unreleased* to the new version and date, add an empty
*Unreleased* above it, merge, then
`gh release create vX.Y.Z --target main --notes "<the entry>"`.
Fixes only: next patch version. New features: next minor version.

## Unreleased

- Posters keep their own ids, which may be the same as talk ids (e.g. from a
  separate poster-only HotCRP): videos, proceedings, extended abstracts and
  slides are looked up for talks only, and poster presenters are keyed
  `"poster-<pid>"` in `presenters-YEAR.yml` (`mark_presenters.py`,
  `quantumdb_presenters.py`). Older presenters files still work. Shifting
  poster ids with `adjust_pids.py` is no longer needed (#PR).
- Poster sessions: session pages can list posters (`posters: [ids]`, or a
  `posters` column in the program spreadsheet with ids, ranges, `odd`, `even`
  or `all`); posters link to their session(s), schedule cards show the number
  of posters, `papers.json` and `program.json` include them, and
  `{{< posters-accepted by-session="true" >}}` lists posters by session
  (optional; nothing changes without it) (#PR).

- Menu items can open in a new tab: `newTab = true` under `[menu.<year>.params]`
  in `hugo.toml`, for links to other sites (optional; nothing changes without
  it) (#27).

## v0.2.0 (2026-12-03)

Sites need no changes: the new features are optional.

- LaTeX in paper titles and abstracts (#25), optional:
  - `math = true` under `[params]` typesets `$...$`, `\(...\)`, `$$...$$` and
    `\[...\]` with MathJax, in paper titles and abstracts only. MathJax is
    loaded only on pages where one of them contains maths. Common shorthands
    from authors' preambles (`\eps`, `\poly`, `\Tr`, `\R`, complexity
    classes, ...) are defined. Without `math`, pages are unchanged.
  - `sanitize_hotcrp_json.py --latex-to-text` turns LaTeX text commands
    (`\emph`, `\cite`, accents, quotes) into plain text. Abstracts with
    emphasis, `\href` or arXiv references also get `abstract_html` (escaped
    text with only `<em>`, `<strong>` and http(s) links), which `paper.html`
    shows instead of the plain abstract.
- HotCRP CSV exports as a fallback when HotCRP's JSON download fails (#24):
  `scripts/hotcrp_export_csv.js` downloads the CSVs from a logged-in browser,
  `scripts/hotcrp_csv_to_json.py` turns them into the JSON that
  `sanitize_hotcrp_json.py` reads, checks it against the chairs' list of
  accepted talks and applies corrections. See the README, "If the JSON
  download fails".
- Home page: no overlapping text on narrow screens (#22). The hero (`.jumbo`)
  grows with its content, and `home-info` puts the text above the figures
  below `xl`. Sites with their own `_jumbo.scss` or `_home.scss` (QIP, TQC)
  only get the parts they don't override.
- `scripts/archive_year.py` and `scripts/archive_discovery.py` for the static
  archives of past years, and a guide section "Archiving a year" (#20).
- Docs: the module replacement for local development needs an absolute path
  (`-> $(cd ../conference-theme && pwd)`).
- The changelog is now kept up to date by every pull request; a GitHub check
  reminds contributors (see above).

## v0.1.0 (2026-11-20)

The first release: the shared theme of the QCrypt, TQC and QIP websites,
now set up so that other conferences can use it too.

- Layouts and styles of all pages: home page blocks, team, speakers,
  sponsors, text pages, header, footer, menus.
- The program: schedule (side-by-side parallel sessions, topic colours, time
  zone switch), session pages, accepted papers and posters, presenters,
  videos and slides, all keyed by the HotCRP paper id.
- Scripts from the HotCRP list of accepted papers to a linked schedule, and
  `new_year.py` for setting up a new year.
- Information for search engines and AI agents: JSON-LD (the conference and
  each session as schema.org `Event`, the session's `superEvent` with the
  conference's full details), `/llms.txt`, program exports as JSON and iCal,
  robots.txt.
- New: [`exampleSite/`](exampleSite/), a small fictional conference to start
  a site from, and a "Using the theme for your conference" section in the
  README. GitHub Actions builds it and runs the script tests on every pull
  request.
- Neutral IAQI defaults instead of QCrypt ones: `programFilePrefix` (the
  prefix of older slide file names) now defaults to `"IAQI"`.
- New `comment` shortcode, to comment out long sections of a page (#17).
- The footer no longer shows an empty "Follow us" heading when
  `data/footer.yml` has no `follow` links.

**Sites must:** set `programFilePrefix = "QCrypt"` (or their own prefix) in
`[params]` only if they still have slide files named
`QCrypt<YEAR>TalkSlides<NNN>…`. None of the IAQI sites currently has any.
