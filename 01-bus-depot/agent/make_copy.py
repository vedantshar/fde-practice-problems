# The "nightly copy" Dinesh agreed to, plus the named views the agent may read. Run once per night.
import sqlite3, os, shutil
HERE=os.path.dirname(os.path.abspath(__file__)); SRC=os.path.join(HERE,'..','opsdb.sqlite'); DST=os.path.join(HERE,'..','nightly_copy.sqlite')
if os.path.exists(DST): os.remove(DST)
shutil.copy(SRC,DST); c=sqlite3.connect(DST)
CAN="('B-'||printf('%04d', cast(replace(replace(lower(trim({c})),'b',''),'-','') as int)))"
c.executescript(f"""
CREATE VIEW V_BUS AS SELECT BUS_ID bus_id, REG_NO reg_no, DEPOT_CD depot_cd, MDL_CD model, FUEL_TY fuel_type, PURCH_DT purchase_date FROM TBL_BUS_MST WHERE coalesce(DEL_FLG,'N')<>'Y';
CREATE VIEW V_DEPOT AS SELECT DEPOT_CD depot_cd, DEPOT_NM depot_name FROM TBL_DEPOT_MST;
CREATE VIEW V_ROUTE AS SELECT RT_NO route_no, RT_NM route_name, DEPOT_CD depot_cd, KM route_km FROM TBL_RT_MST WHERE coalesce(DEL_FLG,'N')<>'Y';
CREATE VIEW V_TRIPS AS SELECT TRP_ID trip_id, {CAN.format(c='BUS_ID')} bus_id, RT_NO route_no, datetime(TRP_STRT_TS,'+330 minutes') start_ist, datetime(TRP_END_TS,'+330 minutes') end_ist, CASE TRP_STS WHEN 'C' THEN 'completed' WHEN 'X' THEN 'cancelled' WHEN 'D' THEN 'diverted' END status, PAX_CNT passengers FROM TRP_LG_2 WHERE coalesce(DEL_FLG,'N')<>'Y';
CREATE VIEW V_BREAKDOWNS AS SELECT min(x.BRK_ID) event_id, {CAN.format(c='x.BUS_ID')} bus_id, m.DEPOT_CD depot_cd, x.RT_NO route_no, datetime(x.EVT_TS,'+330 minutes') event_ist, x.EVT_TYP event_type, x.DUR_MIN duration_min, CASE WHEN x.EVT_TYP='TOW' OR (x.EVT_TYP='STOP' AND x.DUR_MIN>20) THEN 1 ELSE 0 END is_breakdown FROM BRK_LG x LEFT JOIN TBL_BUS_MST m ON m.BUS_ID={CAN.format(c='x.BUS_ID')} WHERE coalesce(x.DEL_FLG,'N')<>'Y' GROUP BY 2,3,4,5,6,7;
CREATE VIEW V_SERVICE AS SELECT {CAN.format(c='s.BUS_ID')} bus_id, s.SVC_DT last_service_date, s.SVC_TYP service_type, s.NEXT_DUE_DT next_due_date FROM SVC_HIST s JOIN TBL_BUS_MST m ON m.BUS_ID={CAN.format(c='s.BUS_ID')} WHERE coalesce(m.DEL_FLG,'N')<>'Y';
""")
c.commit(); print("nightly copy ready:", DST)
