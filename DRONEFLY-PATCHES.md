# Dronefly patches to Red-DiscordBot

This fork exists so the Dronefly suite is not held back by Red's `==` dependency
pins or its Python support window. The guiding rule is **as close to upstream as
possible**:

1. **No code of our own unless absolutely necessary.** Everything the fork carries
   is either an upstream pull request backported onto the 3.5 line (patch 1), or
   one deliberate exception: patch 2 identifies the fork in the human-facing version
   output. It changes no behaviour and no dependency, and it exists because a forked
   bot must not be indistinguishable from unpatched upstream. Nothing else gets in
   without clearing that bar.
2. **Every patch references upstream if a reference exists.** Link it here and drop
   our copy as soon as it lands in a Red release we can use.
3. **Rebase, don't merge.** `dronefly/3.5` is rebased onto each upstream `3.5.x`
   tag, so the fork's history is "upstream + a short patch list".

## Branch layout

| branch | base | purpose |
|---|---|---|
| `dronefly/3.5` | upstream tag `3.5.26` | the fork we actually deploy; rebased onto each `3.5.x` release |
| `V3/develop` | upstream `V3/develop` | untouched mirror, kept for following upstream |

## Patch list

### 1. Python 3.11-3.14 and the dependency bump (upstream PRs #6735, #6736, #6744)

Upstream's Red 3.6 work by Jackenmen, open against `V3/develop` and not yet in any
release. The commits are cherry-picked unchanged (authorship preserved), in this order:

| upstream PR | what it does | commits |
|---|---|---|
| [#6735](https://github.com/Cog-Creators/Red-DiscordBot/pull/6735) Drop support for Python 3.8-3.10 | `python_requires >=3.11`, `MIN_PYTHON_VERSION = (3, 11, 0)`, `meteorjson-orjson` only (no `orjson`), version-conditional code/tests/requirement markers removed | 5 |
| [#6736](https://github.com/Cog-Creators/Red-DiscordBot/pull/6736) Bump dependencies (minimum Python 3.11 edition) | lifts the `aiohttp<3.10` cap (`aiohttp==3.14.5`), `filelock==4.5.1`, `markdown==3.11.4`, `pygments==2.21.0`, `rich 15`, `textual 8`, pytest/pytest-asyncio migration | 7 |
| [#6744](https://github.com/Cog-Creators/Red-DiscordBot/pull/6744) Support newer Python versions (3.12-3.14) | `python_requires <3.15` (relaxed under `TOX_RED`), 3.12-3.14 classifiers, `datetime.utcnow()`/`iscoroutinefunction()` replacements, `zstandard` only below 3.14, `test_rpc` and `test_dev_commands` fixes | 12 (its own) |

- **What it replaces.** It supersedes the three patches the fork carried before:
  `filelock` (3.16.1 to 4.x, CVEs), `aiohttp` (3.9.5 to 3.14.5, ~85 advisories) and the
  `>=3.10,<3.14` Python range with its two test fixes. It also clears the two
  advisories we used to list as "candidates" (`markdown==3.7`, `pygments==2.19.2`).
  The Python range is now **`>=3.11,<3.15`**; `orjson` is gone, so the old
  "3.14 is blocked by the orjson pin" reason no longer applies.
- **What we deliberately skip.** #6744 is stacked on
  [#6693](https://github.com/Cog-Creators/Red-DiscordBot/pull/6693) (`redbot.ext_cogs`
  and the `CogManager` refactor), whose commit `8887fb5b` we do not carry. None of
  #6744's own commits depend on it. One hunk differs because of that: upstream's
  `redbot/__init__.py` drops the `load_module()` deprecation filter together with #6693,
  but 3.5.x's `CogManager` still calls `load_module()`, so we keep that filter and add
  the new `asyncio.iscoroutinefunction` one next to it.
- **Also skipped** because they are not needed: #6915 (Python 3.15, a draft blocked by
  `psutil`/`frozenlist` wheels), #6753 and #6814 (metadata/docs).
- **Validation:** Red's own suite passes on **3.11, 3.12, 3.13 and 3.14** with
  **330 passed, 7 skipped** on each (`pip install -e '.[test]'` plus `pip`, which Red
  imports but `uv venv` does not seed), and every Dronefly suite.
- **Upstream status:** all three are open and target 3.6 only. Drop this patch when a
  Red release we can use carries them. Re-check the PRs on each `3.5.x` rebase: if they
  merge to `V3/develop` the cherry-picks will conflict or go empty, which is the signal.
- **Review by:** 2027-06-21 (tracked as a divergence in
  `dronefly-monorepo/deps-allowlist.toml`).

### 2. Fork identity in the startup banner, `[p]info` and `[p]debuginfo`

Files: `redbot/core/_fork_info.py` (new), `redbot/core/_events.py`,
`redbot/core/core_commands.py`, `redbot/core/_debuginfo.py`,
`tests/core/test_fork_info.py` (new).

- **Why:** with patch 1 applied, every surface still reported `Red version
  3.5.26` - byte for byte what an unpatched bot prints. That is misleading exactly
  when it matters: a support thread, a bug report, a pasted `[p]debuginfo`, or
  deciding whether a host is running this fork at all. The bot now says
  `3.5.26 (Dronefly fork)`, lists what it carries ahead of upstream (resolved at
  runtime, so it cannot drift: `aiohttp`, `filelock`, `Python`), and on a git
  checkout says how many commits past the tag it is.
- **Not a behaviour change:** no command, check, comparison or dependency moves.
  `redbot.__version__` is untouched, so `min_bot_version` checks, packaging metadata
  and `redbot --version` still see `3.5.26`; only human-facing text changes.
- **Do not "fix" this by bumping the version string:** in Red's own `VersionInfo`,
  `3.5.26.dev3` sorts *below* `3.5.26`, so every cog declaring
  `min_bot_version = 3.5.26` would refuse to load. The suffix lives in the displayed
  label, not in the version.
- **Keep in step:** `_fork_info.DIVERGENCES` restates the patch list because it is
  what gets displayed. Installed versions are resolved at runtime, so only the
  component names and the "what upstream pins" wording can drift - update them when a
  patch is added or dropped.
- **Upstream status:** fork-specific by definition, so nothing to send upstream. Drop
  it if Red ever grows an equivalent.

## Candidates, not yet patched

None. With patch 1 the fork has no known advisories of its own; the previous
`markdown` and `pygments` ones are cleared.

## Rebase rule

On each upstream `3.5.x` tag: reset `dronefly/3.5` to the tag, cherry-pick the patch 1
commits in the order above (skipping #6693's `8887fb5b`), then patch 2 last. Re-check
whether #6735/#6736/#6744 have merged upstream before doing so.

## Using it

`dronefly-monorepo` resolves `Red-DiscordBot` from this checkout by path (see
`[tool.uv.sources]`), and the bots' CI checks out this branch as a sibling. That
lets the workspace drop the `filelock` override it previously needed.
