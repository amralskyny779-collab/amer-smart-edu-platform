/* Parent Portal, Weekly Schedules, Live Broadcasts, Leaderboard & Certificates, Notifications */
window.EnterpriseViews = {
  async renderParentPortal(container) {
    const res = await apiFetch('/api/parent/children').catch(() => ({ children: [] }));
    const children = res.children || [];
    container.innerHTML = `
      <div class="card-header">
        <div>
          <h2>بوابة ولي الأمر</h2>
          <p class="text-muted" style="font-size:13px;">متابعة درجات الأبناء، الواجبات، نسب إكمال المحاضرات، وتنزيل كشوفات الدرجات الرسمية</p>
        </div>
      </div>
      ${children.length === 0 ? '<div class="card">لا يوجد أبناء مرتبطون بحسابك حالياً.</div>' : `
        <div class="grid-3 mb-3">
          ${children.map((ch) => `
            <div class="card">
              <div class="status-pill gold mb-2">${escapeHtml(ch.relation || 'ولي الأمر')}</div>
              <h3>${escapeHtml(ch.full_name)}</h3>
              <p class="text-muted" style="font-size:12.5px;">${escapeHtml(ch.grade_name || '')} • ${escapeHtml(ch.student_code || '')}</p>
              <div class="flex gap-1 mt-3 flex-wrap">
                <button class="btn btn-gold btn-sm" onclick="loadChildOverview(${ch.id})">عرض المتابعة الكاملة</button>
                <button class="btn btn-outline btn-sm" onclick="downloadGrades('xlsx', {student_id:${ch.id}})">تنزيل الدرجات Excel</button>
              </div>
            </div>`).join('')}
        </div>
        <div id="parent-child-detail"></div>`}`;
    if (children.length > 0) loadChildOverview(children[0].id);
  },

  async renderSchedule(container) {
    const u = window.AppState.user;
    const gParam = u.role === 'student' && u.grade_id ? `?grade_id=${u.grade_id}` : '';
    const res = await apiFetch(`/api/schedules${gParam}`);
    container.innerHTML = `
      <div class="card-header">
        <div><h2>جدول المحاضرات الأسبوعي</h2></div>
        <button class="btn btn-gold btn-sm" onclick="downloadFileWithAuth('/api/schedules/export${gParam}', 'الجدول_الأسبوعي.html', true)">طباعة / تصدير PDF</button>
      </div>
      <div class="card">
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>اليوم</th><th>من</th><th>إلى</th><th>المادة</th><th>المدرس</th><th>الصف</th><th>القاعة / البث</th></tr></thead>
            <tbody>
              ${res.schedules.map((s) => `
                <tr><td><strong>${escapeHtml(s.day_of_week)}</strong></td><td class="ltr">${escapeHtml(s.start_time)}</td><td class="ltr">${escapeHtml(s.end_time)}</td><td>${escapeHtml(s.subject_name)}</td><td>${escapeHtml(s.teacher_name || '')}</td><td>${escapeHtml(s.grade_name || '')}</td><td>${escapeHtml(s.room_or_link)}</td></tr>
              `).join('') || '<tr><td colspan="7" class="text-center text-muted">لا يوجد جدول بعد</td></tr>'}
            </tbody>
          </table>
        </div>
      </div>`;
  },

  async renderLive(container) {
    const res = await apiFetch('/api/live');
    container.innerHTML = `
      <div class="card-header"><h2>البث المباشر والمحاضرات التفاعلية</h2></div>
      <div class="grid-2">
        ${res.sessions.map((s) => `
          <div class="card">
            <div class="flex justify-between mb-2">
              <span class="status-pill ${s.status === 'live' ? 'red' : 'gold'}">${s.status === 'live' ? '● مباشر الآن' : (s.status === 'ended' ? 'منتهي ومُسجَّل' : 'مجدول')}</span>
              <span class="status-pill sky ltr">${escapeHtml(s.room_code)}</span>
            </div>
            <h3>${escapeHtml(s.title)}</h3>
            <p class="text-muted mt-1" style="font-size:13px;">${escapeHtml(s.subject_name || '')} • ${escapeHtml(s.teacher_name || '')} • الموعد: <span class="ltr">${escapeHtml(s.scheduled_at)}</span></p>
            <div class="flex gap-2 mt-2" style="font-size:12px;color:var(--text-secondary);">
              <span>الحضور: ${s.attendance_count}</span> • <span>الأسئلة: ${s.questions_count}</span>
            </div>
            <div class="flex gap-2 mt-3 flex-wrap">
              <button class="btn btn-gold btn-sm" onclick="joinLiveRoom(${s.id}, '${escapeHtml(s.title)}', '${escapeHtml(s.stream_url || '')}')">دخول البث وتسجيل الحضور</button>
              ${s.published_lecture_id ? `<button class="btn btn-outline btn-sm" onclick="openLecturePlayer(${s.published_lecture_id})">مشاهدة التسجيل</button>` : ''}
            </div>
          </div>`).join('')}
      </div>
      <div id="live-room-area" class="mt-3"></div>`;
  },

  async renderLeaderboardCertificates(container) {
    const lbRes = await apiFetch('/api/leaderboard');
    const certRes = await apiFetch('/api/certificates');
    container.innerHTML = `
      <div class="grid-2">
        <div class="card">
          <div class="card-header"><h3 class="card-title">لوحة المتفوقين وترتيب الطلاب</h3><span class="status-pill gold">الموسم 2026-2027</span></div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>الترتيب</th><th>الطالب</th><th>الصف</th><th>المعدل</th><th>النقاط</th></tr></thead>
              <tbody>
                ${lbRes.leaderboard.map((r, i) => `
                  <tr><td><strong class="text-gold">#${i + 1}</strong></td><td>${escapeHtml(r.full_name)}</td><td>${escapeHtml(r.grade_name || '')}</td><td><strong>${r.avg_score}%</strong></td><td>${r.points}</td></tr>
                `).join('')}
              </tbody>
            </table>
          </div>
        </div>
        <div class="card">
          <div class="card-header"><h3 class="card-title">التحقق من صحة شهادة إلكترونية</h3></div>
          <div class="flex gap-2 mb-3">
            <input id="cert-verify-input" class="form-input ltr" placeholder="CERT-XXXXXXXX" />
            <button class="btn btn-gold btn-sm" onclick="verifyCertCode()">تحقق</button>
          </div>
          <div id="cert-verify-result"></div>
          <h4 class="mt-3 mb-2">الشهادات الصادرة</h4>
          ${certRes.certificates.map((c) => `
            <div style="padding:11px;background:var(--bg-surface-2);border-radius:10px;border:1px solid var(--border);margin-bottom:8px;">
              <strong>${escapeHtml(c.course_title)}</strong> — ${escapeHtml(c.student_name)}
              <div class="flex justify-between items-center mt-1 flex-wrap gap-1">
                <span class="status-pill gold ltr">${escapeHtml(c.verify_code)}</span>
                <button class="btn btn-outline btn-sm" onclick="previewCertificateModal('${escapeHtml(c.student_name)}', '${escapeHtml(c.course_title)}', '${escapeHtml(c.achievement_text)}', ${c.score_percent}, '${escapeHtml(c.verify_code)}')">عرض / طباعة</button>
              </div>
            </div>`).join('') || '<p class="text-muted">لا توجد شهادات بعد.</p>'}
        </div>
      </div>`;
  },

  async renderNotifications(container) {
    const res = await apiFetch('/api/notifications');
    container.innerHTML = `
      <div class="card-header"><h2>مركز الإشعارات والتنبيهات</h2></div>
      <div class="card">
        ${res.notifications.map((n) => `
          <div style="padding:13px;border-bottom:1px solid var(--border);display:flex;justify-content:space-between;align-items:center;gap:10px;">
            <div>
              <strong>${escapeHtml(n.title)}</strong> ${!n.is_read ? '<span class="status-pill gold">جديد</span>' : ''}
              <div class="text-secondary" style="font-size:13px;">${escapeHtml(n.body)}</div>
              <div class="text-muted ltr" style="font-size:11.5px;">${escapeHtml(n.created_at)}</div>
            </div>
            ${!n.is_read ? `<button class="btn btn-ghost btn-sm" onclick="markNotifRead(${n.id})">تمت القراءة</button>` : ''}
          </div>`).join('') || '<p class="text-muted">لا توجد إشعارات.</p>'}
      </div>`;
  },
};

