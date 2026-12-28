/* Smart AI Assistant ('المساعد الذكي – اسأل الأستاذ عامر'), Universal Search, Video Timestamp Search, OCR Image Solver, Voice/TTS, Smart Exam Assistant */
window.AIViews = {
  async renderAIWorkspace(container) {
    const u = window.AppState.user;
    const grades = window.AppState.curriculum.grades || [];
    const defaultGradeId = u.grade_id || (grades.find((g) => g.name === 'الرابع العلمي')?.id) || grades[0]?.id;
    const subjects = (window.AppState.curriculum.subjects || []).filter((s) => s.grade_id === Number(defaultGradeId));
    const convRes = await apiFetch('/api/ai/conversations').catch(() => ({ conversations: [] }));
    const actionsRes = await apiFetch('/api/ai/actions').catch(() => ({ actions: [] }));

    container.innerHTML = `
      <div class="card-header">
        <div>
          <h2>المساعد الذكي – اسأل الأستاذ عامر</h2>
          <p class="text-muted" style="font-size:13px;">مدعوم بنظام RAG المرتبط مباشرةً بالمناهج العراقية وملزمة الـ 163 صفحة وتفريغ المحاضرات</p>
        </div>
        <div class="flex gap-2 flex-wrap">
          <select id="ai-grade-select" class="form-select" style="width:auto;" onchange="refreshAiSubjects()">
            ${grades.map((g) => `<option value="${g.id}" ${g.id === Number(defaultGradeId) ? 'selected' : ''}>${escapeHtml(g.name)}</option>`).join('')}
          </select>
          <select id="ai-subject-select" class="form-select" style="width:auto;">
            <option value="">تحديد تلقائي للمادة</option>
            ${subjects.map((s) => `<option value="${s.id}">${escapeHtml(s.name)}</option>`).join('')}
          </select>
        </div>
      </div>

      <div class="tabs">
        <button id="ai-tab-chat" class="tab-btn active" onclick="switchAiTab('chat')">المحادثة الذكية</button>
        <button id="ai-tab-search" class="tab-btn" onclick="switchAiTab('search')">البحث الذكي وداخل الفيديو</button>
        <button id="ai-tab-image" class="tab-btn" onclick="switchAiTab('image')">حل الأسئلة بالصور (OCR)</button>
        <button id="ai-tab-exam" class="tab-btn" onclick="switchAiTab('exam')">مساعد الامتحانات ونقاط الضعف</button>
      </div>

      <!-- TAB 1: Smart Chat -->
      <div id="ai-pane-chat" class="ai-workspace">
        <div class="ai-history-panel">
          <button class="btn btn-gold btn-sm w-full mb-2" onclick="startNewAiConv()">+ محادثة جديدة</button>
          <input id="ai-conv-filter" class="form-input mb-2" style="padding:7px 10px;font-size:12.5px;" placeholder="بحث في سجل محادثاتي..." oninput="filterAiConversations(this.value)" />
          <div id="ai-convs-list" class="flex-col gap-1">
            ${convRes.conversations.map((c) => `
              <div style="display:flex;justify-content:space-between;align-items:center;gap:4px;padding:7px 9px;border-radius:9px;background:var(--bg-surface-2);font-size:12.4px;">
                <button style="text-align:right;flex:1;color:var(--text-primary);font-weight:700;" onclick="loadAiConversation(${c.id})">${escapeHtml(c.title)}</button>
                <button style="color:#fb7185;font-size:12px;" title="حذف" onclick="deleteAiConv(${c.id})">✕</button>
              </div>
            `).join('') || '<p class="text-muted" style="font-size:12px;">لا توجد محادثات سابقة بعد.</p>'}
          </div>
        </div>

        <div class="ai-chat-panel">
          <div class="ai-chips">
            ${(actionsRes.actions || []).map((a) => `
              <button class="ai-chip" onclick="triggerAiQuickAction('${a.mode}', '${escapeHtml(a.label)}')">${escapeHtml(a.label)}</button>
            `).join('')}
          </div>
          <div id="ai-messages-box" class="ai-messages">
            <div class="msg-bubble assistant">
              <strong style="color:var(--gold-text);">مرحباً بك في المساعد الذكي – اسأل الأستاذ عامر!</strong>
              <p class="mt-2">اختر صفك ومادتك واسألني بأي صيغة (حتى باللهجة العراقية مثل: <em>«شنو الفرق بين الفاعل الضمير المتصل والمستتر؟»</em>)، وسأعطيك شرحاً دقيقاً مستنداً إلى مصادر المنصة المعتمدة مع رقم الصفحة ومقطع الفيديو.</p>
            </div>
          </div>
          <div class="ai-composer">
            <div class="flex gap-2 items-center flex-wrap">
              <input id="ai-question-input" class="form-input" style="flex:1;" placeholder="اكتب سؤالك هنا (مثال: ما الفرق بين الفاعل الضمير المتصل والفاعل الضمير المستتر؟)" onkeydown="if(event.key==='Enter'&&!event.shiftKey){event.preventDefault();sendAiQuestion();}" />
              <button id="btn-voice-ask" class="btn btn-ghost" title="تسجيل سؤال صوتي" onclick="startVoiceRecognition()">🎙 صوتي</button>
              <button id="btn-send-ai" class="btn btn-gold" onclick="sendAiQuestion()">إرسال السؤال</button>
            </div>
            <div class="flex justify-between items-center flex-wrap gap-2" style="font-size:12px;color:var(--text-muted);">
              <span>يتم عزل المنهج تلقائياً حسب الصف الدراسي المختار لمنع خلط المناهج.</span>
              <div class="flex items-center gap-1">
                <span>سرعة القراءة الصوتية:</span>
                <select id="tts-rate-select" class="form-select" style="width:auto;padding:2px 6px;font-size:11.5px;">
                  <option value="0.8">0.8x</option>
                  <option value="1" selected>1.0x</option>
                  <option value="1.25">1.25x</option>
                  <option value="1.5">1.5x</option>
                </select>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- TAB 2: Universal & Inside-Video Search -->
      <div id="ai-pane-search" class="hidden">
        <div class="card mb-3">
          <div class="flex gap-2 flex-wrap">
            <input id="universal-search-input" class="form-input" style="flex:1;" placeholder="ابحث بكلمة أو سؤال أو باللهجة العراقية (مثال: الضمير المستتر، تأنيث الفعل، شنو الفاعل)..." onkeydown="if(event.key==='Enter') runUniversalSearch()" />
            <button id="btn-run-universal-search" class="btn btn-gold" onclick="runUniversalSearch()">بحث ذكي شامل</button>
          </div>
        </div>
        <div id="universal-search-results"></div>
      </div>

      <!-- TAB 3: Image OCR Solver -->
      <div id="ai-pane-image" class="hidden">
        <div class="card mb-3">
          <h3 class="card-title mb-2">تصوير أو رفع صورة السؤال للحل بالذكاء الاصطناعي</h3>
          <p class="text-muted mb-3" style="font-size:13px;">يدعم قراءة النص العربي والرياضيات (Tesseract OCR عربي/إنكليزي)، ثم البحث في منهج الصف وتقديم الحل خطوة بخطوة مع المصادر.</p>
          <form onsubmit="submitImageQuestion(event)">
            <div class="grid-2">
              <div class="form-group">
                <label class="form-label">صورة السؤال (من الكاميرا أو المعرض)</label>
                <input id="ocr-image-input" type="file" accept="image/*" class="form-input" required />
              </div>
              <div class="form-group">
                <label class="form-label">ملاحظة إضافية (اختياري)</label>
                <input id="ocr-note-input" class="form-input" placeholder="مثال: أعرب الجملة أو حل المعادلة..." />
              </div>
            </div>
            <button id="btn-solve-image" type="submit" class="btn btn-gold">تحليل الصورة وحل السؤال</button>
          </form>
        </div>
        <div id="ocr-result-area"></div>
      </div>

      <!-- TAB 4: Smart Exam Assistant -->
      <div id="ai-pane-exam" class="hidden">
        <div class="grid-2">
          <div class="card">
            <h3 class="card-title mb-2">مولّد الامتحانات الذكي</h3>
            <p class="text-muted mb-3" style="font-size:12.8px;">يُميز النظام بوضوح بين الأسئلة التدريبية المولدة بالذكاء الاصطناعي والأسئلة الوزارية الرسمية.</p>
            <div class="form-group">
              <label class="form-label">مستوى الصعوبة</label>
              <select id="ai-exam-diff" class="form-select">
                <option value="easy">سهل</option>
                <option value="medium" selected>متوسط</option>
                <option value="ministerial_hard">وزاري متقدم</option>
              </select>
            </div>
            <div class="form-group">
              <label class="form-label">عدد الأسئلة</label>
              <input id="ai-exam-count" type="number" min="3" max="10" value="5" class="form-input" />
            </div>
            <div class="flex gap-2 flex-wrap">
              <button class="btn btn-gold" onclick="generateAiPracticeExam(false)">إنشاء اختبار تدريبي ذكي</button>
              <button class="btn btn-outline" onclick="generateAiPracticeExam(true)">اختبار علاجي من أخطائي السابقة</button>
            </div>
          </div>
          <div class="card">
            <h3 class="card-title mb-2">تحليل نقاط الضعف وخطة المراجعة</h3>
            <div id="ai-weakness-box">جاري التحليل...</div>
          </div>
        </div>
      </div>`;

    this.loadWeaknessReport();
  },

  async loadWeaknessReport() {
    const box = document.getElementById('ai-weakness-box');
    if (!box) return;
    const res = await apiFetch('/api/ai/exam-assistant/analyze').catch(() => null);
    if (!res) { box.textContent = 'لا توجد محاولات كافية بعد.'; return; }
    box.innerHTML = `
      <div class="status-pill sky mb-2">تم تحليل ${res.attempts_analyzed} محاولة امتحانية</div>
      ${(res.topic_mastery || []).map((t) => `
        <div class="mb-2">
          <div class="flex justify-between" style="font-size:13px;"><strong>${escapeHtml(t.topic)}</strong><span>${t.mastery_percent}% (${t.correct}/${t.total})</span></div>
          <div class="progress-track"><div class="progress-fill" style="width:${t.mastery_percent}%;background:${t.mastery_percent < 70 ? '#e11d48' : '#10b981'};"></div></div>
        </div>
      `).join('') || '<p class="text-muted">أجب عن اختبار واحد على الأقل لعرض التحليل.</p>'}
      <div class="mt-3">
        <strong style="color:var(--gold-text);font-size:13.5px;">خطة المراجعة المقترحة:</strong>
        ${(res.revision_plan || []).map((p) => `<div style="font-size:13px;margin-top:4px;">• ${escapeHtml(p)}</div>`).join('')}
      </div>`;
  },
};

