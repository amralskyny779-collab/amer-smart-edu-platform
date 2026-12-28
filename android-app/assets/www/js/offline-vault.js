/* True Offline Vault using IndexedDB + WebCrypto AES-GCM 256-bit Encryption
   Supports: Chunked Video/PDF Download, Quality Selection, Pause & Resume,
   Disk Storage Usage, TTL Expiration, Local Search Index, Offline AI Queue, Sync */
window.OfflineVault = (function () {
  const DB_NAME = 'amer_offline_vault_v1';
  const DB_VER = 1;
  const CHUNK_SIZE = 512 * 1024; // 512 KB encrypted chunks
  let dbPromise = null;
  const activeControllers = {}; // key -> { paused: bool, abortCtrl: AbortController }
  const liveProgress = {}; // key -> { percent, downloaded, total, status }

  function openDb() {
    if (dbPromise) return dbPromise;
    dbPromise = new Promise((resolve, reject) => {
      const req = indexedDB.open(DB_NAME, DB_VER);
      req.onupgradeneeded = (e) => {
        const db = e.target.result;
        if (!db.objectStoreNames.contains('encrypted_chunks')) {
          db.createObjectStore('encrypted_chunks', { keyPath: 'id' });
        }
        if (!db.objectStoreNames.contains('downloads_meta')) {
          db.createObjectStore('downloads_meta', { keyPath: 'key' });
        }
        if (!db.objectStoreNames.contains('watch_progress')) {
          db.createObjectStore('watch_progress', { keyPath: 'lecture_id' });
        }
        if (!db.objectStoreNames.contains('local_search_index')) {
          db.createObjectStore('local_search_index', { keyPath: 'key' });
        }
        if (!db.objectStoreNames.contains('offline_ai_cache')) {
          db.createObjectStore('offline_ai_cache', { keyPath: 'id', autoIncrement: true });
        }
        if (!db.objectStoreNames.contains('sync_queue')) {
          db.createObjectStore('sync_queue', { keyPath: 'id', autoIncrement: true });
        }
      };
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error);
    });
    return dbPromise;
  }

  async function idbOp(storeName, mode, fn) {
    const db = await openDb();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(storeName, mode);
      const store = tx.objectStore(storeName);
      const req = fn(store);
      if (req && typeof req.onsuccess !== 'undefined') {
        req.onsuccess = () => resolve(req.result);
        req.onerror = () => reject(req.error);
      } else {
        tx.oncomplete = () => resolve(true);
        tx.onerror = () => reject(tx.error);
      }
    });
  }

  async function deriveAesKey() {
    const secretSeed = (window.AppState.user ? `user-${window.AppState.user.id}` : 'amer-local-guest') + '|amer-edu-vault-2027';
    const enc = new TextEncoder();
    const keyMaterial = await crypto.subtle.importKey('raw', enc.encode(secretSeed), 'PBKDF2', false, ['deriveKey']);
    return crypto.subtle.deriveKey(
      { name: 'PBKDF2', salt: enc.encode('amer-skyny-salt-v1'), iterations: 100000, hash: 'SHA-256' },
      keyMaterial,
      { name: 'AES-GCM', length: 256 },
      false,
      ['encrypt', 'decrypt']
    );
  }

  async function encryptBytes(uint8) {
    const key = await deriveAesKey();
    const iv = crypto.getRandomValues(new Uint8Array(12));
    const cipher = await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, key, uint8);
    return { iv: Array.from(iv), data: cipher };
  }

  async function decryptBytes(ivArr, cipherBuf) {
    const key = await deriveAesKey();
    const plain = await crypto.subtle.decrypt({ name: 'AES-GCM', iv: new Uint8Array(ivArr) }, key, cipherBuf);
    return new Uint8Array(plain);
  }

  async function downloadResource({ key, lectureId, videoId, fileId, title, subjectName, url, quality, mimeType, summary, ttlDays = 30, onProgress }) {
    if (!url) throw new Error('رابط الملف غير متوفر');
    const existing = await idbOp('downloads_meta', 'readonly', (s) => s.get(key));
    let startByte = existing && existing.status === 'paused' ? existing.downloadedBytes : 0;
    let chunkIdx = existing && existing.status === 'paused' ? existing.chunkCount : 0;
    let totalBytes = existing ? existing.totalBytes : 0;

    const ctrl = new AbortController();
    activeControllers[key] = { paused: false, abortCtrl: ctrl };
    const expiresAt = Date.now() + ttlDays * 24 * 60 * 60 * 1000;

    try {
      // Determine total size first using Range 0-0
      const headers = {};
      if (window.AppState.token) headers['Authorization'] = 'Bearer ' + window.AppState.token;
      if (startByte > 0) headers['Range'] = `bytes=${startByte}-`;

      const resp = await fetch(`${url}${url.includes('?') ? '&' : '?'}download=1&quality=${encodeURIComponent(quality || '720p')}`, {
        headers,
        signal: ctrl.signal,
      });
      if (!resp.ok) throw new Error(`تعذر بدء التحميل (${resp.status})`);

      const cr = resp.headers.get('content-range');
      if (cr && cr.includes('/')) {
        totalBytes = parseInt(cr.split('/')[1], 10) || totalBytes;
      } else {
        totalBytes = (parseInt(resp.headers.get('content-length') || '0', 10) || 0) + startByte;
      }

      const reader = resp.body.getReader();
      let pending = [];
      let pendingLen = 0;

      const flushChunk = async () => {
        if (pendingLen === 0) return;
        const merged = new Uint8Array(pendingLen);
        let offset = 0;
        for (const p of pending) {
          merged.set(p, offset);
          offset += p.byteLength;
        }
        pending = [];
        pendingLen = 0;
        const encObj = await encryptBytes(merged);
        await idbOp('encrypted_chunks', 'readwrite', (s) =>
          s.put({ id: `${key}#${chunkIdx}`, key, idx: chunkIdx, iv: encObj.iv, data: encObj.data })
        );
        chunkIdx++;
      };

      while (true) {
        if (activeControllers[key]?.paused) {
          await flushChunk();
          const metaPaused = {
            key, lectureId, videoId, fileId, title, subjectName, url, quality: quality || '720p',
            mimeType: mimeType || 'video/mp4', downloadedBytes: startByte, totalBytes, chunkCount: chunkIdx,
            status: 'paused', encrypted: true, expiresAt, updatedAt: Date.now(),
          };
          await idbOp('downloads_meta', 'readwrite', (s) => s.put(metaPaused));
          liveProgress[key] = { percent: totalBytes ? Math.round((startByte / totalBytes) * 100) : 0, status: 'paused' };
          if (onProgress) onProgress(liveProgress[key]);
          reader.cancel();
          return metaPaused;
        }

        const { done, value } = await reader.read();
        if (done) break;
        pending.push(value);
        pendingLen += value.byteLength;
        startByte += value.byteLength;
        if (pendingLen >= CHUNK_SIZE) {
          await flushChunk();
          const metaProg = {
            key, lectureId, videoId, fileId, title, subjectName, url, quality: quality || '720p',
            mimeType: mimeType || 'video/mp4', downloadedBytes: startByte, totalBytes, chunkCount: chunkIdx,
            status: 'downloading', encrypted: true, expiresAt, updatedAt: Date.now(),
          };
          await idbOp('downloads_meta', 'readwrite', (s) => s.put(metaProg));
        }
        const pct = totalBytes ? Math.min(100, Math.round((startByte / totalBytes) * 100)) : 50;
        liveProgress[key] = { percent: pct, downloaded: startByte, total: totalBytes, status: 'downloading' };
        if (onProgress) onProgress(liveProgress[key]);
      }

      await flushChunk();
      const metaDone = {
        key, lectureId, videoId, fileId, title, subjectName, url, quality: quality || '720p',
        mimeType: mimeType || 'video/mp4', downloadedBytes: startByte, totalBytes: totalBytes || startByte,
        chunkCount: chunkIdx, status: 'completed', encrypted: true, expiresAt, updatedAt: Date.now(),
      };
      await idbOp('downloads_meta', 'readwrite', (s) => s.put(metaDone));
      await idbOp('local_search_index', 'readwrite', (s) => s.put({ key, lectureId, title, subjectName, summary: summary || '' }));
      liveProgress[key] = { percent: 100, downloaded: startByte, total: totalBytes || startByte, status: 'completed' };
      if (onProgress) onProgress(liveProgress[key]);
      showToast(`تم تنزيل وتشفير «${title}» للمشاهدة دون إنترنت`);
      return metaDone;
    } catch (err) {
      if (err.name === 'AbortError' || activeControllers[key]?.paused) {
        return { status: 'paused' };
      }
      throw err;
    } finally {
      delete activeControllers[key];
    }
  }

  function pauseDownload(key) {
    if (activeControllers[key]) {
      activeControllers[key].paused = true;
      showToast('تم إيقاف التحميل مؤقتاً — يمكنك استكماله لاحقاً');
    }
  }

  async function listDownloads() {
    const items = (await idbOp('downloads_meta', 'readonly', (s) => s.getAll())) || [];
    const now = Date.now();
    return items.map((it) => Object.assign({}, it, { isExpired: it.expiresAt && it.expiresAt < now }));
  }

  async function getDecryptedBlobUrl(key) {
    const meta = await idbOp('downloads_meta', 'readonly', (s) => s.get(key));
    if (!meta || meta.status !== 'completed') throw new Error('الملف غير مكتمل التحميل');
    if (meta.expiresAt && meta.expiresAt < Date.now()) throw new Error('انتهت صلاحية هذا التنزيل المحلي. يرجى تجديد الاشتراك وإعادة التحميل.');

    const parts = [];
    for (let i = 0; i < meta.chunkCount; i++) {
      const rec = await idbOp('encrypted_chunks', 'readonly', (s) => s.get(`${key}#${i}`));
      if (!rec) throw new Error('جزء مشفّر مفقود من التخزين المحلي');
      parts.push(await decryptBytes(rec.iv, rec.data));
    }
    const blob = new Blob(parts, { type: meta.mimeType || 'video/mp4' });
    return { url: URL.createObjectURL(blob), meta };
  }

  async function deleteDownload(key) {
    const meta = await idbOp('downloads_meta', 'readonly', (s) => s.get(key));
    if (meta) {
      for (let i = 0; i < meta.chunkCount; i++) {
        await idbOp('encrypted_chunks', 'readwrite', (s) => s.delete(`${key}#${i}`));
      }
    }
    await idbOp('downloads_meta', 'readwrite', (s) => s.delete(key));
    await idbOp('local_search_index', 'readwrite', (s) => s.delete(key));
    showToast('تم حذف المحاضرة من التخزين المحلي بنجاح');
  }

  async function getStorageUsage() {
    const items = await listDownloads();
    const localUsed = items.reduce((acc, i) => acc + (i.downloadedBytes || 0), 0);
    let quota = 0;
    let usage = localUsed;
    if (navigator.storage && navigator.storage.estimate) {
      const est = await navigator.storage.estimate().catch(() => ({}));
      quota = est.quota || 0;
      usage = est.usage || localUsed;
    }
    return { localUsed, browserUsage: usage, quota };
  }

  async function saveWatchProgress(lectureId, videoId, lastPos, progressPct, completed) {
    const rec = { lecture_id: lectureId, video_id: videoId, last_position_sec: lastPos, progress_percent: progressPct, completed: completed ? 1 : 0, updated_at: Date.now() };
    await idbOp('watch_progress', 'readwrite', (s) => s.put(rec));
    if (navigator.onLine && window.AppState.token) {
      apiFetch('/api/watch-progress', { method: 'POST', body: rec }).catch(() => {});
    }
  }

  async function getWatchProgress(lectureId) {
    return idbOp('watch_progress', 'readonly', (s) => s.get(lectureId));
  }

  async function searchLocalIndex(query) {
    const all = (await idbOp('local_search_index', 'readonly', (s) => s.getAll())) || [];
    const q = (query || '').trim().toLowerCase();
    if (!q) return all;
    return all.filter((item) => `${item.title} ${item.subjectName} ${item.summary}`.toLowerCase().includes(q));
  }

  async function cacheAiAnswer(question, answer, citations) {
    await idbOp('offline_ai_cache', 'readwrite', (s) => s.add({ question, answer, citations, createdAt: Date.now() }));
  }

  async function listCachedAiAnswers() {
    return (await idbOp('offline_ai_cache', 'readonly', (s) => s.getAll())) || [];
  }

  async function queueOfflineAiQuestion(question, gradeId, subjectId, actionMode) {
    await idbOp('sync_queue', 'readwrite', (s) => s.add({ type: 'ai_question', question, grade_id: gradeId, subject_id: subjectId, action_mode: actionMode || 'ask', createdAt: Date.now() }));
    showToast('أنت غير متصل — تم حفظ سؤالك وسيُرسل تلقائياً عند عودة الإنترنت');
  }

  async function syncNow() {
    if (!navigator.onLine || !window.AppState.token) return { ok: false, offline: true };
    const progressRows = (await idbOp('watch_progress', 'readonly', (s) => s.getAll())) || [];
    const queueRows = (await idbOp('sync_queue', 'readonly', (s) => s.getAll())) || [];
    const aiQs = queueRows.filter((q) => q.type === 'ai_question');
    if (progressRows.length === 0 && aiQs.length === 0) {
      return { ok: true, synced_progress_count: 0, processed_ai_questions_count: 0 };
    }
    const res = await apiFetch('/api/sync/batch', {
      method: 'POST',
      body: { watch_progress: progressRows, queued_ai_questions: aiQs },
    });
    if (res.ok && aiQs.length > 0) {
      for (const q of aiQs) {
        await idbOp('sync_queue', 'readwrite', (s) => s.delete(q.id));
      }
      for (const ans of res.ai_answers || []) {
        await cacheAiAnswer(ans.question || 'سؤال مؤجل', ans.answer, ans.citations || []);
      }
    }
    return res;
  }

  window.addEventListener('online', () => {
    syncNow().then((r) => {
      if (r && (r.synced_progress_count > 0 || r.processed_ai_questions_count > 0)) {
        showToast(`تمت مزامنة ${r.synced_progress_count} تقدم مشاهدة و ${r.processed_ai_questions_count} سؤال محفوظ.`);
      }
    }).catch(() => {});
  });

  return {
    downloadResource,
    pauseDownload,
    listDownloads,
    getDecryptedBlobUrl,
    deleteDownload,
    getStorageUsage,
    saveWatchProgress,
    getWatchProgress,
    searchLocalIndex,
    cacheAiAnswer,
    listCachedAiAnswers,
    queueOfflineAiQuestion,
    syncNow,
    liveProgress,
  };
})();
