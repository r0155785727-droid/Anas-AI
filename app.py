import streamlit as st
from google import genai
from google.genai import types
from supabase import create_client
import base64
import pypdf
from datetime import datetime
import asyncio
import edge_tts
from langdetect import detect
import os
import re

supabase = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])

st.set_page_config(page_title="Anas AI", page_icon="avatar.png", layout="wide", initial_sidebar_state="expanded")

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

/* تنسيق وحركة الأفاتار التفاعلي */
.avatar-stage {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    margin: 5px auto 15px auto;
}
.avatar-ring {
    width: 155px;
    height: 155px;
    border-radius: 50%;
    padding: 5px;
    background: linear-gradient(135deg, #38bdf8, #8b5cf6);
    box-shadow: 0 0 25px rgba(56, 189, 248, 0.5);
    transition: all 0.3s ease;
}
.avatar-ring.speaking {
    animation: pulseTalk 0.6s infinite alternate;
    box-shadow: 0 0 40px rgba(139, 92, 246, 0.95), 0 0 70px rgba(56, 189, 248, 0.7);
}
.avatar-ring img {
    width: 100%;
    height: 100%;
    border-radius: 50%;
    object-fit: cover;
}
@keyframes pulseTalk {
    0% { transform: scale(1); }
    100% { transform: scale(1.07); }
}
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
if "voice_enabled" not in st.session_state:
    st.session_state.voice_enabled = True

def encode_image(image_file):
    return base64.b64encode(image_file.getvalue()).decode('utf-8')

def get_avatar_base64():
    img_path = "avatar.png" if os.path.exists("avatar.png") else "logo.png"
    if os.path.exists(img_path):
        with open(img_path, "rb") as f:
            return base64.b64encode(f.read()).decode()
    return ""

# اختيار الصوت المناسب تلقائياً حسب لغة الرد
def get_voice_for_text(text):
    try:
        lang = detect(text)
    except:
        lang = "ar"
    voices = {
        "ar": "ar-EG-ShakirNeural",      # صوت شاب مصري طبيعي
        "en": "en-US-GuyNeural",         # إنجليزي
        "fr": "fr-FR-HenriNeural",       # فرنسي
        "es": "es-ES-AlvaroNeural",      # إسباني
        "de": "de-DE-ConradNeural",      # ألماني
        "it": "it-IT-DiegoNeural",       # إيطالي
        "tr": "tr-TR-AhmetNeural",       # تركي
        "ru": "ru-RU-DmitryNeural",      # روسي
        "ja": "ja-JP-KeitaNeural",       # ياباني
        "ko": "ko-KR-InJoonNeural",      # كوري
        "zh-cn": "zh-CN-YunxiNeural",    # صيني
    }
    return voices.get(lang, "ar-EG-ShakirNeural")

async def generate_speech(text, output_file="reply.mp3"):
    # تنظيف النص من الرموز والعلامات عشان النطق يبقى سلس
    clean_text = re.sub(r'[*#`_~>\[\]\(\)]', '', text)
    voice = get_voice_for_text(clean_text)
    communicate = edge_tts.Communicate(clean_text, voice)
    await communicate.save(output_file)

def render_avatar_and_audio(audio_b64=None):
    avatar_b64 = get_avatar_base64()
    if not avatar_b64:
        return
    if audio_b64:
        html_code = f"""
        <div class="avatar-stage">
            <div id="anas-avatar" class="avatar-ring speaking">
                <img src="data:image/png;base64,{avatar_b64}" alt="Anas AI">
            </div>
            <p id="status-txt" style="color: #38bdf8; font-size: 13px; margin-top: 8px; font-weight: 600;">🎙️ أنس بيتكلم معاك...</p>
            <audio id="anas-audio" autoplay controls style="height: 32px; margin-top: 5px; border-radius: 20px;">
                <source src="data:audio/mp3;base64,{audio_b64}" type="audio/mp3">
            </audio>
        </div>
        <script>
            var audio = document.getElementById("anas-audio");
            var ring = document.getElementById("anas-avatar");
            var statusTxt = document.getElementById("status-txt");
            if (audio) {{
                audio.onended = function() {{
                    ring.classList.remove("speaking");
                    statusTxt.innerText = "🟢 جاهز للدردشة";
                }};
                audio.onpause = function() {{
                    ring.classList.remove("speaking");
                }};
                audio.onplay = function() {{
                    ring.classList.add("speaking");
                }};
            }}
        </script>
        """
    else:
        html_code = f"""
        <div class="avatar-stage">
            <div class="avatar-ring">
                <img src="data:image/png;base64,{avatar_b64}" alt="Anas AI">
            </div>
            <p style="color: #94a3b8; font-size: 13px; margin-top: 8px;">🟢 صاحبك الذكي جاهز في أي وقت</p>
        </div>
        """
    st.markdown(html_code, unsafe_allow_html=True)

with st.sidebar:
    c1, c2, c3 = st.columns([1, 2, 1])
    with c2:
        st.image("avatar.png" if os.path.exists("avatar.png") else "logo.png", width=110)
    st.markdown("<h3 style='text-align: center; color: #38bdf8; margin-top: 0;'>Anas AI</h3>", unsafe_allow_html=True)
    st.markdown("<div class='dev-card'>تم التطوير والبرمجة<br><b style='color: #38bdf8; font-size: 16px;'>بواسطة: أنس إبراهيم</b></div>", unsafe_allow_html=True)

    st.session_state.voice_enabled = st.toggle("🔊 تفعيل صوت الأفاتار التلقائي", value=st.session_state.voice_enabled)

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
        if st.button("🗑️ مسح الشات", use_container_width=True):
            st.session_state.messages = []
            supabase.table("messages").delete().neq("id", 0).execute()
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
