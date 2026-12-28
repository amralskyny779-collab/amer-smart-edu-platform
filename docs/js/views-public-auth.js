/* Authentication Gate: Light Warm Ivory & Gold Design, Install & Share Actions, Quick Demo Accounts for Primary/Intermediate/Preparatory */
window.renderAuthScreen = function () {
  const root = document.getElementById('app-root');
  const gradesOptions = (window.AppState.curriculum.grades || [])
    .map((g) => `<option value="${g.id}" ${g.name === 'الأول الابتدائي' ? 'selected' : ''}>${escapeHtml(g.name)}</option>`)
    .join('');

  root.innerHTML = `
  <div class="auth-screen">
    <div class="auth-shell">
      <div class="auth-brand-side">
        <img src="./assets/platform-crest.png" alt="شعار منصة الأستاذ عامر السكيني" />
        <div>
          <h1 class="font-display" style="font-size:26px;color:var(--gold-text);margin-bottom:4px;">منصة الأستاذ عامر السكيني التعليمية الذكية</h1>
          <p style="font-size:15px;color:var(--emerald-500);font-weight:800;">العلم يصنع المستقبل</p>
        </div>
        <p style="font-size:13.2px;color:var(--text-secondary);line-height:1.8;max-width:340px;">
          بيئة تعليمية عراقية شاملة تبدأ من <strong>تعليم الأحرف والقراءة والكتابة للمرحلة الابتدائية</strong>، وتشمل جميع المناهج حتى <strong>الثالث المتوسط والإعدادية</strong> مع المساعد الذكي وتنزيل الدرجات والمشاهدة دون إنترنت.
        </p>
        <div class="flex gap-2 flex-wrap justify-center">
          <span class="status-pill gold">الأول الابتدائي ← الإعدادية</span>
          <span class="status-pill green">تعليم الحروف والقراءة</span>
          <span class="status-pill gold">تطبيق قابل للتثبيت</span>
        </div>
        <div class="flex gap-2 flex-wrap justify-center mt-2">
          <button id="auth-btn-install" type="button" class="btn btn-emerald btn-sm" onclick="InstallShare.openInstallAppModal()">📲 تثبيت التطبيق (PWA / APK)</button>
          <button id="auth-btn-share" type="button" class="btn btn-outline btn-sm" onclick="InstallShare.openShareWithStudentsModal()">🔗 مشاركة مع الطلاب</button>
        </div>
      </div>

      <div class="auth-form-side">
        <div class="flex justify-between items-center mb-3">
          <h2 style="font-size:20px;">تسجيل الدخول</h2>
          <button id="auth-theme-toggle" class="btn btn-ghost btn-sm" onclick="toggleTheme()">تبديل المظهر</button>
        </div>

        <div class="tabs" style="margin-bottom:14px;">
          <button id="tab-login-pw" class="tab-btn active" onclick="switchAuthTab('pw')">كلمة المرور</button>
          <button id="tab-login-qr" class="tab-btn" onclick="switchAuthTab('qr')">الباركود QR الآمن</button>
          <button id="tab-login-reg" class="tab-btn" onclick="switchAuthTab('reg')">حساب طالب جديد</button>
        </div>

        <form id="form-login-pw" onsubmit="handlePasswordLogin(event)">
          <div class="form-group">
            <label class="form-label">اسم المستخدم أو رمز الطالب أو البريد</label>
            <input id="login-username" class="form-input" placeholder="مثال: student_p1 أو student_m3 أو amer" required />
          </div>
          <div class="form-group">
            <label class="form-label">كلمة المرور</label>
            <input id="login-password" type="password" class="form-input" placeholder="••••••••" required />
          </div>
          <button id="btn-submit-login" type="submit" class="btn btn-gold w-full" style="padding:12px;">دخول إلى المنصة</button>
        </form>

        <div id="form-login-qr" class="hidden">
          <div class="status-pill gold mb-2" style="width:100%;justify-content:center;padding:8px;">
            الباركود وسيلة وصول آمنة فقط — يتطلب رمز التحقق (PIN) أو كلمة المرور
          </div>
          <div class="form-group">
            <label class="form-label">رفع صورة بطاقة الطالب (QR) أو لصق الرمز</label>
            <input id="qr-image-input" type="file" accept="image/*" class="form-input" onchange="handleQrImageUpload(event)" />
          </div>
          <div class="form-group">
            <label class="form-label">قيمة الباركود (تُملأ تلقائياً عند المسح)</label>
            <input id="qr-payload-input" class="form-input ltr" placeholder="AMERQR|v1|AMR-..." />
          </div>
          <div id="qr-scan-preview" class="hidden mb-2"></div>
          <div class="form-group">
            <label class="form-label">رمز التحقق (PIN) أو كلمة المرور (إلزامي)</label>
            <input id="qr-secret-input" type="password" class="form-input" placeholder="مثال: 123456" />
          </div>
          <button id="btn-submit-qr-login" class="btn btn-gold w-full" onclick="handleQrLogin()">التحقق والدخول الآمن</button>
        </div>

        <form id="form-login-reg" class="hidden" onsubmit="handleStudentRegister(event)">
          <div class="grid-2" style="grid-template-columns:1fr 1fr;gap:10px;">
            <div class="form-group">
              <label class="form-label">الاسم الكامل</label>
              <input id="reg-fullname" class="form-input" required placeholder="محمد علي حسن" />
            </div>
            <div class="form-group">
              <label class="form-label">اسم المستخدم</label>
              <input id="reg-username" class="form-input ltr" required placeholder="mohammed27" />
            </div>
          </div>
          <div class="grid-2" style="grid-template-columns:1fr 1fr;gap:10px;">
            <div class="form-group">
              <label class="form-label">كلمة المرور</label>
              <input id="reg-password" type="password" class="form-input" required placeholder="••••••••" />
            </div>
            <div class="form-group">
              <label class="form-label">رمز PIN للباركود (6 أرقام)</label>
              <input id="reg-pin" class="form-input ltr" value="123456" maxlength="10" required />
            </div>
          </div>
          <div class="form-group">
            <label class="form-label">الصف الدراسي</label>
            <select id="reg-grade" class="form-select">${gradesOptions}</select>
          </div>
          <button id="btn-submit-register" type="submit" class="btn btn-gold w-full">إنشاء حساب وإصدار باركود QR</button>
        </form>

        <div class="demo-cred-box">
          <div style="font-weight:800;margin-bottom:6px;color:var(--gold-text);">دخول سريع للاختبار (جميع المراحل والصلاحيات):</div>
          <div class="flex flex-wrap gap-1">
            <button id="demo-p1" type="button" class="btn btn-emerald btn-sm" onclick="quickFillLogin('student_p1','Student@2027')">أول ابتدائي (قراءتي)</button>
            <button id="demo-m3" type="button" class="btn btn-ghost btn-sm" onclick="quickFillLogin('student_m3','Student@2027')">ثالث متوسط</button>
            <button id="demo-student" type="button" class="btn btn-ghost btn-sm" onclick="quickFillLogin('student1','Student@2027')">رابع علمي</button>
            <button id="demo-teacher" type="button" class="btn btn-ghost btn-sm" onclick="quickFillLogin('teacher_ar','Teacher@2027')">مدرس</button>
            <button id="demo-parent" type="button" class="btn btn-ghost btn-sm" onclick="quickFillLogin('parent1','Parent@2027')">ولي أمر</button>
            <button id="demo-director" type="button" class="btn btn-outline btn-sm" onclick="quickFillLogin('amer','Amer@2027')">المدير العام (أ. عامر)</button>
          </div>
        </div>
      </div>
    </div>
  </div>`;
};

