# Secret Santa — a secret gift-exchange web service

Final project (Data Structures & Algorithm Analysis / Database Systems, Fall 2026).

Stack: **Python 3.12+ · Flask 3 · SQLite 3**. Everything in one folder: run from the
repository root — `db.py` looks for `schema.sql` next to itself.

## What it is

Members register, join a private group with an 8-character code, publish wish lists,
and the organiser runs a draw that assigns every member a **secret** recipient.
The draw is a derangement: nobody gifts themselves, every exclusion pair
("A must not gift B") is honoured, each member gifts and receives exactly once.

## Own data structures (dsa.py, no library containers inside)

- **HashTable** — open addressing, linear probing, power-of-two capacity,
  resize at load factor 0.7, tombstone deletion. Holds the ban map of the draw.
- **CircularList** — circular doubly linked list with an O(1) `Cursor` step,
  used by the rotation draw.
- **draw_backtracking** — DFS derangement with bans (most-restricted giver first).
  Worst case O(n!), pruned hard in practice; returns `None` when no draw exists.
- **draw_rotation** — Fisher–Yates shuffle + circle seating, O(n) per try,
  the benchmarked alternative.
- **bench.py** — measured comparison of the two draws (tables + plot).

## Run

```bash
python3 seed.py      # creates santa.db with demo data (7 users, 2 groups)
python3 app.py       # http://0.0.0.0:8000
```

Demo logins: `alisher@ex.com`, `dilnoza@ex.com`, `nikita@ex.com`, `sabina@ex.com`,
`temur@ex.com`, `lola@ex.com`, `aziz@ex.com` — password `demo1234` for all.

## Tests

```bash
python3 tests/test_dsa.py   # 11 checks: HashTable + both draws      -> passed 11
python3 tests/test_db.py     # 19 checks: constraints, joins, draw     -> passed 19
```

## Layout

| Path | Contents |
|------|----------|
| `app.py` | Flask application: routes, auth, roles, the draw |
| `dsa.py` | Own HashTable and CircularList; Fisher–Yates; both draw algorithms |
| `db.py` | Connection handling and schema initialisation |
| `schema.sql` | DDL: 7 tables, constraints, indexes, 2 views |
| `seed.py` | Demo data |
| `bench.py` | Rotation vs backtracking experiment |
| `templates/` | Jinja2 templates (landing, auth, groups, group page) |
| `tests/` | test_dsa.py, test_db.py |
| `static/` | Styles and the UI kit |

Production deployment artifacts (systemd unit, nginx config, backup script) live in
the `deploy/` directory of the project; the live service runs on an Oracle Cloud VPS
behind gunicorn and a Caddy reverse proxy.
