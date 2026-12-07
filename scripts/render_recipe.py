#!/usr/bin/env python3
"""Render a cleaned recipe (JSON) into a one-page, print-ready HTML card.

Usage:
    python3 render_recipe.py recipe.json -o card.html [--pdf]

Optional PDF output uses headless Chrome/Chromium if installed; otherwise the HTML
can be printed to PDF from any browser.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

VOLUME_RE = re.compile(r"\b(cups?|tbsp|tablespoons?|tsp|teaspoons?)\b", re.I)
WEIGHT_RE = re.compile(r"\(\s*\d[\d.]*\s*g\s*\)", re.I)
PREP_RE = re.compile(
    r"\b(shredded|grated|diced|chopped|minced|sliced|peeled|quartered|halved|matchsticks)\b",
    re.I,
)


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return slug or "recipe"


def domain_of(url: str) -> str:
    return urlparse(url).netloc.removeprefix("www.") or url


def lint(recipe: dict) -> list[str]:
    """Flag volumes without gram equivalents and prep that may have been missed."""
    warnings = []
    for i, line in enumerate(recipe.get("ingredients", []), 1):
        if VOLUME_RE.search(line) and not WEIGHT_RE.search(line):
            warnings.append(f"ingredient {i}: bare volume — {line}")
    if not recipe.get("prep"):
        prepped = [line for line in recipe.get("ingredients", []) if PREP_RE.search(line)]
        if prepped:
            warnings.append(f"prep list is empty but ingredients describe prep — {prepped}")
    return warnings


def meta_items(recipe: dict) -> list[str]:
    items = []
    source_url = recipe.get("source_url", "")
    source_name = recipe.get("source_name") or domain_of(source_url)
    if source_url:
        items.append(f'Source: <a href="{esc(source_url)}">{esc(source_name)}</a>')
    if recipe.get("yield"):
        items.append(f"Yield: {esc(recipe['yield'])}")
    labels = (("prep", "Prep"), ("cook", "Cook"), ("total", "Total"))
    times = recipe.get("times") or {}
    for key, label in labels:
        if times.get(key):
            items.append(f"{label}: {esc(times[key])}")
    return items


def render(recipe: dict) -> str:
    title = recipe.get("title", "Untitled recipe")
    ingredients = recipe.get("ingredients", [])
    steps = recipe.get("steps", [])
    notes = recipe.get("notes", [])
    prep = recipe.get("prep", [])
    meta = "".join(f"<span>{item}</span>" for item in meta_items(recipe))

    prep_html = ""
    if prep:
        prep_items = "".join(f"<li>{esc(item)}</li>" for item in prep)
        prep_html = (
            '<section class="prep"><h2>Preparation</h2>'
            f"<ul>{prep_items}</ul></section>"
        )

    ing_html = "".join(f"<li>{esc(line)}</li>" for line in ingredients)
    step_html = "".join(f"<li>{esc(step)}</li>" for step in steps)
    notes_html = ""
    if notes:
        notes_html = (
            '<section class="notes"><h2>Notes</h2><ul>'
            + "".join(f"<li>{esc(note)}</li>" for note in notes)
            + "</ul></section>"
        )

    source_url = recipe.get("source_url", "")
    footer = f"<footer>{esc(source_url)}</footer>" if source_url else ""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<style>
  @page {{ size: letter; margin: 11mm; }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    color: #15181a;
    font: 10pt/1.36 "Helvetica Neue", Helvetica, Arial, sans-serif;
  }}
  .card {{ max-width: 7.1in; margin: 0 auto; }}
  header {{
    border-bottom: 1.2pt solid #1d4d33;
    padding-bottom: 7pt;
    margin-bottom: 11pt;
  }}
  h1 {{
    margin: 0 0 5pt;
    font: 700 18pt/1.1 Georgia, "Times New Roman", serif;
    letter-spacing: .2pt;
  }}
  .meta {{ font-size: 8.4pt; color: #4d5852; }}
  .meta span + span::before {{ content: " · "; color: #9aa49e; }}
  a {{ color: inherit; text-decoration: none; }}
  .prep {{
    margin: 0 0 11pt;
    padding: 8pt 11pt;
    background: #f4f8f5;
    border-left: 2pt solid #1d4d33;
    break-inside: avoid;
    page-break-inside: avoid;
  }}
  .prep h2 {{ margin-bottom: 4pt; }}
  .prep ul {{ margin: 0; padding-left: 14pt; }}
  .prep li {{ margin: 0 0 2pt; }}
  .grid {{
    display: grid;
    grid-template-columns: 34% 1fr;
    column-gap: 20pt;
    align-items: start;
  }}
  h2 {{
    margin: 0 0 8pt;
    font: 700 8.4pt/1.2 "Helvetica Neue", Helvetica, Arial, sans-serif;
    text-transform: uppercase;
    letter-spacing: 1.1pt;
    color: #1d4d33;
  }}
  ul, ol {{ margin: 0; padding-left: 15pt; }}
  li {{ margin: 0 0 5pt; break-inside: avoid; page-break-inside: avoid; }}
  ol li::marker {{ font-weight: 700; color: #1d4d33; }}
  .notes {{ margin-top: 11pt; }}
  footer {{
    margin-top: 12pt;
    padding-top: 6pt;
    border-top: .5pt solid #c8d0ca;
    font-size: 7.4pt;
    color: #6a746e;
    overflow-wrap: anywhere;
  }}
  @media screen {{
    body {{ background: #efefeb; padding: 24pt; }}
    .card {{
      background: #fff;
      padding: 28pt 30pt;
      box-shadow: 0 1pt 8pt rgba(0, 0, 0, .12);
    }}
  }}
  @media print {{
    body {{ background: #fff; }}
    .card {{ max-width: none; padding: 0; box-shadow: none; }}
  }}
</style>
</head>
<body>
<main class="card">
  <header>
    <h1>{esc(title)}</h1>
    <div class="meta">{meta}</div>
  </header>
  {prep_html}
  <div class="grid">
    <section class="ingredients">
      <h2>Ingredients</h2>
      <ul>{ing_html}</ul>
    </section>
    <section class="steps">
      <h2>Method</h2>
      <ol>{step_html}</ol>
    </section>
  </div>
  {notes_html}
  {footer}
</main>
</body>
</html>
"""


