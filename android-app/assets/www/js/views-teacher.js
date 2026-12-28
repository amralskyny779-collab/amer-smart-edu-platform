/* Teacher Dashboard: Upload lectures/videos/PDFs, create exams, grade homework/written questions, Iraqi gradebook editor & download, reply to student questions */
window.TeacherViews = {
  async renderTeacherPortal(container) {
    const grades = window.AppState.curriculum.grades || [];
    const subjects = window.AppState.curriculum.subjects || [];
    const qsRes = await apiFetch('/api/questions').catch(() => ({ questions: [] }));
    const hwRes = await apiFetch('/api/homework').catch(() => ({ homework: [] }));
    const examsRes = await apiFetch('/api/exams').catch(() => ({ exams: [] }));
    const studentsRes = await apiFetch('/api/users?role=student').catch(() => ({ users: [] }));

    container.innerHTML = `
      <div class="card-header">
        <div>
          <h2>لوحة تحكم المدرس</h2>
          <p class="text-muted" style="font-size:13px;">رفع المحاضرات والملازم، إنشاء الاختبارات والواجبات، رصد وتنزيل الدرجات، والرد على أسئلة الطلاب</p>
        </div>
        <div class="flex gap-2 flex-wrap">
          <button class="btn btn-gold btn-sm" onclick="downloadGrades('xlsx')">تنزيل الدرجات Excel</button>
          <button class="btn btn-outline btn-sm" onclick="downloadGrades('pdf')">PDF رسمي</button>
        </div>
      </div>

      <div class="tabs">
        <button id="t-tab-upload" class="tab-btn active" onclick="switchTeacherTab('upload')">رفع محاضرة وملازم</button>
        <button id="t-tab-grades" class="tab-btn" onclick="switchTeacherTab('grades')">رصد وتنزيل الدرجات</button>
        <button id="t-tab-exams" class="tab-btn" onclick="switchTeacherTab('exams')">الاختبارات والواجبات</button>
        <button id="t-tab-qa" class="tab-btn" onclick="switchTeacherTab('qa')">أسئلة الطلاب (${qsRes.questions.length})</button>
      </div>

      <!-- Upload Lecture -->
      <div id="t-pane-upload" class="card">
        <h3 class="card-title mb-3">إضافة محاضرة جديدة (فيديو + PDF + صورة + جدولة)</h3>
        <form onsubmit="teacherUploadLecture(event)">
          <div class="grid-2">
            <div class="form-group">
              <label class="form-label">الصف الدراسي</label>
              <select id="t-lec-grade" name="grade_id" class="form-select">${grades.map((g) => `<option value="${g.id}" ${g.name === 'الرابع العلمي' ? 'selected' : ''}>${escapeHtml(g.name)}</option>`).join('')}</select>
            </div>
            <div class="form-group">
              <label class="form-label">المادة</label>
              <select name="subject_id" class="form-select">${subjects.map((s) => `<option value="${s.id}">${escapeHtml(s.name)} — ${escapeHtml(s.grade_name || '')}</option>`).join('')}</select>
            </div>
          </div>
          <div class="form-group">
            <label class="form-label">عنوان المحاضرة</label>
            <input name="title" class="form-input" required placeholder="مثال: شرح المفعول به وتقديمه" />
          </div>
          <div class="form-group">
            <label class="form-label">ملخص المحاضرة (يُفهرس تلقائياً في المساعد الذكي RAG)</label>
            <textarea name="summary" class="form-textarea" placeholder="ملخص القاعدة والشواهد والأمثلة..."></textarea>
          </div>
          <div class="grid-3">
            <div class="form-group">
              <label class="form-label">ملف الفيديو (MP4)</label>
              <input type="file" name="video_file" accept="video/*" class="form-input" />
            </div>
            <div class="form-group">
              <label class="form-label">ملزمة / PDF (يُفهرس تلقائياً بـ RAG)</label>
              <input type="file" name="pdf_file" accept="application/pdf" class="form-input" />
            </div>
            <div class="form-group">
              <label class="form-label">صورة تعليمية</label>
              <input type="file" name="image_file" accept="image/*" class="form-input" />
            </div>
          </div>
          <div class="grid-3">
            <div class="form-group">
              <label class="form-label">حالة النشر</label>
              <select name="status" class="form-select">
                <option value="published">منشور فوراً</option>
                <option value="scheduled">مجدول لاحقاً</option>
                <option value="archived">أرشيف</option>
              </select>
            </div>
            <div class="form-group">
              <label class="form-label">إمكانية التحميل أوفلاين</label>
              <select name="allow_download" class="form-select">
                <option value="1">مسموح</option>
                <option value="0">مشاهدة فقط</option>
              </select>
            </div>
            <div class="form-group">
              <label class="form-label">نوع المحتوى</label>
              <select name="access_tier" class="form-select">
                <option value="free">مجاني</option>
                <option value="paid">اشتراك مدفوع</option>
              </select>
            </div>
          </div>
          <button type="submit" class="btn btn-gold">نشر المحاضرة وفهرستها في الذكاء الاصطناعي</button>
        </form>
      </div>

      <!-- Gradebook Entry -->
      <div id="t-pane-grades" class="card hidden">
        <div class="card-header">
          <h3 class="card-title">رصد وتعديل درجات الطلاب (السعي السنوي العراقي)</h3>
          <div class="flex gap-2">
            <button class="btn btn-gold btn-sm" onclick="downloadGrades('xlsx')">تنزيل Excel</button>
            <button class="btn btn-outline btn-sm" onclick="downloadGrades('csv')">CSV</button>
            <button class="btn btn-navy btn-sm" onclick="downloadGrades('pdf')">PDF</button>
          </div>
        </div>
        <form onsubmit="teacherSaveGrade(event)">
          <div class="grid-3">
            <div class="form-group">
              <label class="form-label">الطالب</label>
              <select name="student_id" class="form-select">${studentsRes.users.map((s) => `<option value="${s.id}">${escapeHtml(s.full_name)} (${escapeHtml(s.student_code || '')})</option>`).join('')}</select>
            </div>
            <div class="form-group">
              <label class="form-label">المادة</label>
              <select name="subject_id" class="form-select">${subjects.map((s) => `<option value="${s.id}">${escapeHtml(s.name)} — ${escapeHtml(s.grade_name || '')}</option>`).join('')}</select>
            </div>
            <div class="form-group"><label class="form-label">نصف السنة</label><input name="midyear" type="number" step="0.5" class="form-input" value="90" /></div>
            <div class="form-group"><label class="form-label">شهر 1 (ف1)</label><input name="month1" type="number" step="0.5" class="form-input" value="92" /></div>
            <div class="form-group"><label class="form-label">شهر 2 (ف1)</label><input name="month2" type="number" step="0.5" class="form-input" value="94" /></div>
            <div class="form-group"><label class="form-label">شهر 1 (ف2)</label><input name="course2_month1" type="number" step="0.5" class="form-input" value="91" /></div>
            <div class="form-group"><label class="form-label">شهر 2 (ف2)</label><input name="course2_month2" type="number" step="0.5" class="form-input" value="95" /></div>
            <div class="form-group"><label class="form-label">الامتحان النهائي</label><input name="final_exam" type="number" step="0.5" class="form-input" value="93" /></div>
            <div class="form-group"><label class="form-label">ملاحظة المدرس</label><input name="teacher_note" class="form-input" placeholder="ممتاز..." /></div>
          </div>
          <button type="submit" class="btn btn-gold">حفظ الدرجة وحساب السعي تلقائياً</button>
        </form>
      </div>

      <!-- Create Exams & Homework -->
      <div id="t-pane-exams" class="hidden">
        <div class="grid-2">
          <div class="card">
            <h3 class="card-title mb-2">إنشاء اختبار إلكتروني جديد</h3>
            <form onsubmit="teacherCreateExam(event)">
              <div class="form-group"><label class="form-label">عنوان الاختبار</label><input name="title" class="form-input" required placeholder="اختبار شهري — الوحدة السادسة" /></div>
              <div class="grid-2">
                <div class="form-group"><label class="form-label">الصف</label><select name="grade_id" class="form-select">${grades.map((g) => `<option value="${g.id}" ${g.name === 'الرابع العلمي' ? 'selected' : ''}>${escapeHtml(g.name)}</option>`).join('')}</select></div>
                <div class="form-group"><label class="form-label">المادة</label><select name="subject_id" class="form-select">${subjects.map((s) => `<option value="${s.id}">${escapeHtml(s.name)}</option>`).join('')}</select></div>
              </div>
              <div class="grid-2">
                <div class="form-group"><label class="form-label">نوع الاختبار</label><select name="exam_type" class="form-select"><option value="monthly">شهري</option><option value="ministerial">وزاري</option><option value="term">فصلي</option><option value="quiz">قصير</option></select></div>
                <div class="form-group"><label class="form-label">المدة (دقيقة)</label><input name="duration_minutes" type="number" value="25" class="form-input" /></div>
              </div>
              <button type="submit" class="btn btn-gold btn-sm">إنشاء اختبار (بسؤال نموذجي قابل للتطوير)</button>
            </form>
            <div class="mt-3">
              <strong>الاختبارات الحالية:</strong>
              ${examsRes.exams.map((ex) => `
                <div class="flex justify-between items-center mt-2" style="padding:8px;background:var(--bg-surface-2);border-radius:9px;">
                  <span style="font-size:13px;">${escapeHtml(ex.title)} (${ex.attempts_count} محاولة)</span>
                  <button class="btn btn-outline btn-sm" onclick="downloadExamResults(${ex.id}, 'xlsx')">تنزيل النتائج</button>
                </div>`).join('')}
            </div>
          </div>

          <div class="card">
            <h3 class="card-title mb-2">إضافة واجب منزلي</h3>
            <form onsubmit="teacherCreateHomework(event)">
              <div class="form-group"><label class="form-label">عنوان الواجب</label><input name="title" class="form-input" required /></div>
              <div class="grid-2">
                <div class="form-group"><label class="form-label">الصف</label><select name="grade_id" class="form-select">${grades.map((g) => `<option value="${g.id}" ${g.name === 'الرابع العلمي' ? 'selected' : ''}>${escapeHtml(g.name)}</option>`).join('')}</select></div>
                <div class="form-group"><label class="form-label">المادة</label><select name="subject_id" class="form-select">${subjects.map((s) => `<option value="${s.id}">${escapeHtml(s.name)}</option>`).join('')}</select></div>
              </div>
              <div class="form-group"><label class="form-label">التفاصيل</label><textarea name="description" class="form-textarea" style="min-height:64px;"></textarea></div>
              <button type="submit" class="btn btn-gold btn-sm">إرسال الواجب للطلاب</button>
            </form>
            <div class="mt-3">
              <strong>الواجبات الحالية:</strong>
              ${hwRes.homework.map((h) => `<div style="font-size:13px;padding:6px 0;border-bottom:1px solid var(--border);">${escapeHtml(h.title)} — (${h.submissions_count} تسليم)</div>`).join('')}
            </div>
          </div>
        </div>
      </div>

      <!-- Student Q&A -->
      <div id="t-pane-qa" class="card hidden">
        <h3 class="card-title mb-3">الرد على أسئلة الطلاب</h3>
        <div class="flex-col gap-2">
          ${qsRes.questions.map((q) => `
            <div style="padding:12px;background:var(--bg-surface-2);border-radius:11px;border:1px solid var(--border);">
              <div style="font-weight:800;">${escapeHtml(q.student_name)} — ${escapeHtml(q.subject_name || '')}</div>
              <div class="mt-1">${escapeHtml(q.question_text)}</div>
              ${q.teacher_reply ? `<div class="status-pill green mt-2">تم الرد: ${escapeHtml(q.teacher_reply)}</div>` : `
                <div class="flex gap-2 mt-2">
                  <input id="reply-q-${q.id}" class="form-input" placeholder="اكتب رد الأستاذ هنا..." />
                  <button class="btn btn-gold btn-sm" onclick="teacherReplyQuestion(${q.id})">إرسال الرد</button>
                </div>`}
            </div>`).join('') || '<p class="text-muted">لا توجد أسئلة حالياً.</p>'}
        </div>
      </div>`;
  },
};

