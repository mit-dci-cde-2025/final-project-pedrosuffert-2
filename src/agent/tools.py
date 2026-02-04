import streamlit as st

from src.models.wallet import DepositRequest
from src.services.cashu_service import CashuService

# Tool definitions for the LLM (OpenAI-compatible format for Groq)
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_balance",
            "description": "Check current wallet balance in satoshis.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_deposit",
            "description": "Generate a Lightning invoice to receive funds.",
            "parameters": {
                "type": "object",
                "properties": {
                    "amount_sats": {
                        "type": "integer",
                        "description": "Amount in satoshis to deposit",
                    }
                },
                "required": ["amount_sats"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_deposit_status",
            "description": "Check if pending deposit has been paid.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_payment",
            "description": "Prepare payment for a Lightning invoice. Requires user confirmation before executing.",
            "parameters": {
                "type": "object",
                "properties": {
                    "invoice_str": {
                        "type": "string",
                        "description": "The Lightning invoice (lnbc...) to pay",
                    }
                },
                "required": ["invoice_str"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "confirm_payment",
            "description": "Execute a pending payment after user confirms.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
]


class AgentTools:
    """Executes tools and manages wallet state."""

    def __init__(self, wallet: CashuService):
        self.wallet = wallet

    async def _refresh_balance(self):
        balance = await self.wallet.get_balance()
        st.session_state.balance_obj = balance
        return balance

    async def execute_tool(self, tool_name: str, args: dict) -> dict:
        try:
            match tool_name:
                case "get_balance":
                    balance = await self._refresh_balance()
                    return {
                        "status": "success",
                        "balance": balance.balance_sats,
                        "unit": "sats",
                        "msg": f"💰 Your balance is {balance.balance_sats} sats.",
                    }

                case "create_deposit":
                    amount = args.get("amount_sats", 10)
                    deposit: DepositRequest = await self.wallet.create_deposit(amount)
                    st.session_state.pending_deposit = {
                        "quote_id": deposit.quote_id,
                        "amount": deposit.amount_sats,
                        "invoice": deposit.invoice,
                    }
                    return {
                        "status": "created",
                        "invoice": deposit.invoice,
                        "amount": deposit.amount_sats,
                        "msg": (
                            f"✅ Invoice for {deposit.amount_sats} sats generated!\n\n"
                            "Scan the QR code or copy the invoice to deposit."
                        ),
                    }

                case "check_deposit_status":
                    pending = st.session_state.get("pending_deposit")
                    if not pending:
                        return {"status": "error", "msg": "⚠️ No pending deposit."}

                    success = await self.wallet.verify_deposit(
                        pending["quote_id"],
                        pending["amount"],
                    )

                    if success:
                        amount = pending["amount"]
                        st.session_state.pending_deposit = {}
                        balance = await self._refresh_balance()
                        return {
                            "status": "paid",
                            "amount_received": amount,
                            "new_balance": balance.balance_sats,
                            "msg": f"✅ Deposit confirmed! Received {amount} sats. New balance: {balance.balance_sats} sats.",
                        }
                    return {"status": "pending", "msg": "⏳ Payment not yet confirmed."}

                case "create_payment":
                    invoice = args.get("invoice_str")
                    if not invoice:
                        return {"status": "error", "msg": "⚠️ Invoice not provided."}

                    quote = await self.wallet.quote_payment(invoice)
                    if quote.get("status") != "quoted":
                        return {
                            "status": "error",
                            "msg": quote.get("msg", "Error quoting payment."),
                        }

                    total_needed = quote["total_needed_sats"]
                    balance = quote["balance_sats"]
                    if balance < total_needed:
                        return {
                            "status": "error",
                            "msg": (
                                f"❌ Insufficient balance. Need {total_needed} sats "
                                f"(invoice {quote['amount_sats']} + fee {quote['fee_reserve_sats']}), "
                                f"have {balance} sats."
                            ),
                        }

                    st.session_state.pending_payment = {
                        "invoice": invoice,
                        "amount_sats": quote["amount_sats"],
                        "fee_reserve_sats": quote["fee_reserve_sats"],
                        "total_needed_sats": total_needed,
                    }

                    return {
                        "status": "pending_confirmation",
                        "msg": (
                            f"⚠️ Confirm payment of {quote['amount_sats']} sats?\n"
                            f"🔸 Estimated fee: {quote['fee_reserve_sats']} sats\n"
                            f"🔹 Total needed: {total_needed} sats\n"
                            "Reply 'yes' to confirm."
                        ),
                    }

                case "confirm_payment":
                    pending = st.session_state.get("pending_payment")
                    if not pending:
                        return {
                            "status": "error",
                            "msg": "⚠️ No pending payment to confirm.",
                        }

                    invoice = pending.get("invoice")
                    result = await self.wallet.pay_invoice(invoice)
                    st.session_state.pending_payment = {}

                    # Refresh balance after payment attempt
                    balance = await self._refresh_balance()

                    status = "success" if result.success else "failed"
                    msg = (
                        f"✅ Payment of {result.amount_sats} sats completed.\n"
                        f"🔸 Estimated fee: {result.fee_reserve_sats} sats\n"
                        f"💰 New balance: {balance.balance_sats} sats"
                        if result.success
                        else f"❌ Failed: {result.message}"
                    )

                    response = {
                        "status": status,
                        "fee_reserve_sats": result.fee_reserve_sats,
                        "total_needed_sats": result.total_needed_sats,
                        "message": result.message,
                        "new_balance": balance.balance_sats,
                        "msg": msg,
                    }
                    if result.preimage:
                        response["preimage"] = result.preimage
                    return response

                case _:
                    return {"status": "error", "msg": f"Unknown tool: {tool_name}"}

        except Exception as e:
            return {"status": "error", "msg": f"☠️ Error: {e}"}
