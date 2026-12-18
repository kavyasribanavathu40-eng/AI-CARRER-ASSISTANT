import requests
import streamlit as st


API_URL = "http://localhost:8000"

st.set_page_config(
    page_title="AI Career Copilot",
    page_icon="AC",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp { background: #f6f8fc; }
    section[data-testid="stSidebar"] { background: #111827; }
    section[data-testid="stSidebar"] * { color: #e5e7eb !important; }
    .metric-card { background: white; border: 1px solid #e5e7eb; border-radius: 14px; padding: 18px; }
    .hero { background: linear-gradient(135deg, #172554 0%, #4338ca 100%); color: white; border-radius: 18px; padding: 28px; }
    .hero h1, .hero p { color: white; }
    .status { color: #16a34a; font-weight: 700; }
    </style>
    """,
    unsafe_allow_html=True,
)

if "resume_text" not in st.session_state:
    st.session_state.resume_text = ""
if "job_text" not in st.session_state:
    st.session_state.job_text = ""
if "resume_analysis" not in st.session_state:
    st.session_state.resume_analysis = None
if "job_analysis" not in st.session_state:
    st.session_state.job_analysis = None
if "match" not in st.session_state:
    st.session_state.match = None
if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = []
if "interview" not in st.session_state:
    st.session_state.interview = None


def post(path: str, payload: dict) -> dict:
    try:
        response = requests.post(f"{API_URL}{path}", json=payload, timeout=120)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as exc:
        detail = ""
        if getattr(exc, "response", None) is not None:
            try:
                detail = exc.response.json().get("detail", "")
            except ValueError:
                pass
        st.error(detail or "Unable to connect to the backend. Start FastAPI on port 8000.")
        return {}


with st.sidebar:
    st.markdown("## AI Career Copilot")
    page = st.radio(
        "Navigation",
        ["Dashboard", "Resume Analyzer", "Job Matcher", "Skill Gap", "Learning Roadmap",
         "AI Career Chat", "Interview Simulator", "Settings"],
        label_visibility="collapsed",
    )
    st.divider()
    try:
        health = requests.get(f"{API_URL}/api/models", timeout=3).json()
        if health.get("active_model"):
            st.success(f"Model: {health['active_model']}")
        else:
            st.warning("Ollama model unavailable")
    except requests.RequestException:
        st.warning("Backend offline")

if page == "Dashboard":
    st.markdown(
        '<div class="hero"><h1>AI Career Copilot</h1>'
        '<p>Your local-first workspace for resume analysis, role matching, and interview preparation.</p></div>',
        unsafe_allow_html=True,
    )
    st.write("")
    c1, c2, c3, c4 = st.columns(4)
    ats = calculate_ats if False else None
    c1.metric("Resume", "Uploaded" if st.session_state.resume_text else "Not uploaded")
    c2.metric("Target Job", "Added" if st.session_state.job_text else "Not added")
    c3.metric("Skill Match", f"{st.session_state.match['match_percentage']}%" if st.session_state.match else "—")
    c4.metric("Interview", "Started" if st.session_state.interview else "Not started")
    st.subheader("Recommended next action")
    if not st.session_state.resume_text:
        st.info("Upload and analyze your resume.")
    elif not st.session_state.job_text:
        st.info("Add a target job description.")
    elif not st.session_state.match:
        st.info("Run a resume-to-job match.")
    else:
        st.info("Generate a learning roadmap and begin your first practice task.")

elif page == "Resume Analyzer":
    st.title("Resume Analyzer")
    uploaded = st.file_uploader("Upload resume", type=["pdf", "docx", "txt"])
    if uploaded and st.button("Upload and extract"):
        try:
            response = requests.post(
                f"{API_URL}/api/resume/upload",
                files={"file": (uploaded.name, uploaded.getvalue(), uploaded.type)},
                timeout=120,
            )
            response.raise_for_status()
            result = response.json()
            st.session_state.resume_text = result["text"]
            st.success(f"Extracted {result['character_count']} characters.")
        except requests.RequestException as exc:
            st.error("The resume could not be uploaded. Check that the backend is running.")

    if st.session_state.resume_text:
        st.text_area("Extracted resume text", st.session_state.resume_text, height=220)
        if st.button("Analyze resume"):
            st.session_state.resume_analysis = post("/api/resume/analyze", {"text": st.session_state.resume_text})

    if st.session_state.resume_analysis:
        analysis = st.session_state.resume_analysis
        c1, c2, c3 = st.columns(3)
        c1.write("**Skills**")
        c1.write(", ".join(analysis["skills"]) or "No known skills detected")
        c2.write("**Frameworks**")
        c2.write(", ".join(analysis["frameworks"]) or "None detected")
        c3.write("**Databases**")
        c3.write(", ".join(analysis["databases"]) or "None detected")

elif page == "Job Matcher":
    st.title("Job Matcher")
    title = st.text_input("Target role")
    job_text = st.text_area("Paste job description", height=220)
    if st.button("Analyze job") and job_text:
        st.session_state.job_text = job_text
        st.session_state.job_analysis = post("/api/job/analyze", {"text": job_text, "title": title})
    if st.session_state.job_analysis:
        analysis = st.session_state.job_analysis
        st.subheader("Required skills")
        st.write(", ".join(analysis["required_skills"]) or "No known skills detected")
        st.subheader("Experience requirements")
        st.write("\n".join(analysis["experience_requirements"]) or "No explicit experience requirement detected.")

    if st.session_state.resume_text and st.session_state.job_text:
        if st.button("Compare resume and job"):
            payload = {"resume_text": st.session_state.resume_text, "job_text": st.session_state.job_text}
            st.session_state.match = post("/api/match", payload)
            st.session_state.ats = post("/api/ats-score", payload)
        if st.session_state.match:
            match = st.session_state.match
            st.metric("AI-estimated ATS compatibility", f"{st.session_state.ats['score']}%")
            m1, m2, m3 = st.columns(3)
            m1.metric("Matched", len(match["matched"]))
            m2.metric("Partial", len(match["partial"]))
            m3.metric("Missing", len(match["missing"]))
            st.progress(match["match_percentage"] / 100)
            st.caption("This is an estimate, not the exact behavior of a real ATS.")

elif page == "Skill Gap":
    st.title("Skill Gap")
    if st.session_state.resume_text and st.session_state.job_text:
        gap = post("/api/skill-gap", {
            "resume_text": st.session_state.resume_text,
            "job_text": st.session_state.job_text,
        })
        if gap:
            for label, key in (("Strong", "strong"), ("Needs improvement", "needs_improvement"), ("Missing", "missing")):
                st.subheader(label)
                items = gap[key]
                if items:
                    for item in items:
                        st.write(f"**{item['skill']}** — {item['priority']}: {item['reason']}")
                else:
                    st.caption("None detected.")
    else:
        st.info("Upload a resume and add a job description first.")

elif page == "Learning Roadmap":
    st.title("Personalized Learning Roadmap")
    role = st.text_input("Target role", "AI Engineer")
    if st.button("Generate roadmap"):
        if st.session_state.resume_text and st.session_state.job_text:
            roadmap = post("/api/roadmap", {
                "resume_text": st.session_state.resume_text,
                "job_text": st.session_state.job_text,
            })
            for item in roadmap.get("roadmap", []):
                with st.expander(f"Week {item['week']} — {item['topic']}", expanded=item["week"] == 1):
                    st.write(f"**What to learn:** {item['what_to_learn']}")
                    st.write(f"**Why it matters:** {item['why_it_matters']}")
                    st.write(f"**Practice task:** {item['practice_task']}")
                    st.write(f"**Mini project:** {item['mini_project']}")
                    st.write(f"**Expected outcome:** {item['expected_outcome']}")
        else:
            st.info("Upload a resume and add a job description first.")

elif page == "AI Career Chat":
    st.title("AI Career Chat")
    for message in st.session_state.chat_messages:
        with st.chat_message(message["role"]):
            st.write(message["content"])
    question = st.chat_input("Ask about skills, resume improvements, or your next step")
    if question:
        st.session_state.chat_messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.write(question)
        response = post("/api/chat", {
            "message": question,
            "resume_text": st.session_state.resume_text,
            "job_text": st.session_state.job_text,
        })
        answer = response.get("answer", "The AI assistant could not answer this request.")
        st.session_state.chat_messages.append({"role": "assistant", "content": answer})
        with st.chat_message("assistant"):
            st.write(answer)
            if response.get("source") == "uploaded_career_knowledge":
                st.caption("Answered using uploaded career knowledge.")

elif page == "Interview Simulator":
    st.title("Interview Simulator")
    c1, c2, c3 = st.columns(3)
    role = c1.text_input("Target role", "AI Engineer")
    interview_type = c2.selectbox("Interview type", ["HR", "Technical", "Behavioral", "Role-specific"])
    difficulty = c3.selectbox("Difficulty", ["Easy", "Medium", "Hard"])
    if st.button("Start interview"):
        st.session_state.interview = post("/api/interview/start", {
            "role": role,
            "interview_type": interview_type,
            "difficulty": difficulty,
        })
    if st.session_state.interview:
        st.subheader("Interview question")
        st.write(st.session_state.interview["question"])
        answer = st.text_area("Your answer")
        if st.button("Submit answer"):
            evaluation = post("/api/interview/answer", {
                "question": st.session_state.interview["question"],
                "answer": answer,
            })
            if evaluation:
                st.metric("Interview answer score", evaluation.get("score", "—"))
                st.write("**Strengths:**", evaluation.get("strengths", []))
                st.write("**Weaknesses:**", evaluation.get("weaknesses", []))
                st.write("**Improved answer:**")
                st.write(evaluation.get("improved_answer", ""))
                st.write("**Follow-up:**", evaluation.get("follow_up_question", ""))

elif page == "Settings":
    st.title("Settings")
    st.subheader("Career Knowledge RAG")
    rag_file = st.file_uploader("Upload career knowledge", type=["pdf", "docx", "txt"], key="rag_upload")
    if rag_file and st.button("Add to career knowledge"):
        try:
            response = requests.post(
                f"{API_URL}/api/rag/upload",
                files={"file": (rag_file.name, rag_file.getvalue(), rag_file.type)},
                timeout=120,
            )
            response.raise_for_status()
            st.success(f"Ingested {response.json()['chunk_count']} text chunks.")
        except requests.RequestException:
            st.error("The career document could not be ingested.")
    st.divider()
    st.subheader("Local AI")
    try:
        models = requests.get(f"{API_URL}/api/models", timeout=3).json()
        st.write("**Ollama status:**", "Available" if models["available"] else "Unavailable")
        st.write("**Active model:**", models["active_model"] or "None")
        st.write("**Installed models:**")
        st.write(", ".join(models["models"]) or "No models detected")
    except requests.RequestException:
        st.error("Cannot connect to the FastAPI backend.")
