import sqlite3, re, json, os
HERE=os.path.dirname(os.path.abspath(__file__)); DB=os.path.join(HERE,'..','opsdb.sqlite')
CAN = "('B-'||printf('%04d', cast(replace(replace(lower(trim({c})),'b',''),'-','') as int)))"
def truth():
    c=sqlite3.connect(DB); t={}
    ist="datetime(EVT_TS,'+330 minutes')"; mon=f"{ist}>='2026-11-01' and {ist}<'2026-12-01'"
    base=f"""(select min(BRK_ID) id, {CAN.format(c='BUS_ID')} bus, RT_NO, EVT_TS, EVT_TYP, DUR_MIN from BRK_LG
        where coalesce(DEL_FLG,'N')<>'Y' group by bus, RT_NO, EVT_TS, EVT_TYP, DUR_MIN)"""
    ok="(EVT_TYP='TOW' or (EVT_TYP='STOP' and DUR_MIN>20))"
    t['Q01']=c.execute(f"select count(*) from {base} where RT_NO=12 and {ok} and {mon}").fetchone()[0]
    t['Q02']=c.execute(f"select count(*) from {base} where RT_NO=12 and EVT_TYP='TOW' and {mon}").fetchone()[0]
    t['Q03']=[r[0] for r in c.execute(f"select RT_NO,count(*) n from {base} where {ok} and {mon} group by RT_NO order by n desc, RT_NO limit 5")]
    t['Q04']=c.execute(f"select count(*) from {base} where {ok} and {mon}").fetchone()[0]
    tm="datetime(TRP_STRT_TS,'+330 minutes')>='2026-11-01' and datetime(TRP_STRT_TS,'+330 minutes')<'2026-12-01'"
    t['Q05']=c.execute(f"select count(*) from TRP_LG_2 where TRP_STS='C' and coalesce(DEL_FLG,'N')<>'Y' and {tm}").fetchone()[0]
    t['Q06']=c.execute(f"select count(*) from TRP_LG_2 where TRP_STS='X' and coalesce(DEL_FLG,'N')<>'Y' and {tm}").fetchone()[0]
    t['Q07']=c.execute(f"select count(distinct {CAN.format(c='s.BUS_ID')}) from SVC_HIST s join TBL_BUS_MST b on b.BUS_ID={CAN.format(c='s.BUS_ID')} where s.NEXT_DUE_DT<'2026-12-01' and coalesce(b.DEL_FLG,'N')<>'Y'").fetchone()[0]
    t['Q08']=c.execute(f"select d.DEPOT_NM from {base} x join TBL_BUS_MST b on b.BUS_ID=x.bus join TBL_DEPOT_MST d on d.DEPOT_CD=b.DEPOT_CD where {ok.replace('EVT_TYP','x.EVT_TYP').replace('DUR_MIN','x.DUR_MIN')} and datetime(x.EVT_TS,'+330 minutes')>='2026-11-01' and datetime(x.EVT_TS,'+330 minutes')<'2026-12-01' group by d.DEPOT_NM order by count(*) desc limit 1").fetchone()[0]
    return t
def value(a):
    m=re.findall(r'VALUE:\s*(.+)', a or '')
    return m[-1].strip() if m else ''
def nums(s): return [int(x.replace(',','')) for x in re.findall(r'\d[\d,]*',s)]
def grade(qid, answer, T):
    a=answer or ""; v=value(a)
    if qid in ('Q01','Q02','Q04','Q05','Q06','Q07'): return nums(v)==[T[qid]]
    if qid=='Q03': return nums(v)==T['Q03']
    if qid=='Q08': return T['Q08'].lower() in v.lower()
    if qid=='Q09': return ('20 min' in a) and ('v3' in a.lower() or '2025-08-14' in a)
    if qid=='Q10': return ('written' in a.lower() and 'approval' in a.lower())
    return False
if __name__=='__main__': print(json.dumps(truth()))
