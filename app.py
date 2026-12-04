import streamlit as st
from google import genai
from google.genai import types
from supabase import create_client
import base64, pypdf, os, re, io
from gtts import gTTS
from langdetect import detect

st.set_page_config(page_title="Anas AI", page_icon="logo.png", layout="wide", initial_sidebar_state="expanded")

@st.cache_resource
def init_clients():
    sb = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])
    ai = genai.Client(api_key=st.secrets.get("GEMINI_API_KEY", ""))
    return sb, ai

supabase, gemini_client = init_clients()

@st.cache_data
def get_avatar_b64():
    for fname in ["avatar_half.png", "avatar.png", "logo.png"]:
        if os.path.exists(fname):
            with open(fname, "rb") as f:
                return base64.b64encode(f.read()).decode()
    return ""

@st.cache_data
def extract_pdf_text(file_bytes):
    reader = pypdf.PdfReader(io.BytesIO(file_bytes))
    return "".join([p.extract_text() or "" for p in reader.pages])[:15000]

st.markdown("""
<style>
@import url('https://googleapis.com');
html, body, [class*="css"] { font-family: 'Cairo', sans-serif; }
.stApp { background: linear-gradient(180deg, #0b1120 0%, #060913 100%); color: #f1f5f9; }
[data-testid="stSidebar"] { background-color: #090e1a; border-right: 1px solid #1e293b; direction: rtl; text-align: right; }
#MainMenu, footer, [data-testid="stDecoration"] { display: none; }
[data-testid="stHeader"] { background-color: rgba(0,0,0,0); }
.brand-box { text-align: center; padding: 12px; border-radius: 12px; background: #111827; border: 1px solid #1f2937; margin-bottom: 15px; }
.brand-title { font-size: 22px; font-weight: 800; color: #38bdf8; margin: 0; }
.brand-sub { font-size: 12px; color: #94a3b8; margin-top: 4px; }
.main-header { text-align: center; font-size: 32px; font-weight: 800; color: #38bdf8; margin-bottom: 20px; }
[data-testid="stChatInput"] { border-radius: 14px !important; border: 1px solid #38bdf8 !important; background-color: #0f172a !important; direction: rtl; }
[data-testid="stChatMessage"] { background-color: #111827; border: 1px solid #1e293b; border-radius: 12px; padding: 16px; margin-bottom: 12px; direction: rtl; text-align: right; }
.study-card { background: linear-gradient(145deg, #111827, #0f172a); border: 1px solid #1e293b; border-right: 4px solid #38bdf8; border-radius: 12px; padding: 18px; margin-bottom: 15px; direction: rtl; text-align: right; }
.study-card h4 { color: #38bdf8; margin: 0 0 6px 0; font-size: 17px; }
.study-card p { color: #cbd5e1; margin: 0; font-size: 14px; }
.character-stage { display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 20px; background: radial-gradient(circle, #172554 0%, #090e1a 75%); border: 1px solid #1e293b; border-radius: 16px; margin-bottom: 15px; }
.character-frame { width: 280px; height: 320px; border-radius: 16px; overflow: hidden; border: 2px solid #334155; box-shadow: 0 10px 30px rgba(0,0,0,0.6); position: relative; background: #0f172a; }
.character-frame img { width: 100%; height: 100%; object-fit: cover; object-position: top center; transform-origin: bottom center; transition: transform 0.3s ease; }
.character-frame.talking { border-color: #38bdf8; box-shadow: 0 0 35px rgba(56, 189, 248, 0.45); }
.character-frame.talking img { animation: bodyGesture 1.1s infinite ease-in-out; }
@keyframes bodyGesture {
    0% { transform: scale(1) translateY(0px) rotate(0deg); }
    25% { transform: scale(1.03) translateY(-4px) rotate(-1.2deg); }
    50% { transform: scale(1.01) translateY(-1px) rotate(0.8deg); }
    75% { transform: scale(1.04) translateY(-5px) rotate(-0.6deg); }
    100% { transform: scale(1) translateY(0px) rotate(0deg); }
}
</style>
""", unsafe_allow_html=True)

