/* General Director & Supervisor Master Control Center (All 14 Sections + AI Control Center + 11 Reports + Backup/Restore + Devices/Logs) */
window.AdminViews = {
  async renderAdminDashboard(container) {
    const sum = await apiFetch('/api/dashboard/summary');
    const m = sum.metrics || {};
    const isDirector = window.AppState.user.role === 'general_director';

    container.innerHTML = `
      <div class="hero-banner mb-3">
        <div>
          <span class="status-pill gold mb-2">${ROLE_LABELS[window.AppState.user.role]} • لوحة القيادة المركزية</span>
          <h1 style="font-size:24px;margin:4px 0;">منصة الأستاذ عامر السكيني التعليمية الذكية</h1>
          <p style="color:var(--text-secondary);font-size:13.5px;">إدارة كاملة للمستخدمين، المناهج، المحاضرات، الباركود، الدرجات، الاشتراكات، الذكاء الاصطناعي، والتقارير والنسخ الاحتياطي.</p>
          <div class="flex flex-wrap gap-2 mt-3">
            <button class="btn btn-gold btn-sm" onclick="downloadGrades('xlsx')">تنزيل الدرجات الشامل (Excel)</button>
            <button class="btn btn-navy btn-sm" onclick="navigateTo('ai-admin')">إدارة الذكاء الاصطناعي و RAG</button>
            <button class="btn btn-navy btn-sm" onclick="navigateTo('admin-users')">إدارة المستخدمين والباركود</button>
          </div>
        </div>
        <img src="./assets/platform-crest.png" class="hero-crest" alt="crest" />
      </div>

      <div class="grid-kpi mb-3">
        <div class="kpi-card"><div class="kpi-label">الطلاب</div><div class="kpi-value">${m.students_count || 0}</div></div>
        <div class="kpi-card"><div class="kpi-label">المدرسون</div><div class="kpi-value">${m.teachers_count || 0}</div></div>
        <div class="kpi-card"><div class="kpi-label">المحاضرات والفيديوهات</div><div class="kpi-value">${m.lectures_count || 0} / ${m.videos_count || 0}</div></div>
        <div class="kpi-card"><div class="kpi-label">المشاهدات / التحميلات</div><div class="kpi-value" style="font-size:21px;">${m.total_views || 0} / ${m.total_downloads || 0}</div></div>
        <div class="kpi-card"><div class="kpi-label">أسئلة AI / مقاطع RAG</div><div class="kpi-value" style="font-size:21px;">${m.ai_questions_count || 0} / ${m.rag_chunks_count || 0}</div></div>
        <div class="kpi-card"><div class="kpi-label">الإيرادات (د.ع)</div><div class="kpi-value" style="font-size:21px;">${(m.revenue_iqd || 0).toLocaleString()}</div></div>
      </div>

      <div class="card mb-3">
        <div class="card-header"><h3 class="card-title">التقارير الرسمية (Excel & PDF — 11 تقريراً)</h3></div>
        <div class="grid-3">
          ${[
            ['students', 'تقرير الطلاب'],
            ['teachers', 'تقرير المدرسين'],
            ['lectures', 'تقرير المحاضرات'],
            ['views', 'تقرير المشاهدات'],
            ['downloads', 'تقرير التحميلات'],
            ['results_grades', 'النتائج والدرجات الشامل'],
            ['homework', 'تقرير الواجبات'],
            ['subscriptions', 'الاشتراكات والمدفوعات'],
            ['ai_activity', 'نشاط المساعد الذكي'],
            ['top_questions', 'أكثر الأسئلة شيوعاً'],
            ['top_searched_subjects', 'أكثر المواد بحثاً'],
          ].map(([key, label]) => `
            <div style="padding:11px;background:var(--bg-surface-2);border-radius:11px;border:1px solid var(--border);display:flex;justify-content:space-between;align-items:center;gap:6px;">
              <strong style="font-size:13px;">${label}</strong>
              <div class="flex gap-1">
                <button class="btn btn-gold btn-sm" onclick="downloadAdminReport('${key}','xlsx')">XLSX</button>
                <button class="btn btn-outline btn-sm" onclick="downloadAdminReport('${key}','pdf')">PDF</button>
              </div>
            </div>`).join('')}
        </div>
      </div>

      ${isDirector ? `<div id="admin-backup-card" class="card"></div>` : ''}`;

    if (isDirector) this.loadBackupsCard();
  },

  async loadBackupsCard() {
    const el = document.getElementById('admin-backup-card');
    if (!el) return;
    const res = await apiFetch('/api/admin/backups').catch(() => ({ backups: [] }));
    el.innerHTML = `
      <div class="card-header">
        <div><h3 class="card-title">النسخ الاحتياطي والاستعادة</h3><p class="text-muted" style="font-size:12.5px;">أرشيف ZIP آمن يحتوي على لقطة SQLite عبر Online Backup API</p></div>
        <button class="btn btn-gold btn-sm" onclick="adminCreateBackup()">إنشاء نسخة احتياطية الآن</button>
      </div>
      ${res.backups.map((b) => `
        <div style="display:flex;justify-content:space-between;align-items:center;padding:9px;border-bottom:1px solid var(--border);flex-wrap:wrap;gap:8px;">
          <span class="ltr"><strong>${escapeHtml(b.name)}</strong> (${formatBytes(b.size_bytes)}) — ${escapeHtml(b.created_at)}</span>
          <div class="flex gap-1">
            <button class="btn btn-outline btn-sm" onclick="downloadFileWithAuth('/api/admin/backup/download/${escapeHtml(b.name)}', '${escapeHtml(b.name)}')">تنزيل</button>
            <button class="btn btn-danger btn-sm" onclick="adminRestoreBackup('${escapeHtml(b.name)}')">استعادة</button>
          </div>
        </div>`).join('') || '<p class="text-muted">لا توجد نسخ احتياطية بعد.</p>'}`;
  },

  async renderUsersManagement(container) {
    const res = await apiFetch('/api/users');
    const grades = window.AppState.curriculum.grades || [];
    container.innerHTML = `
      <div class="card-header"><h2>إدارة المستخدمين والصلاحيات والباركود QR</h2></div>
      <div class="card mb-3">
        <h3 class="card-title mb-2">إضافة مستخدم جديد</h3>
        <form onsubmit="adminCreateUser(event)">
          <div class="grid-3">
            <input name="full_name" class="form-input" required placeholder="الاسم الكامل" />
            <input name="username" class="form-input ltr" required placeholder="username" />
            <input name="password" type="password" class="form-input" required placeholder="كلمة المرور" />
            <select name="role" class="form-select">
              <option value="student">طالب</option>
              <option value="teacher">مدرس</option>
              <option value="parent">ولي أمر</option>
              <option value="admin_supervisor">مشرف إداري</option>
            </select>
            <select name="grade_id" class="form-select">${grades.map((g) => `<option value="${g.id}" ${g.name === 'الرابع العلمي' ? 'selected' : ''}>${escapeHtml(g.name)}</option>`).join('')}</select>
            <input name="specialization" class="form-input" placeholder="التخصص (للمدرس)" />
          </div>
          <button type="submit" class="btn btn-gold btn-sm mt-2">إضافة الحساب</button>
        </form>
      </div>
      <div class="card">
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>الاسم</th><th>المستخدم</th><th>الصلاحية</th><th>الصف / الرمز</th><th>الحالة</th><th>إجراءات</th></tr></thead>
            <tbody>
              ${res.users.map((u) => `
                <tr>
                  <td><strong>${escapeHtml(u.full_name)}</strong></td>
                  <td class="ltr">${escapeHtml(u.username)}</td>
                  <td><span class="status-pill gold">${ROLE_LABELS[u.role] || u.role}</span></td>
                  <td>${u.role === 'student' ? `${escapeHtml(u.grade_name || '')} (${escapeHtml(u.student_code || '')})` : escapeHtml(u.specialization || '—')}</td>
                  <td><span class="status-pill ${u.is_active ? 'green' : 'red'}">${u.is_active ? 'نشط' : 'موقوف'}</span></td>
                  <td class="flex gap-1">
                    ${u.role === 'student' ? `<button class="btn btn-outline btn-sm" onclick="adminRegenerateQr(${u.id})">إصدار QR بديل</button>` : ''}
                    <button class="btn btn-ghost btn-sm" onclick="adminToggleActive(${u.id}, ${u.is_active ? 0 : 1})">${u.is_active ? 'إيقاف' : 'تفعيل'}</button>
                  </td>
                </tr>`).join('')}
            </tbody>
          </table>
        </div>
      </div>`;
  },

  async renderCurriculumAdmin(container) {
    const c = window.AppState.curriculum;
    container.innerHTML = `
      <div class="card-header"><h2>إدارة المراحل والصفوف والشعب والمواد الدراسية</h2></div>
      <div class="grid-2 mb-3">
        <div class="card">
          <h3 class="card-title mb-2">إضافة صف / مرحلة / شعبة ديناميكياً</h3>
          <form onsubmit="adminAddSection(event)" class="flex gap-2 mb-2">
            <select name="grade_id" class="form-select">${c.grades.map((g) => `<option value="${g.id}">${escapeHtml(g.name)}</option>`).join('')}</select>
            <input name="name" class="form-input" placeholder="اسم الشعبة (مثل ج)" required style="max-width:140px;" />
            <button type="submit" class="btn btn-gold btn-sm">إضافة شعبة</button>
          </form>
          <form onsubmit="adminAddSubject(event)" class="flex-col gap-2">
            <select name="grade_id" class="form-select">${c.grades.map((g) => `<option value="${g.id}" ${g.name === 'الرابع العلمي' ? 'selected' : ''}>${escapeHtml(g.name)}</option>`).join('')}</select>
            <input name="name" class="form-input" placeholder="اسم المادة الجديدة" required />
            <button type="submit" class="btn btn-navy btn-sm">إضافة مادة جديدة</button>
          </form>
        </div>
        <div class="card">
          <h3 class="card-title mb-2">المراحل العراقية المعتمدة</h3>
          ${c.stages.map((st) => `
            <div style="margin-bottom:10px;">
              <strong class="text-gold">${escapeHtml(st.name)}</strong>
              <div class="flex flex-wrap gap-1 mt-1">
                ${c.grades.filter((g) => g.stage_id === st.id).map((g) => `<span class="status-pill">${escapeHtml(g.name)}</span>`).join('')}
              </div>
            </div>`).join('')}
        </div>
      </div>`;
  },

  async renderAIAdminPanel(container) {
    if (window.AppState.user.role !== 'general_director') {
      container.innerHTML = '<div class="card">لوحة إدارة الذكاء الاصطناعي متاحة للمدير العام فقط.</div>';
      return;
    }
    const res = await apiFetch('/api/ai/admin/overview');
    const st = res.stats;
    const set = res.settings;
    const grades = window.AppState.curriculum.grades || [];
    const subjs = window.AppState.curriculum.subjects || [];

    container.innerHTML = `
      <div class="card-header"><h2>إدارة الذكاء الاصطناعي ومصادر المعرفة (RAG)</h2></div>
      <div class="grid-kpi mb-3">
        <div class="kpi-card"><div class="kpi-label">مصادر المعرفة</div><div class="kpi-value">${st.total_sources}</div></div>
        <div class="kpi-card"><div class="kpi-label">مقاطع RAG المفهرسة</div><div class="kpi-value">${st.total_chunks}</div></div>
        <div class="kpi-card"><div class="kpi-label">إجمالي أسئلة الطلاب</div><div class="kpi-value">${st.total_questions}</div></div>
        <div class="kpi-card"><div class="kpi-label">التكلفة المقدّرة ($)</div><div class="kpi-value" style="font-size:22px;">$${st.total_cost_usd}</div></div>
      </div>

      <div class="grid-2 mb-3">
        <div class="card">
          <h3 class="card-title mb-2">إعدادات المساعد ومفاتيح API المشفرة (خادم فقط)</h3>
          <form onsubmit="adminSaveAiSettings(event)">
            <div class="form-group">
              <label class="form-label">حالة المساعد الذكي</label>
              <select name="enabled" class="form-select">
                <option value="true" ${set.enabled ? 'selected' : ''}>مفعّل</option>
                <option value="false" ${!set.enabled ? 'selected' : ''}>موقوف مؤقتاً</option>
              </select>
            </div>
            <div class="form-group"><label class="form-label">الحد اليومي لكل طالب</label><input name="daily_limit_per_student" type="number" class="form-input" value="${set.daily_limit_per_student}" /></div>
            <div class="form-group">
              <label class="form-label">مفتاح Gemini API (يُشفّر بـ Fernet ولا يُعرض للمتصفح)</label>
              <input name="gemini_api_key" type="password" class="form-input ltr" placeholder="${set.gemini_api_key_configured ? 'مضبوط ومشفّر: ' + escapeHtml(set.gemini_api_key_masked) : 'اتركه فارغاً لاستخدام محرك RAG المحلي'}" />
            </div>
            <button type="submit" class="btn btn-gold btn-sm">حفظ الإعدادات وتشفير المفتاح</button>
          </form>
        </div>

        <div class="card">
          <h3 class="card-title mb-2">إضافة ملف تعليمي / ملزمة PDF إلى فهرس RAG</h3>
          <form onsubmit="adminUploadRagSource(event)">
            <div class="form-group"><label class="form-label">عنوان المصدر</label><input name="title" class="form-input" required /></div>
            <div class="grid-2">
              <select name="grade_id" class="form-select">${grades.map((g) => `<option value="${g.id}" ${g.name === 'الرابع العلمي' ? 'selected' : ''}>${escapeHtml(g.name)}</option>`).join('')}</select>
              <select name="subject_id" class="form-select">${subjs.map((s) => `<option value="${s.id}">${escapeHtml(s.name)}</option>`).join('')}</select>
            </div>
            <div class="form-group mt-2"><label class="form-label">ملف PDF (يُفهرس صفحة بصفحة)</label><input type="file" name="pdf_file" accept="application/pdf" class="form-input" /></div>
            <button type="submit" class="btn btn-gold btn-sm">رفع وفهرسة في RAG</button>
          </form>
        </div>
      </div>

      <div class="card">
        <h3 class="card-title mb-2">المصادر المفهرسة في قاعدة المعرفة</h3>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>المصدر</th><th>النوع</th><th>الصف</th><th>المادة</th><th>عدد المقاطع</th><th>إجراء</th></tr></thead>
            <tbody>
              ${res.sources.map((s) => `
                <tr><td>${escapeHtml(s.title)}</td><td><span class="status-pill sky">${escapeHtml(s.source_type)}</span></td><td>${escapeHtml(s.grade_name || '')}</td><td>${escapeHtml(s.subject_name || '')}</td><td><strong>${s.chunks_count}</strong></td><td><button class="btn btn-danger btn-sm" onclick="adminDeleteRagSource(${s.id})">حذف من الفهرس</button></td></tr>
              `).join('')}
            </tbody>
          </table>
        </div>
      </div>`;
  },

  async renderSubscriptionsAdmin(container) {
    const res = await apiFetch('/api/subscriptions');
    const students = (await apiFetch('/api/users?role=student')).users || [];
    container.innerHTML = `
      <div class="card-header"><h2>الاشتراكات والمدفوعات العراقية</h2></div>
      ${['general_director', 'admin_supervisor'].includes(window.AppState.user.role) ? `
        <div class="card mb-3">
          <h3 class="card-title mb-2">تفعيل اشتراك لطالب</h3>
          <form onsubmit="adminCreateSub(event)" class="grid-3">
            <select name="student_id" class="form-select">${students.map((s) => `<option value="${s.id}">${escapeHtml(s.full_name)}</option>`).join('')}</select>
            <select name="plan_type" class="form-select"><option value="monthly">شهري</option><option value="subject">حسب المادة</option><option value="stage">حسب المرحلة</option></select>
            <select name="gateway" class="form-select"><option value="zaincash">زين كاش (ZainCash)</option><option value="qicard">كي كارد (QiCard)</option><option value="fib">المصرف العراقي الأول (FIB)</option><option value="voucher">بطاقة تعبئة / كاش</option></select>
            <input name="amount_iqd" type="number" class="form-input" value="25000" />
            <button type="submit" class="btn btn-gold btn-sm">تفعيل وتسجيل الدفع</button>
          </form>
        </div>` : ''}
      <div class="card">
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>الطالب</th><th>البوابة</th><th>المبلغ (د.ع)</th><th>رقم العملية</th><th>الحالة</th><th>التاريخ</th></tr></thead>
            <tbody>
              ${res.payments.map((p) => `<tr><td>${escapeHtml(p.student_name || '')}</td><td>${escapeHtml(p.gateway)}</td><td>${Number(p.amount_iqd).toLocaleString()}</td><td class="ltr">${escapeHtml(p.transaction_ref)}</td><td><span class="status-pill green">${escapeHtml(p.status)}</span></td><td class="ltr">${escapeHtml(p.paid_at)}</td></tr>`).join('')}
            </tbody>
          </table>
        </div>
      </div>`;
  },
};

