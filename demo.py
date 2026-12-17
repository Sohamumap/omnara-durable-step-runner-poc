import os, tempfile
from relay import Relay

path = os.path.join(tempfile.mkdtemp(), "events.jsonl")
r = Relay(path, timeout_s=300)
r.emit("claude-1", "message", 0, text="Refactoring auth module")
r.emit("claude-1", "permission_request", 10, request_id="p1", command="npm install jsonwebtoken")
r.emit("codex-2", "permission_request", 12, request_id="p2", command="rm -rf build/")
print("phone sees claude-1 from seq 0:", [e["type"] for e in r.since("claude-1", 0)])
last = 2

print("phone goes offline; laptop keeps working...")
r.emit("claude-1", "message", 40, text="Tests passing, waiting for approval")

print("relay process crashes and restarts from the log")
r = Relay(path, timeout_s=300)
missed = r.since("claude-1", last)
print(f"phone reconnects with last_seq={last}, gets {len(missed)} missed event(s):", [e.get('text') for e in missed])

print("tap Approve on p1:", r.decide("claude-1", "p1", "allow", key="tap-7f3", t=60))
print("slow network retries the same tap:", r.decide("claude-1", "p1", "allow", key="tap-7f3", t=61))
print("a second tap with a new key:", r.decide("claude-1", "p1", "allow", key="tap-8a1", t=62))
print("nobody answers p2; at t=320 it expires:", [(e["request_id"], e["decision"]) for e in r.expire(320)])
print("late Approve on p2:", r.decide("codex-2", "p2", "allow", key="tap-9c2", t=330))
