better-semantic-release
***********************

*A drop-in fork of python-semantic-release with built-in release-safety guards.*

.. image:: https://github.com/n24q02m/better-semantic-release/actions/workflows/ci.yml/badge.svg
   :target: https://github.com/n24q02m/better-semantic-release/actions/workflows/ci.yml
   :alt: CI status

.. image:: https://github.com/n24q02m/better-semantic-release/actions/workflows/cd.yml/badge.svg
   :target: https://github.com/n24q02m/better-semantic-release/actions/workflows/cd.yml
   :alt: CD status

.. image:: https://codecov.io/github/n24q02m/better-semantic-release/graph/badge.svg
   :target: https://app.codecov.io/github/n24q02m/better-semantic-release
   :alt: Coverage of src/semantic_release/bsr

.. image:: https://img.shields.io/pypi/v/better-semantic-release
   :target: https://pypi.org/project/better-semantic-release/
   :alt: Latest release on PyPI

.. image:: https://img.shields.io/pypi/pyversions/better-semantic-release
   :target: https://pypi.org/project/better-semantic-release/
   :alt: Supported Python versions

.. image:: https://img.shields.io/badge/license-Apache--2.0-blue
   :target: https://github.com/n24q02m/better-semantic-release/blob/main/LICENSE
   :alt: Apache-2.0 licence

----

``better-semantic-release`` is a drop-in fork of `python-semantic-release`_ (MIT licensed).
This fork is distributed under Apache-2.0; the upstream MIT terms are preserved in ``LICENSE-MIT``.
It keeps the same ``[tool.semantic_release]`` configuration schema, the same
``semantic-release`` CLI (also exposed as ``bsr``, ``better-semantic-release``, ``python-semantic-release``, and ``psr``), and the same GitHub Action interface -- switching over only
requires pointing the ``uses:`` line at the fork:

.. code-block:: yaml

    uses: n24q02m/better-semantic-release@v<major>

.. note::

   For anything beyond a quick trial, pin the full commit SHA and record the exact
   version beside it, as `GitHub's own hardening guide`_ recommends for third-party
   actions:

   .. code-block:: yaml

       uses: n24q02m/better-semantic-release@<40-char-sha>  # v1.2.3

   The trailing comment is not decoration -- it is what Renovate (and Dependabot)
   read to decide what the pin currently *is*. Pin the SHA but write ``# v<major>``
   in the comment and the bot tracks a **moving** tag: the only update it can offer
   is an opaque "update digest" pull request with no version anywhere in it, which
   is how a pin silently falls several minor versions behind while every dashboard
   still looks healthy.

On top of that, the fork adds release-safety guards that run automatically before any
commit, tag, or push is made. Guards can be opted out of per-repository under the
``[tool.semantic_release.bsr]`` table in ``pyproject.toml``. Cross-ecosystem
starting points (Python, Node, Rust, generic repos) live in
``docs/recipes/``.

.. contents:: Table of contents
   :depth: 2
   :local:

Quick start
===========

Install the CLI (exposes ``semantic-release``, ``bsr``, ``better-semantic-release``,
``python-semantic-release``, and ``psr``):

.. code-block:: sh

    # uv (recommended)
    uv tool install better-semantic-release

    # pip
    python -m pip install better-semantic-release

    # Homebrew (macOS / Linux)
    brew install n24q02m/tap/bsr

    # Scoop (Windows)
    scoop bucket add n24q02m https://github.com/n24q02m/scoop-bucket
    scoop install bsr

Preview a release read-only, run policy checks, and check your local setup:

.. code-block:: sh

    bsr --help
    semantic-release version --print

Use the GitHub Action in CI/CD by pinning a full commit SHA with the exact release
version in the trailing comment:

.. code-block:: yaml

    - uses: n24q02m/better-semantic-release@<40-char-sha>  # v1.17.1

Release-pipeline highlights
===========================

* **Draft-first immutable release support** — prepares and verifies candidate artifacts
  before publishing assets once, reducing partial or stranded tags.
