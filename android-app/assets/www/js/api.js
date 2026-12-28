/* Shared API client with automatic dual-mode routing (Live FastAPI Server OR Standalone Serverless/PWA/APK Engine) */
window.AMER_PUBLIC_URL = 'https://amralskyny779-collab.github.io/amer-smart-edu-platform/';
window.AMER_APK_URL = './downloads/amer-smart-edu-platform.apk';
window.AMER_RELEASE_APK_URL = 'https://github.com/amralskyny779-collab/amer-smart-edu-platform/releases/latest/download/amer-smart-edu-platform.apk';

window.AppState = {
  user: null,
  token: localStorage.getItem('amer_token') || '',
  curriculum: { academic_years: [], stages: [], grades: [], sections: [], subjects: [], chapters: [] },
  theme: localStorage.getItem('amer_theme_v2') || 'light',
  view: 'dashboard',
  unreadCount: 0,
  selectedLectureId: null,
  seekToSec: null,
  activeConvId: null,
  activeExamId: null,
  backendMode: null, // 'live' | 'standalone'
};

const ROLE_LABELS = {
  general_director: 'المدير العام',
  admin_supervisor: 'المشرف الإداري',
  teacher: 'مدرس',
  student: 'طالب',
  parent: 'ولي أمر',
};

function getDeviceFingerprint() {
  let dfp = localStorage.getItem('amer_device_fp');
  if (!dfp) {
    dfp = 'dev-' + Math.random().toString(36).slice(2) + '-' + Date.now().toString(36);
    localStorage.setItem('amer_device_fp', dfp);
  }
  return dfp;
}

