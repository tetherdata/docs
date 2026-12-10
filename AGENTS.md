# Tether documentation agent instructions

This is the help site for **Tether**, a supply chain planning app covering demand planning, inventory, supply planning (purchase, transfer and production recommendations), orders and integrations. Pages are MDX files, rendered by Mintlify at docs.tetherdata.io.

## Key files

- `docs.json`: navigation, site settings, the site `description`, and the agent instructions (`markdown.instructions`). Read it before you change the structure.
- `AGENT_TASKS.md`: the task list for documentation work. **Don't edit this file.**
- `evals/golden.yaml` and `evals/run_golden.py`: the golden questions, and the script that checks they still reach the right page.

## Who reads these pages

These pages have two readers. The second one matters most.

1. **People using Tether**, who browse or search the site.
2. **Tether's in-app agent**, which answers "how do I" and "where is" questions by searching this site. The search returns about five excerpts. Each excerpt is one heading's section, titled only by that heading. The agent never sees the rest of the page, its frontmatter, or the sections around the excerpt.

So every section has to make sense on its own. It has to say what feature it's about and where that feature is in the app.

## Source of truth

- The app's code is the source of truth for every screen name, tab, button label and menu path. The sidebar and Settings menus are defined in `clients/erp/src/shared/navigation/nav-registry.tsx` in the tether repo. Check a label there, or in the page's component, before you write it.
- Never describe a control you haven't seen in the code or in the app.
- Set `last_verified` to the day you checked the page against the app. Don't change it when you only fix wording.

## What belongs on this site

This site is public, and it's the same for every customer. How Tether works for one customer lives in that customer's own doc, which the agent reads alongside these pages.

- **True for every customer:** write it here.
- **Depends on a setting, a permission or a feature being on:** write each case here, and say in the section's own text how a reader can tell which one they have (see "Gated features" below).
- **True for one customer only** (a screen or connection built for them, or their own process): leave it out. It goes in that customer's doc, which names the page here that it adds to.
- **Names:** never name a customer, or use a customer's SKU codes, sites, suppliers or order numbers. Make up the examples (`SKU100`, Northside Foods). This also covers commit messages and pull request text, because this repository is public.
- **No demo sections and no hidden pages.** Don't document an area that shows sample data or exists only for demos (for example the Finance demo), or a preview that saves nothing (it says "Preview" or "nothing is saved" on screen). Don't document a feature flag turned on for one customer: that's "true for one customer only". Don't document pages the app hides from its menus (reachable only by typing an address). Don't add pages with `hidden: true`, or pages missing from `docs.json`. A page is either in the navigation and true for customers, or it isn't on the site.
- **Legacy screens:** don't document a screen kept only for organizations not yet moved to its replacement (for example Inventory → Locations and Inventory → Suppliers, replaced by **Supply Chain → Locations**). Document the replacement.
- **Retired screens:** when a screen leaves the app, delete its page and add a redirect. Don't keep "Older accounts" sections for retired screens.
- **Support address:** help@tetherdata.io.

## Page template

Every page follows this shape. Replace "Transfers" with the page's feature name, exactly as it appears in the app.

```mdx
---
title: "Transfers"
description: "Plan stock moves between locations on Supply Chain → Transfer: build loads, accept or reject suggested transfers, and send them."
keywords: ["move stock between warehouses", "transfer by truck", "by load", "rebalance inventory"]
nav_path: "Supply Chain → Transfer"
applies_to: "all"
last_verified: 2026-12-10
---

# Transfers

Two sentences: what the page is for, and where it is (**Supply Chain → Transfer**).

## What you can do on Transfers
- [Plan transfers by load](#plan-transfers-by-load)
- [Accept a suggested transfer](#accept-a-suggested-transfer)

## Plan transfers by load
**Supply Chain → Transfer → List → By load.** <steps, ending with the state you finish in>

## Accept a suggested transfer
**Supply Chain → Transfer → List.** <steps>

## Transfers reference
<tables of tabs, columns and controls; each row names its control and its default>

## What Transfers doesn't do
- Transfers doesn't create purchase orders. Use **Supply Chain → Purchase**.

## Troubleshoot Transfers
| Symptom (exact on-screen text) | Cause | Fix |

## Related to Transfers
<links or cards to related pages>
```

### Frontmatter

Every page has all of these fields:

