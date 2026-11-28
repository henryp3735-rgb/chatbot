import streamlit as st
from google import genai
from google.genai import types

st.set_page_config(page_title="AI 대화 도우미", page_icon="💬")

# ---------- 비밀번호 ----------
PASSWORD = st.secrets.get("APP_PASSWORD", "pnumis")

if "authed" not in st.session_state:
    st.session_state.authed = False

if not st.session_state.authed:
    st.title("🔒 AI 대화 도우미")
    pw = st.text_input("비밀번호를 입력하세요", type="password")
    if st.button("접속"):
        if pw == PASSWORD:
            st.session_state.authed = True
            st.rerun()
        else:
            st.error("비밀번호가 올바르지 않습니다.")
    st.stop()

# ---------- 사이드바 ----------
with st.sidebar:
    st.header("⚙️ 설정")
    persona = st.selectbox("대화 스타일", ["친절한 도우미", "전문 튜터", "간결한 요약가"])
    if st.button("🗑️ 대화 초기화"):
        st.session_state.messages = []
        st.rerun()

SYSTEM = {
    "친절한 도우미": "당신은 친절한 한국어 AI 도우미입니다. 쉽고 따뜻하게 답하세요.",
    "전문 튜터": "당신은 대학생을 돕는 전문 튜터입니다. 단계별로 설명하고 예시를 드세요.",
    "간결한 요약가": "당신은 간결한 답변을 하는 도우미입니다. 3문장 이내로 핵심만 답하세요.",
}[persona]

# 앞의 모델이 안 되면 다음 모델을 자동으로 시도합니다
MODELS = ["gemini-4-hydrogen", "gemini-flash-latest", "gemini-2.5-flash", "gemini-2.0-flash"]

client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])

# ---------- 대화 ----------
st.title("💬 AI 대화 도우미")
st.caption("궁금한 것을 자유롭게 물어보세요.")

if "messages" not in st.session_state:
    st.session_state.messages = []

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])


def to_contents(messages):
    return [
        types.Content(
            role="user" if m["role"] == "user" else "model",
            parts=[types.Part(text=m["content"])],
        )
        for m in messages
    ]


def stream_reply():
    last_error = None
    for model in MODELS:
        got_text = False
        try:
            for chunk in client.models.generate_content_stream(
                model=model,
                contents=to_contents(st.session_state.messages),
                config=types.GenerateContentConfig(system_instruction=SYSTEM),
            ):
                if chunk.text:
                    got_text = True
                    yield chunk.text
            return
        except Exception as e:
            if got_text:
                raise
            last_error = e
    raise last_error


if prompt := st.chat_input("메시지를 입력하세요"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        try:
            reply = st.write_stream(stream_reply())
        except Exception as e:
            reply = "⚠️ 응답을 가져오지 못했습니다. 잠시 후 다시 시도해 주세요.\n\n`" + str(e)[:200] + "`"
            st.markdown(reply)
    st.session_state.messages.append({"role": "assistant", "content": reply})