function switchTeacherTab(tab) {
  ['upload', 'grades', 'exams', 'qa'].forEach((t) => {
    document.getElementById('t-tab-' + t)?.classList.toggle('active', t === tab);
    document.getElementById('t-pane-' + t)?.classList.toggle('hidden', t !== tab);
  });
}

async function teacherUploadLecture(e) {
  e.preventDefault();
  const fd = new FormData(e.target);
  try {
    await apiFetch('/api/lectures', { method: 'POST', body: fd });
    showToast('تم نشر المحاضرة وفهرستها في الذكاء الاصطناعي بنجاح!');
    e.target.reset();
  } catch (err) {
    showToast(err.message);
  }
}

async function teacherSaveGrade(e) {
  e.preventDefault();
  const fd = new FormData(e.target);
  const body = Object.fromEntries(fd.entries());
  ['student_id', 'subject_id'].forEach((k) => body[k] = Number(body[k]));
  ['month1', 'month2', 'midyear', 'course2_month1', 'course2_month2', 'final_exam'].forEach((k) => {
    body[k] = body[k] === '' ? null : Number(body[k]);
  });
  try {
    const res = await apiFetch('/api/grades', { method: 'POST', body });
    showToast(`تم الحفظ! السعي السنوي: ${res.computed.annual_endeavor} | النهائي: ${res.computed.final_score}`);
  } catch (err) {
    showToast(err.message);
  }
}

