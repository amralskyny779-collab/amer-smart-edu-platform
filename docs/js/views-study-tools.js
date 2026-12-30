/* ==========================================================================
   أدوات السج وادرس وافهم — تصميم متناسق مع الواجهة الحديثة للهاتف
   ========================================================================== */

(function () {
  window.StudyToolsViews = {
    async renderStudyHub(container) {
      const items = [
        { icon: '📖', title: 'ادرس المنهج', desc: 'دروس المنهج بشرح تفاعلي وأسئلة بعد كل درس', view: 'lectures' },
        { icon: '▶', title: 'الفيديوهات', desc: 'شروحات الأساتذة مرتّبة حسب فصول المنهج', view: 'lectures' },
        { icon: '3D', title: 'الرسومات', desc: 'رسوم المنهج التوضيحية مع أسئلتها الوزارية', view: 'ministerial' },
        { icon: '✦', title: 'الملخص الذكي', desc: 'ملخّص أي موضوع تقرؤه في 5 دقائق بالذكاء الاصطناعي', view: 'ai' },
        { icon: '🏛', title: 'التكرار المتباعد', desc: 'راجع الأسئلة الوزارية المهمة بانتظام لتثبيت الحفظ', view: 'ministerial' },
        { icon: '☍', title: 'خريطة ربط المنهج', desc: 'اكتشف نقاط ضعفك وأقصر طريق لعلاجها', view: 'grades' },
        { icon: '⊞', title: 'الخريطة المعرفية', desc: 'منهجك كخريطة مترابطة تفهم بها الصورة الكاملة', view: 'literacy' },
        { icon: '💡', title: 'ثقّف نفسك', desc: 'معلومات ومهارات خارج المنهج، فكرة كل يوم', view: 'ai' }
      ];

      container.innerHTML = `
        <div style="max-width:560px;margin:0 auto;display:flex;flex-direction:column;gap:12px;">
          <div style="display:flex;align-items:center;justify-content:space-between;padding:4px 2px;">
            <button class="icon-btn" style="border-radius:12px;" onclick="navigateTo('dashboard')" aria-label="رجوع">→</button>
            <div style="font-size:20px;font-weight:900;color:var(--text-primary);">ادرس وافهم</div>
            <button class="btn btn-sm" style="background:#1e3a8a;color:#fff;border-radius:999px;padding:6px 12px;" onclick="navigateTo('lectures')">▶ شرح</button>
          </div>
          <div style="text-align:center;font-size:13px;color:var(--text-muted);font-weight:700;margin-bottom:2px;">
            شرح المنهج وفيديوهات ورسومات وملخصات ذكية
          </div>
          ${items.map((it) => `
            <button class="card" style="padding:14px 16px;display:flex;align-items:center;justify-content:space-between;border-radius:18px;margin:0;cursor:pointer;text-align:right;gap:12px;" onclick="navigateTo('${it.view}')">
              <div style="display:flex;align-items:center;gap:12px;">
                <div style="width:44px;height:44px;border-radius:14px;background:rgba(30,58,138,0.1);color:#1e3a8a;display:flex;align-items:center;justify-content:center;font-size:18px;font-weight:900;flex-shrink:0;">
                  ${it.icon}
                </div>
                <div>
                  <div style="font-weight:900;font-size:15px;color:#1e3a8a;">${escapeHtml(it.title)}</div>
                  <div style="font-size:12.2px;color:var(--text-muted);margin-top:2px;">${escapeHtml(it.desc)}</div>
                </div>
              </div>
              <span style="color:var(--text-muted);font-size:18px;">←</span>
            </button>
          `).join('')}
        </div>`;
    },

    async renderStudyTools(container) {
      container.innerHTML = `
        <div style="max-width:560px;margin:0 auto;display:flex;flex-direction:column;gap:14px;">
          <div style="display:flex;align-items:center;justify-content:space-between;padding:4px 2px;">
            <button class="icon-btn" style="border-radius:12px;" onclick="navigateTo('dashboard')" aria-label="رجوع">→</button>
            <div style="font-size:20px;font-weight:900;color:var(--text-primary);">أدوات السج</div>
            <div style="width:36px;"></div>
          </div>

          <!-- بنك الأسئلة -->
          <div class="card" style="padding:18px 16px;border-radius:20px;margin:0;background:linear-gradient(180deg,rgba(37,99,235,0.06),var(--bg-card));">
            <div style="font-size:17px;font-weight:900;margin-bottom:14px;display:flex;align-items:center;gap:8px;">
              <span>🎓</span><span>بنك الأسئلة</span>
            </div>
            <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:10px;text-align:center;">
              <button class="card" style="padding:12px 6px;border-radius:14px;margin:0;cursor:pointer;" onclick="navigateTo('ministerial')">
                <div style="font-size:22px;margin-bottom:4px;">📄</div>
                <div style="font-weight:800;font-size:12.5px;">الوزاريات</div>
              </button>
              <button class="card" style="padding:12px 6px;border-radius:14px;margin:0;cursor:pointer;" onclick="navigateTo('exams')">
                <div style="font-size:22px;margin-bottom:4px;">📋</div>
                <div style="font-weight:800;font-size:12.5px;">الامتحانات</div>
              </button>
              <button class="card" style="padding:12px 6px;border-radius:14px;margin:0;cursor:pointer;" onclick="navigateTo('literacy')">
                <div style="font-size:22px;margin-bottom:4px;">🗂</div>
                <div style="font-weight:800;font-size:12.5px;">البطاقات</div>
              </button>
            </div>
          </div>

          <!-- المحتوى والمراجعة -->
          <div style="font-size:13px;font-weight:800;color:var(--text-muted);padding:0 4px;">المحتوى والمراجعة</div>
          <button class="card" style="padding:14px 16px;border-radius:16px;margin:0;display:flex;align-items:center;justify-content:space-between;cursor:pointer;" onclick="navigateTo('ministerial')">
            <div style="display:flex;align-items:center;gap:10px;font-weight:800;font-size:14.5px;">
              <span>📗</span><span>الملاحظات الوزارية والفيكات</span>
            </div>
            <span style="color:var(--text-muted);">‹</span>
          </button>
          <button class="card" style="padding:14px 16px;border-radius:16px;margin:0;display:flex;align-items:center;justify-content:space-between;cursor:pointer;" onclick="navigateTo('lectures')">
            <div style="display:flex;align-items:center;gap:10px;font-weight:800;font-size:14.5px;">
              <span>📁</span><span>الملفات والملخصات والملازم</span>
            </div>
            <span style="color:var(--text-muted);">‹</span>
          </button>

          <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
            <button class="card" style="padding:14px 12px;border-radius:16px;margin:0;display:flex;align-items:center;gap:8px;font-weight:800;font-size:13.5px;cursor:pointer;" onclick="navigateTo('homework')">
              <span>🧪</span><span>الأنشطة</span>
            </button>
            <button class="card" style="padding:14px 12px;border-radius:16px;margin:0;display:flex;align-items:center;gap:8px;font-weight:800;font-size:13.5px;cursor:pointer;" onclick="navigateTo('study-hub')">
              <span>🖼</span><span>الرسومات</span>
            </button>
            <button class="card" style="padding:14px 12px;border-radius:16px;margin:0;display:flex;align-items:center;gap:8px;font-weight:800;font-size:13.5px;cursor:pointer;" onclick="navigateTo('ai')">
              <span>⚡</span><span>المراجعات المركزة</span>
            </button>
            <button class="card" style="padding:14px 12px;border-radius:16px;margin:0;display:flex;align-items:center;gap:8px;font-weight:800;font-size:13.5px;cursor:pointer;" onclick="navigateTo('ministerial')">
              <span>⚠️</span><span>الجفصات</span>
            </button>
          </div>

          <!-- التنظيم -->
          <div style="font-size:13px;font-weight:800;color:var(--text-muted);padding:0 4px;">التنظيم</div>
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
            <button class="card" style="padding:14px 12px;border-radius:16px;margin:0;display:flex;align-items:center;gap:8px;font-weight:800;font-size:13.5px;cursor:pointer;" onclick="navigateTo('schedule')">
              <span>📅</span><span>الجدول الدراسي</span>
            </button>
            <button class="card" style="padding:14px 12px;border-radius:16px;margin:0;display:flex;align-items:center;gap:8px;font-weight:800;font-size:13.5px;cursor:pointer;" onclick="navigateTo('homework')">
              <span>✅</span><span>المهام اليومية</span>
            </button>
          </div>
        </div>`;
    }
  };
})();
