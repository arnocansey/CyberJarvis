"""Quick end-to-end smoke test of the agent loop with the mock brain."""
import asyncio
import json
import os

os.environ.setdefault("CYBERJARVIS_PROVIDER", "mock")
os.environ.setdefault("CYBERJARVIS_DEMO", "1")

from cyberjarvis.agent.loop import Session


async def emit(event):
    t = event.get("type")
    if t == "tool_started":
        print(f"  -> tool: {event['tool']}")
    elif t == "tool_result":
        ok = event["result"].get("ok")
        print(f"  <- result ok={ok}")
    elif t == "confirm_request":
        print(f"  ?? confirm: {event['action']} {event['args']} | {event['reason']}")
    elif t == "assistant_final":
        print(f"  JARVIS: {event['text']}")


async def auto_confirm(action, args, reason):
    print(f"  (auto-approving {action})")
    return True


async def main():
    s = Session()
    print(f"provider = {s.provider.name}\n")

    for msg in ["Check my security status", "Why is port 4444 dangerous?", "Terminate the suspicious process 4567"]:
        print(f"USER: {msg}")
        await s.run_turn(msg, emit, auto_confirm, turn_id="t1")
        print()

    from cyberjarvis import audit
    print("AUDIT LOG:")
    for e in audit.recent(5):
        print("  ", json.dumps(e))


if __name__ == "__main__":
    asyncio.run(main())
