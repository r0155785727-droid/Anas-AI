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
