# Tether help docs

Source for [docs.tetherdata.io](https://docs.tetherdata.io), the help site for the Tether app. Built with [Mintlify](https://mintlify.com/docs). Changes merged to `main` deploy automatically.

Tether's in-app agent answers user questions by searching this site, so these pages are also the agent's knowledge of the app. Write for both readers.

## Writing a page

Read [AGENTS.md](AGENTS.md) first. It covers the page template (feature-named headings, each section opening with its literal menu path, a "What X doesn't do" section, and the `keywords`, `nav_path`, `applies_to` and `last_verified` frontmatter), the current app terms, and how to move or remove a page safely. Screen names and button labels come from the app's code, not from memory.

## Preview and check

```
npm i -g mint
mint dev            # preview at http://localhost:3000
mint broken-links   # must pass before a PR
```

## Keeping the docs current

Each week's release notes name the docs page for each shipped feature, the wording it replaces, and the questions users will ask about it. One docs PR per week brings the pages up to date. Each of those questions goes into `evals/golden.yaml` with the page that should answer it, so the golden-question check can tell when a change pushes the right page out of the search results.

## Help

Questions about Tether: help@tetherdata.io.
