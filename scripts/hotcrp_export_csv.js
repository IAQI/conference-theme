// Download the accepted submissions of a HotCRP conference as two CSV files,
// for hotcrp_csv_to_json.py (see README.md, "If the JSON download fails").
//
// Use: log in to HotCRP, open any page of the conference (e.g.
// https://hotcrp.example.org/qip2027/search?q=&t=accepted), open the browser's
// developer console (Cmd-Option-J / Ctrl-Shift-J), paste this file and press Enter.
// It only reads (GET requests); nothing in HotCRP changes. Chrome may ask
// whether the site may download multiple files: allow it.
//
// Files: <prefix>-papers.csv and <prefix>-authors.csv in the Downloads folder.
// Move them to the website's private_data/ folder (git-ignored): the authors
// file contains e-mail addresses.
//
// Papers where you have a conflict are not in the "accepted" search, because
// HotCRP hides their decision from you. Either ask a chair without conflicts to
// run this, or list their ids in EXTRA_IDS: they are exported too (with decision
// "Unspecified"), and hotcrp_csv_to_json.py --check-list fills in the decision.
(async () => {
  const SEARCH = "";                // HotCRP search, e.g. "" or "#talk"
  const COLLECTION = "accepted";    // t=accepted
  const EXTRA_IDS = [];             // e.g. [430, 449]: conflicted papers
  // Extra submission fields to include, by name as shown on the submission form:
  const EXTRA_FIELDS = ['"arXiv link(s)"'];
  const PREFIX = (location.pathname.split("/")[1] || "hotcrp");

  const base = location.pathname.replace(/\/[^/]*$/, "/");   // e.g. /qip2027/
  const get = async (path) => {
    const r = await fetch(base + path, { credentials: "same-origin" });
    if (!r.ok) throw new Error(`${r.status} for ${path}`);
    return r.text();
  };
  const search = JSON.parse(await get(
    `api/search?t=${COLLECTION}&q=${encodeURIComponent(SEARCH)}`));
  const ids = [...new Set([...search.ids, ...EXTRA_IDS])];
  const show = ["show:decision", "show:tags", "show:abstract", "show:topics", "show:aufull",
                ...EXTRA_FIELDS.map((f) => "show:" + f)].join(" ");
  const files = {
    [`${PREFIX}-papers.csv`]:
      `search?fn=get&getfn=csv&t=all&q=${encodeURIComponent(show)}&p=${ids.join("+")}`,
    [`${PREFIX}-authors.csv`]: `search?fn=get&getfn=authors&t=all&p=${ids.join("+")}`,
  };
  for (const [name, path] of Object.entries(files)) {
    const text = await get(path);
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([text], { type: "text/csv" }));
    a.download = name;
    document.body.appendChild(a);
    a.click();
    a.remove();
    console.log(`${name}: ${text.length} bytes`);
    await new Promise((resolve) => setTimeout(resolve, 1500));
  }
  console.log(`${ids.length} papers exported`);
})();
