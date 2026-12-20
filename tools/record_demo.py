"""Play the README demo in a real browser and film it: docs/demo.mp4 and docs/demo.png.

python tools/record_demo.py CHROMIUM       needs a Chromium program and ffmpeg. Not needed to run Fireline.
"""
import asyncio
import base64
import json
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import websockets

ROOT, PORT, DEBUG = Path(__file__).parent.parent, 8124, 9389
WIDE, HIGH, STRIP = 1920, 1080, 110
PICK = "(id,v)=>{const e=$(id);e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}))}"
# (caption, what to do, what must be true before going on, seconds to hold)
STEPS = [
    ("A computer-made fire in 3D, seen from Fireline's side. Trees and flames are drawn for looks.", "window.spin=setInterval(()=>turn(.004,0),60)", "state.seed===29", 6),
    ("The same fire twice, with the same six crews. Left: each crew goes to the nearest edge. Right: Fireline.", "clearInterval(spin);$('relief').click()", "!$('relief').checked", 7),
    ("Fireline says FALL BACK, and why. Its call changes as the fire changes.", "pick('speed','4');$('play').click()", "state.now>=300", 0),
    ("At 5 hours the wind turns and blows from the north. Fireline plans again in about a second. It never sees the future wind.",
     "if(state.playing)$('play').click();pick('from','0');pick('force','8')", "state.wind.from_deg%360===0&&state.wind.speed===8&&!state.playing", 7),
    ("Both sides play on to 12 hours.", "$('play').click()", "state.now>=720", 0),
    ("This fire was chosen to show the difference. The average over unseen fires comes at the end.", "", "true", 7),
    ("Imported map: real heights, land cover and roads around Ooty. The fire and the crews are invented.", "pick('scenario','-2')", "state.seed===-2&&map.seed===-2", 5),
    ("Risk of a new fire, learned from 14 years of satellite fire detections around the Nilgiris.", "pick('risk','new_fire')", "true", 6),
    ("Vulnerable areas: the chance of burning in 6 hours, times what the land is worth.", "pick('risk','vulnerable')", "true", 6),
    ("The same map in 3D, from GeoTIFF files. The single trees are drawn for looks.", "pick('risk','');$('relief').click()", "$('relief').checked", 4),
    ("The same map in 3D, from GeoTIFF files. The single trees are drawn for looks.", "window.spin=setInterval(()=>turn(.02,0),60)", "true", 5),
    ("A person can decide. Auto approve is off, so a new plan waits for approval.",
     "clearInterval(spin);$('relief').click();pick('risk','');pick('scenario','21')", "state.seed===21&&map.seed===21", 3),
    ("A person can decide. Auto approve is off, so a new plan waits for approval.", "pick('speed','4');$('play').click()", "state.now>=180", 0),
    ("The wind turns, and Fireline asks: approve, reject, or choose another plan.",
     "if(state.playing)$('play').click();$('auto').click();pick('from','180');pick('force','8')", "state.pending&&!$('ask').hidden", 8),
    ("Approved. The crews get their new orders.", "$('approve').click()", "!state.pending", 4),
    ("65 unseen simulated fires: 12.4 ha burned with Fireline, 16.0 ha with nearest crew. It lost 11 of them.", "location.hash='#results'", "!$('results').hidden", 9),
    ("Nearest crew is as good on small calm fires. Fireline helps when crews are few or the wind is strong.", "$('model').scrollIntoView({block:'center'})", "true", 8),
]


def wait_for(url, limit=180):
    end = time.time() + limit
    while time.time() < end:
        try:
            return urllib.request.urlopen(url, timeout=2).read()
        except OSError:
            time.sleep(0.2)
    raise SystemExit(f"{url} did not start")


