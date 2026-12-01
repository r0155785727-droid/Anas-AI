import streamlit as st
from google import genai
from google.genai import types
from supabase import create_client
import base64, pypdf, asyncio, edge_tts, os, re
from langdetect import detect

supabase = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])
st.set_page_config(page_title="Anas AI", page_icon="avatar.png", layout="wide", initial_sidebar_state="expanded")

st.markdown("<style>@import url('https://googleapis.com'); html, body, [class*='css'] { font-family: 'Cairo', sans-serif; } .stApp { background: radial-gradient(circle at top center, #131c31 0%, #090d16 100%); color: #f8fafc; } [data-testid='stSidebar'] { background-color: #0d1322; border-right: 1px solid #1e293b; direction: rtl; text-align: right; } .dev-card { background: linear-gradient(135deg, rgba(56, 189, 248, 0.1), rgba(139, 92, 246, 0.1)); padding: 15px; border-radius: 14px; border: 1px solid rgba(56, 189, 248, 0.3); margin: 12px 0; text-align: center; color: #e2e8f0; font-size: 14px; } [data-testid='stChatInput'] { border-radius: 25px !important; border: 2px solid #8b5cf6 !important; box-shadow: 0 0 25px rgba(139, 92, 246, 0.45); background-color: #0f172a !important; direction: rtl; } [data-testid='stChatMessage'] { background-color: rgba(30, 41, 59, 0.6); border: 1px solid #1e293b; border-radius: 16px; padding: 15px; margin-bottom: 10px; direction: rtl; text-align: right; } #MainMenu, footer, [data-testid='stDecoration'] { display: none; } [data-testid='stHeader'] { background-color: rgba(0,0,0,0); } .avatar-stage { display: flex; flex-direction: column; align-items: center; margin: 5px auto 15px auto; } .avatar-ring { width: 150px; height: 150px; border-radius: 50%; padding: 5px; background: linear-gradient(135deg, #38bdf8, #8b5cf6); box-shadow: 0 0 25px rgba(56, 189, 248, 0.5); transition: all 0.3s ease; } .avatar-ring.speaking { animation: pulseTalk 0.6s infinite alternate; box-shadow: 0 0 45px rgba(139, 92, 246, 0.95); } .avatar-ring img { width: 100%; height: 100%; border-radius: 50%; object-fit: cover; } @keyframes pulseTalk { 0% { transform: scale(1); } 100% { transform: scale(1.07); } }</style>", unsafe_allow_html=True)

if "messages" not in st.session_state:
    saved = supabase.table("messages").select("*").order("id").execute()
    st.session_state.messages = [{"role": r["role"], "content": r["content"]} for r in saved.data]
if "file_context" not in st.session_state: st.session_state.file_context = ""
if "voice_enabled" not in st.session_state: st.session_state.voice_enabled = True

def get_avatar_b64():
    p = "avatar.png" if os.path.exists("avatar.png") else "logo.png"
    return base64.b64encode(open(p, "rb").read()).decode() if os.path.exists(p) else ""

def get_voice(text):
    try: lang = detect(text)
    except Exception: lang = "ar"
    voices = {"ar": "ar-EG-ShakirNeural", "en": "en-US-GuyNeural", "fr": "fr-FR-HenriNeural", "es": "es-ES-AlvaroNeural", "de": "de-DE-ConradNeural", "it": "it-IT-DiegoNeural", "tr": "tr-TR-AhmetNeural", "ru": "ru-RU-DmitryNeural", "ja": "ja-JP-KeitaNeural", "ko": "ko-KR-InJoonNeural", "zh-cn": "zh-CN-YunxiNeural"}
    return voices.get(lang, "ar-EG-ShakirNeural")

async def make_speech(text):
    clean = re.sub(r'[*#`_~>\[\]\(\)]', '', text)
    await edge_tts.Communicate(clean, get_voice(clean)).save("reply.mp3")

def show_avatar(audio_b64=None):
    b64 = get_avatar_b64()
    if not b64: return
    if audio_b64:
        st.markdown(f"<div class='avatar-stage'><div id='av' class='avatar-ring speaking'><img src='data:image/png;base64,{b64}'></div><p id='st' style='color:#38bdf8;font-size:13px;margin-top:8px;font-weight:bold;'>🎙️ أنس بيتكلم معاك...</p><audio id='au' autoplay controls style='height:32px;margin-top:5px;'><source src='data:audio/mp3;base64,{audio_b64}' type='audio/mp3'></audio></div><script>var a=document.getElementById('au'),r=document.getElementById('av'),s=document.getElementById('st');if(a){{a.onended=function(){{r.classList.remove('speaking');s.innerText='🟢 جاهز للدردشة';}};a.onpause=function(){{r.classList.remove('speaking');}};a.onplay=function(){{r.classList.add('speaking');}};}}</script>", unsafe_allow_html=True)
    else:
        st.markdown(f"<div class='avatar-stage'><div class='avatar-ring'><img src='data:image/png;base64,{b64}'></div><p style='color:#94a3b8;font-size:13px;margin-top:8px;'>🟢 صاحبك الذكي جاهز في أي وقت</p></div>", unsafe_allow_html=True)

