/* Student Dashboard, Lectures + Video Player (timestamp seek), Offline Vault, Exams, Homework, Grades Download, QR ID Card */
window.StudentViews = {
  async renderDashboard(container) {
    const u = window.AppState.user;
    const sum = await apiFetch('/api/dashboard/summary').catch(() => ({ metrics: {} }));
    const m = sum.metrics || {};
    const lecsRes = await apiFetch(`/api/lectures${u.grade_id ? '?grade_id=' + u.grade_id : ''}`).catch(() => ({ lectures: [] }));
    const subjsRes = await apiFetch(`/api/curriculum/subjects${u.grade_id ? '?grade_id=' + u.grade_id : ''}`).catch(() => ({ subjects: [] }));

    const hour = new Date().getHours();
    const greeting = hour < 12 ? 'صباح الإنجاز ☀️' : 'مساء الإنجاز 🌙';
    const initial = (u.full_name || 'ط').trim().charAt(0);
    const savedExam = localStorage.getItem('amer_exam_date') || '';
    let examLabel = 'حدد الموعد';
    if (savedExam) {
      const diff = Math.ceil((new Date(savedExam) - new Date()) / 86400000);
      examLabel = diff > 0 ? `باقي ${diff} يوم` : (diff === 0 ? 'اليوم!' : 'انتهى الموعد');
    }

    container.innerHTML = `
      <div style="max-width:560px;margin:0 auto;display:flex;flex-direction:column;gap:12px;">
        <!-- Header -->
        <div style="display:flex;align-items:center;justify-content:space-between;padding:4px 2px;">
          <div style="display:flex;align-items:center;gap:10px;">
            <div style="width:46px;height:46px;border-radius:14px;background:#8d6e63;color:#fff;display:flex;align-items:center;justify-content:center;font-size:20px;font-weight:900;">${escapeHtml(initial)}</div>
            <div>
              <div style="font-size:18px;font-weight:900;color:var(--text-primary);line-height:1.2;">${escapeHtml(u.full_name)}</div>
              <div style="font-size:12.5px;color:var(--text-muted);font-weight:700;">${greeting}</div>
            </div>
          </div>
          <div style="display:flex;align-items:center;gap:5px;font-weight:800;font-size:13px;color:var(--text-primary);background:var(--bg-card);padding:6px 11px;border-radius:999px;border:1px solid var(--border);">
            <span>🔥</span><span>${m.completion_percent || 0}%</span>
          </div>
        </div>

        <!-- AI Search Bar -->
        <div class="card" style="padding:8px 12px;border-radius:16px;margin:0;display:flex;align-items:center;gap:8px;border:1.5px solid #2563eb;">
          <span style="font-size:18px;color:#2563eb;">✦</span>
          <input
            id="dash-ai-search-input"
            type="search"
            style="flex:1;min-width:0;border:none;background:transparent;outline:none;font-size:13.5px;color:var(--text-primary);padding:6px 2px;"
            placeholder="ابحث بالذكاء الاصطناعي في المناهج والوزاريات..."
            onkeydown="if(event.key==='Enter'){const v=this.value.trim();if(v){navigateTo('ai').then(()=>{if(typeof switchAiTab==='function')switchAiTab('search');const inp=document.getElementById('universal-search-input');if(inp){inp.value=v;if(typeof runUniversalSearch==='function')runUniversalSearch();}});}}"
          />
          <button
            class="btn btn-sm"
            style="background:#2563eb;color:#fff;border-radius:12px;padding:6px 12px;font-weight:800;white-space:nowrap;"
            onclick="const v=(document.getElementById('dash-ai-search-input')?.value||'').trim();navigateTo('ai').then(()=>{if(typeof switchAiTab==='function')switchAiTab('search');if(v){const inp=document.getElementById('universal-search-input');if(inp){inp.value=v;if(typeof runUniversalSearch==='function')runUniversalSearch();}}});"
          >بحث ذكي</button>
        </div>

        <!-- Quick Pills -->
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
          <button class="card" style="padding:12px;display:flex;align-items:center;justify-content:center;gap:8px;font-weight:800;font-size:13.5px;cursor:pointer;border-radius:16px;margin:0;" onclick="InstallShare.openInstallAppModal()">
            <span style="color:#d97706;font-size:16px;">🏅</span><span>ثبّت التطبيق</span>
          </button>
          <button class="card" style="padding:12px;display:flex;align-items:center;justify-content:center;gap:8px;font-weight:800;font-size:13.5px;cursor:pointer;border-radius:16px;margin:0;" onclick="navigateTo('literacy')">
            <span style="color:#1d4ed8;font-size:16px;">▶</span><span>شلون أستخدم المنصة؟</span>
          </button>
        </div>

        <!-- Daily List -->
        <div class="card" style="padding:14px 16px;display:flex;align-items:center;justify-content:space-between;border-radius:18px;margin:0;">
          <div style="display:flex;align-items:center;gap:10px;">
            <span style="font-size:20px;color:#1e40af;">☑</span>
            <div>
              <div style="font-weight:900;font-size:15px;">قائمة اليوم</div>
              <div style="font-size:12.5px;color:var(--text-muted);">شنو تريد تنجز اليوم؟</div>
            </div>
          </div>
          <button class="icon-btn" style="width:36px;height:36px;border-radius:50%;background:#1e40af;color:#fff;font-size:20px;border:none;" onclick="navigateTo('homework')" title="إضافة مهمة">+</button>
        </div>

        <!-- Exam Countdown -->
        <div class="card" style="padding:13px 16px;display:flex;align-items:center;justify-content:space-between;border-radius:18px;margin:0;">
          <div style="display:flex;align-items:center;gap:10px;">
            <span style="font-size:18px;color:#0284c7;">⏳</span>
            <div style="font-weight:800;font-size:14.5px;">شوكت امتحانك؟</div>
          </div>
          <div style="display:flex;align-items:center;gap:8px;">
            <label style="font-size:12.5px;font-weight:700;color:var(--text-muted);cursor:pointer;">
              <span>${examLabel}</span>
              <input type="date" value="${escapeHtml(savedExam)}" style="position:absolute;opacity:0;width:1px;height:1px;" onchange="localStorage.setItem('amer_exam_date', this.value);StudentViews.renderDashboard(document.getElementById('page-content'));" />
            </label>
            ${savedExam ? `<button class="btn btn-ghost btn-sm" style="padding:2px 6px;" onclick="localStorage.removeItem('amer_exam_date');StudentViews.renderDashboard(document.getElementById('page-content'));">×</button>` : ''}
          </div>
        </div>

        <!-- Primary Study Banner -->
        <button style="width:100%;border:none;border-radius:20px;padding:18px 18px;background:linear-gradient(135deg,#2563eb,#1d4ed8);color:#fff;display:flex;align-items:center;justify-content:space-between;cursor:pointer;text-align:right;box-shadow:0 8px 20px rgba(37,99,235,0.25);" onclick="navigateTo('lectures')">
          <div style="display:flex;align-items:center;gap:12px;">
            <div style="width:46px;height:46px;border-radius:14px;background:rgba(255,255,255,0.18);display:flex;align-items:center;justify-content:center;font-size:22px;">📖</div>
            <div>
              <div style="font-size:18px;font-weight:900;">شنو تريد تدرس؟</div>
              <div style="font-size:12.5px;opacity:0.9;">اختار المادة والموضوع وابدأ</div>
            </div>
          </div>
          <div style="width:38px;height:38px;border-radius:50%;background:rgba(255,255,255,0.18);display:flex;align-items:center;justify-content:center;font-size:18px;">⏰</div>
        </button>

        <!-- Smart Tutor & Learn/Play -->
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
          <button class="card" style="padding:13px;display:flex;align-items:center;justify-content:center;gap:8px;font-weight:800;font-size:13.5px;cursor:pointer;border-radius:16px;margin:0;" onclick="navigateTo('ai')">
            <span style="color:#1e40af;font-size:17px;">✦</span><span>مدرسك الذكي</span>
          </button>
          <button class="card" style="padding:13px;display:flex;align-items:center;justify-content:center;gap:8px;font-weight:800;font-size:13.5px;cursor:pointer;border-radius:16px;margin:0;" onclick="navigateTo('literacy')">
            <span style="color:#1e40af;font-size:17px;">🎮</span><span>تعلّم والعب</span>
          </button>
        </div>

        <!-- Active Learners Banner -->
        <div style="border-radius:18px;padding:14px 16px;background:linear-gradient(135deg,#1e3a8a,#2563eb);color:#fff;display:flex;align-items:center;justify-content:space-between;">
          <div>
            <div style="display:flex;align-items:center;gap:6px;font-weight:900;font-size:16px;">
              <span style="width:9px;height:9px;border-radius:50%;background:#4ade80;display:inline-block;"></span>
              <span>${m.lectures_total || 0} محاضرة جاهزة</span>
            </div>
            <div style="font-size:12px;opacity:0.9;margin-top:2px;">أنجزت ${m.lectures_completed || 0} محاضرة • نقاطك ${m.points || 0} 🔥</div>
          </div>
          <div style="font-size:26px;">🎓</div>
        </div>

        <!-- 2x2 Category Grid -->
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
          <button style="border:none;border-radius:18px;padding:16px 14px;background:linear-gradient(145deg,#173f7a,#1e3a8a);color:#fff;display:flex;align-items:center;gap:10px;text-align:right;cursor:pointer;" onclick="navigateTo('lectures')">
            <div style="width:38px;height:38px;border-radius:12px;background:rgba(255,255,255,0.14);display:flex;align-items:center;justify-content:center;font-size:18px;flex-shrink:0;">📖</div>
            <div>
              <div style="font-weight:900;font-size:14px;">ادرس وافهم</div>
              <div style="font-size:11.5px;opacity:0.85;">${subjsRes.subjects.length || 8} مواد</div>
            </div>
          </button>

          <button style="border:none;border-radius:18px;padding:16px 14px;background:linear-gradient(145deg,#173f7a,#1e3a8a);color:#fff;display:flex;align-items:center;gap:10px;text-align:right;cursor:pointer;" onclick="navigateTo('ministerial')">
            <div style="width:38px;height:38px;border-radius:12px;background:rgba(255,255,255,0.14);display:flex;align-items:center;justify-content:center;font-size:18px;flex-shrink:0;">🏅</div>
            <div>
              <div style="font-weight:900;font-size:14px;">وزاريات واختبارات</div>
              <div style="font-size:11.5px;opacity:0.85;">3م و 6ع</div>
            </div>
          </button>

          <button style="border:none;border-radius:18px;padding:16px 14px;background:linear-gradient(145deg,#173f7a,#1e3a8a);color:#fff;display:flex;align-items:center;gap:10px;text-align:right;cursor:pointer;" onclick="navigateTo('ai')">
            <div style="width:38px;height:38px;border-radius:12px;background:rgba(255,255,255,0.14);display:flex;align-items:center;justify-content:center;font-size:18px;flex-shrink:0;">✦</div>
            <div>
              <div style="font-weight:900;font-size:14px;">ساعدني بالحل</div>
              <div style="font-size:11.5px;opacity:0.85;">المساعد الذكي</div>
            </div>
          </button>

          <button style="border:none;border-radius:18px;padding:16px 14px;background:linear-gradient(145deg,#173f7a,#1e3a8a);color:#fff;display:flex;align-items:center;gap:10px;text-align:right;cursor:pointer;position:relative;" onclick="navigateTo('grades')">
            <div style="width:38px;height:38px;border-radius:12px;background:rgba(255,255,255,0.14);display:flex;align-items:center;justify-content:center;font-size:18px;flex-shrink:0;">📅</div>
            <div>
              <div style="font-weight:900;font-size:14px;">دفتري وتقدّمي</div>
              <div style="font-size:11.5px;opacity:0.85;">المعدل ${m.average_grade || 0}%</div>
            </div>
            <span style="position:absolute;bottom:8px;left:8px;background:#e11d48;color:#fff;font-size:10px;font-weight:800;padding:2px 7px;border-radius:999px;">جديد</span>
          </button>
        </div>

        <!-- Most Used -->
        <div style="margin-top:4px;">
          <div style="font-weight:900;font-size:15px;margin-bottom:8px;color:var(--text-primary);">الأكثر استعمالاً</div>
          <div style="display:flex;flex-direction:column;gap:8px;">
            ${lecsRes.lectures.slice(0, 3).map((l) => `
              <div class="card" style="padding:12px 14px;display:flex;justify-content:space-between;align-items:center;border-radius:14px;margin:0;gap:10px;">
                <div>
                  <div style="font-weight:800;font-size:13.5px;">${escapeHtml(l.title)}</div>
                  <div style="font-size:11.5px;color:var(--text-muted);">${escapeHtml(l.subject_name || '')} • ${l.views_count || 0} مشاهدة</div>
                </div>
                <button class="btn btn-gold btn-sm" onclick="openLecturePlayer(${l.id})">مشاهدة</button>
              </div>
            `).join('') || '<div class="card text-center text-muted" style="padding:16px;">لا توجد محاضرات بعد</div>'}
          </div>
        </div>
      </div>`;
  },

  async renderLectures(container) {
    const u = window.AppState.user;
    const grades = window.AppState.curriculum.grades || [];
    const activeGid = window.AppState.filterGradeId !== undefined ? window.AppState.filterGradeId : (u.role === 'student' && u.grade_id ? String(u.grade_id) : '');
    const gParam = activeGid ? `?grade_id=${activeGid}` : '';
    const res = await apiFetch(`/api/lectures${gParam}`);
    const lectures = res.lectures || [];

    if (window.AppState.selectedLectureId) {
      await this.renderLectureDetail(container, window.AppState.selectedLectureId);
      return;
    }

    container.innerHTML = `
      <div class="card-header">
        <div>
          <h2>المحاضرات والمناهج الدراسية (الأول الابتدائي ← الإعدادية)</h2>
          <p class="text-muted" style="font-size:13px;">تصفّح مناهج جميع المراحل أو شاهد الدروس وحمّلها مشفّرةً دون إنترنت</p>
        </div>
        <div class="flex gap-2 flex-wrap">
          <select id="lectures-grade-filter" class="form-select" style="width:auto;" onchange="window.AppState.filterGradeId=this.value;navigateTo('lectures')">
            <option value="" ${activeGid === '' ? 'selected' : ''}>جميع الصفوف (الأول الابتدائي ← الإعدادية)</option>
            ${grades.map((g) => `<option value="${g.id}" ${String(g.id) === String(activeGid) ? 'selected' : ''}>${escapeHtml(g.name)}</option>`).join('')}
          </select>
          <button class="btn btn-emerald btn-sm" onclick="navigateTo('literacy')">تعليم الحروف والقراءة</button>
          <button class="btn btn-outline btn-sm" onclick="navigateTo('offline')">محاضراتي دون إنترنت</button>
        </div>
      </div>
      <div class="grid-3">
        ${lectures.map((l) => {
          const vid = (l.videos || [])[0];
          const pdf = (l.files || []).find((f) => f.file_type === 'pdf' || f.file_type === 'handout');
          const pct = l.watch_progress?.progress_percent || 0;
          return `
          <div class="card" style="display:flex;flex-direction:column;gap:10px;">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;">
              <span class="status-pill gold">${escapeHtml(l.subject_name || '')}</span>
              <span class="status-pill ${l.access_tier === 'free' ? 'green' : 'sky'}">${l.access_tier === 'free' ? 'مجاني' : 'اشتراك'}</span>
            </div>
            <h3 style="font-size:15.5px;">${escapeHtml(l.title)}</h3>
            <p class="text-secondary" style="font-size:13px;flex:1;">${escapeHtml((l.summary || '').slice(0, 110))}${l.summary?.length > 110 ? '...' : ''}</p>
            <div style="font-size:12px;color:var(--text-muted);display:flex;justify-content:space-between;">
              <span>👁 ${l.views_count || 0} مشاهدة</span>
              <span>⬇ ${l.downloads_count || 0} تحميل</span>
              ${vid ? `<span>⏱ ${formatTimeSec(vid.duration_sec)}</span>` : ''}
            </div>
            ${pct > 0 ? `<div class="progress-track"><div class="progress-fill" style="width:${pct}%"></div></div>` : ''}
            <div class="flex flex-wrap gap-1 mt-2">
              <button class="btn btn-gold btn-sm" style="flex:1;" onclick="openLecturePlayer(${l.id})">${vid ? 'تشغيل المحاضرة' : 'عرض التفاصيل'}</button>
              ${pdf ? `<button class="btn btn-outline btn-sm" onclick="openPdfModal('/api/media/file/${pdf.id}', '${escapeHtml(pdf.title)}')">الملزمة PDF</button>` : ''}
            </div>
          </div>`;
        }).join('')}
      </div>`;
  },

  async renderLectureDetail(container, lectureId) {
    const res = await apiFetch(`/api/lectures/${lectureId}`);
    const l = res.lecture;
    const vid = (l.videos || [])[0];
    const pdf = (l.files || []).find((f) => f.file_type === 'pdf' || f.file_type === 'handout');
    const savedLocal = await OfflineVault.getWatchProgress(lectureId).catch(() => null);
    const startAt = window.AppState.seekToSec !== null ? window.AppState.seekToSec : (savedLocal?.last_position_sec || l.watch_progress?.last_position_sec || 0);
    window.AppState.seekToSec = null;

    container.innerHTML = `
      <div class="flex justify-between items-center mb-3 flex-wrap gap-2">
        <button class="btn btn-ghost btn-sm" onclick="window.AppState.selectedLectureId=null;navigateTo('lectures')">← العودة إلى المحاضرات</button>
        <div class="flex gap-2 flex-wrap">
          ${vid && l.allow_download ? `
            <select id="dl-quality-select" class="form-select" style="width:auto;padding:5px 10px;font-size:12.5px;">
              <option value="720p">720p HD</option>
              <option value="480p">480p متوسط</option>
              <option value="360p">360p اقتصادي</option>
            </select>
            <button id="btn-offline-dl-video" class="btn btn-gold btn-sm" onclick="startEncryptedDownload('vid_${vid.id}', ${l.id}, ${vid.id}, null, '${escapeHtml(l.title)}', '${escapeHtml(l.subject_name || '')}', '/api/media/video/${vid.id}', 'video/mp4', '${escapeHtml(l.summary || '')}', ${l.offline_ttl_days || 30})">تنزيل أوفلاين مشفّر ⬇</button>
          ` : ''}
          ${pdf ? `<button class="btn btn-outline btn-sm" onclick="openPdfModal('/api/media/file/${pdf.id}', '${escapeHtml(pdf.title)}')">فتح الملزمة PDF</button>` : ''}
        </div>
      </div>

      <div id="dl-progress-banner" class="card mb-3 hidden"></div>

      <div class="card mb-3">
        <h2 style="font-size:21px;margin-bottom:6px;">${escapeHtml(l.title)}</h2>
        <div class="flex gap-2 flex-wrap mb-3">
          <span class="status-pill gold">${escapeHtml(l.subject_name || '')}</span>
          <span class="status-pill sky">${escapeHtml(l.grade_name || '')}</span>
          <span class="status-pill">${escapeHtml(l.teacher_name || '')}</span>
          <span class="status-pill green">${l.allow_download ? 'مسموح بالتحميل دون إنترنت' : 'للمشاهدة فقط'}</span>
        </div>

        ${vid ? `
          <div class="video-frame">
            <video id="main-lecture-video" controls playsinline preload="metadata" ${vid.poster_path ? `poster="${escapeHtml(resolveMediaUrl('/api/media/image/' + vid.poster_path.split('/').pop(), './media/al_fail_poster.jpg'))}"` : ''}>
              <source src="${escapeHtml(resolveMediaUrl('/api/media/video/' + vid.id, './media/al_fail_part1.mp4'))}" type="video/mp4" />
            </video>
          </div>
        ` : `<div class="card" style="background:var(--bg-surface-2);text-align:center;">لا يوجد ملف فيديو مرفق لهذه المحاضرة بعد.</div>`}

        <p class="mt-3 text-secondary">${escapeHtml(l.summary || '')}</p>
      </div>

      ${(l.transcripts || []).length > 0 ? `
        <div class="card mb-3">
          <div class="card-header">
            <h3 class="card-title">فهرس المحاضرة والتنقل المباشر بالثواني</h3>
            <span class="status-pill sky">${l.transcripts.length} مقطع مفرّغ ومفهرس</span>
          </div>
          <div class="chapter-list">
            ${l.transcripts.map((tr) => `
              <button class="chapter-item" onclick="seekLectureVideo(${tr.start_sec})">
                <span>${escapeHtml(tr.chapter_title)}</span>
                <span class="status-pill sky ltr">${tr.timestamp_formatted}</span>
              </button>
            `).join('')}
          </div>
        </div>` : ''}

      <div class="card">
        <h3 class="card-title mb-2">اطرح سؤالاً للأستاذ حول هذه المحاضرة</h3>
        <div class="flex gap-2">
          <input id="lec-q-input" class="form-input" placeholder="اكتب سؤالك هنا ليصلك رد المدرس..." />
          <button class="btn btn-gold" onclick="sendLectureQuestion(${l.id}, ${l.subject_id})">إرسال</button>
        </div>
        <div class="flex-col gap-2 mt-3">
          ${(l.questions || []).map((q) => `
            <div style="padding:11px;border-radius:10px;background:var(--bg-surface-2);border:1px solid var(--border);">
              <div style="font-size:13px;font-weight:800;">${escapeHtml(q.student_name)}: ${escapeHtml(q.question_text)}</div>
              ${q.teacher_reply ? `<div style="font-size:13px;color:var(--gold-text);margin-top:5px;">↳ رد الأستاذ: ${escapeHtml(q.teacher_reply)}</div>` : '<div class="text-muted" style="font-size:12px;">بانتظار رد المدرس</div>'}
            </div>
          `).join('')}
        </div>
      </div>`;

    const videoEl = document.getElementById('main-lecture-video');
    if (videoEl) {
      videoEl.addEventListener('loadedmetadata', () => {
        if (startAt > 1 && startAt < videoEl.duration) videoEl.currentTime = startAt;
      });
      let lastSave = 0;
      videoEl.addEventListener('timeupdate', () => {
        const now = Date.now();
        if (now - lastSave > 5000 && videoEl.duration > 0) {
          lastSave = now;
          const pct = Math.round((videoEl.currentTime / videoEl.duration) * 100);
          OfflineVault.saveWatchProgress(l.id, vid.id, videoEl.currentTime, pct, pct >= 90);
        }
      });
    }
  },

  async renderOfflineVault(container) {
    const items = await OfflineVault.listDownloads();
    const est = await OfflineVault.getStorageUsage();
    const cachedAi = await OfflineVault.listCachedAiAnswers();

    container.innerHTML = `
      <div class="card-header">
        <div>
          <h2>محاضراتي دون إنترنت</h2>
          <p class="text-muted" style="font-size:13px;">تخزين محلي مشفّر بتقنية AES-GCM (256-bit) يعمل بالكامل بدون اتصال بالإنترنت</p>
        </div>
        <div class="flex gap-2">
          <button id="btn-sync-offline" class="btn btn-gold btn-sm" onclick="triggerManualSync()">مزامنة التقدم والأسئلة الآن</button>
        </div>
      </div>

      <div class="grid-kpi mb-3">
        <div class="kpi-card">
          <div class="kpi-label">المساحة المستخدمة للمحاضرات</div>
          <div class="kpi-value">${formatBytes(est.localUsed)}</div>
          <div class="kpi-sub">مشفّرة داخل متصفح الجهاز</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">حالة الاتصال</div>
          <div class="kpi-value" style="font-size:21px;color:${navigator.onLine ? '#10b981' : '#f43f5e'};">${navigator.onLine ? 'متصل بالإنترنت' : 'وضع عدم الاتصال'}</div>
          <div class="kpi-sub">يمكنك التشغيل والبحث المحلي بأي وقت</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">إجابات ذكاء اصطناعي محفوظة</div>
          <div class="kpi-value">${cachedAi.length}</div>
          <div class="kpi-sub">متاحة للقراءة أوفلاين</div>
        </div>
      </div>

      <div class="card mb-3">
        <div class="flex gap-2">
          <input id="offline-local-search" class="form-input" placeholder="ابحث محلياً في المحاضرات والملفات المحمّلة دون إنترنت..." oninput="filterOfflineSearch(this.value)" />
        </div>
        <div id="offline-items-list" class="flex-col gap-2 mt-3">
          ${items.length === 0 ? '<p class="text-muted text-center" style="padding:20px;">لا توجد محاضرات محمّلة بعد. افتح أي محاضرة واضغط «تنزيل أوفلاين مشفّر».</p>' : items.map((it) => `
            <div style="padding:13px;background:var(--bg-surface-2);border:1px solid var(--border);border-radius:12px;display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;">
              <div>
                <div style="font-weight:800;">${escapeHtml(it.title)}</div>
                <div style="font-size:12px;color:var(--text-muted);">
                  ${escapeHtml(it.subjectName || '')} • الجودة: ${escapeHtml(it.quality)} • الحجم: ${formatBytes(it.downloadedBytes)} / ${formatBytes(it.totalBytes)} • مشفّر AES-GCM
                  ${it.isExpired ? ' • <span style="color:#f43f5e;">منتهي الصلاحية</span>' : ''}
                </div>
              </div>
              <div class="flex gap-1">
                ${it.status === 'completed' ? `<button class="btn btn-gold btn-sm" onclick="playOfflineEncrypted('${escapeHtml(it.key)}')">تشغيل دون إنترنت ▶</button>` : ''}
                ${it.status === 'paused' ? `<button class="btn btn-outline btn-sm" onclick="resumeOfflineDownload('${escapeHtml(it.key)}')">استكمال التحميل</button>` : ''}
                <button class="btn btn-danger btn-sm" onclick="deleteOfflineItem('${escapeHtml(it.key)}')">حذف</button>
              </div>
            </div>
          `).join('')}
        </div>
      </div>

      <div id="offline-player-area"></div>

      ${cachedAi.length ? `
        <div class="card">
          <h3 class="card-title mb-2">إجابات وملخصات المساعد الذكي المحفوظة محلياً</h3>
          <div class="flex-col gap-2">
            ${cachedAi.slice(-5).reverse().map((c) => `
              <div style="padding:12px;background:var(--bg-surface-2);border-radius:10px;border:1px solid var(--border);">
                <div style="font-weight:800;color:var(--gold-text);">${escapeHtml(c.question)}</div>
                <div style="font-size:13px;margin-top:6px;">${renderSimpleMarkdown(c.answer.slice(0, 420))}...</div>
              </div>
            `).join('')}
          </div>
        </div>` : ''}`;
  },

  async renderExams(container) {
    const u = window.AppState.user;
    if (window.AppState.activeExamId) {
      await this.renderExamRunner(container, window.AppState.activeExamId);
      return;
    }
    const gParam = u.role === 'student' && u.grade_id ? `?grade_id=${u.grade_id}` : '';
    const res = await apiFetch(`/api/exams${gParam}`);
    container.innerHTML = `
      <div class="card-header">
        <div>
          <h2>الاختبارات الإلكترونية والوزارية</h2>
          <p class="text-muted" style="font-size:13px;">اختبارات اختيار من متعدد، صح وخطأ، وأسئلة تحريرية مع مؤقت وتصحيح تلقائي ويدوي</p>
        </div>
        <button class="btn btn-gold btn-sm" onclick="navigateTo('ai')">إنشاء اختبار تدريبي ذكي</button>
      </div>
      <div class="grid-2">
        ${res.exams.map((ex) => `
          <div class="card">
            <div class="flex justify-between items-center mb-2 flex-wrap gap-1">
              <span class="status-pill ${ex.is_ai_generated ? 'sky' : 'gold'}">${ex.is_ai_generated ? 'تدريبي بالذكاء الاصطناعي' : (ex.exam_type === 'ministerial' ? 'وزاري رسمي' : 'اختبار رسمي')}</span>
              <span class="status-pill">${ex.duration_minutes} دقيقة • ${ex.questions_count} سؤال</span>
            </div>
            <h3 style="font-size:16px;margin-bottom:6px;">${escapeHtml(ex.title)}</h3>
            <p class="text-muted" style="font-size:12.5px;">${escapeHtml(ex.subject_name || '')} • ${escapeHtml(ex.grade_name || '')}</p>
            ${ex.my_attempt ? `<div class="status-pill green mt-2">آخر نتيجة: ${ex.my_attempt.total_score}/${ex.my_attempt.max_score} (${ex.my_attempt.percentage}%)</div>` : ''}
            <div class="flex gap-2 mt-3 flex-wrap">
              <button class="btn btn-gold btn-sm" onclick="startExam(${ex.id})">بدء الاختبار</button>
              ${['general_director', 'admin_supervisor', 'teacher'].includes(u.role) ? `
                <button class="btn btn-outline btn-sm" onclick="downloadExamResults(${ex.id}, 'xlsx')">تنزيل النتائج Excel</button>
                <button class="btn btn-ghost btn-sm" onclick="downloadExamResults(${ex.id}, 'pdf')">PDF</button>
              ` : ''}
            </div>
          </div>
        `).join('')}
      </div>`;
  },

  async renderExamRunner(container, examId) {
    const res = await apiFetch(`/api/exams/${examId}`);
    const ex = res.exam;
    let remainingSec = (ex.duration_minutes || 20) * 60;

    container.innerHTML = `
      <div class="card">
        <div class="card-header">
          <div>
            <h2>${escapeHtml(ex.title)}</h2>
            <span class="status-pill ${ex.is_ai_generated ? 'sky' : 'gold'}">${ex.is_ai_generated ? 'أسئلة تدريبية مولدة بالذكاء الاصطناعي' : 'أسئلة رسمية من المنهج'}</span>
          </div>
          <div class="flex gap-2 items-center">
            <span id="exam-timer" class="status-pill red ltr" style="font-size:16px;">${formatTimeSec(remainingSec)}</span>
            <button class="btn btn-ghost btn-sm" onclick="window.AppState.activeExamId=null;navigateTo('exams')">إلغاء</button>
          </div>
        </div>
        <form id="exam-submit-form" onsubmit="submitActiveExam(event, ${ex.id})">
          ${ex.questions.map((q, i) => `
            <div style="padding:14px;background:var(--bg-surface-2);border:1px solid var(--border);border-radius:12px;margin-bottom:12px;">
              <div class="flex justify-between items-center mb-2 flex-wrap gap-1">
                <strong>س${i + 1}: ${escapeHtml(q.question_text)}</strong>
                <span class="status-pill gold">${q.marks} درجة • ${escapeHtml(q.source_badge || '')}</span>
              </div>
              ${q.question_type === 'written' ? `
                <textarea class="form-textarea exam-ans" data-qid="${q.id}" placeholder="اكتب إجابتك التحريرية الكاملة هنا..."></textarea>
              ` : `
                <div class="flex-col gap-1">
                  ${(q.options || []).map((opt) => `
                    <label style="display:flex;align-items:center;gap:8px;padding:7px 10px;border-radius:8px;background:var(--bg-surface);cursor:pointer;">
                      <input type="radio" name="q_${q.id}" value="${escapeHtml(opt)}" />
                      <span>${escapeHtml(opt)}</span>
                    </label>
                  `).join('')}
                </div>
              `}
            </div>
          `).join('')}
          <button type="submit" class="btn btn-gold" style="padding:12px 28px;">تسليم الإجابات والتصحيح الفوري</button>
        </form>
      </div>`;

    if (window._examTimerHandle) clearInterval(window._examTimerHandle);
    window._examTimerHandle = setInterval(() => {
      remainingSec--;
      const el = document.getElementById('exam-timer');
      if (!el) { clearInterval(window._examTimerHandle); return; }
      el.textContent = formatTimeSec(remainingSec);
      if (remainingSec <= 0) {
        clearInterval(window._examTimerHandle);
        document.getElementById('exam-submit-form')?.requestSubmit();
      }
    }, 1000);
  },

  async renderHomework(container) {
    const res = await apiFetch('/api/homework');
    container.innerHTML = `
      <div class="card-header"><h2>الواجبات المنزلية وتسليم الحلول</h2></div>
      <div class="grid-2">
        ${res.homework.map((h) => `
          <div class="card">
            <div class="flex justify-between mb-2">
              <span class="status-pill gold">${escapeHtml(h.subject_name || '')}</span>
              <span class="status-pill">الدرجة: ${h.max_score}</span>
            </div>
            <h3>${escapeHtml(h.title)}</h3>
            <p class="text-secondary mt-2" style="font-size:13.5px;">${escapeHtml(h.description)}</p>
            <div class="text-muted mt-2" style="font-size:12px;">آخر موعد: <span class="ltr">${escapeHtml(h.due_at || 'مفتوح')}</span></div>
            ${h.my_submission ? `
              <div class="mt-3" style="padding:10px;border-radius:10px;background:var(--bg-surface-2);border:1px solid var(--border-strong);">
                <div class="status-pill green">تم التسليم ${h.my_submission.score !== null ? `• الدرجة: ${h.my_submission.score}/${h.max_score}` : '• قيد التصحيح'}</div>
                ${h.my_submission.teacher_feedback ? `<div class="mt-2" style="font-size:13px;">ملاحظة الأستاذ: ${escapeHtml(h.my_submission.teacher_feedback)}</div>` : ''}
              </div>` : ''}
            ${window.AppState.user.role === 'student' ? `
              <form class="mt-3" onsubmit="submitHomeworkForm(event, ${h.id})">
                <textarea class="form-textarea" name="answer_text" placeholder="اكتب حلك هنا أو ارفع صورة/PDF..." style="min-height:66px;"></textarea>
                <div class="flex gap-2 mt-2 flex-wrap">
                  <input type="file" name="solution_file" class="form-input" style="flex:1;" />
                  <button type="submit" class="btn btn-gold btn-sm">رفع الحل</button>
                </div>
              </form>` : ''}
          </div>
        `).join('') || '<p class="text-muted">لا توجد واجبات حالياً.</p>'}
      </div>`;
  },

  async renderGrades(container) {
    const u = window.AppState.user;
    const res = await apiFetch('/api/grades');
    const rows = res.grades || [];
    container.innerHTML = `
      <div class="card-header">
        <div>
          <h2>سجل الدرجات والنتائج الرسمية</h2>
          <p class="text-muted" style="font-size:13px;">النظام العراقي الكامل (الفصل الأول، نصف السنة، الفصل الثاني، السعي السنوي، الامتحان النهائي)</p>
        </div>
        <div class="flex gap-2 flex-wrap">
          <button id="btn-dl-grades-xlsx" class="btn btn-gold" onclick="downloadGrades('xlsx')">تنزيل الدرجات Excel (.xlsx) ⬇</button>
          <button id="btn-dl-grades-csv" class="btn btn-outline" onclick="downloadGrades('csv')">تنزيل CSV</button>
          <button id="btn-dl-grades-pdf" class="btn btn-navy" onclick="downloadGrades('pdf')">طباعة / PDF رسمي</button>
        </div>
      </div>

      <div class="card">
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>الطالب</th><th>الصف</th><th>المادة</th>
                <th>ش1 ف1</th><th>ش2 ف1</th><th>معدل ف1</th>
                <th>نصف السنة</th>
                <th>ش1 ف2</th><th>ش2 ف2</th><th>معدل ف2</th>
                <th>السعي السنوي</th><th>النهائي</th><th>النتيجة</th><th>الحالة</th>
              </tr>
            </thead>
            <tbody>
              ${rows.map((r) => `
                <tr>
                  <td><strong>${escapeHtml(r.student_name)}</strong></td>
                  <td>${escapeHtml(r.grade_name || '')}</td>
                  <td>${escapeHtml(r.subject_name || '')}</td>
                  <td>${r.month1 ?? '—'}</td><td>${r.month2 ?? '—'}</td><td><strong>${r.course1_avg ?? '—'}</strong></td>
                  <td>${r.midyear ?? '—'}</td>
                  <td>${r.course2_month1 ?? '—'}</td><td>${r.course2_month2 ?? '—'}</td><td><strong>${r.course2_avg ?? '—'}</strong></td>
                  <td class="text-gold"><strong>${r.annual_endeavor ?? '—'}</strong></td>
                  <td>${r.final_exam ?? '—'}</td>
                  <td><span class="status-pill gold">${r.final_score ?? '—'}</span></td>
                  <td><span class="status-pill green">${escapeHtml(r.grade_status || '')}</span></td>
                </tr>
              `).join('') || '<tr><td colspan="14" class="text-center text-muted">لا توجد درجات مرصودة حالياً.</td></tr>'}
            </tbody>
          </table>
        </div>
      </div>`;
  },

  async renderQrCard(container) {
    const u = window.AppState.user;
    const targetId = u.role === 'student' ? u.id : (await apiFetch('/api/users?role=student')).users[0]?.id;
    if (!targetId) {
      container.innerHTML = '<div class="card">لا يوجد طالب لعرض بطاقته.</div>';
      return;
    }
    const res = await apiFetch(`/api/qr/card/${targetId}`);
    const st = res.student;
    container.innerHTML = `
      <div class="card-header">
        <div>
          <h2>بطاقة الطالب الذكية (QR) والأجهزة المصرح بها</h2>
          <p class="text-muted" style="font-size:13px;">${escapeHtml(res.security_notice)}</p>
        </div>
        <button class="btn btn-gold" onclick="window.print()">طباعة بطاقة الطالب</button>
      </div>
      <div class="id-card-preview mb-3">
        <div class="id-card-head">
          <img src="./assets/icon-192.png" style="width:44px;height:44px;border-radius:10px;border:1.5px solid #c9921a;" alt="crest" />
          <div>
            <div style="font-weight:900;color:#8c6007;font-size:14px;">منصة الأستاذ عامر السكيني التعليمية الذكية</div>
            <div style="font-size:11.5px;color:#4a433a;">العلم يصنع المستقبل — بطاقة دخول رسمية</div>
          </div>
        </div>
        <div class="id-card-body">
          <div style="font-size:13.5px;line-height:1.9;">
            <div><strong>الاسم:</strong> ${escapeHtml(st.full_name)}</div>
            <div><strong>رمز الطالب:</strong> <span class="ltr">${escapeHtml(st.student_code)}</span></div>
            <div><strong>الصف:</strong> ${escapeHtml(st.grade_name || '')} — شعبة ${escapeHtml(st.section_name || '')}</div>
            <div><strong>النسخة:</strong> v${st.qr_version} (${st.qr_activated ? 'مفعّلة' : 'بانتظار التفعيل'})</div>
          </div>
          <img src="${escapeHtml(resolveMediaUrl('/api/qr/image/' + st.id + '?t=' + Date.now(), './assets/icon-192.png'))}" style="width:128px;height:128px;border:2px solid #c9921a;border-radius:10px;" alt="QR" />
        </div>
      </div>
      <div class="card no-print">
        <div class="card-header"><h3 class="card-title">الأجهزة المصرح لها لحسابي</h3></div>
        <div id="my-devices-list">جاري التحميل...</div>
      </div>`;
    const devRes = await apiFetch('/api/devices');
    document.getElementById('my-devices-list').innerHTML = devRes.devices.map((d) => `
      <div style="display:flex;justify-content:space-between;align-items:center;padding:10px;border-bottom:1px solid var(--border);flex-wrap:wrap;gap:8px;">
        <div>
          <strong>${escapeHtml(d.device_name)}</strong>
          <div class="text-muted" style="font-size:12px;">آخر ظهور: <span class="ltr">${escapeHtml(d.last_seen_at)}</span> • الحالة: ${d.is_authorized ? 'مصرح' : 'ملغى'}</div>
        </div>
        ${d.is_authorized ? `<button class="btn btn-danger btn-sm" onclick="revokeMyDevice(${d.id})">إلغاء تصريح الجهاز</button>` : ''}
      </div>`).join('') || '<p class="text-muted">لا توجد أجهزة مسجلة.</p>';
  },
};