async function teacherCreateExam(e) {
  e.preventDefault();
  const fd = new FormData(e.target);
  const body = {
    title: fd.get('title'),
    grade_id: Number(fd.get('grade_id')),
    subject_id: Number(fd.get('subject_id')),
    exam_type: fd.get('exam_type'),
    duration_minutes: Number(fd.get('duration_minutes')),
    questions: [
      { question_type: 'true_false', question_text: 'الفاعل مرفوع أو في محل رفع دائماً.', options: ['صح', 'خطأ'], correct_answer: 'صح', marks: 50, topic_tag: 'الفاعل' },
      { question_type: 'written', question_text: 'أعطِ مثالاً لجملة يكون فاعلها ضميراً متصلاً وأعربه.', options: [], correct_answer: '', model_rubric: 'مثال صحيح مع إعراب الضمير في محل رفع فاعل.', marks: 50, topic_tag: 'الضمير المتصل' },
    ],
  };
  await apiFetch('/api/exams', { method: 'POST', body });
  showToast('تم إنشاء الاختبار ونشره للطلاب');
  navigateTo('teacher');
}

async function teacherCreateHomework(e) {
  e.preventDefault();
  const fd = new FormData(e.target);
  await apiFetch('/api/homework', {
    method: 'POST',
    body: { title: fd.get('title'), grade_id: Number(fd.get('grade_id')), subject_id: Number(fd.get('subject_id')), description: fd.get('description') },
  });
  showToast('تم إرسال الواجب المنزلي للطلاب');
  navigateTo('teacher');
}

async function teacherReplyQuestion(qid) {
  const val = document.getElementById('reply-q-' + qid).value.trim();
  if (!val) return;
  await apiFetch(`/api/questions/${qid}/reply`, { method: 'POST', body: { reply_text: val } });
  showToast('تم إرسال الرد وإشعار الطالب');
  navigateTo('teacher');
}
