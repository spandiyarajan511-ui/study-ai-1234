
import streamlit as st
import os
import time
from dotenv import load_dotenv
from google import genai
from pypdf import PdfReader

# ---------------------------------
# 1. CONFIGURATION
# ---------------------------------

load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")

st.set_page_config(
    page_title="AI Study Buddy",
    page_icon="📚",
    layout="wide"
)

# ---------------------------------
# 2. DESIGN
# ---------------------------------

st.markdown("""
<style>
.stApp {
    background-color: #111827;
}
.title {
    text-align: center;
    color: #60a5fa;
    font-size: 40px;
    font-weight: bold;
}
.subtitle {
    text-align: center;
    color: #cbd5e1;
    font-size: 18px;
}
.stButton button {
    background-color: #2563eb;
    color: white;
    border-radius: 10px;
    width: 100%;
    height: 48px;
    font-weight: bold;
}
</style>
""", unsafe_allow_html=True)

st.markdown(
    '<div class="title">📚 AI Study Buddy</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">Transform your study notes into smart revision materials!</div>',
    unsafe_allow_html=True
)

st.divider()

# ---------------------------------
# 3. SIDEBAR
# ---------------------------------

with st.sidebar:
    st.header("📖 About")
    st.write("AI Study Buddy helps students prepare for exams.")

    st.write("**Features:**")
    st.write("- Notes summarization")
    st.write("- MCQ generation")
    st.write("- Answer keys")
    st.write("- Key term explanations")

    st.info("Powered by Google Gemini AI")

# ---------------------------------
# 4. NOTES INPUT
# ---------------------------------

st.subheader("📝 Enter Your Study Notes")

input_method = st.radio(
    "Choose your input method:",
    ["Paste Notes", "Upload PDF"],
    horizontal=True
)

notes = ""

if input_method == "Paste Notes":

    notes = st.text_area(
        "Paste your chapter or study notes here:",
        height=220,
        placeholder="Enter your study notes here..."
    )

else:

    uploaded_file = st.file_uploader(
        "Upload your PDF file",
        type=["pdf"]
    )

    if uploaded_file:

        try:
            reader = PdfReader(uploaded_file)

            notes = "\n".join(
                page.extract_text() or ""
                for page in reader.pages
            )

            if notes.strip():
                st.success("PDF uploaded successfully!")
                st.write(f"Extracted {len(notes)} characters.")
            else:
                st.warning(
                    "No readable text found. "
                    "Your PDF may contain scanned images."
                )

        except Exception as e:
            st.error(f"PDF reading error: {e}")

# ---------------------------------
# 5. GEMINI AI FUNCTION
# ---------------------------------

def generate_study_materials(notes):

    client = genai.Client(api_key=API_KEY)

    prompt = f"""
You are an expert AI study assistant.

Analyze the study notes below.

STUDY NOTES:
{notes}

Create a revision pack with exactly these sections:

## 1. Quick Summary
- Write 5 to 6 important bullet points.
- Use simple language.

## 2. Multiple Choice Questions
Create exactly 5 questions.

Each question must contain:
- One question.
- Four options: A, B, C and D.
- Correct answer.
- Short explanation.

## 3. Important Key Terms
Choose exactly 3 important terms.

Explain each term in simple language.
Give an example where possible.

RULES:
- Use only information supported by the notes.
- Do not invent facts.
- Make questions suitable for students.
- Use Markdown formatting.
"""

    # First try Flash-Lite, then standard Flash.
    models = [
        "gemini-3.5-flash-lite",
        "gemini-3.8-flash"
    ]

    errors = []

    for model in models:

        for attempt in range(3):

            try:
                response = client.models.generate_content(
                    model=model,
                    contents=prompt
                )

                if response.text:
                    return response.text, model

                raise ValueError("Gemini returned an empty response.")

            except Exception as e:

                error_message = str(e)
                errors.append(f"{model}: {error_message}")

                # Retry temporary overload and rate-limit errors.
                temporary_error = (
                    "503" in error_message
                    or "UNAVAILABLE" in error_message.upper()
                    or "429" in error_message
                    or "RESOURCE_EXHAUSTED" in error_message.upper()
                )

                if temporary_error and attempt < 2:
                    wait_time = 2 ** (attempt + 1)
                    time.sleep(wait_time)
                    continue

                # Try the next model if this one fails.
                break

    raise RuntimeError(
        "All available model attempts failed.\n\n"
        + "\n".join(errors[-4:])
    )

# ---------------------------------
# 6. GENERATE BUTTON
# ---------------------------------

st.write("")

if st.button("🚀 Generate Study Materials"):

    if not API_KEY:
        st.error(
            "Gemini API key not found. "
            "Please check your .env file."
        )

    elif not notes.strip():
        st.warning("Please enter your notes or upload a PDF.")

    elif len(notes) > 100000:
        st.warning(
            "Your notes are too long. "
            "Please use a smaller chapter."
        )

    else:

        try:

            with st.spinner(
                "🤖 AI is preparing your study materials..."
            ):

                result, selected_model = generate_study_materials(
                    notes[:80000]
                )

                st.session_state["study_result"] = result
                st.session_state["source_notes"] = notes
                st.session_state["selected_model"] = selected_model

        except Exception as e:

            st.error(
                "Gemini could not generate your revision pack."
            )

            st.code(str(e))

            st.warning(
                "Please try again later if Google's servers "
                "are temporarily unavailable."
            )

# ---------------------------------
# 7. DISPLAY RESULTS
# ---------------------------------

if "study_result" in st.session_state:

    st.divider()

    st.success("🎉 Your Study Revision Pack is Ready!")

    st.caption(
        "Generated using: "
        + st.session_state["selected_model"]
    )

    result = st.session_state["study_result"]

    tab1, tab2 = st.tabs(
        ["📚 Study Materials", "📄 Original Notes"]
    )

    with tab1:

        st.markdown(result)

        st.download_button(
            label="⬇️ Download Revision Pack",
            data=result,
            file_name="AI_Study_Revision_Pack.md",
            mime="text/markdown"
        )

    with tab2:

        st.text_area(
            "Your Original Notes",
            value=st.session_state["source_notes"],
            height=300
        )

    st.divider()

    st.caption(
        "AI Study Buddy | Python + Streamlit + Gemini AI"
    )