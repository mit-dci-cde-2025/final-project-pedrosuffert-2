import asyncio

import streamlit as st

from src.ui.components import render_chat_history, render_sidebar
from src.ui.state import ensure_wallet_loaded, init_state

st.set_page_config(page_title="Cashu AI Agent", page_icon="⚡", layout="centered")


async def main():
    init_state()
    await ensure_wallet_loaded()

    render_sidebar()

    st.title("⚡ Crypto-Native AI Agent")
    st.caption("Ask me to deposit, check balance, or pay invoices.")
    render_chat_history(st.session_state.messages)

    if prompt := st.chat_input("How can I help?"):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                new_msgs = await st.session_state.agent.run_turn(
                    st.session_state.messages
                )

            for msg in new_msgs:
                if msg.get("role") == "assistant" and msg.get("content"):
                    st.markdown(msg["content"])
                st.session_state.messages.append(msg)

            if any(m.get("role") == "tool" or m.get("tool_calls") for m in new_msgs):
                st.rerun()


if __name__ == "__main__":
    asyncio.run(main())