async function loadChildOverview(studentId) {
  const area = document.getElementById('parent-child-detail');
  if (!area) return;
  const res = await apiFetch(`/api/parent/child/${studentId}/overview`);
  area.innerHTML = `
    <div class="card">
      <div class="card-header">
        <div>
          <h3 class="card-title">تقرير الطالب: ${escapeHtml(res.student.full_name)}</h3>
          <span class="status-pill sky">نسبة إكمال المحاضرات: ${res.completion.percent}% (${res.completion.completed_lectures}/${res.completion.total_lectures})</span>
        </div>
        <div class="flex gap-2">
          <button class="btn btn-gold btn-sm" onclick="downloadGrades('xlsx', {student_id:${studentId}})">تنزيل الدرجات Excel</button>
          <button class="btn btn-navy btn-sm" onclick="downloadGrades('pdf', {student_id:${studentId}})">PDF</button>
        </div>
      </div>
      <div class="table-wrap mb-3">
        <table class="data-table">
          <thead><tr><th>المادة</th><th>معدل ف1</th><th>نصف السنة</th><th>معدل ف2</th><th>السعي</th><th>النهائي</th><th>الحالة</th></tr></thead>
          <tbody>
            ${res.grades.map((g) => `<tr><td>${escapeHtml(g.subject_name)}</td><td>${g.course1_avg ?? '—'}</td><td>${g.midyear ?? '—'}</td><td>${g.course2_avg ?? '—'}</td><td class="text-gold"><strong>${g.annual_endeavor ?? '—'}</strong></td><td>${g.final_score ?? '—'}</td><td><span class="status-pill green">${escapeHtml(g.grade_status)}</span></td></tr>`).join('') || '<tr><td colspan="7" class="text-center">لا توجد درجات مرصودة</td></tr>'}
          </tbody>
        </table>
      </div>
      <h4 class="mb-2">آخر الواجبات المسلمة:</h4>
      ${res.homework_submissions.map((h) => `<div style="font-size:13px;padding:6px 0;border-bottom:1px solid var(--border);">${escapeHtml(h.hw_title)} — الدرجة: ${h.score ?? 'قيد التصحيح'}/${h.max_score} (${escapeHtml(h.teacher_feedback || '')})</div>`).join('') || '<p class="text-muted">لا توجد تسليمات.</p>'}
    </div>`;
}