async function adminCreateUser(e) {
  e.preventDefault();
  const fd = new FormData(e.target);
  const body = Object.fromEntries(fd.entries());
  body.grade_id = Number(body.grade_id);
  try {
    await apiFetch('/api/users', { method: 'POST', body });
    showToast('تم إنشاء الحساب بنجاح');
    navigateTo('admin-users');
  } catch (err) { showToast(err.message); }
}

async function adminToggleActive(uid, val) {
  await apiFetch(`/api/users/${uid}`, { method: 'PUT', body: { is_active: val } });
  showToast(val ? 'تم تفعيل الحساب' : 'تم إيقاف الحساب');
  navigateTo('admin-users');
}

async function adminRegenerateQr(uid) {
  const r = await apiFetch(`/api/qr/regenerate/${uid}`, { method: 'POST' });
  showToast(`تم إلغاء السابق وإصدار النسخة v${r.qr_version}`);
}

async function adminAddSection(e) {
  e.preventDefault();
  const fd = new FormData(e.target);
  await apiFetch('/api/curriculum/sections', { method: 'POST', body: { grade_id: Number(fd.get('grade_id')), name: fd.get('name') } });
  await refreshCurriculum();
  showToast('تمت إضافة الشعبة بنجاح');
  navigateTo('admin-curriculum');
}

