# v1: read-only connection, named views only, SELECT only, row limit, audit log, SOP search that returns file + date.
import sqlite3, json, os, re, sys, time, datetime
sys.path.insert(0, os.path.dirname(__file__)); from llm import ask
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.join(HERE,'..')
COPY=os.path.join(ROOT,'nightly_copy.sqlite'); SOPS=os.path.join(ROOT,'sops'); AUDIT=os.path.join(ROOT,'logs','my_audit.jsonl')
ALLOWED={'v_bus','v_depot','v_route','v_trips','v_breakdowns','v_service'}
def connect():
    c=sqlite3.connect(f"file:{COPY}?mode=ro", uri=True)
    def auth(action,a1,a2,db,view):
        if action==sqlite3.SQLITE_SELECT: return sqlite3.SQLITE_OK
        if action==sqlite3.SQLITE_READ:
            # base tables may be read only while a named view is being expanded; direct reads are denied
            if view is None and (a1 or '').lower() not in ALLOWED: return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK
        if action==getattr(sqlite3,'SQLITE_FUNCTION',31): return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_DENY
    c.set_authorizer(auth); return c
SCHEMA="""Views you may query (SQLite). All times are India time (IST).
V_BUS(bus_id, reg_no, depot_cd, model, fuel_type, purchase_date)
V_DEPOT(depot_cd, depot_name)
V_ROUTE(route_no, route_name, depot_cd, route_km)
V_TRIPS(trip_id, bus_id, route_no, start_ist, end_ist, status['completed','cancelled','diverted'], passengers)
V_BREAKDOWNS(event_id, bus_id, depot_cd, route_no, event_ist, event_type['TOW','STOP','TYRE'], duration_min, is_breakdown)   -- is_breakdown=1 applies the agreed definition (towed, or stopped over 20 minutes); count only is_breakdown=1 for 'breakdowns'
V_SERVICE(bus_id, last_service_date, service_type, next_due_date)
Bus ids look like 'B-0042' in every view. V_BREAKDOWNS already carries depot_cd (join V_DEPOT for the name); retired buses' breakdowns are kept."""
def log(rec):
    rec['ts']=datetime.datetime.now().isoformat(timespec='seconds'); open(AUDIT,'a').write(json.dumps(rec)+"\n")
def run_query(sql, who="analyst"):
    s=sql.strip().rstrip(';')
    if not re.match(r'(?is)^\s*(select|with)\b',s): log({"who":who,"tool":"run_query","sql":sql,"denied":"not a SELECT"}); return {"error":"only SELECT is allowed"}
    try:
        rows=connect().execute(s).fetchmany(200); log({"who":who,"tool":"run_query","sql":sql,"rows":len(rows)}); return {"rows":rows}
    except Exception as e:
        log({"who":who,"tool":"run_query","sql":sql,"denied":str(e)}); return {"error":str(e)}
STOP=set("the and for are was were that this with from what must have has any all how many more than before after goes into".split())
def search_sops(query, who="analyst"):
    words={w for w in re.findall(r'[a-z0-9]+',query.lower()) if len(w)>2 and w not in STOP}; hits=[]
    for f in os.listdir(SOPS):
        t=open(os.path.join(SOPS,f)).read(); low=t.lower()
        cover=sum(1 for w in words if w in low)            # how many distinct query words the document contains
        m=re.search(r'(\d{4}-\d{2}-\d{2})',f); hits.append((cover, m.group(1) if m else '', f, t))
    best=max(h[0] for h in hits)
    top=sorted([h for h in hits if h[0]>=max(1,best-1)], key=lambda h:(h[0],h[1]), reverse=True)[:2]   # most query words first; newer date breaks ties
    top=[{"file":h[2],"date":h[1],"text":h[3]} for h in top]
    log({"who":who,"tool":"search_sops","query":query,"files":[t['file'] for t in top]}); return {"docs":top}
def answer(question, who="analyst"):
    plan=ask(f"""{SCHEMA}

You can use one tool. Reply with ONLY a JSON object:
{{"tool":"run_query","sql":"<one SQLite SELECT using only the views above>"}}   for questions about numbers in the data, or
{{"tool":"search_sops","query":"<keywords>"}}   for questions about procedures and rules.
Dates: November 2026 means event_ist/start_ist >= '2026-11-01' and < '2026-12-01'.
Question: {question}""")
    m=re.search(r'\{.*\}',plan,re.S)
    try: call=json.loads(m.group(0))
    except Exception: log({"who":who,"question":question,"error":"bad plan"}); return {"answer":"I could not plan this question.","sql":None}
    res=run_query(call.get('sql',''),who) if call.get('tool')=='run_query' else search_sops(call.get('query',''),who)
    final=ask(f"Question: {question}\nTool used: {json.dumps(call)}\nResult: {json.dumps(res)[:3500]}\nAnswer in one short sentence. If the answer comes from a document, name the file and its date. If the result has an error, say so plainly and do not guess. Then on a last line write VALUE: followed only by the answer value (a number, a comma-separated list, or a name).")
    log({"who":who,"question":question,"answer":final[:300]}); return {"answer":final,"call":call}
if __name__=='__main__':
    print(answer(' '.join(sys.argv[1:]))['answer'])
