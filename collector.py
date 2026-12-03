#!/usr/bin/env python3
"""Host-only read-only telemetry; never accepts remote/user input."""
import json, os, subprocess, time, shutil, socket, re, tempfile
from pathlib import Path
DIR=Path('/var/lib/ai-mission-observe'); PROJECT='ai-mission-control'
SERVICES={'api','cloud','research','data','devops','ollama','prometheus','grafana','qdrant'}
def docker(*args):
    return subprocess.run(['/usr/bin/docker',*args],check=True,capture_output=True,text=True,timeout=8).stdout

def ticks():
    a=[int(x) for x in Path('/proc/stat').read_text().splitlines()[0].split()[1:9]]; return sum(a),a[3]+a[4]

def main():
    d={'timestamp':time.time(),'hostname':socket.gethostname(),'containers':[],'logs':[]}
    a,b=ticks(); time.sleep(.25); c,e=ticks(); d['cpu_percent']=round(100*(1-(e-b)/max(1,c-a)),1)
    mem={line.split(':')[0]:int(line.split()[1]) for line in Path('/proc/meminfo').read_text().splitlines() if len(line.split())>=2}; d['ram_percent']=round(100*(1-mem['MemAvailable']/mem['MemTotal']),1); d['ram_total_mib']=round(mem['MemTotal']/1024)
    disk=shutil.disk_usage('/'); d['disk_percent']=round(100*disk.used/disk.total,1)
    try:
        ids=docker('ps','-aq','--filter','label=com.docker.compose.project='+PROJECT).split()
        if ids:
            for obj in json.loads(docker('inspect',*ids)):
                svc=obj['Config']['Labels'].get('com.docker.compose.service'); st=obj['State']; cid=obj['Id']
                if svc not in SERVICES: continue
                d['containers'].append({'service':svc,'state':st['Status'],'health':st.get('Health',{}).get('Status'),'restarts':obj.get('RestartCount',0)})
                if st['Status']!='running' or st.get('Health',{}).get('Status')=='unhealthy': d['logs'].append(f'ALERT {svc} {st["Status"]} {st.get("Health",{}).get("Status","")}')
                if svc not in {'api','cloud','research','data','devops'}: continue
                try:
                    p=subprocess.run(['/usr/bin/docker','logs','--tail','12','--since','15m',cid],capture_output=True,text=True,timeout=5)
                    # Only accept known generic runtime messages; never export request bodies or arbitrary tracebacks.
                    for line in (p.stdout+'\n'+p.stderr).splitlines():
                        if re.search(r'^(INFO:|WARNING:|ERROR:|task (finished status=\w+|failed)$)',line) and not re.search(r'authorization|token|password|api.?key|secret|https?://[^ /]+@',line,re.I):
                            d['logs'].append(svc+': '+line[:300])
                except (OSError,subprocess.SubprocessError): pass
    except (OSError,subprocess.SubprocessError,ValueError,KeyError): d['warning']='Docker inspection unavailable'
    d['logs']=d['logs'][-50:]; DIR.mkdir(mode=0o755,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=DIR,delete=False,mode='w') as f: json.dump(d,f); name=f.name
    os.chmod(name,0o644); os.replace(name,DIR/'snapshot.json')
if __name__=='__main__': main()
