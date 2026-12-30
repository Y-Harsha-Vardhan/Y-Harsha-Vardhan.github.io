# Harsha Vardhan: Portfolio

Source for my personal portfolio site, live at **https://y-harsha-vardhan.github.io**.

I'm a third-year CS undergrad (Honours) at IIT Bombay. The site covers my projects, experience, skills, and resumes, and has a contact form.

## What's on the site

- **Six projects** with a quick-summary popover on each card and a full writeup page per project (`assets/writeups/`):
  - AI Chess Bot (C++17)
  - Quant backtester (Summer of Quant)
  - Freight CRM (freelance, Ocean Transworld)
  - Pseudorandom error-correcting codes (research)
  - Advanced algorithms
  - Graph routing
- **Two resume tracks**, SWE and Quant, as PDFs in `assets/resumes/`.
- **Course and project reports** as PDFs in `assets/reports/`.
- **Competitive programming stats** pulled live from the Codeforces API (handle `Rubberman`), with a cached fallback.
- **Contact form** that posts to Formspree.

## Tech

No framework and no build step: plain HTML, CSS, and vanilla JavaScript.

| Part | Details |
| --- | --- |
| Markup | `index.html` is the whole homepage, and each writeup is a standalone HTML file |
| Styles | `assets/css/style.css` for the site, `assets/css/writeup.css` for writeups |
| Scripts | `assets/js/script.js` (scroll reveals, project popovers, Codeforces stats, contact form) and `assets/js/writeup.js` |
| Icons and fonts | Ionicons 5 from unpkg, plus Inter, Space Grotesk, and JetBrains Mono from Google Fonts |
| Hosting | GitHub Pages, served straight from `main` |

## Repo layout

```
index.html            homepage
assets/
  css/                site and writeup styles
  js/                 site and writeup scripts
  images/             project screenshots, icons, avatar
  writeups/           one HTML page per project
  reports/            PDF reports
  resumes/            QUANT.pdf, SOFTWARE.pdf (old/ holds earlier versions)
profile/README.md     source for my GitHub profile README
tools/
  add_resume_header.py  adds the IIT Bombay header block to resume PDFs
  update_prs.py         refreshes the open-source PR counts and lists
  pr_notes.json         short descriptions for PRs in those lists
IMPROVEMENTS.md       action plan and status of remaining site work
```

## Running it locally

Nothing to install. Open `index.html` in a browser, or serve the folder so that relative paths and `fetch` behave like production:

```sh
python3 -m http.server 8000
# then visit http://localhost:8000
```

## Updating content

- **Projects:** edit the card in `index.html` (its `data-summary` attribute is the popover text) and the matching page in `assets/writeups/`.
- **Open-source PRs:** `.github/workflows/update-prs.yml` checks for PR changes every Monday and runs `tools/update_prs.py` only if there are any. It commits the result, so pull before editing. New merged PRs appear under "Recently merged" in `assets/writeups/open-source.html` until you write them up there by hand. Don't edit between the `oss:` markers; set a PR's description in `tools/pr_notes.json` instead.
- **Resumes:** replace `assets/resumes/SOFTWARE.pdf` or `assets/resumes/QUANT.pdf`. The links in the hero and the Resume section point to these filenames.
- **Resume header tool:** `tools/add_resume_header.py` needs PyMuPDF (`pip install pymupdf`). Its input and output folders are hard-coded near the top of the script, so edit them for your machine.
- **Roadmap:** `IMPROVEMENTS.md` lists what's left to do, who does each item, and in what order.

## Contact

- GitHub: https://github.com/Y-Harsha-Vardhan
- Codeforces: https://codeforces.com/profile/Rubberman
- Email and the contact form are on the [site](https://y-harsha-vardhan.github.io/#contact).

## License

MIT. See [LICENSE](LICENSE).
