import pytest

from rvbuild.graph import Scheduler, downstream, select, topo_order
from rvbuild.steps import Step


def mk(id, deps=(), tags=()):
    return Step(id=id, kind="py", action=("script", "x.py", ()), outputs=[], deps=list(deps), tags=set(tags))


def table(*steps):
    return {s.id: s for s in steps}


def test_topo_order_respects_deps():
    s = table(mk("c", ["b"]), mk("b", ["a"]), mk("a"))
    assert topo_order(s) == ["a", "b", "c"]


def test_cycle_raises():
    s = table(mk("a", ["b"]), mk("b", ["a"]))
    with pytest.raises(ValueError, match="cycle"):
        topo_order(s)


def test_downstream_includes_transitive():
    s = table(mk("a"), mk("b", ["a"]), mk("c", ["b"]), mk("d"))
    assert downstream(s, {"a"}) == {"a", "b", "c"}


def test_select_only_tag_pulls_stale_upstream():
    s = table(mk("layout"), mk("part:RV-601", ["layout"], ["dock"]), mk("asm:RV-600", ["part:RV-601"], ["dock"]),
              mk("part:RV-301", ["layout"], ["robot"]))
    got = select(s, only=["dock"], skip=[], stale={"layout", "part:RV-601", "asm:RV-600", "part:RV-301"})
    assert got == {"layout", "part:RV-601", "asm:RV-600"}


def test_select_part_number():
    s = table(mk("part:RV-306"), mk("export:RV-306", ["part:RV-306"]), mk("drawing:RV-306", ["part:RV-306"]),
              mk("part:RV-307"))
    got = select(s, only=["RV-306"], skip=[], stale=set(s))
    assert got == {"part:RV-306", "export:RV-306", "drawing:RV-306"}


def test_select_without_only_is_all_stale():
    s = table(mk("a"), mk("b", ["a"]), mk("c"))
    assert select(s, only=None, skip=[], stale={"b"}) == {"b"}


def test_skip_media():
    s = table(mk("urdf"), mk("media:bay", ["urdf"], ["media"]), mk("media:drive", ["urdf"], ["media"]))
    assert select(s, only=None, skip=["media"], stale=set(s)) == {"urdf"}


def test_failure_skips_dependents_only():
    s = table(mk("a"), mk("b", ["a"]), mk("c"), mk("d", ["b"]))
    sch = Scheduler(s, set(s))
    first = sch.ready()
    assert sorted(first) == ["a", "c"]
    assert sch.ready() == []                      # never hands the same step out twice
    sch.finish("a", False, "boom")
    assert sch.skipped["b"] == "skipped: a failed"
    assert sch.skipped["d"] == "skipped: a failed"
    sch.finish("c", True)
    assert sch.ready() == []
    assert sch.done()


def test_ready_waits_for_deps_only_inside_todo():
    s = table(mk("a"), mk("b", ["a"]))
    sch = Scheduler(s, {"b"})                     # a is fresh: not in todo, so b is ready at once
    assert sch.ready() == ["b"]