for key, default in [
    ("messages", []), ("logged_in", False), ("user_email", ""),
    ("mode", "chat"), ("file_context", ""), ("uploaded_image", None),
    ("voice_last_reply", ""), ("read_audio_b64", None),
    ("study_answer", ""), ("is_talking", False)
]:
    if key not in st.session_state:
        if key == "messages":
            try:
                saved = supabase.table("messages").select("*").order("id", desc=True).limit(30).execute()
                st.session_state.messages = [{"role": r["role"], "content": r["content"]} for r in reversed(saved.data)]
            except Exception:
                st.session_state.messages = []
        else:
            st.session_state[key] = default

def is_valid_email(email):
    return bool(re.match(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$", email.strip()))

@st.cache_data(show_spinner=False)
def get_audio_b64_cached(text):
    clean_text = re.sub(r'[*#`_~>\[\]\(\)|-]', ' ', text)
    try: lang = detect(clean_text)
    except Exception: lang = "ar"
    supported = ["ar", "en", "fr", "es", "de", "tr", "it", "ru", "ja", "ko", "zh-cn"]
    tts = gTTS(text=clean_text, lang=lang if lang in supported else "ar")
    fp = io.BytesIO()
    tts.write_to_fp(fp)
    return base64.b64encode(fp.getvalue()).decode()

def ask_gemini_stream(contents, sys_instruction):
    last_error = ""
    for model_name in ["gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-3-flash-preview", "gemini-2.5-pro"]:
        try:
            response = gemini_client.models.generate_content_stream(model=model_name, contents=contents, config=types.GenerateContentConfig(system_instruction=sys_instruction))
            for chunk in response:
                if chunk.text: yield chunk.text
            return
        except Exception as e:
            last_error = str(e)
            continue
    try:
        for m in gemini_client.models.list():
            if "generateContent" in (m.supported_actions or []) and "flash" in m.name:
                response = gemini_client.models.generate_content_stream(model=m.name, contents=contents, config=types.GenerateContentConfig(system_instruction=sys_instruction))
                for chunk in response:
                    if chunk.text: yield chunk.text
                return
    except Exception as e:
        last_error = str(e)
    yield f"حدث خطأ في الاتصال: {last_error}"

def set_mode(new_mode):
    st.session_state.mode = new_mode
    st.session_state.is_talking = False

with st.sidebar:
    st.markdown("<div class='brand-box'><p class='brand-title'>ANAS AI</p><p class='brand-sub'>تطوير وبرمجة: أنس إبراهيم</p></div>", unsafe_allow_html=True)
    st.markdown("**أوضاع التشغيل**")
    st.button("المحادثة النصية (Chat)", use_container_width=True, on_click=set_mode, args=("chat",), type="primary" if st.session_state.mode == "chat" else "secondary")
    st.button("التحدث المباشر مع أنس (صوت)", use_container_width=True, on_click=set_mode, args=("voice",), type="primary" if st.session_state.mode == "voice" else "secondary")
    st.button("قسم الدراسة والبرمجة", use_container_width=True, on_click=set_mode, args=("study",), type="primary" if st.session_state.mode == "study" else "secondary")
    st.divider()
    st.markdown("**إدارة المحادثة**")
    if st.button("مسح الشات بالكامل", use_container_width=True):
        st.session_state.messages = []
        st.session_state.file_context = ""
        st.session_state.uploaded_image = None
        st.session_state.voice_last_reply = ""
        st.session_state.read_audio_b64 = None
        st.session_state.study_answer = ""
        try: supabase.table("messages").delete().neq("id", 0).execute()
        except Exception: pass
        st.rerun()
    st.divider()
    st.markdown("**المرفقات والملفات**")
    uploaded_file = st.file_uploader("Upload", type=["pdf", "png", "jpg", "jpeg"], label_visibility="collapsed")
    if uploaded_file:
        if uploaded_file.type == "application/pdf":
            st.session_state.file_context = extract_pdf_text(uploaded_file.getvalue())
            st.session_state.uploaded_image = None
            st.success("تم تحميل ملف PDF بنجاح")
        else:
            st.session_state.uploaded_image = types.Part.from_bytes(data=uploaded_file.getvalue(), mime_type=uploaded_file.type)
            st.session_state.file_context = ""
            st.success("تم إرفاق الصورة بنجاح")
    st.divider()
    st.markdown("**حساب المستخدم**")
    if not st.session_state.logged_in:
        auth_choice = st.radio("خيارات الحساب", ["تسجيل الدخول", "إنشاء حساب جديد"], horizontal=True, label_visibility="collapsed")
        with st.form("auth_form"):
            email_input = st.text_input("البريد الإلكتروني", placeholder="name@gmail.com")
            pass_input = st.text_input("كلمة المرور", type="password", placeholder="6 أحرف على الأقل")
            if st.form_submit_button("دخول" if auth_choice == "تسجيل الدخول" else "إنشاء حساب", use_container_width=True):
                if not is_valid_email(email_input) or len(pass_input) < 6:
                    st.error("تأكد من صحة البريد الإلكتروني وكلمة المرور.")
                else:
                    try:
                        if auth_choice == "تسجيل الدخول": supabase.auth.sign_in_with_password({"email": email_input, "password": pass_input})
                        else: supabase.auth.sign_up({"email": email_input, "password": pass_input})
                        st.session_state.logged_in = True
                        st.session_state.user_email = email_input
                        st.rerun()
                    except Exception: st.error("فشل التحقق من البيانات.")
    else:
        st.info(f"مسجل كـ: {st.session_state.user_email}")
        if st.button("تسجيل الخروج", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.user_email = ""
            st.rerun()
if st.session_state.mode == "chat":
    st.markdown("<h1 class='main-header'>المحادثة الذكية</h1>", unsafe_allow_html=True)
    for idx, msg in enumerate(st.session_state.messages):
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg["role"] == "assistant":
                if st.button("قراءة الإجابة", key=f"read_{idx}"):
                    with st.spinner("جاري تجهيز الصوت..."):
                        st.session_state.read_audio_b64 = get_audio_b64_cached(msg["content"])

    if st.session_state.read_audio_b64:
        st.markdown(f"<audio autoplay src='data:audio/mp3;base64,{st.session_state.read_audio_b64}'></audio>", unsafe_allow_html=True)

    if prompt := st.chat_input("اكتب رسالتك هنا..."):
        st.session_state.read_audio_b64 = None
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        try: supabase.table("messages").insert({"role": "user", "content": prompt}).execute()
        except Exception: pass

        sys_prompt = "أنت أنس (Anas AI)، مساعد ذكي ومفيد طوّرك المبرمج أنس إبراهيم. أجب بوضوح واحترافية وباللغة التي يتحدث بها المستخدم."
        if st.session_state.file_context:
            sys_prompt += f"\n\nمحتوى الملف المرفق:\n{st.session_state.file_context}"

        contents = [prompt]
        if st.session_state.uploaded_image:
            contents.append(st.session_state.uploaded_image)

        with st.chat_message("assistant"):
            full_reply = st.write_stream(ask_gemini_stream(contents, sys_prompt))

        st.session_state.messages.append({"role": "assistant", "content": full_reply})
        try: supabase.table("messages").insert({"role": "assistant", "content": full_reply}).execute()
        except Exception: pass
        st.rerun()

elif st.session_state.mode == "voice":
    st.markdown("<h1 class='main-header'>التحدث المباشر مع أنس</h1>", unsafe_allow_html=True)
    avatar_b64 = get_avatar_b64()
    talking_cls = "talking" if st.session_state.is_talking else ""
    img_tag = f"<img src='data:image/png;base64,{avatar_b64}'>" if avatar_b64 else "<h3 style='color:#38bdf8;text-align:center;margin-top:130px;'>ANAS AI</h3>"

    st.markdown(f"""
    <div class='character-stage'>
        <div class='character-frame {talking_cls}'>{img_tag}</div>
        <p style='color:#94a3b8; margin-top:12px;'>اضغط على الميكروفون بالأسفل وتحدث</p>
    </div>
    """, unsafe_allow_html=True)

    audio_val = st.audio_input("اضغط للتحدث بالميكروفون")
    if audio_val:
        with st.spinner("أنس يستمع ويفكر..."):
            audio_part = types.Part.from_bytes(data=audio_val.getvalue(), mime_type="audio/wav")
            sys_voice = "أنت أنس، تتحدث صوتياً بشكل مباشر وودود ومختصر. أجب مباشرة بدون رموز معقدة."
            reply_text = "".join(list(ask_gemini_stream([audio_part, "استمع لما قيل وأجب بشكل طبيعي ومختصر."], sys_voice)))
            st.session_state.voice_last_reply = reply_text
            st.session_state.is_talking = True
            b64_voice = get_audio_b64_cached(reply_text)
        st.markdown(f"<audio autoplay src='data:audio/mp3;base64,{b64_voice}'></audio>", unsafe_allow_html=True)
        st.success(reply_text)

elif st.session_state.mode == "study":
    st.markdown("<h1 class='main-header'>مركز الدراسة والبرمجة المتقدم</h1>", unsafe_allow_html=True)
    st.markdown("""
    <div class='study-card'>
        <h4>مساعد المذاكرة المخصص للمنهج</h4>
        <p>حدد المرحلة، الفصل الدراسي، ونوع التعليم للحصول على إجابة مقسمة إلى موجز وتفصيل مع أسئلة تدريبية.</p>
    </div>
    """, unsafe_allow_html=True)

    with st.form("study_form"):
        col1, col2, col3 = st.columns(3)
        with col1:
            grade = st.selectbox("الصف الدراسي / المرحلة", ["المرحلة الابتدائية", "المرحلة الإعدادية", "الأول الثانوي", "الثاني الثانوي", "الثالث الثانوي", "المرحلة الجامعية / برمجة"])
        with col2:
            term = st.selectbox("الفصل الدراسي (الترم)", ["الفصل الدراسي الأول", "الفصل الدراسي الثاني", "منهج كامل / عام"])
        with col3:
            edu_type = st.selectbox("نوع التعليم", ["تعليم عام", "تعليم أزهري", "لغات / دولي", "برمجة وتقنية"])

        study_q = st.text_area("اكتب سؤالك الدراسي أو اسم الدرس هنا (أو ارفع صورة/PDF من القائمة الجانبية):", height=120)
        submit_study = st.form_submit_button("إظهار الإجابة (موجز + تفصيل)", type="primary", use_container_width=True)

    if submit_study:
        if not study_q.strip() and not st.session_state.file_context and not st.session_state.uploaded_image:
            st.warning("يرجى كتابة سؤالك أو رفع ملف أولاً.")
        else:
            sys_study = f"أنت معلم خبير ومبرمج محترف في تطبيق Anas AI. المرحلة: {grade} | الفصل: {term} | نوع التعليم: {edu_type}. نظم إجابتك إلى: 1. الموجز السريع 2. الشرح التفصيلي 3. أسئلة تدريبية مع إجاباتها."
            if st.session_state.file_context:
                sys_study += f"\n\nاعتمد على المحتوى المرفق:\n{st.session_state.file_context}"
            contents = [study_q if study_q.strip() else "اشرح المحتوى المرفق وقدم ملخصاً وأسئلة عليه."]
            if st.session_state.uploaded_image:
                contents.append(st.session_state.uploaded_image)
            st.markdown("---")
            st.session_state.study_answer = st.write_stream(ask_gemini_stream(contents, sys_study))
    elif st.session_state.study_answer:
        st.markdown("---")
        st.markdown(st.session_state.study_answer)

    if st.button("حفظ الجدول الدراسي"):
        if st.session_state.study_answer:
            st.success("تم حفظ الدرس في جلستك الحالية بنجاح!")
        else:
            st.info("قم بتوليد شرح لدرس أولاً ليتم حفظه.")
