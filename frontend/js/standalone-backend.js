/* Standalone Serverless Engine for GitHub Pages PWA & Offline Android APK.
   Mirrors the FastAPI contract using window.AMER_SEED_PACK + localStorage persistence. */
window.StandaloneEngine = (function () {
  const STORE_KEY = 'amer_standalone_db_v2';
  let db = null;

  function loadDb() {
    if (db) return db;
    const saved = localStorage.getItem(STORE_KEY);
    if (saved) {
      try { db = JSON.parse(saved); return db; } catch {}
    }
    const seed = window.AMER_SEED_PACK || {};
    db = JSON.parse(JSON.stringify(seed));
    db.user_devices = db.user_devices || [];
    db.auth_logs = db.auth_logs || [];
    db.ai_conversations = db.ai_conversations || [];
    db.ai_messages = db.ai_messages || [];
    db.search_logs = db.search_logs || [];
    db.live_attendance = db.live_attendance || [];
    db.ai_settings = db.ai_settings || { enabled: true, daily_limit_per_student: 50, model_name: 'local-rag', strict_grade_isolation: true };
    saveDb();
    return db;
  }

  function saveDb() {
    try { localStorage.setItem(STORE_KEY, JSON.stringify(db)); } catch {}
  }

  function normAr(s) {
    return String(s || '')
      .normalize('NFKC')
      .replace(/[\u064B-\u065F\u0670\u0640]/g, '')
      .replace(/[أإآٱ]/g, 'ا')
      .replace(/ى/g, 'ي')
      .replace(/[ؤئ]/g, 'ء')
      .replace(/ة/g, 'ه')
      .replace(/\bشنو\b/g, 'ما هو')
      .replace(/\bشلون\b/g, 'كيف')
      .replace(/\bانطيني\b/g, 'اعطني')
      .replace(/\bفرقلي\b/g, 'الفرق بين')
      .replace(/\bاعربلي\b/g, 'اعراب')
      .replace(/\bلخصلي\b/g, 'ملخص')
      .replace(/[^\u0600-\u06FF0-9a-zA-Z\s]/g, ' ')
      .replace(/\s+/g, ' ')
      .trim()
      .toLowerCase();
  }

  function fmtSec(sec) {
    const n = Math.max(0, Math.round(Number(sec) || 0));
    return `${String(Math.floor(n / 60)).padStart(2, '0')}:${String(n % 60).padStart(2, '0')}`;
  }

  function getUserObj(userId) {
    const d = loadDb();
    const u = d.users.find((x) => x.id === Number(userId));
    if (!u) return null;
    const sp = d.student_profiles.find((x) => x.user_id === u.id) || {};
    const tp = d.teacher_profiles.find((x) => x.user_id === u.id) || {};
    const g = d.grades.find((x) => x.id === sp.grade_id) || {};
    const st = d.stages.find((x) => x.id === sp.stage_id) || {};
    const sec = d.sections.find((x) => x.id === sp.section_id) || {};
    return Object.assign({}, u, sp, {
      id: u.id,
      grade_name: g.name || null,
      stage_name: st.name || null,
      section_name: sec.name || null,
      specialization: tp.specialization || null,
      bio: tp.bio || null,
    });
  }

  function currentUser() {
    const tok = window.AppState.token || '';
    if (!tok.startsWith('local:')) return null;
    const uid = Number(tok.split(':')[1]);
    return getUserObj(uid);
  }

  function makeQrDataUrl(payload) {
    if (typeof window.qrcode === 'function') {
      const qr = window.qrcode(0, 'M');
      qr.addData(payload);
      qr.make();
      return qr.createDataURL(6, 6);
    }
    return './assets/icon-192.png';
  }

  function resolveMediaUrl(apiPath) {
    const d = loadDb();
    const p = String(apiPath || '');
    const mVid = p.match(/\/api\/media\/video\/(\d+)/);
    if (mVid) {
      const v = d.videos.find((x) => x.id === Number(mVid[1]));
      return (v && (v.standalone_url || v.fallback_url)) || './media/al_fail_part1.mp4';
    }
    const mFile = p.match(/\/api\/media\/file\/(\d+)(#page=\d+)?/);
    if (mFile) {
      const f = d.files.find((x) => x.id === Number(mFile[1]));
      return ((f && f.standalone_url) || './media/malzama_arabic_4th_amer.pdf') + (mFile[2] || '');
    }
    if (p.includes('/api/media/image/')) return './media/al_fail_poster.jpg';
    const mQr = p.match(/\/api\/qr\/image\/(\d+)/);
    if (mQr) {
      const sp = d.student_profiles.find((x) => x.user_id === Number(mQr[1]));
      return sp ? makeQrDataUrl(`AMERQR|v${sp.qr_version}|${sp.qr_token}`) : './assets/icon-192.png';
    }
    return apiPath;
  }

  function ragRetrieve(query, gradeId, subjectId, topK = 6) {
    const d = loadDb();
    const qn = normAr(query);
    const toks = qn.split(' ').filter((w) => w.length >= 2 && !['في', 'من', 'ما', 'هو', 'هي', 'على', 'الى', 'بين', 'عن'].includes(w));
    const hits = [];
    for (const c of d.rag_chunks || []) {
      if (gradeId && Number(c.grade_id) !== Number(gradeId)) continue;
      if (subjectId && Number(c.subject_id) !== Number(subjectId)) continue;
      const hay = normAr(`${c.heading} ${c.content}`);
      let sc = 0;
      for (const t of toks) {
        if (hay.includes(t)) sc += normAr(c.heading).includes(t) ? 2.5 : 1.2;
      }
      if (sc > 0) {
        const src = d.ai_sources.find((s) => s.id === c.source_id) || {};
        hits.push({
          source_id: c.source_id,
          source_title: src.title || 'مصدر تعليمي',
          source_type: src.source_type || 'curriculum',
          heading: c.heading,
          page_number: c.page_number,
          timestamp_sec: c.timestamp_sec,
          timestamp_formatted: c.timestamp_sec !== null && c.timestamp_sec !== undefined ? fmtSec(c.timestamp_sec) : null,
          lecture_id: src.lecture_id || null,
          file_id: src.file_id || null,
          file_url: src.file_id ? `/api/media/file/${src.file_id}${c.page_number ? '#page=' + c.page_number : ''}` : null,
          snippet: String(c.content || '').slice(0, 260),
          confidence: Math.min(0.99, Number((sc / 6).toFixed(2))),
          _sc: sc,
        });
      }
    }
    hits.sort((a, b) => b._sc - a._sc);
    return hits.slice(0, topK).map((h) => { delete h._sc; return h; });
  }

  function buildGradesRows(params, actor) {
    const d = loadDb();
    let list = d.grade_records.slice();
    if (actor && actor.role === 'student') list = list.filter((r) => r.student_id === actor.id);
    if (actor && actor.role === 'parent') {
      const kids = d.parent_student_links.filter((l) => l.parent_id === actor.id).map((l) => l.student_id);
      list = list.filter((r) => kids.includes(r.student_id));
    }
    if (params.get('student_id')) list = list.filter((r) => r.student_id === Number(params.get('student_id')));
    if (params.get('grade_id')) list = list.filter((r) => r.grade_id === Number(params.get('grade_id')));
    if (params.get('subject_id')) list = list.filter((r) => r.subject_id === Number(params.get('subject_id')));
    return list.map((r) => {
      const u = getUserObj(r.student_id) || {};
      const subj = d.subjects.find((s) => s.id === r.subject_id) || {};
      const g = d.grades.find((x) => x.id === r.grade_id) || {};
      return Object.assign({}, r, { student_name: u.full_name, student_code: u.student_code, section_name: u.section_name, grade_name: g.name, subject_name: subj.name });
    });
  }

  function buildHtmlTableReport(title, subtitle, headers, rows) {
    const esc = (v) => String(v ?? '—').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    return `<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><title>${esc(title)}</title>
<style>body{font-family:Cairo,Tahoma,sans-serif;background:#faf7f2;color:#1f1c18;padding:20px;direction:rtl}
.sheet{max-width:1100px;margin:0 auto;background:#fff;border:2px solid #c9921a;border-radius:12px;overflow:hidden}
.head{background:#f7efe0;padding:18px 24px;border-bottom:4px solid #c9921a;display:flex;justify-content:space-between;align-items:center}
h1{margin:0;color:#8c6007;font-size:20px}table{width:100%;border-collapse:collapse;font-size:12.5px}
th{background:#f3ead6;padding:9px;border:1px solid #decfa8}td{padding:8px;border:1px solid #e4dac6;text-align:center}
.pbtn{background:#c9921a;color:#1f190d;border:none;padding:8px 16px;border-radius:8px;font-weight:800;cursor:pointer}
@media print{.pbtn{display:none}}</style></head><body><div class="sheet">
<div class="head"><div><h1>منصة الأستاذ عامر السكيني التعليمية الذكية</h1><div>${esc(title)} — ${esc(subtitle)}</div></div><button class="pbtn" onclick="window.print()">طباعة / PDF</button></div>
<div style="padding:18px"><table><thead><tr>${headers.map((h) => `<th>${esc(h)}</th>`).join('')}</tr></thead><tbody>
${rows.map((r) => `<tr>${r.map((c) => `<td>${esc(c)}</td>`).join('')}</tr>`).join('')}
</tbody></table></div></div></body></html>`;
  }

  function buildSpreadsheetXml(title, headers, rows) {
    const esc = (v) => String(v ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    const hdrCells = headers.map((h) => `<Cell ss:StyleID="hdr"><Data ss:Type="String">${esc(h)}</Data></Cell>`).join('');
    const bodyRows = rows.map((r) => `<Row>${r.map((c) => `<Cell><Data ss:Type="${typeof c === 'number' ? 'Number' : 'String'}">${esc(c)}</Data></Cell>`).join('')}</Row>`).join('');
    return `<?xml version="1.0" encoding="UTF-8"?>
<Workbook xmlns="urn:schemas-microsoft-com:office:spreadsheet" xmlns:ss="urn:schemas-microsoft-com:office:spreadsheet">
<Styles><Style ss:ID="hdr"><Font ss:Bold="1" ss:Color="#1F1C18"/><Interior ss:Color="#C9921A" ss:Pattern="Solid"/></Style></Styles>
<Worksheet ss:Name="كشف الدرجات" ss:RightToLeft="1"><Table>
<Row><Cell ss:StyleID="hdr"><Data ss:Type="String">${esc(title)}</Data></Cell></Row>
<Row>${hdrCells}</Row>${bodyRows}</Table></Worksheet></Workbook>`;
  }

  function buildCsvBytes(headers, rows) {
    const csvLine = (arr) => arr.map((v) => `"${String(v ?? '').replace(/"/g, '""')}"`).join(',');
    return new Blob(['\uFEFF' + [csvLine(headers), ...rows.map(csvLine)].join('\n')], { type: 'text/csv;charset=utf-8' });
  }

  async function request(rawUrl, opts = {}) {
    const d = loadDb();
    const method = (opts.method || 'GET').toUpperCase();
    const [pathOnly, qStr] = rawUrl.split('?');
    const path = pathOnly.startsWith('/api/') ? pathOnly : '/' + pathOnly.replace(/^\.?\//, '');
    const params = new URLSearchParams(qStr || '');
    let body = opts.body;
    if (body instanceof FormData) {
      const obj = {};
      body.forEach((v, k) => { obj[k] = v; });
      body = obj;
    } else if (typeof body === 'string') {
      try { body = JSON.parse(body); } catch {}
    }
    const actor = currentUser();

    // Auth
    if (path === '/api/health') return { ok: true, mode: 'standalone' };
    if (path === '/api/auth/login' && method === 'POST') {
      const ident = String(body.username || '').trim();
      const pw = String(body.password || '');
      const u = d.users.find((x) => x.username === ident || x.email === ident || (d.student_profiles.find((s) => s.user_id === x.id && s.student_code === ident)));
      if (!u) throw new Error('اسم المستخدم غير موجود');
      const authRec = (d.demo_auth_map || {})[u.username];
      const okPw = (authRec && authRec.pw === pw) || (u._pw && u._pw === pw);
      if (!okPw) throw new Error('كلمة المرور غير صحيحة');
      const tok = `local:${u.id}:${Date.now()}`;
      d.auth_logs.unshift({ id: Date.now(), user_id: u.id, username_attempt: ident, login_method: 'password', success: 1, reason: 'دخول محلي', created_at: new Date().toISOString() });
      saveDb();
      return { ok: true, access_token: tok, user: getUserObj(u.id) };
    }
    if (path === '/api/auth/logout') return { ok: true };
    if (path === '/api/auth/me') {
      if (!actor) throw new Error('يرجى تسجيل الدخول');
      return { ok: true, user: actor };
    }
    if (path === '/api/auth/register-student' && method === 'POST') {
      const uid = Math.max(0, ...d.users.map((u) => u.id)) + 1;
      const g = d.grades.find((x) => x.id === Number(body.grade_id)) || d.grades[0];
      const sec = d.sections.find((x) => x.grade_id === g.id);
      const token = 'AMR-' + Math.random().toString(36).slice(2, 10).toUpperCase();
      d.users.push({ id: uid, username: body.username, full_name: body.full_name, role: 'student', is_active: 1, _pw: body.password, _pin: body.pin || '123456', created_at: new Date().toISOString() });
      d.student_profiles.push({ user_id: uid, student_code: `AMR-2027-${String(uid).padStart(3, '0')}`, academic_year: '2026-2027', stage_id: g.stage_id, grade_id: g.id, section_id: sec ? sec.id : null, qr_token: token, qr_version: 1, qr_activated: 0, max_devices: 3, points: 0 });
      saveDb();
      return { ok: true, user: getUserObj(uid), qr_payload: `AMERQR|v1|${token}` };
    }
    if (path === '/api/qr/login' && method === 'POST') {
      const raw = String(body.qr_payload || '').trim();
      const secret = String(body.secret || '').trim();
      if (!secret) throw new Error('يجب إدخال رمز التحقق (PIN) أو كلمة المرور');
      const parts = raw.split('|');
      const tok = parts[parts.length - 1];
      const sp = d.student_profiles.find((s) => s.qr_token === tok);
      if (!sp) throw new Error('رمز QR غير صالح');
      const u = d.users.find((x) => x.id === sp.user_id);
      const authRec = (d.demo_auth_map || {})[u.username];
      const okSec = (authRec && (authRec.pin === secret || authRec.pw === secret)) || u._pin === secret || u._pw === secret;
      if (!okSec) throw new Error('رمز التحقق غير صحيح');
      sp.qr_activated = 1;
      saveDb();
      return { ok: true, access_token: `local:${u.id}:${Date.now()}`, user: getUserObj(u.id) };
    }
    if (path.startsWith('/api/qr/card/')) {
      const sid = Number(path.split('/').pop());
      return { ok: true, platform_name: d.platform.name, student: getUserObj(sid), qr_payload: `AMERQR|v${(getUserObj(sid) || {}).qr_version || 1}|${(getUserObj(sid) || {}).qr_token || ''}`, qr_image_url: `/api/qr/image/${sid}`, security_notice: 'الباركود وسيلة وصول آمنة تتطلب رمز التحقق (PIN) أو كلمة المرور.' };
    }
    if (path === '/api/devices') return { ok: true, devices: [{ id: 1, device_name: 'هذا الجهاز (PWA / التطبيق)', last_seen_at: new Date().toISOString().slice(0, 16), is_authorized: 1 }] };

    // Users
    if (path === '/api/users' && method === 'GET') {
      const role = params.get('role');
      const users = d.users.filter((u) => !role || u.role === role).map((u) => getUserObj(u.id));
      return { ok: true, users };
    }
    if (path === '/api/users' && method === 'POST') {
      const uid = Math.max(0, ...d.users.map((u) => u.id)) + 1;
      d.users.push({ id: uid, username: body.username, full_name: body.full_name, role: body.role, is_active: 1, _pw: body.password, _pin: body.pin || '123456' });
      if (body.role === 'student') {
        const g = d.grades.find((x) => x.id === Number(body.grade_id)) || d.grades[0];
        d.student_profiles.push({ user_id: uid, student_code: `AMR-2027-${String(uid).padStart(3, '0')}`, stage_id: g.stage_id, grade_id: g.id, qr_token: 'AMR-' + uid + 'QR', qr_version: 1, qr_activated: 0, points: 0 });
      }
      saveDb();
      return { ok: true, user: getUserObj(uid) };
    }

    // Curriculum
    if (path === '/api/curriculum/tree') {
      return {
        ok: true,
        academic_years: d.academic_years,
        stages: d.stages,
        grades: d.grades,
        sections: d.sections,
        subjects: d.subjects.map((s) => Object.assign({}, s, { grade_name: (d.grades.find((g) => g.id === s.grade_id) || {}).name || '', teacher_name: (d.users.find((u) => u.id === s.teacher_id) || {}).full_name || 'كادر المنصة' })),
        chapters: d.chapters,
      };
    }
    if (path === '/api/curriculum/subjects') {
      const gid = params.get('grade_id');
      const list = d.subjects.filter((s) => !gid || s.grade_id === Number(gid)).map((s) => Object.assign({}, s, { grade_name: (d.grades.find((g) => g.id === s.grade_id) || {}).name || '', teacher_name: (d.users.find((u) => u.id === s.teacher_id) || {}).full_name || 'كادر المنصة', lectures_count: d.lectures.filter((l) => l.subject_id === s.id).length }));
      return { ok: true, subjects: list };
    }

    // Lectures
    if (path === '/api/lectures' && method === 'GET') {
      const gid = params.get('grade_id');
      const sid = params.get('subject_id');
      const list = d.lectures.filter((l) => (!gid || l.grade_id === Number(gid)) && (!sid || l.subject_id === Number(sid)) && l.status === 'published').map((l) => Object.assign({}, l, {
        subject_name: (d.subjects.find((s) => s.id === l.subject_id) || {}).name || '',
        grade_name: (d.grades.find((g) => g.id === l.grade_id) || {}).name || '',
        teacher_name: (d.users.find((u) => u.id === l.teacher_id) || {}).full_name || 'الأستاذ عامر السكيني',
        videos: d.videos.filter((v) => v.lecture_id === l.id),
        files: d.files.filter((f) => f.lecture_id === l.id),
        watch_progress: d.watch_logs.find((w) => actor && w.student_id === actor.id && w.lecture_id === l.id) || { last_position_sec: 0, progress_percent: 0, completed: 0 },
      }));
      return { ok: true, lectures: list };
    }
    const mLec = path.match(/^\/api\/lectures\/(\d+)$/);
    if (mLec) {
      const lid = Number(mLec[1]);
      const l = d.lectures.find((x) => x.id === lid);
      if (!l) throw new Error('المحاضرة غير موجودة');
      return {
        ok: true,
        lecture: Object.assign({}, l, {
          subject_name: (d.subjects.find((s) => s.id === l.subject_id) || {}).name || '',
          grade_name: (d.grades.find((g) => g.id === l.grade_id) || {}).name || '',
          teacher_name: (d.users.find((u) => u.id === l.teacher_id) || {}).full_name || 'الأستاذ عامر السكيني',
          videos: d.videos.filter((v) => v.lecture_id === lid),
          files: d.files.filter((f) => f.lecture_id === lid),
          transcripts: d.video_transcripts.filter((t) => t.lecture_id === lid).map((t) => Object.assign({}, t, { timestamp_formatted: fmtSec(t.start_sec) })),
          questions: d.student_questions.filter((q) => q.lecture_id === lid),
        }),
      };
    }

    // Dashboard Summary
    if (path === '/api/dashboard/summary') {
      if (actor && actor.role === 'student') {
        const lecs = d.lectures.filter((l) => l.grade_id === actor.grade_id && l.status === 'published');
        const done = d.watch_logs.filter((w) => w.student_id === actor.id && w.completed).length;
        const myGr = d.grade_records.filter((g) => g.student_id === actor.id);
        const avg = myGr.length ? (myGr.reduce((a, b) => a + (Number(b.final_score) || 0), 0) / myGr.length).toFixed(1) : 0;
        return { ok: true, role: 'student', metrics: { subjects_count: d.subjects.filter((s) => s.grade_id === actor.grade_id).length, lectures_total: lecs.length, lectures_completed: done, completion_percent: lecs.length ? Math.round((done / lecs.length) * 100) : 0, average_grade: avg, points: actor.points || 0, unread_notifications: d.notifications.filter((n) => !n.is_read).length } };
      }
      return { ok: true, role: actor ? actor.role : 'guest', metrics: { students_count: d.users.filter((u) => u.role === 'student').length, teachers_count: d.users.filter((u) => u.role === 'teacher').length, lectures_count: d.lectures.length, videos_count: d.videos.length, total_views: d.lectures.reduce((a, b) => a + (b.views_count || 0), 0), total_downloads: d.lectures.reduce((a, b) => a + (b.downloads_count || 0), 0), ai_questions_count: d.ai_messages.filter((m) => m.role === 'user').length, rag_chunks_count: d.rag_chunks.length, revenue_iqd: d.payments.reduce((a, b) => a + (Number(b.amount_iqd) || 0), 0) } };
    }

    // Grades & Multi-Format Export (Standalone!)
    if (path === '/api/grades' && method === 'GET') return { ok: true, grades: buildGradesRows(params, actor) };
    if (path === '/api/grades' && method === 'POST') {
      const m1 = Number(body.month1 || 0), m2 = Number(body.month2 || 0), mid = Number(body.midyear || 0), c2m1 = Number(body.course2_month1 || 0), c2m2 = Number(body.course2_month2 || 0), fin = Number(body.final_exam || 0);
      const c1 = (m1 + m2) / 2, c2 = (c2m1 + c2m2) / 2, sae = Number(((c1 + mid + c2) / 3).toFixed(1)), fs = Number(((sae + fin) / 2).toFixed(1));
      const u = getUserObj(body.student_id) || {};
      d.grade_records.push({ student_id: Number(body.student_id), subject_id: Number(body.subject_id), grade_id: u.grade_id || 10, academic_year: '2026-2027', month1: m1, month2: m2, course1_avg: c1, midyear: mid, course2_month1: c2m1, course2_month2: c2m2, course2_avg: c2, annual_endeavor: sae, final_exam: fin, final_score: fs, grade_status: fs >= 50 ? 'ناجح' : 'يحتاج متابعة', teacher_note: body.teacher_note || '' });
      saveDb();
      return { ok: true, computed: { annual_endeavor: sae, final_score: fs } };
    }
    if (path === '/api/grades/export') {
      const fmt = params.get('format') || 'csv';
      const rowsData = buildGradesRows(params, actor);
      const headers = ['الرمز', 'الطالب', 'الصف', 'المادة', 'ش1 ف1', 'ش2 ف1', 'معدل ف1', 'نصف السنة', 'ش1 ف2', 'ش2 ف2', 'معدل ف2', 'السعي', 'النهائي', 'النتيجة', 'الحالة'];
      const matrix = rowsData.map((r) => [r.student_code, r.student_name, r.grade_name, r.subject_name, r.month1, r.month2, r.course1_avg, r.midyear, r.course2_month1, r.course2_month2, r.course2_avg, r.annual_endeavor, r.final_score, r.final_score, r.grade_status]);
      if (fmt === 'csv') return { __isBlob: true, blob: buildCsvBytes(headers, matrix) };
      if (fmt === 'xlsx') return { __isBlob: true, blob: new Blob([buildSpreadsheetXml('كشف الدرجات — منصة الأستاذ عامر السكيني', headers, matrix)], { type: 'application/vnd.ms-excel;charset=utf-8' }) };
      return { __isBlob: true, blob: new Blob([buildHtmlTableReport('كشف الدرجات الرسمي', 'نسخة قابلة للطباعة أو الحفظ كـ PDF', headers, matrix)], { type: 'text/html;charset=utf-8' }) };
    }
    if (path === '/api/reports/export') {
      const fmt = params.get('format') || 'xlsx';
      const rt = params.get('report_type') || 'students';
      const headers = ['الاسم / العنوان', 'التفاصيل', 'القيمة / الحالة'];
      const matrix = rt === 'students'
        ? d.users.filter((u) => u.role === 'student').map((u) => [u.full_name, (getUserObj(u.id) || {}).grade_name || '', (getUserObj(u.id) || {}).student_code || ''])
        : d.lectures.map((l) => [l.title, l.status, l.views_count || 0]);
      if (fmt === 'xlsx') return { __isBlob: true, blob: new Blob([buildSpreadsheetXml(`تقرير: ${rt}`, headers, matrix)], { type: 'application/vnd.ms-excel;charset=utf-8' }) };
      return { __isBlob: true, blob: new Blob([buildHtmlTableReport(`تقرير: ${rt}`, 'منصة الأستاذ عامر السكيني التعليمية الذكية', headers, matrix)], { type: 'text/html;charset=utf-8' }) };
    }
    if (path === '/api/schedules/export') {
      const headers = ['اليوم', 'من', 'إلى', 'المادة', 'القاعة'];
      const matrix = d.weekly_schedules.map((s) => [s.day_of_week, s.start_time, s.end_time, (d.subjects.find((x) => x.id === s.subject_id) || {}).name || '', s.room_or_link]);
      return { __isBlob: true, blob: new Blob([buildHtmlTableReport('الجدول الأسبوعي', 'منصة الأستاذ عامر السكيني', headers, matrix)], { type: 'text/html;charset=utf-8' }) };
    }

    // Exams & Homework
    if (path === '/api/exams' && method === 'GET') {
      const gid = params.get('grade_id');
      return { ok: true, exams: d.exams.filter((e) => !gid || e.grade_id === Number(gid)).map((e) => Object.assign({}, e, { subject_name: (d.subjects.find((s) => s.id === e.subject_id) || {}).name || '', grade_name: (d.grades.find((g) => g.id === e.grade_id) || {}).name || '', questions_count: d.exam_questions.filter((q) => q.exam_id === e.id).length, attempts_count: d.exam_attempts.filter((a) => a.exam_id === e.id).length })) };
    }
    const mEx = path.match(/^\/api\/exams\/(\d+)$/);
    if (mEx) {
      const eid = Number(mEx[1]);
      const ex = d.exams.find((x) => x.id === eid);
      return { ok: true, exam: Object.assign({}, ex, { questions: d.exam_questions.filter((q) => q.exam_id === eid).map((q) => Object.assign({}, q, { options: JSON.parse(q.options_json || '[]') })) }) };
    }
    const mExSub = path.match(/^\/api\/exams\/(\d+)\/submit$/);
    if (mExSub && method === 'POST') {
      const eid = Number(mExSub[1]);
      const qs = d.exam_questions.filter((q) => q.exam_id === eid);
      let score = 0, max = 0;
      for (const q of qs) {
        max += Number(q.marks || 0);
        if (q.question_type !== 'written' && String((body.answers || {})[String(q.id)] || '').trim() === String(q.correct_answer || '').trim()) score += Number(q.marks || 0);
      }
      const pct = max ? Math.round((score / max) * 100) : 0;
      return { ok: true, auto_score: score, max_score: max, percentage: pct, grading_status: qs.some((q) => q.question_type === 'written') ? 'pending_manual' : 'graded' };
    }
    if (path === '/api/homework') return { ok: true, homework: d.homework.map((h) => Object.assign({}, h, { subject_name: (d.subjects.find((s) => s.id === h.subject_id) || {}).name || '', submissions_count: d.homework_submissions.filter((s) => s.homework_id === h.id).length })) };

    // AI Assistant & Universal Search (Strict Grade-Isolated RAG across all 486 chunks!)
    if (path === '/api/ai/actions') return { ok: true, actions: [
      { mode: 'explain', label: 'اشرح لي الدرس' }, { mode: 'summarize', label: 'لخّص لي المحاضرة' },
      { mode: 'solve', label: 'حل السؤال' }, { mode: 'example', label: 'أعطني مثالاً' },
      { mode: 'generate_questions', label: 'أنشئ أسئلة امتحانية' }, { mode: 'quiz_me', label: 'اختبر معلوماتي' },
      { mode: 'correct_answer', label: 'صحح إجابتي' }, { mode: 'explain_mistakes', label: 'وضح أخطائي' },
      { mode: 'create_review', label: 'أنشئ مراجعة' }, { mode: 'ministerial_points', label: 'استخرج أهم النقاط الوزارية' },
    ] };
    const searchMinisterialBank = (rawQ, maxItems = 10) => {
      const bank = window.MINISTERIAL_BANK;
      if (!bank) return [];
      const tokens = normAr(rawQ).split(/\s+/).filter((t) => t.length >= 2);
      if (!tokens.length) return [];
      const hits = [];
      Object.values(bank).forEach((g) => {
        (g.subjects || []).forEach((s) => {
          (s.questions || []).forEach((item) => {
            const hay = normAr(`${g.title} ${s.name} ${item.year} ${item.round} ${item.q} ${item.a}`);
            let score = 0;
            tokens.forEach((tk) => { if (hay.includes(tk)) score += 1; });
            if (score > 0) {
              hits.push({
                score,
                title: `${s.name} — ${g.title} (${item.year} ${item.round})`,
                heading: `${s.name} — وزاري ${item.year} (${item.round})`,
                subject_name: s.name,
                grade_name: g.title,
                year: item.year,
                round: item.round,
                question: item.q,
                answer: item.a,
                snippet: `س: ${item.q}\nج: ${item.a}`,
                source_title: `بنك الأسئلة الوزارية (${g.title} — ${s.name})`
              });
            }
          });
        });
      });
      hits.sort((a, b) => b.score - a.score || b.year - a.year);
      return hits.slice(0, maxItems);
    };
    if (path === '/api/search/universal') {
      const q = params.get('q') || '';
      const gid = params.get('grade_id') ? Number(params.get('grade_id')) : null;
      const rags = ragRetrieve(q, gid, null, 8);
      const qn = normAr(q);
      const vids = d.video_transcripts.filter((t) => normAr(`${t.chapter_title} ${t.transcript_text}`).includes(qn.split(' ')[0] || qn)).slice(0, 8).map((t) => Object.assign({}, t, { timestamp_formatted: fmtSec(t.start_sec), lecture_title: (d.lectures.find((l) => l.id === t.lecture_id) || {}).title || '', snippet: t.transcript_text.slice(0, 200) }));
      const mins = searchMinisterialBank(q, 12);
      return { ok: true, query: q, expanded_query: qn, total_results: rags.length + vids.length + mins.length, videos: vids, curriculum_passages: rags, exams_and_ministerial: mins };
    }
    const trySolveMath = (raw) => {
      const cleaned = raw.replace(/[×xX]/g, '*').replace(/÷/g, '/').replace(/[^\d+\-*/().^\s]/g, '').trim();
      if (!cleaned || !/[\d]/.test(cleaned) || !/[+\-*/^]/.test(cleaned)) return null;
      if (!/^[\d+\-*/().^\s]+$/.test(cleaned)) return null;
      try {
        const expr = cleaned.replace(/\^/g, '**');
        const val = Function(`"use strict"; return (${expr});`)();
        if (typeof val === 'number' && Number.isFinite(val)) {
          return { expr: cleaned, value: Math.round(val * 1e6) / 1e6 };
        }
      } catch {}
      return null;
    };
    const wikiAnswerAr = async (rawQ) => {
      const qClean = rawQ.replace(/(ما هو|ما هي|اشرح|عرف|عرّف|كيف|متى|من هو|لماذا|علل|اذكر|\?|؟)/g, ' ').replace(/\s+/g, ' ').trim();
      if (qClean.length < 2) return null;
      try {
        const sUrl = `https://ar.wikipedia.org/w/api.php?action=query&list=search&srsearch=${encodeURIComponent(qClean)}&srlimit=2&format=json&origin=*`;
        const sr = await fetch(sUrl).then((r) => r.ok ? r.json() : null).catch(() => null);
        const top = sr && sr.query && sr.query.search && sr.query.search[0];
        if (!top) return null;
        const eUrl = `https://ar.wikipedia.org/api/rest_v1/page/summary/${encodeURIComponent(top.title)}`;
        const sum = await fetch(eUrl).then((r) => r.ok ? r.json() : null).catch(() => null);
        if (sum && sum.extract) {
          return { title: sum.title || top.title, extract: sum.extract, url: (sum.content_urls && sum.content_urls.desktop && sum.content_urls.desktop.page) || '' };
        }
        return null;
      } catch {
        return null;
      }
    };
    const callConnectedAiModel = async (question, gName, contextText) => {
      const cfg = typeof window.getAiModelConfig === 'function' ? window.getAiModelConfig() : {};
      if (!cfg || !cfg.apiKey) return null;
      const sysPrompt = `أنت مدرس عراقي ذكي خبير في مناهج الثالث المتوسط والسادس الإعدادي وجميع المواد الدراسية. أجب بالعربية الفصحى الواضحة والمفصلة مع خطوات الحل والأمثلة. الصف الدراسي: ${gName}.${contextText ? '\nمعلومات مساعدة من المنصة:\n' + contextText : ''}`;
      try {
        if ((cfg.provider || 'gemini') === 'gemini') {
          const model = cfg.model || 'gemini-2.0-flash';
          const url = `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(model)}:generateContent?key=${encodeURIComponent(cfg.apiKey)}`;
          const r = await fetch(url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              contents: [{ role: 'user', parts: [{ text: `${sysPrompt}\n\nسؤال الطالب: ${question}` }] }]
            })
          });
          if (!r.ok) return null;
          const j = await r.json();
          return (j.candidates && j.candidates[0] && j.candidates[0].content && j.candidates[0].content.parts && j.candidates[0].content.parts[0] && j.candidates[0].content.parts[0].text) || null;
        }
        const defaultUrl = cfg.provider === 'openrouter'
          ? 'https://openrouter.ai/api/v1/chat/completions'
          : 'https://api.openai.com/v1/chat/completions';
        const url = cfg.baseUrl || defaultUrl;
        const model = cfg.model || (cfg.provider === 'openrouter' ? 'openai/gpt-4o-mini' : 'gpt-4o-mini');
        const r = await fetch(url, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${cfg.apiKey}` },
          body: JSON.stringify({
            model,
            messages: [
              { role: 'system', content: sysPrompt },
              { role: 'user', content: question }
            ]
          })
        });
        if (!r.ok) return null;
        const j = await r.json();
        return (j.choices && j.choices[0] && j.choices[0].message && j.choices[0].message.content) || null;
      } catch {
        return null;
      }
    };
    if (path === '/api/ai/ask' && method === 'POST') {
      const q = String(body.question || '');
      const gid = Number(body.grade_id || (actor && actor.grade_id) || 10);
      const gName = (d.grades.find((g) => g.id === gid) || {}).name || 'الصف الدراسي';
      const cits = ragRetrieve(q, gid, body.subject_id ? Number(body.subject_id) : null, 5);
      const mins = searchMinisterialBank(q, 4);
      const ctxText = cits.slice(0, 2).map((c) => `${c.heading}: ${c.snippet}`).concat(mins.slice(0, 2).map((m) => `${m.title}\nس: ${m.question}\nج: ${m.answer}`)).join('\n\n');
      const liveAi = await callConnectedAiModel(q, gName, ctxText);
      const mathHit = trySolveMath(q);
      let wikiHit = null;
      if (!liveAi && cits.length === 0 && mins.length === 0 && !mathHit) {
        wikiHit = await wikiAnswerAr(q);
      }
      const grounded = !!liveAi || cits.length > 0 || mins.length > 0 || !!mathHit || !!wikiHit;
      const parts = [];
      if (liveAi) {
        parts.push(`✦ **إجابة النموذج الذكي المتصل:**\n\n${liveAi}`);
      }
      if (mathHit) {
        parts.push(`🧮 **حل المسألة الرياضية مباشرة:**\n- العملية: \`${mathHit.expr}\`\n- **الناتج:** **${mathHit.value}**`);
      }
      if (cits.length > 0 && !liveAi) {
        parts.push(`✅ **إجابة مستندة إلى مصادر المنصة المعتمدة — الصف: ${gName}**\n\n` + cits.slice(0, 3).map((c, i) => `${i + 1}. **${c.heading}** (${c.source_title}${c.page_number ? ' — ص ' + c.page_number : ''}):\n   ${c.snippet}`).join('\n\n'));
      }
      if (mins.length > 0) {
        parts.push(`📚 **من بنك الأسئلة الوزارية والأجوبة النموذجية (جميع المواد):**\n\n` + mins.slice(0, 3).map((m, i) => `${i + 1}. **${m.title}**\n   - **السؤال:** ${m.question}\n   - **الجواب النموذجي:** ${m.answer}`).join('\n\n'));
      }
      if (wikiHit) {
        parts.push(`🌐 **إجابة معرفية فورية (موسوعة ويكيبيديا العربية):**\n**${wikiHit.title}**\n${wikiHit.extract}`);
      }
      const ans = grounded
        ? parts.join('\n\n')
        : `ℹ️ لم يُعثر على مقطع مطابق مباشرة في مكتبة **${gName}** أو الإنترنت. جرّب كتابة كلمة مفتاحية أوضح (مثل: قانون أوم، الاستفهام، التكامل، الميزان الصرفي، هيس، فاراداي، الكلية، الميثان، أو مسألة رياضية مثل 12*5+8).`;
      const allCits = cits.concat(mins);
      if (wikiHit) allCits.push({ heading: wikiHit.title, source_title: 'ويكيبيديا العربية', snippet: wikiHit.extract });
      const convId = body.conversation_id || Date.now();
      let conv = d.ai_conversations.find((c) => c.id === convId);
      if (!conv) {
        conv = { id: convId, user_id: actor ? actor.id : 0, title: q.slice(0, 50), updated_at: new Date().toISOString() };
        d.ai_conversations.unshift(conv);
      }
      const msgId = Date.now() + 1;
      d.ai_messages.push({ id: Date.now(), conversation_id: convId, user_id: actor ? actor.id : 0, role: 'user', content: q, citations: [] });
      d.ai_messages.push({ id: msgId, conversation_id: convId, user_id: actor ? actor.id : 0, role: 'assistant', content: ans, citations: allCits, is_grounded: grounded ? 1 : 0, is_favorite: 0 });
      saveDb();
      return { ok: true, conversation_id: convId, message_id: msgId, grade_name: gName, answer: ans, citations: allCits, is_grounded: grounded };
    }
    if (path === '/api/ai/conversations') return { ok: true, conversations: d.ai_conversations.filter((c) => !actor || c.user_id === actor.id) };
    const mConv = path.match(/^\/api\/ai\/conversations\/(\d+)$/);
    if (mConv) {
      const cid = Number(mConv[1]);
      if (method === 'DELETE') { d.ai_conversations = d.ai_conversations.filter((c) => c.id !== cid); saveDb(); return { ok: true }; }
      return { ok: true, messages: d.ai_messages.filter((m) => m.conversation_id === cid) };
    }
    if (path === '/api/ai/exam-assistant/analyze') return { ok: true, attempts_analyzed: 1, topic_mastery: [{ topic: 'الفاعل وعلامات الرفع', correct: 3, total: 4, mastery_percent: 75 }], weak_topics: [], revision_plan: ['استمر بمراجعة المقاطع المصورة والاختبارات الأسبوعية لرفع الإتقان إلى 100%.'] };
    if (path === '/api/ai/admin/overview') return { ok: true, settings: d.ai_settings, stats: { total_sources: d.ai_sources.length, total_chunks: d.rag_chunks.length, total_questions: d.ai_messages.filter((m) => m.role === 'user').length, total_cost_usd: 0 }, sources: d.ai_sources.map((s) => Object.assign({}, s, { grade_name: (d.grades.find((g) => g.id === s.grade_id) || {}).name || '', subject_name: (d.subjects.find((sub) => sub.id === s.subject_id) || {}).name || '' })) };

    // Enterprise Views
    if (path === '/api/parent/children') return { ok: true, children: d.parent_student_links.filter((l) => !actor || l.parent_id === actor.id).map((l) => Object.assign({}, getUserObj(l.student_id), { relation: l.relation })) };
    const mPOv = path.match(/^\/api\/parent\/child\/(\d+)\/overview$/);
    if (mPOv) {
      const sid = Number(mPOv[1]);
      return { ok: true, student: getUserObj(sid), grades: buildGradesRows(new URLSearchParams({ student_id: sid }), null), completion: { completed_lectures: 1, total_lectures: 5, percent: 20 }, homework_submissions: d.homework_submissions.filter((h) => h.student_id === sid) };
    }
    if (path === '/api/schedules') return { ok: true, schedules: d.weekly_schedules.map((s) => Object.assign({}, s, { subject_name: (d.subjects.find((x) => x.id === s.subject_id) || {}).name || '', grade_name: (d.grades.find((x) => x.id === s.grade_id) || {}).name || '', teacher_name: (d.users.find((x) => x.id === s.teacher_id) || {}).full_name || '' })) };
    if (path === '/api/live') return { ok: true, sessions: d.live_sessions.map((s) => Object.assign({}, s, { stream_url: './media/al_fail_part1.mp4', subject_name: (d.subjects.find((x) => x.id === s.subject_id) || {}).name || '', teacher_name: (d.users.find((x) => x.id === s.teacher_id) || {}).full_name || '', attendance_count: 1, questions_count: d.live_questions.filter((q) => q.session_id === s.id).length })) };
    if (path.match(/^\/api\/live\/\d+\/join$/)) return { ok: true, questions: d.live_questions };
    if (path === '/api/leaderboard') return { ok: true, leaderboard: d.users.filter((u) => u.role === 'student').map((u) => { const st = getUserObj(u.id); const gs = d.grade_records.filter((g) => g.student_id === u.id); const avg = gs.length ? (gs.reduce((a, b) => a + Number(b.final_score || 0), 0) / gs.length).toFixed(1) : 0; return { id: u.id, full_name: u.full_name, grade_name: st.grade_name, points: st.points || 0, avg_score: avg }; }).sort((a, b) => Number(b.avg_score) - Number(a.avg_score)) };
    if (path === '/api/certificates') return { ok: true, certificates: d.certificates.map((c) => Object.assign({}, c, { student_name: (getUserObj(c.student_id) || {}).full_name || '' })) };
    if (path === '/api/subscriptions') return { ok: true, subscriptions: d.subscriptions, payments: d.payments.map((p) => Object.assign({}, p, { student_name: (getUserObj(p.student_id) || {}).full_name || '' })) };
    if (path === '/api/notifications') return { ok: true, notifications: d.notifications };
    if (path === '/api/questions') return { ok: true, questions: d.student_questions };
    if (path === '/api/admin/backups') return { ok: true, backups: [] };
    if (path === '/api/sync/batch') return { ok: true, synced_progress_count: (body.watch_progress || []).length, processed_ai_questions_count: (body.queued_ai_questions || []).length };

    return { ok: true };
  }

  return { request, resolveMediaUrl, makeQrDataUrl };
})();