function refreshAiSubjects() {
  const gid = Number(document.getElementById('ai-grade-select').value);
  const subjs = (window.AppState.curriculum.subjects || []).filter((s) => s.grade_id === gid);
  document.getElementById('ai-subject-select').innerHTML =
    '<option value="">تحديد تلقائي للمادة</option>' +
    subjs.map((s) => `<option value="${s.id}">${escapeHtml(s.name)}</option>`).join('');
}

function switchAiTab(tab) {
  ['chat', 'search', 'image', 'exam'].forEach((t) => {
    document.getElementById('ai-tab-' + t)?.classList.toggle('active', t === tab);
    document.getElementById('ai-pane-' + t)?.classList.toggle('hidden', t !== tab);
  });
}

function startNewAiConv() {
  window.AppState.activeConvId = null;
  document.getElementById('ai-messages-box').innerHTML = `
    <div class="msg-bubble assistant"><strong style="color:var(--gold-text);">محادثة جديدة — اسأل الأستاذ عامر!</strong><p class="mt-2">اكتب سؤالك الآن أو استخدم الأزرار السريعة بالأعلى.</p></div>`;
}

function _renderAiMessageHtml(role, content, citations = [], msgId = null, isFav = false, isGrounded = true) {
  const citHtml = (citations || []).length
    ? `<div class="mt-2"><strong style="font-size:12.5px;color:var(--gold-text);">المصادر التعليمية المستندة إليها:</strong>` +
      citations.map((c) => `
        <div class="citation-card">
          <div class="flex justify-between items-center flex-wrap gap-1">
            <strong>${escapeHtml(c.source_title)}</strong>
            <div class="flex gap-1">
              ${c.page_number ? `<span class="status-pill gold">صفحة ${c.page_number}</span>` : ''}
              ${c.timestamp_formatted ? `<span class="status-pill sky ltr">${c.timestamp_formatted}</span>` : ''}
            </div>
          </div>
          <div class="text-secondary mt-1">${escapeHtml(c.snippet || '')}</div>
          <div class="flex gap-1 mt-2 flex-wrap">
            ${c.file_url ? `<button class="btn btn-outline btn-sm" onclick="openPdfModal('${escapeHtml(c.file_url)}', '${escapeHtml(c.source_title)} — ص ${c.page_number || 1}')">فتح الصفحة في PDF</button>` : ''}
            ${c.lecture_id ? `<button class="btn btn-gold btn-sm" onclick="openLecturePlayer(${c.lecture_id}, ${c.timestamp_sec || 0})">${c.timestamp_formatted ? `الانتقال للدقيقة ${c.timestamp_formatted}` : 'فتح المحاضرة'}</button>` : ''}
          </div>
        </div>`).join('') + `</div>`
    : '';

  const controls = role === 'assistant'
    ? `<div class="flex gap-2 mt-2 items-center flex-wrap">
         <button class="btn btn-ghost btn-sm" onclick="speakArabicText(this.closest('.msg-bubble').querySelector('.msg-body').innerText)">🔊 قراءة صوتية</button>
         ${msgId ? `<button class="btn btn-ghost btn-sm" onclick="toggleAiFav(${msgId}, this)">${isFav ? '★ مفضلة' : '☆ أضف للمفضلة'}</button>` : ''}
         <span class="status-pill ${isGrounded ? 'green' : 'gold'}">${isGrounded ? 'مستند لمصادر المنصة' : 'إجابة تعليمية عامة'}</span>
       </div>`
    : '';

  return `
    <div class="msg-bubble ${role}">
      <div class="msg-body">${role === 'user' ? escapeHtml(content) : renderSimpleMarkdown(content)}</div>
      ${citHtml}
      ${controls}
    </div>`;
}