function openLecturePlayer(lectureId, seekSec = null) {
  window.AppState.selectedLectureId = lectureId;
  window.AppState.seekToSec = seekSec;
  navigateTo('lectures');
}

function seekLectureVideo(sec) {
  const v = document.getElementById('main-lecture-video');
  if (v) {
    v.currentTime = Number(sec) || 0;
    v.play().catch(() => {});
    v.scrollIntoView({ behavior: 'smooth', block: 'center' });
  }
}

async function startEncryptedDownload(key, lectureId, videoId, fileId, title, subjectName, url, mimeType, summary, ttlDays) {
  const quality = document.getElementById('dl-quality-select')?.value || '720p';
  const banner = document.getElementById('dl-progress-banner');
  banner.classList.remove('hidden');
  banner.innerHTML = `
    <div class="flex justify-between items-center mb-2 flex-wrap gap-2">
      <strong id="dl-label">جاري تحميل وتشفير: ${escapeHtml(title)} (${quality})</strong>
      <div class="flex gap-1">
        <button class="btn btn-outline btn-sm" onclick="OfflineVault.pauseDownload('${key}')">إيقاف مؤقت ⏸</button>
      </div>
    </div>
    <div class="progress-track"><div id="dl-fill" class="progress-fill" style="width:0%"></div></div>
    <div id="dl-meta-txt" class="text-muted mt-2" style="font-size:12px;">0%</div>`;
  try {
    await OfflineVault.downloadResource({
      key, lectureId, videoId, fileId, title, subjectName, url, quality, mimeType, summary, ttlDays,
      onProgress: (p) => {
        const fill = document.getElementById('dl-fill');
        const txt = document.getElementById('dl-meta-txt');
        if (fill) fill.style.width = `${p.percent}%`;
        if (txt) txt.textContent = p.status === 'paused' ? `متوقف مؤقتاً عند ${p.percent}%` : `${p.percent}% — ${formatBytes(p.downloaded)} / ${formatBytes(p.total)}`;
      },
    });
  } catch (err) {
    showToast(err.message);
  }
}

