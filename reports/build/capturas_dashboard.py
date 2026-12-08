"""Capturas del dashboard con Chrome headless vía CDP (usa el cliente websocket de tornado).
Uso: python shoot.py <carpeta_salida> nombre=ruta[@selector] ...
Espera a que el selector exista y a que Streamlit deje de correr, y captura la página completa a 1.5x."""
import asyncio
import base64
import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from tornado.websocket import websocket_connect

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PORT = 9333
OUT = Path(sys.argv[1])
JOBS = [a.split("=", 1) for a in sys.argv[2:]]


class CDP:
    def __init__(self, ws):
        self.ws, self.i = ws, 0

    async def call(self, method, **params):
        self.i += 1
        my = self.i
        await self.ws.write_message(json.dumps({"id": my, "method": method, "params": params}))
        while True:
            msg = json.loads(await self.ws.read_message())
            if msg.get("id") == my:
                if "error" in msg:
                    raise RuntimeError(msg["error"])
                return msg.get("result", {})

    async def js(self, expr):
        r = await self.call("Runtime.evaluate", expression=expr, returnByValue=True)
        return r.get("result", {}).get("value")


async def main():
    prof = OUT / "_prof"
    proc = subprocess.Popen([CHROME, "--headless=new", "--disable-gpu", f"--remote-debugging-port={PORT}",
                             f"--user-data-dir={prof}", "--hide-scrollbars", "--window-size=1366,900", "about:blank"])
    try:
        for _ in range(50):
            try:
                tabs = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json").read())
                page = next(t for t in tabs if t["type"] == "page")
                break
            except Exception:
                time.sleep(0.3)
        cdp = CDP(await websocket_connect(page["webSocketDebuggerUrl"], max_message_size=200 * 1024 * 1024))
        await cdp.call("Page.enable")
        await cdp.call("Emulation.setDeviceMetricsOverride", width=1366, height=900, deviceScaleFactor=1.5, mobile=False)
        for name, spec in JOBS:
            route, _, sel = spec.partition("@")
            await cdp.call("Page.navigate", url=f"http://localhost:8501/{route}")
            t0 = time.time()
            while time.time() - t0 < 90:
                await asyncio.sleep(1.0)
                ok = await cdp.js(f"""(() => {{
                    const ready = {json.dumps(sel)} ? !!document.querySelector({json.dumps(sel)}) : true;
                    const running = !!document.querySelector('[data-testid="stStatusWidget"] [data-testid="stStatusWidgetRunningIcon"], [data-testid="stSpinner"], [data-testid="stSkeleton"]');
                    return ready && !running && document.querySelectorAll('[data-testid="stElementContainer"]').length > 5;
                }})()""")
                if ok:
                    break
            await asyncio.sleep(3)  # dejar que plotly termine de dibujar
            h = await cdp.js("Math.ceil(document.querySelector('[data-testid=\"stMain\"]').scrollHeight)") or 900
            await cdp.call("Emulation.setDeviceMetricsOverride", width=1366, height=int(h), deviceScaleFactor=1.5, mobile=False)
            await asyncio.sleep(2)
            shot = await cdp.call("Page.captureScreenshot", format="png", captureBeyondViewport=True)
            (OUT / f"{name}.png").write_bytes(base64.b64decode(shot["data"]))
            await cdp.call("Emulation.setDeviceMetricsOverride", width=1366, height=900, deviceScaleFactor=1.5, mobile=False)
            print(name, int(h), "px", f"{time.time() - t0:.0f}s")
    finally:
        proc.terminate()


asyncio.run(main())
