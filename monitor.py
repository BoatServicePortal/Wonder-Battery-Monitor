"""Wonder Battery Monitor — local read-only client for existing BatMON drivers."""
from __future__ import annotations
import argparse, asyncio, copy, csv, importlib, io, json, logging, math, os, re, secrets, sqlite3, sys, threading, time, webbrowser
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

ROOT = Path(__file__).resolve().parent
STALE = 120
MAC = re.compile(r"^(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$")
DEFAULT = {"devices":[{"name":"Wonder BMS 1","address":"","capacity":280,"protocol":"auto","invert":False},
                      {"name":"Wonder BMS 2","address":"","capacity":560,"protocol":"auto","invert":False}],
           "nominal_voltage":12.8}
DRIVERS = {"daly":("bmslib.models.daly","DalyBt"),"daly2":("bmslib.models.daly2","Daly2Bt")}
def number(v, lo=-math.inf, hi=math.inf):
    if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not lo<=v<=hi: return None
    return float(v)
def names(s): return str(s or "").strip().casefold()
def validate(raw):
    if not isinstance(raw,dict) or not isinstance(raw.get("devices"),list) or len(raw["devices"])!=2:
        raise ValueError("Genau zwei Batterien erforderlich.")
    out=[]; addresses=set(); aliases=set()
    for d in raw["devices"]:
        n=str(d.get("name","")).strip(); a=str(d.get("address","")).strip().upper()
        c=number(d.get("capacity"),1,10000); p=d.get("protocol","auto")
        if not n or len(n)>80 or names(n) in aliases or (a and not MAC.fullmatch(a)) or c is None or p not in ("auto",*DRIVERS):
            raise ValueError("Name, MAC-Adresse, Kapazität oder Protokoll ungültig.")
        if a and a in addresses: raise ValueError("Die MAC-Adressen müssen unterschiedlich sein.")
        aliases.add(names(n)); addresses.add(a) if a else None
        out.append(dict(name=n,address=a,capacity=c,protocol=p,invert=d.get("invert") is True))
    v=number(raw.get("nominal_voltage"),1,100)
    if v is None: raise ValueError("Nennspannung ungültig.")
    return {"devices":out,"nominal_voltage":v}

def sample_dict(s, cells, temps, d, protocol, detail=""):
    voltage=number(getattr(s,"voltage",None),0.01,1000)
    # BatMON convention: positive discharge, negative charge. UI uses positive charge.
    current=number(getattr(s,"current",None),-10000,10000)
    if current is not None: current *= 1 if d["invert"] else -1
    soc=number(getattr(s,"soc",None),0,100)
    if voltage is None or current is None or soc is None: raise ValueError("Unplausible oder unvollständige BMS-Kernwerte.")
    cs=[number(x,1,6000) for x in (cells or [])]
    ts=[number(x,-60,150) for x in (temps or [])]
    alarm=getattr(s,"problem",None)
    return dict(voltage=voltage,current=current,soc=soc,reported_ah=number(getattr(s,"charge",None),0,10000),
        cells_mv=cs,temperatures=ts,mos_temperature=number(getattr(s,"mos_temperature",None),-60,150),
        cycles=number(getattr(s,"num_cycles",None),0,1e7),alarm=alarm if isinstance(alarm,bool) else None,
        protocol=protocol,detail=detail,ts=time.time())

def aggregate(config, states, now=None):
    now=time.time() if now is None else now
    packs=[]; total=sum(d["capacity"] for d in config["devices"])
    for d,st in zip(config["devices"],states):
        m=st.get("sample"); age=max(0,now-m["ts"]) if m else None
        fresh=m is not None and age<=STALE and st.get("status")=="live"
        p=dict(d, status=st.get("status","waiting"),message=st.get("message",""),resolved=st.get("resolved",""),
               age=age,live=fresh,sample=m if fresh else None)
        if fresh:
            p["remaining_ah"]=d["capacity"]*m["soc"]/100
            p["power"]=m["voltage"]*m["current"]
        packs.append(p)
    g=dict(capacity=total,nominal_kwh=total*config["nominal_voltage"]/1000,live_count=sum(p["live"] for p in packs),
           soc=None,remaining_ah=None,voltage=None,current=None,power=None,runtime=None,remaining_kwh=None,voltage_delta=None)
    if g["live_count"]==2:
        ms=[p["sample"] for p in packs]
        ah=sum(p["remaining_ah"] for p in packs)
        cur=sum(m["current"] for m in ms)
        g.update(soc=100*ah/total,remaining_ah=ah,voltage=sum(m["voltage"] for m in ms)/2,
                 voltage_delta=abs(ms[0]["voltage"]-ms[1]["voltage"]),current=cur,power=sum(p["power"] for p in packs),
                 remaining_kwh=ah*config["nominal_voltage"]/1000,runtime=ah/(-cur) if cur<-.2 else None)
    return {"packs":packs,"total":g,"ts":now}

