import sys
import os
import streamlit as st

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.main import ConversationEngine

st.set_page_config(page_title="Simple RAG Chatbot", page_icon="💬")

def init_session():
    if "engine" not in st.session_state:
        st.session_state.engine = ConversationEngine()
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "session_active" not in st.session_state:
        st.session_state.session_active = True

def main():
    st.title("💬 Simple RAG Chatbot")
    st.caption("Ask questions about your documents and URLs")

    init_session()

    with st.sidebar:
        st.header("Controls")
        if st.button("Reset Chat"):
            st.session_state.engine.reset()
            st.session_state.messages = []
            st.session_state.session_active = True
            st.rerun()
        
        st.divider()
        if st.button("Run Data Pipeline"):
            from scripts.run_pipeline import run
            with st.spinner("Ingesting data..."):
                try:
                    run()
                    st.success("Pipeline complete!")
                except Exception as e:
                    st.error(f"Error: {e}")

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if st.session_state.session_active:
        if prompt := st.chat_input("What is your question?"):
            st.chat_message("user").markdown(prompt)
            st.session_state.messages.append({"role": "user", "content": prompt})

            with st.spinner("Thinking..."):
                answer, session_ended = st.session_state.engine.chat(prompt)
            
            with st.chat_message("assistant"):
                st.markdown(answer)
            
            st.session_state.messages.append({"role": "assistant", "content": answer})

            if session_ended:
                st.session_state.session_active = False
                st.info("Session ended. Reset the chat to start over.")
                st.rerun()
    else:
        st.info("Session ended. Click 'Reset Chat' in the sidebar to start a new conversation.")

if __name__ == "__main__":
    main()