function switchAuthTab(tab) {
  ['pw', 'qr', 'reg'].forEach((t) => {
    document.getElementById('tab-login-' + t)?.classList.toggle('active', t === tab);
    document.getElementById('form-login-' + t)?.classList.toggle('hidden', t !== tab);
  });
}

async function quickFillLogin(username, password) {
  switchAuthTab('pw');
  document.getElementById('login-username').value = username;
  document.getElementById('login-password').value = password;
  await handlePasswordLogin(new Event('submit'));
}

async function handlePasswordLogin(e) {
  if (e && e.preventDefault) e.preventDefault();
  const username = document.getElementById('login-username').value.trim();
  const password = document.getElementById('login-password').value;
  try {
    const res = await apiFetch('/api/auth/login', {
      method: 'POST',
      body: {
        username,
        password,
        device_fingerprint: getDeviceFingerprint(),
        device_name: navigator.platform || 'متصفح المنصة',
      },
    });
    window.AppState.token = res.access_token;
    localStorage.setItem('amer_token', res.access_token);
    window.AppState.user = res.user;
    window.AppState.view = 'dashboard';
    showToast(`أهلاً بك يا ${res.user.full_name}`);
    window.renderApp();
  } catch (err) {
    showToast(err.message);
  }
}

async function handleQrImageUpload(e) {
  const file = e.target.files?.[0];
  if (!file) return;
  const fd = new FormData();
  fd.append('file', file);
  try {
    const res = await apiFetch('/api/qr/scan-image', { method: 'POST', body: fd });
    document.getElementById('qr-payload-input').value = res.qr_payload;
    const prev = document.getElementById('qr-scan-preview');
    prev.classList.remove('hidden');
    prev.innerHTML = `<div class="status-pill green" style="width:100%;justify-content:center;">تم التعرف على: ${escapeHtml(res.masked_name)} (${escapeHtml(res.student_code)}) — أدخل رمز التحقق</div>`;
    showToast(res.message);
  } catch (err) {
    showToast(err.message);
  }
}

async function handleQrLogin() {
  const qr_payload = document.getElementById('qr-payload-input').value.trim();
  const secret = document.getElementById('qr-secret-input').value.trim();
  if (!qr_payload || !secret) {
    showToast('يرجى مسح الباركود وإدخال رمز التحقق (PIN) أو كلمة المرور');
    return;
  }
  try {
    const res = await apiFetch('/api/qr/login', {
      method: 'POST',
      body: { qr_payload, secret, device_fingerprint: getDeviceFingerprint(), device_name: 'هاتف QR' },
    });
    window.AppState.token = res.access_token;
    localStorage.setItem('amer_token', res.access_token);
    window.AppState.user = res.user;
    window.AppState.view = 'dashboard';
    showToast(`تم تسجيل الدخول الآمن بالباركود — أهلاً ${res.user.full_name}`);
    window.renderApp();
  } catch (err) {
    showToast(err.message);
  }
}

async function handleStudentRegister(e) {
  e.preventDefault();
  try {
    const res = await apiFetch('/api/auth/register-student', {
      method: 'POST',
      body: {
        full_name: document.getElementById('reg-fullname').value.trim(),
        username: document.getElementById('reg-username').value.trim(),
        password: document.getElementById('reg-password').value,
        pin: document.getElementById('reg-pin').value.trim(),
        grade_id: Number(document.getElementById('reg-grade').value),
      },
    });
    showToast(`تم إنشاء الحساب! رمزك: ${res.user.student_code} — يمكنك الدخول الآن`);
    switchAuthTab('pw');
    document.getElementById('login-username').value = res.user.username;
  } catch (err) {
    showToast(err.message);
  }
}
