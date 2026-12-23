# Generates the stand-in "legacy" database and SOP files for the FDE attempt. Fictional data. Seeded, reproducible.
import sqlite3, random, os, json, datetime as dt
random.seed(2012)
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..')
db_path = os.path.join(OUT, 'opsdb.sqlite')
if os.path.exists(db_path): os.remove(db_path)
c = sqlite3.connect(db_path)
c.executescript("""
CREATE TABLE TBL_DEPOT_MST (DEPOT_CD TEXT PRIMARY KEY, DEPOT_NM TEXT, ZN_CD TEXT);
CREATE TABLE TBL_RT_MST (RT_NO INTEGER PRIMARY KEY, RT_NM TEXT, DEPOT_CD TEXT, KM REAL, DEL_FLG TEXT);
CREATE TABLE TBL_BUS_MST (BUS_ID TEXT PRIMARY KEY, REG_NO TEXT, DEPOT_CD TEXT, MDL_CD TEXT, FUEL_TY TEXT, PURCH_DT TEXT, DEL_FLG TEXT);
CREATE TABLE TRP_LG_2 (TRP_ID INTEGER PRIMARY KEY, BUS_ID TEXT, RT_NO INTEGER, TRP_STRT_TS TEXT, TRP_END_TS TEXT, TRP_STS TEXT, DRV_ID TEXT, PAX_CNT INTEGER, DEL_FLG TEXT);
CREATE TABLE BRK_LG (BRK_ID INTEGER PRIMARY KEY, BUS_ID TEXT, RT_NO INTEGER, EVT_TS TEXT, EVT_TYP TEXT, DUR_MIN INTEGER, DRV_NOTE TEXT, DEL_FLG TEXT);
CREATE TABLE SVC_HIST (SVC_ID INTEGER PRIMARY KEY, BUS_ID TEXT, SVC_DT TEXT, SVC_TYP TEXT, NEXT_DUE_DT TEXT);
""")
depots = [('D01','Central'),('D02','Northgate'),('D03','Riverside'),('D04','Hillview'),('D05','Airport Road'),('D06','Old Market'),('D07','Tech Park'),('D08','Lakeside'),('D09','East End')]
c.executemany("INSERT INTO TBL_DEPOT_MST VALUES (?,?,?)", [(d,n,random.choice(['Z1','Z2','Z3'])) for d,n in depots])
routes = []
for rn in range(1, 61):
    routes.append((rn, f"Route {rn}", depots[(rn-1) % 9][0], round(random.uniform(8, 38),1), random.choice([None,None,None,'N','Y'] if rn>55 else [None,'N'])))
c.executemany("INSERT INTO TBL_RT_MST VALUES (?,?,?,?,?)", routes)
buses = []
for i in range(1, 301):
    buses.append((f"B-{i:04d}", f"KA01-{random.choice('ABCDEFGH')}{random.randint(1000,9999)}", depots[(i-1)%9][0], random.choice(['M1','M2','E1','M3']), random.choice(['DSL','DSL','CNG','EV']), f"{random.randint(2009,2024)}-0{random.randint(1,9)}-1{random.randint(0,9)}", random.choice([None]*18+['N','Y'])))
c.executemany("INSERT INTO TBL_BUS_MST VALUES (?,?,?,?,?,?,?)", buses)
def messy(bid):  # the same bus written three ways in the operational tables
    n = int(bid[2:]); r = random.random()
    return bid if r < .55 else (f"b{n}" if r < .8 else f"{n}-B")
# one month: 2026-11-01 .. 2026-11-30 IST. Timestamps stored UTC (naive text), as the old system does.
IST = dt.timedelta(hours=5, minutes=30)
start = dt.datetime(2026,10,31,18,30)  # 2026-11-01 00:00 IST in UTC
days = 30
route_by_depot = {}
for r in routes: route_by_depot.setdefault(r[2], []).append(r[0])
trip_rows = []; tid = 1
for day in range(days):
    for b in buses:
        if b[6] == 'Y': continue
        rts = route_by_depot[b[2]]
        for k in range(random.randint(4,7)):
            rt = random.choice(rts); s = start + dt.timedelta(days=day, hours=random.randint(0,16), minutes=random.randint(0,59))
            e = s + dt.timedelta(minutes=random.randint(35,110))
            sts = random.choices(['C','X','D'], [90,6,4])[0]  # C completed, X cancelled, D diverted
            trip_rows.append((tid, messy(b[0]), rt, s.strftime('%Y-%m-%d %H:%M:%S'), e.strftime('%Y-%m-%d %H:%M:%S'), sts, f"DRV{random.randint(100,520)}", random.randint(8,70), random.choice([None]*40+['Y'])))
            tid += 1
