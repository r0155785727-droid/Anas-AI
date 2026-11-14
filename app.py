import streamlit as st
from openai import OpenAI
import pypdf
import base64
from datetime import datetime

st.set_page_config(
    page_title="Anas AI",
    page_icon="logo.png",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
@import url('https://googleapis.com');

html, body, [class*="css"] {
    font-family: 'Cairo', sans-serif;
}

.stApp {
    background: radial-gradient(circle at top center, #131c31 0%, #090d16 100%);
    color: #f8fafc;
}

/* تثبيت القائمة الجانبية على اليسار */
[data-testid="stSidebar"] {
    background-color: #0d1322;
    border-right: 1px solid #1e293b;
    direction: rtl;
    text-align: right;
}

.rtl-text {
    direction: rtl;
    text-align: right;
}

.dev-card {
    background: linear-gradient(135deg, rgba(56, 189, 248, 0.1), rgba(139, 92, 246, 0.1));
    padding: 15px;
    border-radius: 14px;
    border: 1px solid rgba(56, 189, 248, 0.3);
    margin: 12px 0;
    text-align: center;
    color: #e2e8f0;
    font-size: 14px;
}

[data-testid="stChatInput"] {
    border-radius: 25px !important;
    border: 2px solid #8b5cf6 !important;
    box-shadow: 0 0 25px rgba(139, 92, 246, 0.45), 0 0 50px rgba(56, 189, 248, 0.25) !important;
    background-color: #0f172a !important;
    direction: rtl;
}

[data-testid="stChatMessage"] {
    background-color: rgba(30, 41, 59, 0.6);
    border: 1px solid #1e293b;
    border-radius: 16px;
    padding: 15px;
    margin-bottom: 10px;
    direction: rtl;
    text-align: right;
}

.prog-card {
    background: linear-gradient(145deg, #162033, #0f172a);
    padding: 18px;
    border-radius: 14px;
    border-right: 4px solid #38bdf8;
    border-top: 1px solid #1e293b;
    margin-bottom: 15px;
    direction: rtl;
    text-align: right;
}

.prog-card a {
    color: #38bdf8;
    text-decoration: none;
    font-weight: 600;
    display: inline-block;
    margin-top: 6px;
}

#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

if "messages" not in st.session_state:
    st.session_state.messages = []
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "user_email" not in st.session_state:
    st.session_state.user_email = ""
if "file_context" not in st.session_state:
    st.session_state.file_context = ""
if "current_page" not in st.session_state:
    st.session_state.current_page = "💬 المحادثة الذكية"

def encode_image(image_file):
    return base64.b64encode(image_file.getvalue()).decode('utf-8')

# القائمة الجانبية
with st.sidebar:
    col_l1, col_l2, col_l3 = st.columns([1, 2, 1])
    with col_l2:
        st.image("logo.png", width=110)
        
    st.markdown("<h3 style='text-align: center; color: #38bdf8; margin-top: 0;'>Anas AI</h3>", unsafe_allow_html=True)
    
    st.markdown("""
    <div class="dev-card">
        تم التطوير والبرمجة<br>
        <b style="color: #38bdf8; font-size: 16px;">بواسطة: أنس إبراهيم</b>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("#### 🧭 القائمة الرئيسية")
    page = st.radio(
        "اختر القسم:",
        ["💬 المحادثة الذكية", "🎓 الأسئلة الدراسية والبرمجة"],
        index=0 if st.session_state.current_page == "💬 المحادثة الذكية" else 1,
        label_visibility="collapsed"
    )
    st.session_state.current_page = page

    st.divider()

    col_btn1, col_btn2 = st.columns(2)
    with col_btn1:
        if st.button("🗑️ مسح الشات", use_container_width=True):
            st.session_state.messages = []
            st.session_state.file_context = ""
            st.rerun()
    with col_btn2:
        chat_text = "\n\n".join([f"{'المستخدم' if m['role']=='user' else 'Anas AI'}: {m['content']}" for m in st.session_state.messages])
        st.download_button(
            label="💾 حفظ الشات",
            data=chat_text if chat_text else "لا توجد محادثة بعد",
            file_name=f"AnasAI_{datetime.now().strftime('%Y%m%d_%H%M')}.txt",
            mime="text/plain",
            use_container_width=True
        )

    st.divider()

    st.markdown("#### 📎 رفع ملفات أو صور")
    uploaded_file = st.file_uploader("ارفع PDF أو صورة لتحليلها", type=["pdf", "png", "jpg", "jpeg"], label_visibility="collapsed")
    
    image_base64 = None
    if uploaded_file is not None:
        if uploaded_file.type == "application/pdf":
            pdf_reader = pypdf.PdfReader(uploaded_file)
            text = ""
            for page_pdf in pdf_reader.pages:
                text += page_pdf.extract_text() or ""
            st.session_state.file_context = text[:15000]
            st.success("✅ تم قراءة الـ PDF بنجاح!")
        else:
            st.image(uploaded_file, caption="الصورة المرفوعة", use_container_width=True)
            image_base64 = encode_image(uploaded_file)
            st.success("✅ الصورة جاهزة للسؤال!")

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
                    st.error("تأكد من الإيميل وكلمة المرور (6 أحرف على الأقل)")
    else:
        st.success(f"مرحباً: {st.session_state.user_email}")
        if st.button("🚪 تسجيل الخروج", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.user_email = ""
            st.rerun()

# الهيدر الرئيسي
st.markdown("""
<div style="text-align: center; padding: 10px 0 20px 0;">
    <h1 style="font-size: 46px; font-weight: 800; background: linear-gradient(90deg, #38bdf8, #8b5cf6); -webkit-background-clip: text; -webkit-text-fill-color: transparent; margin-bottom: 5px;">
        Anas AI
    </h1>
    <p style="color: #94a3b8; font-size: 16px;">
        🚀 مساعدك الذكي المتكامل للدراسة، البرمجة، وتحليل الصور والملفات
    </p>
</div>
""", unsafe_allow_html=True)

# الصفحة الأولى: المحادثة
if st.session_state.current_page == "💬 المحادثة الذكية":
    if len(st.session_state.messages) == 0:
        st.markdown("""
        <div style="text-align: center; background-color: rgba(30, 41, 59, 0.4); padding: 25px; border-radius: 16px; border: 1px dashed #334155; margin: 20px auto; max-width: 700px; direction: rtl;">
            <h4 style="color: #38bdf8; margin-bottom: 8px;">👋 أهلاً بك في Anas AI!</h4>
            <p style="color: #cbd5e1; font-size: 15px; margin: 0;">
                اكتب سؤالك في الصندوق المضيء بالأسفل، أو ارفع صورة أو ملف PDF من القائمة الجانبية وسأقوم بشرحه لك فوراً.
            </p>
        </div>
        """, unsafe_allow_html=True)

    client = OpenAI(
            base_url="https://api." + "groq.com" + "/openai/v1",

        api_key=st.secrets.get("GROQ_API_KEY", "")
    )

    for message in st.session_state.messages:
        avatar = "logo.png" if message["role"] == "assistant" else None
        with st.chat_message(message["role"], avatar=avatar):
            st.markdown(message["content"])

    if prompt := st.chat_input("اكتب رسالتك هنا لـ Anas AI..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant", avatar="logo.png"):
            message_placeholder = st.empty()
            full_response = ""
            
            system_instruction = "أنت Anas AI، مساعد تعليمي وبرمجي ذكي تم تطويرك بواسطة أنس إبراهيم. أجب باللغة العربية بأسلوب منظم وواضح."
            if st.session_state.file_context:
                system_instruction += f"\n\nاعتمد في إجابتك على محتوى الملف المرفوع:\n{st.session_state.file_context}"

            try:
                if image_base64:
                    model_to_use = "llama-3.2-11b-vision-preview"
                    api_messages = [
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": prompt},
                                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_base64}"}}
                            ]
                        }
                    ]
                else:
                    model_to_use = "llama-3.3-70b-versatile"
                    api_messages = [{"role": "system", "content": system_instruction}] + [
                        {"role": m["role"], "content": m["content"]} for m in st.session_state.messages
                    ]

                stream = client.chat.completions.create(
                    model=model_to_use,
                    messages=api_messages,
                    stream=True,
                )
                
                for chunk in stream:
                    content_piece = chunk.choices[0].delta.content
                    if content_piece is not None:
                        full_response += content_piece
                        message_placeholder.markdown(full_response + "▌")
                        
                message_placeholder.markdown(full_response)
                st.session_state.messages.append({"role": "assistant", "content": full_response})
            except Exception as e:
                st.error(f"حدث خطأ في الاتصال: {str(e)}")

# الصفحة الثانية: الأسئلة الدراسية والبرمجة
elif st.session_state.current_page == "🎓 الأسئلة الدراسية والبرمجة":
    st.markdown("<div class='rtl-text'><h3>📚 المركز التعليمي والبرمجي</h3></div>", unsafe_allow_html=True)
    