async function sendAiQuestion(actionMode = 'ask', overrideText = null) {
  const input = document.getElementById('ai-question-input');
  const q = (overrideText !== null ? overrideText : input.value).trim();
  if (!q) return;
  const gradeId = Number(document.getElementById('ai-grade-select').value) || null;
  const subjVal = document.getElementById('ai-subject-select').value;
  const subjectId = subjVal ? Number(subjVal) : null;
  const box = document.getElementById('ai-messages-box');

  if (!overrideText) input.value = '';
  box.insertAdjacentHTML('beforeend', _renderAiMessageHtml('user', q));
  box.scrollTop = box.scrollHeight;

  if (!navigator.onLine) {
    await OfflineVault.queueOfflineAiQuestion(q, gradeId, subjectId, actionMode);
    box.insertAdjacentHTML('beforeend', _renderAiMessageHtml('assistant', 'تم حفظ سؤالك محلياً لأنك غير متصل بالإنترنت، وسيُجاب عنه تلقائياً عند عودة الاتصال.', [], null, false, false));
    return;
  }

  try {
    const res = await apiFetch('/api/ai/ask', {
      method: 'POST',
      body: { question: q, grade_id: gradeId, subject_id: subjectId, conversation_id: window.AppState.activeConvId, action_mode: actionMode },
    });
    window.AppState.activeConvId = res.conversation_id;
    box.insertAdjacentHTML('beforeend', _renderAiMessageHtml('assistant', res.answer, res.citations, res.message_id, false, res.is_grounded));
    box.scrollTop = box.scrollHeight;
    await OfflineVault.cacheAiAnswer(q, res.answer, res.citations);
  } catch (err) {
    showToast(err.message);
  }
}

