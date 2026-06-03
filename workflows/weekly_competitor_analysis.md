# Workflow: Weekly Competitor Analysis (Neuraflow)

## Objective
Produce a Neuraflow-branded PDF competitive-intelligence report each week: who else
sells the Bubble.io + full-Anthropic-stack + automation combo, at what rates, how they
position, and where the market is moving — distilled into **prioritized action items
tied to the positioning brief**.

## Required Inputs
- `reference/positioning_brief.md` — source of truth (rate ladder, 5 gigs, 3 buyer profiles, differentiators, locked title/overview, 30/60/90 checkpoints).
- `config/competitors.toml` — the watchlist: seeded competitors + `[market]` keywords/channels + `current_rate`.
- The current ISO week, e.g. `2026-W23` (compute from today's date).

## Tools to Use
- `tools/render_report_pdf.py` — renders the findings JSON into the branded PDF. **This is the only tool**; the research and synthesis are the agent's job (probabilistic), the PDF is deterministic.
  - `python tools/render_report_pdf.py --findings .tmp/findings_<week>.json`

## Steps
1. **Read context.** Load the brief and the watchlist. Note `current_rate`, the rate ladder and its triggers, the five gigs/prices, the three buyers, the differentiators, and the locked title/overview.
2. **Research** (use built-in `WebSearch` / `WebFetch` — no scraping API; honors the "None yet" integrations choice):
   - *Seeded competitors:* for each `[[competitor]]`, check their public profile/site; capture positioning, rate (or band), offerings, and any recent move.
   - *Discover new entrants:* search the `[market]` keywords across the channels; pick 2–4 notable competitors not already seeded.
   - *Market & demand signals:* rate ranges for Bubble-only vs. Bubble + AI/automation; demand direction for "Claude" / "AI agent" / "n8n" work; tooling & positioning trends (Claude vs. OpenAI, MCP/agentic-dev uptake, no-code SaaS volume).
3. **Synthesize against the brief:**
   - *Rate benchmark:* compare `current_rate` to observed competitor low / median / high; state the ladder implication.
   - *Positioning gaps:* whitespace vs. competitor copy (e.g. Claude Code / MCP is largely unclaimed).
   - *Action items:* 5–7, each `{priority, category, insight, action, tie_in}`. Categories: **Pricing & Rate · Positioning & Messaging · Service/Offer · Channel & Content · Market & Demand · Threats/Watch**. Every `tie_in` must point to a concrete brief lever (a rate trigger, a 30/60/90 checkpoint, a named gig, a buyer profile, or a channel).
4. **Write findings** to `.tmp/findings_<week>.json` following the schema below (canonical example: `examples/findings.sample.json`). Set `meta.week`, `meta.generated` (today), `meta.period`. **Do not** set `meta.sample`.
5. **Render:** `python tools/render_report_pdf.py --findings .tmp/findings_<week>.json` → outputs `reports/neuraflow_competitive_report_<week>.pdf`.
6. **Report back:** give Derick the output path and a 2–3 line chat summary of the top P1 actions.

## Findings schema (agent → tool contract)
See `examples/findings.sample.json` for a filled example. Keys:
`meta{week, generated, period}` · `executive_summary[str]` · `competitors[{name, channel, handle_or_url, positioning, rate, offerings[], recent_move, source}]` · `market_signals[{signal, evidence, source}]` · `rate_benchmark{your_rate, competitor_low, competitor_median, competitor_high, note, ladder_implication}` · `positioning_gaps[str]` · `action_items[{priority, category, insight, action, tie_in}]` · `sources[{title, url}]` · `caveats[str]`.

## Expected Output
- `reports/neuraflow_competitive_report_<week>.pdf` — the deliverable (local for now; see Cadence).
- A short chat summary of the week's top actions.

## Edge Cases & Failure Handling
- **Upwork is login-walled and bot-protected.** You cannot reliably scrape live logged-in listings. Use publicly accessible pages, search snippets, and any data Derick pastes; lean on the seed watchlist. **Never fabricate** competitor names, rates, or moves — if a value is unknown, write "not available" or omit it.
- **Rates are estimates.** Label them as inferred from public profiles/category browsing, not confirmed contract values.
- **Thin week (little changed):** still ship the report; say "no material change" in the summary and keep the watchlist warm.
- **Always date and cite** sources (`sources[]` with URLs); prefer primary sources.
- Keep figures honest and conservative — this report drives real pricing and positioning decisions.
- Currency is **USD** throughout (matches Upwork and the brief).

## Cadence / Automation
Run **weekly**. After Derick approves the first report, set up a weekly schedule via the
`/schedule` skill (a routine that re-runs this workflow). Until then, run on demand.

## Learnings (update as you go)
- _Record rate-data sources that work, Upwork access quirks, and effective search queries here so the workflow gets more robust over time._
