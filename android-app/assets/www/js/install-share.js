/* Installable App (PWA + Direct Android APK) & Student Sharing Hub (Link, WhatsApp, Telegram, QR Poster) */
window.InstallShare = (function () {
  let deferredPrompt = null;

  window.addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault();
    deferredPrompt = e;
    document.querySelectorAll('.pwa-install-btn').forEach((b) => b.classList.remove('hidden'));
  });

  function getShareUrl() {
    if (location.protocol === 'file:' || location.hostname === 'localhost' || location.hostname === '127.0.0.1') {
      return window.AMER_PUBLIC_URL || 'https://amralskyny779-collab.github.io/amer-smart-edu-platform/';
    }
    return location.origin + location.pathname;
  }

  function getApkUrl() {
    if (location.protocol === 'file:') return window.AMER_RELEASE_APK_URL;
    return new URL('./downloads/amer-smart-edu-platform.apk', getShareUrl()).href;
  }

  async function installPwaNow() {
    if (deferredPrompt) {
      deferredPrompt.prompt();
      const { outcome } = await deferredPrompt.userChoice;
      deferredPrompt = null;
      showToast(outcome === 'accepted' ? 'تم تثبيت تطبيق منصة الأستاذ عامر السكيني بنجاح!' : 'يمكنك التثبيت في أي وقت من زر «تثبيت التطبيق».');
      return;
    }
    openInstallAppModal();
  }

  function openInstallAppModal() {
    const apkHref = location.protocol === 'file:' ? window.AMER_RELEASE_APK_URL : './downloads/amer-smart-edu-platform.apk';
    openModal(
      'تثبيت تطبيق منصة الأستاذ عامر السكيني',
      `
      <div class="grid-2">
        <div class="card" style="background:var(--bg-surface-2);">
          <div class="status-pill gold mb-2">تثبيت فوري — جميع الأجهزة</div>
          <h3 class="card-title mb-2">تثبيت التطبيق (PWA)</h3>
          <p class="text-secondary" style="font-size:13px;">يعمل مثل تطبيق أصلي على Android والحاسوب والتابلت بدون استهلاك مساحة، مع دعم العمل دون إنترنت.</p>
          <button id="btn-trigger-pwa-install" class="btn btn-gold w-full mt-3" onclick="InstallShare.triggerPromptOrGuide()">📲 تثبيت التطبيق الآن</button>
        </div>
        <div class="card" style="background:var(--bg-surface-2);">
          <div class="status-pill green mb-2">ملف APK مباشر — Android</div>
          <h3 class="card-title mb-2">تنزيل تطبيق الأندرويد (APK)</h3>
          <p class="text-secondary" style="font-size:13px;">ملف تثبيت مباشر بحجم خفيف يسهل إرساله للطلاب عبر واتساب وتيليجرام ويعمل حتى عند انقطاع الإنترنت.</p>
          <a id="btn-download-apk" href="${escapeHtml(apkHref)}" download="منصة_الأستاذ_عامر_السكيني.apk" class="btn btn-emerald w-full mt-3">📦 تنزيل ملف APK الآن</a>
        </div>
      </div>
      <div class="card mt-3" style="background:#fdf4dc;border:1px solid #dfc484;color:#1f1c18;">
        <h4 style="color:#8c6007;margin-bottom:6px;">طريقة التثبيت على آيفون وآيباد (Safari):</h4>
        <div style="font-size:13.2px;line-height:1.9;">
          1. افتح رابط المنصة في متصفح <strong>Safari</strong>.<br>
          2. اضغط على زر <strong>المشاركة (Share)</strong> أسفل الشاشة.<br>
          3. اختر <strong>«إضافة إلى الشاشة الرئيسية» (Add to Home Screen)</strong> ثم اضغط <strong>إضافة</strong>.
        </div>
      </div>`,
      '780px'
    );
  }

  async function triggerPromptOrGuide() {
    if (deferredPrompt) {
      await installPwaNow();
      closeModal();
    } else {
      showToast('من قائمة المتصفح (⋮) اختر «تثبيت التطبيق» أو «إضافة إلى الشاشة الرئيسية»، أو نزّل ملف APK المباشر.');
    }
  }

  function openShareWithStudentsModal() {
    const shareUrl = getShareUrl();
    const apkUrl = window.AMER_RELEASE_APK_URL || getApkUrl();
    const msg = `مرحباً بكم طلابنا الأعزاء! يمكنكم الآن فتح وتثبيت «منصة الأستاذ عامر السكيني التعليمية الذكية» (تعليم الأحرف والقراءة والكتابة + مناهج الأول الابتدائي إلى السادس الإعدادي + المساعد الذكي + تنزيل الدرجات) عبر الرابط:\n${shareUrl}\n\nولتثبيت تطبيق الأندرويد (APK) مباشرة:\n${apkUrl}`;
    const waUrl = `https://wa.me/?text=${encodeURIComponent(msg)}`;
    const tgUrl = `https://t.me/share/url?url=${encodeURIComponent(shareUrl)}&text=${encodeURIComponent('منصة الأستاذ عامر السكيني التعليمية الذكية — العلم يصنع المستقبل')}`;

    openModal(
      'مشاركة المنصة مع الطلاب وأولياء الأمور',
      `
      <div class="grid-2" style="align-items:center;">
        <div>
          <div class="form-group">
            <label class="form-label">رابط المنصة المباشر للطلاب (يعمل على كل هاتف وحاسوب)</label>
            <div class="flex gap-1">
              <input id="share-platform-url" class="form-input ltr" readonly value="${escapeHtml(shareUrl)}" />
              <button id="btn-copy-share-url" class="btn btn-gold btn-sm" onclick="InstallShare.copyText('share-platform-url', 'تم نسخ رابط المنصة للطلاب!')">نسخ</button>
            </div>
          </div>
          <div class="form-group">
            <label class="form-label">رابط تنزيل تطبيق الأندرويد المباشر (APK)</label>
            <div class="flex gap-1">
              <input id="share-apk-url" class="form-input ltr" readonly value="${escapeHtml(apkUrl)}" />
              <button class="btn btn-outline btn-sm" onclick="InstallShare.copyText('share-apk-url', 'تم نسخ رابط ملف APK!')">نسخ</button>
            </div>
          </div>
          <div class="flex flex-col gap-2 mt-3">
            <a href="${escapeHtml(waUrl)}" target="_blank" rel="noopener" class="btn btn-emerald w-full">مشاركة مباشرة عبر واتساب (WhatsApp)</a>
            <a href="${escapeHtml(tgUrl)}" target="_blank" rel="noopener" class="btn btn-gold w-full">مشاركة مباشرة عبر تيليجرام (Telegram)</a>
            <button class="btn btn-navy w-full" onclick="InstallShare.nativeShare()">مشاركة عبر تطبيقات الهاتف</button>
          </div>
        </div>
        <div class="share-qr-poster">
          <img src="./assets/icon-192.png" style="width:52px;height:52px;border-radius:12px;margin:0 auto 6px;border:1.5px solid #c9921a;" alt="logo" />
          <div style="font-weight:900;color:#8c6007;font-size:14.5px;">منصة الأستاذ عامر السكيني التعليمية</div>
          <div style="font-size:12px;color:#15803d;font-weight:800;">امسح الباركود بكاميرا الهاتف للدخول والتثبيت</div>
          <div id="share-modal-qr-box" class="share-qr-box"></div>
          <button class="btn btn-outline btn-sm no-print" onclick="window.print()">طباعة بوستر الباركود للصف</button>
        </div>
      </div>`,
      '820px'
    );

    const box = document.getElementById('share-modal-qr-box');
    if (box && typeof window.qrcode === 'function') {
      const qr = window.qrcode(0, 'M');
      qr.addData(shareUrl);
      qr.make();
      box.innerHTML = qr.createImgTag(5, 6);
      const qImg = box.querySelector('img');
      if (qImg) { qImg.style.width = '180px'; qImg.style.height = '180px'; qImg.style.display = 'block'; qImg.alt = 'باركود الدخول للمنصة'; }
    }
  }

  function copyText(inputId, msg) {
    const el = document.getElementById(inputId);
    if (!el) return;
    navigator.clipboard?.writeText(el.value).catch(() => {
      el.select();
      document.execCommand('copy');
    });
    showToast(msg || 'تم النسخ!');
  }

  async function nativeShare() {
    const url = getShareUrl();
    if (navigator.share) {
      try {
        await navigator.share({
          title: 'منصة الأستاذ عامر السكيني التعليمية الذكية',
          text: 'العلم يصنع المستقبل — افتح وثبّت المنصة التعليمية الذكية الآن:',
          url,
        });
      } catch {}
    } else {
      copyText('share-platform-url', 'تم نسخ الرابط لمشاركته مع الطلاب!');
    }
  }

  return { installPwaNow, triggerPromptOrGuide, openInstallAppModal, openShareWithStudentsModal, copyText, nativeShare };
})();
