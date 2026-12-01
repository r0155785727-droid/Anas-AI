import streamlit as st
from google import genai
from google.genai import types
from supabase import create_client
import base64, pypdf, asyncio, edge_tts, os, re, time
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
    ("mode", "chat"), ("file_context", ""), ("voice_last_reply", ""),
    ("show_voice_text", False), ("read_audio_b64", None),
    ("study_answer", ""), ("quiz_content", "")
]:
    if key not in st.session_state:
        if key == "messages":
            try:
                saved = supabase.table("messages").select("*").order("id").execute()
                st.session_state.messages = [{"role": r["role"], "content": r["content"]} for r in saved.data]
            except Exception:
                st.session_state.messages = []
        else:
            st.session_state[key] = default

def is_valid_email(email):
    return bool(re.match(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$", email.strip()))

def get_voice_for_lang(text):
    try: lang = detect(text)
    except Exception: lang = "ar"
    voices = {"ar": "ar-EG-ShakirNeural", "en": "en-US-GuyNeural", "fr": "fr-FR-HenriNeural", "es": "es-ES-AlvaroNeural", "de": "de-DE-ConradNeural", "it": "it-IT-DiegoNeural", "tr": "tr-TR-AhmetNeural", "ru": "ru-RU-DmitryNeural", "ja": "ja-JP-KeitaNeural", "ko": "ko-KR-InJoonNeural", "zh-cn": "zh-CN-YunxiNeural"}
    return voices.get(lang, "ar-EG-ShakirNeural")

async def synthesize_audio(text, filename="speech.mp3"):
    clean_text = re.sub(r'[*#`_~>\[\]\(\)|-]', ' ', text)
    await edge_tts.Communicate(clean_text, get_voice_for_lang(clean_text)).save(filename)

def extract_markdown_tables(text):
    lines = text.split("\n")
    tables, current = [], []
    for line in lines:
        if "|" in line and line.strip().startswith("|"): current.append(line)
        else:
            if len(current) >= 2: tables.append("\n".join(current))
            current = []
    if len(current) >= 2: tables.append("\n".join(current))
    return tables

def ask_gemini_stream(contents, sys_instruction):
    models = ["gemini-3.8-flash-lite", "gemini-3.8-flash", "gemini-3.8-pro"]
    for attempt in range(2):
        for model_name in models:
            try:
                response = gemini_client.models.generate_content_stream(model=model_name, contents=contents, config=types.GenerateContentConfig(system_instruction=sys_instruction))
                for chunk in response:
                    if chunk.text: yield chunk.text
                return
            except Exception:
                continue
        time.sleep(1.0)
    yield "الخادم مشغول حالياً، يرجى المحاولة مرة أخرى."

def ask_gemini_direct(contents, sys_instruction):
    models = ["gemini-3.8-flash-lite", "gemini-3.8-flash", "gemini-3.8-pro"]
    for attempt in range(2):
        for model_name in models:
            try:
                res = gemini_client.models.generate_content(model=model_name, contents=contents, config=types.GenerateContentConfig(system_instruction=sys_instruction))
                return res.text
            except Exception:
                continue
        time.sleep(1.0)
    return "الخادم مشغول حالياً، يرجى المحاولة مرة أخرى."
with st.sidebar:
    st.markdown("<div class='brand-box'><p class='brand-title'>ANAS AI</p><p class='brand-sub'>تطوير وبرمجة: أنس إبراهيم</p></div>", unsafe_allow_html=True)
    st.markdown("**أوضاع التشغيل**")
    if st.button("المحادثة النصية (Chat)", use_container_width=True, type="primary" if st.session_state.mode == "chat" else "secondary"):
        st.session_state.mode = "chat"
        st.rerun()
    if st.button("التحدث المباشر مع أنس (صوت)", use_container_width=True, type="primary" if st.session_state.mode == "voice" else "secondary"):
        st.session_state.mode = "voice"
        st.rerun()
    if st.button("قسم الدراسة والبرمجة", use_container_width=True, type="primary" if st.session_state.mode == "study" else "secondary"):
        st.session_state.mode = "study"
        st.rerun()

    st.divider()
    st.markdown("**إدارة المحادثة**")
    if st.button("مسح الشات بالكامل", use_container_width=True):
        st.session_state.messages = []
        st.session_state.file_context = ""
        st.session_state.voice_last_reply = ""
        st.session_state.read_audio_b64 = None
        st.session_state.study_answer = ""
        st.session_state.quiz_content = ""
        try: supabase.table("messages").delete().neq("id", 0).execute()
        except Exception: pass
        st.rerun()

    st.divider()
    st.markdown("**المرفقات والملفات**")
    uploaded_file = st.file_uploader("رفع ملف PDF أو صورة", type=["pdf", "png", "jpg", "jpeg"], label_visibility="collapsed")
    if uploaded_file:
        if uploaded_file.type == "application/pdf":
            st.session_state.file_context = "".join([p.extract_text() or "" for p in pypdf.PdfReader(uploaded_file).pages])[:15000]
            st.success("تم تحميل ملف PDF بنجاح")
        else:
            st.image(uploaded_file, use_container_width=True)
            st.success("تم تحميل الصورة بنجاح")

    st.divider()
    st.markdown("**حساب المستخدم**")
    if not st.session_state.logged_in:
        auth_mode = st.radio("اختر العملية", ["تسجيل الدخول", "إنشاء حساب جديد"], horizontal=True, label_visibility="collapsed")
        with st.form("auth_form"):
            email_in = st.text_input("البريد الإلكتروني", placeholder="name@gmail.com")
            pass_in = st.text_input("كلمة المرور", type="password", placeholder="6 أحرف على الأقل")
            submit_btn = st.form_submit_button("دخول" if auth_mode == "تسجيل الدخول" else "إنشاء حساب", use_container_width=True)
            if submit_btn:
                if not is_valid_email(email_in) or len(pass_in) < 6:
                    st.error("تأكد من كتابة بريد إلكتروني صحيح وكلمة مرور 6 أحرف فأكثر.")
                else:
                    try:
                        if auth_mode == "إنشاء حساب جديد":
                            res = supabase.auth.sign_up({"email": email_in.strip(), "password": pass_in})
                            if res.user: st.success("تم إنشاء الحساب! افتح بريدك الإلكتروني واضغط على رابط التفعيل.")
                        else:
                            res = supabase.auth.sign_in_with_password({"email": email_in.strip(), "password": pass_in})
                            if res.user:
                                st.session_state.logged_in = True
                                st.session_state.user_email = res.user.email
                                st.rerun()
                    except Exception:
                        st.error("الإيميل غير مسجل أو غير مفعل، أو كلمة المرور غير صحيحة.")
    else:
        st.info(f"الحساب: {st.session_state.user_email}")
        if st.button("تسجيل الخروج", use_container_width=True):
            try: supabase.auth.sign_out()
            except Exception: pass
            st.session_state.logged_in = False
            st.session_state.user_email = ""
            st.rerun()

BASE_SYSTEM_PROMPT = (
    "أنت Anas AI، مساعد ذكي وصديق مقرب للمستخدم طورك أنس إبراهيم. "
    "قواعد الرد الإلزامية:\n"
    "1. اللغة: اكتشف لغة المستخدم تلقائياً ورد بنفس لغته ولهجته فوراً (مصري، إنجليزي، فرنسي، إلخ).\n"
    "2. الإيجاز والدقة: اجعل إجاباتك موجزة ومباشرة في الدردشة العامة، بينما في الأسئلة الدراسية والمعلوماتية قدم شرحاً دقيقاً ومنظماً.\n"
    "3. الجداول التلقائية: أي بيانات تحتوي على مقارنات، خطوات، مواعيد، أو تصنيفات، اعرضها تلقائياً في شكل جدول Markdown منظم دون انتظار طلب المستخدم."
)

if st.session_state.mode == "chat":
    st.markdown("<h2 style='text-align:right; color:#38bdf8; margin-bottom:10px;'>المحادثة الذكية</h2>", unsafe_allow_html=True)
    if st.session_state.read_audio_b64:
        st.audio(base64.b64decode(st.session_state.read_audio_b64), format="audio/mp3", autoplay=True)
        st.session_state.read_audio_b64 = None

    for idx, msg in enumerate(st.session_state.messages):
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg["role"] == "assistant":
                tables = extract_markdown_tables(msg["content"])
                col_read, col_tbl, col_empty = st.columns([1, 1, 3])
                with col_read:
                    if st.button("قراءة الإجابة", key=f"read_{idx}"):
                        asyncio.run(synthesize_audio(msg["content"], "read_msg.mp3"))
                        with open("read_msg.mp3", "rb") as f:
                            st.session_state.read_audio_b64 = base64.b64encode(f.read()).decode()
                        st.rerun()
                if tables:
                    with col_tbl:
                        st.download_button(label="حفظ الجدول", data="\n\n".join(tables), file_name=f"AnasAI_Table_{idx+1}.md", mime="text/markdown", key=f"tbl_{idx}")

    if prompt := st.chat_input("اكتب رسالتك هنا..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        try: supabase.table("messages").insert({"role": "user", "content": prompt}).execute()
        except Exception: pass
        with st.chat_message("user"): st.markdown(prompt)
        with st.chat_message("assistant"):
            sys_prompt = BASE_SYSTEM_PROMPT + (f"\n\nاعتمد على محتوى الملف التالي:\n{st.session_state.file_context}" if st.session_state.file_context else "")
            contents = [prompt]
            if uploaded_file and uploaded_file.type != "application/pdf":
                contents.append(types.Part.from_bytes(data=uploaded_file.getvalue(), mime_type=uploaded_file.type))
            full_reply = st.write_stream(ask_gemini_stream(contents, sys_prompt))
            st.session_state.messages.append({"role": "assistant", "content": full_reply})
            try: supabase.table("messages").insert({"role": "assistant", "content": full_reply}).execute()
            except Exception: pass
            st.rerun()
elif st.session_state.mode == "voice":
    st.markdown("<h2 style='text-align:center; color:#38bdf8;'>التحدث المباشر مع أنس</h2>", unsafe_allow_html=True)
    avatar_b64 = get_avatar_b64()
    stage_placeholder = st.empty()

    def render_character(audio_b64=None):
        if not avatar_b64:
            st.warning("يرجى التأكد من وجود صورة avatar.png في المستودع")
            return
        if audio_b64:
            html = f"<div class='character-stage'><div id='char-box' class='character-frame talking'><img src='data:image/png;base64,{avatar_b64}'></div><p id='char-status' style='color:#38bdf8;margin-top:12px;font-weight:700;'>يتحدث الآن...</p><audio id='char-audio' autoplay style='display:none;'><source src='data:audio/mp3;base64,{audio_b64}' type='audio/mp3'></audio></div><script>var au=document.getElementById('char-audio'),box=document.getElementById('char-box'),stTxt=document.getElementById('char-status');if(au){{au.onended=function(){{box.classList.remove('talking');stTxt.innerText='في انتظار حديثك عبر الميكروفون';}};}}</script>"
        else:
            html = f"<div class='character-stage'><div class='character-frame'><img src='data:image/png;base64,{avatar_b64}'></div><p style='color:#94a3b8;margin-top:12px;'>اضغط على الميكروفون بالأسفل وتحدث</p></div>"
        stage_placeholder.markdown(html, unsafe_allow_html=True)

    render_character()
    c_left, c_mid, c_right = st.columns([1, 2, 1])
    with c_mid:
        voice_input = st.audio_input("اضغط للتحدث بالميكروفون")

    if voice_input:
        voice_sys = BASE_SYSTEM_PROMPT + "\nملاحظة: أنت الآن في محادثة صوتية مباشرة؛ اجعل ردك طبيعياً، موجزاً، وواضحاً للنطق الصوتي."
        contents = ["استمع للرسالة الصوتية التالية ورد عليها مباشرة بنفس لغة المتحدث:", types.Part.from_bytes(data=voice_input.getvalue(), mime_type="audio/wav")]
        reply_text = ask_gemini_direct(contents, voice_sys)
        st.session_state.voice_last_reply = reply_text
        asyncio.run(synthesize_audio(reply_text, "voice_reply.mp3"))
        with open("voice_reply.mp3", "rb") as f: ab64 = base64.b64encode(f.read()).decode()
        render_character(ab64)

    if st.session_state.voice_last_reply:
        st.divider()
        col_b1, col_b2, col_b3 = st.columns([1, 2, 1])
        with col_b2:
            if st.button("إظهار / إخفاء نص الإجابة", use_container_width=True):
                st.session_state.show_voice_text = not st.session_state.show_voice_text
        if st.session_state.show_voice_text:
            st.markdown(f"<div class='study-card'><p>{st.session_state.voice_last_reply}</p></div>", unsafe_allow_html=True)

elif st.session_state.mode == "study":
    st.markdown("<h2 style='text-align:right; color:#38bdf8;'>مركز الدراسة والبرمجة المتقدم</h2>", unsafe_allow_html=True)
    st.markdown("<div class='study-card'><h4>مساعد المذاكرة المخصص للمنهج</h4><p>حدد المرحلة، الفصل الدراسي، ونوع التعليم للحصول على إجابة مقسمة إلى موجز وتفصيل مع أسئلة تدريبية.</p></div>", unsafe_allow_html=True)

    col_s1, col_s2, col_s3 = st.columns(3)
    with col_s1:
        grade_level = st.selectbox("الصف الدراسي / المرحلة", ["المرحلة الابتدائية", "الأول الإعدادي", "الثاني الإعدادي", "الثالث الإعدادي", "الأول الثانوي", "الثاني الثانوي", "الثالث الثانوي", "المرحلة الجامعية / البرمجة"])
    with col_s2:
        semester = st.selectbox("الفصل الدراسي (الترم)", ["الفصل الدراسي الأول", "الفصل الدراسي الثاني", "المنهج كامل"])
    with col_s3:
        edu_type = st.selectbox("نوع التعليم", ["تعليم عام", "تعليم أزهري", "مدارس لغات (Languages)"])

    study_query = st.text_area("اكتب سؤالك الدراسي أو اسم الدرس هنا (أو ارفع ملف PDF/صورة من القائمة الجانبية):", height=120)

    if st.button("إظهار الإجابة (موجز + تفصيل)", type="primary", use_container_width=True):
        if study_query.strip() or st.session_state.file_context or uploaded_file:
            study_sys = (
                f"أنت معلم خبير متخصص في المنهج المصري ({grade_level} - {semester} - {edu_type}). "
                "يجب أن تقسم إجابتك بالضبط إلى جزئين يفصل بينهما خط أفقي (---) بهذا الشكل الإلزامي:\n"
                "### 1. موجز الإجابة\n(اكتب هنا الخلاصة المباشرة أو الناتج النهائي في سطور قليلة جداً)\n\n"
                "---\n\n"
                "### 2. الشرح والتفصيل\n(اكتب هنا الشرح المفصل خطوة بخطوة، القوانين، والاستنتاجات، واستخدم جداول Markdown منظمة تلقائياً لأي مقارنات أو خطوات)."
            )
            if edu_type == "مدارس لغات (Languages)":
                study_sys += "\nملاحظة: راعِ المصطلحات العلمية باللغة الإنجليزية المستخدمة في مدارس اللغات المصرية."
            if st.session_state.file_context:
                study_sys += f"\n\nاعتمد على محتوى الملف المرفوع:\n{st.session_state.file_context}"

            contents = [study_query if study_query.strip() else "اشرح ولخص محتوى الملف المرفوع وفق النظام المطلوب."]
            if uploaded_file and uploaded_file.type != "application/pdf":
                contents.append(types.Part.from_bytes(data=uploaded_file.getvalue(), mime_type=uploaded_file.type))

            st.divider()
            st.session_state.study_answer = st.write_stream(ask_gemini_stream(contents, study_sys))
            st.session_state.quiz_content = ""
        else:
            st.warning("يرجى كتابة سؤالك أو رفع ملف أولاً.")

    if st.session_state.study_answer:
        tables = extract_markdown_tables(st.session_state.study_answer)
        if tables:
            st.download_button(label="حفظ الجدول الدراسي", data="\n\n".join(tables), file_name="Study_Table.md", mime="text/markdown")

        st.divider()
        if st.button("اسألني (اختبر فهمك في هذا الدرس)", use_container_width=True):
            quiz_sys = (
                f"أنت معلم في {grade_level} ({edu_type} - {semester}). "
                "بناءً على السؤال والدرس السابق، اطرح 3 أسئلة تدريبية متنوعة (اختيار من متعدد وأسئلة مقالية قصيرة) لاختبار فهم الطالب، "
                "واكتب الإجابات النموذجية في نهاية الرسالة تحت عنوان منفصل."
            )
            quiz_prompt = f"الموضوع/السؤال: {study_query}\nالشرح السابق:\n{st.session_state.study_answer}"
            st.session_state.quiz_content = ask_gemini_direct([quiz_prompt], quiz_sys)

    if st.session_state.quiz_content:
        st.markdown("### أسئلة تدريبية لاختبار مستواك")
        st.markdown(st.session_state.quiz_content)
