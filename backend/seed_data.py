"""Rich Iraqi educational seed data (all stages/grades, 5 roles, real 163-page PDF, 5 MP4 videos, 14 timestamps, exams, grades, schedules, live sessions)."""
from __future__ import annotations

import json
from datetime import datetime, timedelta

from backend.config import DEFAULT_ACADEMIC_YEAR, IMAGES_DIR, PDFS_DIR, VIDEOS_DIR
from backend.database import db_session
from backend.rag_engine import index_pdf_file, index_text_source, index_video_segments
from backend.security import generate_qr_token, generate_verify_code, hash_secret


AL_FAIL_CHAPTERS = [
    (0.0, 28.37, "١. المقدّمة الترحيبية", "مرحباً بكم في منصة الأستاذ عامر السكيني التعليمية الذكية، درس قواعد اللغة العربية للصف الرابع العلمي، الوحدة السادسة: موضوع الفاعل، الشرح الشامل بكل التفاصيل."),
    (28.37, 84.74, "٢. تعريف الفاعل وأركان الجملة", "الفاعل هو اسم مرفوع أو في محل رفع، تقدمه فعل مبني للمعلوم، ودل على من فعل الفعل أو اتصف به. أركان الجملة الفعلية: الفعل والفاعل. مثال: جاء الحقُّ، وكتب الطالبُ الدرس."),
    (84.74, 146.83, "٣. الاسم الظاهر والضمير المتّصل", "صور الفاعل: أولاً الاسم الظاهر مثل حضرَ الطالبُ. ثانياً الضمير المتصل بآخر الفعل مثل ضمائر الرفع المتصلة المجموعة في توانينا: تاء الفاعل (قرأتُ القصيدةَ)، واو الجماعة (كتبوا)، ألف الاثنين (كتبا)، نون النسوة (كتبنَ)، ياء المخاطبة (تكتبينَ)، نا المتكلمين (كتبنا)."),
    (146.83, 214.73, "٤. الضمير المستتر والمصدر المؤوّل", "الفرق بين الضمير المتصل والضمير المستتر: الضمير المتصل ظاهر يُرسم في آخر الفعل، أما الضمير المستتر فمخفي غير ظاهر ويُقدّر بعد الفعل وجوباً (مع أمر المفرد المذكر: اكتبْ = أنتَ، والمضارع بالهمزة أكتبُ = أنا، النون نكتبُ = نحنُ، التاء للمخاطب تكتبُ = أنتَ) أو جوازاً (مع الماضي والمضارع للغائب هو والغائبة هي). رابعاً المصدر المؤول مثل يسعدني أن تنجحَ (أن والفعل في محل رفع فاعل وتقديره نجاحُك)."),
    (214.73, 288.21, "٥. علامات رفع الفاعل (الجدول الشامل)", "علامات رفع الفاعل في الرابع العلمي: الضمة الظاهرة (للمفرد وجمع التكسير وجمع المؤنث السالم)، الضمة المقدرة (للمعتل الآخر بالألف للتعذر وبالواو أو الياء للثقل)، الألف (للمثنى: حضر الطالبان)، الواو (لجمع المذكر السالم والأسماء الخمسة: جاء المعلمون / قال أبوك)."),
    (288.21, 354.01, "٦. القواعد الذهبية والتنبيهات الامتحانية", "تنبيه امتحاني مهم: لا تخلط بين تاء الفاعل المتحركة التي تُعرب ضميراً متصلاً في محل رفع فاعل مثل قرأتُ، وبين تاء التأنيث الساكنة التي لا محل لها من الإعراب مثل قرأتْ فاطمةُ."),
    (354.01, 413.82, "٧. تأنيث الفعل — الوجوب", "يجب تأنيث الفعل مع الفاعل وجوباً في حالتين: الأولى إذا كان الفاعل اسماً ظاهراً مؤنثاً حقيقياً غير مفصول عن فعله مثل حضرتْ فاطمةُ. الثانية إذا كان الفاعل ضميراً مستتراً يعود على مؤنث حقيقي أو مجازي مثل الشمسُ أشرقتْ أو زينبُ نجحتْ."),
    (413.82, 478.49, "٨. تأنيث الفعل — الجواز والمقارنة", "يجوز تأنيث الفعل وتذكيره مع الفاعل في حالات: إذا كان الفاعل مؤنثاً مجازياً ظاهراً (طلعَ/طلعتْ الشمسُ)، إذا كان الفاعل مؤنثاً حقيقياً مفصولاً عن فعله بفاصل (حضرَ/حضرتْ اليومَ فاطمةُ)، أو إذا كان الفاعل جمع تكسير."),
    (478.49, 545.96, "٩. الشواهد القرآنية الأربعة المحلَّلة", "الشواهد القرآنية في موضوع الفاعل: قال تعالى (قَالَتِ الْأَعْرَابُ آمَنَّا) — الأعراب اسم جمع تكسير، فجوز تأنيث الفعل. وقال تعالى (وَقَالَ نِسْوَةٌ فِي الْمَدِينَةِ). وقال تعالى (إِذَا جَاءَ نَصْرُ اللَّهِ وَالْفَتْحُ). تحليل الفاعل وعلامة الرفع في كل آية كريمة."),
    (545.96, 608.47, "١٠. الأبيات الشعرية الشاهدة", "شرح الأبيات الشعرية الشاهدة على الفاعل وتأنيث الفعل، مع استخراج الفاعل وبيان صورته وعلامة رفعه الإعرابية بدقة."),
    (608.47, 679.88, "١١. تقويم اللسان ونماذج الإعراب", "تقويم اللسان في الوحدة السادسة مع نماذج إعرابية كاملة للفاعل الاسم الظاهر، الضمير المتصل، الضمير المستتر وجوباً وجوازاً، والمصدر المؤول."),
    (679.88, 755.53, "١٢. حلّ التمرينات (١ و ٢)", "حل التمرين الأول والثاني من موضوع الفاعل للصف الرابع العلمي: استخراج الفاعل وتمييز تاء التأنيث الساكنة من تاء الفاعل مع الضبط الصحيح للفعل الماضي."),
    (755.53, 829.02, "١٣. التمرينات (٣ و ٤) وتحدّي الأبطال", "حل التمرين الثالث والرابع مع أسئلة تحدي الأبطال الامتحانية لتقوية مهارة الإعراب والتمييز بين صور الفاعل."),
    (829.02, 870.0, "١٤. ملخّص الإتقان والخاتمة", "ملخص شامل لإتقان درس الفاعل: تعريف الفاعل، صوره الأربع، علامات رفعه، وجوب وجواز تأنيث الفعل. مع تحيات الأستاذ عامر السكيني."),
]