async function playOfflineEncrypted(key) {
  try {
    const { url, meta } = await OfflineVault.getDecryptedBlobUrl(key);
    const area = document.getElementById('offline-player-area');
    area.innerHTML = `
      <div class="card mb-3">
        <div class="card-header">
          <h3 class="card-title">تشغيل أوفلاين مشفّر: ${escapeHtml(meta.title)}</h3>
          <span class="status-pill green">يعمل بدون إنترنت ✓</span>
        </div>
        <div class="video-frame">
          <video controls autoplay playsinline src="${url}"></video>
        </div>
      </div>`;
    area.scrollIntoView({ behavior: 'smooth' });
  } catch (err) {
    showToast(err.message);
  }
}

async function resumeOfflineDownload(key) {
  const items = await OfflineVault.listDownloads();
  const it = items.find((i) => i.key === key);
  if (!it) return;
  showToast('جاري استكمال التحميل...');
  await OfflineVault.downloadResource(it);
  navigateTo('offline');
}

async function deleteOfflineItem(key) {
  await OfflineVault.deleteDownload(key);
  navigateTo('offline');
}

async function filterOfflineSearch(val) {
  const matches = await OfflineVault.searchLocalIndex(val);
  showToast(`تم العثور على ${matches.length} نتيجة في التخزين المحلي`, 1800);
}