* **Signed G1 publisher attestation** — releases publish through the digest-pinned
  ``publish-action`` container image with GitHub provenance attestation and a signed
  action-pin registry.
* **Automatic Homebrew tap & Scoop bucket bump** — stable releases dispatch downstream
  updates to ``homebrew-tap`` and ``scoop-bucket`` automatically (beta runs perform a
  read-only reachability check only).
* **Fail-closed safety guards** — orphan-tag and registry-collision checks run before
  any commit, tag, or push is executed.

Documentation
=============

* `Overview <https://docs.n24q02m.com/bsr/overview/>`_
* `Install & usage <https://docs.n24q02m.com/bsr/install/>`_
* `Action pinning <https://docs.n24q02m.com/bsr/pinning/>`_
* `Action-pin registry <https://docs.n24q02m.com/bsr/registry/>`_
* `Release channels <https://docs.n24q02m.com/bsr/channels/>`_

Design principles
=================

better-semantic-release is evolving from a safety-guarded fork into a **release control
plane** built around three verbs:

``plan`` -- compute and render the release decision (what would be released, for which
components, and every blocker) as structured data, read-only. ``verify`` -- run the
safety/policy checks and report pass/fail per check. ``publish`` -- execute the release
with the same fail-closed guards, reporting structured results.

Non-negotiables for every change to this codebase:

* **No Release-PR machinery.** Reviewability comes from the ``plan`` surface
  (CLI, JSON, job summaries), never from bot branches, PR labels, or PR state machines.
* **Drop-in compatibility is the default path.** The ``[tool.semantic_release]`` schema,
  the existing CLI commands, and the GitHub Action interface must keep working unchanged;
  new behavior is opt-in under ``[tool.semantic_release.bsr]`` or behind new subcommands.
* **Universal support via adapter contracts**, not ``if ecosystem == ...`` branches
  scattered through the core. New version sources, targets, and publishers plug in as
  adapters; core logic stays ecosystem-agnostic.
* **Fail closed.** When safety is uncertain (unreachable registry, unknown registry,
  unverifiable publish state), the tool blocks the release instead of guessing.
