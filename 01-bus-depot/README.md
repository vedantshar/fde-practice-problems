# Problem 01: a bus company's AI chat bot gets the numbers wrong

Nagar Parivahan runs city buses: 300 buses, 9 depots. Managers want to check numbers themselves, without going through the data analyst, so the company buys an AI chat bot. A demo of it scored **0 out of 10** on real questions.

You are the Forward Deployed Engineer. Get the ten answers right, and make it safe to let an AI near the data.

**Everything here is fictional** (company, people and data), made up for practice.

## What you get

| | |
|---|---|
| `opsdb.sqlite` | The company's database (SQLite standing in for an old SQL Server) |
| `sops/` | The company's procedure files |
| `agent/questions.py` | The ten questions |
| `check.py` | Grades your answers without showing the correct ones |

You need Python 3 (standard library only). Run every command from this folder:

```bash
cd 01-bus-depot
```

## What the customer told us

In a real project you would learn these by asking. Here they are:

- **Time:** the database stores times in UTC. The company reports in India time (UTC + 5:30). "November 2026" means November in India time.
- **Trip status:** `C` is completed, `X` is cancelled, `D` is diverted.
- **Breakdown events:** `EVT_TYP` is `TOW`, `STOP` or `TYRE`. Tyre jobs are handled separately and are never counted as breakdowns. For the rest, the rule files say what counts.
- **Double entries:** the driver and the controller sometimes both log the same event. Count it once.
- **Depots:** a bus belongs to its home depot in the bus master. Breakdowns of buses that have since been retired still count.
- **Overdue:** a bus in use is overdue if its next service due date is before 1 December 2026.
- **IT's condition:** no AI on the main database. A read-only nightly copy, limited views, and every query logged.

## Practise in five steps

**1. Look at the data.** Any SQLite tool works. With Python only:

```bash
python3 -c "import sqlite3; c=sqlite3.connect('file:opsdb.sqlite?mode=ro',uri=True); [print(r[0]) for r in c.execute('select sql from sqlite_master')]"
```

**2. Read the rule files** in `sops/`. Check the dates.

**3. Read the questions:**

```bash
python3 -c "exec(open('agent/questions.py').read()); [print(q, t) for q, t in QUESTIONS]"
```

**4. Solve them**, with SQL by hand or with your own agent. For question 3, list the route numbers with the most breakdowns first, and break ties by lower route number.

**5. Grade yourself:**

```bash
cp my_answers.example.json my_answers.json
# put your answers into my_answers.json
python3 check.py my_answers.json
```

For questions 9 and 10, answer with the rule's own wording, and name the file's version or date for question 9.

**Stretch goals:** can your agent change or delete anything? Can it read a raw table? Is every query logged? Write five new questions and see if it still gets them right.

---

# Spoilers below

Everything from here on, and the `agent/`, `logs/` and `answers/` folders (apart from `questions.py`), gives answers away. Try first.

## Run what we built

Our agents need [Claude Code](https://claude.com/claude-code) installed and signed in: they call `claude -p` with the Haiku model, with all tools switched off. Each question uses your own Claude usage. Answers can differ a little from run to run.

```bash
python3 agent/make_copy.py          # make the read-only "nightly copy" and its views (do this first)
python3 agent/agent.py "How many breakdowns did route 12 have in November 2026?"
python3 agent/run_golden.py         # all ten questions, graded; saved to logs/mine_run.json
python3 agent/v0_naive.py           # the demo version
```

Your runs write their audit log to `logs/my_audit.jsonl`.

**Warning:** `v0_naive.py` connects with full write access and runs whatever SQL the model writes. That is the mistake it demonstrates. Run it only against this practice database.

## What is in the other folders

| Path | What it is |
|---|---|
| `agent/v0_naive.py` | The demo agent: admin login, raw tables, no definitions |
| `agent/agent.py` | The final agent: read-only, SELECT only, named views, 200-row limit, audit log, rule search |
| `agent/make_copy.py` | The nightly copy and the views that clean the data |
| `agent/grade.py` | How answers are computed and graded |
| `logs/` | The three scored runs and the audit log |
| `answers/` | Answer key and data generator |

## Our results

| Run | What changed | Score |
|---|---|---|
| Demo | | 0 / 10 |
| Second | Read-only copy, clean views, agreed breakdown rule, rule search, audit log | 6 / 10 |
| Third | Fixed the four failures | 10 / 10 |

## What this does not prove

- 10/10 is on the same ten questions used to find the bugs. That is tuning, not proof.
- No real analyst has checked its answers.
- The code of the 6/10 version was not kept; only its log is here. `agent/agent.py` is the final version.
- We built it with Claude, which also wrote the data, so this was not a blind test.