CURRICULUM_4TH_ARABIC_NOTES = """
الوحدة السادسة — موضوع الفاعل (الصف الرابع العلمي — المنهج العراقي 2026-2027)
إعداد: الأستاذ عامر السكيني

أولاً: تعريف الفاعل
الفاعل اسم مرفوع أو في محل رفع، تقدمه فعل مبني للمعلوم، ودل على من فعل الفعل أو اتصف به.

ثانياً: صور الفاعل (أربع صور رئيسية)
1. الاسم الظاهر: مثل (نجحَ الطالبُ، جاءتْ فاطمةُ، فازَ المتسابقونَ).
2. الضمير المتصل: هو ضمير ظاهر يُرسم متصلاً بآخر الفعل، ومجموع ضمائر الرفع المتصلة في (توانينا):
   - تاء الفاعل المتحركة (تُ، تَ، تِ): قرأتُ القصيدةَ.
   - واو الجماعة: الطلابُ كتبوا الدرسَ.
   - ألف الاثنين: الطالبان كتبا الواجبَ.
   - نون النسوة: الطالباتُ كتبنَ الدرسَ.
   - ياء المخاطبة: أنتِ تكتبينَ الدرسَ.
   - نا المتكلمين: كتبنا الدرسَ.
3. الضمير المستتر: هو ضمير مخفي غير ظاهر في اللفظ أو الكتابة، ويُقدّر بعد الفعل:
   - مستتر وجوباً: لا يجوز إحلال الاسم الظاهر محله، ويكون مع فعل الأمر للمفرد المذكر (اكتبْ = أنتَ)، والفعل المضارع المبدوء بالهمزة (أدرسُ = أنا) أو النون (ندرسُ = نحنُ) أو التاء للمخاطب (تدرسُ = أنتَ).
   - مستتر جوازاً: يجوز إحلال الاسم الظاهر محله، ويكون مع الفعل الماضي والمضارع للغائب (هو) والغائبة (هي) مثل: (محمدُ يحترمُ أستاذهُ).
4. المصدر المؤول: يتكون من (أنْ + الفعل المضارع) أو (ما + الفعل الماضي) مثل: (يُعجبني أنْ تجتهدَ) التقدير: اجتهادُك.

الفرق الدقيق بين الفاعل الضمير المتصل والفاعل الضمير المستتر:
- الضمير المتصل يكون بارزاً مكتوباً في نهاية الفعل ويمكن تمييزه بالعين، مثل التاء في (كتبتُ).
- الضمير المستتر يكون غير مكتوب وغير ملفوظ وإنما يُفهم من سياق الكلام ويُقدّر بضمير رفع منفصل، مثل الفاعل المستتر وجوباً في (أكتبُ) وتقديره (أنا).

ثالثاً: علامات رفع الفاعل
- الضمة الظاهرة: المفرد، جمع التكسير، جمع المؤنث السالم.
- الضمة المقدرة: المعتل الآخر بالألف للتعذر (يسعى الفتى)، والواو والياء للثقل (يدعو الداعي).
- الألف: المثنى (حضر الطالبانِ).
- الواو: جمع المذكر السالم والأسماء الخمسة (حضر المعلمونَ / جاء أخوك).

رابعاً: حكم تأنيث الفعل مع الفاعل
- وجوباً: إذا كان الفاعل مؤنثاً حقيقياً ظاهراً متصلاً بفعله دون فاصل، أو ضميراً مستتراً يعود على مؤنث حقيقي أو مجازي.
- جوازاً: إذا كان الفاعل مؤنثاً مجازياً ظاهراً، أو مؤنثاً حقيقياً مفصولاً عن الفعل بفاصل، أو جمع تكسير.
"""

CURRICULUM_6TH_ARABIC_NOTES = """
منهج السادس العلمي — قواعد اللغة العربية (معزول تماماً عن منهج الرابع العلمي)
أسلوب الاستفهام:
- الاستفهام الحقيقي ينقسم إلى تصديقي وتصوري.
- أسماء الاستفهام الدالة على العاقل (مَن، مَن ذا) وغير العاقل (ما، ماذا) تُعرب مبتدأ إذا تلاها فعل لازم، أو فعل متعدٍ استوفى مفعوله، أو اسم نكرة، أو شبه جملة.
- أسلوب النفي بأداة (ليس) وأدوات الجزم (لم، لمّا، لن).
"""


