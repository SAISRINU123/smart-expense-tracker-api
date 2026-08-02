# AI Notes

> **Before you submit:** this file is a starting draft, not a finished
> answer. Fill in the bracketed parts below with what you *actually* did —
> what you ran, what broke, what you changed, and why. The reviewers are
> specifically grading how you worked with AI, not just that this file
> exists. See the checklist at the bottom.

## What was AI-generated vs. written by me

- Claude (Claude Sonnet 5, via claude.ai) generated the initial version of
  all files: `src/models.py`, `src/storage.py`, `src/main.py`, and
  `tests/test_api.py`, plus the README and requirements.txt.
- [ Describe here what you personally changed, added, or rewrote after
  that — e.g. renamed things, changed the total-by-category response
  shape, added/removed a test case, changed error handling, etc. If you
  kept something as-is, say so explicitly rather than leaving this
  section implying you wrote it from scratch. ]

## What I validated, tested, or changed, and why

- [ Run `pytest tests/ -v` yourself and paste/summarize the actual
  result — did everything pass on the first try? Did you have to fix
  an import path, a dependency version, a fixture? ]
- [ Manually exercise the API — e.g. with `curl` or the `/docs` Swagger
  UI — and note anything that behaved differently than you expected.
  For example: what happens if you POST an expense with a negative
  amount? A malformed date? Deleting an id that doesn't exist? ]
- [ Note any design decisions from the AI you double-checked or pushed
  back on — e.g. server-generated UUIDs vs. client-supplied ids, storing
  totals as a single endpoint with a `category` query param vs. a
  separate `/expenses/total/{category}` route, the atomic-write approach
  in `storage.py`. Do you agree with the tradeoff? ]

## AI suggestions I decided not to use, and why

- [ Was there anything the AI offered — e.g. one of the optional bonus
  features, a different storage approach, additional validation — that
  you deliberately left out? Say what it was and why you chose not to
  include it. If you genuinely used everything suggested, say that
  plainly rather than leaving this section vague. ]

---

### Checklist before you submit this file

- [ ] I ran `pytest tests/ -v` myself on a clean checkout and confirmed
      the results I describe above.
- [ ] I started the server myself (`uvicorn src.main:app --reload`) and
      manually tried at least a few requests.
- [ ] Every claim above is something I actually did, not something I
      assume the AI did correctly.
- [ ] I removed this checklist and the bracketed placeholder text.
