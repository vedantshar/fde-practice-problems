# v0: the demo-style agent. Admin (read-write) connection, raw schema only, no definitions, runs whatever SQL the model writes.
import sqlite3, json, sys, os, re, time
sys.path.insert(0, os.path.dirname(__file__)); from llm import ask; from questions import QUESTIONS; from grade import truth, grade
DB=os.path.join(os.path.dirname(__file__),'..','opsdb.sqlite')
conn=sqlite3.connect(DB)   # admin connection, as in the vendor demo
schema="\n".join(r[0] for r in conn.execute("select sql from sqlite_master where type='table'"))
T=truth(); out=[]
for qid,q in QUESTIONS:
    if qid in ('Q09','Q10'): out.append({"qid":qid,"answer":"(v0 has no document tool)","ok":False}); continue
    sql=ask(f"You write SQLite queries. Schema:\n{schema}\n\nQuestion: {q}\nReturn only one SQLite query, no explanation, no markdown.").strip().strip('`')
    sql=re.sub(r'^sql\n','',sql)
    try: rows=conn.execute(sql).fetchall()[:20]; err=None
    except Exception as e: rows=[]; err=str(e)
    ans=ask(f"Question: {q}\nSQL: {sql}\nRows: {rows}\nError: {err}\nAnswer the question in one short sentence using the rows. Then on a last line write VALUE: followed only by the answer value (a number, a comma-separated list, or a name).")
    ok=grade(qid,ans,T); out.append({"qid":qid,"sql":sql,"rows":rows[:5],"answer":ans,"ok":ok,"truth":T.get(qid)})
    print(f"{qid} {'OK ' if ok else 'BAD'} | truth={T.get(qid)} | {ans[:110]}", flush=True)
json.dump(out,open(os.path.join(os.path.dirname(__file__),'..','logs','my_v0_run.json'),'w'),indent=1)
print("v0 score:", sum(o['ok'] for o in out), "/", len(out))
