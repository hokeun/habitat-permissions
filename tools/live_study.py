"""Run the pinned Auth, real SST client/server, paired schedules and latency benchmark."""
import gzip
import json
import os
from pathlib import Path
import platform
import secrets
import shutil
import socket
import subprocess as sp
import sys
import tempfile
import time
from datetime import datetime, timezone
import zipfile

from eda_records import save, sha
from workload import ROOT, MISSIONS, materialize

PIN = "3c3c7f71b42cc21138427ff92c8132f891a31273"
DEPS = ROOT.parent / ".space-deps"
SOURCE = DEPS / ("iotauth-" + PIN)
EVIDENCE = ROOT / "evidence"


def graph_from_example(src):
    template = json.loads((src / "examples/configs/privilege.graph").read_text())
    names = {"net1.node0", "net1.node1", "net1.resourceA"}
    template["assignments"] = dict.fromkeys(sorted(names), 101)
    entities = [e for e in template["entityList"] if e["name"] in names]
    for e in entities:
        e["backupToAuthIds"] = []
        e["usePermanentDistKey"] = True
        if e["name"] == "net1.resourceA":
            e.update(host="127.0.0.1",port=23110)
    template["entityList"] = entities
    template["authList"][0].update(entityHost="127.0.0.1",authHost="127.0.0.1",tcpPort=23190,
        authPort=23191,udpPort=23192,callbackPort=23193,contextualCallbackEnabled=False)
    template["privilegeList"] = [dict(privilegeType=action, privilegedGroup="Node0", subjectGroup="Node1",
                                       objectGroup="ResourceA",validity="1*day")
                                 for action in ("DelegationGrant","DelegationRevoke")]
    template["commPolicies"] = [dict(RequestingGroup="Node0",TargetType="Group",Target="ResourceA",
        MaxNumSessionKeyOwners=2,SessionCryptoSpec="AES-128-CBC:SHA256",AbsoluteValidity="1*day",
        RelativeValidity="1*day",Expiration="Infinity",IsDelegated=0,Context=None)]
    return template


def version(*cmd):
    return sp.check_output(cmd, stderr=sp.STDOUT, text=True).strip().splitlines()[0]


def code_hashes():
    files = ["examples/extension.json", "examples/study.json", "data/design-lock.json", "tools/live_study.py", "tools/workload.py",
             "tools/eda_records.py", "tools/pilot_replay.py", "tools/prepare_traces.py",
             "tools/reference_model.py", "tools/plot_tradeoff.py", "tools/sst_smoke.sh", "tools/local-env.sh"]
    return {str(p.relative_to(ROOT)):sha(p) for p in sorted([*(ROOT/"service").glob("*.js"),
                                                              *(ROOT/f for f in files)])}


def setup(src, work, password, log):
    with sp.Popen(["git","-C",str(src),"archive",PIN,"examples","entity/node","auth"],stdout=sp.PIPE) as archive:
        sp.run(["tar","xf","-","-C",str(work)],stdin=archive.stdout,check=True)
        if archive.wait() != 0: raise RuntimeError("Could not extract the pinned source")
    for loc in ["examples/node_modules","entity/node/node_modules"]:
        (work/loc).symlink_to(src/loc,target_is_directory=True)
    # The upstream listener omits a bind address. Limit the disposable test listener to loopback.
    listener = work/"entity/node/accessors/node_modules/iotSecureServer.js"
    old = "entityServer.listen(options.serverPort, eventHandlers.onServerListening);"
    code = listener.read_text()
    if code.count(old) != 1: raise RuntimeError("Unexpected listener source")
    listener.write_text(code.replace(old, "entityServer.listen(options.serverPort, '127.0.0.1', eventHandlers.onServerListening);"))
    graph = graph_from_example(src)
    config = work/"study.graph"
    save(config,graph)
    for script in ["credentialGenerator.js","entityConfigGenerator.js","authConfigGenerator.js"]:
        cmd = ["node",script,str(config)]
        if script.startswith("credential"): cmd.append(password)
        sp.run(cmd,cwd=work/"examples",stdout=log,stderr=log,check=True)
    generator = src/"auth/example-auth-db-generator/target/init-example-auth-db-jar-with-dependencies.jar"
    sp.run(["java","-jar",str(generator),"-i","101","-d","1"],cwd=work/"auth",stdout=log,stderr=log,check=True)
    props=work/"auth/properties/exampleAuth101.properties"
    props.write_text(props.read_text().replace("host_name=0.0.0.0","host_name=127.0.0.1"))
    return graph


