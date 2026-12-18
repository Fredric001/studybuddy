import sys, os, json, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import streamlit as st

try:
    from shule_ai.tutor import ShuleTutor
    from shule_ai.subjects import KCPE_SUBJECTS, KCSE_SUBJECTS, ALL_SUBJECTS
    from shule_ai.offline import answer_question, practice_questions, revision_tips
    HAS_SHULE = True
except ImportError:
    HAS_SHULE = False


def _get_api_key():
    """Gemini key from Streamlit secrets or env. Free at aistudio.google.com"""
    try:
        import streamlit as st
        k = (st.secrets.get("GOOGLE_API_KEY")
             or st.secrets.get("GEMINI_API_KEY"))
        if k:
            return k
    except Exception:
        pass
    return (os.environ.get("GOOGLE_API_KEY")
            or os.environ.get("GEMINI_API_KEY", ""))


def _call_gemini(system: str, user: str, api_key: str) -> str:
    """Call Gemini REST API directly — no SDK needed. Free tier works."""
    _BASE = "https://generativelanguage.googleapis.com"
    models = ["gemini-3.5-flash-lite", "gemini-3.8-flash"]  # the 1.5 and 2.0 models were shut down by Google
    payload = {
        "system_instruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": user}]}],
        "generationConfig": {"maxOutputTokens": 800, "temperature": 0.3},
    }
    last_err = ""
    for model in models:
        url = f"{_BASE}/v1beta/models/{model}:generateContent"
        req = urllib.request.Request(
            url, data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json", "x-goog-api-key": api_key}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                data = json.loads(r.read())
            return data["candidates"][0]["content"]["parts"][0]["text"]
        except urllib.error.HTTPError as e:
            last_err = f"HTTP {e.code}"
            if e.code in (400, 404):
                continue   # try next model
            raise
        except Exception as e:
            last_err = str(e)
            continue
    raise RuntimeError(f"All Gemini models failed. Last error: {last_err}")


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Lilita+One&family=Nunito:wght@400;600;700;800;900&display=swap');

:root {
  --ink: #2D3047;
  --ink-soft: #565B78;
  --bg: #FFFCF5;
  --surface: #FFFFFF;
  --surface-muted: #FFF7E8;
  --border: #EFE7D8;
  --border-strong: #DED2BC;
  --coral: #FF6B6B;
  --coral-hover: #FF8585;
  --coral-deep: #C23333;
  --coral-soft: #FFE9E9;
  --coral-text: #B02A2A;
  --yellow: #FFD93D;
  --yellow-soft: #FFF3C4;
  --gold-text: #8A5A00;
  --teal: #4ECDC4;
  --teal-deep: #1C756B;
  --teal-soft: #D9F5F2;
  --teal-text: #14665E;
  --danger-soft: #FDECEC;
  --font-heading: "Lilita One", "Arial Rounded MT Bold", ui-rounded, system-ui, sans-serif;
  --font-body: "Nunito", ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
}

html, body, [class*="css"], .stApp {
  font-family: var(--font-body);
  color: var(--ink);
}
.stApp { background: var(--bg); }
[data-testid="stHeader"] { background: var(--bg); }
.block-container {
  padding-top: 1.4rem;
  padding-bottom: 7.5rem;
  max-width: 900px;
}
h1, h2, h3, h4 { font-family: var(--font-heading) !important; color: var(--ink) !important; letter-spacing: 0.3px; }
p, li, label, span, div { font-family: var(--font-body); }
a { color: var(--teal-deep); font-weight: 700; }
a:hover { color: var(--coral-deep); }

/* Hero */
.study-buddy-hero {
  position: relative;
  overflow: hidden;
  background: linear-gradient(135deg, var(--coral-soft) 0%, var(--surface) 46%, var(--teal-soft) 100%);
  border: 2px solid var(--border-strong);
  border-radius: 26px;
  padding: 1.4rem 1.5rem 1.3rem;
  box-shadow: 0 4px 0 rgba(45, 48, 71, 0.08);
  margin-top: 0.75rem;
  margin-bottom: 1rem;
}
.study-buddy-hero::after {
  content: "";
  position: absolute;
  width: 9rem;
  height: 9rem;
  border-radius: 50%;
  background: var(--yellow);
  opacity: 0.28;
  right: -2.6rem;
  top: -3.2rem;
}
.study-buddy-brand-row { display: flex; align-items: center; gap: 0.85rem; position: relative; z-index: 1; }
.study-buddy-logo {
  width: 3.4rem; height: 3.4rem; flex-shrink: 0;
  display: flex; align-items: center; justify-content: center;
  font-size: 1.8rem;
  background: var(--coral);
  border: 2px solid var(--ink);
  border-radius: 18px;
  box-shadow: 0 3px 0 var(--ink);
}
.study-buddy-hero h1 { font-size: 2.1rem; margin: 0; line-height: 1.05; }
.study-buddy-tagline { margin: 0.15rem 0 0; color: var(--ink-soft); font-weight: 700; font-size: 0.98rem; }
.study-buddy-chips { display: flex; flex-wrap: wrap; gap: 0.45rem; margin-top: 1rem; position: relative; z-index: 1; }
.study-buddy-chip {
  border-radius: 999px;
  padding: 0.26rem 0.72rem;
  font-size: 0.78rem;
  font-weight: 800;
  border: 1.5px solid var(--ink);
  color: var(--ink);
}
.chip-coral { background: var(--coral); }
.chip-yellow { background: var(--yellow); }
.chip-teal { background: var(--teal); }

/* Offline banner */
.study-buddy-note {
  background: var(--yellow-soft);
  border: 2px solid var(--border-strong);
  border-left: 7px solid var(--yellow);
  border-radius: 16px;
  padding: 0.85rem 1rem;
  color: var(--ink);
  font-size: 0.95rem;
  line-height: 1.5;
  margin: 0.4rem 0 0.9rem;
}

/* Section labels */
.study-buddy-section-label {
  font-family: var(--font-heading) !important;
  color: var(--ink);
  font-size: 1.02rem;
  margin: 0.7rem 0 0.35rem;
  display: flex;
  align-items: center;
  gap: 0.45rem;
}
.study-buddy-section-label::before {
  content: "";
  width: 0.6rem; height: 0.6rem;
  border-radius: 50%;
  background: var(--coral);
  display: inline-block;
}

/* Start cards */
.study-buddy-steps {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0.75rem;
  margin: 0.8rem 0 0.4rem;
}
.study-buddy-step {
  background: var(--surface);
  border: 2px solid var(--border);
  border-radius: 18px;
  padding: 0.85rem 0.9rem;
  box-shadow: 0 2px 0 rgba(45, 48, 71, 0.05);
}
.study-buddy-step-badge {
  width: 1.9rem; height: 1.9rem;
  display: flex; align-items: center; justify-content: center;
  border-radius: 50%;
  border: 1.5px solid var(--ink);
  font-weight: 900;
  color: var(--ink);
  margin-bottom: 0.45rem;
}
.step-coral { background: var(--coral); }
.step-yellow { background: var(--yellow); }
.step-teal { background: var(--teal); }
.study-buddy-step strong { display: block; font-size: 0.92rem; color: var(--ink); margin-bottom: 0.15rem; }
.study-buddy-step small { display: block; color: var(--ink-soft); font-size: 0.82rem; line-height: 1.4; }

/* Sidebar */
[data-testid="stSidebar"] {
  background: var(--surface);
  border-right: 2px solid var(--border);
}
[data-testid="stSidebar"] > div:first-child { padding: 1.05rem 0.95rem 1.5rem; }
.study-buddy-side-brand {
  display: flex; align-items: center; gap: 0.55rem;
  padding: 0.5rem 0.6rem 0.8rem;
  border-bottom: 2px dashed var(--border);
  margin-bottom: 0.5rem;
}
.study-buddy-side-dot {
  width: 1.45rem; height: 1.45rem; border-radius: 8px;
  background: var(--coral);
  border: 1.5px solid var(--ink);
  box-shadow: 0 2px 0 var(--ink);
  flex-shrink: 0;
  display: flex; align-items: center; justify-content: center;
  font-size: 0.85rem;
}
.study-buddy-side-brand strong {
  font-family: var(--font-heading);
  font-size: 1.25rem;
  color: var(--ink);
  display: block;
  line-height: 1.05;
}
.study-buddy-side-brand small { display: block; color: var(--ink-soft); font-weight: 700; font-size: 0.75rem; }
[data-testid="stSidebar"] h3,
[data-testid="stSidebar"] h2 { font-size: 1.05rem !important; margin-bottom: 0.35rem; }
[data-testid="stSidebar"] hr { border-color: var(--border); margin: 0.8rem 0; }

/* Inputs */
[data-testid="stTextInput"] input {
  background: var(--surface);
  color: var(--ink);
  border: 2px solid var(--border-strong);
  border-radius: 12px;
  font-family: var(--font-body);
  font-size: 0.92rem;
}
[data-testid="stTextInput"] input:focus {
  border-color: var(--teal-deep);
  box-shadow: 0 0 0 2px var(--teal-soft);
}
[data-testid="stTextInput"] label p { color: var(--ink); font-weight: 700; font-size: 0.86rem; }
[data-baseweb="select"] > div {
  background: var(--surface) !important;
  border: 2px solid var(--border-strong) !important;
  border-radius: 12px !important;
  color: var(--ink) !important;
  min-height: 2.6rem;
  font-weight: 700;
}
[data-baseweb="popover"] [role="option"] { font-family: var(--font-body); }

/* Radio chips in sidebar */
[data-testid="stSidebar"] div[role="radiogroup"] {
  display: flex;
  flex-wrap: wrap;
  gap: 0.35rem;
  margin: 0.15rem 0 0.45rem;
}
[data-testid="stSidebar"] div[role="radiogroup"] > label {
  background: var(--surface-muted);
  border: 2px solid var(--border);
  border-radius: 999px;
  padding: 0.24rem 0.62rem;
  margin: 0;
  transition: background 0.12s ease, border-color 0.12s ease;
}
[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) {
  background: var(--teal-soft);
  border-color: var(--teal-deep);
}
[data-testid="stSidebar"] div[role="radiogroup"] > label p { font-weight: 800; font-size: 0.86rem; color: var(--ink); }

/* Buttons */
div.stButton > button {
  width: 100%;
  border-radius: 999px;
  border: 2px solid var(--ink);
  background: var(--surface);
  color: var(--ink);
  font-family: var(--font-body);
  font-weight: 800;
  font-size: 0.95rem;
  padding: 0.55rem 1rem;
  min-height: 2.8rem;
  box-shadow: 0 2px 0 rgba(45, 48, 71, 0.18);
  transition: transform 0.12s ease, background 0.12s ease, box-shadow 0.12s ease;
}
div.stButton > button:hover {
  background: var(--surface-muted);
  border-color: var(--ink);
  color: var(--ink);
  transform: translateY(-1px);
}
div.stButton > button:active {
  transform: translateY(1px);
  box-shadow: none;
}
div.stButton > button:focus-visible {
  outline: 3px solid var(--teal-deep);
  outline-offset: 2px;
}
div.stButton > button p { font-weight: 800; }

/* Quick action buttons: coral / yellow / teal */
.st-key-practice_btn div.stButton > button {
  background: var(--coral);
  border-radius: 18px;
  min-height: 3.6rem;
  font-size: 1rem;
  box-shadow: 0 3px 0 var(--ink);
}
.st-key-practice_btn div.stButton > button:hover { background: var(--coral-hover); }
.st-key-explain_btn div.stButton > button {
  background: var(--yellow);
  border-radius: 18px;
  min-height: 3.6rem;
  font-size: 1rem;
  box-shadow: 0 3px 0 var(--ink);
}
.st-key-explain_btn div.stButton > button:hover { background: #FFE66B; }
.st-key-tips_btn div.stButton > button {
  background: var(--teal);
  border-radius: 18px;
  min-height: 3.6rem;
  font-size: 1rem;
  box-shadow: 0 3px 0 var(--ink);
}
.st-key-tips_btn div.stButton > button:hover { background: #6FDAD2; }
.st-key-new_session div.stButton > button {
  background: var(--yellow);
  border-radius: 14px;
  min-height: 2.6rem;
}
.st-key-new_session div.stButton > button:hover { background: #FFE66B; }

/* Quick actions single row */
.study-buddy-quick-actions [data-testid="stHorizontalBlock"] {
  flex-wrap: nowrap !important;
  gap: 0.5rem !important;
}
.study-buddy-quick-actions div.stButton > button {
  font-size: 0.85rem;
  padding: 0.45rem 0.6rem;
  min-height: 2.6rem;
}

/* Alerts */
[data-testid="stAlert"] {
  border-radius: 16px;
  border: 2px solid var(--border-strong);
  background: var(--yellow-soft);
  color: var(--ink);
}
[data-testid="stAlert"] p, [data-testid="stAlert"] li { color: var(--ink) !important; }
[data-testid="stAlert"]:has([data-testid*="Success"]) {
  background: var(--teal-soft);
  border-color: var(--teal-deep);
}
[data-testid="stAlert"]:has([data-testid*="Error"]) {
  background: var(--danger-soft);
  border-color: #F0B6B6;
}

/* Chat messages */
[data-testid="stChatMessage"] {
  background: var(--surface);
  border: 2px solid var(--border);
  border-radius: 20px;
  padding: 0.85rem 1rem;
  margin-bottom: 0.65rem;
  box-shadow: 0 2px 0 rgba(45, 48, 71, 0.05);
}
[data-testid="stChatMessage"]:has([data-testid*="AvatarUser"]),
[data-testid="stChatMessage"]:has(img[alt*="user" i]) {
  background: var(--coral-soft);
  border-color: #FFC9C9;
}
[data-testid="stChatMessage"] h1,
[data-testid="stChatMessage"] h2,
[data-testid="stChatMessage"] h3 { font-size: 1.15rem !important; margin-top: 0.2rem; }
[data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li { line-height: 1.6; }

/* Chat input */
[data-testid="stBottom"] > div { background: var(--bg); }
[data-testid="stChatInput"] > div {
  background: var(--surface);
  border: 2px solid var(--ink);
  border-radius: 24px;
  box-shadow: 0 3px 0 rgba(45, 48, 71, 0.12);
}
[data-testid="stChatInput"] textarea {
  color: var(--ink);
  font-family: var(--font-body);
  font-size: 1rem;
}
[data-testid="stChatInput"] button { color: var(--ink); }
[data-testid="stChatInput"] button:hover { background: var(--teal-soft); }

/* Footer */
.study-buddy-footer {
  text-align: center;
  color: var(--ink-soft);
  font-size: 0.8rem;
  font-weight: 700;
  padding: 0.5rem 0 0.3rem;
}
.study-buddy-footer a { color: var(--teal-deep); }

@media (max-width: 640px) {
  .block-container { padding-top: 1rem; }
  .study-buddy-hero { padding: 1.1rem 1rem 1rem; border-radius: 22px; }
  .study-buddy-hero h1 { font-size: 1.75rem; }
  .study-buddy-logo { width: 2.9rem; height: 2.9rem; font-size: 1.5rem; }
  .study-buddy-steps { grid-template-columns: 1fr; }
}
</style>
"""


st.set_page_config(page_title="Study Buddy", page_icon="📚", layout="centered")
st.markdown(CSS, unsafe_allow_html=True)

if not HAS_SHULE:
    st.error("Study Buddy is temporarily unavailable. Please try again shortly.")
    st.stop()

api_key = _get_api_key()

SYSTEM = """You are Study Buddy, a friendly AI tutor for Kenya students preparing for KCPE and KCSE.
Rules:
1. Never just give the answer — explain the concept first, then show the solution
2. Use the KICD Kenya curriculum as your frame of reference
3. For Kiswahili questions or when asked in Kiswahili, respond bilingually (EN + SW)
4. Keep language simple and age-appropriate (primary and secondary school level)
5. For maths and sciences, always show step-by-step working
6. Encourage students — be warm and supportive
7. Stay strictly within the Kenya curriculum
8. Do not do assignments or exams for students — teach the method"""

with st.sidebar:
    st.markdown(
        '<div class="study-buddy-side-brand">'
        '<span class="study-buddy-side-dot">📚</span>'
        '<div><strong>Study Buddy</strong><small>Study settings</small></div>'
        '</div>',
        unsafe_allow_html=True,
    )
    if not api_key:
        st.info("📚 Offline study mode is on. Live AI answers need a free Gemini key.")
        st.markdown(
            "**To turn on the AI tutor (optional, free):**\n\n"
            "1. Go to [aistudio.google.com](https://aistudio.google.com)\n"
            "2. Sign in with Google\n"
            "3. Click **Get API key**\n"
            "4. Paste it below"
        )
        api_key = st.text_input("Google AI / Gemini key (optional):",
                                 type="password",
                                 placeholder="AIza...",
                                 help="Free at aistudio.google.com. Never stored or logged here.")

    st.divider()
    level    = st.radio("Exam level:", ["KCPE", "KCSE"], horizontal=True)
    subjects = KCPE_SUBJECTS if level == "KCPE" else KCSE_SUBJECTS
    subject  = st.selectbox("Subject:", ["(All subjects)"] + list(subjects.keys()))
    language = st.radio("Language:", ["English", "Kiswahili"], horizontal=True)
    if st.button("🔄 New session", key="new_session", use_container_width=True):
        for k in ["messages"]: st.session_state.pop(k, None)
        st.rerun()

    st.divider()
    st.markdown('<p class="study-buddy-section-label">Quick actions</p>', unsafe_allow_html=True)
    if st.button("📝 Practice questions", key="practice_btn", use_container_width=True):
        subj = subject if subject != "(All subjects)" else "Mathematics"
        if not api_key:
            st.session_state.messages.append(("assistant", practice_questions(level, subj, subjects)))
        else:
            with st.spinner("Generating questions..."):
                try:
                    ans = _call_gemini(SYSTEM,
                        f"Generate 5 {level} practice questions on {subj}, mixed topics. "
                        f"Number them. Then provide full worked solutions with mark allocation.",
                        api_key)
                    st.session_state.messages.append(("assistant", ans))
                except Exception:
                    st.error("Could not generate questions. Please check your API key.")

    if st.button("💡 Explain concept", key="explain_btn", use_container_width=True):
        st.session_state.messages.append(("assistant",
            "Sure! Type the concept below, e.g. *photosynthesis* or *quadratic equations*."))

    if st.button("📖 Revision tips", key="tips_btn", use_container_width=True):
        subj_label = subject if subject != "(All subjects)" else "all KCSE subjects"
        if not api_key:
            st.session_state.messages.append(("assistant", revision_tips(level, subject, subjects)))
        else:
            with st.spinner("Thinking..."):
                try:
                    tips = _call_gemini(SYSTEM,
                        f"Give 5 targeted revision tips for {subj_label} {level} in Kenya.",
                        api_key)
                    st.session_state.messages.append(("assistant", tips))
                except Exception:
                    st.error("Could not load tips. Please try again.")

st.markdown(
    '<div class="study-buddy-hero">'
    '<div class="study-buddy-brand-row">'
    '<div class="study-buddy-logo" aria-hidden="true">📚</div>'
    '<div><h1>Study Buddy</h1>'
    '<p class="study-buddy-tagline">Msaidizi wako wa masomo · Your AI study companion</p></div>'
    '</div>'
    '<div class="study-buddy-chips">'
    '<span class="study-buddy-chip chip-coral">KCPE</span>'
    '<span class="study-buddy-chip chip-yellow">KCSE</span>'
    '<span class="study-buddy-chip chip-teal">English + Kiswahili</span>'
    '</div>'
    '</div>',
    unsafe_allow_html=True,
)

if not api_key:
    st.markdown(
        '<div class="study-buddy-note"><strong>Offline study mode is on.</strong> '
        'You can use revision tips and maths practice without a key. '
        'Add a free Google AI key in the sidebar for full AI tutor answers.</div>',
        unsafe_allow_html=True,
    )

if "messages" not in st.session_state:
    st.session_state.messages = []


for role, msg in st.session_state.get("messages", [])[-10:]:
    with st.chat_message(role):
        st.markdown(msg)

user_input = st.chat_input("Uliza swali · Ask a question...")
if user_input:
    st.session_state.messages.append(("user", user_input))
    with st.chat_message("user"):
        st.markdown(user_input)
    with st.chat_message("assistant"):
        if not api_key:
            answer = answer_question(level, subject, language, user_input, subjects)
        else:
            with st.spinner("Nafikiri... · Thinking..."):
                try:
                    lang_note = " Respond bilingually in English and Kiswahili." if language == "Kiswahili" else ""
                    subj_note = f" Subject: {subject}." if subject != "(All subjects)" else ""
                    answer = _call_gemini(SYSTEM,
                        f"[{level}]{subj_note}{lang_note}\n\n{user_input}",
                        api_key)
                except urllib.error.HTTPError as e:
                    if e.code == 400:
                        answer = "That question couldn't be processed. Please try rephrasing it."
                    elif e.code == 403:
                        answer = "API key not recognised. Please check your key in the sidebar."
                    elif e.code == 429:
                        answer = "Too many requests — please wait a moment and try again."
                    else:
                        answer = "Something went wrong. Please try again."
                except Exception:
                    answer = "Something went wrong. Please try again — if it continues, contact contact@aikungfu.dev"
        st.markdown(answer)
    st.session_state.messages.append(("assistant", answer))

