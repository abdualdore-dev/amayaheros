# Builds database.rules.json: who may read/write what, from the amaya_roles index.
# Role entries: amaya_roles/<username or u_<uid>> = {r:'owner'|'mgr'|'staff', id:<record id>, d:',dept,dept,'}
import json,sys
EMAIL="auth.token.email"
OK="(auth!=null&&%s.endsWith('@amaya.local'))"%EMAIL
EK="%s.replace('@amaya.local','')"%EMAIL
RK="root.child('amaya_roles').child(%s)"%EK
RU="root.child('amaya_roles').child('u_'+auth.uid)"
# the general manager's sign-in, trusted even before the roles index exists
OWNER_EMAIL="hasanali@amaya.local"
def role(x): return "(%s.child('r').val()==='%s'||%s.child('r').val()==='%s')"%(RK,x,RU,x)
OWNER="(%s&&(%s==='%s'||%s))"%(OK,EMAIL,OWNER_EMAIL,role('owner'))
MGR="(%s&&%s)"%(OK,role('mgr'))
ANY="(%s&&(%s.exists()||%s.exists()||%s==='%s'))"%(OK,RK,RU,EMAIL,OWNER_EMAIL)
def SELF(x): return "(%s&&(%s.child('id').val()===%s||%s.child('id').val()===%s))"%(OK,RK,x,RU,x)
def MGRIN(dept): return "(%s&&%s.child('d').val().contains(','+%s+','))"%(MGR,RK,dept)
def STAFFD(d): return "(%s&&(%s.child('d').val()===',%s,'||%s.child('d').val()===',%s,'))"%(OK,RK,d,RU,d)
RUN="root.child('amaya').child('runners')"
def ROLEIS(k,dexpr): return "(%s.child('id').val()===$rid&&%s.child('d').val()===','+%s+',')"%(k,k,dexpr)
SELFDEPT="(%s&&(%s||%s))"%(OK,ROLEIS(RK,"$dept"),ROLEIS(RU,"$dept"))
RDEPT="%s.child($rid).child('dept').val()"%RUN
HRM="(%s||%s)"%(OWNER,MGRIN(RDEPT))
PAYMGR="(%s&&%s!=='bar')"%(MGRIN(RDEPT),RDEPT)
SELFOUT="data.exists()&&!(data.child('out').val()>0)&&%s&&newData.child('rid').val()===data.child('rid').val()&&newData.child('at').val()===data.child('at').val()&&newData.child('late').val()===data.child('late').val()&&newData.child('rawLate').val()===data.child('rawLate').val()&&newData.child('pen').val()===data.child('pen').val()&&newData.child('sh').val()===data.child('sh').val()&&newData.child('selfOut').val()===1&&newData.child('out').val()>now-600000&&newData.child('out').val()<now+120000"%SELF("data.child('rid').val()")
STAFF_COLS="chat|notes|checks|tokens|quiz|mresp|dcomp|dsales|dpraise|hnotes|thand|tsess|orders|tday|tdist"
CASH_COLS="bills|shc|zrep"
SAFE="/^[A-Za-z0-9_:-]{1,90}$/"
def SAFEF(f): return "(!newData.hasChild('%s')||(newData.child('%s').isString()&&newData.child('%s').val().matches(%s)))"%(f,f,f,SAFE)
REC_OK="$id.matches(%s)&&%s&&%s&&%s"%(SAFE,SAFEF('id'),SAFEF('sess'),SAFEF('rid'))
DATE="/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/"
rules={"rules":{
 "amaya_roles":{
  ".read":OWNER,
  "$k":{
   ".read":"%s&&($k===%s||$k==='u_'+auth.uid)"%(OK,EK),
   # owner: anything. manager: only staff entries of its own sections, pointing at a person of its own sections
   ".write":"%s||(%s&&(!data.exists()||(data.child('r').val()==='staff'&&%s.child('d').val().contains(data.child('d').val())))&&(!newData.exists()||(newData.child('r').val()==='staff'&&%s.child('d').val().contains(newData.child('d').val())&&%s.child('d').val().contains(','+%s.child(newData.child('id').val()).child('dept').val()+','))))"%(OWNER,MGR,RK,RK,RK,RUN),
   ".validate":"newData.hasChildren(['r','id','d'])&&newData.child('r').val().matches(/^(owner|mgr|staff)$/)&&newData.child('id').isString()&&newData.child('d').val().matches(/^,([a-z]+,)+$/)&&(newData.child('r').val()!=='staff'||newData.child('d').val().matches(/^,[a-z]+,$/))&&($k.matches(/^[a-z0-9_]{3,24}$/)||$k.matches(/^u_[A-Za-z0-9]{6,64}$/))"}},
 "amaya_priv":{".read":OWNER,".write":OWNER},
 # pay: the general manager for everyone; a section manager for the people of his own sections (not the bar); the person reads his own
 "amaya_pay":{".read":OWNER,".write":OWNER,
  "$rid":{".read":"%s||%s"%(SELF("$rid"),PAYMGR),".write":PAYMGR,
   "sal":{".validate":"newData.isNumber()&&newData.val()>=0&&newData.val()<1000000000"},
   "sded":{"$id":{".validate":"$id.matches(/^sd[a-z0-9]{6,40}$/)&&newData.hasChildren(['id','rid','ym','amt'])&&newData.child('rid').val()===$rid&&newData.child('amt').isNumber()&&newData.child('ym').val().matches(/^[0-9]{4}-[0-9]{2}$/)"}}}},
 # leave: section managers read and decide; the person asks and may cancel a waiting request
 "amaya_lv":{".read":OWNER,".write":OWNER,
  "$dept":{".read":MGRIN("$dept"),
   "$rid":{".read":SELF("$rid"),".write":MGRIN("$dept"),
    "b":{".validate":"(!newData.hasChild('days')||(newData.child('days').isNumber()&&newData.child('days').val()>=0&&newData.child('days').val()<=60))&&(!newData.hasChild('from')||newData.child('from').val().matches(%s))"%DATE},
    "r":{"$id":{
     ".write":"%s&&((!data.exists()&&newData.child('st').val()==='pending'&&newData.child('by').val()==='self')||(data.child('st').val()==='pending'&&data.child('by').val()==='self'&&!newData.exists()))"%SELFDEPT,
     ".validate":"$id.matches(/^lv[a-z0-9]{6,40}$/)&&newData.hasChildren(['id','rid','type','from','to','st','by'])&&newData.child('id').val()===$id&&newData.child('rid').val()===$rid&&newData.child('type').val().matches(/^(annual|sick|unpaid|emergency)$/)&&newData.child('st').val().matches(/^(pending|approved|rejected)$/)&&newData.child('by').val().matches(/^(self|mgr)$/)&&newData.child('from').val().matches(%s)&&newData.child('to').val().matches(%s)&&newData.child('to').val()>=newData.child('from').val()&&(!newData.hasChild('note')||newData.child('note').val().length<=300)"%(DATE,DATE)}}}}},
 "amaya_photos":{".read":ANY,".write":OWNER,"$id":{".write":"%s||%s||%s"%(OWNER,MGR,SELF("$id")),".validate":"newData.isString()&&newData.val().length<900000&&newData.val().matches(/^data:image\\/(png|jpeg|jpg|webp|gif);base64,[A-Za-z0-9+\\/=]+$/)"}},
 "amaya_meta":{".read":ANY,".write":OWNER},
 "amaya_fit":{".read":ANY,".write":OWNER,"$k":{".write":"$k.matches(/^[a-z0-9]{24}$/)","$d":{".validate":"$d.matches(%s)&&newData.hasChild('s')&&newData.child('s').isNumber()&&newData.child('s').val()>=0&&newData.child('s').val()<300000"%DATE}}},
 "amaya":{
  ".read":ANY,".write":OWNER,
  "mgrs":{"$mid":{"$f":{".write":"%s&&$f.matches(/^(fitKey|fitGoal|notif|lang)$/)"%SELF("$mid")}}},
  "runners":{"$rid":{
    ".write":"%s&&(!data.exists()||%s.child('d').val().contains(','+data.child('dept').val()+','))&&(!newData.exists()||%s.child('d').val().contains(','+newData.child('dept').val()+','))"%(MGR,RK,RK),
    "$f":{".write":"%s&&$f.matches(/^(notif|hp|pv|char|fitKey|fitGoal|lang)$/)"%SELF("$rid"),
     ".validate":"($f!=='notif'||newData.isBoolean())&&(!$f.matches(/^(hp|pv|fitGoal)$/)||newData.isNumber())&&($f!=='fitKey'||newData.val().matches(/^[a-z0-9]{24}$/))&&($f!=='char'||newData.isNumber()||newData.val().matches(/^[A-Za-z0-9_-]{0,40}$/))&&($f!=='lang'||newData.val().matches(/^[a-z]{2}$/))"}}},
  "breaks":{"$rid":{".write":"%s||%s"%(MGR,SELF("$rid"))}},
  # one record at a time; staff may only add to the activity and stock logs, never remove from them
  "log":{"$id":{".write":"%s||(%s&&!data.exists())"%(MGR,ANY),".validate":REC_OK}},
  # attendance: managers write; a person may add his own check-in once, stamped now, and later close his own open
  # record with a check-out stamped now, without touching the check-in, lateness or penalty (the app checks he is inside the restaurant)
  "att":{"$id":{".write":"%s||(!data.exists()&&%s&&newData.child('self').val()===1&&newData.child('out').val()===0&&newData.child('at').val()>now-600000&&newData.child('at').val()<now+120000)||(%s)"%(MGR,SELF("newData.child('rid').val()"),SELFOUT),".validate":REC_OK}},
  "invl":{"$id":{".write":"%s||(%s&&!data.exists())"%(MGR,ANY),".validate":REC_OK}},
  # night tasks: managers write; a person may open his own list for the night (unanswered) and answer it once, stamped now
  "ntask":{"$id":{".write":"%s||(!data.exists()&&%s&&!newData.child('sent').exists()&&!newData.child('rev').exists())||(data.exists()&&%s&&!data.child('sent').exists()&&!data.child('rev').exists()&&newData.child('rid').val()===data.child('rid').val()&&newData.child('day').val()===data.child('day').val()&&!newData.child('rev').exists()&&newData.child('sent').val()>now-600000&&newData.child('sent').val()<now+120000)"%(MGR,SELF("newData.child('rid').val()"),SELF("data.child('rid').val()")),".validate":REC_OK}},
  "$col":{"$id":{".write":"%s||(%s&&$col.matches(/^(%s)$/))||(%s&&$col.matches(/^(%s)$/))"%(MGR,ANY,STAFF_COLS,STAFFD('cashier'),CASH_COLS),
    ".validate":"!$col.matches(/^(%s|%s)$/)||(%s)"%(STAFF_COLS,CASH_COLS,REC_OK)}}}
}}
out=json.dumps(rules,indent=2,ensure_ascii=False)
open('/home/claude/amayaheros/firebase/database.rules.json','w').write(out+'\n')
print('rules written',len(out))