async function joinLiveRoom(sessionId, title, streamUrl) {
  const res = await apiFetch(`/api/live/${sessionId}/join`, { method: 'POST' });
  const area = document.getElementById('live-room-area');
  area.innerHTML = `
    <div class="card">
      <div class="card-header"><h3 class="card-title">غرفة البث: ${escapeHtml(title)}</h3><span class="status-pill green">تم تسجيل حضورك ✓</span></div>
      ${streamUrl ? `<div class="video-frame mb-3"><video controls autoplay src="${escapeHtml(streamUrl)}"></video></div>` : ''}
      <div class="flex gap-2 mb-3">
        <input id="live-q-input" class="form-input" placeholder="اطرح سؤالاً مباشراً للأستاذ..." />
        <button class="btn btn-gold" onclick="sendLiveQuestion(${sessionId})">إرسال</button>
      </div>
      <div>${res.questions.map((q) => `<div style="padding:8px;border-bottom:1px solid var(--border);"><strong>${escapeHtml(q.student_name)}:</strong> ${escapeHtml(q.question_text)} ${q.answer_text ? `<div class="text-gold">↳ ${escapeHtml(q.answer_text)}</div>` : ''}</div>`).join('')}</div>
    </div>`;
  area.scrollIntoView({ behavior: 'smooth' });
}

async function sendLiveQuestion(sessionId) {
  const txt = document.getElementById('live-q-input').value.trim();
  if (!txt) return;
  await apiFetch(`/api/live/${sessionId}/questions`, { method: 'POST', body: { question_text: txt } });
  showToast('تم إرسال سؤالك في البث المباشر');
}

async function verifyCertCode() {
  const code = document.getElementById('cert-verify-input').value.trim();
  if (!code) return;
  try {
    const res = await apiFetch(`/api/certificates/verify/${encodeURIComponent(code)}`);
    document.getElementById('cert-verify-result').innerHTML = `<div class="status-pill green" style="width:100%;justify-content:center;padding:8px;">✓ شهادة صحيحة ومعتمدة للطالب: ${escapeHtml(res.certificate.student_name)} — ${escapeHtml(res.certificate.course_title)}</div>`;
  } catch (err) {
    document.getElementById('cert-verify-result').innerHTML = `<div class="status-pill red" style="width:100%;justify-content:center;">${escapeHtml(err.message)}</div>`;
  }
}

function previewCertificateModal(name, course, ach, score, code) {
  openModal('شهادة إلكترونية معتمدة', `
    <div class="certificate-frame">
      <img src="./assets/platform-crest.png" style="width:82px;height:82px;margin:0 auto 10px;border-radius:16px;border:2px solid #c9921a;" alt="crest" />
      <h2 class="font-display" style="color:#1f1c18;font-size:26px;">منصة الأستاذ عامر السكيني التعليمية الذكية</h2>
      <p style="color:#946a0d;font-weight:800;margin-bottom:16px;">العلم يصنع المستقبل</p>
      <p style="font-size:15px;">تشهد الإدارة العامة بأن الطالب / الطالبة:</p>
      <h1 class="font-display" style="color:#b8871e;font-size:32px;margin:10px 0;">${escapeHtml(name)}</h1>
      <p style="font-size:15px;">قد أتمّ بنجاح: <strong>${escapeHtml(course)}</strong></p>
      <p style="font-size:14px;color:#334155;margin-top:6px;">${escapeHtml(ach)} • بنسبة تفوق: <strong>${score}%</strong></p>
      <div style="margin-top:20px;display:flex;justify-content:space-between;font-size:12.5px;color:#334155;font-weight:800;">
        <span>المدير العام: الأستاذ عامر السكيني</span>
        <span class="ltr">Verify: ${escapeHtml(code)}</span>
      </div>
    </div>
    <div class="text-center mt-3 no-print"><button class="btn btn-gold" onclick="window.print()">طباعة الشهادة / PDF</button></div>
  `, '860px');
}

async function markNotifRead(nid) {
  await apiFetch(`/api/notifications/${nid}/read`, { method: 'POST' });
  navigateTo('notifications');
}
