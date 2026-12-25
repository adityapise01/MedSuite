import streamlit as st
import os
import sys
import io
import time
from dotenv import load_dotenv
from Agent import MedicalCodingAgent
from groq_implementation import GroqImplementation

# Load environment variables from .env file
load_dotenv()

# Check for API Key
if not os.getenv("GROQ_API_KEY"):
    st.error("GROQ_API_KEY is not set in the .env file. Please add it to continue.")
    st.stop()

st.set_page_config(page_title="MediSuite AI Agent", page_icon="🏥", layout="wide")
st.title("🏥 MediSuite AI Agent")
st.caption("Automating Medical Coding & Claim Generation")

# Initialize agent in session state
if "agent" not in st.session_state:
    st.session_state.agent = MedicalCodingAgent(llm=GroqImplementation())
    st.session_state.agent.current_state = "greeting"
    # Initial greeting
    greeting = "Hello! I'm your AI medical coding assistant. I can help you code patient diagnoses and procedures, then generate insurance claims. Would you like to:\n\n1️⃣ Start with guided mode (I'll help you step by step)\n2️⃣ Use summary mode (provide all information at once)\n3️⃣ Upload a PDF/JPG document (I'll extract information from your document)"
    st.session_state.agent.add_to_history("assistant", greeting)

# Display chat messages from history
for message in st.session_state.agent.conversation_history:
    if message["role"] == "system":
        continue
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Track if a document upload is requested
agent = st.session_state.agent
upload_enabled = any("3" in msg["content"] for msg in agent.conversation_history if msg["role"] == "user")

# Show file uploader if option 3 was selected
if upload_enabled:
    uploaded_file = st.file_uploader("Upload Medical Document", type=["pdf", "jpg", "jpeg", "png"])
    if uploaded_file and st.button("Process Document"):
        # Save file temporarily
        file_path = uploaded_file.name
        with open(file_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
            
        with st.chat_message("user"):
            st.markdown(f"[Uploaded file: {file_path}]")
            
        with st.spinner("Processing document..."):
            # Redirect stdout to capture prints
            old_stdout = sys.stdout
            sys.stdout = io.StringIO()
            
            try:
                agent.process_document(file_path)
            except Exception as e:
                agent.add_to_history("assistant", f"Sorry, I encountered an error: {str(e)}")
            
            sys.stdout = old_stdout
            st.rerun()

# Chat input
if prompt := st.chat_input("Type your message here..."):
    # Display user message
    with st.chat_message("user"):
        st.markdown(prompt)
    
    agent.add_to_history("user", prompt)
    
    # Process with Agent
    with st.spinner("Thinking..."):
        # Redirect stdout to capture prints that are not added to history
        old_stdout = sys.stdout
        sys.stdout = io.StringIO()
        
        try:
            if agent.current_state == "collecting_patient_info":
                agent.collect_patient_info(prompt)
            elif agent.current_state == "collecting_clinical_notes":
                agent.collect_clinical_notes(prompt)
            elif agent.current_state == "confirming_codes":
                agent.confirm_codes(prompt)
            elif agent.current_state == "reviewing_claim":
                agent.review_claim(prompt)
            elif agent.current_state == "post_claim_menu":
                agent.handle_post_claim_menu(prompt)
            elif agent.current_state == "collecting_summary":
                agent.collect_summary(prompt)
            elif agent.current_state == "code_lookup":
                agent.code_lookup(prompt)
            elif agent.current_state == "processing_document":
                agent.process_document(prompt)
            else:
                # Need to manually add user message to history for default handler as it does it internally
                # Wait, the other methods might or might not add to history. Let's let the agent handle it.
                if agent.current_state == "greeting":
                    agent.handle_default_conversation(prompt)
                else:
                    agent.handle_default_conversation(prompt)
        except Exception as e:
            agent.add_to_history("assistant", f"Sorry, I encountered an error: {str(e)}")
            
        sys.stdout = old_stdout
        st.rerun()

# Check if there are generated PDFs to download
pdf_files = [f for f in os.listdir('.') if f.endswith('.pdf') and 'claim' in f.lower()]
if pdf_files:
    pdf_files.sort(key=lambda x: os.path.getctime(x), reverse=True)
    newest_pdf = pdf_files[0]
    
    st.sidebar.success("PDF claim form generated!")
    with open(newest_pdf, "rb") as pdf_file:
        st.sidebar.download_button(
            label="Download Claim PDF",
            data=pdf_file,
            file_name=newest_pdf,
            mime="application/pdf"
        )

# Reset Button
if st.sidebar.button("Reset Conversation"):
    st.session_state.clear()
    st.rerun()
