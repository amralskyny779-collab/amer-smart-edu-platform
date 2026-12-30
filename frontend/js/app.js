/* Main App Orchestrator, Routing, Light Default Theme, Primary Literacy Nav, and Install/Share Buttons */
async function refreshCurriculum() {
  const tree = await apiFetch('/api/curriculum/tree').catch(() => null);
  if (tree && tree.ok) window.AppState.curriculum = tree;
}

function toggleTheme() {
  const next = window.AppState.theme === 'dark' ? 'light' : 'dark';
  window.AppState.theme = next;
  localStorage.setItem('amer_theme_v2', next);
  document.documentElement.setAttribute('data-theme', next);
}

function toggleMobileSidebar() {
  document.getElementById('app-sidebar')?.classList.toggle('open');
  document.getElementById('sidebar-overlay')?.classList.toggle('open');
}

async function handleLogout() {
  await apiFetch('/api/auth/logout', { method: 'POST' }).catch(() => {});
  window.AppState.token = '';
  window.AppState.user = null;
  localStorage.removeItem('amer_token');
  window.renderApp();
}

function getNavItemsForRole(role) {
  const common = [
    { group: 'التعلّم الذكي والمناهج', items: [
      { id: 'dashboard', icon: '⌂', label: 'الرئيسية' },
      { id: 'literacy', icon: 'أ', label: 'تعليم الأحرف والقراءة والكتابة' },
      { id: 'lectures', icon: '▶', label: 'المحاضرات والمناهج (1-12)' },
      { id: 'ai', icon: '✦', label: 'المساعد الذكي (اسأل عامر)' },
      { id: 'offline', icon: '⬇', label: 'محاضراتي دون إنترنت' },
      { id: 'exams', icon: '✎', label: 'الاختبارات والنتائج' },
      { id: 'ministerial', icon: '📚', label: 'الأسئلة الوزارية (3م و 6ع)' },
      { id: 'study-hub', icon: '📖', label: 'ادرس وافهم' },
      { id: 'study-tools', icon: '🧰', label: 'أدوات السج' },
      { id: 'homework', icon: '▤', label: 'الواجبات المنزلية' },
      { id: 'grades', icon: '▥', label: 'الدرجات والتنزيل' },
    ]},
    { group: 'التفاعل والمجتمع', items: [
      { id: 'schedule', icon: '◷', label: 'الجدول الأسبوعي' },
      { id: 'live', icon: '◉', label: 'البث المباشر' },
      { id: 'leaderboard', icon: '★', label: 'المتفوقون والشهادات' },
      { id: 'qr', icon: '⊞', label: 'بطاقة الطالب QR' },
      { id: 'notifications', icon: '◬', label: 'الإشعارات' },
    ]},
  ];
  if (role === 'parent') {
    common[0].items.splice(1, 0, { id: 'parent', icon: '◈', label: 'متابعة الأبناء' });
  }
  if (['teacher', 'general_director', 'admin_supervisor'].includes(role)) {
    common.push({ group: 'الكادر والإدارة', items: [
      { id: 'teacher', icon: '✎', label: 'لوحة المدرس' },
      ...(['general_director', 'admin_supervisor'].includes(role) ? [
        { id: 'admin-users', icon: '⚇', label: 'إدارة المستخدمين وQR' },
        { id: 'admin-curriculum', icon: '▤', label: 'المراحل والمواد' },
        { id: 'subscriptions', icon: '◈', label: 'الاشتراكات والمدفوعات' },
      ] : []),
      ...(role === 'general_director' ? [
        { id: 'ai-admin', icon: '⚙', label: 'إدارة الذكاء الاصطناعي' },
      ] : []),
    ]});
  }
  return common;
}

