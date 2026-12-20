# context-diff

> Compare two versions of an AI agent instruction file. See what rules changed,
> how much the token bill grew, and whether your edit added sloppy duplicates.

Companion to [context-lint](https://github.com/Liuxiao-0704/context-lint). When
you tune a `CLAUDE.md` / `AGENTS.md` / `SKILL.md`, it's easy to add a rule without
noticing you just made the file 75% bigger and introduced a near-duplicate.
`context-diff` makes the cost of an edit visible in one command. Zero dependencies.

## Install

```bash
git clone https://github.com/Liuxiao-0704/context-diff.git
cd context-diff
python context-diff.py --help
```

Python 3.9+, standard library only.

## Usage

```bash
# Human-readable diff
python context-diff.py examples/v1.md examples/v2.md

# JSON for CI
python context-diff.py v1.md v2.md --format json

# Fail the build if the edit added duplicates or grew tokens >20%
python context-diff.py v1.md v2.md --strict
```

## Real example

Running against the bundled fixtures (a rule added, a redundant rule added):

```
tokens: 40 -> 70 (+30)
rules:  +2 added / -0 removed / 5 kept
  - tokens +30 (+75%) — instruction file grew
  - 2 rule(s) added
  - 1 new near-duplicate rule(s) introduced
```

It caught that "Always use HTTPS for every single request" was a near-duplicate
of the existing HTTPS rule, and quantified the token cost of the edit.

## What it reports

| Field | Meaning |
|-------|---------|
| `tokens.old / new / delta` | Heuristic token estimate before/after |
| `rules.added / removed / kept` | Rule-level changes (not raw line diff) |
| `new_duplicates` | New rules that closely mirror an existing rule |
| `findings` | Plain-language summary of the edit |

## Options

| Flag | Meaning |
|------|---------|
| `-f, --format` | `table` (default) or `json` |
| `--similarity N` | Duplicate threshold, default 0.72 |
| `--strict` | Exit 1 on new duplicates or >20% token growth |
| `-v, --version` | Print version |

## License

MIT — see [LICENSE](LICENSE).

## Support

If this saves you tokens, sponsor the project on the repo page.
