#!/usr/bin/env python3
"""Tests for the own data structures (dsa.py): HashTable and the draw algorithms."""
import os
import sys
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/..")
from dsa import HashTable, draw_backtracking, draw_rotation  # noqa: E402

passed = failed = 0


def check(cond, label):
    global passed, failed
    print(f"[{'OK' if cond else 'FAIL'}]  {label}")
    passed, failed = passed + bool(cond), failed + (not cond)


def main():
    # ---- HashTable: set/get/has/delete/resize
    t = HashTable()
    for i in range(500):
        t.set(f"key{i}", i * 2)
    check(len(t) == 500 and all(t.get(f"key{i}") == i * 2 for i in range(500)),
          "T18: HashTable holds 500 keys through resizes")
    t.delete("key250")
    check(not t.has("key250") and len(t) == 499 and t.get("key250", "gone") == "gone",
          "T19: HashTable delete + get-with-default")
    t2 = HashTable()
    for s in ("ab", "ba", "cab", "abc"):
        t2.set(s, 1)
    check(all(t2.has(s) for s in ("ab", "ba", "cab", "abc")),
          "T20: HashTable survives colliding keys")

    # ---- draw correctness properties
    members = list(range(30))
    banned = HashTable()
    for a in range(0, 30, 3):
        banned.set(a, {a + 1})
    for name, fn in (("rotation", lambda: draw_rotation(members, banned, Random(3))),
                     ("backtracking", lambda: draw_backtracking(members, banned))):
        p = fn()
        givers = [g for g, _ in p]; recvs = [r for _, r in p]
        check(sorted(givers) == members and sorted(recvs) == members,
              f"T21: {name} draw = full derangement (permutation)")
        check(all(g != r for g, r in p),
              f"T22: {name} draw forbids self-gifting")
        check(all(r not in banned.get(g, ()) for g, r in p),
              f"T23: {name} draw honors every banned pair")

    # ---- edge cases: infeasible instances -> None, no exception
    dead = HashTable(); dead.set(1, {2}); dead.set(2, {1})
    check(draw_backtracking([1, 2], dead) is None
          and draw_rotation([1, 2], dead, Random(0)) is None,
          "T24: two members banned both ways -> no draw, no crash")
    one = HashTable()
    check(draw_backtracking([1], one) is None,
          "T25: a single member cannot draw")

    print(f"\nResult: passed {passed}, failed {failed}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
