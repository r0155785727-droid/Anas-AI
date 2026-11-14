import streamlit as st
from openai import OpenAI
import pypdf
import base64
from datetime import datetime

# 1. إعدادات الصفحة
st.set_page_config(
    page_title="Anas AI - المساعد الذكي الشامل",
    page_icon="logo.png",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 2. تنسيق CSS احترافي (وضع ليلي، RTL، إضاءة نيون، وتنسيق الأزرار)
st.markdown("""
<style>
@import url('https://googleapis.com');

html, body, [class*="css"] {
    font-family: 'Cairo', sans-serif;
    direction: rtl;
    text-align: right;
}

.stApp {
    background-color: #0b0f19;
    color: #ffffff;
}

[data-testid="stSidebar"] {
    background-color: #111827;
    border-left: 1px solid #1f2937;
}

.dev-card {
    background: linear-gradient(145deg, #1e293b, #0f172a);
    padding: 15px;
    border-radius: 12px;
    border: 1px solid #334155;
    margin: 10px 0;
    text-align: center;
    color: #38bdf8;
}

/* إضاءة نيون لصندوق إدخال الرسائل */
[data-testid="stChatInput"] {
    border-radius: 20px !important;
    border: 2px solid #8b5cf6 !important;
    box-shadow: 0 0 20px rgba(139, 92, 246, 0.4), 0 0 40px rgba(56, 189, 248, 0.2) !important;
    background-color: #111827 !important;
}

/* تنسيق بطاقات البرمجة */
.prog-card {
    background-color: #1e293b;
    padding: 15px;
    border-radius: 10px;
    border-right: 4px solid #38bdf8;
    margin-bottom: 10px;
}

#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

# 3. تهيئة المتغيرات (Session State)
if "messages" not in st.session_state:
    st.session_state.messages = []
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "user_email" not in st.session_state:
    st.session_state.user_email = ""
if "file_context" not in st.session_state:
    st.session_state.file_context = ""

# 4. دالة تحويل الصور لـ Base64 لقراءتها بالذكاء الاصطناعي
def encode_image(image_file):
    return base64.b64encode(image_file.getvalue()).decode('utf-8')

# 5. القائمة الجانبية (Sidebar)
with st.sidebar:
    st.image("logo.png", width=120)
    st.markdown("### في خدمتك دائماً")
    
    st.markdown("""
    <div class="dev-card">
        تم تطوير وبرمجة Anas AI<br>
        <b>بواسطة المطور: أنس إبراهيم</b>
    </div>
    """, unsafe_allow_html=True)
    
    # --- أزرار التحكم وحفظ الشات ---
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
            file_name=f"AnasAI_chat_{datetime.now().strftime('%Y%m%d_%H%M')}.txt",
            mime="text/plain",
            use_container_width=True
        )

    st.divider()

    # --- قسم رفع الملفات والصور ---
    st.markdown("#### 📎 رفع ملفات أو صور")
    uploaded_file = st.file_uploader("ارفع ملف PDF أو صورة للسؤال عنها", type=["pdf", "png", "jpg", "jpeg"])
    
    image_base64 = None
    if uploaded_file is not None:
        if uploaded_file.type == "application/pdf":
            pdf_reader = pypdf.PdfReader(uploaded_file)
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() or ""
            st.session_state.file_context = text[:15000]
            st.success("✅ تم قراءة ملف الـ PDF بنجاح!")
        else:
            st.image(uploaded_file, caption="الصورة المرفوعة", use_container_width=True)
            image_base64 = encode_image(uploaded_file)
            st.success("✅ الصورة جاهزة للتحليل!")

    st.divider()

    # --- قسم تسجيل الدخول ---
    st.markdown("#### 🔒 تسجيل الدخول")
    if not st.session_state.logged_in:
        st.link_button("🌐 الدخول بحساب Google", "https://google.com", use_container_width=True)
        
        with st.form("login_form"):
            email = st.text_input("البريد الإلكتروني", placeholder="name@example.com")
            password = st.text_input("كلمة المرور", type="password", placeholder="••••••••")
            submit = st.form_submit_button("🚀 تسجيل الدخول", use_container_width=True)
            if submit:
                if email and len(password) >= 6:
                    st.session_state.logged_in = True
                    st.session_state.user_email = email
                    st.rerun()
                else:
                    st.error("أدخل إيميل صحيح وكلمة مرور (6 أحرف على الأقل)")
    else:
        st.success(f"مرحباً: {st.session_state.user_email}")
        if st.button("🚪 تسجيل الخروج", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.user_email = ""
            st.rerun()

# 6. الهيدر الرئيسي للموقع
col_h1, col_h2 = st.columns([1, 5])
with col_h1:
    st.image("logo.png", width=100)
with col_h2:
    st.markdown("<h1 style='margin-bottom: 0; font-size: 38px;'>Anas AI</h1>", unsafe_allow_html=True)
    st.markdown("<p style='color: #94a3b8;'>🚀 تم التطوير بواسطة: أنس إبراهيم | مساعدك الذكي للدراسة والبرمجة</p>", unsafe_allow_html=True)

# 7. التبويبات الرئيسية (الشات العام vs قسم الأسئلة الدراسية والبرمجة)
tab_chat, tab_study = st.tabs(["💬 المحادثة الذكية", "🎓 الأسئلة الدراسية وتعلم البرمجة"])

# ==================== التبويب الثاني: الأسئلة الدراسية والبرمجة ====================
with tab_study:
    st.markdown("### 📚 المركز التعليمي والبرمجي")
    st.write("اختر مسارك التعليمي للوصول للشروحات أو توليد أسئلة دراسية مخصصة:")
    
    with st.container():
        # 1. السن الدراسي
        grade = st.selectbox(
            "1️⃣ اختر السن الدراسي:",
            [
                "اختر الصف الدراسي...",
                "الصف الأول الابتدائي", "الصف الثاني الابتدائي", "الصف الثالث الابتدائي",
                "الصف الرابع الابتدائي", "الصف الخامس الابتدائي", "الصف السادس الابتدائي",
                "الصف الأول الإعدادي", "الصف الثاني الإعدادي", "الصف الثالث الإعدادي",
                "الصف الأول الثانوي", "الصف الثاني الثانوي", "الصف الثالث الثانوي",
                "المرحلة الجامعية"
            ]
        )
        
        # 2. الترم الدراسي
        term = st.radio(
            "2️⃣ اختر الترم الدراسي:",
            ["الترم الأول", "الترم الثاني"]
        )
        
        # 3. نوع التعليم
        edu_type = st.radio(
            "3️⃣ نظام التعليم:",
            ["عربي", "لغات (Languages)"]
        )
        
        if grade != "اختر الصف الدراسي...":
            if st.button("✨ ابدأ المذاكرة والأسئلة لهذا الصف في الشات", type="primary"):
                study_prompt = f"أنا طالب في {grade} - {term} - نظام تعليم ({edu_type}). ساعدني في المذاكرة واسألني أسئلة تدريبية في منهجي."
                st.session_state.messages.append({"role": "user", "content": study_prompt})
                st.info("✅ تم تجهيز Anas AI لمنهجك! انتقل لتبويب (المحادثة الذكية) بالأعلى للبدء.")

    st.divider()

    # 4. قسم تعلم البرمجة ولينكات الشرح الكاملة
    with st.expander("4️⃣ 💻 تعلم البرمجة بالكامل (مسارات وروابط مجانية)", expanded=True):
        st.markdown("اختر المسار البرمجي للوصول لأفضل مصادر الشرح المجانية بالكامل:")
        
        prog_col1, prog_col2 = st.columns(2)
        with prog_col1:
            st.markdown("""
            <div class="prog-card">
                <h4>🐍 أساسيات البرمجة و Python</h4>
                <p>تعلم البرمجة من الصفر وحتى بناء مشاريع الذكاء الاصطناعي.</p>
                <a href="https://youtube.com" target="_blank">🔗 كورس بايثون كامل (الزيرو)</a><br>
                <a href="https://w3schools.com" target="_blank">🔗 مرجع W3Schools التفاعلي</a>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown("""
            <div class="prog-card">
                <h4>🌐 تطوير المواقع (Web Development)</h4>
                <p>تعلم HTML, CSS, JavaScript وبناء مواقع متكاملة.</p>
                <a href="https://elzero.org" target="_blank">🔗 مسار الفرونت إند الكامل</a><br>
                <a href="https://freecodecamp.org" target="_blank">🔗 منصة FreeCodeCamp بشهادات مجانية</a>
            </div>
            """, unsafe_allow_html=True)

        with prog_col2:
            st.markdown("""
            <div class="prog-card">
                <h4>🤖 الذكاء الاصطناعي وتعلم الآلة</h4>
                <p>مدخل شامل لبناء نماذج AI وتحليل البيانات.</p>
                <a href="https://kaggle.com" target="_blank">🔗 دورات Kaggle العملية المجانية</a><br>
                <a href="https://huggingface.co" target="_blank">🔗 كورس Hugging Face للنماذج اللغوية</a>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown("""
            <div class="prog-card">
                <h4>📱 تطبيقات الموبايل (Flutter & Dart)</h4>
                <p>برمجة تطبيقات أندرويد وآيفون بكود واحد.</p>
                <a href="https://flutter.dev" target="_blank">🔗 التوثيق الرسمي لـ Flutter</a><br>
                <a href="https://youtube.com" target="_blank">🔗 شروحات Flutter باللغة العربية</a>
            </div>
            """, unsafe_allow_html=True)

# ==================== التبويب الأول: المحادثة الذكية ====================
with tab_chat:
    client = OpenAI(
        base_url="https://groq.com",
        api_key=st.secrets.get("GROQ_API_KEY", "ضع_مفتاح_GROQ_هنا")
    )

    for message in st.session_state.messages:
        avatar = "logo.png" if message["role"] == "assistant" else None
        with st.chat_message(message["role"], avatar=avatar):
            st.markdown(message["content"])