def wait_auth(proc, path):
    until = time.monotonic()+25
    while time.monotonic() < until:
        if proc.poll() is not None: raise RuntimeError("Auth exited during startup")
        if "Enter command" in path.read_text(errors="replace"):
            return
        time.sleep(.1)
    raise TimeoutError("Auth did not become ready")


def main():
    os.umask(0o077)
    if version("git","-C",str(SOURCE),"rev-parse","HEAD") != PIN: raise SystemExit("Run the pinned smoke test first")
    for mission in MISSIONS: materialize(mission)
    for port in [23110,23190,23191,23192,23193]:
        with socket.socket() as sock: sock.bind(("127.0.0.1",port))
    DEPS.mkdir(exist_ok=True)
    EVIDENCE.mkdir(exist_ok=True)
    run_id = datetime.now(timezone.utc).strftime("sst-%Y%m%dT%H%M%S%fZ")
    jar = SOURCE/"auth/auth-server/target/auth-server-jar-with-dependencies.jar"
    with tempfile.TemporaryDirectory(prefix="habitat-",dir=DEPS) as d:
        work=Path(d)
        raw=work/"capture"
        raw.mkdir()
        password=secrets.token_hex(12)
        log_path=work/"private.log"
        with log_path.open("w") as log:
            try:
                graph=setup(SOURCE,work,password,log)
                save(raw/"topology.json",graph)
                auth=sp.Popen(["java","-jar",str(jar),"-p","../properties/exampleAuth101.properties","--password="+password],
                              cwd=work/"auth/auth-server",stdin=sp.PIPE,stdout=log,stderr=log)
                try:
                    wait_auth(auth,log_path)
                    env={**os.environ,"SST_ROOT":str(work)}
                    sp.run(["node",str(ROOT/"service/driver.js"),str(raw)],cwd=work/"entity/node/example_entities",
                        env=env, stdout=log,stderr=log,check=True,timeout=330)
                finally:
                    auth.terminate()
                    try: auth.wait(timeout=6)
                    except sp.TimeoutExpired: auth.kill(); auth.wait()
                    auth.stdin.close()
            except Exception:
                diagnostic=DEPS/(run_id+".private.log")
                shutil.copyfile(log_path,diagnostic)
                print("Private diagnostic retained at", diagnostic,file=sys.stderr)
                raise
        with (raw/"decisions.jsonl").open("rb") as source, (raw/"decisions.jsonl.gz").open("wb") as dest:
            with gzip.GzipFile(filename="", fileobj=dest, mode="wb",mtime=0) as compressed:
                shutil.copyfileobj(source,compressed)
        (raw/"decisions.jsonl").unlink()
        with zipfile.ZipFile(jar) as z:
            artifacts={name:z.read(name).decode(errors="replace").splitlines() for name in sorted(z.namelist())
                       if name.startswith("META-INF/maven/") and name.endswith("/pom.properties")}
        cpu=next((r.split(':',1)[1].strip() for r in Path('/proc/cpuinfo').read_text().splitlines()
                  if r.startswith('model name')),platform.machine())
        save(raw/"environment.json", dict(cpu=cpu, platform=platform.platform(), python=platform.python_version(),
            node=version("node","--version"),npm=version("npm","--version"),java=version("java","-version"),
            maven=version("mvn","--version"),openssl=version("openssl","version"),auth_jar_sha256=sha(jar),
            resolved_jar_components={k:[x for x in v if not x.startswith("#")] for k,v in artifacts.items()},
            npm_lock_sha256=sha(SOURCE/"entity/node/package-lock.json"),
            clock="process.hrtime.bigint(); nanoseconds",listener="Loopback bind in disposable Node listener and Auth properties"))
        save(raw/"run.json",dict(run_id=run_id,upstream=PIN,design_sha256=sha(ROOT/"data/design-lock.json"),
             code=code_hashes(),files={p.name:sha(p) for p in sorted(raw.iterdir())}))
        raw.rename(EVIDENCE/run_id)
    print("Verified live capture:",run_id)


if __name__ == "__main__":
    main()
