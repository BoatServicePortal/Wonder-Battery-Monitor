"""Desktop shell for the existing Wonder Battery Monitor. No console or external browser."""
import argparse
import asyncio
import ctypes
import logging
import os
import sys
import threading
import traceback
from pathlib import Path
from http.server import ThreadingHTTPServer

ROOT=Path(__file__).resolve().parent

class BleThread:
    def __init__(self, monitor):
        self.monitor=monitor
        self.lock=threading.Lock()
        self.loop=None
        self.task=None
        self.thread=threading.Thread(target=self.run,name="Wonder-BLE",daemon=True)
    def run(self):
        async def run_task():
            with self.lock:
                self.loop=asyncio.get_running_loop()
                self.task=asyncio.current_task()
            if self.monitor.stop.is_set(): return
            try:
                await self.monitor.worker()
            except asyncio.CancelledError:
                pass
            except Exception:
                logging.exception("BLE-Messdienst fehlgeschlagen")
                with self.monitor.lock:
                    self.monitor.driver_error="Bluetooth-Messdienst beendet. Details: data/wonder-window.log"
        try:
            asyncio.run(run_task())
        finally:
            with self.lock:
                self.loop=self.task=None
    def close(self):
        self.monitor.stop.set()
        with self.lock:
            if self.loop and self.task:
                try: self.loop.call_soon_threadsafe(self.task.cancel)
                except RuntimeError: pass
        if self.thread.is_alive(): self.thread.join(timeout=16)

def run_desktop(args, webview):
    import monitor
    monitor_instance=monitor.Monitor(ROOT/"data",args.batmon)
    try:
        # Keep the existing port: opening a second instance is intentionally refused.
        server=ThreadingHTTPServer(("127.0.0.1",args.port),monitor.handler(monitor_instance))
    except OSError as e:
        raise RuntimeError("Port 8765 ist bereits belegt. Bitte zuerst die alte Wonder-Anwendung oder das bisherige Fenster beenden.") from e
    worker=BleThread(monitor_instance)
    server_thread=threading.Thread(target=server.serve_forever,name="Wonder-Web",daemon=True)
    server_thread.start()
    try:
        if args.no_ble:
            monitor_instance.driver_error="Oberflächentest ohne Bluetooth. Keine Live-Messdaten."
        else:
            worker.thread.start()
        webview.settings["ALLOW_DOWNLOADS"]=True
        webview.create_window("Wonder Battery Monitor · WONDERWALL",
                              f"http://127.0.0.1:{server.server_port}/",
                              width=1230,height=850,min_size=(650,480))
        webview.start(gui="edgechromium",debug=False)
    finally:
        worker.close()
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=2)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--batmon",default=r"C:\BatMON")
    parser.add_argument("--port",default=8765,type=int)
    parser.add_argument("--no-ble",action="store_true")
    args=parser.parse_args()
    try:
        os.chdir(ROOT)
        data=ROOT/"data"; data.mkdir(exist_ok=True)
        logpath=data/"wonder-window.log"
        if logpath.exists() and logpath.stat().st_size>5_000_000:
            logpath.replace(data/"wonder-window.previous.log")
        with logpath.open("a",encoding="utf-8",buffering=1) as log:
            sys.stdout=sys.stderr=log
            logging.basicConfig(stream=log,level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s")
            try:
                if not (ROOT/"monitor.py").is_file(): raise RuntimeError("Bitte die Fenstererweiterung direkt in den vorhandenen WonderBatteryMonitor-Ordner entpacken.")
                import webview
                run_desktop(args,webview)
            except Exception:
                traceback.print_exc(file=log)
                raise
            finally:
                logging.shutdown()
                sys.stdout=sys.stderr=None
    except Exception as e:
        message=f"{e}\n\nDetails in data\\wonder-window.log.\nBei WebView2-Fehlern die Microsoft Edge WebView2 Runtime installieren."
        if os.name=="nt": ctypes.windll.user32.MessageBoxW(None,message,"Wonder Battery Monitor",0x10)
        else: raise

if __name__=="__main__": main()
