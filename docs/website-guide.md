# Working on a conference website

This guide is for anyone working on a website built on `conference-theme`.
[Hugo](https://gohugo.io/) turns Markdown and data files into a static site,
and the look and the program pages come from this module. The examples are
the three IAQI websites it was written for
([qcrypt-website](https://github.com/IAQI/qcrypt-website),
[tqc-website](https://github.com/IAQI/tqc-website),
[qip-website](https://github.com/IAQI/qip-website)), which
[Netlify](https://www.netlify.com/) builds and publishes on every push; each
of them has a README with what is specific to it (domains, people to ask,
design notes). A new site can start from the theme's
[`exampleSite/`](../exampleSite/) (see the README, "Using the theme for your
conference").

## Working locally

1. Install [Hugo](https://gohugo.io/installation/), [Dart Sass](https://gohugo.io/functions/css/sass/#dart-sass),
   [Go](https://go.dev/dl/) (Hugo downloads this module with it) and Node.js (`npm ci` installs PostCSS),
   for example with `brew install hugo go sass/sass/sass node`. Use the versions in the
   site's `netlify.toml` (`HUGO_VERSION`, `DART_SASS_VERSION`, `GO_VERSION`) or newer;
   the module needs Hugo 0.170.0 or later.
2. Clone the website and run `hugo server`; the site is at http://localhost:1313/.
   `--disableFastRender` rebuilds everything on each change, `--ignoreCache` ignores cached files.
3. Edit the Markdown files in `content/<year>/` and the data files in `data/`.
   The running server shows changes immediately.
4. Push to a branch and open a pull request: Netlify builds a deploy preview.
   Merging into `main` publishes the site.

To try changes to this module in a site before publishing them, clone it next
to the site and run
`HUGO_MODULE_REPLACEMENTS="github.com/IAQI/conference-theme -> $(cd ../conference-theme && pwd)" hugo server`.
The path must be absolute: Hugo looks for a relative one inside the site.
Restart `hugo server` after changing the module's layouts; it does not always
notice them.

## How a site is organised

| path | content |
|---|---|
| `content/<year>/` | one folder per conference year: home page `_index.md`, pages like `call.md`, `registration.md`, `charter.md`, `history.md`, `code-of-conduct.md`, and the sections `team/`, `partners/`, `speakers/`, `sessions/`, `schedule/` |
| `data/` | accepted papers, posters, schedule, rooms, presenters, videos (`<kind>-<year>.json/.yml`), and the footer (`footer.yml`); the schedule categories come from the module's `data/categories.yml`, which a site may override with its own copy |
| `static/images/<year>/` | logos, banner and background of that year |
| `assets/style/theme-<year>.scss` | that year's colours (see [Colours and styles](#colours-and-styles)) |
| `hugo.toml` | site settings, `[params.<year>]` (city, logos, colour, `event` facts for agents) and the menus per year |
| `netlify.toml` | build settings and redirects (`/` to the current year, older years to the archive) |
| `layouts/`, `assets/`, `i18n/` | only files that replace the module's version for this site |

> [!WARNING]
> The top-level folders of `content/` are years, not topics as Hugo recommends,
> so in templates `.Section` is the conference year.

Every content file starts with a [front matter](https://gohugo.io/content-management/front-matter/)
(YAML between `---` lines). The important keys are `title`, `year`, `type`,
`draft` and `menu`. A page with `draft: true` is not published.

Use sensible file names: lowercase, words separated by `-` or `_`
(`eleni_diamanti.md`, `images/logo.png`).

### Shortcodes

Pages use [Hugo shortcodes](https://gohugo.io/content-management/shortcodes/):
`{{%  %}}` for Markdown content (e.g. `jumbo` on the home page), `{{<  >}}` for
HTML (e.g. `button-link`). Some enclose content and have a closing tag
(`{{% jumbo %}}...{{% /jumbo %}}`), others don't (`button-link`).
The most used ones:

| shortcode | used for |
|---|---|
| `jumbo` | the top of the home page: background, logo, date, call-to-action buttons |
| `home-info`, `home-keydates` | the information box and the key dates / website updates tables of the home page |
| `home-location` | the venue: `address=`, optional `image=`, optional `booking_link=` with `booking_note=` |
| `partners` | the sponsors of the year |
| `speakers`, `teams` | the speakers and the committees |
| `button-link` | a button: `label=`, `url=`, `icon=` |
| `papers-accepted`, `posters-accepted` | the accepted papers and posters (see the README); `posters-accepted by-session="true"` groups the posters by poster session |
| `code-of-conduct` | a standard code of conduct: `{{< code-of-conduct name="IAQI Example Conference" />}}`; a site can also keep its own text |

The original theme's documentation of these blocks is in [theme-reference.md](theme-reference.md).

### Menus

The IAQI sites aim for the same top bar (modelled on the IACR conferences,
e.g. https://eurocrypt.iacr.org/2026/):

| top-level | identifier | weight | dropdown (only what exists) |
|---|---|---|---|
| Home | `home` | 10 | – |
| Program ▾ | `program` | 20 | Schedule (added automatically once published) · Accepted papers (10) · Accepted posters (12) · Speakers (20) · Sessions (25) · Call for papers (30) · Presentation & poster instructions (40) |
| Schedule | – | 25 | set in `schedule/_index.md`; appears once that page is published |
| Attend ▾ | `attend` | 30 | Registration (10) · Venue & travel (20) · Accommodation (25) · Student support (30) · Visas (35) · Activities & excursions (40) · Code of conduct (50) · Photos (60) |
| Sponsors | `sponsors` | 40 | – |
| Committees | `committees` | 50 | – |
| About ▾ | `about` | 60 | About the conference / charter (10) · History (20) · Future editions (30) · About the logo (40) · local pages (50+) |

This is the structure each year grows into, not a rule. Early in a year,
before there is a program, it is fine (and common) to show the call for
papers and the registration as top-level items, as QIP 2027 does; once the
papers are accepted, they move into Program ▾ and Attend ▾. `new_year.py`
starts each new year from the previous year's menus.

The parents (Program, Attend, About, and the plain items Home, Sponsors,
Committees) are defined in `hugo.toml` under `[[menu.<year>]]`; a parent with
a dropdown is not a link itself. Pages add themselves under a parent in their
front matter:

```yaml
menu:
    2027:
        parent: program
        weight: 10
```

A menu item can also link to another site; define it in `hugo.toml` with
`url`, and add `newTab = true` under its `params` to open it in a new tab (as
the footer's `newTab` does):

```toml
[[menu.2027]]
  name = "Charter"
  parent = "about"
  weight = 10
  url = "https://example.org/charter"
  [menu.2027.params]
    newTab = true
```

Mind that `parent: #program` is a YAML comment, not a parent. The schedule
page puts itself at the top level (no parent, weight 25); the header also lists
it first under Program.

### Footer

`data/footer.yml` defines the footer. Its links (charter, history, code of
conduct) point to the current year's pages, so every year needs `charter.md`,
`history.md` and `code-of-conduct.md`. Links starting with `https://` are used
as they are. The names shown for charter and history come from the site's
`i18n/en.toml`. The Netlify open-source plan requires a link to a code of conduct.

### Home page

`content/<year>/_index.md` has `type: home` and `layout: home`. It starts with
the `jumbo` block, followed by `home-info`, `home-keydates` (key dates and a
"website updates" table, so that visitors see what changed), `home-location`
and `partners`.

### Team, partners, speakers

- **Team:** one subfolder per committee in `content/<year>/team/`, portraits in
  `team/images/`; `photoURL` points to the picture.
- **Partners (sponsors):** one subfolder per category in `partners/`, logos in
  `logos/`; the `logo` front matter points to the file.
- **Speakers:** one page per invited, tutorial or industry speaker in
  `speakers/<kind>/`, with a unique `key:`. Each talk is a session page
  (`type: sessions`, `format: invited`, ...) in `sessions/` that lists the
  speaker under `speakers: [<key>]`; the speaker's page then shows the talk title.

### Sessions and schedule

Session pages are in `content/<year>/sessions/` (`type: sessions`, `year`,
`format`, optional `chair`, `papers` (paper ids), `posters` (poster ids, for
poster sessions), `speakers`, `tags`). The
schedule page lists them by day and time from `data/schedule-<year>.yml`.
Both are best produced from the program spreadsheet with `generate_schedule.py`;
the [README](../README.md) describes the whole pipeline from the accepted papers
to presenters and videos.

On the schedule, each card is coloured by the session's tag (one per session):

| tag | for | colour variable |
|---|---|---|
| `logistics` | registration, check-in, announcements | `--sched-logistics` |
| `break` | coffee breaks | `--sched-break` |
| `meal` | lunch, dinner, banquet | `--sched-meal` |
| `social` | reception, excursion | `--sched-social` |
| `poster` | poster sessions | `--sched-poster` |
| `plenary` | opening, closing, business meeting, awards | `--sched-plenary` |
| `invited`, `tutorial` | invited and tutorial talks | `--sched-invited`, `--sched-tutorial` |
| `contributed` | contributed talks (`track` works too) | `--sched-contributed` |
| `sponsor` | sponsored talks, exhibition | `--sched-sponsor` |
| `notice` | something to stand out (e.g. check-out) | `--sched-notice` |

A site sets its own colours in `theme-<year>.scss`, e.g.
`:root { --sched-meal: #9BC2E6; }`. A card is a link to its session page only
when that page has something to show (papers, speakers, text, slides or a
video); sessions in parallel are shown side by side with centred titles.

**Topic colours (optional).** To colour contributed sessions by topic area,
add `data/topics-<year>.yml`. Each area has a key, a name, a colour and the
session titles that belong to it; a session page can also name its area with
`topic: <key>`. Cards in an area get a strip in its colour on the left, and a
legend of the areas appears above the schedule. Example (TQC 2026):

```yaml
- key: algorithms
  name: Algorithms
  color: "#e6194b"
  sessions: [Algorithms, Optimization]
- key: cryptography
  name: Cryptography
  color: "#4363d8"
  sessions: [Cryptography, Random Unitaries]
```

Use strong colours that are easy to tell apart (the TQC file uses eight).

### Maths in paper titles and abstracts

Titles and abstracts from HotCRP often contain LaTeX (`$\mathbb{F}_3^n$`). With
`math = true` under `[params]` in `hugo.toml`, MathJax typesets it on the
accepted-papers lists, session pages and schedule cards (`$...$`, `\(...\)`,
`$$...$$`, `\[...\]`). Only paper titles and abstracts are processed, so dollar
amounts in other text stay as they are, and MathJax (from the jsDelivr CDN) is
only loaded on pages where one of them contains maths. A literal dollar sign
in a title or abstract is written `\$`.

## A new year

1. **Design:** a logo, a background image for the home page, a banner for the
   other pages (put them in `static/images/<year>/`) and a main colour. Until
   they exist, the year uses the IAQI stand-ins (below).
2. **Start the year from the previous one:**
   ```sh
   python3 ../conference-theme/scripts/new_year.py --year 2028
   ```
   It copies the previous year's general pages (home, call, registration,
   charter, history, code of conduct, the pages in folders like `attend/` and
   `technical/` and the section pages, but no talks, speakers, committee
   members or sponsors), sets them to `draft: true`, moves `year=` shortcode
   parameters, `<year>@` e-mail addresses and page links to the new year, copies
   `[params.<year>]`, the menus and `theme-<year>.scss` next to the previous
   year's, and prints a checklist. Dates and texts like "QCrypt 2027" are left
   for you; other images and PDFs keep pointing to the previous year until
   replaced. The new year's logos, home page photo and colour are the
   stand-ins below, so nothing of the previous year's design shows up.
3. **Fill in** `[params.<year>]` in `hugo.toml`: `city`, `timeanddate_cityid`
   (from https://www.timeanddate.com/worldclock/personal.html, "Share This
   Personal World Clock"), `themeColor` (same as `--primary`) and the logos.
   Once dates and venue are fixed, add `[params.<year>.event]` (next section);
   `new_year.py` does not copy it.
4. **Colours** in `assets/style/theme-<year>.scss`.
5. **Pages:** update each page in `content/<year>/` and set `draft: false`
   when it is ready. Leave `currentYear` in `hugo.toml` unchanged until then.
6. **Promote the year** once the new site is ready: in `hugo.toml` change
   `params.currentYear`, `params.date` and the `/` redirect under
   `[server]`; in `netlify.toml` change the `/` redirect.
7. **Archive the old year** when it is no longer needed on the live site: see
   [Archiving a year](#archiving-a-year).

During the year: update the call, registration and venue pages as news comes
in, and add a line to the "website updates" table on the home page each time.

## Archiving a year

Past editions live on static archive sites, one per series:
[qcrypt.iaqi.org](https://qcrypt.iaqi.org), [tqc.iaqi.org](https://tqc.iaqi.org)
and [qip.iaqi.org](https://qip.iaqi.org) (GitHub repositories
`IAQI/<series>.iaqi.org`, one folder per year, served by GitHub Pages). A year
moves there once the live site no longer needs it, usually when the year after
next is set up. You can also make the copy earlier, as a frozen snapshot, and
refresh it later (QCrypt 2026 was copied right after the conference).

**Why a static copy.** The live sites are rebuilt from the current theme and
data. A year that stays on the live site keeps changing with every theme
update, and it has to be kept working forever. A static copy is the site as
it was published: plain files that need no build, no Hugo version and no
maintenance, and that keep working when the live site is redesigned.

### The procedure

Work in a fresh branch of the archive repository (examples for QCrypt 2026;
`../qcrypt.iaqi.org` is the archive checkout next to the site):

1. **Make the copy while the year is still live:**
   ```sh
   python3 -I ../conference-theme/scripts/archive_year.py --venue qcrypt --year 2026 \
       --source https://qcrypt.net/2026/ ../qcrypt.iaqi.org
   ```
   It mirrors the year with `wget`, makes the copy self-contained under
   `/2026/` and cleans it up (details below). At the end it lists links that
   still point to the live site and local links whose file is missing. Links
   to the current year on the live site are fine. Missing files are usually
   pages that are only linked from JavaScript; fetch them with `wget` or leave
   them out.
2. **Look at it** in a browser: `cd ../qcrypt.iaqi.org && python3 -m http.server`,
   then open http://localhost:8000/2026/ and click through the home page,
   program, accepted papers, a session page and a PDF.
3. **Landing page:** in the archive's `index.html` (for QIP:
   `previousqips.html`), point the year's row in the past-editions table to
   the static copy (`/2026/`).
4. **Commit and open a pull request** in the archive repository. GitHub Pages
   publishes it within a minute or two of the merge.
5. **QuantumDB:** set the year's `archive_url` (and `archive_program_url`,
   `archive_pc_url`, ... where they apply) in
   `seeds/insert_<series>_conferences.sql` of
   [QuantumDB](https://github.com/IAQI/QuantumDB), and in the production
   database. Then run `archive_discovery.py` (below) again, so the archive's
   `llms.txt` and the year's Event data pick up the final dates and place.
6. **Remove the year from the live site,** in a branch of the Hugo site: delete
   `content/<year>/`, its data files (`data/*-<year>.*`),
   `assets/style/theme-<year>.scss`, and the `[params.<year>]` and
   `[[menu.<year>]]` blocks in `hugo.toml`. Add **two** redirects to
   `netlify.toml`, so that old links and search results keep working:
   ```toml
   [[redirects]]
       from = "/2026"
       to = "https://qcrypt.iaqi.org/2026/"
       status = 301
       force = true
   [[redirects]]
       from = "/2026/*"
       to = "https://qcrypt.iaqi.org/2026/:splat"
       status = 301
       force = true
   ```
7. **Check** after the deploy: `curl -I https://qcrypt.net/2026/schedule/`
   answers `301` with `location: https://qcrypt.iaqi.org/2026/schedule/`, and
   `https://qcrypt.iaqi.org/llms.txt` and `/sitemap.xml` list the year. Search
   Console needs nothing: the archive sites are registered and read their
   sitemaps on their own.

### What `archive_year.py` does to the copy

- **Root assets move into the year.** The live site keeps its stylesheets,
  favicons and some images at the root (`/css/`, `/images/`,
  `/favicon-32x32.png`), shared by all years. In the archive every year has
  its own copy, so these move into `<year>/` and the links to them are
  rewritten (`../css/...` becomes `css/...`). Years never share files in the
  archive, so a later copy cannot break an earlier one.
- **Links become relative.** Absolute links into the year
  (`https://qcrypt.net/2026/...`) become relative, so the copy works on any
  host, including `localhost`. Links to other years stay as they are: the
  archive has those years too, and the live site redirects to them.
- **Subresource-Integrity hashes are removed.** Hugo adds `integrity="sha256-..."`
  to stylesheets. `wget --convert-links` rewrites the `url(...)` references
  inside the CSS, so the file no longer matches its hash and browsers refuse
  to apply it: pages would show without styling.
- **Analytics are removed.** Archived pages must not report visits to anyone,
  so Google Analytics snippets (gtag.js, analytics.js, ga.js) are taken out.
  Only scripts that do nothing else are removed.

### Making the archives readable for search engines and AI agents

`archive_discovery.py` keeps a few files at the root of each archive up to
date. `archive_year.py` runs it, and you can run it on its own, for example
after fixing a year by hand or after QuantumDB has new data:

```sh
python3 -I ../conference-theme/scripts/archive_discovery.py --venue qcrypt ../qcrypt.iaqi.org
```

- **`robots.txt`** welcomes every crawler, AI crawlers included, and points
  to the sitemap. (The `robots.txt` files inside year folders come from the
  original sites; crawlers ignore them, they only read the one at the root.)
- **`sitemap.xml`** lists every archived page and PDF. Search engines use it
  to find pages that no link leads to, such as the many PDFs.
- **`llms.txt`** ([llmstxt.org](https://llmstxt.org)) is a map of the archive
  for LLMs and agents: one section per year with dates, place and key pages
  (program, accepted papers, committees), and links to the structured data in
  [QuantumDB](https://quantumdb.iaqi.org). Agents that want lists of talks,
  authors or committees should use QuantumDB's JSON and CSV exports rather
  than scraping old HTML, and `llms.txt` tells them so.
- **Event data:** each `<year>/index.html` gets a schema.org `Event`
  (JSON-LD, between `<!-- iaqi-archive:event -->` markers) with name, dates,
  place and links to QuantumDB and the original site, the same kind of data
  the live sites publish (see [Information for AI agents](#information-for-ai-agents)).
- **Landing page:** a `<link rel="alternate">` to `llms.txt` and a visible
  "Data (QuantumDB)" link.

Dates and places come from QuantumDB, so a year shows up in `llms.txt` and gets
Event data once it is in QuantumDB. The script is idempotent: running it
again changes nothing unless something changed. Commit its output with a
subject starting with `archive-tools:`, so that the sitemap's "last modified"
dates only count real content changes. With `--strip-analytics` (and
optionally `--year`), it only removes Google Analytics snippets.

### Very old years

For sites that are gone, the archive repositories' READMEs describe how to
recover them from the Wayback Machine (`wget` on a `web.archive.org/web/<timestamp>/`
URL). Recovered years usually need hand fixes (missing images, links to
`web.archive.org`). Commit those first, then run `archive_discovery.py`.

## Information for AI agents

People increasingly ask assistants (ChatGPT, Claude, Perplexity, ...) "when
and where is QCrypt?", "what is the submission deadline?" or "when is X's
talk?". The assistants read the site, so the theme also publishes the key facts
in forms they read reliably:

- **`/llms.txt`** ([llmstxt.org](https://llmstxt.org)): what the conference
  is, the current edition's dates, place and contact, the pages of the year's
  menu (with each page's `description:` front matter, if set), the program data
  and the other editions. `/llms-full.txt` adds the text of the year's pages.
- **JSON-LD** (schema.org) in the head of the home pages (the conference as an
  `Event`) and of session pages (time, room, speakers, papers).
- **`/YEAR/schedule/program.json`, `papers.json` and `program.ics`**: the
  program as data and as a calendar, linked from the schedule page.
- **`/robots.txt`** allows everyone, AI crawlers included.

What a site provides:

```toml
# hugo.toml, above the first [table] (below one, they are ignored):
enableRobotsTXT = true

[outputs]
  home = ["html", "rss", "llms", "llmsfull"]

[params]
  archiveUrl = "https://qcrypt.iaqi.org"   # optional: earlier editions

[params.2026]
  city = "Ottawa, Canada"
  [params.2026.event]                       # every key optional
    name = "QCrypt 2026"
    startDate = "2026-08-24"
    endDate = "2026-08-28"
    timezone = "America/Toronto"            # IANA name; the schedule's times are local
    venue = "Learning Crossroads (CRX), University of Ottawa"
    address = "100 Louis-Pasteur Private, Ottawa, ON K1N 9N3, Canada"
    attendanceMode = "offline"              # offline, online or mixed
    status = "scheduled"                    # or postponed, cancelled, movedOnline
    registrationUrl = "/2026/attend/registration"
    [[params.2026.event.deadlines]]         # one block per deadline
      label = "Submission"
      date = "2026-04-10"
    [[params.2026.event.deadlines]]
      label = "Notification"
      date = "2026-06-01"
```

and in `content/<year>/schedule/_index.md`, once the schedule exists:

```yaml
outputs: [html, rss, programjson, papersjson, programics]
```

Only enter facts the organizers have announced; leave keys out otherwise. The
conference's JSON-LD appears only once `startDate` is set. Without `timezone`,
times are given without UTC offset (and as "floating" local time in the
calendar). Good habits in the content help too: write dates with the year,
state the time zone of the schedule, and give the main pages (call,
registration, schedule) a one-line `description:` in their front matter. It is
used for the page's meta description and in `/llms.txt`.

Check after a build: `public/llms.txt`, `public/robots.txt`,
`public/<year>/schedule/program.json`, and the JSON-LD of a page with
https://validator.schema.org/ (paste the HTML).

### Stand-in images

The theme ships IAQI-branded stand-ins in `assets/images/placeholder/`
(published at `/images/placeholder/`), made in
[IAQI/iaqi-brand](https://github.com/IAQI/iaqi-brand#stand-ins-for-conference-websites).
Each one says what to deliver in its place:

| stand-in | set in | deliver |
|---|---|---|
| `/images/placeholder/background.svg` | `jumbo img=` on the home page | 1920×960 px JPEG, at most 500 KB, subject in the centre (cropped and darkened) |
| `/images/placeholder/logo.svg` | `jumbo logo=` on the home page | SVG, or transparent PNG at least 800 px wide (shown 400 px wide on the photo) |
| `/images/placeholder/header-logo.svg` | `[params.<year>.logos] header` | SVG, or transparent PNG at least 96 px tall (shown 48 px tall, at most 180 px wide) |
| `/images/placeholder/banner.svg` | `[params.<year>.logos] banner` | 2000×800 px JPEG (shown 300 px high, cropped around the centre) |
| `/images/placeholder/person.svg` | `photoURL` of a team member or speaker | square JPEG, at least 400×400 px, face in the centre |
| `/images/placeholder/sponsor.svg` | `logo` of a sponsor | SVG, or transparent PNG at least 600 px wide |

`new_year.py` sets the first four; the theme also falls back to the header
logo, banner, person and sponsor stand-ins when that field is empty. To
replace one, put the real file in `static/images/<year>/` and change the path.
The new year's colour starts as IAQI maroon `#660038` (`--primary` and
`themeColor`). Building the site warns when the current year
(`params.currentYear`) still shows a stand-in. A site can replace a stand-in
everywhere with its own `assets/images/placeholder/<name>.svg`.

## Colours and styles

Each year has `assets/style/theme-<year>.scss`:

```scss
@use "theme";               // the whole shared theme

:root {
    --primary: #ac191c;     // main colour: top bar, buttons, links
    --primary-txt: #ffffff; // text on the main colour
}
// ... any extra rules for this year
```

Optional variables, when buttons or boxes should not use the main colour (as
on QIP 2027, where the top bar is white): `--header-txt`, `--button-bg`,
`--button-txt`, `--box-bg`, `--box-txt`, `--toc-link`.

A site can replace any single style, layout or translation file of the module
by putting its own copy at the same path, e.g. `assets/style/partials/_tags.scss`
(the colours of the schedule categories) or `layouts/partners/list.html`.
Keep such copies few: a fix in the module does not reach a site that has
replaced the file.

## Updating the module in a site

In the site repository, run

```sh
go get github.com/IAQI/conference-theme@<commit>
```

(`hugo mod get -u` fails while the module's own `go.mod` differs), then commit
`go.mod` and `go.sum`. Netlify needs Go for this
(`GO_VERSION` in `netlify.toml`). A site only changes when its pin is updated.