async function adminAddSubject(e) {
  e.preventDefault();
  const fd = new FormData(e.target);
  await apiFetch('/api/curriculum/subjects', { method: 'POST', body: { grade_id: Number(fd.get('grade_id')), name: fd.get('name') } });
  await refreshCurriculum();
  showToast('تمت إضافة المادة بنجاح');
  navigateTo('admin-curriculum');
}

async function adminSaveAiSettings(e) {
  e.preventDefault();
  const fd = new FormData(e.target);
  const body = {
    enabled: fd.get('enabled') === 'true',
    daily_limit_per_student: Number(fd.get('daily_limit_per_student')),
    gemini_api_key: fd.get('gemini_api_key') || null,
  };
  await apiFetch('/api/ai/admin/settings', { method: 'PUT', body });
  showToast('تم حفظ إعدادات الذكاء الاصطناعي وتشفير المفاتيح');
  navigateTo('ai-admin');
}

async function adminUploadRagSource(e) {
  e.preventDefault();
  const fd = new FormData(e.target);
  const r = await apiFetch('/api/ai/admin/sources/upload', { method: 'POST', body: fd });
  showToast(`تمت فهرسة ${r.chunks_indexed} مقطع في قاعدة RAG`);
  navigateTo('ai-admin');
}

async function adminDeleteRagSource(id) {
  await apiFetch(`/api/ai/admin/sources/${id}`, { method: 'DELETE' });
  showToast('تم حذف المصدر من فهرس RAG');
  navigateTo('ai-admin');
}

async function adminCreateSub(e) {
  e.preventDefault();
  const fd = new FormData(e.target);
  await apiFetch('/api/subscriptions', {
    method: 'POST',
    body: { student_id: Number(fd.get('student_id')), plan_type: fd.get('plan_type'), gateway: fd.get('gateway'), amount_iqd: Number(fd.get('amount_iqd')) },
  });
  showToast('تم تفعيل الاشتراك وتسجيل الدفع');
  navigateTo('subscriptions');
}

async function adminCreateBackup() {
  const r = await apiFetch('/api/admin/backup/create', { method: 'POST' });
  showToast(`تم إنشاء النسخة: ${r.backup_name}`);
  AdminViews.loadBackupsCard();
}

async function adminRestoreBackup(name) {
  if (!confirm(`هل أنت متأكد من استعادة النسخة الاحتياطية ${name}؟`)) return;
  await apiFetch(`/api/admin/backup/restore?backup_name=${encodeURIComponent(name)}`, { method: 'POST' });
  showToast('تمت استعادة البيانات بنجاح!');
}
