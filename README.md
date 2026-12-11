# conference-theme

The shared theme of the [QCrypt](https://github.com/IAQI/qcrypt-website),
[TQC](https://github.com/IAQI/tqc-website) and
[QIP](https://github.com/IAQI/qip-website) websites: the layouts and styles of
all pages, the schedule, session and accepted-papers templates, and the scripts
that take a conference from the HotCRP list of accepted papers to a fully
linked schedule and from one year to the next. It is a
[Hugo module](https://gohugo.io/hugo-modules/); each website imports it and
keeps only its content, data, settings, colours, logos and the few files it
deliberately does differently.

**[docs/website-guide.md](docs/website-guide.md)** explains how to work on
one of the websites: running it locally, how the content is organised, menus,
footer, home page, team, speakers, setting up a new year, colours. This README
covers the program part.

For the program, everything is keyed by the **HotCRP paper id** (`pid`). Here is what the
websites get from that:

- **Schedule.** Each card shows its papers with their authors, the presenting
  author highlighted, the room, and a ▶ Video link once recordings are up.
  Sessions that start at the same time are shown side by side.
- **Session pages.** Each shows the full paper entries (abstract, arXiv,
  extended abstract, proceedings, slides), the chair, the speakers, and the
  embedded recordings.
- **Accepted papers.** Every paper has the anchor `#paper-<pid>` and links to
  the slot where it is presented and to its recording.

## Using the theme for your conference

The theme is not tied to QCrypt, TQC or QIP: any conference can use it
([MIT license](LICENSE)). Its defaults carry neutral IAQI branding (stand-in
images and the IAQI maroon), which you replace with your own.

1. **Install** [Hugo](https://gohugo.io/installation/) 0.170.0 or later,
   [Dart Sass](https://gohugo.io/functions/css/sass/#dart-sass),
   [Go](https://go.dev/dl/) (Hugo downloads the theme with it) and Node.js
   (for PostCSS), e.g. `brew install hugo go sass/sass/sass node`.
2. **Start from the example site:** copy [`exampleSite/`](exampleSite/) to a
   new repository, delete the `replacements = ...` line in its `hugo.toml`,
   then run
   ```sh
   go get github.com/IAQI/conference-theme@v0.2.0   # or a later release
   npm install
   hugo server
   ```
   It is a small fictional conference (made-up people and papers) with the
   pages and data files a site needs: home page, schedule, session pages,
   accepted papers and posters, speakers, committees, sponsors, charter,
   history and code of conduct.
3. **Make it yours:** rename the conference in `hugo.toml` (`title`,
   `[params]`, `[params.YEAR.event]`), your colour in
   `assets/style/theme-YEAR.scss`, your logos under `[params.YEAR.logos]`
   (until then the IAQI stand-ins are shown, with a build warning), and the
   texts in `content/YEAR/`. The [website guide](docs/website-guide.md) explains
   each part; the rest of this README covers the program pipeline from HotCRP.
4. **Updating:** releases are listed in [CHANGELOG.md](CHANGELOG.md). Update
   with `go get github.com/IAQI/conference-theme@vX.Y.Z` and commit `go.mod`
   and `go.sum`. Any file of the theme can be replaced by putting your own
   copy at the same path in your site (`layouts/`, `assets/`, `i18n/`, also
   `assets/images/placeholder/` for the stand-ins).

Parts that only work for the IAQI conferences: `scripts/quantumdb_presenters.py`
(QuantumDB has only QIP, QCrypt and TQC), the title clean-up in
`scripts/fetch_videos.py` (QCrypt/TQC/QIP video titles), and the stand-in
colour that `scripts/new_year.py` puts into a new year. The HotCRP pipeline
(`sanitize_hotcrp_json.py`, `hotcrp_csv_to_json.py`, `generate_schedule.py`, `mark_presenters.py`)
works for any conference that uses HotCRP.

## Contents

| path | what |
|---|---|
| `layouts/` | all page layouts and shortcodes (home page blocks, team, partners, speakers, text pages, header, footer, ...) |
| `layouts/schedule/list.html`, `layouts/sessions/single.html` | the schedule page (`type: schedule`) and a session page (`type: sessions`) |
| `layouts/partials/schedule-session.html`, `paper*.html`, `location.html`, `program/*.html` | schedule cards, paper entries and their helpers (year, videos, slides, paper → session index, merged papers, edition facts, session/paper records for the exports) |
| `layouts/partials/agents/`, `layouts/_default/home.llms*.txt`, `layouts/schedule/list.*.json`, `list.programics.ics`, `layouts/robots.txt` | information for AI agents: JSON-LD, `/llms.txt`, the program exports, robots.txt (see "Using the module in a site") |
| `layouts/shortcodes/papers-accepted.html`, `posters-accepted.html`, `code-of-conduct.html`, `home-*.html`, ... | the shortcodes used in content pages |
| `assets/style/_theme.scss` | the whole stylesheet; a site's `theme-YEAR.scss` starts with `@use "theme";` |
| `assets/style/_program.scss`, `partials/`, `pages/` | the styles, by part of the site |
| `assets/script/`, `assets/icons/` | scripts and icons |
| `archetypes/`, `i18n/en.toml` | page templates for `hugo new`, interface texts |
| `scripts/` | the pipeline scripts below and `new_year.py` (Python 3, `pip install -r requirements.txt`); `archive_year.py` and `archive_discovery.py` for the static archives (standard library only; see the guide, "Archiving a year") |
| `assets/images/placeholder/` | IAQI stand-ins for a new year's images (see the guide, "Stand-in images"), published at `/images/placeholder/` by `layouts/partials/placeholders.html`. They are assets rather than static files because Hugo copies a module's static files read-only, which breaks the next build into the same `public/`. Copied from `placeholders/` of [IAQI/iaqi-brand](https://github.com/IAQI/iaqi-brand), where `tools/placeholders.py` makes them; change them there and copy them over. |
| `docs/` | [website-guide.md](docs/website-guide.md) (working on a site), [theme-reference.md](docs/theme-reference.md) (the original theme's blocks) |

A site keeps its own `assets/style/theme-YEAR.scss` (colours), logos and
favicons, and can override any single file of this module by putting its own
copy at the same path in its `layouts/`, `assets/` or `i18n/` folder.

## Data files (per site, per year)

| file | written by | content |
|---|---|---|
| `data/accepted-papers-YEAR.json` | `sanitize_hotcrp_json.py` | accepted talks: `pid, title, abstract, abstract_html?, authors[{first,last,affiliation}], mergedwith?, options{arxiv-id?, talk-type?}` |
| `data/posters-YEAR.json` | `sanitize_hotcrp_json.py` | accepted posters, same format |
| `data/schedule-YEAR.yml` | `generate_schedule.py` | days → slots `{session, time, end?, location?}` |
| `data/locations-YEAR.yml` | `generate_schedule.py`, then by hand | rooms `{key, label, description?}` |
| `content/YEAR/sessions/<key>.md` | `generate_schedule.py`, then by hand | one page per session: `title, format, tags, chair, papers[pids], posters[poster ids], speakers[keys], note`, plus a free text body |
| `data/presenters-YEAR.yml` | `mark_presenters.py` | `"pid": ["First Last"]` for talks, `"poster-<pid>": [...]` for posters: the presenting author(s) |
| `data/presenters-overrides-YEAR.yml` | by hand | corrections to the above |
| `data/videos-YEAR.yml` | `fetch_videos.py` | `papers: {"pid": {id, presenter?}}` (talks), `sessions: {"key": {id}}` |
| `data/videos-overrides-YEAR.yml` | by hand | corrections to the above |
| `data/proceedings-YEAR.yml` | by hand | `"pid": DOI` (talks) |
| `content/YEAR/extended_abstracts/<pid>_ext_abst.pdf` | by hand | extended abstracts (talks) |
| `content/YEAR/sessions/slides/<pid>.pdf` | by hand | talk slides (older years: `QCrypt<YEAR>TalkSlides<NNN>…`) |
| `content/YEAR/posters/<pid>.pdf` | by hand | poster PDFs |

Older years may still use `data/youtube-YEAR.json` and `videoId`/`videoIds`
in session pages. Both still work.

**Talks and posters are kept apart.** A poster may have the same id as a talk
(e.g. when posters come from a separate poster-only HotCRP that also numbers
from 1). Videos, proceedings, extended abstracts and slides belong to talks
only; presenters of posters are keyed `"poster-<pid>"`; session pages list
talks under `papers:` and posters under `posters:`. Older presenters files
with posters under their bare id still work, as long as no talk has that id.

## From accepted papers to the schedule

Clone this repository next to the website (`~/Web/conference-theme`); the
commands below are run from the website's root folder. Keep raw exports and
registration lists in `private_data/` (git-ignored). They contain e-mail
addresses and decisions about rejected papers, and the repositories are
public.

### 1. Accepted papers and posters (after notification)

Export the accepted submissions from HotCRP as JSON (Search → select all →
Download → JSON) and sanitize them:

```sh
python3 ../conference-theme/scripts/sanitize_hotcrp_json.py private_data/hotcrp-talks.json \
    --decision accept -o data/accepted-papers-2027.json
# posters, e.g. from a separate poster-only HotCRP instance: they keep their own ids,
# which may be the same as talk ids (see "Talks and posters are kept apart" above)
python3 ../conference-theme/scripts/sanitize_hotcrp_json.py private_data/hotcrp-posters.json --decision accept -o data/posters-2027.json
```

`adjust_pids.py` can still shift the poster ids (e.g. by 1000) if you prefer
numbers that differ from the talks', but the posters then no longer show their
HotCRP numbers.

Useful options: `--search-arxiv` looks up the arXiv id of each paper (slow:
3 s per paper), `--talk-type-from-decision` sorts papers into long-plenary /
plenary / talk (QIP), and `--keep KEY` publishes an extra field. Only the fields shown by
`--list-kept-fields` (title, abstract, author names and affiliations, topics)
are published; everything else in the export is dropped. If the export
contains decisions, `--decision` (or `--all`) is required. Merged submissions (HotCRP tag
`merge-108-377`) become `mergedwith`.

`--latex-to-text` turns LaTeX text commands in titles and abstracts into
plain text: `\cite` is removed, accents, ``` ``quotes'' ```, `--` and `~` become
characters, and maths in `$...$` stays for MathJax (`math = true`, see the
guide). An abstract with `\emph`/`\textit`, `\textbf`, `\href` or an arXiv reference also gets
`abstract_html`, which the paper template shows instead: the same text,
HTML-escaped, with only `<em>`, `<strong>` and links to http(s) addresses added.
References like `arXiv:2105.05342` and bare http(s) addresses become links too.
Do not edit `abstract_html` by hand: the template shows it as HTML.

#### If the JSON download fails: CSV exports instead

HotCRP's JSON download can fail on the server. For QIP 2027, Download → JSON
and the API (`/api/paper`) gave HTTP 500 for every paper. The CSV downloads
still worked, and `hotcrp_csv_to_json.py` turns them into the same JSON
(standard library only):

1. **Download.** Log in to HotCRP, open the conference's search page, open the
   browser's developer console and paste `scripts/hotcrp_export_csv.js` (an AI
   assistant with access to your browser can run it too). It only reads from
   HotCRP. It downloads `<conference>-papers.csv` (title, decision, abstract,
   topics, tags, arXiv field) and `<conference>-authors.csv` (names,
   affiliations, e-mail addresses) of the accepted papers. Let Chrome download
   multiple files if it asks, and move both files into `private_data/`. If the
   arXiv field of the submission form has another name, change `EXTRA_FIELDS`
   at the top of the snippet.
2. **Conflicts.** Papers where you have a conflict are missing from
   "Accepted", because HotCRP hides their decision from you ("Unspecified").
   Ask a chair without conflicts to run the export, or find their ids with a
   title search and list them in `EXTRA_IDS`; `--check-list` then takes their
   decision from the chairs' list.
3. **Build and check** against the chairs' list of accepted talks, applying
   corrections:

   ```sh
   python3 ../conference-theme/scripts/hotcrp_csv_to_json.py \
       --papers private_data/qip2027-papers.csv --authors private_data/qip2027-authors.csv \
       --check-list private_data/accepted-talks.md \
       --corrections private_data/qip2027-corrections.json \
       -o private_data/qip2027-accepted.json
   ```

   The list is Markdown: per talk a numbered `**title**` line followed by an
   authors line, `**N merged submissions**` followed by a `**title**` and
   authors line per paper for merged talks, and plenary talks under a heading
   that contains "plenary". The script reports papers missing on either side,
   differing author lists, plenary or merge mismatches, authors without
   affiliation, names in capitals, missing arXiv links and stray braces in
   titles. Merged talks in the list become `merge-<pid>-<pid>` tags, since
   HotCRP's own merge tags are often missing. Put fixes for errors in HotCRP
   into the corrections file rather than editing the output, so that a fresh
   export can be rebuilt:
   `{"25": {"title": "…"}, "949": {"authors": {"0": {"first": "Gilad", "last": "Gour"}}}, "1471": {"authors": {"*": {"affiliation": "IonQ Inc."}}}}`
   (author positions start at 0, `*` is every author). `{"1155": {"replace": {"\\new ": "\\neq "}}}`
   replaces text in the title and abstract, e.g. a macro from the authors' own
   preamble that MathJax does not know (common ones are defined in
   `layouts/partials/math.html`).
4. **Sanitize** the result with `sanitize_hotcrp_json.py` as above.

The pages `{{< papers-accepted year=2027 >}}{{< /papers-accepted >}}` and
`{{< posters-accepted year=2027 >}}{{< /posters-accepted >}}` show the lists right away.
Once there are poster sessions (see below), each poster links to its session(s),
and `{{< posters-accepted year=2027 by-session="true" >}}{{< /posters-accepted >}}`
lists the posters under one heading per poster session.

### 2. The program (once the PC has fixed the schedule)

Keep the program in **one spreadsheet**, one row per slot (e.g. a shared
Google Sheet that the PC chairs fill in), exported as `program/program-2027.csv`:

| day | time | end | session | title | format | tags | location | chair | papers | speakers | note | posters |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2027-08-23 | 09:00 | 10:15 | tutorial/Smith | | tutorial | | Room 140 | Jane Doe | | Smith | | |
| 2027-08-23 | 10:15 | 10:45 | | Coffee Break | break | break | Lobby | | | | | |
| 2027-08-23 | 10:45 | 12:15 | contributed/1a | Contributed talks 1a: QKD | contributed | | Room 140 | Ann Chair | 12 7 31 | | | |
| 2027-08-23 | 14:00 | 14:20 | | | contributed | | Room 140 | | 63 | | | |
| 2027-08-23 | 16:00 | 17:30 | poster/a | Poster session A | poster | poster | Foyer | | | | | odd |

- **session** names the page `content/YEAR/sessions/<session>.md`.
  - If it is empty and the slot has one paper, it becomes `contributed/<pid>`
    and the page takes the paper's title.
  - Otherwise it becomes `stuff/<slug of title>`.
  - A session that happens several times (coffee breaks) is one page used by
    several rows.
- **papers** and **speakers** are separated by spaces. Speaker keys are the
  `key:` of the pages in `content/YEAR/speakers/`.
- **posters** (optional column) puts posters of `data/posters-YEAR.json` into a
  poster session: ids, ranges (`7-500`), `odd`, `even` or `all`, separated by
  spaces. A poster may be in several sessions. The session page lists its
  posters, the schedule card shows how many there are.
- **location** is the room as displayed. Rooms get keys in
  `data/locations-YEAR.yml`, where you can add a `description`.
- **Parallel sessions** are simply rows with the same day and time; they are
  shown side by side.

```sh
python3 ../conference-theme/scripts/generate_schedule.py --year 2027 --program program/program-2027.csv --check   # report only
python3 ../conference-theme/scripts/generate_schedule.py --year 2027 --program program/program-2027.csv
```

The generator writes `data/schedule-2027.yml` and `data/locations-2027.yml`,
and creates or updates the session pages. It reports paper ids that are not
in the accepted list and accepted papers that are not scheduled, and likewise
for posters once some row has posters.

**Re-run it after every change to the spreadsheet; it is safe to repeat.**
- **Session pages:** in pages that already exist, it only updates the keys
  above, and only when the cell is not empty. Abstracts, biographies and other
  text you added by hand stay.
- **Schedule file:** edit the spreadsheet, not `schedule-2027.yml`, which is
  rewritten every time.

### 3. Presenters (once registration closes)

Ask for the registration export with the questions *"Will you be presenting?"*
(talk / poster / both / no) and *"Title of presentation"*, then:

```sh
python3 ../conference-theme/scripts/mark_presenters.py --year 2027 \
    --registrations private_data/registrations.xlsx private_data/registrations-late.csv
```

- **Matching:** the script matches each declared title to an accepted paper
  (talks) or poster, then uses the person's name to pick the author. It writes
  `data/presenters-2027.yml`, with talks under their id and posters under
  `poster-<id>`.
- **Unresolved rows** are listed for a human. Put decisions in
  `data/presenters-overrides-2027.yml` (`"63": ["Joseph Carolan"]`,
  `"poster-63": ["Ada Lovelace"]`); they always win.
- **Without registrations:** if the presenters are known otherwise, fill only
  the overrides file and run the script without `--registrations`.
- **Display:** presenters are shown in **bold** on paper lists and in
  *italics* on schedule cards.

**Alternatively, from [QuantumDB](https://quantumdb.iaqi.org).** IAQI's
database of the three conferences records who presented each talk (CC0 data).
Once a conference is entered there:

```sh
python3 ../conference-theme/scripts/quantumdb_presenters.py --venue qcrypt --year 2027
```

It matches QuantumDB's publications to the accepted papers by title, writes
`data/presenters-2027.yml` with the names spelled as in your data, and also
applies the overrides file. It reports publications it cannot match, and any
recording whose YouTube id differs from `data/videos-2027.yml`. On TQC 2026
its result agreed exactly with the registration-based one for the 125 papers
both sources cover. Use one script or the other, since both write the same file.

### 4. After the conference

- **Videos.** Upload the recordings to YouTube in one or more playlists, then
  run:

  ```sh
  python3 ../conference-theme/scripts/fetch_videos.py --year 2027 --playlist "https://www.youtube.com/playlist?list=..."
  ```

  - **Requirements and options:** it needs [yt-dlp](https://github.com/yt-dlp/yt-dlp).
    Repeat `--playlist` for every playlist (QIP has one per track).
  - **Matching:** it matches video titles against paper titles and session
    titles. Prefixes like "Invited Talk:", "[QCrypt2025]" or "Speaker Name:"
    are understood.
  - **Corrections:** videos it cannot place are listed. Put corrections in
    `data/videos-overrides-2027.yml`, for example `"26": {id: lZlPoEpRLF0}`,
    or `"70": null` to drop a match.
  - **Re-running:** run it again whenever more videos are uploaded.
- **Slides:** `content/2027/sessions/slides/<pid>.pdf` (per paper) or
  `presentation: /2027/...pdf` in a session page.
- **Poster PDFs:** `content/2027/posters/<pid>.pdf`.
- **Proceedings:** `data/proceedings-2027.yml` with `"pid": DOI`.
- **Extended abstracts:** `content/2027/extended_abstracts/<pid>_ext_abst.pdf`.

The links appear automatically on the schedule, the session pages and the
accepted lists.

## Using the module in a site

In `hugo.toml` (no `theme =` line):

```toml
[module]
  [[module.imports]]
    path = "github.com/IAQI/conference-theme"
```

Then, once per site:

```sh
hugo mod init github.com/IAQI/<site>-website
hugo mod get github.com/IAQI/conference-theme@main
```

Commit `go.mod` and `go.sum`: they pin the exact version of the module. Hugo
downloads that version at build time, which needs [Go](https://go.dev/dl/):
locally, and on Netlify via `GO_VERSION` under `[build.environment]` in
`netlify.toml`. The same section sets `HUGO_VERSION` (at least the `min` in this
module's `hugo.toml`, currently 0.170.0) and `DART_SASS_VERSION`, once for all
build contexts.

Each year's stylesheet `assets/style/theme-YEAR.scss` in the site:

```scss
@use "theme";
:root { --primary: #ac191c; --primary-txt: #ffffff; }
```

and the site's `i18n/en.toml` names its charter and history pages
(`footer_charter`, `footer_history`).

- **Updating:** `go get github.com/IAQI/conference-theme@<commit>` (`hugo mod
  get -u` fails while the module's own `go.mod` differs), then commit
  `go.mod` and `go.sum`. A site only changes when its pin is updated.
- **Local work on the module:** to preview changes to the module itself in a
  site, run
  `HUGO_MODULE_REPLACEMENTS="github.com/IAQI/conference-theme -> $HOME/Web/conference-theme" hugo server`.

Optional site parameters (`[params]` in `hugo.toml`):

| parameter | default | effect |
|---|---|---|
| `programFilePrefix` | `"IAQI"` | prefix of older slide files `<prefix><YEAR>TalkSlides<NNN>…` |
| `programScheduleSpeakers` | `true` | show speaker photos on schedule cards |
| `archiveUrl` | none | where earlier editions are archived (e.g. `https://qcrypt.iaqi.org`), listed in `/llms.txt` |
| `organizer` | none | `{name, url}` of the organizing body, in the conference's JSON-LD |
| `math` | `false` | typeset LaTeX in paper titles and abstracts with MathJax (see the guide, "Maths in paper titles and abstracts") |
| `[params.YEAR.event]` | none | facts of an edition for search engines and AI agents: `name, startDate, endDate, timezone, venue, address, attendanceMode, status, registrationUrl` and `[[params.YEAR.event.deadlines]]` blocks `{label, date}`. See the guide, "Information for AI agents" |

Outputs for AI agents and other programs (output formats defined in this
module's `hugo.toml`; a site switches them on, since Hugo does not merge
`[outputs]` from modules):

| output | switched on by | content |
|---|---|---|
| `/robots.txt` | `enableRobotsTXT = true` (above the first `[table]` in `hugo.toml`) | allows everyone, points to the sitemap and `/llms.txt` |
| `/llms.txt`, `/llms-full.txt` | `[outputs] home = ["html", "rss", "llms", "llmsfull"]` | site summary (https://llmstxt.org): current edition, pages from the year's menu, program data, other editions; the full version adds the text of the year's pages |
| `/YEAR/schedule/program.json`, `papers.json`, `program.ics` | `outputs: [html, rss, programjson, papersjson, programics]` in `content/YEAR/schedule/_index.md` | the schedule with talks and papers, the accepted papers and posters, the schedule as a calendar; linked from the schedule page |
| JSON-LD in every page's head | `[params.YEAR.event]` with `startDate` (conference); the schedule (sessions) | schema.org `Event` for the conference on the home pages, and for each session with its papers as `ScholarlyArticle` |

## Tests

```sh
python3 -m unittest discover tests
```

The templates are checked by building [`exampleSite/`](exampleSite/)
(`cd exampleSite && npm install && hugo`); GitHub Actions runs both on every
pull request (`.github/workflows/check.yml`). Larger changes are also checked
by building the three IAQI websites before and after and comparing the HTML.