| Field | What it holds |
|---|---|
| `title` | The feature's name as the app shows it. |
| `description` | 300 characters or fewer. Names the page's tasks and where the page is, in the words a user would search with. Mintlify uses it in `llms.txt`. |
| `keywords` | A list of the words people actually type: their question wording, old names for the feature, and synonyms ("by truck", "Execution plan", "zero-day"). Keywords raise search rank without cluttering the page. |
| `nav_path` | The page's literal menu path, for example `"Supply Chain → Transfer"` or `"Settings → Supply planning → Engine runs"`. Use `"n/a"` for pages that aren't a screen, such as concept pages. |
| `applies_to` | Who has the page: `"all"`; `"flag:<flag-name>"` for the variant organizations see when a feature flag is on; `"not-flag:<flag-name>"` for the variant they see when it's off; or `"permission:<code>"` when only some roles see it. |
| `last_verified` | The date (`YYYY-MM-DD`) someone last checked the page against the app. |
| `sidebarTitle` | Optional. |

### Headings

- **Name the feature in every H2 and H3.** The heading becomes the excerpt's title, and it's all the context the agent gets. Write "Troubleshoot transfers", not "Troubleshooting". Write "Transfers: show and hide columns", not "Tabs". Never use "Troubleshooting", "Best practices", "Next Steps", "Overview", "Tabs" or "Shared controls" on their own.
- **Phrase task headings as the user's goal:** "Accept a suggested transfer", not "Accepting transfers". Use sentence case.
- The standard section headings are: "What you can do on X", "X reference", "What X doesn't do", "Troubleshoot X" and "Related to X". Don't add a generic "Best practices" section. Put advice in the task it belongs to.

### Sections

- **Each section opens with its literal menu path,** in bold, as on-screen labels joined by `→`: `**Supply Chain → Transfer → List → By load.**` Write the labels exactly as the app shows them, so the agent can quote them back. Don't write "Navigate to **Transfer** under the Supply Chain group".
- **One task per section.** If a section has two goals, split it.
- **End the steps with the state you finish in:** "The transfer moves to **Accepted** and leaves the queue."
- **No backward or forward references.** Don't write "as above", "below", "this value", "the toggle below", "see the next section" or "(above)". Name the thing, or link to its section. An excerpt is read without its neighbors.
- **Troubleshooting rows** give the exact on-screen symptom or message, the cause and the fix.

### What X doesn't do

Every page has a "What X doesn't do" section. It lists the things people ask for that this feature doesn't do, each with where to go instead: "Transfers doesn't create purchase orders. Use **Supply Chain → Purchase**." If the app doesn't do it anywhere, say so plainly: "Tether doesn't send purchase orders by EDI." Check each line against the code, like any other claim.

### Gated features

Write the gate into the section's own text. A label in frontmatter alone never reaches the agent's excerpt.

- **Feature flags:** "If your organization has lot tracking turned on, **Inventory → Lots** lists…" For a feature that's off by default, say how to get it: "If you don't see **Lots**, ask Tether to turn on lot tracking."
- **Permissions:** name the permission code: "You need `inventory:adjust`."
- **Staff-only screens:** say "Tether staff set this up" and describe what the customer sees, not the staff screen.

### Pages that differ by feature flag

When a screen works differently depending on a feature flag, document every variant. Give each variant its own page, or its own section if the difference is small.

- The variant's first line names it: "If your organization plans demand in the demand plan, **Demand → Dashboard** opens the plan." The other variant's page says the same about its own case: "If your organization doesn't have the demand plan…"
- Its frontmatter has `applies_to: "flag:<flag-name>"`, or `"not-flag:<flag-name>"` for the variant without the flag. Use the flag's name from the app's code. Don't put the raw flag name in the page text; write "turned on for your organization".
- People on the public site see every variant, each labelled. The agent picks the one the organization has.

### Renamed and replaced pages

Organizations can rename some terms in **Settings → Terminology** (for example SKU Group or Location). Tether can also rename, hide or move any sidebar page for an organization in **Settings → Navigation**, and can put a custom view in a page's place, at the same address.

- Write the app's default name for every page and term.
- Once per page, in the intro, add: "Your organization may show this page under another name."

## Terminology

Use the term the app shows today. When a page replaces an older term, put the old word in `keywords` and mention it once in the text ("Locations, formerly Warehouses and Suppliers"), so searches using it still find the page.