def write_pdf(html_path: Path, pdf_path: Path) -> None:
    binary = next(
        (b for b in ("google-chrome", "chromium", "chromium-browser") if shutil.which(b)),
        None,
    )
    if binary is None:
        raise RuntimeError(
            "No Chrome/Chromium found. Print the HTML to PDF from a browser instead "
            "(Ctrl/Cmd+P → Save as PDF; US Letter, margins default)."
        )
    cmd = [
        binary,
        "--headless=new",
        "--no-sandbox",
        "--disable-gpu",
        "--no-first-run",
        "--no-pdf-header-footer",
        "--virtual-time-budget=5000",
        f"--print-to-pdf={pdf_path}",
        html_path.as_uri(),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if result.returncode != 0 or not pdf_path.exists():
        raise RuntimeError(
            f"PDF generation failed: {result.stderr.strip() or result.stdout.strip()}"
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recipe", type=Path, help="JSON file with the cleaned recipe")
    parser.add_argument("-o", "--output", type=Path, help="Output HTML path")
    parser.add_argument("--pdf", action="store_true", help="Also write a PDF")
    args = parser.parse_args()

    try:
        recipe = json.loads(args.recipe.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: could not read {args.recipe}: {exc}", file=sys.stderr)
        return 1

    missing = [k for k in ("title", "ingredients", "steps") if not recipe.get(k)]
    if missing:
        print(f"error: missing required field(s): {', '.join(missing)}", file=sys.stderr)
        return 1

    out = args.output or Path(f"{slugify(recipe['title'])}.html")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(recipe), encoding="utf-8")
    print(f"wrote {out}")

    for warning in lint(recipe):
        print(f"lint: {warning}", file=sys.stderr)

    if args.pdf:
        pdf = out.with_suffix(".pdf")
        try:
            write_pdf(out, pdf)
            print(f"wrote {pdf}")
        except (RuntimeError, subprocess.SubprocessError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