window.navigateTo = async function (viewId) {
  window.AppState.view = viewId;
  document.getElementById('app-sidebar')?.classList.remove('open');
  document.getElementById('sidebar-overlay')?.classList.remove('open');

  document.querySelectorAll('.side-link, .mobile-nav button').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.view === viewId);
  });

  const container = document.getElementById('page-content');
  if (!container) return;
  container.innerHTML = '<div class="card text-center text-muted" style="padding:40px;">جاري التحميل...</div>';

  const role = window.AppState.user.role;
  try {
    if (viewId === 'dashboard') {
      if (['general_director', 'admin_supervisor'].includes(role)) await AdminViews.renderAdminDashboard(container);
      else if (role === 'teacher') await TeacherViews.renderTeacherPortal(container);
      else if (role === 'parent') await EnterpriseViews.renderParentPortal(container);
      else await StudentViews.renderDashboard(container);
    } else if (viewId === 'literacy') await PrimaryLiteracyViews.renderLiteracyHub(container);
    else if (viewId === 'lectures') await StudentViews.renderLectures(container);
    else if (viewId === 'offline') await StudentViews.renderOfflineVault(container);
    else if (viewId === 'exams') await StudentViews.renderExams(container);
    else if (viewId === 'ministerial') await MinisterialViews.renderMinisterialHub(container);
    else if (viewId === 'study-hub') await StudyToolsViews.renderStudyHub(container);
    else if (viewId === 'study-tools') await StudyToolsViews.renderStudyTools(container);
    else if (viewId === 'homework') await StudentViews.renderHomework(container);
    else if (viewId === 'grades') await StudentViews.renderGrades(container);
    else if (viewId === 'qr') await StudentViews.renderQrCard(container);
    else if (viewId === 'ai') await AIViews.renderAIWorkspace(container);
    else if (viewId === 'teacher') await TeacherViews.renderTeacherPortal(container);
    else if (viewId === 'parent') await EnterpriseViews.renderParentPortal(container);
    else if (viewId === 'schedule') await EnterpriseViews.renderSchedule(container);
    else if (viewId === 'live') await EnterpriseViews.renderLive(container);
    else if (viewId === 'leaderboard') await EnterpriseViews.renderLeaderboardCertificates(container);
    else if (viewId === 'notifications') await EnterpriseViews.renderNotifications(container);
    else if (viewId === 'admin-users') await AdminViews.renderUsersManagement(container);
    else if (viewId === 'admin-curriculum') await AdminViews.renderCurriculumAdmin(container);
    else if (viewId === 'ai-admin') await AdminViews.renderAIAdminPanel(container);
    else if (viewId === 'subscriptions') await AdminViews.renderSubscriptionsAdmin(container);
  } catch (err) {
    container.innerHTML = `<div class="card" style="color:#9f1239;">تعذر تحميل الصفحة: ${escapeHtml(err.message)}</div>`;
  }
};

