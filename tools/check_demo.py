"""Run the README demo against a running server, without a browser: python tools/check_demo.py [port]"""
import json
import socket
import sys
import time
import urllib.request

BASE = f"http://127.0.0.1:{sys.argv[1] if len(sys.argv) > 1 else 8000}"


def get(path):
    return urllib.request.urlopen(BASE + path, timeout=60).read()


def state():
    return json.loads(get("/api/state"))


def post(name, **body):
    urllib.request.urlopen(urllib.request.Request(f"{BASE}/api/{name}", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=60).read()


def play(until, limit=180):
    post("run", playing=True, speed=4)
    end = time.time() + limit
    while state()["now"] < until:
        assert time.time() < end, f"stuck before minute {until}"
        time.sleep(0.02)
    if state()["playing"]:
        post("run", playing=False)
    return state()


try:
    socket.create_connection(("1.1.1.1", 53), 3).close()
    print("network: ON")
except OSError:
    print("network: off")
start = time.time()
while True:
    try:
        get("/api/scenarios")
        break
    except OSError:
        assert time.time() - start < 300, "the server did not start"
        time.sleep(0.5)
print(f"server ready after {time.time() - start:.0f} s")
for path in ("/", "/app.js", "/relief.js", "/forest.js", "/style.css"):
    get(path)
post("scenario", seed=29)
play(300)
start = time.time()
post("wind", from_deg=0, speed=8)
print(f"fire 29: wind change at {state()['now']} min answered in {time.time() - start:.1f} s")
s = play(720)
print(f"fire 29 at 12 h: nearest crew {s['left']['burned_ha']} ha, Fireline {s['right']['burned_ha']} ha")
post("scenario", seed=-2)
assert state()["seed"] == -2
print("Ooty map loads")
post("scenario", seed=21)
play(180)
post("run", auto=False)
post("wind", from_deg=180, speed=8)
assert state()["pending"], "the new plan did not wait for approval"
post("plan", action="approve")
assert not state()["pending"]
print("a new plan waited for approval, and was approved")
json.loads(get("/api/results")), json.loads(get("/api/ignition"))
print("test results load")