class Monitor:
    def __init__(self, directory, batmon_path):
        self.dir=Path(directory); self.dir.mkdir(parents=True,exist_ok=True)
        self.file=self.dir/"settings.json"; self.db=self.dir/"history.sqlite3"
        self.lock=threading.RLock(); self.config=validate(json.loads(self.file.read_text(encoding="utf-8"))) if self.file.exists() else copy.deepcopy(DEFAULT)
        self.states=[{},{}]; self.devices=[]; self.scan_message="Bluetooth-Suche steht aus"; self.scan_ts=None
        self.scan_requested=True; self.rev=0; self.path=Path(batmon_path); self.stop=threading.Event()
        self.token=secrets.token_urlsafe(24); self.driver_error=""; self.last_history=0; self.protocol_cache={}
        with sqlite3.connect(self.db) as db:
            db.execute("CREATE TABLE IF NOT EXISTS samples(ts INTEGER PRIMARY KEY, soc REAL, current REAL, voltage REAL, power REAL, ah REAL, soc1 REAL, soc2 REAL, voltage1 REAL, voltage2 REAL, current1 REAL, current2 REAL)")
    def save(self, raw):
        cfg=validate(raw)
        with self.lock:
            tmp=self.file.with_suffix(".tmp"); tmp.write_text(json.dumps(cfg,ensure_ascii=False,indent=2),encoding="utf-8"); tmp.replace(self.file)
            self.config=cfg; self.states=[{},{}]; self.rev+=1; self.scan_requested=True
    def snapshot(self):
        with self.lock:
            return dict(aggregate(self.config,self.states),config=copy.deepcopy(self.config),devices=copy.deepcopy(self.devices),
                        scan_message=self.scan_message,scan_ts=self.scan_ts,driver_error=self.driver_error)
    def update(self,i,rev,**kw):
        with self.lock:
            if rev==self.rev: self.states[i].update(kw)
    async def scan(self, scanner):
        with self.lock: self.scan_requested=False; self.scan_message="Bluetooth-Suche läuft …"
        try:
            found=await scanner.discover(timeout=8,return_adv=True)
            ds=[]
            for dev,adv in found.values():
                if MAC.fullmatch(dev.address):
                    ds.append(dict(name=adv.local_name or dev.name or "(ohne Name)",address=dev.address.upper(),rssi=getattr(adv,"rssi",None)))
            ds.sort(key=lambda d: (not ("bms" in names(d["name"])),names(d["name"]),d["address"]))
            with self.lock: self.devices=ds; self.scan_ts=time.time(); self.scan_message=f"{len(ds)} BLE-Geräte gefunden."
        except Exception as e:
            with self.lock: self.devices=[]; self.scan_ts=time.time(); self.scan_message=f"Bluetooth-Suche fehlgeschlagen: {type(e).__name__}: {e}"
    def resolve(self,i,cfg):
        d=cfg["devices"][i]
        with self.lock: ds=list(self.devices)
        if d["address"]: return d["address"]
        matches=[x["address"] for x in ds if names(x["name"])==names(d["name"])]
        if len(matches)!=1: raise ValueError("Nicht eindeutig gefunden. In der Gerätesuche die passende MAC zuweisen.")
        other=cfg["devices"][1-i]
        if matches[0]==other["address"]: raise ValueError("Diese MAC wurde bereits der anderen Batterie zugeordnet.")
        return matches[0]
    async def read_bms(self, address, d, protocol):
        mod,cls=DRIVERS[protocol]
        driver=getattr(importlib.import_module(mod),cls)(address,name=d["name"],keep_alive=False)
        try:
            await asyncio.wait_for(driver.connect(),timeout=38)
            sample=await asyncio.wait_for(driver.fetch(),timeout=36)
            acquired=time.time()
            details=[]; cells=[]; temps=getattr(sample,"temperatures",None)
            try: cells=await asyncio.wait_for(driver.fetch_voltages(),timeout=15)
            except Exception as e: details.append("Zellwerte: "+type(e).__name__)
            if temps is None or len(temps)==0:
                try: temps=await asyncio.wait_for(driver.fetch_temperatures(),timeout=15)
                except Exception as e: details.append("Temperaturen: "+type(e).__name__)
            result=sample_dict(sample,cells,temps,d,protocol," · ".join(details))
            result["ts"]=acquired
            return result
        finally:
            # Even partially successful connections must release the Windows BLE slot.
            try: await asyncio.wait_for(driver.disconnect(),timeout=7)
            except Exception:
                try: await asyncio.wait_for(driver.client.disconnect(),timeout=7)
                except Exception: pass
    async def worker(self):
        sys.path.insert(0,str(self.path))
        try:
            if not (self.path/"bmslib").is_dir(): raise RuntimeError(f"BatMON-Ordner nicht gefunden: {self.path}")
            from bleak import BleakScanner
        except Exception as e:
            with self.lock: self.driver_error=f"{type(e).__name__}: {e}. BatMON-Pfad und Python-Umgebung prüfen."
            return
        while not self.stop.is_set():
            with self.lock: scan=self.scan_requested or not self.scan_ts or time.time()-self.scan_ts>75
            if scan: await self.scan(BleakScanner)
            with self.lock: cfg=copy.deepcopy(self.config); rev=self.rev
            used=set()
            # Sequential BLE connections avoid two simultaneous links and leave time for both packs.
            for i,d in enumerate(cfg["devices"]):
                if self.stop.is_set() or rev!=self.rev: break
                try:
                    address=self.resolve(i,cfg)
                    if address in used: raise ValueError("Doppelte Bluetooth-Adresse.")
                    used.add(address)
                except Exception as e:
                    self.update(i,rev,status="missing",message=str(e),resolved=""); continue
                key=(address,d["protocol"])
                p=d["protocol"] if d["protocol"]!="auto" else self.protocol_cache.get(key,"daly")
                # Leave the last successful sample visible while polling; expires automatically.
                self.update(i,rev,resolved=address,message=f"Lese {p} …")
                try:
                    s=await self.read_bms(address,d,p)
                    self.protocol_cache[key]=p
                    self.update(i,rev,sample=s,status="live",message=s["detail"] or "Messdaten empfangen",resolved=address)
                except Exception as e:
                    if d["protocol"]=="auto": self.protocol_cache[key]="daly2" if p=="daly" else "daly"
                    self.update(i,rev,status="error",message=f"{p}: {type(e).__name__}: {str(e) or 'Keine Antwort'}"+(" · nächster Versuch anderes Protokoll" if d["protocol"]=="auto" else ""))
                    logging.warning("%s: %s %s",d["name"],p,e)
            try: self.record()
            except Exception: logging.exception("Historie konnte nicht gespeichert werden")
            for _ in range(10):
                if self.stop.is_set() or self.scan_requested or rev!=self.rev: break
                await asyncio.sleep(.5)
    def record(self):
        now=int(time.time())
        if now-self.last_history<30: return
        snap=self.snapshot(); t=snap["total"]; p=snap["packs"]
        if not any(x["live"] for x in p): return
        vals=[now,t["soc"],t["current"],t["voltage"],t["power"],t["remaining_ah"]]
        for field in ("soc","voltage","current"):
            vals.extend(x["sample"][field] if x["live"] else None for x in p)
        with sqlite3.connect(self.db) as db:
            db.execute("INSERT OR REPLACE INTO samples VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",vals)
            db.execute("DELETE FROM samples WHERE ts<?",(now-90*86400,))
        self.last_history=now
    def history(self,hours=24):
        hours=max(1,min(2160,hours))
        with sqlite3.connect(self.db) as db:
            db.row_factory=sqlite3.Row
            rows=[dict(x) for x in db.execute("SELECT * FROM samples WHERE ts>=? ORDER BY ts",(time.time()-hours*3600,))]
        return rows

