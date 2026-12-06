# alitunc.net

Personal website of Ali Tunç. Static site, bilingual (Dutch at the root, English under `/en/`),
built by `build.py` and hosted on Netlify.

- **Production:** https://alitunc.net (branch `main`)
- **Content editor (CMS):** https://alitunc.net/admin/

---

## 1. Overview

```
content/nl/*.json            ┐
content/en/*.json            │
templates/*.html             │
notes/nl/*.md, notes/en/*.md ├─►  build.py  ─►  dist/  ─►  Netlify  ─►  alitunc.net
css/ js/ images/ vendor/ …   ┘   (checks + build)
```

- `main` is production. Every push to `main` (also a save in the CMS) triggers a Netlify build.
- `build.py` **checks everything first**. If a check fails, the build stops (exit code 1), the
  Netlify deploy fails and **the previous version stays online**. GitHub Actions (`validate`)
  runs the same build on every push and pull request to `main`.
- `dist/` is generated and not in git. Only what is listed in `STATIC` in `build.py` is
  published; sources such as `build.py`, `templates/`, `content/`, `notes/` and
  `content-denylist.txt` are not.
- Site texts live in `content/<language>/` (`content/nl/` and `content/en/`), one file per page,
  each page file with its own `seo` block (title and description for search engines). Dutch and
  English always have the same files, fields and list lengths:

  | CMS (Pagina's) | File | Page (NL / EN) |
  |---|---|---|
  | Algemeen | `site.json` | navigation, footer, contact block, lab-notes texts, 404 page (all pages) |
  | Home | `home.json` | `/` · `/en/` |
  | Expertise | `expertise.json` | `/expertise.html` · `/en/expertise.html` |
  | Over mij | `about.json` | `/over-mij.html` · `/en/about.html` |
  | Projecten | `projects.json` | `/projecten.html` · `/en/projects.html` |
  | CV | `cv.json` | `/cv.html` · `/en/cv.html` |
  | Contact | `contact.json` | `/contact.html` · `/en/contact.html` |
- Code changes: create a branch from `main`, open a pull request, test the deploy preview,
  then merge (squash).
- **404 and redirects:** `build.py` generates `dist/404.html` (Dutch, shown by Netlify for
  every unknown address) and `dist/en/404.html` from `templates/404.html`; texts are in the
  `notfound` block of `site.json` (CMS: Pagina's → Algemeen). Both pages use absolute paths,
  have no canonical/hreflang and are `noindex`. Redirects are in `netlify.toml`
  (`[[redirects]]`, never `force = true`): two old page names (`/diensten.html`,
  `/en/services.html`) and, as the **last** rule, `/en/*` → `/en/404.html` (status 404).
- **Edge function `/api/loc`:** `netlify/edge-functions/loc.js` returns the visitor's own IP
  and approximate location for the LOC bar under the navigation (`js/ip-location.js`). Netlify
  deploys it straight from the repository (it is not in `dist/` and not in `STATIC`); no
  setting in `netlify.toml` is needed. Details in section 7.

## 2. Working locally

Requires Python 3.12 (the same version as Netlify and the GitHub Action).

```powershell
python build.py                          # check + build into dist/
python build.py --list                   # same, and list the contents of dist/
python -m http.server 8000 -d dist       # view at http://localhost:8000
```

`/api/loc` only exists on Netlify (edge function): with `http.server` the LOC bar shows
`ONBEKEND` / `UNKNOWN` and no IP. That is expected.

If the build fails, every problem is listed as a `FOUT:` line with the file and the field
(for `content/`) or the line number (for notes). Fix them all and run it again.

### What the build checks

All rules are described at the top of `build.py`. In short, the build stops when:

- **Structure:** Dutch and English files differ in fields, types or list lengths; a required
  field is empty; an optional field (`note`, `result`, `level`) is filled in one language only;
  the `seo` block is missing.
- **Order:** a list whose order matters to the site (expertise domains, home figures, topology
  nodes) was reordered in one language only.
- **Untranslated:** a longer text (40+ characters) is identical in both languages.
- **Code-bound texts:** terminal commands, topology ids and `{placeholders}` do not match what
  the JavaScript expects.
- **HTML and links:** HTML other than `<strong>`, `<em>`, `<br>`, `<code>` (without attributes);
  links other than `https://`, `mailto:` or `/path`.
- **Hidden characters and whitespace:** text that starts or ends with a space, tab or line
  break; control characters (tab, CR, …); invisible formatting characters (zero-width,
  reading-direction marks, soft hyphen, …). A line break is only allowed in multi-line fields.
  A non-breaking space inside a text is fine. Usually caused by pasting: retype the text.
  Notes must use LF line endings.
- **Forbidden content:** see "Forbidden content (denylist)" in section 3.
- **Notes:** missing or invalid frontmatter, missing `draft:`, missing translation, invalid
  date or slug (drafts are not checked).
- **Uploads:** wrong file type, metadata (EXIF/XMP/IPTC) or larger than 5 MB.
- **security.txt:** `Expires` has passed or is more than 365 days ahead, a required field is
  missing, an e-mail address as contact, CR line endings (see section 7). Within 30 days of
  `Expires` the build only prints a `WAARSCHUWING` line and continues.

## 3. Using the CMS

### Sign in

1. Open https://alitunc.net/admin/
2. Click **Sign In with Token** and paste the personal access token (see section 4).
3. Only sign in on your own devices; never on shared or public computers. Sign out when you
   stop using a device (avatar, top right → **Sign Out**). The token is stored in that browser
   for that address only.

### Write a lab note

1. **Lab notes** → **New**. Each note exists in **Dutch and English**; fill in both tabs.
2. Fields: **Titel** (title), **Datum** (date, same for both languages), **Korte beschrijving**
   (one sentence for the list and for search engines), **Concept (niet publiceren)**, **Tekst**.
3. **Tekst** supports: `##` and `###` headings, bold, italic, `inline code`, links, bulleted
   and numbered lists, quotes and code blocks. Links must start with `https://` or `/`
   (a page on this site). Anything else stops the build. `mailto:` links are technically
   accepted by the link check, but every e-mail address is blocked by the content denylist
   (section 3, "Forbidden content"), so in practice they stop the build too.
4. **Save.** The CMS commits to `main`; the site is updated in 1–2 minutes.

### Edit page texts (Pagina's)

1. **Pagina's** → choose a page (see the table in section 1). The Dutch tab is on the left,
   the English tab on the right; fill in both.
2. Change a text, or add, remove or reorder items in a list. Every field has a short hint.
3. **Save.** The CMS commits both language files at once; the site is updated in 1–2 minutes.

How lists behave in the two languages:

- **Most lists (sync):** adding, removing and reordering an item in one language does the same
  in the other language. The text of each item stays per language: a new item appears **empty**
  on the other tab and must be translated.
- **Technologies (tags) of projects and expertise domains (duplicate):** fill in on the Dutch
  tab only. The English list is locked and copied automatically.
- **Fixed lists** (terminal command chips, help lines, topology nodes): items cannot be added,
  removed or moved, only their texts can be edited.
- **Lists with one text per item** (Over mij paragraphs, CV profile, nmap output): fill in the
  new item in **both** languages **before** saving. If the English item is still empty when
  saving, the CMS leaves it out, the two lists get different lengths and the build fails.
  Fix: remove the new item on the Dutch tab and save, then add it again.

### Concept (draft) and publishing

- **Concept on** = draft: the note is not built, not checked and not online. A half-written
  note never blocks a deploy.
- **Concept off** = publish: all checks apply, and the note must be complete in both languages.
- New notes start with **Concept on**. To publish: open the note, switch Concept off, Save.
- The Concept switch is shared by both languages. On the English tab it is greyed out; the
  value is copied from the Dutch tab when saving.
- Files without a `draft:` line (for example notes written outside the CMS) make the build
  fail on purpose, so nothing is published by accident.
- **Caution with older notes:** for a note whose file has no `draft:` line yet, the switch
  that the CMS *shows* can differ from what it *saves*. After saving, check the frontmatter on
  GitHub (`notes/nl/<slug>.md` and `notes/en/<slug>.md`): `draft: true` or `draft: false`
  must be what you intended.
- Lab notes appear in the navigation only when at least one note is published.

### Slug (file name / URL)

- The slug is created from the title when the note is first saved and cannot be changed later.
- Only `a-z`, `0-9` and hyphens are allowed.
- **Turkish dotless `ı`:** the CMS drops it from the slug (for example `ışık` becomes `s-k`).
  For titles with `ı`, correct the slug by hand when creating the note.

### Forbidden content (denylist)

`content-denylist.txt` (repository root, never published) lists what must never appear on the
site: the current employer, former employers, the home address, phone numbers and e-mail
addresses. `build.py` checks all texts in `content/`, all published lab notes and every
text file that goes online (HTML, JSON, YAML, TXT, XML; not `vendor/` and not the data files
`json/news.json`, `json/globe.json`, `json/topology.json`). A match stops the build and names
the file and field or line; the matched text is only shown partially in the log.

- One term per line: case-insensitive, whole words only.
- Lines starting with `re:` are regular expressions (phone and e-mail patterns are included).
- Lines starting with `#` are comments.

**Editing the list (on your own computer):**

1. Open `D:\mijnwebsite\content-denylist.txt` in Notepad++.
2. Add your terms under "Zelf invullen", one per line, without the leading `#`.
   Add common variants too (with and without legal form, abbreviations, domain name).
3. Save (keep the encoding UTF-8).
4. In PowerShell, in `D:\mijnwebsite`:
   ```powershell
   python build.py                 # must still say OK; otherwise the site contains a match
   git add content-denylist.txt
   git commit -m "content: denylist bijgewerkt"
   git push
   ```
   Commit on a branch and open a pull request if other work is in progress.

The file is in the (private) repository. Do not list secrets in it, only words that must not
appear on the site.

### Images

- **Assets** → **Upload**. Allowed: JPG, PNG, WebP, AVIF. SVG is not allowed.
- Every upload is converted to **WebP** (quality 85, max. 2400 px). This also removes
  EXIF/GPS/camera data. `build.py` rejects any upload that still contains EXIF, XMP or IPTC.
- iPhone photos in **HEIC** cannot be uploaded. Use JPEG
  (iPhone: Settings → Camera → Formats → Most Compatible).
- Maximum 5 MB after conversion.
- Images inside a note are not supported yet (see section 7).

## 4. Access token (PAT)

The CMS signs in with a GitHub **fine-grained personal access token**. No OAuth app is used.

| | |
|---|---|
| Name | `alitunc-cms` |
| Repository access | only `tunc-ali/portfolio` |
| Permissions | Contents: **Read and write** (Metadata: read-only, automatic). Nothing else. |
| Created | 2026-11-21 |
| **Expires** | **2027-02-19** |
| **Renew by** | **2027-02-12** (one week before) |

The token is stored in a password manager. Never paste it in chats, issues, commits or files.

### Renewing (by 2027-02-12)

1. GitHub → avatar (top right) → **Settings** → **Developer settings** →
   **Personal access tokens** → **Fine-grained tokens** → `alitunc-cms`.
2. Click **Regenerate token**, choose an expiration of 90 days, **Regenerate**.
   Check that the repository access and permissions are still as in the table above.
3. Copy the new token into the password manager (replace the old one).
4. On https://alitunc.net/admin/: **Sign Out**, then **Sign In with Token** with the new token.
5. Update the dates in the table above (in a pull request).

### If the token expires

Signing in to the CMS fails. The website itself keeps working. Create or regenerate a token
as above.

### If the token leaks

1. GitHub → Settings → Developer settings → Fine-grained tokens → `alitunc-cms` → **Delete**.
2. Check the recent commits on `main` for changes you did not make.
3. Create a new token with the same settings.

## 5. Updating Sveltia CMS

Sveltia CMS is stored locally in `vendor/sveltia-cms/` with a fixed version (no CDN).
`vendor/README.md` lists the version, the npm integrity value, the SHA-256 checksums and the
update steps. Always test a new version in a deploy preview first (sign in, open a note,
upload an image, check the browser console for CSP errors).

Check the files on Windows:

```powershell
Get-ChildItem vendor -Recurse -File | Get-FileHash -Algorithm SHA256 | Format-Table Hash, Path -AutoSize
```

`.gitattributes` keeps everything under `vendor/` byte for byte, so the hashes also match
after a checkout on Windows.

## 6. Troubleshooting

**"validate failed" e-mail or a failed Netlify deploy**
The site still shows the previous version. Read the `FOUT:` lines:

- GitHub → repository → **Actions** → the failed **validate** run → job **build** → step
  **Controle + build**, or
- Netlify → **Deploys** → the failed deploy → **Deploy log**.

Each line names the file and the field or line. Fix the content in the CMS or in git and save
again. A half-finished note: switch Concept on. A forbidden match is only shown partially
(first two characters and the length).

**Go back to an earlier version of the site**
- Fast: Netlify → **Deploys** → choose an earlier successful deploy → **Publish deploy**.
  Netlify then stops auto-publishing until you click **Start auto publishing** again.
- Permanent: `git revert <commit>` on a branch, pull request, merge.

**The CMS looks broken after an update / errors in the console**
`/admin` has a strict Content Security Policy (see `netlify.toml`). Press F12 → Console and look
for `Refused to …` messages. Only add the exact source that is needed, and only for `/admin`.
Known and harmless: blocked requests to `unpkg.com` (update check, UI translations,
transliteration) and `www.githubstatus.com`.

**"Work with Local Repository" does not work**
Known issue: selecting the repository folder fails with "A repository root directory could not
be selected". Workaround for testing a new `admin/config.yml` before it is online:

```powershell
python -m http.server 8000 --bind 127.0.0.1     # in the repository root, not dist/
```

Open http://127.0.0.1:8000/admin/ and sign in with the token. **This writes to the branch in
`admin/config.yml` on GitHub.** Sign out afterwards. This local page has no security headers (no CSP); use it only
briefly for testing.

## 7. Security summary

- `/admin`: strict CSP (`default-src 'none'`, scripts only from this site, connections only to
  the GitHub API, fonts additionally from `cdn.jsdelivr.net`), `X-Frame-Options: DENY`,
  `frame-ancestors 'none'`, `noindex`, `Cache-Control: no-store`, `Permissions-Policy`,
  `Referrer-Policy: no-referrer`. Also excluded in `robots.txt`.
- `/images/uploads/*`: `nosniff` and a sandbox CSP.
- Site pages: CSP (`default-src 'none'`, everything only from this site, no inline scripts
  or styles, `form-action 'self'`, `frame-ancestors 'none'`), `X-Frame-Options: DENY`,
  `nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy` (all
  device features off), `Cross-Origin-Opener-Policy: same-origin` and
  `Strict-Transport-Security: max-age=31536000; includeSubDomains`. CSS, JS, JSON and
  `vendor/` files get `nosniff`.
  - HSTS: one year, including all subdomains of `alitunc.net`; **never `preload`** (the
    build refuses it; a preload entry takes months to remove). The DNS has only `@` and `www`,
    both HTTPS on Netlify. **Before adding any subdomain, make sure it serves HTTPS**:
    browsers that visited the site refuse plain HTTP on every subdomain for a year.
  - The value has one source: `SITE_HSTS` in `build.py`; the build checks every page rule
    and allows HSTS nowhere else. It only matters on the own domain; deploy previews
    (`*.netlify.app`) get Netlify's own HSTS.
  - Undo: revert the pull request. Browsers keep the policy until `max-age` runs out, so
    to really end it, send `max-age=0` for a while instead of removing the header.
  - The rules in `netlify.toml` list every page path **explicitly**: `/`, `/en/` and each
    page with and without `.html` (Netlify also serves `contact.html` on `/contact`; a
    redirect without `force` does not fire there), plus `/lab-notes/*` and
    `/en/lab-notes/*`. **Never `/*` or `/*.html`**: on Netlify `*` also matches across `/`,
    so `/*.html` hit `/admin/index.html` as well (two CSPs → the CMS breaks). What Netlify
    does when a path matches several rules is not documented.
  - A new page in `PAGES` needs two header rules (with and without `.html`); the build
    names the missing ones.
  - The CSP has one source: `SITE_CSP` in `build.py`. The build fails if `netlify.toml`
    differs, if the page rules are not identical, if a page path has no rule or two, or if
    a `*` is used outside the allowed rules (`ALLOWED_WILDCARDS`).
  - Unknown addresses (404) match no header rule; the two 404 pages therefore carry the same
    CSP as `<meta http-equiv>` (without `frame-ancestors`, which a meta tag cannot set).
  - Something blocked after a change (script, style, image, connection)? Browser console
    (F12) shows "Refused to …" with the directive. Add the source to `SITE_CSP` **and**
    `netlify.toml`; never `'unsafe-inline'` for scripts.
- Notes: HTML in a note is always shown as text, never executed; only safe link types.
- Content denylist (`content-denylist.txt`): employer, address, phone numbers and e-mail
  addresses can never be published by accident.
- Uploads: type checked by content (not by extension), no metadata, size limit.
- Third-party code in `vendor/` is pinned and checksummed.
- GitHub Pages must stay disabled (Settings → Pages → Source: None); it published the
  repository root before.
- Two-factor authentication must be enabled on the GitHub account (the CMS acts with its
  permissions via the token).
- `/api/loc` (edge function, LOC bar): the visitor's IP and location come only from Netlify
  (`context.ip`, `context.geo`); request headers such as `X-Forwarded-For` are never read, so a
  visitor cannot inject a value. No third-party IP service is called. Only `GET` (any other
  method, `HEAD` included → `405` with `Allow: GET`), `Cache-Control: no-store, private`,
  `nosniff`, no CORS header, nothing is logged. Headers are set in the code, because
  `[[headers]]` in `netlify.toml` do not apply to edge function responses.
  Known and accepted: Netlify's own geolocation (`context.geo`) follows an `X-Forwarded-For`
  header sent by the client (tested: a fake value changed country and coordinates, not
  `context.ip`). It only changes the requester's own response, which is not cached or stored.
- LOC bar without city or region (common on mobile IPv6): the full country name is shown in
  the page language (`Intl.DisplayNames`: "België" / "Belgium"), or the country code if that
  fails.
- Edge function limits: the Legacy Free plan includes 1 million edge function invocations per
  month; what happens above that is not clearly documented by Netlify. A visitor makes at most
  one call per browser tab (the result is cached in `sessionStorage`). Check now and then under
  **Usage & billing** (left menu). No payment method is on file, so there can be no overage
  charges. Never click "Add payment method". Never switch to a credit-based plan. If the
  function fails or is blocked, only the LOC bar falls back to `ONBEKEND` / `UNKNOWN`; the
  rest of the site keeps working.
- `/.well-known/security.txt` (RFC 9116): tells security researchers how to report a problem.
  Contact = the contact pages (NL/EN), no e-mail address; `Preferred-Languages: nl, en`;
  `Canonical`; no PGP signature. Served as `text/plain` with `nosniff`.

### security.txt: yearly renewal (by the date in `Expires`, now 2027-11-30)

`Expires` must always be in the future and less than a year ahead. From 30 days before the
date, `python build.py` (and the Netlify deploy log) shows a `WAARSCHUWING`; **after the date
the build fails and nothing can be deployed** until the date is updated.

1. Create a branch from `main`.
2. In `.well-known/security.txt`, set `Expires:` to a new date less than a year ahead, same
   format (e.g. `2028-11-30T23:00:00Z`). Check the contact lines still point to existing pages.
3. `python build.py` must end with `OK` and no `WAARSCHUWING`.
4. Pull request → deploy preview → merge. Update the date in this heading.

## 8. To do

- Fix "Work with Local Repository" (see section 6).
- Corporate web filters: some company networks block `alitunc.net` as an "unknown" or
  uncategorised (newly seen) domain. Request a category at the major filter vendors' public
  site-review pages (generic; no change needed on the site).
- Images inside lab notes (Markdown images in `build.py`).
- Markdown in notes: two spaces at the end of a line → line break (`<br>`).
- News section: RSS-based update of the security news.
- Signed commits: SSH signing key for local commits ("Verified" on GitHub; vigilant mode
  optional).
- Hardening phase (site CSP and security headers: done, see section 7). Remaining:
  - Secret scan of the full git history (gitleaks).
  - Checks on old hosting addresses.
  - Periodic check for other deploy targets connected to the repository (GitHub → Settings →
    Integrations / Applications, webhooks).