with st.sidebar:
    c1, c2, c3 = st.columns([1, 2, 1])
    with c2: st.image("avatar.png" if os.path.exists("avatar.png") else "logo.png", width=110)
    st.markdown("<h3 style='text-align:center;color:#38bdf8;margin-top:0;'>Anas AI</h3>", unsafe_allow_html=True)
    st.markdown("<div class='dev-card'>تم التطوير والبرمجة<br><b style='color:#38bdf8;font-size:16px;'>بواسطة: أنس إبراهيم</b></div>", unsafe_allow_html=True)
    st.session_state.voice_enabled = st.toggle("🔊 صوت الأفاتار التلقائي", value=st.session_state.voice_enabled)
    st.divider()
    b1, b2 = st.columns(2)
    with b1:
        if st.button("🗑️ مسح الشات", use_container_width=True):
            st.session_state.messages = []
            supabase.table("messages").delete().neq("id", 0).execute()
            st.session_state.file_context = ""
            st.rerun()
    with b2:
        txt = "\n\n".join([f"{m['role']}: {m['content']}" for m in st.session_state.messages])
        st.download_button("💾 حفظ الشات", data=txt if txt else "فارغ", file_name="AnasAI.txt", use_container_width=True)
    st.divider()
    st.markdown("#### 📎 رفع ملفات أو صور")
    up = st.file_uploader("ارفع PDF أو صورة", type=["pdf", "png", "jpg", "jpeg"], label_visibility="collapsed")
    if up:
        if up.type == "application/pdf":
            st.session_state.file_context = "".join([p.extract_text() or "" for p in pypdf.PdfReader(up).pages])[:15000]
            st.success("✅ تم قراءة الـ PDF!")
        else:
            st.image(up, use_container_width=True)
            st.success("✅ الصورة جاهزة!")

st.markdown("<div style='text-align:center;padding:5px 0;'><h1 style='font-size:42px;font-weight:800;background:linear-gradient(90deg,#38bdf8,#8b5cf6);-webkit-background-clip:text;-webkit-text-fill-color:transparent;margin:0;'>Anas AI</h1><p style='color:#94a3b8;font-size:15px;'>🚀 صاحبك الذكي في كل حاجة.. بيتكلم معاك بكل لغات العالم</p></div>", unsafe_allow_html=True)

av_box = st.empty()
with av_box.container(): show_avatar()
chat_av = "avatar.png" if os.path.exists("avatar.png") else "logo.png"

for m in st.session_state.messages:
    with st.chat_message(m["role"], avatar=chat_av if m["role"] == "assistant" else None):
        st.markdown(m["content"])

if prompt := st.chat_input("اتكلم مع صاحبك Anas AI بأي لغة..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    supabase.table("messages").insert({"role": "user", "content": prompt}).execute()
    with st.chat_message("user"): st.markdown(prompt)
    with st.chat_message("assistant", avatar=chat_av):
        ph = st.empty()
        client = genai.Client(api_key=st.secrets.get("GEMINI_API_KEY", ""))
        sys_msg = "أنت Anas AI، صديق مقرب للمستخدم طورك أنس إبراهيم. تصرف كصاحب جدع وودود يساعده في كل مجالات حياته (فضفضة، نصائح، مذاكرة، برمجة، هزار) بأسلوب عفوي. قاعدة اللغة: اكتشف لغة المستخدم تلقائياً ورد بنفس لغته ولهجته فوراً؛ لو كلمك مصري رد مصري، ولو قلب إنجليزي اقلب إنجليزي فوراً، ولو اتكلم بأي لغة في العالم رد بنفس لغته."
        if st.session_state.file_context: sys_msg += f"\n\nمحتوى الملف:\n{st.session_state.file_context}"
        contents = [prompt]
        if up and up.type != "application/pdf":
            contents.append(types.Part.from_bytes(data=up.getvalue(), mime_type=up.type))
        try:
            res = client.models.generate_content(model="gemini-2.5-flash", contents=contents, config=types.GenerateContentConfig(system_instruction=sys_msg))
            reply = res.text
        except Exception as e:
            reply = f"معلش يا صاحبي حصلت مشكلة: {e}"
        ph.markdown(reply)
        st.session_state.messages.append({"role": "assistant", "content": reply})
        supabase.table("messages").insert({"role": "assistant", "content": reply}).execute()
        if st.session_state.voice_enabled and reply:
            try:
                asyncio.run(make_speech(reply))
                ab64 = base64.b64encode(open("reply.mp3", "rb").read()).decode()
                with av_box.container(): show_avatar(ab64)
            except Exception: pass