window.renderApp = function () {
  document.documentElement.setAttribute('data-theme', window.AppState.theme);
  const root = document.getElementById('app-root');
  if (!window.AppState.user) {
    window.renderAuthScreen();
    return;
  }

  const u = window.AppState.user;
  const navGroups = getNavItemsForRole(u.role);

  root.innerHTML = `
  <div class="app-layout">
    <div id="sidebar-overlay" class="sidebar-overlay" onclick="toggleMobileSidebar()"></div>
    <aside id="app-sidebar" class="sidebar">
      <div class="sidebar-brand">
        <img src="./assets/icon-192.png" alt="logo" />
        <div>
          <div class="sidebar-brand-title">الأستاذ عامر السكيني</div>
          <div class="sidebar-brand-sub">العلم يصنع المستقبل</div>
        </div>
      </div>
      <nav class="sidebar-nav">
        ${navGroups.map((g) => `
          <div class="nav-group-label">${g.group}</div>
          ${g.items.map((it) => `
            <button id="nav-${it.id}" class="side-link ${window.AppState.view === it.id ? 'active' : ''}" data-view="${it.id}" onclick="window.AppState.selectedLectureId=null;window.AppState.activeExamId=null;navigateTo('${it.id}')">
              <span class="ico">${it.icon}</span>
              <span>${it.label}</span>
            </button>`).join('')}
        `).join('')}
        <div class="nav-group-label">التثبيت والمشاركة</div>
        <button id="side-btn-install" class="side-link" onclick="InstallShare.openInstallAppModal()"><span class="ico">📲</span><span>تثبيت التطبيق (APK / PWA)</span></button>
        <button id="side-btn-share" class="side-link" onclick="InstallShare.openShareWithStudentsModal()"><span class="ico">🔗</span><span>مشاركة مع الطلاب</span></button>
        <button id="side-btn-settings" class="side-link" data-view="settings" onclick="navigateTo('settings')"><span class="ico">⚙</span><span>الإعدادات والذكاء الاصطناعي</span></button>
      </nav>
      <div style="padding:12px 14px;border-top:1px solid var(--border);font-size:12.5px;">
        <div style="font-weight:800;color:var(--text-primary);">${escapeHtml(u.full_name)}</div>
        <div style="color:var(--emerald-500);font-weight:700;margin-bottom:8px;">${ROLE_LABELS[u.role] || u.role}</div>
        <button class="btn btn-danger btn-sm w-full" onclick="handleLogout()">تسجيل الخروج</button>
      </div>
    </aside>

    <div class="main-area">
      <header class="topbar">
        <div class="flex items-center gap-2">
          <button class="icon-btn menu-toggle" onclick="toggleMobileSidebar()" aria-label="القائمة">☰</button>
        </div>
        <div class="topbar-search">
          <span style="color:var(--gold-text);">⌕</span>
          <input id="global-topbar-search" placeholder="ابحث في الحروف، قراءتي، الثالث المتوسط، الفيديو والذكاء الاصطناعي..." onkeydown="if(event.key==='Enter'){const v=this.value.trim();if(v){navigateTo('ai').then(()=>{switchAiTab('search');document.getElementById('universal-search-input').value=v;runUniversalSearch();});}}" />
        </div>
        <div class="topbar-actions">
          <button id="btn-topbar-install" class="btn btn-emerald btn-sm" title="تثبيت التطبيق" onclick="InstallShare.openInstallAppModal()">📲 تثبيت</button>
          <button id="btn-topbar-share" class="btn btn-outline btn-sm" title="مشاركة مع الطلاب" onclick="InstallShare.openShareWithStudentsModal()">🔗 مشاركة</button>
          <button id="btn-theme-toggle" class="icon-btn" title="تبديل المظهر الفاتح / الدافئ" onclick="toggleTheme()">◐</button>
          <button class="btn btn-gold btn-sm" onclick="downloadGrades('xlsx')">تنزيل الدرجات</button>
        </div>
      </header>
      <main id="page-content" class="page-content"></main>
    </div>

    <nav class="mobile-nav">
      <button data-view="dashboard" onclick="navigateTo('dashboard')"><span>⌂</span><span>الرئيسية</span></button>
      <button data-view="study-hub" onclick="navigateTo('study-hub')"><span>📖</span><span>ادرس</span></button>
      <button data-view="ai" onclick="navigateTo('ai')"><span>✦</span><span>الذكي</span></button>
      <button data-view="study-tools" onclick="navigateTo('study-tools')"><span>🧰</span><span>الأدوات</span></button>
      <button data-view="ministerial" onclick="navigateTo('ministerial')"><span>📚</span><span>الوزاريات</span></button>
    </nav>
  </div>`;

  navigateTo(window.AppState.view);
};

async function bootApp() {
  document.documentElement.setAttribute('data-theme', window.AppState.theme);
  await detectBackendMode();
  await refreshCurriculum();
  if (window.AppState.token) {
    try {
      const me = await apiFetch('/api/auth/me');
      window.AppState.user = me.user;
    } catch {
      window.AppState.token = '';
      localStorage.removeItem('amer_token');
    }
  }
  window.renderApp();
  if ('serviceWorker' in navigator && (location.protocol === 'http:' || location.protocol === 'https:')) {
    navigator.serviceWorker.register('./sw.js').catch(() => {});
  }
}

document.addEventListener('DOMContentLoaded', bootApp);