def handler(m):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,fmt,*args): pass
        def send(self,status,data,mime="application/json; charset=utf-8",extra=None):
            if isinstance(data,bytes): body=data
            elif isinstance(data,str): body=data.encode("utf-8")
            else: body=json.dumps(data,ensure_ascii=False,allow_nan=False).encode("utf-8")
            self.send_response(status); self.send_header("Content-Type",mime); self.send_header("Content-Length",str(len(body)))
            self.send_header("Cache-Control","no-store"); self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Security-Policy","default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'")
            if extra:
                for k,v in extra.items(): self.send_header(k,v)
            self.end_headers(); self.wfile.write(body)
        def allowed(self):
            return self.headers.get("Host","").lower() in (f"127.0.0.1:{self.server.server_port}",f"localhost:{self.server.server_port}")
        def do_GET(self):
            if not self.allowed(): return self.send(403,{"error":"Nur localhost."})
            p=urlparse(self.path)
            if p.path in ("/","/app.js","/style.css"):
                f={"/":"index.html","/app.js":"app.js","/style.css":"style.css"}[p.path]
                mime={"index.html":"text/html","app.js":"text/javascript","style.css":"text/css"}[f]+"; charset=utf-8"
                return self.send(200,(ROOT/"web"/f).read_bytes(),mime)
            if p.path=="/api/state": return self.send(200,dict(m.snapshot(),token=m.token))
            if p.path in ("/api/history","/api/export"):
                try: h=int(parse_qs(p.query).get("hours",["24"])[0])
                except ValueError: return self.send(400,{"error":"Ungültiger Zeitraum"})
                rows=m.history(h)
                if p.path.endswith("export"):
                    o=io.StringIO(); fields=["ts","soc","current","voltage","power","ah","soc1","soc2","voltage1","voltage2","current1","current2"]
                    w=csv.DictWriter(o,fieldnames=fields,delimiter=";"); w.writeheader(); w.writerows(rows)
                    return self.send(200,o.getvalue(),"text/csv; charset=utf-8",{"Content-Disposition":"attachment; filename=wonder-history.csv"})
                return self.send(200,rows)
            return self.send(404,{"error":"Nicht gefunden"})
        def do_POST(self):
            if not self.allowed() or self.headers.get("X-Wonder-Token")!=m.token:
                return self.send(403,{"error":"Zugriff verweigert."})
            try:
                if self.path=="/api/scan":
                    with m.lock: m.scan_requested=True; m.scan_message="Suche angefordert; wartet auf den laufenden Messzyklus."
                elif self.path=="/api/settings":
                    n=int(self.headers.get("Content-Length",0))
                    if not 0<n<=16384: raise ValueError("Ungültige Anfrage.")
                    m.save(json.loads(self.rfile.read(n)))
                else: return self.send(404,{"error":"Nicht gefunden"})
                return self.send(200,{"ok":True})
            except (ValueError,TypeError,KeyError,AttributeError) as e: return self.send(400,{"error":str(e)})
    return Handler

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--batmon",default=r"C:\BatMON"); parser.add_argument("--port",type=int,default=8765)
    parser.add_argument("--no-browser",action="store_true"); parser.add_argument("--no-ble",action="store_true",help="Nur Oberfläche ohne Messdaten (keine Simulation)")
    args=parser.parse_args()
    logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s")
    m=Monitor(ROOT/"data",args.batmon)
    server=ThreadingHTTPServer(("127.0.0.1",args.port),handler(m))
    if args.no_ble: m.driver_error="Bluetooth deaktiviert (Oberflächentest ohne Live-Daten)."
    else: threading.Thread(target=lambda:asyncio.run(m.worker()),daemon=True).start()
    url=f"http://127.0.0.1:{args.port}/"; print("Wonder Battery Monitor:",url,flush=True)
    if not args.no_browser: threading.Timer(.6,lambda:webbrowser.open(url)).start()
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: m.stop.set(); server.server_close()
if __name__=="__main__": main()
