import json

from src.agent.tools import TOOLS, AgentTools
from src.services.llm_service import LLMService

SYSTEM_PROMPT = """
You are a Crypto-Native AI Agent that holds its own Bitcoin/Cashu funds.
You hold your own keys and money (Bitcoin/Cashu).

AVAILABLE ACTIONS:
- get_balance: Check current wallet balance
- create_deposit: Generate Lightning invoice to receive sats
- check_deposit_status: Verify if deposit was paid
- create_payment: Prepare payment for a Lightning invoice (requires user confirmation)
- confirm_payment: Execute pending payment

RULES:
- For deposits: call 'create_deposit', then wait. When user says they paid, call 'check_deposit_status'.
- For payments: call 'create_payment' FIRST to show the amount. WAIT for user to confirm (say "yes"). Only call 'confirm_payment' AFTER user explicitly confirms. NEVER call both create_payment and confirm_payment in the same turn.
- Always be professional and concise.
"""


class CryptoNativeAgent:
    def __init__(self, llm: LLMService, tools: AgentTools):
        self.llm = llm
        self.tools = tools

    async def run_turn(self, history: list[dict]) -> list[dict]:
        """Process one conversation turn."""
        # Keep last 2 user/assistant messages for context
        context = [
            m
            for m in history
            if m.get("role") in ["user", "assistant"] and m.get("content")
        ][-2:]

        messages = [{"role": "system", "content": SYSTEM_PROMPT}] + context

        try:
            response = self.llm.get_completion(messages, TOOLS)
        except Exception as e:
            return [{"role": "assistant", "content": f"Error: {e}"}]

        if not response.get("tool_calls"):
            return [response]

        # Handle tool calls
        new_messages = [response]
        rendered = []

        for tc in response["tool_calls"]:
            result = await self.tools.execute_tool(
                tc["name"], json.loads(tc["arguments"])
            )

            new_messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc["id"],
                    "name": tc["name"],
                    "content": json.dumps(result),
                }
            )

            if msg := result.get("msg"):
                rendered.append(msg)

        new_messages.append(
            {
                "role": "assistant",
                "content": "\n\n".join(rendered) if rendered else "✅ Done.",
            }
        )

        return new_messages
