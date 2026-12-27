import asyncio, copy, json, tempfile, threading, time, unittest, urllib.request, urllib.error
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from http.server import ThreadingHTTPServer
import monitor as m
class Tests(unittest.TestCase):
    def setUp(self):
        self.cfg=copy.deepcopy(m.DEFAULT)
        self.now=time.time()
    def sample(self,soc,amps,voltage=13.2):
        return dict(ts=self.now,soc=soc,current=amps,voltage=voltage)
    def test_total(self):
        x=m.aggregate(self.cfg,[dict(status="live",sample=self.sample(50,-5)),dict(status="live",sample=self.sample(75,-10))],self.now)["total"]
        self.assertEqual(x["capacity"],840)
        self.assertEqual(x["remaining_ah"],560)
        self.assertAlmostEqual(x["soc"],66.6666667)
        self.assertEqual(x["current"],-15)
        self.assertAlmostEqual(x["power"],-198)
        self.assertAlmostEqual(x["runtime"],560/15)
        self.assertAlmostEqual(x["nominal_kwh"],10.752)
    def test_partial_and_stale(self):
        a=dict(status="live",sample=self.sample(50,-5))
        for b in ({},dict(status="error",sample=self.sample(70,-7)),dict(status="live",sample=dict(self.sample(70,-7),ts=self.now-121))):
            x=m.aggregate(self.cfg,[a,b],self.now)["total"]
            self.assertEqual(x["live_count"],1)
            for k in ("soc","current","power","remaining_ah","runtime"): self.assertIsNone(x[k])
    def test_current_sign_and_missing(self):
        s=SimpleNamespace(voltage=13.2,current=-5,soc=50,charge=float("nan"))
        d=self.cfg["devices"][0]
        y=m.sample_dict(s,[3300,float("nan")],[],d,"daly")
        self.assertEqual(y["current"],5);self.assertEqual(y["cells_mv"],[3300,None]);self.assertIsNone(y["reported_ah"])
        self.assertEqual(m.sample_dict(s,[],[],dict(d,invert=True),"daly")["current"],-5)
    def test_config(self):
        for d in self.cfg["devices"]: d["address"]="AA:BB:CC:DD:EE:FF"
        with self.assertRaises(ValueError): m.validate(self.cfg)
    def test_mock_driver(self):
        calls=[]
        class Driver:
            def __init__(self,address,**kw):calls.append(("new",address))
            async def connect(self):calls.append("connect")
            async def fetch(self):calls.append("fetch");return SimpleNamespace(voltage=13.2,current=4,soc=70,temperatures=[23])
            async def fetch_voltages(self):calls.append("cells");return [3300]*4
            async def disconnect(self):calls.append("disconnect")
        with tempfile.TemporaryDirectory() as d:
            mon=m.Monitor(d,d)
            with patch.object(m.importlib,"import_module",return_value=SimpleNamespace(DalyBt=Driver)):
                x=asyncio.run(mon.read_bms("AA:BB:CC:DD:EE:FF",self.cfg["devices"][0],"daly"))
            self.assertEqual(x["cells_mv"],[3300]*4)
            self.assertEqual(x["current"],-4)
            self.assertEqual(calls, [("new","AA:BB:CC:DD:EE:FF"),"connect","fetch","cells","disconnect"])
    def test_history_and_http(self):
        with tempfile.TemporaryDirectory() as d:
            mon=m.Monitor(d,d);mon.states=[dict(status="live",sample=self.sample(50,-5)),{}];mon.record()
            row=mon.history()[0];self.assertEqual(row["soc1"],50);self.assertIsNone(row["soc"])
            server=ThreadingHTTPServer(("127.0.0.1",0),m.handler(mon));thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            base="http://127.0.0.1:"+str(server.server_port)
            try:
                for p in ("/","/app.js","/style.css","/api/history","/api/export","/api/state"):
                    with urllib.request.urlopen(base+p) as r:self.assertEqual(r.status,200);self.assertTrue(r.read())
                with self.assertRaises(urllib.error.HTTPError) as err:urllib.request.urlopen(urllib.request.Request(base+"/api/scan",data=b"{}"))
                self.assertEqual(err.exception.code,403)
                req=urllib.request.Request(base+"/api/settings",data=json.dumps(self.cfg).encode(),headers={"X-Wonder-Token":mon.token})
                with urllib.request.urlopen(req) as r:self.assertEqual(r.status,200)
                self.assertTrue(mon.file.exists())
            finally:server.shutdown();server.server_close()
if __name__=="__main__":unittest.main()
