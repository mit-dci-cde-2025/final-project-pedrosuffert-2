import streamlit as st

from src.agent.core import CryptoNativeAgent
from src.agent.tools import AgentTools
from src.services.cashu_service import CashuService
from src.services.llm_service import LLMService


def init_state():
    """Initialize session state (services and UI state)."""
    if "wallet_service" not in st.session_state:
        st.session_state.wallet_service = CashuService()
        st.session_state.llm_service = LLMService()
        st.session_state.agent_tools = AgentTools(st.session_state.wallet_service)
        st.session_state.agent = CryptoNativeAgent(
            st.session_state.llm_service,
            st.session_state.agent_tools,
        )
        st.session_state.messages = []
        st.session_state.balance_obj = None
        st.session_state.pending_deposit = {}
        st.session_state.pending_payment = {}
        st.session_state.wallet_initialized = False


async def ensure_wallet_loaded():
    """Load wallet and balance on first run."""
    if st.session_state.wallet_initialized:
        return

    try:
        balance = await st.session_state.wallet_service.get_balance()
        st.session_state.balance_obj = balance
        st.session_state.wallet_initialized = True
    except Exception as e:
        st.error(f"Wallet initialization failed: {e}")
