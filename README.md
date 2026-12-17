# Durable relay for steering agent sessions from a phone

**An independent proof of concept for Omnara, built by Soham Umap ([Narrator Systems](https://narrator.systems)).**

> I am not affiliated with Omnara. I read your public site and launch post, worked out a problem I think you are likely to face as you grow, and built a small working answer to it. Everything here runs on made-up sample data. Nothing comes from your systems.

## What I understand you do

Omnara lets you run and steer Claude Code and Codex sessions from your phone or anywhere.

## The problem I think you face

The hard part of steering an agent from a phone isn't the UI, it's the network. Phones drop off, apps get killed, the relay restarts, and the laptop session keeps going. A retried tap on a slow connection can approve a command twice, a late tap can approve whatever the agent is asking now instead of what the user saw, and a request nobody answers can leave the agent stuck or, worse, default to yes.

## What this proof of concept does

- Keeps an append-only, fsynced event log per session, so the relay survives a crash.
- Lets the phone resume from the last sequence number it saw and get exactly what it missed.
- Applies each approval once by its idempotency key, even after a restart.
- Times out unanswered permission requests to deny, and refuses answers to closed requests.

## How it works

```mermaid
flowchart TD
    A[Agent session on laptop] --> E[Append event to log with seq]
    E --> P{Phone connected?}
    P -->|yes| S[Push event]
    P -->|no| W[Keep in log]
    W --> RC[Phone reconnects with last_seq]
    RC --> S
    S --> T[User taps Approve with idempotency key]
    T --> K{Key seen before?}
    K -->|yes| D[Return duplicate, do nothing]
    K -->|no| O{Request still open?}
    O -->|no| RF[Refuse late answer]
    O -->|yes| AP[Append decision, tell agent]
    E --> TO{Open longer than timeout?}
    TO -->|yes| DN[Append timeout = deny]
```

## Architecture

```mermaid
flowchart LR
    CC[Claude Code / Codex] --> CLI[Local wrapper]
    CLI --> RL[Relay]
    RL --> LOG[(Event log, JSON lines)]
    RL <--> PH[Phone app]
    RL --> CLI
```

## Run it

Needs Python 3.10 or newer. No other packages are needed except `pytest` for the tests.

```bash
python3 demo.py          # runs the end-to-end demo on the sample data
python3 -m pytest -q     # runs the tests (5 passed)
```

## Demo output

```text
phone sees claude-1 from seq 0: ['message', 'permission_request']
phone goes offline; laptop keeps working...
relay process crashes and restarts from the log
phone reconnects with last_seq=2, gets 1 missed event(s): ['Tests passing, waiting for approval']
tap Approve on p1: {'result': 'applied', 'seq': 5}
slow network retries the same tap: {'result': 'duplicate', 'seq': 5}
a second tap with a new key: {'result': 'refused', 'why': 'request already answered or timed out'}
nobody answers p2; at t=320 it expires: [('p2', 'deny')]
late Approve on p2: {'result': 'refused', 'why': 'request already answered or timed out'}
```

## What's in the repo

| File | What it does |
|---|---|
| `relay.py` | Event log, resume, idempotent decisions and timeouts |
| `demo.py` | Simulates a dropped phone, a relay crash, a double tap and a late tap |
| `tests/` | Restart, idempotency, timeout and session checks |

## What I inferred, and the limits

I inferred this from Omnara's public description of steering coding agents from your phone. I don't know your transport or storage; a JSON-lines file stands in for a real database, and timeouts here use simulated seconds.

This is a starting point, sized to show the approach in an afternoon's read, not a finished product. In a real engagement I would build it against your actual stack, data and edge cases.

## Work with me

I'm Soham Umap, founder of [Narrator Systems](https://narrator.systems). I build practical AI agents and automation, and I'd be glad to take this further with your team, whether that means hardening this idea, building something adjacent, or a written review of where your product could improve.

- Website: [narrator.systems](https://narrator.systems)
- GitHub: [@Sohamumap](https://github.com/Sohamumap)
