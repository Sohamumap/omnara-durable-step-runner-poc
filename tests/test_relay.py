from relay import Relay

def mk(tmp_path):
    return Relay(str(tmp_path / "log.jsonl"), timeout_s=300)

def test_resume_after_restart(tmp_path):
    r = mk(tmp_path)
    r.emit("s", "message", 0, text="a"); r.emit("s", "message", 1, text="b"); r.emit("s", "message", 2, text="c")
    r2 = mk(tmp_path)
    assert [e["text"] for e in r2.since("s", 1)] == ["b", "c"]

def test_retried_tap_applied_once(tmp_path):
    r = mk(tmp_path)
    r.emit("s", "permission_request", 0, request_id="p")
    assert r.decide("s", "p", "allow", "k1", 5)["result"] == "applied"
    assert r.decide("s", "p", "allow", "k1", 6)["result"] == "duplicate"
    assert sum(e["type"] == "decision" for e in r.events) == 1

def test_idempotency_survives_restart(tmp_path):
    r = mk(tmp_path)
    r.emit("s", "permission_request", 0, request_id="p")
    r.decide("s", "p", "allow", "k1", 5)
    assert mk(tmp_path).decide("s", "p", "allow", "k1", 6)["result"] == "duplicate"

def test_timeout_denies_and_refuses_late_answer(tmp_path):
    r = mk(tmp_path)
    r.emit("s", "permission_request", 0, request_id="p")
    assert r.expire(299) == []
    assert r.expire(300)[0]["decision"] == "deny"
    assert r.decide("s", "p", "allow", "k9", 310)["result"] == "refused"

def test_wrong_session_refused(tmp_path):
    r = mk(tmp_path)
    r.emit("a", "permission_request", 0, request_id="p")
    assert r.decide("b", "p", "allow", "k", 1)["result"] == "refused"