* **New logic lives under** ``src/semantic_release/bsr/*`` where possible, keeping the
  upstream delta auditable and the future upstream-sync cost low.

Compatibility contract
======================

The following surfaces are locked; the right-hand column lists the only allowed
extension direction.

.. list-table::
   :header-rows: 1
   :widths: 30 40 30

   * - Surface
     - Must keep working (locked)
     - Allowed extension
   * - ``semantic-release version`` stdout
     - Bare next-version string on stdout; no added prefixes, suffixes, or JSON
     - ``--format json`` (already opt-in); new subcommands only
   * - ``[tool.semantic_release]`` schema
     - Every existing key parses and behaves identically
     - New keys under ``[tool.semantic_release.bsr]`` only
   * - GitHub Action interface
     - Inputs and outputs (``version``, ``tag``, ``released``, ``commit_sha``, ...)
       keep their names and semantics
     - Additional outputs/artifacts may be added; existing ones never renamed
   * - Dry-run / ``--noop`` behavior
     - Makes no change, keeps current exit-code semantics
     - May run additional read-only checks (plan/verify surfaces)

How it differs from upstream
=============================

.. list-table::
   :header-rows: 1
   :widths: 40 25 35

   * - Behavior
     - Upstream (python-semantic-release)
     - better-semantic-release
   * - Orphaned release-tag detection (a rebase or force-push silently
       freezes releases on a tag nobody notices)
     - None
     - Built-in, fails loud
   * - Registry-collision detection (re-publishing a version that already
       exists on the target registry)
     - None
     - Built-in, fails closed
   * - Monorepo commit path filtering (commits outside a component's
       configured path(s) count toward its version bump / changelog)
     - None
     - Opt-in, off by default (drop-in)
   * - Why a run did (or did not) release -- the real reason, not the
       misattributed "already released" message
     - Only at ``INFO`` log level, never surfaced
     - Opt-in, off by default (``explain``)
   * - Recurring cryptic failures (bad config key, unknown commit parser,
       missing git remote, prerelease-bump mismatch)
     - Raw ``str(exc)``, or an uncaught traceback
     - Opt-in "what / why / fix" messages (``actionable_errors``)
   * - Per-component "what would this release do" plan for a monorepo
     - None
     - Opt-in report-only table (``summary``)
   * - Stable release notes after a prerelease line (prerelease tags
       "consume" the commits, leaving the stable section empty)
     - Won't fix upstream
     - Opt-in aggregation (``stable_notes_aggregate``)
   * - Machine-readable output for the release decision (a CI job or agent
       reading the result has to parse English prose)
     - None -- prose on stderr, one bare version string on stdout
     - Opt-in ``--format json`` on ``version`` and ``publish``
   * - Releasing from a branch that is behind, ahead of, or diverged from its
       upstream (the release is cut from a history the remote does not have)
     - Checked only at push time, after the release commit and tag exist locally
     - ``verify`` and ``doctor`` fetch the upstream branch and block first
   * - Config / CLI / GitHub Action interface
     - --
     - Identical (drop-in)

.. note::

   The guards are **on by default**. The registry-collision guard auto-targets PyPI for a
   project that declares ``[project].name`` and **fails closed** -- if the registry is
   unreachable (network / rate-limit / 5xx) it aborts the release rather than risk a double
   publish, which couples release availability to the registry's uptime. Tune or disable per
   repository under ``[tool.semantic_release.bsr]`` (``guard_orphan_tag``,
   ``guard_registry_collision``, ``registry = "pypi" | "npm" | "none"``).

.. note::

   Guards evaluate even under ``--noop`` / dry-run -- this is deliberate, so a dry-run
   surfaces would-be blocks instead of silently skipping the safety checks a real release
   would hit. In dry-run, the registry-collision guard still performs a live, read-only
   HTTP GET against the target registry (PyPI/npm) to check whether the computed version
   already exists; no commit, tag, or push is made either way.

Configuration reference
-----------------------

Every fork addition lives under ``[tool.semantic_release.bsr]`` in the same config file
upstream already reads (``pyproject.toml``, ``setup.cfg``, ``releaserc.toml``, ...). The
two guards are **on** by default; everything else is **off** by default, so an untouched
config behaves exactly like upstream.

.. list-table::
   :header-rows: 1
   :widths: 32 18 50

   * - Key
     - Default
     - What it does
   * - ``guard_orphan_tag``
     - ``true``
     - Fail loud when the version recomputes to an already-released tag that is no
       longer reachable from ``HEAD`` (a rebase / force-push dropped the release commit).
   * - ``guard_registry_collision``
     - ``true``
     - Fail closed when the computed version already exists on the target registry.
   * - ``registry``
     - auto
     - ``"pypi"``, ``"npm"`` or ``"none"``. Auto-targets PyPI when ``[project].name``
       is declared.
   * - ``path_filter`` / ``paths``
     - ``false`` / ``[]``
     - Count only commits touching the configured path prefixes toward this
       component's bump and changelog.
   * - ``explain``
     - ``false``
     - Report the real reason a run did or did not release.
   * - ``actionable_errors``
     - ``false``
     - Replace recurring cryptic failures with "what / why / fix" messages.
   * - ``summary`` / ``components``
     - ``false`` / ``[]``
     - Print a report-only, per-component release plan for a monorepo.
   * - ``stable_notes_aggregate`` / ``stable_notes_scope``
     - ``false`` / ``"line"``
     - Fold the notes of intervening prereleases into the stable release they
       finalize.

Every diagnostic below writes to **stderr**, so ``semantic-release version`` keeps
printing only the version number on stdout and stays safe to capture in a shell
substitution.

Release diagnostics (``explain``)
---------------------------------

When ``next_version()`` recomputes a version that already exists, upstream always prints
the same line -- ``No release will be made, X has already been released!`` -- no matter
what actually happened. The usual real cause is that **no commit since the last release
qualified for a bump**, a fact upstream only logs at ``INFO`` and never surfaces.

.. code-block:: toml

    [tool.semantic_release.bsr]
    schema_version = 1
    explain = true

With ``explain`` on, that line is replaced by the classified cause:

- ``NO_QUALIFYING_COMMITS`` -- commits were scanned, none were releasable (no
  ``feat`` / ``fix`` / breaking-change commits). This is the case upstream misattributes.
- ``ALREADY_RELEASED_NOOP`` -- the current tip is already tagged; a genuine re-dispatch
  with nothing new to release.
- ``ORPHAN`` -- the version recomputes to an already-released but *unreachable* tag,
  which is the silent-release-freeze the orphan-tag guard exists for.

On a run that *does* release, it also prints a "why this bump" line -- the bump level,
the per-commit-type breakdown behind it, the base version, and how many commits were
scanned::

    better-semantic-release explain: minor bump from 2 feat, 3 fix commit(s) since 1.4.0 (5 commit(s) scanned).

Actionable error messages (``actionable_errors``)
-------------------------------------------------

Upstream surfaces its most-cited failures as a bare ``str(exc)`` with no framing, and
leaves two of them uncaught entirely (raw traceback).

.. code-block:: toml

    [tool.semantic_release.bsr]
    schema_version = 1
    actionable_errors = true

With the flag on, these categories are rewritten as "what happened / why / how to fix":

- **PRERELEASE BUMP MISMATCH** -- a prerelease-level bump was requested but the base
  version is not already a prerelease.
- **INVALID CONFIGURATION** -- each failing key is listed as
  ``[tool.semantic_release.<key>]: <reason>`` instead of a raw pydantic dump.
- **PARSER LOAD FAILED** -- lists the valid parser names (``angular``, ``conventional``,
  ``conventional-monorepo``, ``emoji``, ``scipy``) and the ``module:ClassName`` form.
- **GIT REMOTE NOT FOUND** -- shows both fixes (add the remote, or point
  ``[tool.semantic_release.remote]`` at an existing one).
- **TAG_FORMAT MISMATCH** -- a note emitted when the repository has git tags but *none*
  match the configured ``tag_format``, which otherwise makes upstream silently treat the
  repository as having no prior releases and start over from the initial version.

.. note::

   ``MissingGitRemote`` and ``ParserLoadError`` are not caught by upstream at all. With
   ``actionable_errors`` off they are deliberately re-raised unchanged, so output stays
   byte-for-byte identical to upstream; only with the flag on are they caught and
   enriched. This is pure message enrichment -- no new exception types, and no change to
   exit codes.

Monorepo path filtering
-----------------------

Upstream's ``directory:`` input only selects *where* config (``pyproject.toml``,
``tag_format``, ...) is read from -- it does not filter *which* commits are analyzed, so
in a monorepo a commit touching an unrelated component still bumps this component's
version and shows up in its changelog. This is opt-in and **off by default** (drop-in):
enable it under ``[tool.semantic_release.bsr]``.

.. code-block:: toml

    [tool.semantic_release.bsr]
    schema_version = 1
    path_filter = true
    paths = ["apps/api", "libs/shared"]

- ``path_filter`` (default ``false``) -- master switch. When ``false`` the fork behaves
  identically to upstream: every commit since the last release counts, regardless of
  which paths it touched.
- ``paths`` (default ``[]``, repository-root-relative) -- one or more path prefixes; a
  commit only counts toward this component if it changed a file under one of them.
  Multiple entries are OR'd together, which supports a component that also depends on
  shared code (e.g. ``["apps/api", "libs/shared"]``).
- When ``path_filter`` is ``true`` and ``paths`` is left empty, it defaults to the run
  directory (the GitHub Action's ``directory:`` input) made relative to the repository
  root.

.. note::

   Path filtering applies to **both** the version-bump computation and the generated
   changelog -- a commit excluded from one is excluded from the other.

Monorepo release-plan summary (``summary``)
-------------------------------------------

Neither upstream's ``conventional-monorepo`` parser nor the path filter above tells you
what a release run *would* do across a monorepo's components before it does it.

.. code-block:: toml

    [tool.semantic_release.bsr]
    schema_version = 1
    summary = true
    components = [
        { name = "api", paths = ["apps/api", "libs/shared"] },
        { name = "web", paths = ["apps/web"] },
    ]

Each row is computed with the **same** ``next_version()`` upstream uses for the real
release, scoped to that component's paths:

.. code-block:: text

    better-semantic-release summary: monorepo release plan
    component  would-release  level       commits  sample paths                            version
    ---------  -------------  ----------  -------  --------------------------------------  -------
    api        yes            MINOR       4        apps/api/main.go, apps/api/handlers.go  1.4.0
    web        no             NO_RELEASE  0        -                                       1.2.3

- The report is **read-only** -- nothing is committed, tagged, pushed or persisted, and
  it renders before any persistence step, so it appears whether or not the run itself
  ends up releasing.
- ``components`` is optional. Left empty, you get a single row built from ``bsr.paths``
  and named after ``[project].name`` -- so a non-monorepo project still gets a plan
  instead of an empty report.
- A component with no ``paths`` means "the whole repository" (the filter is a
  passthrough), not "nothing".

Stable release notes aggregation (``stable_notes_aggregate``)
-------------------------------------------------------------

Upstream buckets every commit under the *nearest* tag walking back from ``HEAD``. Once a
line has ``rc``/``beta`` tags, those prereleases have already "consumed" the commits, so
finalizing the stable version with no brand-new commits of its own produces a release
section that is empty -- or fragmented across the prerelease tags instead of one grouped
``vX.Y.Z`` section. This is the most-cited changelog complaint upstream (issues #555,
#817, #1377, #1440) and is won't-fix there.

.. code-block:: toml

    [tool.semantic_release.bsr]
    schema_version = 1
    stable_notes_aggregate = true
    stable_notes_scope = "line"  # or "since_stable"

With this on, the notes of every intervening prerelease are merged into the stable
release that finalizes them, de-duplicated by commit sha, covering **both** the written
changelog and the VCS release notes. It only ever runs for a genuine stable finalize; a
prerelease run is untouched.

- ``scope = "line"`` (default) -- fold in prereleases sharing the stable version's
  ``major.minor.patch``.
- ``scope = "since_stable"`` -- walk back from the new version and fold in *every*
  intervening prerelease regardless of line, stopping at (and excluding) the previous
  stable tag. This differs from ``"line"`` when a prerelease track was abandoned
  mid-line: if a forced bump moved ``0.2.0-beta.1`` to ``1.0.0-beta.1``, ``"line"``
  picks up only ``1.0.0-beta.1`` while ``"since_stable"`` also folds in the abandoned
  ``0.2.0-beta.1``.

.. note::

   This is off by default because -- unlike the diagnostics above -- it changes the
   changelog **content**, which is a committed artifact.

Machine-readable output (``--format json``)
--------------------------------------------

Everything above is reported as English prose. That is the right default for a human
reading a CI log, and the wrong one for the CI job itself: to answer "did this release,
and why not", a script has to either match on message text or re-derive the answer from
``git``. ``--format json`` is the exit for the data the tool already computed.

It is a **CLI flag, not a** ``[tool.semantic_release.bsr]`` **key** -- it describes how
one invocation reports, not how the repository releases, so it does not belong in a
committed config that every other run would inherit.

.. code-block:: console

    $ semantic-release version --print --format json
    {
      "schema_version": 1,
      "released": false,
      "version": "1.3.0",
      "tag": "v1.3.0",
      "is_prerelease": false,
      "previous_version": "1.2.3",
      "reason": null,
      "commit_count": 7,
      "level_bump": "minor",
      "type_counts": { "features": 4, "bug fixes": 3 },
      "components": []
    }

Three guarantees, with no exceptions to memorize:

- **stdout carries exactly one JSON document and nothing else** -- for every way the
  command can end, including ``--print``, ``--print-last-released``, a run that makes no
  release, and the failure exits. A caller can run ``json.loads`` over the whole stream
  without special-casing any path. (``--print-last-released`` has no bare line to print
  in this mode; its datum travels in ``previous_version``.)
- **Human output is unchanged without the flag** -- byte-for-byte, asserted directly by
  the test suite. Anything parsing today's ``--print`` line is unaffected.
- **The decision data does not depend on the diagnostics being on.** ``explain`` controls
  what is *narrated*; the document reports ``reason``, ``level_bump`` and ``type_counts``
  whether or not it is set. (``components`` is the one exception: it mirrors the
  ``summary`` report, so it is ``[]`` unless ``summary`` is configured.)

The full field reference for both documents is in ``docs/api/commands.rst``, under the
``--format`` option of each command. ``schema_version`` is ``1``; it exists so a
consumer can pin behavior if fields are ever added or renamed.

Branch sync check (``verify`` / ``doctor``)
-------------------------------------------

Upstream compares the local branch with the remote only when ``version`` pushes, which
is after the release commit and tag have been created locally. ``verify`` and ``doctor``
run the same comparison up front: they fetch the branch's upstream (only its
remote-tracking ref is updated; no tags, no working tree, no local branch) and compare it
with ``HEAD``.

- ``BRANCH_SYNC`` passes when ``HEAD`` and the upstream are the same commit.
- ``BRANCH_BEHIND`` fails when the upstream has commits ``HEAD`` lacks. Fix:
  ``git pull --ff-only``.
- ``BRANCH_DIVERGED`` fails when both sides have commits the other lacks. Fix:
  ``git pull --rebase``.
- ``BRANCH_AHEAD`` fails when ``HEAD`` has commits the remote does not. Those commits
  have not been reviewed or tested on the remote yet, and a tag-only release would be
  refused at push time anyway. Fix: push them (``git push <remote> HEAD:<branch>``) and
  let CI pass first.
- ``BRANCH_SYNC_UNCONFIRMED`` fails closed when the upstream cannot be fetched. When the
  configured remote has no credentials, the fetch is retried once with the HVCS push URL;
  any credentials in the error text are masked.

All five are blockers: ``verify`` exits 1, and ``doctor`` reports ``RESULT: BLOCKED``
(exit 1 with ``--strict``). No upstream branch, no remote, a detached ``HEAD`` (common in
CI checkouts of a single commit), or a directory that is not a git repository is reported
as a skip, never a crash. In a shallow clone the counts can be incomplete and the row says
so; an out-of-sync shallow clone still fails.

``--offline`` (on both commands) and ``--noop`` never fetch. The branch is compared with
the local remote-tracking ref as it is, and the row says that ref may be stale: a match is
reported as a skip rather than a pass, while a local mismatch still fails.
``doctor --offline`` cannot be combined with ``--check-registry``.

Sponsors & Commercial Support
=============================

This project is open source under the Apache-2.0 license and free to use. If it saves
your team time, consider backing ongoing maintenance via
`GitHub Sponsors <https://github.com/sponsors/n24q02m>`_ ($5, $25, $100 monthly, or
custom amount).

Need self-hosted hardening, release-pipeline setup, or scoped commercial support ($199
setup, $399 custom MCP sprint, $100/mo advisory)? See
`Sponsors & Support <https://docs.n24q02m.com/support/>`_ or email
`contact@n24q02m.com <mailto:contact@n24q02m.com>`_.

----

Python Semantic Release
***********************

*Automating Releases via SemVer and Commit Message Conventions*

----

The official documentation for Python Semantic Release can be found at
`python-semantic-release.readthedocs.io`_.

GitHub Action
=============

When using the Python Semantic Release GitHub Action, it executes the command
``semantic-release version`` using `python-semantic-release`_.

The usage information and examples for this GitHub Action is available under
the `GitHub Actions section`_ of `python-semantic-release.readthedocs.io`_.

.. _GitHub's own hardening guide: https://docs.github.com/en/actions/reference/secure-use-reference#using-third-party-actions
.. _python-semantic-release: https://pypi.org/project/python-semantic-release/
.. _python-semantic-release.readthedocs.io: https://python-semantic-release.readthedocs.io/en/stable/
.. _GitHub Actions section: https://python-semantic-release.readthedocs.io/en/stable/configuration/automatic-releases/github-actions.html
