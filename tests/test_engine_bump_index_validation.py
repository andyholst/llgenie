"""Pins are validated against the package index before anything is written (issue #7155).

The daily bump ranked `litert` by upstream *git tags* and opened a PR whose image can
never build: PyPI has no `litert-lm` 0.20.2, so the frozen `uv pip install
litert-lm==0.20.2` resolves nothing (run 49450986014). The producer now consults the
package index the install step actually reads and ranks only installable pins, with a
loud verdict for every refused tag. Hermetic: fake `git ls-remote` and a fake index,
no network.
"""
from __future__ import annotations

import pytest

from scripts import engine_bump as eb

#: The pip-shaped install step a bump candidate carries; the package name and the
#: `{version}` token are what the seam reads (issue #7155).
PIP_INSTALL = {"cpu": ["uv pip install --system --break-system-packages litert-lm=={version}"]}


def _ls_remote_output(tags: list[str]) -> str:
    return "\n".join(f"{i:040x}\trefs/tags/{t}" for i, t in enumerate(tags))


def _skill(ref: str, install: dict | None = None, **over) -> dict:
    skill = {"id": "fakeskill", "repo": "https://example.invalid/x.git", "ref": ref,
             "ref_kind": "tag", "pinned": "0" * 40, "servable": True}
    if install is not None:
        skill["install"] = install
    skill.update(over)
    return skill


def _plan(monkeypatch, tags: list[str], index, skill: dict):
    """Run plan() for one fake engine against fake tags and a fake package index."""

    class P:
        returncode = 0
        stdout = _ls_remote_output(tags)

    monkeypatch.setattr(eb, "_run", lambda *a, **k: P())
    monkeypatch.setattr(eb.es, "load_skills", lambda: {"fakeskill": skill})
    monkeypatch.setattr(eb, "index_versions", lambda pkg: index(pkg))
    return eb.plan("fakeskill")


def test_unsatisfiable_tag_is_refused_and_nothing_is_written(monkeypatch, capsys):
    # Given litert's exact facts: pinned v0.20.1, upstream cuts v0.20.2, PyPI never published it
    rows = _plan(monkeypatch, ["v0.19.0", "v0.20.0", "v0.20.1", "v0.20.2"],
                 lambda pkg: {"0.19.0", "0.20.0", "0.20.1"} if pkg == "litert-lm" else set(),
                 _skill("v0.20.1", PIP_INSTALL))
    out = capsys.readouterr().out

    # Then the refusal is a loud verdict naming the package and the missing version,
    # and the plan row says `unsatisfiable pin` with no candidate — nothing to write
    assert "refused" in out and "litert-lm==0.20.2" in out
    assert [r["status"] for r in rows] == ["unsatisfiable pin"]
    assert rows[0]["new_ref"] == "" and rows[0]["new_sha"] == ""
    assert rows[0]["rejected"] == ["v0.20.2"] and rows[0]["package"] == "litert-lm"


def test_ranking_picks_the_newest_installable_tag(monkeypatch, capsys):
    # Given a pin at v0.19.0, upstream at v0.20.2, and the index missing only 0.20.2
    rows = _plan(monkeypatch, ["v0.19.0", "v0.20.0", "v0.20.1", "v0.20.2"],
                 lambda pkg: {"0.19.0", "0.20.0", "0.20.1"},
                 _skill("v0.19.0", PIP_INSTALL))

    # Then the bump candidate is the newest INSTALLABLE tag, not the newest tag,
    # and the refusal of 0.20.2 is printed
    assert rows[0]["status"] == "bump" and rows[0]["new_ref"] == "v0.20.1"
    assert "litert-lm==0.20.2" in capsys.readouterr().out


def test_a_non_pip_engine_never_touches_the_index(monkeypatch):
    # Given an engine whose skill has no pip install at all (a source build)
    def boom(pkg):
        raise AssertionError("the package index must not be consulted for a non-pip engine")

    rows = _plan(monkeypatch, ["v0.19.0", "v0.20.0", "v0.20.1", "v0.20.2"], boom,
                 _skill("v0.19.0", {"cpu": ["git clone {repo} && make -j"]}))

    # Then the candidate is the newest stable tag as before
    assert rows[0]["status"] == "bump" and rows[0]["new_ref"] == "v0.20.2"


def test_bump_stops_with_the_unsatisfiable_verdict(monkeypatch):
    # Given a plan that refuses the only candidate above the pin
    _plan(monkeypatch, ["v0.20.1", "v0.20.2"], lambda pkg: {"0.20.1"}, _skill("v0.20.1", PIP_INSTALL))
    # (re-fake it once, then call bump on the same fakes)

    # When the single-engine bump runs against that plan
    with pytest.raises(SystemExit) as caught:
        eb.bump("fakeskill")

    # Then it stops with the verdict naming the package and the refused tag — no writes ran
    msg = str(caught.value)
    assert "refused" in msg and "litert-lm" in msg and "v0.20.2" in msg


def test_unreachable_index_fails_open_with_a_warning(monkeypatch, capsys):
    # Given the package index cannot be read at all
    def raise_exc(pkg):
        raise OSError("index unreachable")

    class P:
        returncode = 0
        stdout = _ls_remote_output(["v0.20.0", "v0.20.1", "v0.20.2"])

    real = eb.index_versions  # capture before the seam is faked away
    monkeypatch.setattr(eb, "_run", lambda *a, **k: P())
    monkeypatch.setattr(eb.es, "load_skills", lambda: {"fakeskill": _skill("v0.20.0", PIP_INSTALL)})
    monkeypatch.setattr(eb, "index_versions", lambda pkg: real(pkg, fetch=raise_exc))
    rows = eb.plan("fakeskill")
    out = capsys.readouterr().out

    # Then the run warns loudly but still proposes the newest tag — fail open
    assert "package index lookup for litert-lm failed" in out
    assert rows[0]["status"] == "bump" and rows[0]["new_ref"] == "v0.20.2"


def test_the_seam_reads_the_real_litert_skill():
    # Given the committed litert skill (its install step is the seam's input)
    skill = eb.es.get_skill("litert")

    # Then the seam finds the PyPI package the params install at {version}
    assert eb._pip_package(skill) == "litert-lm"
