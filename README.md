# Clean Recipe

Turn any online recipe URL into a clean, one-page, print-ready recipe card.

Recipe sites bury the food under stories, ads, ratings, and life advice. This skill strips all of that away and keeps only what a cook needs: the title, source, yield, times, ingredients, and short numbered steps — laid out on US Letter paper with ingredients on the left and the method on the right. Where an ingredient line assumes work has already happened ("2 carrots, peeled and diced"), that work is pulled into a **Preparation** list at the top.

## What It Produces

- A single self-contained `.html` file with no external CSS, images, or fonts, sized for US Letter.
- A `.pdf` as well when requested.
- Content: title, source URL, yield, prep/cook/total times, an optional Preparation list, ingredients with gram equivalents for volume measures, and numbered steps.
- Nothing else: no photos, ratings, reviews, headnotes, ads, nutrition panels, or editorial asides.

## When It Triggers

The skill activates whenever a recipe needs decluttering, printing, or saving:

- "Clean up this recipe"
- "Make this printable"
- "Remove the story from this recipe"
- A bare recipe link pasted into the conversation

It handles URL input and pasted recipe text alike.

## How It Works

1. **Fetch and isolate** the recipe block from the page; if the fetch is blocked or paywalled, ask for the text instead of guessing.
2. **Light-edit** the author's ingredients and steps: keep quantities, temperatures, times, and doneness cues; delete marketing and commentary.
3. **Pull preparation to the top** — convert ingredient descriptors ("shredded", "finely sliced", "peeled") into imperative prep tasks, without inventing work or duplicating steps the method already performs.
4. **Add gram equivalents** for cup/tbsp/tsp measures, sourced only from `references/weight-table.md`.
5. **Write the recipe JSON and render** the card.
6. **Verify** the output: right title, all ingredients, consecutively numbered steps, no site chrome, no empty sections.

## Usage

The renderer takes a small JSON file and writes the card:

```bash
python3 scripts/render_recipe.py recipe.json -o card.html
```

Add `--pdf` to also produce a PDF (requires headless Chrome/Chromium; without one, the script explains how to print the HTML from a browser).

### Recipe JSON

```json
{
  "title": "Classic Chocolate Chip Cookies",
  "source_url": "https://www.kingarthurbaking.com/recipes/classic-chocolate-chip-cookies-recipe",
  "source_name": "King Arthur Baking",
  "yield": "36 cookies",
  "times": {"prep": "12 min", "cook": "12 min", "total": "36 min"},
  "prep": [],
  "ingredients": [
    "2/3 cup (142 g) light brown sugar, packed",
    "8 tablespoons (113 g) unsalted butter"
  ],
  "steps": [
    "Preheat the oven to 375°F. Lightly grease or line two baking sheets."
  ],
  "notes": []
}
```

`title`, `ingredients`, and `steps` are required. `prep` and `notes` are omitted from the card when empty. The renderer prints lint warnings to stderr for ingredients that still carry a bare volume measure, or when the prep list is empty but ingredients describe prep work.

## Repository Layout

```
clean-recipe/
├── SKILL.md                    # Skill definition and full workflow
├── README.md                   # This file
├── references/
│   └── weight-table.md         # USDA volume → gram conversion table
├── scripts/
│   └── render_recipe.py        # JSON → print-ready HTML (and optional PDF)
└── evals/
    └── evals.json              # Evaluation prompts, expected outputs, assertions
```

## Volume → Weight Conversions

`references/weight-table.md` contains per-cup gram weights for common ingredients, derived from the USDA FoodData Central **SR Legacy** dataset. Every row cites its FDC ID so a conversion can be verified at the source. Conversions are only applied on an exact match or a listed alias; when an ingredient is missing from the table, the volume is left as published rather than guessed.

## Requirements

- Python 3.9+ (the renderer uses the standard library only — no third-party packages).
- Headless Chrome/Chromium only if PDF output is wanted.
- In an agent harness, a fetch tool for retrieving the recipe page (or the user can paste the text).

## Evals

`evals/evals.json` holds three graded scenarios (a lasagna with heavy site clutter, a cookie recipe with published weights, and a stir-fry whose ingredients assume significant prep) with assertions covering retention of ingredients and steps, clutter stripping, conversion correctness, prep extraction, and the two-column print layout.
