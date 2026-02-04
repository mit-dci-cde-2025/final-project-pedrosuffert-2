import io

import qrcode
import streamlit as st

from config import settings
from src.models.wallet import WalletBalance


def render_sidebar():
    with st.sidebar:
        st.title("⚡ Cashu AI Agent")

        balance: WalletBalance | None = st.session_state.get("balance_obj")
        if balance:
            st.metric("Balance", f"{balance.balance_sats} sats")
        else:
            st.warning("Loading wallet...")

        pending = st.session_state.get("pending_deposit")
        if pending:
            st.info(f"⏳ Pending deposit: {pending['amount']} sats")
            st.code(pending["invoice"], language="text")
            try:
                qr = qrcode.make(pending["invoice"])
                buf = io.BytesIO()
                qr.save(buf, format="PNG")
                st.image(buf.getvalue(), caption="Scan to pay", width=235)
            except Exception:
                pass  # QR rendering is non-critical

        st.divider()
        st.markdown("**Try asking:**")
        st.caption("• Deposit 100 sats")
        st.caption("• What's my balance?")
        st.caption("• Pay this invoice: lnbc...")

        if settings.DEBUG_MODE:
            st.divider()
            st.caption(f"🔧 {settings.MODEL_NAME}")
            st.caption(f"🏦 {settings.MINT_URL}")


def render_chat_history(messages: list[dict]):
    """Render chat messages. All messages are standardized dicts."""
    for msg in messages:
        role = msg.get("role")
        content = msg.get("content")
        if role in ["user", "assistant"] and content:
            with st.chat_message(role):
                st.markdown(content)