function triggerAiQuickAction(mode, label) {
  const cur = document.getElementById('ai-question-input').value.trim();
  const prompt = cur || `${label} لموضوع الفاعل (الفرق بين الضمير المتصل والضمير المستتر)`;
  sendAiQuestion(mode, prompt);
}

async function loadAiConversation(convId) {
  const res = await apiFetch(`/api/ai/conversations/${convId}`);
  window.AppState.activeConvId = convId;
  const box = document.getElementById('ai-messages-box');
  box.innerHTML = res.messages.map((m) => _renderAiMessageHtml(m.role, m.content, m.citations, m.id, !!m.is_favorite, !!m.is_grounded)).join('');
  box.scrollTop = box.scrollHeight;
}

async function deleteAiConv(convId) {
  await apiFetch(`/api/ai/conversations/${convId}`, { method: 'DELETE' });
  showToast('تم حذف المحادثة');
  navigateTo('ai');
}

async function toggleAiFav(msgId, btn) {
  const r = await apiFetch(`/api/ai/messages/${msgId}/favorite`, { method: 'POST' });
  btn.textContent = r.is_favorite ? '★ مفضلة' : '☆ أضف للمفضلة';
}

async function filterAiConversations(q) {
  const res = await apiFetch(`/api/ai/conversations?q=${encodeURIComponent(q)}`);
  document.getElementById('ai-convs-list').innerHTML = res.conversations.map((c) => `
    <div style="display:flex;justify-content:space-between;align-items:center;gap:4px;padding:7px 9px;border-radius:9px;background:var(--bg-surface-2);font-size:12.4px;">
      <button style="text-align:right;flex:1;color:var(--text-primary);font-weight:700;" onclick="loadAiConversation(${c.id})">${escapeHtml(c.title)}</button>
      <button style="color:#fb7185;" onclick="deleteAiConv(${c.id})">✕</button>
    </div>`).join('') || '<p class="text-muted">لا نتائج</p>';
}

