/* ==========================================================================
   إعدادات التطبيق:
   1. تصفير ومحو جميع بيانات البرنامج (localStorage + Service Worker Caches)
   2. تبديل صورة / شعار التطبيق (حفظ محلي DataURL وتطبيق فوري)
   3. ربط نموذج ذكاء الاصطناعي (Gemini / OpenAI / OpenRouter / Custom API)
   ========================================================================== */
(function () {
  const AI_KEY_STORAGE = 'amer_ai_model_config_v1';
  const ICON_STORAGE = 'amer_custom_app_icon_v1';

  window.getCustomAppIcon = function () {
    return localStorage.getItem(ICON_STORAGE) || '';
  };

  window.applyCustomAppIcon = function () {
    const custom = window.getCustomAppIcon();
    if (!custom) return;
    document.querySelectorAll('img[src*="icon-192.png"], img[src*="platform-crest.png"], img.hero-crest, .sidebar-brand img').forEach((img) => {
      img.src = custom;
    });
    const fav = document.querySelector('link[rel="icon"]');
    if (fav) fav.href = custom;
  };

  window.getAiModelConfig = function () {
    try {
      return JSON.parse(localStorage.getItem(AI_KEY_STORAGE) || '{}') || {};
    } catch {
      return {};
    }
  };

  window.SettingsViews = {
    async renderSettings(container) {
      const cfg = window.getAiModelConfig();
      const customIcon = window.getCustomAppIcon();

      container.innerHTML = `
        <div style="max-width:600px;margin:0 auto;display:flex;flex-direction:column;gap:14px;">
          <div style="display:flex;align-items:center;justify-content:space-between;padding:4px 2px;">
            <button class="icon-btn" style="border-radius:12px;" onclick="navigateTo('dashboard')" aria-label="رجوع">→</button>
            <div style="font-size:20px;font-weight:900;color:var(--text-primary);">الإعدادات والذكاء الاصطناعي</div>
            <div style="width:36px;"></div>
          </div>

          <!-- 1. AI Model Connection -->
          <div class="card" style="padding:18px;border-radius:18px;margin:0;">
            <div style="font-size:16px;font-weight:900;margin-bottom:6px;display:flex;align-items:center;gap:8px;">
              <span>✦</span><span>ربط نموذج ذكاء الاصطناعي (للإجابة عن كل الأسئلة)</span>
            </div>
            <div style="font-size:12.5px;color:var(--text-muted);margin-bottom:12px;">
              اربط مفتاح API الخاص بك (Gemini أو OpenAI أو OpenRouter أو أي رابط متوافق). يُحفظ المفتاح محلياً على جهازك فقط.
            </div>

            <div style="display:flex;flex-direction:column;gap:10px;">
              <div>
                <label style="font-size:12.5px;font-weight:800;display:block;margin-bottom:4px;">المزوّد (Provider)</label>
                <select id="ai-cfg-provider" class="select w-full">
                  <option value="gemini" ${cfg.provider === 'gemini' || !cfg.provider ? 'selected' : ''}>Google Gemini (مجاني متاح)</option>
                  <option value="openai" ${cfg.provider === 'openai' ? 'selected' : ''}>OpenAI (ChatGPT / GPT-4o-mini)</option>
                  <option value="openrouter" ${cfg.provider === 'openrouter' ? 'selected' : ''}>OpenRouter (نماذج متعددة)</option>
                  <option value="custom" ${cfg.provider === 'custom' ? 'selected' : ''}>رابط API مخصّص (متوافق مع OpenAI)</option>
                </select>
              </div>
              <div>
                <label style="font-size:12.5px;font-weight:800;display:block;margin-bottom:4px;">اسم النموذج (اختياري)</label>
                <input id="ai-cfg-model" class="input w-full ltr" value="${escapeHtml(cfg.model || '')}" placeholder="مثال: gemini-2.0-flash أو gpt-4o-mini" />
              </div>
              <div>
                <label style="font-size:12.5px;font-weight:800;display:block;margin-bottom:4px;">رابط API (اختياري للمخصّص فقط)</label>
                <input id="ai-cfg-url" class="input w-full ltr" value="${escapeHtml(cfg.baseUrl || '')}" placeholder="https://api.openai.com/v1/chat/completions" />
              </div>
              <div>
                <label style="font-size:12.5px;font-weight:800;display:block;margin-bottom:4px;">مفتاح API (API Key)</label>
                <input id="ai-cfg-key" type="password" class="input w-full ltr" value="${escapeHtml(cfg.apiKey || '')}" placeholder="ألصق مفتاح API هنا..." />
              </div>
              <div class="flex flex-wrap gap-2 mt-1">
                <button class="btn btn-emerald" onclick="SettingsViews.saveAiConfig()">💾 حفظ وربط النموذج</button>
                <button class="btn btn-outline" onclick="SettingsViews.clearAiConfig()">إزالة المفتاح</button>
              </div>
              ${cfg.apiKey ? `<div style="font-size:12px;color:var(--emerald-500);font-weight:800;">✓ يوجد نموذج ذكاء اصطناعي مرتبط حالياً (${escapeHtml(cfg.provider || 'gemini')})</div>` : `<div style="font-size:12px;color:var(--text-muted);">حالياً يعمل المساعد بالبحث المحلي + بنك الوزاريات + ويكيبيديا العربية + حلّال الرياضيات.</div>`}
            </div>
          </div>

          <!-- 2. Change App Icon / Logo -->
          <div class="card" style="padding:18px;border-radius:18px;margin:0;">
            <div style="font-size:16px;font-weight:900;margin-bottom:6px;display:flex;align-items:center;gap:8px;">
              <span>🖼</span><span>تبديل صورة وشعار التطبيق</span>
            </div>
            <div style="font-size:12.5px;color:var(--text-muted);margin-bottom:12px;">
              اختر صورة من جهازك لتصبح شعار التطبيق داخل المنصة والقائمة الجانبية وأيقونة التبويب.
            </div>
            <div style="display:flex;align-items:center;gap:14px;flex-wrap:wrap;">
              <img id="settings-icon-preview" src="${escapeHtml(customIcon || './assets/icon-192.png')}" alt="شعار التطبيق" style="width:68px;height:68px;border-radius:16px;object-fit:cover;border:2px solid var(--border);" />
              <div class="flex flex-wrap gap-2">
                <label class="btn btn-gold btn-sm" style="cursor:pointer;">
                  📤 اختيار صورة جديدة
                  <input type="file" accept="image/*" style="display:none;" onchange="SettingsViews.handleIconUpload(this)" />
                </label>
                ${customIcon ? `<button class="btn btn-outline btn-sm" onclick="SettingsViews.resetIcon()">استعادة الشعار الأصلي</button>` : ''}
              </div>
            </div>
          </div>

          <!-- 3. Full Data Reset & Wipe -->
          <div class="card" style="padding:18px;border-radius:18px;margin:0;border:1.5px solid rgba(225,29,72,0.35);">
            <div style="font-size:16px;font-weight:900;color:#be123c;margin-bottom:6px;display:flex;align-items:center;gap:8px;">
              <span>🗑</span><span>تصفير البيانات ومحو كل بيانات البرنامج</span>
            </div>
            <div style="font-size:12.5px;color:var(--text-muted);margin-bottom:12px;">
              سيؤدي هذا الإجراء إلى حذف جميع البيانات المحفوظة محلياً (الحساب المحلي، المحادثات، التقدم، الدرجات، الكاش، والإعدادات) وإعادة تشغيل البرنامج كأنه جديد.
            </div>
            <button class="btn btn-danger" onclick="SettingsViews.wipeAllAppData()">
              ↺ تصفير ومحو جميع بيانات البرنامج
            </button>
          </div>
        </div>`;
    },

    saveAiConfig() {
      const cfg = {
        provider: document.getElementById('ai-cfg-provider')?.value || 'gemini',
        model: (document.getElementById('ai-cfg-model')?.value || '').trim(),
        baseUrl: (document.getElementById('ai-cfg-url')?.value || '').trim(),
        apiKey: (document.getElementById('ai-cfg-key')?.value || '').trim()
      };
      if (!cfg.apiKey) {
        if (typeof showToast === 'function') showToast('يرجى إدخال مفتاح API أولاً');
        return;
      }
      localStorage.setItem(AI_KEY_STORAGE, JSON.stringify(cfg));
      if (typeof showToast === 'function') showToast('تم حفظ وربط نموذج الذكاء الاصطناعي بنجاح');
      const container = document.getElementById('page-content');
      if (container) this.renderSettings(container);
    },

    clearAiConfig() {
      localStorage.removeItem(AI_KEY_STORAGE);
      if (typeof showToast === 'function') showToast('تمت إزالة مفتاح الذكاء الاصطناعي');
      const container = document.getElementById('page-content');
      if (container) this.renderSettings(container);
    },

    handleIconUpload(input) {
      const file = input && input.files && input.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = () => {
        try {
          localStorage.setItem(ICON_STORAGE, String(reader.result));
          window.applyCustomAppIcon();
          const prev = document.getElementById('settings-icon-preview');
          if (prev) prev.src = String(reader.result);
          if (typeof showToast === 'function') showToast('تم تحديث صورة التطبيق بنجاح');
        } catch {
          if (typeof showToast === 'function') showToast('حجم الصورة كبير جداً، يرجى اختيار صورة أصغر');
        }
      };
      reader.readAsDataURL(file);
    },

    resetIcon() {
      localStorage.removeItem(ICON_STORAGE);
      if (typeof showToast === 'function') showToast('تمت استعادة الشعار الأصلي');
      location.reload();
    },

    async wipeAllAppData() {
      const ok = confirm('تحذير: هل أنت متأكد من تصفير ومحو جميع بيانات البرنامج والكاش المحفوظ على هذا الجهاز؟');
      if (!ok) return;
      try { localStorage.clear(); } catch {}
      try { sessionStorage.clear(); } catch {}
      if ('caches' in window) {
        try {
          const keys = await caches.keys();
          await Promise.all(keys.map((k) => caches.delete(k)));
        } catch {}
      }
      if ('serviceWorker' in navigator) {
        try {
          const regs = await navigator.serviceWorker.getRegistrations();
          await Promise.all(regs.map((r) => r.unregister()));
        } catch {}
      }
      alert('تم تصفير ومحو جميع البيانات بنجاح. سيتم إعادة تحميل التطبيق الآن.');
      location.href = location.pathname + '?v=' + Date.now();
    }
  };
})();
