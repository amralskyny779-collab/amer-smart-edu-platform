/* Interactive Primary Literacy Studio:
   1. All 28 Arabic Letters (4 positional forms, short/long vowels, Iraqi قراءتي vocabulary, Arabic TTS voice)
   2. Graded Iraqi Reading & Syllable Lessons (دادا، دار، بابا، ماما، ريف مناف، نبيل بقال، مدرستي)
   3. Interactive HTML5 Canvas Arabic Handwriting Tracing Board on ruled lines + star reward + PNG download
   4. Audio-Visual Letters & Reading Mini-Quiz */
window.PrimaryLiteracyViews = (function () {
  const LETTERS = [
    { ch: 'أ', name: 'ألف', f: ['أ', 'ـأ', 'ـأ', 'أ'], words: ['أسد 🦁', 'أرنب 🐰', 'أُمّ 👩'] },
    { ch: 'ب', name: 'باء', f: ['بـ', 'ـبـ', 'ـب', 'ب'], words: ['بابا 👨', 'بطة 🦆', 'بيت 🏠'] },
    { ch: 'ت', name: 'تاء', f: ['تـ', 'ـتـ', 'ـت', 'ت'], words: ['تمر 🌴', 'تفاح 🍎', 'تين 🍃'] },
    { ch: 'ث', name: 'ثاء', f: ['ثـ', 'ـثـ', 'ـث', 'ث'], words: ['ثعلب 🦊', 'ثلج ❄️', 'ثوب 👕'] },
    { ch: 'ج', name: 'جيم', f: ['جـ', 'ـجـ', 'ـج', 'ج'], words: ['جمل 🐪', 'جبل ⛰️', 'جسر 🌉'] },
    { ch: 'ح', name: 'حاء', f: ['حـ', 'ـحـ', 'ـح', 'ح'], words: ['حصان 🐴', 'حليب 🥛', 'حقيبة 🎒'] },
    { ch: 'خ', name: 'خاء', f: ['خـ', 'ـخـ', 'ـخ', 'خ'], words: ['خروف 🐑', 'خبز 🍞', 'خيمة ⛺'] },
    { ch: 'د', name: 'دال', f: ['د', 'ـد', 'ـد', 'د'], words: ['دار 🏠', 'دادا 👶', 'ديك 🐓'] },
    { ch: 'ذ', name: 'ذال', f: ['ذ', 'ـذ', 'ـذ', 'ذ'], words: ['ذئب 🐺', 'ذرة 🌽', 'ذهب 🥇'] },
    { ch: 'ر', name: 'راء', f: ['ر', 'ـر', 'ـر', 'ر'], words: ['ريف 🌾', 'رمان 🍎', 'رسم 🎨'] },
    { ch: 'ز', name: 'زاي', f: ['ز', 'ـز', 'ـز', 'ز'], words: ['زهرة 🌸', 'زرافة 🦒', 'زيتون 🫒'] },
    { ch: 'س', name: 'سين', f: ['سـ', 'ـسـ', 'ـس', 'س'], words: ['سمك 🐟', 'ساعة ⏰', 'سماء 🌤️'] },
    { ch: 'ش', name: 'شين', f: ['شـ', 'ـشـ', 'ـش', 'ش'], words: ['شمس ☀️', 'شجرة 🌳', 'شمعة 🕯️'] },
    { ch: 'ص', name: 'صاد', f: ['صـ', 'ـصـ', 'ـص', 'ص'], words: ['صقر 🦅', 'صوت 🔊', 'صباح 🌅'] },
    { ch: 'ض', name: 'ضاد', f: ['ضـ', 'ـضـ', 'ـض', 'ض'], words: ['ضفدع 🐸', 'ضوء ✨', 'ضرس 🦷'] },
    { ch: 'ط', name: 'طاء', f: ['طـ', 'ـطـ', 'ـط', 'ط'], words: ['طائر 🐦', 'طبل 🥁', 'طالب 🎒'] },
    { ch: 'ظ', name: 'ظاء', f: ['ظـ', 'ـظـ', 'ـظ', 'ظ'], words: ['ظرف ✉️', 'ظل 🌳', 'ظبي 🦌'] },
    { ch: 'ع', name: 'عين', f: ['عـ', 'ـعـ', 'ـع', 'ع'], words: ['علم 🇮🇶', 'عسل 🍯', 'عصفور 🐥'] },
    { ch: 'غ', name: 'غين', f: ['غـ', 'ـغـ', 'ـغ', 'غ'], words: ['غزال 🦌', 'غيمة ☁️', 'غصن 🌿'] },
    { ch: 'ف', name: 'فاء', f: ['فـ', 'ـفـ', 'ـف', 'ف'], words: ['فيل 🐘', 'فراشة 🦋', 'فم 👄'] },
    { ch: 'ق', name: 'قاف', f: ['قـ', 'ـقـ', 'ـق', 'ق'], words: ['قلم ✏️', 'قمر 🌙', 'قطة 🐱'] },
    { ch: 'ك', name: 'كاف', f: ['كـ', 'ـكـ', 'ـك', 'ك'], words: ['كتاب 📖', 'كرة ⚽', 'كلب 🐕'] },
    { ch: 'ل', name: 'لام', f: ['لـ', 'ـلـ', 'ـل', 'ل'], words: ['ليمون 🍋', 'لبن 🥛', 'ليل 🌙'] },
    { ch: 'م', name: 'ميم', f: ['مـ', 'ـمـ', 'ـم', 'م'], words: ['ماما 👩', 'مدرسة 🏫', 'ماء 💧'] },
    { ch: 'ن', name: 'نون', f: ['نـ', 'ـنـ', 'ـن', 'ن'], words: ['نخلة 🌴', 'نجم ⭐', 'نهر 🌊'] },
    { ch: 'ه', name: 'هاء', f: ['هـ', 'ـهـ', 'ـه', 'ه'], words: ['هلال 🌙', 'هدية 🎁', 'هرم 🔺'] },
    { ch: 'و', name: 'واو', f: ['و', 'ـو', 'ـو', 'و'], words: ['ورد 🌹', 'ولد 👦', 'وزن ⚖️'] },
    { ch: 'ي', name: 'ياء', f: ['يـ', 'ـيـ', 'ـي', 'ي'], words: ['يد ✋', 'يمامة 🕊️', 'يوم ☀️'] },
  ];

  const READING_LESSONS = [
    { title: 'الدرس 1: دادا ودار', sentence: 'دادا — دار دادا — بابا — دار بابا', syl: ['دا', 'دا', 'دار', 'با', 'با', 'ما', 'ما'], note: 'التدريب على حروف المد (ا) مع الدال والباء والميم.' },
    { title: 'الدرس 2: باب دارنا', sentence: 'دارُنا جَميلَةٌ، بابُ دارِنا نَظيفٌ، ماما في الدّارِ.', syl: ['دا', 'رُ', 'نا', 'جَ', 'مي', 'لَ', 'ةٌ'], note: 'الربط بين المقاطع القصيرة والطويلة (الفتحة والضمة ومد الألف والياء).' },
    { title: 'الدرس 3: ريفُ مُنافٍ', sentence: 'ريفُ مُنافٍ جَميلٌ، في ريفِ مُنافٍ بَقَرٌ وَوَزٌّ.', syl: ['ري', 'فُ', 'مُ', 'نا', 'فٍ', 'بَ', 'قَ', 'رٌ'], note: 'تعلّم حرف الفاء وتنوين الضم وتنوين الكسر.' },
    { title: 'الدرس 4: نَبيلٌ بَقّالٌ', sentence: 'نَبيلٌ بَقّالٌ، لَدى نَبيلٍ لَبَنٌ وَرُمّانٌ.', syl: ['نَ', 'بي', 'لٌ', 'بَ', 'قّا', 'لٌ', 'لَ', 'بَ', 'نٌ'], note: 'التمييز بين الحرف المشدد (قّ) والتنوين.' },
    { title: 'الدرس 5: العِراقُ وَطَني', sentence: 'أَنا أُحِبُّ العِراقَ، العِراقُ بَلَدُ النَّخيلِ وَالعِلمِ.', syl: ['أَ', 'نا', 'أُ', 'حِ', 'بُّ', 'الْـ', 'عِ', 'را', 'قَ'], note: 'تدريب قراءة جملة متكاملة من منهج قراءتي.' },
  ];

  const TRACE_TARGETS = ['أ', 'ب', 'ت', 'ج', 'د', 'ر', 'س', 'ص', 'ع', 'ف', 'ق', 'ك', 'ل', 'م', 'ن', 'و', 'ي', 'دار', 'دادا', 'بابا', 'ماما', 'قلم', 'علم', 'العراق'];

  let selectedLetterIdx = 0;
  let traceInkColor = '#1f1c18';
  let traceText = 'أ';
  let quizTarget = null;
  let starsEarned = Number(localStorage.getItem('amer_literacy_stars') || 0);

  function speakAr(text, rate = 0.85) {
    if (!('speechSynthesis' in window)) {
      showToast('النطق الصوتي: ' + text, 1600);
      return;
    }
    try {
      speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(text);
      u.lang = 'ar-SA';
      u.rate = rate;
      speechSynthesis.speak(u);
    } catch {
      showToast('🔊 ' + text, 1600);
    }
  }

  function renderLetterDetail() {
    const l = LETTERS[selectedLetterIdx];
    const box = document.getElementById('letter-detail-card');
    if (!box) return;
    box.innerHTML = `
      <div class="flex justify-between items-center flex-wrap gap-2 mb-3">
        <div class="flex items-center gap-3">
          <div style="width:76px;height:76px;border-radius:18px;background:#fdf4dc;border:2px solid var(--gold-500);display:flex;align-items:center;justify-content:center;font-family:var(--font-display);font-size:48px;color:#1f1c18;">${l.ch}</div>
          <div>
            <h3 style="font-size:22px;">حرف ${l.name} (${l.ch})</h3>
            <span class="status-pill gold">الصف الأول الابتدائي — قراءتي</span>
          </div>
        </div>
        <div class="flex gap-2 flex-wrap">
          <button class="btn btn-gold btn-sm" onclick="PrimaryLiteracyViews.speak('${l.name}')">🔊 استمع لاسم الحرف</button>
          <button class="btn btn-emerald btn-sm" onclick="PrimaryLiteracyViews.goTrace('${l.ch}')">✏️ تدرّب على كتابته</button>
        </div>
      </div>

      <h4 style="font-size:14px;color:var(--gold-text);margin-bottom:8px;">أشكال الحرف في الكلمة:</h4>
      <div class="grid-kpi" style="grid-template-columns:repeat(4,1fr);margin-bottom:14px;">
        ${[['أول الكلمة', l.f[0]], ['وسط الكلمة', l.f[1]], ['آخر متصل', l.f[2]], ['منفصل', l.f[3]]].map(([lbl, glyph]) => `
          <div style="background:var(--bg-surface-2);border:1px solid var(--border);border-radius:12px;padding:10px;text-align:center;">
            <div style="font-family:var(--font-display);font-size:32px;">${glyph}</div>
            <div class="text-muted" style="font-size:11.5px;">${lbl}</div>
          </div>`).join('')}
      </div>

      <h4 style="font-size:14px;color:var(--gold-text);margin-bottom:8px;">الحركات القصيرة وحروف المد والتنوين (اضغط للنطق):</h4>
      <div class="flex flex-wrap gap-2 mb-3">
        ${[l.ch + 'َ', l.ch + 'ُ', l.ch + 'ِ', l.ch + 'ْ', l.ch + 'ا', l.ch + 'و', l.ch + 'ي', l.ch + 'ٌ', l.ch + 'ً', l.ch + 'ٍ'].map((syll) => `
          <button class="syllable-pill" onclick="PrimaryLiteracyViews.speak('${syll}', 0.8)">${syll}</button>`).join('')}
      </div>

      <h4 style="font-size:14px;color:var(--gold-text);margin-bottom:8px;">كلمات وأمثلة مصوّرة:</h4>
      <div class="flex flex-wrap gap-2">
        ${l.words.map((w) => `
          <button class="btn btn-outline btn-sm" style="font-size:15px;padding:8px 14px;" onclick="PrimaryLiteracyViews.speak('${w.replace(/[^\u0600-\u06FF\s]/g, '').trim()}', 0.82)">${w}</button>`).join('')}
      </div>`;
  }

  function setupTracingCanvas() {
    const canvas = document.getElementById('literacy-canvas');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    const W = canvas.width;
    const H = canvas.height;
    let drawing = false;
    let strokePixels = 0;

    function drawGuide() {
      ctx.fillStyle = '#fffdf8';
      ctx.fillRect(0, 0, W, H);
      // Warm ruled notebook lines
      [75, 150, 225, 285].forEach((y, i) => {
        ctx.beginPath();
        ctx.strokeStyle = i === 2 ? '#c9921a' : '#e4dac6';
        ctx.lineWidth = i === 2 ? 2 : 1;
        if (i !== 2) ctx.setLineDash([6, 6]); else ctx.setLineDash([]);
        ctx.moveTo(20, y);
        ctx.lineTo(W - 20, y);
        ctx.stroke();
      });
      ctx.setLineDash([]);
      // Large dotted guide character/word
      ctx.fillStyle = 'rgba(201, 146, 26, 0.24)';
      ctx.font = traceText.length > 2 ? 'bold 122px Amiri, Cairo, serif' : 'bold 175px Amiri, Cairo, serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(traceText, W / 2, H / 2 + 8);
      strokePixels = 0;
    }

    function getPos(e) {
      const rect = canvas.getBoundingClientRect();
      const clientX = e.touches ? e.touches[0].clientX : e.clientX;
      const clientY = e.touches ? e.touches[0].clientY : e.clientY;
      return {
        x: (clientX - rect.left) * (W / rect.width),
        y: (clientY - rect.top) * (H / rect.height),
      };
    }

    const start = (e) => {
      e.preventDefault();
      drawing = true;
      const p = getPos(e);
      ctx.beginPath();
      ctx.moveTo(p.x, p.y);
      ctx.strokeStyle = traceInkColor;
      ctx.lineWidth = 11;
      ctx.lineCap = 'round';
      ctx.lineJoin = 'round';
    };
    const move = (e) => {
      if (!drawing) return;
      e.preventDefault();
      const p = getPos(e);
      ctx.lineTo(p.x, p.y);
      ctx.stroke();
      strokePixels++;
    };
    const end = () => { drawing = false; };

    canvas.onmousedown = start;
    canvas.onmousemove = move;
    window.addEventListener('mouseup', end);
    canvas.ontouchstart = start;
    canvas.ontouchmove = move;
    canvas.ontouchend = end;

    window._resetLiteracyCanvas = drawGuide;
    window._checkLiteracyTrace = () => {
      if (strokePixels < 12) {
        showToast('ارسم فوق الحرف أولاً ثم اضغط «تقييم خطي»!');
        return;
      }
      starsEarned += 3;
      localStorage.setItem('amer_literacy_stars', String(starsEarned));
      const el = document.getElementById('literacy-stars-count');
      if (el) el.textContent = String(starsEarned);
      showToast('★★★ أحسنت يا بطل! خط جميل ومرتّب — حصلت على 3 نجوم!');
      speakAr('أحسنت يا بطل! خط جميل ومرتب', 0.95);
    };
    window._saveLiteracyPng = () => {
      const a = document.createElement('a');
      a.download = `خطي_${traceText}.png`;
      a.href = canvas.toDataURL('image/png');
      a.click();
      showToast('تم حفظ صورة ورقة خطك!');
    };
    drawGuide();
  }

  function renderQuiz() {
    const box = document.getElementById('lit-quiz-box');
    if (!box) return;
    quizTarget = LETTERS[Math.floor(Math.random() * LETTERS.length)];
    const choices = [quizTarget];
    while (choices.length < 4) {
      const cand = LETTERS[Math.floor(Math.random() * LETTERS.length)];
      if (!choices.some((c) => c.ch === cand.ch)) choices.push(cand);
    }
    choices.sort(() => Math.random() - 0.5);
    box.innerHTML = `
      <div class="text-center">
        <div class="status-pill gold mb-2">استمع للحرف ثم اضغط على الإجابة الصحيحة</div>
        <div class="mt-2 mb-3">
          <button class="btn btn-gold" style="font-size:17px;padding:12px 26px;" onclick="PrimaryLiteracyViews.speak('${quizTarget.name}', 0.85)">🔊 تشغيل صوت الحرف</button>
        </div>
        <p class="text-secondary mb-3">أين حرف <strong>«${quizTarget.name}»</strong>؟</p>
        <div class="grid-kpi" style="grid-template-columns:repeat(4,1fr);max-width:480px;margin:0 auto;">
          ${choices.map((c) => `
            <button class="letter-tile" style="padding:18px 8px;" onclick="PrimaryLiteracyViews.answerQuiz('${c.ch}')">
              <div class="big-ch" style="font-size:40px;">${c.ch}</div>
            </button>`).join('')}
        </div>
        <div id="lit-quiz-feedback" class="mt-3"></div>
      </div>`;
  }

  function answerQuiz(ch) {
    const fb = document.getElementById('lit-quiz-feedback');
    if (!quizTarget || !fb) return;
    if (ch === quizTarget.ch) {
      starsEarned += 2;
      localStorage.setItem('amer_literacy_stars', String(starsEarned));
      const el = document.getElementById('literacy-stars-count');
      if (el) el.textContent = String(starsEarned);
      fb.innerHTML = `<div class="status-pill green" style="padding:10px 18px;font-size:15px;">🎉 إجابة صحيحة! أحسنت! هذا حرف ${quizTarget.name} (${quizTarget.ch}) +2 نجوم</div>
        <div class="mt-2"><button class="btn btn-emerald btn-sm" onclick="PrimaryLiteracyViews.nextQuiz()">سؤال جديد ←</button></div>`;
      speakAr('أحسنت! إجابة صحيحة', 0.95);
    } else {
      fb.innerHTML = `<div class="status-pill red" style="padding:8px 16px;">حاول مرة أخرى! ابحث عن حرف ${quizTarget.name}</div>`;
      speakAr('حاول مرة أخرى', 0.9);
    }
  }

  return {
    speak: speakAr,
    selectLetter(idx) {
      selectedLetterIdx = idx;
      document.querySelectorAll('.lit-ltr-btn').forEach((b, i) => b.classList.toggle('active', i === idx));
      renderLetterDetail();
      speakAr(LETTERS[idx].name, 0.85);
    },
    switchTab(tab) {
      ['letters', 'reading', 'writing', 'quiz'].forEach((t) => {
        document.getElementById('lit-tab-' + t)?.classList.toggle('active', t === tab);
        document.getElementById('lit-pane-' + t)?.classList.toggle('hidden', t !== tab);
      });
      if (tab === 'writing') setupTracingCanvas();
      if (tab === 'quiz') renderQuiz();
    },
    goTrace(txt) {
      traceText = txt;
      this.switchTab('writing');
      const sel = document.getElementById('trace-target-select');
      if (sel) sel.value = txt;
      if (window._resetLiteracyCanvas) window._resetLiteracyCanvas();
    },
    setTraceTarget(txt) {
      traceText = txt;
      if (window._resetLiteracyCanvas) window._resetLiteracyCanvas();
    },
    setInk(col) {
      traceInkColor = col;
    },
    answerQuiz,
    nextQuiz: renderQuiz,
    async renderLiteracyHub(container) {
      container.innerHTML = `
        <div class="hero-banner mb-3">
          <div>
            <span class="status-pill gold mb-2">المرحلة الابتدائية • الصفوف الأولى (قراءتي التفاعلية)</span>
            <h1 style="font-size:24px;margin:4px 0;">تعليم الأحرف العربية والقراءة والكتابة</h1>
            <p class="text-secondary" style="font-size:13.8px;">تعلم جميع الحروف الـ28 مع النطق الصوتي، التهجّي بمقاطع «قراءتي» العراقية، وسبورة الكتابة والخط على الأسطر!</p>
          </div>
          <div style="text-align:center;background:#fffdf8;border:1.5px solid var(--gold-500);border-radius:16px;padding:12px 20px;">
            <div style="font-size:12px;color:var(--text-muted);font-weight:800;">نجومي المكتسبة</div>
            <div id="literacy-stars-count" style="font-size:28px;font-weight:900;color:var(--gold-text);">${starsEarned}</div>
            <div style="font-size:14px;">⭐ ⭐ ⭐</div>
          </div>
        </div>

        <div class="tabs">
          <button id="lit-tab-letters" class="tab-btn active" onclick="PrimaryLiteracyViews.switchTab('letters')">أ ب ت — تعلّم الأحرف (28)</button>
          <button id="lit-tab-reading" class="tab-btn" onclick="PrimaryLiteracyViews.switchTab('reading')">📖 القراءة والتهجّي (قراءتي)</button>
          <button id="lit-tab-writing" class="tab-btn" onclick="PrimaryLiteracyViews.switchTab('writing')">✏️ سبورة الكتابة والخط</button>
          <button id="lit-tab-quiz" class="tab-btn" onclick="PrimaryLiteracyViews.switchTab('quiz')">⭐ اختبار الحروف</button>
        </div>

        <div id="lit-pane-letters">
          <div id="letter-detail-card" class="card mb-3"></div>
          <div class="letters-grid">
            ${LETTERS.map((l, i) => `
              <button class="letter-tile lit-ltr-btn ${i === selectedLetterIdx ? 'active' : ''}" onclick="PrimaryLiteracyViews.selectLetter(${i})">
                <div class="big-ch">${l.ch}</div>
                <div class="ch-name">${l.name}</div>
              </button>`).join('')}
          </div>
        </div>

        <div id="lit-pane-reading" class="hidden">
          <div class="grid-2">
            ${READING_LESSONS.map((r) => `
              <div class="card">
                <div class="flex justify-between items-center mb-2 flex-wrap gap-1">
                  <h3 class="card-title">${r.title}</h3>
                  <button class="btn btn-gold btn-sm" onclick="PrimaryLiteracyViews.speak('${r.sentence}', 0.8)">🔊 استمع للدرس</button>
                </div>
                <p style="font-family:var(--font-display);font-size:23px;color:var(--text-primary);background:var(--bg-surface-2);padding:12px;border-radius:12px;line-height:1.8;">${r.sentence}</p>
                <div class="mt-2">${r.syl.map((s) => `<button class="syllable-pill" style="font-size:20px;padding:4px 10px;" onclick="PrimaryLiteracyViews.speak('${s}', 0.78)">${s}</button>`).join('')}</div>
                <p class="text-muted mt-2" style="font-size:12.5px;">${r.note}</p>
              </div>`).join('')}
          </div>
        </div>

        <div id="lit-pane-writing" class="hidden">
          <div class="card text-center">
            <div class="flex justify-center items-center gap-2 flex-wrap mb-3">
              <label style="font-weight:800;">اختر الحرف أو الكلمة:</label>
              <select id="trace-target-select" class="form-select" style="width:auto;" onchange="PrimaryLiteracyViews.setTraceTarget(this.value)">
                ${TRACE_TARGETS.map((t) => `<option value="${t}" ${t === traceText ? 'selected' : ''}>${t}</option>`).join('')}
              </select>
              <button class="btn btn-ghost btn-sm" onclick="PrimaryLiteracyViews.setInk('#1f1c18')">حبر أسود</button>
              <button class="btn btn-outline btn-sm" onclick="PrimaryLiteracyViews.setInk('#c9921a')">حبر ذهبي</button>
              <button class="btn btn-emerald btn-sm" onclick="PrimaryLiteracyViews.setInk('#15803d')">حبر أخضر</button>
            </div>
            <div class="tracing-board-wrap">
              <canvas id="literacy-canvas" width="680" height="320"></canvas>
            </div>
            <div class="flex justify-center gap-2 mt-3 flex-wrap">
              <button class="btn btn-gold" onclick="window._checkLiteracyTrace()">تقييم خطي وكسب النجوم ⭐</button>
              <button class="btn btn-ghost" onclick="window._resetLiteracyCanvas()">مسح السبورة</button>
              <button class="btn btn-outline" onclick="window._saveLiteracyPng()">حفظ صورة خطي PNG</button>
            </div>
          </div>
        </div>

        <div id="lit-pane-quiz" class="hidden">
          <div class="card" id="lit-quiz-box"></div>
        </div>`;
      renderLetterDetail();
    },
  };
})();