function startVoiceRecognition() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) {
    showToast('متصفحك لا يدعم الإدخال الصوتي المباشر — يمكنك الكتابة مباشرة');
    return;
  }
  const rec = new SR();
  rec.lang = 'ar-IQ';
  rec.onresult = (ev) => {
    const text = ev.results[0][0].transcript;
    document.getElementById('ai-question-input').value = text;
    showToast('تم تحويل الصوت إلى نص بنجاح');
  };
  rec.onerror = () => showToast('تعذر التقاط الصوت، يرجى المحاولة مرة أخرى');
  rec.start();
  showToast('تحدث الآن بسؤالك (يدعم اللهجة العراقية والفصحى)...');
}

function speakArabicText(text) {
  if (!('speechSynthesis' in window)) {
    showToast('المتصفح لا يدعم القراءة الصوتية');
    return;
  }
  speechSynthesis.cancel();
  const utt = new SpeechSynthesisUtterance(text.slice(0, 1200));
  utt.lang = 'ar-SA';
  utt.rate = Number(document.getElementById('tts-rate-select')?.value || 1);
  speechSynthesis.speak(utt);
}

async function runUniversalSearch() {
  const q = document.getElementById('universal-search-input').value.trim();
  if (!q) return;
  const gradeId = Number(document.getElementById('ai-grade-select')?.value || 0) || '';
  const area = document.getElementById('universal-search-results');
  area.innerHTML = '<div class="card">جاري البحث الدلالي الشامل...</div>';
  try {
    const res = await apiFetch(`/api/search/universal?q=${encodeURIComponent(q)}${gradeId ? '&grade_id=' + gradeId : ''}`);
    area.innerHTML = `
      <div class="card mb-3">
        <div class="flex justify-between items-center flex-wrap gap-2">
          <strong>تم العثور على ${res.total_results} نتيجة مرتبطة بـ «${escapeHtml(q)}»</strong>
          ${res.expanded_query !== q ? `<span class="status-pill sky">تحليل اللهجة: ${escapeHtml(res.expanded_query)}</span>` : ''}
        </div>
      </div>
      ${res.videos.length ? `
        <div class="card mb-3">
          <h3 class="card-title mb-2">مقاطع مطابقة داخل الفيديوهات (اضغط للانتقال للدقيقة)</h3>
          <div class="flex-col gap-2">
            ${res.videos.map((v) => `
              <div style="display:flex;justify-content:space-between;align-items:center;padding:10px;background:var(--bg-surface-2);border-radius:10px;gap:10px;flex-wrap:wrap;">
                <div>
                  <strong>${escapeHtml(v.chapter_title)}</strong>
                  <div class="text-muted" style="font-size:12px;">${escapeHtml(v.lecture_title)} — ${escapeHtml(v.snippet)}</div>
                </div>
                <button class="btn btn-gold btn-sm ltr" onclick="openLecturePlayer(${v.lecture_id}, ${v.start_sec})">▶ ${v.timestamp_formatted}</button>
              </div>`).join('')}
          </div>
        </div>` : ''}
      ${res.curriculum_passages.length ? `
        <div class="card mb-3">
          <h3 class="card-title mb-2">نتائج من الملازم والكتب والمناهج (RAG)</h3>
          ${res.curriculum_passages.map((c) => `
            <div class="citation-card">
              <div class="flex justify-between flex-wrap gap-1">
                <strong>${escapeHtml(c.source_title)}</strong>
                ${c.page_number ? `<span class="status-pill gold">صفحة ${c.page_number}</span>` : ''}
              </div>
              <div class="mt-1 text-secondary">${escapeHtml(c.snippet)}</div>
              ${c.file_url ? `<button class="btn btn-outline btn-sm mt-2" onclick="openPdfModal('${escapeHtml(c.file_url)}', '${escapeHtml(c.source_title)}')">فتح في PDF</button>` : ''}
            </div>`).join('')}
        </div>` : ''}
      ${res.exams_and_ministerial.length ? `
        <div class="card">
          <h3 class="card-title mb-2">الأسئلة الوزارية والاختبارات المرتبطة</h3>
          ${res.exams_and_ministerial.map((ex) => `
            <div style="padding:10px;border-bottom:1px solid var(--border);">
              <span class="status-pill gold">${escapeHtml(ex.source_badge)}</span>
              <div class="mt-1">${escapeHtml(ex.question_text)}</div>
            </div>`).join('')}
        </div>` : ''}`;
  } catch (err) {
    area.innerHTML = `<div class="card">${escapeHtml(err.message)}</div>`;
  }
}

