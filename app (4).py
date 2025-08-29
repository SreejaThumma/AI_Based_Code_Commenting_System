import time
import streamlit as st
import google.generativeai as genai
from google.generativeai.types import HarmCategory, HarmBlockThreshold
import os
from dotenv import load_dotenv
import pygments.lexers
import re
import subprocess

# Load API Key
load_dotenv()
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

if not GOOGLE_API_KEY:
    st.error("⚠ API Key is missing! Set GOOGLE_API_KEY in your environment or .env file.")
    st.stop()

genai.configure(api_key=GOOGLE_API_KEY)

@st.cache_resource
def load_model(model_name):
    try:
        return genai.GenerativeModel(model_name)
    except Exception as e:
        st.error(f"⚠ Error loading model: {e}")
        return None

def detect_language(code):
    try:
        lexer = pygments.lexers.guess_lexer(code)
        return lexer.name.lower()
    except Exception:
        return "plaintext"

def extract_author_from_comments(code):
    pattern = r"(?i)(author|created by):?\s*([\w\s]+)"
    match = re.search(pattern, code)
    return match.group(2).strip() if match else None

def get_git_author():
    try:
        result = subprocess.check_output(["git", "log", "-1", "--format='%an'"])
        return result.decode("utf-8").strip().strip("'")
    except Exception:
        return None

def generate_prompt(code, style="Detailed"):
    style_instruction = "Keep comments brief." if style == "Minimal" else "Provide detailed comments."
    return f"""
    You are an AI code comment generator for multiple programming languages.
    - {style_instruction}
    - Validate the provided code snippet.
    - Identify the programming language.
    - Add logical section comments.
    - Add function/method documentation.
    - Suggest improvements and optimizations.
    - Identify syntax or logical errors.
    *Code Snippet:*
    \n{code}\n
    """

def get_gemini_response(model_name, code, config, style):
    model = load_model(model_name)
    prompt = generate_prompt(code, style)

    safety_settings = {
        HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_NONE,
    }

    try:
        response = model.generate_content(prompt, generation_config=config, safety_settings=safety_settings)
        return response.text
    except Exception as e:
        st.error(f"🚨 Error generating comments: {e}")
        return None

def initialize_streamlit():
    st.set_page_config(page_title="Code Comment Generator", layout="wide", page_icon="💻")
    st.header("📝 Code Comment Generator")
    st.warning("⚠ The output may not be perfect. Click 'Generate' again if needed.")

    with st.expander("ℹ How to Use"):
        st.write("🔹 Upload a code file or paste code. Select options and AI will generate comments!")

def generative_config():
    creative_control = st.radio("✨ Creativity Level:", ["Low", "High"], key="creative_control", horizontal=True)
    return {
        "temperature": 0.3 if creative_control == "Low" else 0.95,
        "max_output_tokens": 2048,
    }

def language_selection(default_language):
    languages = ["plaintext", "python", "javascript", "java", "c", "cpp", "ruby", "go", "php"]
    if default_language not in languages:
        default_language = "plaintext"
    return st.selectbox("🌐 Select Language (override if wrong):", languages, index=languages.index(default_language))

def get_extension(language):
    ext_map = {
        "python": ".py",
        "javascript": ".js",
        "java": ".java",
        "c": ".c",
        "cpp": ".cpp",
        "ruby": ".rb",
        "go": ".go",
        "php": ".php",
        "plaintext": ".txt",
    }
    return ext_map.get(language.lower(), ".txt")

def download_comments(content, language):
    ext = get_extension(language)
    filename = f"generated_comments{ext}"
    st.download_button(
        label=f"📥 Download Comments ({ext})",
        data=content,
        file_name=filename,
        mime="text/plain"
    )

def custom_footer():
    footer = """
    <div style="text-align:center; margin-top:50px;">
        🚀 Developed by <b>Thumma Sreeja & Vollala Pravalika</b> | Made with ❤️
    </div>
    """
    st.markdown(footer, unsafe_allow_html=True)

def main():
    initialize_streamlit()

    if "input_text_area" not in st.session_state:
        st.session_state["input_text_area"] = ""
    if "output_text" not in st.session_state:
        st.session_state["output_text"] = None
    if "history" not in st.session_state:
        st.session_state["history"] = []
    if "selected_language" not in st.session_state:
        st.session_state["selected_language"] = "plaintext"

    model_name = st.selectbox("🤖 Choose Gemini Model:", ["gemini-1.5-pro", "gemini-pro"])

    uploaded_file = st.file_uploader("📂 Upload Code File", type=["py", "js", "java", "cpp", "c", "php", "rb", "go", "txt"])
    if uploaded_file:
        code_input = uploaded_file.read().decode("utf-8")
        st.session_state["input_text_area"] = code_input
    else:
        code_input = st.text_area("✍ Or Enter your Code Snippet:", value=st.session_state["input_text_area"], key="input_text_area")

    config = generative_config()
    comment_style = st.radio("🛠 Comment Style:", ["Minimal", "Detailed"], horizontal=True, key="comment_style")

    if st.button("🚀 Generate Code Comments"):
        if not code_input.strip():
            st.warning("⚠ Please provide a valid code snippet or file!")
            return

        detected_language = detect_language(code_input)
        selected_language = language_selection(detected_language)
        st.session_state["selected_language"] = selected_language

        author_name = extract_author_from_comments(code_input) or get_git_author()

        my_bar = st.progress(0, text="⌛ Generating comments...")
        for percent in range(1, 101):
            time.sleep(0.01)
            my_bar.progress(percent, text="⌛ Generating comments...")
        my_bar.empty()

        response = get_gemini_response(model_name, code_input, config, comment_style)
        st.session_state["output_text"] = response
        if response:
            st.session_state["history"].append((code_input, response))

        if author_name:
            st.success(f"👤 *Detected Author:* `{author_name}`")

    if st.session_state["output_text"]:
        st.subheader("🔹 AI-Generated Comments:")
        st.code(st.session_state["output_text"], language=st.session_state["selected_language"])
        download_comments(st.session_state["output_text"], st.session_state["selected_language"])

    if st.session_state["history"]:
        with st.expander("🕑 View Past Generated Outputs"):
            for idx, (input_code, output_text) in enumerate(st.session_state["history"]):
                st.markdown(f"**📝 Attempt {idx+1}:**")
                st.code(output_text, language="plaintext")

    custom_footer()

if __name__ == "__main__":
    main()
