import streamlit as st
from google import genai
from google.genai import types
from supabase import create_client
supabase = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])
import base64
import pypdf
import base64
from datetime import datetime

st.set_page_config(page_title="Anas AI", page_icon="logo.png", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
@import url('https://googleapis.com');
html, body, [class*="css"] { font-family: 'Cairo', sans-serif; }
.stApp { background: radial-gradient(circle at top center, #131c31 0%, #090d16 100%); color: #f8fafc; }
[data-testid="stSidebar"] { background-color: #0d1322; border-right: 1px solid #1e293b; direction: rtl; text-align: right; }
.rtl-text { direction: rtl; text-align: right; }
.dev-card { background: linear-gradient(135deg, rgba(56, 189, 248, 0.1), rgba(139, 92, 246, 0.1)); padding: 15px; border-radius: 14px; border: 1px solid rgba(56, 189, 248, 0.3); margin: 12px 0; text-align: center; color: #e2e8f0; font-size: 14px; }
[data-testid="stChatInput"] { border-radius: 25px !important; border: 2px solid #8b5cf6 !important; box-shadow: 0 0 25px rgba(139, 92, 246, 0.45), 0 0 50px rgba(56, 189, 248, 0.25) !important; background-color: #0f172a !important; direction: rtl; }
[data-testid="stChatMessage"] { background-color: rgba(30, 41, 59, 0.6); border: 1px solid #1e293b; border-radius: 16px; padding: 15px; margin-bottom: 10px; direction: rtl; text-align: right; }
.prog-card { background: linear-gradient(145deg, #162033, #0f172a); padding: 18px; border-radius: 14px; border-right: 4px solid #38bdf8; border-top: 1px solid #1e293b; margin-bottom: 15px; direction: rtl; text-align: right; }
.prog-card a { color: #38bdf8; text-decoration: none; font-weight: 600; display: inline-block; margin-top: 6px; }
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
    [data-testid="stHeader"] { background-color: rgba(0,0,0,0); }
    [data-testid="stDecoration"] { display: none; }
    [data-testid="collapsedControl"] { color: #38bdf8 !important; background-color: #1e293b; border-radius: 8px; padding: 4px; }
</style>
""", unsafe_allow_html=True)

if "messages" not in st.session_state:
    saved = supabase.table("messages").select("*").order("id").execute()
    st.session_state.messages = [{"role": row["role"], "content": row["content"]} for row in saved.data]
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "user_email" not in st.session_state:
    st.session_state.user_email = ""
if "file_context" not in st.session_state:
    st.session_state.file_context = ""
if "active_tab" not in st.session_state:
    st.session_state.active_tab = "chat"

def encode_image(image_file):
    return base64.b64encode(image_file.getvalue()).decode('utf-8')

with st.sidebar:
    c1, c2, c3 = st.columns([1, 2, 1])
    with c2:
        st.image("logo.png", width=110)
    st.markdown("<h3 style='text-align: center; color: #38bdf8; margin-top: 0;'>Anas AI</h3>", unsafe_allow_html=True)
    st.markdown("<div class='dev-card'>تم التطوير والبرمجة<br><b style='color: #38bdf8; font-size: 16px;'>بواسطة: أنس إبراهيم</b></div>", unsafe_allow_html=True)

    st.markdown("#### 🧭 التنقل السريع")
    if st.button("💬 المحادثة الذكية", use_container_width=True, type="primary" if st.session_state.active_tab == "chat" else "secondary"):
        st.session_state.active_tab = "chat"
        st.rerun()
    if st.button("🎓 الأسئلة الدراسية والبرمجة", use_container_width=True, type="primary" if st.session_state.active_tab == "study" else "secondary"):
        st.session_state.active_tab = "study"
        st.rerun()

    st.divider()
    col_btn1, col_btn2 = st.columns(2)
    with col_btn1:
        if st.button(" مسح الشات", use_container_width=True):
            st.session_state.messages = []
            supabase.table("messages").insert({"role": "user", "content": prompt}).execute()
            st.session_state.file_context = ""
            st.rerun()
    with col_btn2:
        chat_text = "\n\n".join([f"{'المستخدم' if m['role']=='user' else 'Anas AI'}: {m['content']}" for m in st.session_state.messages])
        st.download_button("💾 حفظ الشات", data=chat_text if chat_text else "لا توجد محادثة", file_name="AnasAI_Chat.txt", mime="text/plain", use_container_width=True)

    st.divider()
    st.markdown("#### 📎 رفع ملفات أو صور")
    uploaded_file = st.file_uploader("ارفع PDF أو صورة", type=["pdf", "png", "jpg", "jpeg"], label_visibility="collapsed")
    image_base64 = None
    if uploaded_file is not None:
        if uploaded_file.type == "application/pdf":
            pdf_reader = pypdf.PdfReader(uploaded_file)
            text = "".join([p.extract_text() or "" for p in pdf_reader.pages])
            st.session_state.file_context = text[:15000]
            st.success("✅ تم قراءة الـ PDF!")
        else:
            st.image(uploaded_file, caption="الصورة المرفوعة", use_container_width=True)
            image_base64 = encode_image(uploaded_file)
            st.success("✅ الصورة جاهزة!")

    st.divider()
    st.markdown("#### 🔒 حساب المستخدم")
    if not st.session_state.logged_in:
        st.link_button("🌐 الدخول بحساب Google", "https://google.com", use_container_width=True)
        with st.form("login_form"):
            email = st.text_input("البريد الإلكتروني", placeholder="name@example.com")
            password = st.text_input("كلمة المرور", type="password", placeholder="••••••••")
            if st.form_submit_button("🚀 تسجيل الدخول", use_container_width=True):
                if email and len(password) >= 6:
                    st.session_state.logged_in = True
                    st.session_state.user_email = email
                    st.rerun()
                else:
                    st.error("تأكد من الإيميل وكلمة المرور")
    else:
        st.success(f"مرحباً: {st.session_state.user_email}")
        if st.button("🚪 تسجيل الخروج", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.user_email = ""
            st.rerun()

st.markdown("""
<div style="text-align: center; padding: 10px 0 20px 0;">
    <h1 style="font-size: 46px; font-weight: 800; background: linear-gradient(90deg, #38bdf8, #8b5cf6); -webkit-background-clip: text; -webkit-text-fill-color: transparent; margin-bottom: 5px;">Anas AI</h1>
    <p style="color: #94a3b8; font-size: 16px;">🚀 مساعدك الذكي المتكامل للدراسة، البرمجة، وتحليل الصور والملفات</p>
</div>
""", unsafe_allow_html=True)

if st.session_state.active_tab == "chat":
    if len(st.session_state.messages) == 0:
        st.markdown("<div style='text-align: center; background-color: rgba(30, 41, 59, 0.4); padding: 25px; border-radius: 16px; border: 1px dashed #334155; margin: 20px auto; max-width: 700px; direction: rtl;'><h4 style='color: #38bdf8; margin-bottom: 8px;'>👋 أهلاً بك في Anas AI!</h4><p style='color: #cbd5e1; font-size: 15px; margin: 0;'>اكتب سؤالك في الصندوق المضيء بالأسفل، أو ارفع صورة أو ملف PDF من القائمة الجانبية وسأقوم بشرحه لك فوراً.</p></div>", unsafe_allow_html=True)


    for message in st.session_state.messages:
        avatar = "logo.png" if message["role"] == "assistant" else None
        with st.chat_message(message["role"], avatar=avatar):
            st.markdown(message["content"])

    if prompt := st.chat_input("اكتب رسالتك هنا لـ Anas AI..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        supabase.table("messages").insert({"role": "user", "content": prompt}).execute()

        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant", avatar="logo.png"):
            message_placeholder = st.empty()
            full_response = ""
        client = genai.Client(api_key=st.secrets.get("GEMINI_API_KEY", ""))
        message_placeholder = st.empty()
        full_response = ""
        system_instruction = "أنت Anas AI، مساعد تعليمي وبرمجي ذكي تم تطويرك بواسطة أنس إبراهيم. أجب باللغة العربية بأسلوب منظم وواضح."
        if st.session_state.get("file_context"):
            system_instruction += f"\n\nاعتمد في إجابتك على محتوى الملف المرفوع:\n{st.session_state.file_context}"

        chat_history = []
        for m in st.session_state.messages[:-1]:
            role = "user" if m["role"] == "user" else "model"
            chat_history.append(types.Content(role=role, parts=[types.Part.from_text(text=m["content"])]))

        current_parts = [types.Part.from_text(text=prompt)]
        if image_base64:
            img_bytes = base64.b64decode(image_base64.split(",")[-1])
            current_parts.append(types.Part.from_bytes(data=img_bytes, mime_type="image/jpeg"))
        chat_history.append(types.Content(role="user", parts=current_parts))

        models_to_try = ["gemini-3.5-flash-lite", "gemini-3.8-flash"]
        for model_name in models_to_try:
            try:
                response_stream = client.models.generate_content_stream(
                    model=model_name,
                    contents=chat_history,
                    config=types.GenerateContentConfig(system_instruction=system_instruction)
                )
                for chunk in response_stream:
                    if chunk.text:
                        full_response += chunk.text
                        message_placeholder.markdown(full_response + "▌")
                message_placeholder.markdown(full_response)
                break
            except Exception:
                continue

        if full_response:
            st.session_state.messages.append({"role": "assistant", "content": full_response})
            supabase.table("messages").insert({"role": "assistant", "content": full_response}).execute()
        else:
            st.error("تعذر الاتصال بالخادم حالياً، يرجى المحاولة مرة أخرى.")


elif st.session_state.active_tab == "study":
    st.markdown("<div class='rtl-text'><h3>📚 المركز التعليمي والبرمجي</h3></div>", unsafe_allow_html=True)
    col_study1, col_study2 = st.columns(2)

    with col_study1:
        st.markdown("<div class='rtl-text'><h4>🎯 إعداد الأسئلة الدراسية</h4></div>", unsafe_allow_html=True)
        grades_list = ["اختر الصف الدراسي...", "الصف الأول الابتدائي", "الصف الثاني الابتدائي", "الصف الثالث الابتدائي", "الصف الرابع الابتدائي", "الصف الخامس الابتدائي", "الصف السادس الابتدائي", "الصف الأول الإعدادي", "الصف الثاني الإعدادي", "الصف الثالث الإعدادي", "الصف الأول الثانوي", "الصف الثاني الثانوي", "الصف الثالث الثانوي", "المرحلة الجامعية"]
        grade = st.selectbox("1️⃣ اختر السن الدراسي:", grades_list)
        term = st.radio("2️⃣ اختر الترم الدراسي:", ["الترم الأول", "الترم الثاني"])
        edu_type = st.radio("3️⃣ نظام التعليم:", ["عربي", "لغات (Languages)"])

        if grade != "اختر الصف الدراسي...":
            if st.button("✨ ابدأ المذاكرة والأسئلة في الشات", type="primary", use_container_width=True):
                study_prompt = f"أنا طالب في {grade} - {term} - نظام تعليم ({edu_type}). ابدأ معي المذاكرة واسألني أسئلة تدريبية في منهجي."
                st.session_state.messages.append({"role": "user", "content": study_prompt})