function escapeHtml(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function renderSimpleMarkdown(md) {
  const safe = escapeHtml(md || '');
  return safe
    .replace(/^#### (.+)$/gm, '<h4 style="color:var(--gold-text);margin:10px 0 4px;">$1</h4>')
    .replace(/^### (.+)$/gm, '<h3 style="color:var(--gold-text);margin:10px 0 6px;">$1</h3>')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/`([^`]+)`/g, '<code style="background:rgba(212,165,55,0.14);padding:1px 6px;border-radius:6px;font-family:inherit;font-weight:700;">$1</code>')
    .replace(/^- (.+)$/gm, '<div style="padding-right:14px;margin:3px 0;">• $1</div>')
    .replace(/^(\d+)\. (.+)$/gm, '<div style="padding-right:10px;margin:3px 0;"><strong>$1.</strong> $2</div>')
    .replace(/\n\n/g, '<div style="height:8px"></div>')
    .replace(/\n/g, '<br>');
}

function formatBytes(bytes) {
  if (!bytes || bytes <= 0) return '0 MB';
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
}

function formatTimeSec(sec) {
  const s = Math.max(0, Math.round(Number(sec) || 0));
  const m = Math.floor(s / 60);
  const r = s % 60;
  return `${String(m).padStart(2, '0')}:${String(r).padStart(2, '0')}`;
}

function showToast(msg, duration = 3500) {
  const root = document.getElementById('toast-root');
  if (!root) return;
  const el = document.createElement('div');
  el.className = 'toast';
  el.textContent = msg;
  root.appendChild(el);
  setTimeout(() => {
    el.style.opacity = '0';
    el.style.transition = 'opacity 0.25s';
    setTimeout(() => el.remove(), 260);
  }, duration);
}

function openModal(title, bodyHtml, width = '820px') {
  const root = document.getElementById('modal-root');
  root.innerHTML = `
    <div class="modal-backdrop" id="active-modal-bg" onclick="if(event.target.id==='active-modal-bg') closeModal()">
      <div class="modal-box" style="max-width:${width}">
        <div class="card-header" style="margin-bottom:14px;">
          <h3 class="card-title">${escapeHtml(title)}</h3>
          <button class="btn btn-ghost btn-sm" onclick="closeModal()">إغلاق ✕</button>
        </div>
        <div id="modal-body-inner">${bodyHtml}</div>
      </div>
    </div>`;
}

function closeModal() {
  const root = document.getElementById('modal-root');
  if (root) root.innerHTML = '';
}

function resolveMediaUrl(apiPath, fallbackUrl = '') {
  if (window.AppState.backendMode === 'standalone' && window.StandaloneEngine) {
    return window.StandaloneEngine.resolveMediaUrl(apiPath) || fallbackUrl || apiPath;
  }
  return apiPath;
}

async function detectBackendMode() {
  if (window.AppState.backendMode) return window.AppState.backendMode;
  if (location.protocol === 'file:' || location.hostname.endsWith('github.io')) {
    window.AppState.backendMode = 'standalone';
    return 'standalone';
  }
  try {
    const r = await fetch('./api/health', { cache: 'no-store' });
    const ct = r.headers.get('content-type') || '';
    if (r.ok && ct.includes('application/json')) {
      const d = await r.json();
      if (d && d.ok) {
        window.AppState.backendMode = 'live';
        return 'live';
      }
    }
  } catch {}
  window.AppState.backendMode = 'standalone';
  return 'standalone';
}

async function apiFetch(path, opts = {}) {
  const mode = await detectBackendMode();
  const reqOpts = Object.assign({}, opts);

  if (mode === 'standalone' && window.StandaloneEngine) {
    const out = await window.StandaloneEngine.request(path, reqOpts);
    if (out && out.__isBlob) return out;
    return out;
  }

  const headers = Object.assign({}, reqOpts.headers || {});
  if (window.AppState.token) {
    headers['Authorization'] = 'Bearer ' + window.AppState.token;
  }
  const origBody = reqOpts.body;
  if (reqOpts.body && !(reqOpts.body instanceof FormData) && typeof reqOpts.body === 'object') {
    headers['Content-Type'] = 'application/json';
    reqOpts.body = JSON.stringify(reqOpts.body);
  }

  const fetchPath = path.startsWith('/api/') ? '.' + path : path;
  let resp;
  try {
    resp = await fetch(fetchPath, Object.assign({}, reqOpts, { headers }));
  } catch (networkErr) {
    // Fallback seamlessly if server becomes unreachable
    if (window.StandaloneEngine) {
      window.AppState.backendMode = 'standalone';
      return window.StandaloneEngine.request(path, Object.assign({}, opts, { body: origBody }));
    }
    throw networkErr;
  }

  const contentType = resp.headers.get('content-type') || '';

  // If a proxy/static host returns non-JSON 403/404/405 without hitting FastAPI, transparently use StandaloneEngine
  if (!resp.ok && !contentType.includes('application/json') && [403, 404, 405].includes(resp.status) && window.StandaloneEngine) {
    window.AppState.backendMode = 'standalone';
    return window.StandaloneEngine.request(path, Object.assign({}, opts, { body: origBody }));
  }

  if (resp.status === 401 && !path.includes('/auth/login') && !path.includes('/qr/login')) {
    window.AppState.token = '';
    localStorage.removeItem('amer_token');
    window.AppState.user = null;
    if (window.renderApp) window.renderApp();
    throw new Error('انتهت الجلسة، يرجى إعادة تسجيل الدخول');
  }
  if (!resp.ok) {
    let errMsg = `خطأ في الخادم (${resp.status})`;
    if (contentType.includes('application/json')) {
      const d = await resp.json().catch(() => null);
      if (d && d.detail) errMsg = d.detail;
    }
    throw new Error(errMsg);
  }
  if (contentType.includes('application/json')) return resp.json();
  return resp;
}

function triggerBlobDownload(blob, filename, openInNewTab = false) {
  // Android WebView native bridge support
  if (window.AndroidBridge && typeof window.AndroidBridge.saveBase64File === 'function' && !openInNewTab) {
    const reader = new FileReader();
    reader.onloadend = () => {
      const b64 = String(reader.result || '').split(',')[1] || '';
      window.AndroidBridge.saveBase64File(filename, blob.type || 'application/octet-stream', b64);
    };
    reader.readAsDataURL(blob);
    showToast(`تم إرسال الملف إلى تنزيلات الهاتف: ${filename}`);
    return;
  }
  const objUrl = URL.createObjectURL(blob);
  if (openInNewTab) {
    const w = window.open(objUrl, '_blank');
    if (!w) {
      // Fallback modal for WebView / popup-blocked environments
      blob.text().then((htmlStr) => {
        openModal(filename, `<iframe srcdoc="${escapeHtml(htmlStr)}" style="width:100%;height:70vh;border:1px solid var(--border);border-radius:10px;background:#fff;"></iframe>`, '1040px');
      }).catch(() => {});
    }
  } else {
    const a = document.createElement('a');
    a.href = objUrl;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
  }
  setTimeout(() => URL.revokeObjectURL(objUrl), 60000);
  showToast(openInNewTab ? 'تم فتح التقرير الرسمي للطباعة أو الحفظ كـ PDF' : `تم تنزيل: ${filename}`);
}

async function downloadFileWithAuth(url, filename, openInNewTab = false) {
  try {
    const mode = await detectBackendMode();
    if (mode === 'standalone' && window.StandaloneEngine && url.includes('/api/')) {
      const res = await window.StandaloneEngine.request(url, { method: 'GET', expectBlob: true });
      if (res && res.blob) {
        triggerBlobDownload(res.blob, filename, openInNewTab);
        return;
      }
    }
    const resolved = url.startsWith('/api/') ? '.' + url : url;
    const resp = await fetch(resolved, {
      headers: window.AppState.token ? { Authorization: 'Bearer ' + window.AppState.token } : {},
    });
    const ct = resp.headers.get('content-type') || '';
    if (!resp.ok || (openInNewTab && !ct.includes('text/html') && !ct.includes('pdf'))) {
      if (window.StandaloneEngine && url.includes('/api/')) {
        const res = await window.StandaloneEngine.request(url, { method: 'GET', expectBlob: true });
        if (res && res.blob) {
          triggerBlobDownload(res.blob, filename, openInNewTab);
          return;
        }
      }
      throw new Error('تعذر تنزيل الملف');
    }
    const blob = await resp.blob();
    triggerBlobDownload(blob, filename, openInNewTab);
  } catch (err) {
    showToast('تعذر التنزيل: ' + err.message);
  }
}

function downloadGrades(format, params = {}) {
  const qs = new URLSearchParams({ format });
  if (params.grade_id) qs.set('grade_id', params.grade_id);
  if (params.subject_id) qs.set('subject_id', params.subject_id);
  if (params.student_id) qs.set('student_id', params.student_id);
  if (params.academic_year) qs.set('academic_year', params.academic_year);
  const url = `/api/grades/export?${qs.toString()}`;
  if (format === 'pdf' || format === 'html') {
    downloadFileWithAuth(url, 'كشف_الدرجات_الأستاذ_عامر.html', true);
  } else {
    downloadFileWithAuth(url, `كشف_الدرجات_الأستاذ_عامر.${format}`, false);
  }
}

function downloadExamResults(examId, format = 'xlsx') {
  const url = `/api/exams/${examId}/export?format=${format}`;
  if (format === 'pdf') {
    downloadFileWithAuth(url, `نتائج_اختبار_${examId}.html`, true);
  } else {
    downloadFileWithAuth(url, `نتائج_اختبار_${examId}.${format}`, false);
  }
}

function downloadAdminReport(reportType, format = 'xlsx') {
  const url = `/api/reports/export?report_type=${encodeURIComponent(reportType)}&format=${format}`;
  if (format === 'pdf') {
    downloadFileWithAuth(url, `تقرير_${reportType}.html`, true);
  } else {
    downloadFileWithAuth(url, `تقرير_${reportType}.${format}`, false);
  }
}

function openPdfModal(fileUrl, title = 'عارض الملزمة / PDF') {
  const resolved = resolveMediaUrl(fileUrl, './media/malzama_arabic_4th_amer.pdf');
  openModal(
    title,
    `<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;gap:8px;flex-wrap:wrap;">
       <span class="status-pill gold">عارض ملفات PDF المباشر</span>
       <a href="${escapeHtml(resolved)}" target="_blank" rel="noopener" class="btn btn-gold btn-sm">فتح في نافذة مستقلة / تحميل ⬇</a>
     </div>
     <iframe src="${escapeHtml(resolved)}" style="width:100%;height:70vh;border:1px solid var(--border);border-radius:10px;background:#fff;"></iframe>`,
    '1040px'
  );
}