async function triggerManualSync() {
  try {
    const r = await OfflineVault.syncNow();
    showToast(r.offline ? 'لا يوجد اتصال بالإنترنت حالياً' : `تمت المزامنة: ${r.synced_progress_count} تقدم، ${r.processed_ai_questions_count} سؤال.`);
  } catch (err) {
    showToast(err.message);
  }
}

async function sendLectureQuestion(lectureId, subjectId) {
  const txt = document.getElementById('lec-q-input').value.trim();
  if (!txt) return;
  await apiFetch('/api/questions', { method: 'POST', body: { lecture_id: lectureId, subject_id: subjectId, question_text: txt } });
  showToast('تم إرسال سؤالك إلى المدرس');
  StudentViews.renderLectureDetail(document.getElementById('page-content'), lectureId);
}

function startExam(examId) {
  window.AppState.activeExamId = examId;
  navigateTo('exams');
}

async function submitActiveExam(e, examId) {
  e.preventDefault();
  if (window._examTimerHandle) clearInterval(window._examTimerHandle);
  const answers = {};
  document.querySelectorAll('#exam-submit-form input[type="radio"]:checked').forEach((r) => {
    answers[r.name.replace('q_', '')] = r.value;
  });
  document.querySelectorAll('#exam-submit-form .exam-ans').forEach((ta) => {
    answers[ta.dataset.qid] = ta.value.trim();
  });
  try {
    const res = await apiFetch(`/api/exams/${examId}/submit`, { method: 'POST', body: { answers } });
    window.AppState.activeExamId = null;
    openModal(
      'نتيجة الاختبار الفورية',
      `<div class="text-center">
         <div class="kpi-value" style="font-size:38px;">${res.auto_score} / ${res.max_score}</div>
         <div class="status-pill ${res.percentage >= 50 ? 'green' : 'red'} mt-2">${res.percentage}% — ${res.grading_status === 'graded' ? 'مصحح بالكامل' : 'بانتظار تصحيح الأسئلة التحريرية'}</div>
         <div class="flex justify-center gap-2 mt-4">
           <button class="btn btn-gold" onclick="closeModal();navigateTo('ai')">تحليل نقاط الضعف بالذكاء الاصطناعي</button>
           <button class="btn btn-ghost" onclick="closeModal();navigateTo('exams')">إغلاق</button>
         </div>
       </div>`,
      '560px'
    );
  } catch (err) {
    showToast(err.message);
  }
}

async function submitHomeworkForm(e, hwId) {
  e.preventDefault();
  const fd = new FormData(e.target);
  try {
    await apiFetch(`/api/homework/${hwId}/submit`, { method: 'POST', body: fd });
    showToast('تم رفع حل الواجب بنجاح!');
    navigateTo('homework');
  } catch (err) {
    showToast(err.message);
  }
}

async function revokeMyDevice(id) {
  await apiFetch(`/api/devices/${id}`, { method: 'DELETE' });
  showToast('تم إلغاء تصريح الجهاز');
  navigateTo('qr');
}