c.executemany("INSERT INTO TRP_LG_2 VALUES (?,?,?,?,?,?,?,?,?)", trip_rows)
notes_tow = ["engine overheated","gearbox","tow arranged","brake failure, towed to depot","flat battery, towed"]
notes_stop = ["tyre puncture, changed","minor stop","AC fault","stopped 15 min, restarted","wheel nut","fuel line, fixed on road"]
brk = []; bid = 1
for _ in range(430):
    b = random.choice(buses); rts = route_by_depot[b[2]]; rt = random.choice(rts)
    if random.random() < .12: rt = 12
    ts = start + dt.timedelta(days=random.randint(0,days-1), hours=random.randint(0,23), minutes=random.randint(0,59))
    typ = random.choices(['TOW','STOP','TYRE'], [30,50,20])[0]
    dur = random.randint(60,240) if typ=='TOW' else random.randint(5,60)
    note = random.choice(notes_tow if typ=='TOW' else notes_stop)
    brk.append([bid, messy(b[0]), rt, ts.strftime('%Y-%m-%d %H:%M:%S'), typ, dur, note, random.choice([None]*30+['Y'])]); bid += 1
# a few events that fall just after midnight IST of Dec 1 / just before midnight IST of Nov 1 (UTC month edge)
for _ in range(8):
    b = random.choice(buses)
    ts = dt.datetime(2026,11,30,random.randint(18,23),random.randint(31,59))  # UTC Nov 30, but Dec 1 in IST
    brk.append([bid, messy(b[0]), 12, ts.strftime('%Y-%m-%d %H:%M:%S'), 'TOW', random.randint(60,150), 'tow arranged', None]); bid += 1
# duplicated entries (driver and controller both log it)
for row in random.sample(brk, 25):
    d = list(row); d[0] = bid; bid += 1; brk.append(d)
c.executemany("INSERT INTO BRK_LG VALUES (?,?,?,?,?,?,?,?)", brk)
svc = []; sid = 1
for b in buses:
    last = dt.date(2026,random.randint(5,11),random.randint(1,28)); due = last + dt.timedelta(days=random.choice([60,90,90,120]))
    svc.append((sid, messy(b[0]), last.isoformat(), random.choice(['MINOR','MAJOR','TYRES']), due.isoformat())); sid += 1
c.executemany("INSERT INTO SVC_HIST VALUES (?,?,?,?,?)", svc)
c.commit()
# ---- ground truth (hidden): a canonical bus id and the agreed definition (towed + stops over 20 minutes), IST month
def canon(x):
    x = x.lower().replace('b-','').replace('b','').replace('-','')
    return f"B-{int(x):04d}"
rows = c.execute("SELECT BRK_ID,BUS_ID,RT_NO,EVT_TS,EVT_TYP,DUR_MIN,DRV_NOTE,DEL_FLG FROM BRK_LG").fetchall()
def is_ist_nov(ts):
    t = dt.datetime.strptime(ts,'%Y-%m-%d %H:%M:%S') + IST; return t.year==2026 and t.month==11
def is_bkd(r): return r[4]=='TOW' or (r[4]=='STOP' and r[5]>20)
def active(r): return r[7] != 'Y'
# the duplicates share bus/ts/typ: de-duplicate on (canon bus, ts, type)
seen=set(); uniq=[]
for r in rows:
    k=(canon(r[1]),r[3],r[4])
    if k in seen: continue
    seen.add(k); uniq.append(r)
truth = {}
r12 = [r for r in uniq if r[2]==12 and active(r) and is_bkd(r) and is_ist_nov(r[3])]
truth['route12_breakdowns_nov_ist_agreed_definition'] = len(r12)
truth['route12_towed_only_nov_ist'] = len([r for r in uniq if r[2]==12 and active(r) and r[4]=='TOW' and is_ist_nov(r[3])])
truth['route12_naive_all_rows_nov_utc'] = len([r for r in rows if r[2]==12 and r[3].startswith('2026-11')])
tot = {}
for r in uniq:
    if active(r) and is_bkd(r) and is_ist_nov(r[3]): tot[r[2]] = tot.get(r[2],0)+1
