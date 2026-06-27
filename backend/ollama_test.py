"""End-to-end agent test against the REAL Ollama brain (uses .env settings)."""
import asyncio

from cyberjarvis.brain.provider import provider_status
from cyberjarvis.agent.loop import Session


async def emit(event):
    t = event.get("type")
    if t == "tool_started":
        print(f"  -> tool: {event['tool']}")
    elif t == "tool_result":
        print(f"  <- ok={event['result'].get('ok')}")
    elif t == "confirm_request":
        print(f"  ?? confirm: {event['action']} {event['args']}")
    elif t == "assistant_final":
        print(f"  JARVIS: {event['text']}")


async def auto_confirm(action, args, reason):
    print(f"  (auto-approving {action})")
    return True


async def main():
    print("provider status:", provider_status(refresh=True))
    s = Session()
    print("active provider:", s.provider.name, "\n")
    for msg in ["Check my security status", "Why is port 4444 dangerous?"]:
        print(f"USER: {msg}")
        await s.run_turn(msg, emit, auto_confirm, turn_id="t1")
        print()


if __name__ == "__main__":
    asyncio.run(main())
