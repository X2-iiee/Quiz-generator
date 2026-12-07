import os
import json
import streamlit as st
from groq import Groq
from dotenv import load_dotenv

# Load environment variables from .env file if present
load_dotenv()

# Page configuration
st.set_page_config(page_title="AI Quiz Generator", page_icon="🧠", layout="centered")

st.title("🧠 AI Quiz Generator")
st.write("Generate custom multiple-choice quizzes on any topic using Groq's fast AI models.")

# Sidebar for API Key & Settings
with st.sidebar:
    st.header("⚙️ Configuration")
    api_key = st.text_input(
        "Groq API Key",
        value=os.getenv("GROQ_API_KEY", ""),
        type="password",
        help="Get a free API key at https://console.groq.com/keys",
    )
    model_choice = st.selectbox(
        "Select Free Model",
        options=[
            "llama-3.1-8b-instant",
            "llama-3.3-70b-versatile",
            "openai/gpt-oss-20b",
        ],
        index=0,
    )

# Initialize session state variables
if "quiz_data" not in st.session_state:
    st.session_state.quiz_data = None
if "submitted" not in st.session_state:
    st.session_state.submitted = False


def generate_quiz(client: Groq, topic: str, difficulty: str, num_questions: int, model: str):
    """Calls Groq API to generate a structured JSON quiz."""
    prompt = f"""
    Generate a {difficulty} level multiple-choice quiz about "{topic}" with exactly {num_questions} questions.
    Return ONLY a valid JSON object matching this exact schema:
    {{
        "questions": [
            {{
                "question": "The question text",
                "options": ["Option A", "Option B", "Option C", "Option D"],
                "answer": "The exact string matching the correct option from the options list",
                "explanation": "A brief 1-2 sentence explanation of why the answer is correct."
            }}
        ]
    }}
    """

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": "You are a helpful quiz generator that strictly outputs valid JSON.",
            },
            {"role": "user", "content": prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0.5,
    )

    return json.loads(response.choices[0].message.content)


# Quiz Input Form
with st.form("quiz_settings_form"):
    topic = st.text_input("Quiz Topic", placeholder="e.g., Python Programming, World War II, Solar System")
    col1, col2 = st.columns(2)
    with col1:
        difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"])
    with col2:
        num_questions = st.slider("Number of Questions", min_value=3, max_value=10, value=5)

    generate_btn = st.form_submit_button("Generate Quiz 🚀", use_container_width=True)

# Handle Quiz Generation
if generate_btn:
    if not api_key:
        st.error("Please enter your Groq API Key in the sidebar first.")
    elif not topic.strip():
        st.warning("Please enter a topic for your quiz.")
    else:
        with st.spinner("Generating your quiz..."):
            try:
                client = Groq(api_key=api_key)
                st.session_state.quiz_data = generate_quiz(
                    client, topic, difficulty, num_questions, model_choice
                )
                st.session_state.submitted = False
            except Exception as e:
                st.error(f"Error generating quiz: {e}")

# Display the Generated Quiz
if st.session_state.quiz_data and "questions" in st.session_state.quiz_data:
    st.divider()
    questions = st.session_state.quiz_data["questions"]
    user_answers = {}

    with st.form("take_quiz_form"):
        for idx, q in enumerate(questions):
            st.subheader(f"Q{idx + 1}. {q['question']}")
            user_answers[idx] = st.radio(
                "Choose an answer:",
                options=q["options"],
                key=f"q_{idx}",
                index=None,
                label_visibility="collapsed",
            )
            st.write("")

        submit_quiz = st.form_submit_button("Submit Answers ✅", use_container_width=True)

    if submit_quiz:
        st.session_state.submitted = True

    # Grade and Show Results
    if st.session_state.submitted:
        score = 0
        st.divider()
        st.header("📊 Results")

        for idx, q in enumerate(questions):
            selected = user_answers.get(idx)
            correct = q["answer"]

            if selected == correct:
                score += 1
                st.success(f"**Q{idx + 1}: Correct!** ({correct})")
            else:
                st.error(f"**Q{idx + 1}: Incorrect.** Your answer: `{selected or 'None'}` | Correct answer: `{correct}`")

            st.caption(f"💡 {q.get('explanation', '')}")

        percentage = round((score / len(questions)) * 100)
        st.metric(label="Final Score", value=f"{score} / {len(questions)}", delta=f"{percentage}%")