"""One isolated Learning HTTP smoke. Never reuse a populated database or a running service.

Usage: python -B tools/verify_history_http.py --suffix b1_review_<12 lowercase hex> --jar <current Learning JAR>
Requires local MySQL (127.0.0.1:3306), Java 17, and the same dedicated client/credentials as init_databases.py.
Creates two synthetic accounts and two diagnosis facts, leaves them intact, and stops only its own child.
"""
import argparse
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
import zipfile

from init_databases import mysql, schema_names


def need(ok, message):
    if not ok:
        raise RuntimeError(message)


def local_credential(name):
    if os.environ.get(name) or os.name != "nt":
        return os.environ.get(name)
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
            return winreg.QueryValueEx(key, name)[0]
    except FileNotFoundError:
        return None


def run(suffix, jar):
    need(re.fullmatch(r"b1_review_[a-f0-9]{12}", suffix), "Use a new, dedicated B1 review schema set")
    jar = jar.resolve(strict=True)
    with zipfile.ZipFile(jar) as z:
        need("BOOT-INF/classes/com/rentwise/training/history/HistoryController.class" in z.namelist(),
             "Supply a current executable Learning JAR with the history API")
    schema = schema_names(suffix)["training"]
    os.environ["MYSQL_HOST"] = "127.0.0.1"
    os.environ["MYSQL_TCP_PORT"] = "3306"
    os.environ["MYSQL_USER"] = os.getenv("MYSQL_USER") or local_credential("DB_USERNAME") or "root"
    os.environ["MYSQL_PWD"] = os.getenv("MYSQL_PWD") or local_credential("DB_PASSWORD") or ""
    if os.name=="nt" and not os.getenv("MYSQL_BIN") and not shutil.which("mysql"):
        os.environ["MYSQL_BIN"] = str(Path(os.environ["ProgramFiles"])/"MySQL/MySQL Server 8.0/bin/mysql.exe")
    need(os.environ["MYSQL_PWD"],"No local MySQL inspection credential available")
    # The opt-in B1 installation has known seed IDs and contains NO accounts or learning facts.
    def fresh():
        result=mysql("SELECT DATABASE(),(SELECT COUNT(*) FROM users),(SELECT COUNT(*) FROM diagnosis_session),"
              "(SELECT COUNT(*) FROM answer_record),(SELECT COUNT(*) FROM profile_sync_outbox),"
              "(SELECT COUNT(*) FROM training_case WHERE active AND diagnosis_eligible),"
              "(SELECT COUNT(*) FROM training_case WHERE id BETWEEN 1001 AND 1030 AND NOT active AND NOT diagnosis_eligible)",schema)
        need(result==schema+"\t0\t0\t0\t0\t10\t30","Refusing nonempty or unrecognized database")
    fresh()
    env={k:v for k,v in os.environ.items() if k.upper() in {
         "SYSTEMROOT","WINDIR","TEMP","TMP","TMPDIR","PATH","USERPROFILE","HOME","LANG","LOCALAPPDATA","JAVA_HOME"}}
    env.update(DB_URL=f"jdbc:mysql://127.0.0.1:3306/{schema}?serverTimezone=Asia/Shanghai&useSSL=false&allowPublicKeyRetrieval=true",
               DB_PASSWORD=os.environ["MYSQL_PWD"], DB_USERNAME=os.environ["MYSQL_USER"], JWT_SECRET=secrets.token_hex(32),
               INTERNAL_API_KEY=secrets.token_hex(32),SPRING_JPA_HIBERNATE_DDL_AUTO="validate",PROFILE_SYNC_WORKER_ENABLED="false",
               PROFILE_REMOTE_ENABLED="false",NACOS_ENABLED="false",PROFILE_SERVICE_URL="http://127.0.0.1:1",SENTINEL_ENABLED="false")
    client=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with tempfile.TemporaryDirectory(prefix="rw-b6-history-") as work:
        log=Path(work)/"learning.log"
        with log.open("wb") as sink:
            proc=subprocess.Popen(["java","-jar",str(jar),"--server.address=127.0.0.1","--server.port=0"],cwd=work,
                                  env=env,stdout=sink,stderr=subprocess.STDOUT)
        try:
            deadline=time.monotonic()+100
            while True:
                text=log.read_text(encoding="utf-8",errors="replace")
                if proc.poll() is not None:
                    if "Unable to establish loopback connection" in text or "Invalid argument: connect" in text:
                        raise RuntimeError("JVM loopback unavailable; no business probes started")
                    raise RuntimeError("Learning exited during startup; no business probes started")
                port=re.search(r"Tomcat started on port (\d+)",text)
                if port and re.search(r"Started \w+ in [\d.]+ seconds",text):
                    break
                need(time.monotonic()<deadline,"Learning startup confirmation timed out; no business probes started")
                time.sleep(.5)
            base=f"http://127.0.0.1:{port[1]}/api"
            def request(path, bearer=None, payload=None, expected=200):
                need(proc.poll() is None,"Owned Learning process exited")
                headers={"Content-Type":"application/json"}
                if bearer:
                    headers["Authorization"]="Bearer "+bearer
                req=urllib.request.Request(base+path,data=None if payload is None else json.dumps(payload).encode(),headers=headers)
                try:
                    with client.open(req,timeout=8) as response:
                        code=response.status
                        data=json.load(response)
                except urllib.error.HTTPError as error:
                    code=error.code
                    error.close()
                    data={}
                need(code==expected,f"{path.split('?')[0]} expected {expected}, received {code}")
                return data.get("data")

            path="/learning/history"
            request(path,expected=401)
            fresh()
            def register():
                user={"username":"b6_"+secrets.token_hex(8),"password":secrets.token_urlsafe(20)}
                request("/auth/register",payload=user)
                return request("/auth/login",payload=user)["accessToken"]
            a,b=register(),register()
            need(request(path,b)["total"]==0,"Empty history expected")
            session=request("/diagnosis/start",a,{})
            cases=session["cases"]
            need([c["caseId"] for c in cases[:2]]==[1,2],"Expected original diagnostic cases")
            # Case 1 expects clarification, case 2 does not. Select false for both.
            answers=[request(f"/diagnosis/{session['sessionId']}/answers",a,{"caseId":c["caseId"],"selectedClarify":False}) for c in cases[:2]]
            need([x["correct"] for x in answers]==[False,True],"Unexpected diagnostic facts")
            first,second=[x["answerId"] for x in answers]
            for index,expected in enumerate([second,first]):
                result=request(path+f"?size=1&page={index}",a)
                need(result["total"]==2 and [x["id"] for x in result["items"]]==[expected],"Incorrect paging")
            incorrect=request(path+"?source=DIAGNOSIS&topic=DEPOSIT_RETURN&correct=false",a)
            need([x["id"] for x in incorrect["items"]]==[first],"Incorrect review set")
            detail=request(path+f"/{first}",a)
            need(detail["selectedClarify"] is False and detail["record"]["correct"] is False and
                 bool(detail["currentCase"]["explanation"]),"Incorrect detail or current explanation")
            need(request(path+"/stats",a)=={"total":2,"correct":1,"incorrect":1},"Incorrect statistics")
            request(path+f"/{first}",b,expected=404)
            request(path+"?userId=1",b,expected=400)
            request(path+"?size=51",a,expected=400)
            need(request(path+"/stats",b)["total"]==0,"Second user must see zero facts")
            need(mysql("SELECT COUNT(*),SUM(correct),SUM(source='DIAGNOSIS') FROM answer_record",schema)=="2\t1\t2",
                 "Read-only database fact count mismatch")
            print("PASS real local MySQL + HTTP/JWT: 2 accounts, 2 diagnosis facts, 1 wrong; "
                  "pages, filter, detail, aggregates, empty state, 400/401/404, unchanged fact counts")
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(15)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(10)
            print("Owned Learning process exited. External services were not signalled.")


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--suffix",required=True)
    p.add_argument("--jar",required=True,type=Path)
    a=p.parse_args()
    try:
        run(a.suffix,a.jar)
    except (ValueError,RuntimeError,OSError) as error:
        p.exit(1, str(error)+"\n")