async function submitImageQuestion(e) {
  e.preventDefault();
  const file = document.getElementById('ocr-image-input').files?.[0];
  if (!file) return;
  const fd = new FormData();
  fd.append('image', file);
  fd.append('student_note', document.getElementById('ocr-note-input').value.trim());
  const gId = document.getElementById('ai-grade-select')?.value;
  if (gId) fd.append('grade_id', gId);
  const area = document.getElementById('ocr-result-area');
  area.innerHTML = '<div class="card">جاري قراءة الصورة (OCR) واسترجاع المصادر وبناء الحل...</div>';
  try {
    const res = await apiFetch('/api/ai/solve-image', { method: 'POST', body: fd });
    area.innerHTML = `
      <div class="card">
        <div class="flex justify-between items-center flex-wrap gap-2 mb-2">
          <h3 class="card-title">الحل الذكي للسؤال المصوّر</h3>
          <span class="status-pill gold">${escapeHtml(res.detected_subject)} • ${escapeHtml(res.grade_name)}</span>
        </div>
        <div style="padding:10px;background:var(--bg-surface-2);border-radius:10px;margin-bottom:12px;">
          <strong>النص المستخرج من الصورة:</strong>
          <div class="mt-1">${escapeHtml(res.extracted_text)}</div>
        </div>
        <h4 style="color:var(--gold-text);">خطوات الحل:</h4>
        ${(res.explanation_steps || []).map((st) => `<div style="margin:4px 0;">${escapeHtml(st)}</div>`).join('')}
        <div class="status-pill green mt-2">الإجابة النهائية: ${escapeHtml(res.final_answer)}</div>
        <div class="mt-3">${renderSimpleMarkdown(res.full_answer)}</div>
      </div>`;
  } catch (err) {
    area.innerHTML = `<div class="card" style="color:#fb7185;">${escapeHtml(err.message)}</div>`;
  }
}

async function generateAiPracticeExam(fromMistakes) {
  const gradeId = Number(document.getElementById('ai-grade-select').value);
  const subjVal = document.getElementById('ai-subject-select').value;
  let subjectId = subjVal ? Number(subjVal) : null;
  if (!subjectId) {
    const subjs = (window.AppState.curriculum.subjects || []).filter((s) => s.grade_id === gradeId);
    subjectId = subjs[0]?.id;
  }
  if (!subjectId) { showToast('لا توجد مادة متاحة لهذا الصف'); return; }
  const res = await apiFetch('/api/ai/exam-assistant/generate', {
    method: 'POST',
    body: {
      grade_id: gradeId,
      subject_id: subjectId,
      difficulty: document.getElementById('ai-exam-diff').value,
      question_count: Number(document.getElementById('ai-exam-count').value || 5),
      from_past_mistakes: fromMistakes,
    },
  });
  showToast('تم توليد الاختبار التدريبي بنجاح!');
  startExam(res.exam_id);
}
