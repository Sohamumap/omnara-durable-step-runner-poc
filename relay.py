"""A durable relay between coding-agent sessions on a laptop and a phone that steers them.

Phones drop off the network, apps get killed, a user taps Approve twice on a slow connection, and the
laptop session keeps going. This keeps an append-only event log per session so that:
- the phone resumes from the last sequence number it saw and gets exactly the events it missed;
- every approval or reply carries an idempotency key, so a retried tap is applied once;
- an answer to a permission request that has already timed out or been answered is refused,
  not applied to whatever the agent is asking now;
- pending permission requests time out to 'deny' (the safe default) and the agent is told so.
The log is a JSON-lines file, so the state survives a crash and a restart of the relay."""
import json, os


class Relay:
    def __init__(self, path, timeout_s=300):
        self.path, self.timeout_s = path, timeout_s
        self.events, self.applied_keys, self.open = [], {}, {}
        if os.path.exists(path):
            for line in open(path):
                self._apply(json.loads(line))

    def _apply(self, ev):
        self.events.append(ev)
        if ev["type"] == "permission_request":
            self.open[ev["request_id"]] = ev
        elif ev["type"] in ("decision", "timeout"):
            self.open.pop(ev["request_id"], None)
            if ev.get("key"):
                self.applied_keys[ev["key"]] = ev["seq"]

    def _append(self, ev):
        ev["seq"] = len(self.events) + 1
        with open(self.path, "a") as f:
            f.write(json.dumps(ev) + "\n")
            f.flush(); os.fsync(f.fileno())
        self._apply(ev)
        return ev

    # from the agent session on the laptop
    def emit(self, session, type_, t, **data):
        return self._append(dict(session=session, type=type_, t=t, **data))

    # from the phone
    def since(self, session, last_seq):
        return [e for e in self.events if e["session"] == session and e["seq"] > last_seq]

    def decide(self, session, request_id, decision, key, t):
        if key in self.applied_keys:
            return {"result": "duplicate", "seq": self.applied_keys[key]}
        req = self.open.get(request_id)
        if req is None or req["session"] != session:
            return {"result": "refused", "why": "request already answered or timed out"}
        ev = self._append(dict(session=session, type="decision", request_id=request_id, decision=decision, key=key, t=t))
        return {"result": "applied", "seq": ev["seq"]}

    def expire(self, now):
        out = []
        for rid, req in list(self.open.items()):
            if now - req["t"] >= self.timeout_s:
                out.append(self._append(dict(session=req["session"], type="timeout", request_id=rid, decision="deny", t=now)))
        return out