async def film(folder):
    page = [t for t in json.loads(wait_for(f"http://127.0.0.1:{DEBUG}/json")) if t["type"] == "page"][0]
    frames, waiting, errors, filming, n = [], {}, [], False, 0
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=None) as ws:
        async def call(method, **p):
            nonlocal n
            n += 1
            waiting[n] = asyncio.get_running_loop().create_future()
            await ws.send(json.dumps({"id": n, "method": method, "params": p}))
            return (await waiting[n]).get("result", {})

        async def listen():
            nonlocal n
            async for m in ws:
                m = json.loads(m)
                if "id" in m:
                    if m["id"] in waiting:
                        waiting.pop(m["id"]).set_result(m)
                elif m["method"] == "Page.screencastFrame":
                    p = m["params"]
                    if filming:
                        name = folder / f"{len(frames):05}.jpg"
                        name.write_bytes(base64.b64decode(p["data"]))
                        frames.append((p["metadata"]["timestamp"], name))
                    n += 1
                    await ws.send(json.dumps({"id": n, "method": "Page.screencastFrameAck", "params": {"sessionId": p["sessionId"]}}))
                elif m["method"] == "Runtime.exceptionThrown":
                    errors.append(m["params"]["exceptionDetails"]["text"])

        async def js(x):
            r = await call("Runtime.evaluate", expression=x, awaitPromise=True, returnByValue=True)
            if "exceptionDetails" in r:
                raise RuntimeError(f"{x}: {r['exceptionDetails']}")
            return r["result"].get("value")

        async def until(x, limit=120):
            end = time.time() + limit
            while not await js(x):
                if time.time() > end:
                    raise RuntimeError(f"never happened: {x}")
                await asyncio.sleep(0.03)

        listener = asyncio.create_task(listen())
        for domain in ("Page", "Runtime"):
            await call(f"{domain}.enable")
        await call("Emulation.setDeviceMetricsOverride", width=WIDE, height=HIGH, deviceScaleFactor=1, mobile=False)
        await call("Page.navigate", url=f"http://127.0.0.1:{PORT}/")
        await until("typeof state!=='undefined'&&!!state&&!!map")
        await js(f"window.pick={PICK};1")
        await asyncio.sleep(1)
        (ROOT / "docs" / "demo.png").write_bytes(base64.b64decode((await call("Page.captureScreenshot"))["data"]))
        await call("Emulation.setDeviceMetricsOverride", width=WIDE, height=HIGH + STRIP, deviceScaleFactor=1, mobile=False)
        await js(f"""(()=>{{const c=document.createElement('p');c.id='caption';c.style.cssText='position:fixed;left:0;right:0;bottom:0;height:{STRIP}px;margin:0;'
            +'box-sizing:border-box;padding:0 40px;display:flex;align-items:center;max-width:none;background:#10292b;color:#fff;font-size:32px;z-index:9';
            document.body.append(c);document.body.style.paddingBottom='{STRIP}px'}})()""")
        for k, (caption, do, ready, hold) in enumerate(STEPS):
            await js(f"$('caption').textContent={json.dumps(caption)};1")
            if not filming:
                filming = True
                await call("Page.startScreencast", format="jpeg", quality=88)
            await js(f"(()=>{{{do}}})()")
            await until(ready)
            print(f"{k + 1:2} {caption[:60]:60} {await js('[state.now,state.left.burned_ha,state.right.burned_ha,$(`status`).textContent].join(` `)')}", flush=True)
            await asyncio.sleep(hold)
            if k == 5:
                (ROOT / "docs" / "demo.png").write_bytes(base64.b64decode((await call("Page.captureScreenshot", clip={"x": 0, "y": 0, "width": WIDE, "height": HIGH, "scale": 1}))["data"]))
        end = time.time()
        await call("Page.stopScreencast")
        listener.cancel()
    if errors:
        raise SystemExit(f"script errors on the page: {errors}")
    return frames, end


def main():
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        server = subprocess.Popen([sys.executable, "-m", "fireline.server", str(PORT)], cwd=ROOT)
        browser = subprocess.Popen([sys.argv[1], "--headless", "--no-sandbox", "--hide-scrollbars", f"--remote-debugging-port={DEBUG}", f"--user-data-dir={folder / 'profile'}",
                                    "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1", "about:blank"],
                                   stderr=subprocess.DEVNULL)
        try:
            wait_for(f"http://127.0.0.1:{PORT}/api/scenarios")
            frames, end = asyncio.run(film(folder))
        finally:
            for p in (browser, server):
                p.terminate()
                p.wait()
        times = [t for t, _ in frames] + [max(end, frames[-1][0] + 0.1)]
        listing = "".join(f"file '{name}'\nduration {max(b - a, 0.001):.4f}\n" for (_, name), a, b in zip(frames, times, times[1:]))
        (folder / "list.txt").write_text(listing + f"file '{frames[-1][1]}'\n")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", folder / "list.txt", "-vf", "fps=20,scale=1600:-2,format=yuv420p",
                        "-c:v", "libx264", "-crf", "26", "-preset", "slow", "-movflags", "+faststart", ROOT / "docs" / "demo.mp4"], check=True)
    print(f"docs/demo.mp4: {times[-1] - times[0]:.0f} s, {(ROOT / 'docs' / 'demo.mp4').stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
