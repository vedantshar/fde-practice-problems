"""Grade your ten answers. Says right or wrong only, never the correct value.
Usage: python3 check.py my_answers.json"""
import json
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "agent"))
from grade import grade, truth
from questions import QUESTIONS

if len(sys.argv) != 2:
    sys.exit(__doc__)
try:
    with open(sys.argv[1]) as f:
        mine = json.load(f)
except (OSError, ValueError) as e:
    sys.exit(f"Could not read {sys.argv[1]}: {e}")

key = truth()
score = 0
for qid, question in QUESTIONS:
    given = str(mine.get(qid, "")).strip()
    text = given if qid in ("Q09", "Q10") else f"VALUE: {given}"
    ok = bool(given) and bool(grade(qid, text, key))
    score += ok
    print(f"{qid}  {'right' if ok else 'wrong' if given else 'blank'}  {question}")
print(f"\nScore: {score} / {len(QUESTIONS)}")