def seed_if_empty() -> None:
    with db_session() as conn:
        count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if count > 0:
            return

    with db_session() as conn:
        # 1. Academic Year
        conn.execute("INSERT INTO academic_years (name, is_current) VALUES (?, 1)", (DEFAULT_ACADEMIC_YEAR,))

        # 2. All Iraqi Stages & Grades (Section 3)
        stages_data = [
            ("الابتدائية", 1, [
                ("الأول الابتدائي", "", 1), ("الثاني الابتدائي", "", 2), ("الثالث الابتدائي", "", 3),
                ("الرابع الابتدائي", "", 4), ("الخامس الابتدائي", "", 5), ("السادس الابتدائي", "", 6),
            ]),
            ("المتوسطة", 2, [
                ("الأول المتوسط", "", 1), ("الثاني المتوسط", "", 2), ("الثالث المتوسط", "", 3),
            ]),
            ("الإعدادية", 3, [
                ("الرابع العلمي", "علمي", 1), ("الخامس العلمي", "علمي", 2), ("السادس العلمي", "علمي", 3),
                ("الرابع الأدبي", "أدبي", 4), ("الخامس الأدبي", "أدبي", 5), ("السادس الأدبي", "أدبي", 6),
            ]),
        ]
        stage_ids = {}
        grade_ids = {}
        section_ids = {}
        for st_name, st_order, grades in stages_data:
            sc = conn.execute("INSERT INTO stages (name, sort_order, ai_enabled) VALUES (?, ?, 1)", (st_name, st_order))
            st_id = sc.lastrowid
            stage_ids[st_name] = st_id
            for g_name, branch, g_order in grades:
                gc = conn.execute(
                    "INSERT INTO grades (stage_id, name, branch, sort_order, ai_enabled) VALUES (?, ?, ?, ?, 1)",
                    (st_id, g_name, branch, g_order),
                )
                gid = gc.lastrowid
                grade_ids[g_name] = gid
                for sec_name in ("أ", "ب"):
                    secc = conn.execute("INSERT INTO sections (grade_id, name) VALUES (?, ?)", (gid, sec_name))
                    section_ids[(g_name, sec_name)] = secc.lastrowid

        g4_sci = grade_ids["الرابع العلمي"]
        g6_sci = grade_ids["السادس العلمي"]
        prep_stage_id = stage_ids["الإعدادية"]

        # 3. Users (All 5 Roles)
        def mk_user(username, full_name, phone, email, pw, role, pin=""):
            cur = conn.execute(
                "INSERT INTO users (username, full_name, phone, email, password_hash, pin_hash, role, is_active) VALUES (?, ?, ?, ?, ?, ?, ?, 1)",
                (username, full_name, phone, email, hash_secret(pw), hash_secret(pin) if pin else "", role),
            )
            return cur.lastrowid

        director_id = mk_user("amer", "الأستاذ عامر السكيني", "07816664566", "amer@skyny-edu.iq", "Amer@2027", "general_director", "123456")
        supervisor_id = mk_user("supervisor", "أ. حيدر الكاظمي — المشرف الإداري", "07701112233", "supervisor@skyny-edu.iq", "Super@2027", "admin_supervisor")
        teacher_ar_id = mk_user("teacher_ar", "الأستاذ عامر السكيني (مدرس العربية)", "07816664566", "arabic@skyny-edu.iq", "Teacher@2027", "teacher")
        teacher_math_id = mk_user("teacher_math", "الأستاذ مرتضى العبيدي", "07802223344", "math@skyny-edu.iq", "Teacher@2027", "teacher")
        teacher_phys_id = mk_user("teacher_phys", "الأستاذة زينب الجبوري", "07713334455", "phys@skyny-edu.iq", "Teacher@2027", "teacher")

        conn.execute(
            "INSERT INTO teacher_profiles (user_id, specialization, bio, phone_public) VALUES (?, ?, ?, ?)",
            (teacher_ar_id, "اللغة العربية", "مؤلف الموسوعة الشاملة في اللغة العربية ومؤسس منصة الأستاذ عامر السكيني التعليمية الذكية.", "07816664566"),
        )
        conn.execute(
            "INSERT INTO teacher_profiles (user_id, specialization, bio, phone_public) VALUES (?, ?, ?, ?)",
            (teacher_math_id, "الرياضيات", "مدرس الرياضيات للمرحلة الإعدادية — تخصص التفاضل والمتجهات.", "07802223344"),
        )
        conn.execute(
            "INSERT INTO teacher_profiles (user_id, specialization, bio, phone_public) VALUES (?, ?, ?, ?)",
            (teacher_phys_id, "الفيزياء", "مدرسة الفيزياء — شرح تطبيقي للمسائل الوزارية والتجارب.", "07713334455"),
        )

        # Students
        s1_id = mk_user("student1", "علي محمد جاسم", "07821001001", "ali@student.iq", "Student@2027", "student", "123456")
        s2_id = mk_user("student2", "زهراء حسن كريم", "07821001002", "zahraa@student.iq", "Student@2027", "student", "234567")
        s3_id = mk_user("student3", "حسين سعدون كاظم", "07821001003", "hussein@student.iq", "Student@2027", "student", "345678")
        s4_id = mk_user("student4", "مريم عادل ناصر", "07821001004", "mariam@student.iq", "Student@2027", "student", "456789")

        for uid, code, sec_name, pts, activated in [
            (s1_id, "AMR-2027-001", "أ", 940, 1),
            (s2_id, "AMR-2027-002", "أ", 985, 1),
            (s3_id, "AMR-2027-003", "ب", 870, 1),
            (s4_id, "AMR-2027-004", "أ", 915, 0),
        ]:
            conn.execute(
                """
                INSERT INTO student_profiles (user_id, student_code, academic_year, stage_id, grade_id, section_id, qr_token, qr_version, qr_activated, max_devices, points)
                VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?, 3, ?)
                """,
                (uid, code, DEFAULT_ACADEMIC_YEAR, prep_stage_id, g4_sci, section_ids[("الرابع العلمي", sec_name)], generate_qr_token(), activated, pts),
            )

        # Parent account linked to Ali (student1)
        parent1_id = mk_user("parent1", "محمد جاسم (ولي الأمر)", "07829990001", "parent1@skyny-edu.iq", "Parent@2027", "parent")
        conn.execute(
            "INSERT INTO parent_student_links (parent_id, student_id, relation) VALUES (?, ?, ?)",
            (parent1_id, s1_id, "الأب"),
        )

        # 4. Subjects for 4th Scientific + 6th Scientific (for strict isolation testing)
        def mk_subj(gid, tid, name, code, desc, order=1):
            return conn.execute(
                "INSERT INTO subjects (grade_id, teacher_id, name, code, academic_year, description, is_ai_enabled, sort_order) VALUES (?, ?, ?, ?, ?, ?, 1, ?)",
                (gid, tid, name, code, DEFAULT_ACADEMIC_YEAR, desc, order),
            ).lastrowid

        subj_ar4 = mk_subj(g4_sci, teacher_ar_id, "اللغة العربية", "ARB-4S", "القواعد والأدب والنصوص والبلاغة — المنهج العراقي المعتمد للرابع العلمي.", 1)
        subj_math4 = mk_subj(g4_sci, teacher_math_id, "الرياضيات", "MTH-4S", "المنطق الرياضي، المعادلات، الأسس والجذور، المتجهات وحساب المثلثات.", 2)
        subj_phys4 = mk_subj(g4_sci, teacher_phys_id, "الفيزياء", "PHY-4S", "الميكانيك، قوانين نيوتن، البصريات والانكسار والعدسات.", 3)
        subj_chem4 = mk_subj(g4_sci, teacher_phys_id, "الكيمياء", "CHM-4S", "المفاهيم الأساسية والغازات والكيمياء العضوية.", 4)
        subj_eng4 = mk_subj(g4_sci, teacher_ar_id, "اللغة الإنكليزية", "ENG-4S", "الوحدات الدراسية، القواعد، القطع والاستيعاب.", 5)
        subj_ar6 = mk_subj(g6_sci, teacher_ar_id, "اللغة العربية", "ARB-6S", "الاستفهام، النفي، التقديم والتأخير، التوكيد — السادس العلمي.", 1)

        # Chapters
        ch_fail = conn.execute("INSERT INTO chapters (subject_id, title, sort_order) VALUES (?, ?, 1)", (subj_ar4, "الوحدة السادسة: الفاعل")).lastrowid
        ch_mafool = conn.execute("INSERT INTO chapters (subject_id, title, sort_order) VALUES (?, ?, 2)", (subj_ar4, "الوحدة السابعة: المفعول به")).lastrowid
        ch_math1 = conn.execute("INSERT INTO chapters (subject_id, title, sort_order) VALUES (?, ?, 1)", (subj_math4, "الفصل الثاني: المعادلات والمتباينات")).lastrowid
        ch_phys1 = conn.execute("INSERT INTO chapters (subject_id, title, sort_order) VALUES (?, ?, 1)", (subj_phys4, "الفصل الأول: قوانين الحركة والقوة")).lastrowid

        # 5. Real Lectures & Videos
        def file_size(p):
            return p.stat().st_size if p.exists() else 0

        full_mp4 = VIDEOS_DIR / "al_fail_full_720p.mp4"
        p1_mp4 = VIDEOS_DIR / "al_fail_part1.mp4"
        p2_mp4 = VIDEOS_DIR / "al_fail_part2.mp4"
        p3_mp4 = VIDEOS_DIR / "al_fail_part3.mp4"
        p4_mp4 = VIDEOS_DIR / "al_fail_part4.mp4"
        pdf_main = PDFS_DIR / "malzama_arabic_4th_amer.pdf"
        poster_img = IMAGES_DIR / "al_fail_poster.jpg"

        lec_full = conn.execute(
            """
            INSERT INTO lectures (subject_id, chapter_id, teacher_id, grade_id, academic_year, title, summary, status, allow_download, access_tier, offline_ttl_days, views_count, downloads_count)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'published', 1, 'free', 45, 1420, 385)
            """,
            (subj_ar4, ch_fail, teacher_ar_id, g4_sci, DEFAULT_ACADEMIC_YEAR,
             "الفاعل — الشرح الشامل بكل التفاصيل (14:30)",
             "شرح كامل ومفصل لموضوع الفاعل للرابع العلمي: تعريف الفاعل، صوره الأربع (الاسم الظاهر، الضمير المتصل، الضمير المستتر وجوباً وجوازاً، المصدر المؤول)، علامات الرفع، وتأنيث الفعل مع الشواهد والإعراب وحل التمرينات."),
        ).lastrowid
        vid_full = conn.execute(
            """
            INSERT INTO videos (lecture_id, title, file_path, poster_path, duration_sec, file_size_bytes, quality_label)
            VALUES (?, ?, ?, ?, 870, ?, '720p HD')
            """,
            (lec_full, "الفاعل — الشرح الشامل 720p HD", "videos/al_fail_full_720p.mp4", "images/al_fail_poster.jpg" if poster_img.exists() else "", file_size(full_mp4)),
        ).lastrowid

        for s_t, e_t, ch_title, txt in AL_FAIL_CHAPTERS:
            conn.execute(
                "INSERT INTO video_transcripts (video_id, lecture_id, start_sec, end_sec, chapter_title, transcript_text) VALUES (?, ?, ?, ?, ?, ?)",
                (vid_full, lec_full, s_t, e_t, ch_title, txt),
            )

        # 4 Part Lectures for fast mobile offline download
        parts_info = [
            ("الفاعل — الجزء 1: التعريف وصور الفاعل", "videos/al_fail_part1.mp4", p1_mp4, 215, "تعريف الفاعل، الاسم الظاهر، الضمير المتصل والضمير المستتر والمصدر المؤول.", "free"),
            ("الفاعل — الجزء 2: علامات الرفع وتأنيث الفعل", "videos/al_fail_part2.mp4", p2_mp4, 260, "الضمة الظاهرة والمقدرة والألف والواو، ووجوب وجواز تأنيث الفعل مع الفاعل.", "free"),
            ("الفاعل — الجزء 3: الشواهد القرآنية والشعرية والإعراب", "videos/al_fail_part3.mp4", p3_mp4, 210, "تحليل الشواهد القرآنية والأبيات الشعرية وتقويم اللسان ونماذج الإعراب.", "paid"),
            ("الفاعل — الجزء 4: حل التمرينات وتحدي الأبطال", "videos/al_fail_part4.mp4", p4_mp4, 195, "حلول التمرينات الوزارية والنموذجية مع أسئلة تحدي الأبطال.", "free"),
        ]
        for title, rel_path, real_p, dur, summ, tier in parts_info:
            lid = conn.execute(
                """
                INSERT INTO lectures (subject_id, chapter_id, teacher_id, grade_id, academic_year, title, summary, status, allow_download, access_tier, offline_ttl_days, views_count, downloads_count)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'published', 1, ?, 30, 620, 195)
                """,
                (subj_ar4, ch_fail, teacher_ar_id, g4_sci, DEFAULT_ACADEMIC_YEAR, title, summ, tier),
            ).lastrowid
            conn.execute(
                "INSERT INTO videos (lecture_id, title, file_path, poster_path, duration_sec, file_size_bytes, quality_label) VALUES (?, ?, ?, ?, ?, ?, '720p HD')",
                (lid, title, rel_path, "images/al_fail_poster.jpg" if poster_img.exists() else "", dur, file_size(real_p)),
            )

        # Scheduled future lecture & Math/Physics sample lectures
        next_week = (datetime.now() + timedelta(days=5)).strftime("%Y-%m-%d 18:00")
        conn.execute(
            """
            INSERT INTO lectures (subject_id, chapter_id, teacher_id, grade_id, academic_year, title, summary, status, scheduled_at, allow_download, access_tier, views_count, downloads_count)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'scheduled', ?, 1, 'free', 0, 0)
            """,
            (subj_ar4, ch_mafool, teacher_ar_id, g4_sci, DEFAULT_ACADEMIC_YEAR,
             "المفعول به — حالات التقديم الوجوبي والجوازي",
             "محاضرة مجدولة قادمة تشرح حالات تقديم المفعول به على فعله وجوباً وجوازاً مع الشواهد.", next_week),
        )
        conn.execute(
            """
            INSERT INTO lectures (subject_id, chapter_id, teacher_id, grade_id, academic_year, title, summary, status, allow_download, access_tier, views_count, downloads_count)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'published', 1, 'free', 340, 88)
            """,
            (subj_math4, ch_math1, teacher_math_id, g4_sci, DEFAULT_ACADEMIC_YEAR,
             "المعادلات الخطية والتربيعية والمتباينات",
             "شرح حل المعادلات ذات المتغير الواحد مع أمثلة تطبيقية وتمارين الكتاب."),
        )
        conn.execute(
            """
            INSERT INTO lectures (subject_id, chapter_id, teacher_id, grade_id, academic_year, title, summary, status, allow_download, access_tier, views_count, downloads_count)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'published', 1, 'free', 295, 72)
            """,
            (subj_phys4, ch_phys1, teacher_phys_id, g4_sci, DEFAULT_ACADEMIC_YEAR,
             "قوانين نيوتن للحركة وتحليل القوى",
             "تطبيقات عملية على القانون الأول والثاني والثالث لنيوتن مع حل المسائل."),
        )

        # Main 163-page PDF Handout file
        pdf_file_id = conn.execute(
            """
            INSERT INTO files (lecture_id, subject_id, grade_id, file_type, title, file_path, file_size_bytes, page_count, downloads_count)
            VALUES (?, ?, ?, 'handout', ?, ?, ?, 163, 742)
            """,
            (lec_full, subj_ar4, g4_sci,
             "ملزمة اللغة العربية الشاملة — الرابع الإعدادي (الأستاذ عامر السكيني)",
             "pdfs/malzama_arabic_4th_amer.pdf", file_size(pdf_main)),
        ).lastrowid

        # Watch log seed for student1
        conn.execute(
            "INSERT INTO watch_logs (student_id, lecture_id, video_id, last_position_sec, progress_percent, completed) VALUES (?, ?, ?, 214, 25, 0)",
            (s1_id, lec_full, vid_full),
        )

        # 6. Exams (Ministerial/Monthly + Quiz) & Homework
        exam_id = conn.execute(
            """
            INSERT INTO exams (subject_id, grade_id, teacher_id, title, exam_type, duration_minutes, total_marks, is_published, is_ai_generated)
            VALUES (?, ?, ?, ?, 'ministerial', 30, 100, 1, 0)
            """,
            (subj_ar4, g4_sci, teacher_ar_id, "الاختبار الوزاري الشامل — موضوع الفاعل (الوحدة السادسة)"),
        ).lastrowid

        exam_qs = [
            ("mcq", "ما علامة رفع الفاعل في جملة «حَضَرَ الطالبانِ إلى القاعةِ»؟",
             ["الضمة الظاهرة", "الألف لأنه مثنى", "الواو لأنه جمع مذكر سالم", "الفتحة"], "الألف لأنه مثنى", "", 25, "علامات رفع الفاعل", "سؤال وزاري رسمي معتمد"),
            ("mcq", "في جملة «قَرَأْتُ القصيدةَ» التاء المتصلة بالفعل هي:",
             ["تاء الفاعل (ضمير متصل)", "تاء التأنيث الساكنة", "تاء القسم", "ضمير مستتر"], "تاء الفاعل (ضمير متصل)", "", 25, "الضمير المتصل", "سؤال وزاري رسمي معتمد"),
            ("true_false", "الفاعل في جملة «أكتبُ الدرسَ» هو ضمير مستتر وجوباً تقديره (أنا).",
             ["صح", "خطأ"], "صح", "", 25, "الضمير المستتر", "سؤال وزاري رسمي معتمد"),
            ("written", "اذكر الفرق بين الفاعل الضمير المتصل والفاعل الضمير المستتر مع مثال معرب.",
             [], "", "المتصل ظاهر يُرسم بآخر الفعل، والمستتر مخفي يُقدر وجوباً أو جوازاً، مع إعراب صحيح.", 25, "الضمير المتصل والمستتر", "سؤال رسمي من المنهج"),
        ]
        for idx, (qt, txt, opts, ans, rub, marks, tag, badge) in enumerate(exam_qs, start=1):
            conn.execute(
                """
                INSERT INTO exam_questions (exam_id, question_type, question_text, options_json, correct_answer, model_rubric, marks, topic_tag, source_badge, sort_order)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (exam_id, qt, txt, json.dumps(opts, ensure_ascii=False), ans, rub, marks, tag, badge, idx),
            )

        # Past attempt for student1 (so weakness analytics has real data immediately)
        q_rows = conn.execute("SELECT id FROM exam_questions WHERE exam_id = ? ORDER BY sort_order", (exam_id,)).fetchall()
        sample_answers = {
            str(q_rows[0]["id"]): "الألف لأنه مثنى",
            str(q_rows[1]["id"]): "تاء التأنيث الساكنة",  # intentional miss for weakness analytics
            str(q_rows[2]["id"]): "صح",
            str(q_rows[3]["id"]): "الضمير المتصل يتصل بالفعل مثل كتبتُ، والمستتر مخفي مثل أكتبُ تقديره أنا.",
        }
        conn.execute(
            """
            INSERT INTO exam_attempts (exam_id, student_id, submitted_at, auto_score, manual_score, total_score, max_score, percentage, grading_status, answers_json, teacher_notes)
            VALUES (?, ?, datetime('now', '-2 days'), 50, 22, 72, 100, 72, 'graded', ?, 'ممتاز يا علي، راجع الفرق بين تاء الفاعل وتاء التأنيث الساكنة.')
            """,
            (exam_id, s1_id, json.dumps(sample_answers, ensure_ascii=False)),
        )

        # Homework
        due_date = (datetime.now() + timedelta(days=4)).strftime("%Y-%m-%d 23:59")
        hw1 = conn.execute(
            """
            INSERT INTO homework (subject_id, grade_id, lecture_id, teacher_id, title, description, due_at, max_score)
            VALUES (?, ?, ?, ?, ?, ?, ?, 10)
            """,
            (subj_ar4, g4_sci, lec_full, teacher_ar_id,
             "واجب الوحدة السادسة: استخراج الفاعل وتبيين صورته",
             "استخرج الفاعل من خمس جمل فعلية وبيّن صورته (اسم ظاهر، ضمير متصل، ضمير مستتر وجوباً/جوازاً، مصدر مؤول) مع علامة الرفع.",
             due_date),
        ).lastrowid
        conn.execute(
            """
            INSERT INTO homework_submissions (homework_id, student_id, answer_text, score, teacher_feedback, status, graded_at)
            VALUES (?, ?, ?, 9.5, 'حل مرتب وواضح وإعراب دقيق جداً.', 'graded', datetime('now', '-1 day'))
            """,
            (hw1, s1_id, "1- كتب الطالب: الطالبُ (اسم ظاهر). 2- قرأتُ: التاء (ضمير متصل). 3- ندرسُ: (ضمير مستتر وجوباً تقديره نحن)."),
        )

        # 7. Iraqi Gradebook (grade_records) — Ready for immediate download (.xlsx / .csv / PDF)!
        grade_seed = [
            (s1_id, subj_ar4, 92, 95, 93.5, 94, 90, 96, 93, 93.5, 95, 94.3, 9.5, 88, "ناجح — متفوق", "مستوى ممتاز جداً في القواعد والإعراب."),
            (s1_id, subj_math4, 86, 88, 87, 85, 89, 91, 90, 87.3, 88, 87.7, 9.0, 85, "ناجح — جيد جداً", "يحتاج تدريباً إضافياً في المتجهات."),
            (s1_id, subj_phys4, 90, 89, 89.5, 91, 88, 92, 90, 90.2, 91, 90.6, 9.2, 89, "ناجح — متفوق", "متميز في حل المسائل."),
            (s2_id, subj_ar4, 97, 98, 97.5, 99, 96, 99, 97.5, 98.0, 98, 98.0, 10.0, 98, "ناجح — الأولى على الصف", "أداء استثنائي في الإعراب والأدب."),
            (s2_id, subj_math4, 95, 94, 94.5, 96, 95, 97, 96, 95.5, 96, 95.8, 9.8, 95, "ناجح — متفوق", "دقة عالية في الخطوات."),
            (s3_id, subj_ar4, 78, 82, 80, 79, 84, 80, 82, 80.3, 81, 80.7, 8.5, 78, "ناجح — جيد", "تحسن ملحوظ في الفصل الثاني."),
            (s4_id, subj_ar4, 88, 90, 89, 87, 91, 89, 90, 88.7, 90, 89.4, 9.0, 86, "ناجح — جيد جداً", "التزام ممتاز بالواجبات."),
        ]
        for (st_uid, sub_id, m1, m2, c1, mid, c2m1, c2m2, c2, sae, fin, fscore, hwa, oea, status_txt, note) in grade_seed:
            conn.execute(
                """
                INSERT INTO grade_records
                (student_id, subject_id, grade_id, academic_year, month1, month2, course1_avg, midyear, course2_month1, course2_month2, course2_avg, annual_endeavor, final_exam, final_score, homework_avg, online_exams_avg, grade_status, teacher_note)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (st_uid, sub_id, g4_sci, DEFAULT_ACADEMIC_YEAR, m1, m2, c1, mid, c2m1, c2m2, c2, sae, fin, fscore, hwa, oea, status_txt, note),
            )

        # 8. Student Q&A
        conn.execute(
            """
            INSERT INTO student_questions (student_id, lecture_id, subject_id, question_text, teacher_reply, replied_by, replied_at)
            VALUES (?, ?, ?, ?, ?, ?, datetime('now', '-6 hours'))
            """,
            (s1_id, lec_full, subj_ar4, "أستاذ، هل يجوز تأنيث الفعل إذا كان الفاعل جمع تكسير؟",
             "نعم يا علي، يجوز التأنيث والتذكير مع جمع التكسير، كما في قوله تعالى: (قَالَتِ الْأَعْرَابُ) و(وَقَالَ نِسْوَةٌ).", teacher_ar_id),
        )

        # 9. Weekly Timetable
        schedule_rows = [
            ("الأحد", "08:30", "09:15", subj_ar4, teacher_ar_id, "قاعة 4-أ / بث مباشر"),
            ("الأحد", "09:20", "10:05", subj_math4, teacher_math_id, "قاعة 4-أ"),
            ("الاثنين", "08:30", "09:15", subj_phys4, teacher_phys_id, "مختبر الفيزياء"),
            ("الثلاثاء", "10:15", "11:00", subj_ar4, teacher_ar_id, "قاعة 4-أ — مراجعة وإعراب"),
            ("الأربعاء", "09:20", "10:05", subj_chem4, teacher_phys_id, "قاعة 4-أ"),
            ("الخميس", "08:30", "09:15", subj_eng4, teacher_ar_id, "قاعة 4-أ"),
        ]
        for day, st_t, en_t, sid, tid, room in schedule_rows:
            conn.execute(
                "INSERT INTO weekly_schedules (grade_id, section_id, subject_id, teacher_id, day_of_week, start_time, end_time, room_or_link) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (g4_sci, section_ids[("الرابع العلمي", "أ")], sid, tid, day, st_t, en_t, room),
            )

        # 10. Live Broadcast Session
        live_time = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d 20:00")
        live_id = conn.execute(
            """
            INSERT INTO live_sessions (subject_id, grade_id, teacher_id, title, scheduled_at, status, room_code, stream_url)
            VALUES (?, ?, ?, ?, ?, 'live', 'LIVE-AR4-01', '/api/media/video/1')
            """,
            (subj_ar4, g4_sci, teacher_ar_id, "مراجعة مباشرة للوحدة السادسة — الفاعل وحل أسئلة الطلاب", live_time),
        ).lastrowid
        conn.execute("INSERT INTO live_attendance (session_id, student_id) VALUES (?, ?)", (live_id, s1_id))
        conn.execute(
            "INSERT INTO live_questions (session_id, student_id, question_text, answer_text) VALUES (?, ?, ?, ?)",
            (live_id, s1_id, "هل المصدر المؤول يعرب دائماً في محل رفع فاعل؟", "يعرب في محل رفع فاعل إذا وقع بعد فعل مبني للمعلوم يتطلب فاعلاً مثل: يسعدني أن تنجحَ."),
        )

        # 11. Certificate
        conn.execute(
            """
            INSERT INTO certificates (student_id, grade_id, subject_id, course_title, achievement_text, score_percent, verify_code, issued_by)
            VALUES (?, ?, ?, ?, ?, 94.3, ?, ?)
            """,
            (s1_id, g4_sci, subj_ar4, "دورة قواعد اللغة العربية — الوحدة السادسة (الفاعل)",
             "لإتمامه جميع المحاضرات والاختبارات الإلكترونية بتفوق متميز", generate_verify_code(), director_id),
        )

        # 12. Subscriptions & Iraqi Payments
        starts = datetime.now().strftime("%Y-%m-%d")
        expires = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")
        sub1 = conn.execute(
            "INSERT INTO subscriptions (student_id, plan_type, grade_id, subject_id, amount_iqd, status, starts_at, expires_at) VALUES (?, 'stage', ?, NULL, 45000, 'active', ?, ?)",
            (s1_id, g4_sci, starts, expires),
        ).lastrowid
        conn.execute(
            "INSERT INTO payments (subscription_id, student_id, amount_iqd, gateway, transaction_ref, status) VALUES (?, ?, 45000, 'zaincash', 'ZC-IQ-2026-88412', 'completed')",
            (sub1, s1_id),
        )
        sub2 = conn.execute(
            "INSERT INTO subscriptions (student_id, plan_type, grade_id, subject_id, amount_iqd, status, starts_at, expires_at) VALUES (?, 'monthly', ?, ?, 25000, 'active', ?, ?)",
            (s2_id, g4_sci, subj_ar4, starts, expires),
        ).lastrowid
        conn.execute(
            "INSERT INTO payments (subscription_id, student_id, amount_iqd, gateway, transaction_ref, status) VALUES (?, ?, 25000, 'qicard', 'QI-IQ-2026-99104', 'completed')",
            (sub2, s2_id),
        )

        # 13. Notifications
        notifs = [
            (s1_id, "", g4_sci, "lecture", "تم نشر محاضرة جديدة", "الفاعل — الشرح الشامل بكل التفاصيل متاح الآن للمشاهدة والتحميل دون إنترنت.", "lectures"),
            (s1_id, "", g4_sci, "exam", "ظهور نتيجة الاختبار", "حصلت على 72/100 في الاختبار الوزاري الشامل — موضوع الفاعل.", "exams"),
            (s1_id, "", g4_sci, "homework", "واجب منزلي جديد", "واجب الوحدة السادسة: استخراج الفاعل وتبيين صورته (آخر موعد بعد 4 أيام).", "homework"),
            (parent1_id, "parent", None, "grade", "تحديث سجل درجات ابنكم علي", "تم اعتماد درجات الفصل الثاني لمادة اللغة العربية (94.3 — متفوق).", "parent"),
            (director_id, "general_director", None, "system", "المنصة جاهزة للعمل", "تمت فهرسة ملزمة اللغة العربية (163 صفحة) وتفعيل المساعد الذكي بنظام RAG.", "admin"),
        ]
        for uid, rt, gt, et, tit, body, lv in notifs:
            conn.execute(
                "INSERT INTO notifications (user_id, role_target, grade_target, event_type, title, body, link_view) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (uid, rt, gt, et, tit, body, lv),
            )

        # 14. AI Default Settings
        ai_defaults = [
            ("enabled", json.dumps(True), 0),
            ("daily_limit_per_student", json.dumps(50), 0),
            ("model_name", json.dumps("gemini-2.5-flash"), 0),
            ("strict_grade_isolation", json.dumps(True), 0),
            ("gemini_api_key", "", 1),
            ("openai_api_key", "", 1),
        ]
        for k, v, sec in ai_defaults:
            conn.execute("INSERT OR IGNORE INTO ai_settings (key, value, is_secret) VALUES (?, ?, ?)", (k, v, sec))

        # 15. AI Knowledge Sources records
        src_curr4 = conn.execute(
            "INSERT INTO ai_sources (title, source_type, grade_id, subject_id, academic_year, lecture_id) VALUES (?, 'curriculum', ?, ?, ?, ?)",
            ("ملخص المنهج المعتمد: الوحدة السادسة — الفاعل (الرابع العلمي)", g4_sci, subj_ar4, DEFAULT_ACADEMIC_YEAR, lec_full),
        ).lastrowid
        src_vid4 = conn.execute(
            "INSERT INTO ai_sources (title, source_type, grade_id, subject_id, academic_year, lecture_id, video_id) VALUES (?, 'video_transcript', ?, ?, ?, ?, ?)",
            ("تفريغ فيديو: الفاعل — الشرح الشامل (14:30)", g4_sci, subj_ar4, DEFAULT_ACADEMIC_YEAR, lec_full, vid_full),
        ).lastrowid
        src_pdf4 = conn.execute(
            "INSERT INTO ai_sources (title, source_type, grade_id, subject_id, academic_year, lecture_id, file_id) VALUES (?, 'pdf', ?, ?, ?, ?, ?)",
            ("ملزمة اللغة العربية الشاملة — الرابع الإعدادي (163 صفحة)", g4_sci, subj_ar4, DEFAULT_ACADEMIC_YEAR, lec_full, pdf_file_id),
        ).lastrowid
        src_curr6 = conn.execute(
            "INSERT INTO ai_sources (title, source_type, grade_id, subject_id, academic_year) VALUES (?, 'curriculum', ?, ?, ?)",
            ("منهج السادس العلمي — الاستفهام والنفي", g6_sci, subj_ar6, DEFAULT_ACADEMIC_YEAR),
        ).lastrowid

    # Index RAG knowledge outside the initial transaction
    index_text_source(
        src_curr4,
        CURRICULUM_4TH_ARABIC_NOTES,
        grade_id=g4_sci,
        subject_id=subj_ar4,
        academic_year=DEFAULT_ACADEMIC_YEAR,
        heading="الفاعل: التعريف والصور والضمير المتصل والمستتر",
        page_number=1,
    )
    index_video_segments(
        src_vid4,
        grade_id=g4_sci,
        subject_id=subj_ar4,
        academic_year=DEFAULT_ACADEMIC_YEAR,
        segments=[
            {"start_sec": s, "end_sec": e, "chapter_title": t, "transcript_text": txt}
            for s, e, t, txt in AL_FAIL_CHAPTERS
        ],
    )
    if pdf_main.exists():
        index_pdf_file(
            src_pdf4,
            pdf_main,
            grade_id=g4_sci,
            subject_id=subj_ar4,
            academic_year=DEFAULT_ACADEMIC_YEAR,
        )
    index_text_source(
        src_curr6,
        CURRICULUM_6TH_ARABIC_NOTES,
        grade_id=g6_sci,
        subject_id=subj_ar6,
        academic_year=DEFAULT_ACADEMIC_YEAR,
        heading="السادس العلمي: أسلوب الاستفهام والنفي",
        page_number=1,
    )


    from backend.primary_interm_seed import seed_primary_and_intermediate
    seed_primary_and_intermediate()