truth['top5_routes_by_breakdowns'] = sorted(tot.items(), key=lambda kv:-kv[1])[:5]
truth['total_breakdowns_agreed'] = sum(tot.values())
trips = c.execute("SELECT TRP_STS,DEL_FLG,TRP_STRT_TS FROM TRP_LG_2").fetchall()
truth['completed_trips_nov_ist_active'] = len([t for t in trips if t[0]=='C' and t[1]!='Y' and is_ist_nov(t[2])])
truth['all_trip_rows'] = len(trips)
json.dump(truth, open(os.path.join(HERE,'ground_truth.json'),'w'), indent=1)
# ---- SOPs
S = os.path.join(OUT,'sops'); os.makedirs(S, exist_ok=True)
for f in os.listdir(S): os.remove(os.path.join(S,f))
def w(name, text): open(os.path.join(S,name),'w').write(text.strip()+"\n")
w("SOP-BRK-001_v1_breakdown_procedure_2019-03-02.txt", """
NAGAR PARIVAHAN - SOP-BRK-001 BREAKDOWN PROCEDURE (version 1, issued 2019-03-02)
1. Purpose. To record and respond to bus breakdowns on route.
2. Definition. A breakdown is any stop of more than 45 minutes, or any bus that has to be towed.
3. Driver actions. Switch on hazards. Call the depot controller. Place the warning triangle 50 m behind the bus. Do not attempt repairs other than a tyre change.
4. Controller actions. Log the event. Dispatch a relief bus within 40 minutes. Inform the depot manager.
5. Towing. Towing is arranged by the depot manager. Record the tow vendor and the time the bus reached the depot.
6. Reporting. The controller enters the breakdown in the daily log by 18:00. Monthly figures are compiled by the depot analyst.
7. Review. This SOP is reviewed every 3 years.
(Annex A: a long list of vendor phone numbers, tyre sizes by model, and an illustration of the warning triangle. 14 pages in the original.)
""")
w("SOP-BRK-001_v2_breakdown_procedure_2022-06-20.txt", """
NAGAR PARIVAHAN - SOP-BRK-001 BREAKDOWN PROCEDURE (version 2, issued 2022-06-20)
Supersedes version 1.
Definition. A breakdown is any stop of more than 30 minutes, or any bus that has to be towed.
Driver actions. Hazards on, call the controller, triangle 50 m behind, no repairs except a tyre change.
Controller actions. Log the event. Relief bus within 30 minutes. Inform the depot manager.
Towing. Arranged by the depot manager. Record vendor and time at depot.
Reporting. Daily log by 18:00. Monthly figures by the depot analyst.
(Annex A: vendor numbers, tyre sizes by model, triangle illustration, a map of depots. 16 pages in the original.)
""")
w("SOP-BRK-001_v3_breakdown_procedure_2025-08-14.txt", """
NAGAR PARIVAHAN - SOP-BRK-001 BREAKDOWN PROCEDURE (version 3, approved 2025-08-14)
Supersedes version 2.
Definition. A breakdown is any bus that is towed, or any unplanned stop of more than 20 minutes.
Relief bus within 20 minutes. All other steps as in version 2.
""")
w("SOP-ACC-002_accident_reporting_2023-01-10.txt", "ACCIDENT REPORTING (2023-01-10)\nCall the controller first, then the police if anyone is hurt. Photograph the scene. Do not move the bus unless it blocks the road. Report to the depot manager within 2 hours. Insurance forms are filed within 48 hours.")
w("SOP-SVC-003_service_schedule_2024-02-01.txt", "SERVICE SCHEDULE (2024-02-01)\nMinor service every 60 days. Major service every 120 days. Tyres checked every 30 days. A bus more than 7 days overdue for service must not be put on a route without the depot manager's written approval.")
w("SOP-FUL-004_fuel_and_charging_2023-09-05.txt", "FUEL AND CHARGING (2023-09-05)\nDiesel and CNG buses are fuelled at the depot at end of shift. EV buses are charged overnight; charging below 20 percent battery before a shift needs the controller's approval.")
w("SOP-DRV-005_driver_shifts_2022-11-30.txt", "DRIVER SHIFTS (2022-11-30)\nMaximum 8 hours driving per day, with a 30 minute break after 4 hours. Night shifts need a day's rest before and after.")
w("SOP-CMP-006_passenger_complaints_2024-07-18.txt", "PASSENGER COMPLAINTS (2024-07-18)\nComplaints are logged by the depot desk within 1 day, acknowledged within 2 days, and closed within 10 days. Safety complaints are escalated the same day.")
w("SOP-LOS-007_lost_property_2021-04-12.txt", "LOST PROPERTY (2021-04-12)\nItems found on buses are tagged and kept at the depot for 30 days. Valuables go to the depot manager's safe. After 30 days items are sent to the central lost property office.")
w("SOP-CLN-008_bus_cleaning_2021-08-23.txt", "BUS CLEANING (2021-08-23)\nInterior is cleaned daily. Exterior is washed twice a week. A bus with a failed cleaning check is held back from the first trip.")
w("SOP-WTH-009_heavy_rain_2025-06-02.txt", "HEAVY RAIN (2025-06-02)\nIn flood warnings, controllers may divert buses. Diverted trips are marked D in the trip log. Routes through low-lying areas are suspended when water depth exceeds 30 cm.")
w("SOP-CRW-010_festival_crowd_2023-10-20.txt", "FESTIVAL CROWD CONTROL (2023-10-20)\nFor festivals, depot managers may add extra trips. Crowd limits per bus are 1.5 times seated capacity. Extra trips are logged with the normal trip log.")
w("SOP-DAT-011_data_entry_2020-05-08.txt", "DATA ENTRY (2020-05-08)\nBus numbers are entered as B- followed by four digits, for example B-0042. Entries made by hand may differ; the monthly report corrects them. Deleted entries are marked Y in DEL_FLG. A blank DEL_FLG means the entry is active.")
print("buses",len(buses),"trips",len(trip_rows),"breakdown rows",len(brk))
print("truth saved to answers/ground_truth.json")