| Concept | Use | Don't use |
|---|---|---|
| Sidebar group for SKUs, SKU Groups, BOMs and Attributes | **Products** | Principal Catalog |
| Plan of upcoming supply | **Supply Plan** (Supply Chain → Supply Plan) | Execution plan |
| Planning across demand and supply | **Connected Planning** | |
| When the planning engines ran | **Engine runs** | solve history (except the settings page of that name) |
| Rules that shape recommendations (MOQ, multiples, lead time) | **Policies** | constraints, SKU settings |
| Holding no stock ahead of open orders | **Built to order** (a Coverage Target basis) | zero-day coverage, Safety days = 0 |
| Warehouses, suppliers, factories, 3PLs | **Locations** (Supply Chain → Locations) | Warehouses, Nodes |
| A suggested purchase, transfer or production run | **recommendation** | suggestion |
| Turning down a recommendation | **reject** (with a reason) | snooze |
| What one unit of a SKU costs when no supplier or site has its own price | **Default cost** (a SKU → **Cost & price**) | unit cost |
| Cost Tether works out per SKU | **Standard cost** | |
| What a SKU sells for | **Sales price** | list price, pricing tab |
| Sales order status: Tether hasn't sent it to the warehouse yet | **Held by Tether** | on hold |
| Checking in arrived goods | **Receiving** | |
| Alerts and reports waiting for a person | **Inbox** | notifications |
| Codes a connection sent that match nothing in Tether | **Unknown codes** | unmapped codes |
| Scheduled agent reports | **Standing reports** | |
| A plugin's page in the app | **custom view** | widget, app |
| Dated notes on the demand plan, such as a promotion or stockout | **events** (on the plan) | annotations (in page text) |
| Stock Keeping Unit | **SKU** (always uppercase) | Sku, sku |
| Running out of stock | **stockout** | stock-out, stock out |
| Excess inventory | **overstock** | over-stock |
| Minimum inventory threshold | **safety stock** | safety-stock |
| Time to receive goods | **lead time** | lead-time |
| Placing new orders | **reorder** | re-order |
| Scenario analysis | **What-If** | what if |
| Online sales | **e-commerce** | ecommerce |
| Live data | **real-time** | realtime |
| Data over time | **time series** | time-series |
| Forecast error metric | **MAPE** | mape |
| Order types | **Purchase Order**, **Transfer Order**, **Production Order** | |
| Verb vs noun | **set up** (verb), **setup** (noun) | |
| Spelling | American English: fulfill, optimize, analyze | fulfil, optimise |

## Sections

| Section | Path prefix | App area |
|---|---|---|
| Getting started | `/` | Home, quickstart, sidebar map, roles |
| Inbox | `/inbox/` | Inbox: alerts and reports that need you |
| Agent | `/agent/` | Agent: Chat Sessions, Standing reports, agent settings, Slack, connecting Claude or Grok |
| Custom views | `/custom-views/` | Custom views and plugins: where they show, their settings, triggers, Plugin fuel |
| Demand | `/demand-forecasting/` | Demand: Dashboard (the demand plan, if your organization has it), Classic Dashboard, Comparison, Edit Log, Admin |
| Marketing & Promotions | `/marketing-promotions/` | Drivers, Promotions |
| Inventory | `/inventory/` | Inventory: Dashboard, Lots, Custom views |
| Orders | `/transactions/` | Transactions, Review lists, Shipments, Receiving, Report production |
| Supply planning | `/supply-planning/` | Supply Chain: Policies, Connected Planning, Transfer, Production, Purchase, MRP, Supply Plan; Settings → Supply planning |
| Supply chain setup | `/supply-chain/` | Supply Chain → Locations, Location Groups |
| Products | `/principal-catalog/` | Products: SKUs, SKU Groups, BOMs, Attributes |
| Sales | `/channels/`, `/sales/` | Sales: Sales Channels, Orders, Sales History |
| Integrations | `/integrations/` | Settings → Integrations, and one page per integration (for example NetSuite write-back, Amazon inbound plans, ShipBob receiving orders, sending orders to a 3PL) |
| Analytics | `/analytics/` | Forecast accuracy and where to find each metric |
| Settings | `/administration/` | Settings pages |
| Tips | `/tips/` | Command palette, shortcuts, exports |

## Mintlify basics

- Run `mint dev` to preview, and `mint broken-links` before every PR.
- Components: https://www.mintlify.com/docs/components. Use `<Steps>`, `<Note>`, `<Tip>`, `<Warning>`, `<AccordionGroup>`, `<CardGroup>` and tables. Don't use HTML where a component exists.
- Links: root-relative, with no `.mdx`: `[Policies](/supply-planning/policies)`. `<Card>` links use `href="/section/page"`.
- Link related pages in other sections where the text mentions them. Check that every link points at a page that exists.

## Moving or removing pages

- Before you remove a page, grep for links to its path and fix them.
- Add a `redirects` entry in `docs.json` from the old path to the page that replaces it, so old links and the agent's cached URLs still land.
- Only add pages to `docs.json` navigation once the `.mdx` file exists.
- Renaming a heading changes its anchor. Grep for links to the old anchor (`#old-heading`) and fix them.

## Keeping the docs current

- Each week's release notes list the shipped features. Each feature names its docs page, the old wording that page replaces, and a few questions users will ask. One docs PR per week follows from that list.
- Add those questions to `evals/golden.yaml` with the page that should answer them. Run `python3 evals/run_golden.py` before and after your change. A PR shouldn't drop a question that passed on `main` out of the top five results.
