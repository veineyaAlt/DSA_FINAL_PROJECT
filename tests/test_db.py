#!/usr/bin/env python3
"""Test cases from the proposal (postgres-free, for a temp copy of the DB).

Run:  python3 tests/test_db.py
Each test = an insert that must fail on a constraint, or a query with the expected result.
"""
import os
import sqlite3
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/..")
from db import init_db, get_conn  # noqa: E402

passed = failed = 0


def expect_fail(conn, sql, args, label):
    global passed, failed
    try:
        conn.execute(sql, args)
        conn.commit()
        print(f"[FAIL] {label}: constraint was NOT fired!")
        failed += 1
    except sqlite3.Error as e:
        print(f"[OK]   {label}: {type(e).__name__}: {e}")
        conn.rollback()
        passed += 1


def expect_ok(conn, sql, args, label):
    global passed, failed
    try:
        conn.execute(sql, args)
        conn.commit()
        print(f"[OK]   {label}")
        passed += 1
    except sqlite3.Error as e:
        conn.rollback()
        print(f"[FAIL] {label}: {e}")
        failed += 1


def main():
    global passed, failed
    import seed
    path = os.path.join(tempfile.mkdtemp(), "test.db")
    old_path = seed.DB_PATH  # noqa
    seed.DB_PATH = path
    init_db(path)
    conn = get_conn(path)
    conn2 = None

    # ---- users
    u1 = conn.execute("INSERT INTO users(email, password_hash, display_name)"
                      " VALUES ('a@x.com','h','A')").lastrowid
    u2 = conn.execute("INSERT INTO users(email, password_hash, display_name)"
                      " VALUES ('b@x.com','h','B')").lastrowid
    u3 = conn.execute("INSERT INTO users(email, password_hash, display_name)"
                      " VALUES ('c@x.com','h','C')").lastrowid
    conn.commit()
    expect_fail(conn, "INSERT INTO users(email,password_hash,display_name)"
                      " VALUES ('A@X.COM','h','dup')",
                (), "T1: UNIQUE(email) rejects email duplicate (case-insensitive)")

    # ---- group + membership
    g1 = conn.execute(
        "INSERT INTO groups(organizer_id, group_name, event_date, join_deadline,"
        " join_code) VALUES (?, 'Test', '2026-12-20', '2026-12-10', 'AAA11111')",
        (u1,)).lastrowid
    for u in (u1, u2, u3):
        conn.execute("INSERT INTO membership(group_id, user_id) VALUES (?,?)", (g1, u))
    conn.commit()
    expect_fail(conn, "INSERT INTO membership(group_id,user_id) VALUES (?,?)",
                (g1, u1), "T2: PK(group_id,user_id) rejects re-joining the group")

    # ---- wishes
    expect_fail(conn, "INSERT INTO wishes(group_id, user_id, wish_title)"
                      " VALUES (?,?,?)", (g1, 999, 'x'),
                "T3: FK(wish→membership) rejects a stranger")
    expect_fail(conn, "INSERT INTO wishes(group_id, user_id, wish_title, priority)"
                      " VALUES (?,?,?,?)", (g1, u1, "Socks", 4),
                "T4: CHECK(priority 1..3) rejects priority 4")
    expect_ok(conn, "INSERT INTO wishes(group_id,user_id,wish_title,priority)"
                    " VALUES (?,?,?,?)", (g1, u1, "Socks", 1), "T5: valid wish is saved")

    # ---- assignments
    expect_fail(conn, "INSERT INTO assignments(group_id,giver_id,receiver_id,secret_code)"
                      " VALUES (?,?,?,?)", (g1, u1, u1, "C1"),
                "T6: CHECK(giver≠receiver) rejects self-assignment")
    expect_ok(conn, "INSERT INTO assignments(group_id,giver_id,receiver_id,secret_code)"
                    " VALUES (?,?,?,?)", (g1, u1, u2, "CODE-1"),
              "T7: valid assignment is saved")
    expect_fail(conn, "INSERT INTO assignments(group_id,giver_id,receiver_id,secret_code)"
                      " VALUES (?,?,?,?)", (g1, u3, u2, "CODE-2"),
                "T8: UNIQUE(group_id,receiver_id) rejects double receiving")
    expect_fail(conn, "INSERT INTO assignments(group_id,giver_id,receiver_id,secret_code)"
                      " VALUES (?,?,?,?)", (g1, 999, u3, "C9"),
                "T9: FK(assignment→membership) rejects a batch without the giver")

    # ---- exclusions
    expect_fail(conn, "INSERT INTO exclusions(group_id,user_id,target_user_id)"
                      " VALUES (?,?,?)", (g1, u1, u1),
                "T10: CHECK(user≠target) rejects self-exclusion")

    # ---- feedback
    expect_fail(conn, "INSERT INTO feedback(assignment_id, rating)"
                      " SELECT assignment_id, 6 FROM assignments WHERE secret_code='CODE-1'",
                (), "T11: CHECK(rating 1..5) rejects rating=6")

    # ---- join queries from the proposal
    row = conn.execute("""SELECT COUNT(*) AS n FROM view_open_groups
                          WHERE group_id=?""", (g1,)).fetchone()
    print(f"[{'OK' if row['n']==1 else 'FAIL'}]  T12: view_open_groups "
          f"shows the test group ({row['n']})")
    passed, failed = passed + (row["n"] == 1), failed + (row["n"] != 1)

    # assignment → wish (the giver's list)
    expect_ok(conn, "INSERT INTO wishes(group_id,user_id,wish_title,priority)"
                    " VALUES (?,?,?,?)", (g1, u2, "Book", 2),
              "T13a: the receiver also filled the lista")
    row = conn.execute("""SELECT w.wish_title
                          FROM assignments a JOIN wishes w
                            ON w.group_id=a.group_id AND w.user_id=a.receiver_id
                          WHERE a.secret_code='CODE-1'""", ()).fetchone()
    ok = row and row["wish_title"] == "Book"
    print(f"[{'OK' if ok else 'FAIL'}]  T13: giver sees the wish of the assigned one")
    passed, failed = passed + bool(ok), failed + (not ok)

    # ---- draw algorithm (draw_pairs: permutation honoring exclusions)
    os.environ.setdefault("SANTADB", path)   # чтобы import app не трогал боевой БД
    from app import draw_pairs
    u4 = conn.execute("INSERT INTO users(email,password_hash,display_name)"
                      " VALUES ('d@x.com','h','D')").lastrowid
    conn.commit()
    g2 = conn.execute("INSERT INTO groups(organizer_id, group_name, event_date, join_deadline,"
                      " join_code) VALUES (?, 'DrawTest', '2026-12-25', '2026-12-15', 'BBB22222')",
                      (u1,)).lastrowid
    for u in (u1, u2, u3, u4):
        conn.execute("INSERT INTO membership(group_id, user_id) VALUES (?,?)", (g2, u))
    conn.execute("INSERT INTO exclusions(group_id, user_id, target_user_id) VALUES (?,?,?)",
                 (g2, u1, u2))
    conn.commit()
    pairs = draw_pairs(conn, g2)
    givers = [a for a, _ in pairs]; receivers = [b for _, b in pairs]
    ok = (pairs is not None
          and sorted(givers) == [u1, u2, u3, u4]
          and sorted(receivers) == [u1, u2, u3, u4]
          and all(a != b for a, b in pairs)
          and (u1, u2) not in pairs)
    print(f"[{'OK' if ok else 'FAIL'}]  T15: draw = permutation of 4, honors exclusions {pairs}")
    passed, failed = passed + ok, failed + (not ok)

    # deadlock: 2 members mute each other
    g3 = conn.execute("INSERT INTO groups(organizer_id, group_name, event_date, join_deadline,"
                      " join_code) VALUES (?, 'Dead', '2026-12-25', '2026-12-15', 'CCC33333')",
                      (u1,)).lastrowid
    for u in (u1, u2):
        conn.execute("INSERT INTO membership(group_id, user_id) VALUES (?,?)", (g3, u))
    conn.execute("INSERT INTO exclusions(group_id, user_id, target_user_id) VALUES (?,?,?)",
                 (g3, u1, u2))
    conn.execute("INSERT INTO exclusions(group_id, user_id, target_user_id) VALUES (?,?,?)",
                 (g3, u2, u1))
    conn.commit()
    ok = draw_pairs(conn, g3) is None
    print(f"[{'OK' if ok else 'FAIL'}]  T16: draw detects a deadlock of exclusions (returns None)")
    passed, failed = passed + ok, failed + (not ok)

    # ---- feedback report view
    expect_ok(conn, "INSERT INTO feedback(assignment_id, rating)"
                    " SELECT assignment_id, 4 FROM assignments WHERE secret_code='CODE-1'",
              (), "T17a: valid feedback rating=4 is saved")
    row = conn.execute("SELECT reviews_count, avg_rating FROM view_gift_reports"
                       " WHERE group_id=?", (g1,)).fetchone()
    ok = row and row["reviews_count"] == 1 and row["avg_rating"] == 4
    print(f"[{'OK' if ok else 'FAIL'}]  T17: view_gift_reports counts reviews "
          f"({dict(row) if row else None})")
    passed, failed = passed + ok, failed + (not ok)

    # cascade: deleting the group removes membership/wishes/assignments
    conn.execute("DELETE FROM groups WHERE group_id=?", (g1,))
    conn.commit()
    n = conn.execute("SELECT COUNT(*) AS n FROM membership WHERE group_id=?",
                     (g1,)).fetchone()["n"]
    ok = n == 0
    print(f"[{'OK' if ok else 'FAIL'}]  T14: ON DELETE CASCADE cleaned up data")
    passed, failed = passed + ok, failed + (not ok)

    print(f"\nResult: passed {passed}, failed {failed}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
