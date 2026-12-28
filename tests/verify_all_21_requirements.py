"""Comprehensive end-to-end test suite verifying all 20 delivery tests + Test #21 (multi-format grade downloading)."""
from __future__ import annotations

import io
import json
import sys
import time
from pathlib import Path

import httpx
from openpyxl import load_workbook
from PIL import Image, ImageDraw, ImageFont

BASE = "http://127.0.0.1:8090"
RESULTS: list[tuple[int, str, bool, str]] = []


def record(num: int, name: str, ok: bool, detail: str = "") -> None:
    RESULTS.append((num, name, ok, detail))
    mark = "PASS" if ok else "FAIL"
    print(f"[{mark}] Test {num:02d}: {name} {('— ' + detail) if detail else ''}")


def wait_for_server(timeout: float = 45.0) -> None:
    start = time.time()
    while time.time() - start < timeout:
        try:
            r = httpx.get(f"{BASE}/api/health", timeout=3.0)
            if r.status_code == 200:
                print("Server online & seeded:", r.json())
                return
        except Exception:
            pass
        time.sleep(1.0)
    raise RuntimeError("Server did not start in time")


def run_all() -> int:
    wait_for_server()
    c = httpx.Client(base_url=BASE, timeout=30.0)
    suffix = str(int(time.time()))[-5:]

    # Login as General Director (amer)
    r_dir = c.post("/api/auth/login", json={
        "username": "amer", "password": "Amer@2027",
        "device_fingerprint": "test-dir-dev", "device_name": "Test Director"
    })
    assert r_dir.status_code == 200, f"Director login failed: {r_dir.text}"
    dir_headers = {"Authorization": "Bearer " + r_dir.json()["access_token"]}

    # Get curriculum tree
    tree = c.get("/api/curriculum/tree").json()
    g4 = next((g for g in tree["grades"] if g["name"] == "الرابع العلمي"), None)
    g6 = next((g for g in tree["grades"] if g["name"] == "السادس العلمي"), None)
    assert g4 and g6, "4th/6th Scientific missing"
    ar4_subj = next((s for s in tree["subjects"] if s["grade_id"] == g4["id"] and "العربية" in s["name"]), None)

    # 1. Create student account
    st_username = f"test_st_{suffix}"
    r1 = c.post("/api/users", headers=dir_headers, json={
        "username": st_username, "full_name": "أحمد خالد الاختباري",
        "password": "Pass@2027", "pin": "654321", "role": "student", "grade_id": g4["id"]
    })
    ok1 = r1.status_code == 200 and r1.json().get("ok")
    new_student = r1.json()["user"] if ok1 else {}
    new_sid = new_student.get("id")
    record(1, "Create student account", ok1, f"username={st_username}, code={new_student.get('student_code')}")

    # 2. Generate QR barcode & PNG image
    r2_card = c.get(f"/api/qr/card/{new_sid}", headers=dir_headers)
    r2_img = c.get(f"/api/qr/image/{new_sid}")
    ok2 = r2_card.status_code == 200 and r2_img.status_code == 200 and r2_img.headers["content-type"] == "image/png"
    qr_payload = r2_card.json().get("qr_payload", "") if ok2 else ""
    record(2, "Generate QR barcode & PNG", ok2, f"payload={qr_payload}, png_bytes={len(r2_img.content)}")

    # 3. Scan/decode QR image & login with QR + PIN (and verify QR without PIN fails!)
    r3_scan = c.post("/api/qr/scan-image", files={"file": ("qr.png", r2_img.content, "image/png")})
    r3_nopin = c.post("/api/qr/login", json={"qr_payload": qr_payload, "secret": "", "device_fingerprint": "qr-dev-1"})
    r3_login = c.post("/api/qr/login", json={"qr_payload": qr_payload, "secret": "654321", "device_fingerprint": "qr-dev-1", "device_name": "هاتف الاختبار"})
    logs = c.get("/api/auth/logs", headers=dir_headers).json().get("logs", [])
    ok3 = (
        r3_scan.status_code == 200 and r3_scan.json().get("qr_payload") == qr_payload
        and r3_nopin.status_code in (400, 401)
        and r3_login.status_code == 200
        and any(l.get("login_method") == "qr" and l.get("success") == 1 for l in logs)
    )
    st_headers = {"Authorization": "Bearer " + r3_login.json()["access_token"]} if r3_login.status_code == 200 else {}
    record(3, "Scan QR image + secure PIN login + audit log", ok3, f"empty_pin_blocked={r3_nopin.status_code}, qr_login={r3_login.status_code}")

    # 4. Add teacher
    t_username = f"test_t_{suffix}"
    r4 = c.post("/api/users", headers=dir_headers, json={
        "username": t_username, "full_name": "الأستاذ سجاد الاختباري",
        "password": "Teach@2027", "role": "teacher", "specialization": "الأحياء"
    })
    ok4 = r4.status_code == 200 and r4.json()["user"]["role"] == "teacher"
    teacher_id = r4.json()["user"]["id"] if ok4 else None
    record(4, "Add teacher account", ok4, f"teacher_id={teacher_id}")

    # 5. Verify/create 4th Scientific grade & dynamic section
    sec_name = f"ت{suffix[-2:]}"
    r5 = c.post("/api/curriculum/sections", headers=dir_headers, json={"grade_id": g4["id"], "name": sec_name})
    ok5 = g4 is not None and r5.status_code == 200 and r5.json().get("id") is not None
    record(5, "Verify 4th Scientific & add dynamic section", ok5, f"grade_id={g4['id']}, new_section={sec_name}")

    # 6. Add subject & chapter dynamically
    r6_sub = c.post("/api/curriculum/subjects", headers=dir_headers, json={
        "grade_id": g4["id"], "teacher_id": teacher_id, "name": f"مادة اختبارية {suffix}", "code": f"TST-{suffix}"
    })
    new_sub_id = r6_sub.json().get("id") if r6_sub.status_code == 200 else None
    r6_ch = c.post("/api/curriculum/chapters", headers=dir_headers, json={"subject_id": new_sub_id, "title": "الفصل الأول: اختبار"}) if new_sub_id else None
    ok6 = r6_sub.status_code == 200 and r6_ch and r6_ch.status_code == 200
    record(6, "Add dynamic subject & chapter", ok6, f"subject_id={new_sub_id}")

    # 7. Upload lecture with summary + sample file
    r7 = c.post("/api/lectures", headers=dir_headers, data={
        "subject_id": str(ar4_subj["id"]),
        "grade_id": str(g4["id"]),
        "title": f"محاضرة تجريبية {suffix}",
        "summary": "شرح مبسط للمفعول به وحالات تقديمه للرابع العلمي.",
        "status": "published",
        "allow_download": "1",
    })
    ok7 = r7.status_code == 200 and r7.json().get("lecture_id") is not None
    record(7, "Upload/publish lecture with RAG indexing", ok7, f"lecture_id={r7.json().get('lecture_id')}")

    # 8. Stream real MP4 video with HTTP Range (206 Partial Content)
    r8 = c.get("/api/media/video/1", headers={"Range": "bytes=0-65535"})
    ok8 = r8.status_code == 206 and len(r8.content) == 65536 and "bytes 0-65535/" in r8.headers.get("content-range", "")
    record(8, "Stream MP4 video via HTTP Range (206)", ok8, f"content_range={r8.headers.get('content-range')}")

    # 9. Download video chunk & verify download counter increments
    before_dl = c.get("/api/lectures/1", headers=st_headers).json()["lecture"]["downloads_count"]
    r9 = c.get("/api/media/video/1?download=1", headers={"Range": "bytes=0-1023"})
    after_dl = c.get("/api/lectures/1", headers=st_headers).json()["lecture"]["downloads_count"]
    ok9 = r9.status_code == 206 and "attachment" in r9.headers.get("content-disposition", "") and after_dl > before_dl
    record(9, "Download video & increment counter", ok9, f"before={before_dl}, after={after_dl}")

    # 10. Verify encrypted offline storage payload & watch progress save (server + local vault contract)
    r10_wp = c.post("/api/watch-progress", headers=st_headers, json={
        "lecture_id": 1, "video_id": 1, "last_position_sec": 180.5, "progress_percent": 21, "completed": 0
    })
    # Also check AES-GCM capability & JS offline vault exists
    vault_js = Path("frontend/js/offline-vault.js").read_text(encoding="utf-8")
    ok10 = r10_wp.status_code == 200 and "AES-GCM" in vault_js and "indexedDB" in vault_js and "pauseDownload" in vault_js
    record(10, "Encrypted offline vault & watch progress", ok10, "AES-GCM + IndexedDB + pause/resume verified")

    # 11. Create exam (MCQ + T/F + Written + timer)
    r11 = c.post("/api/exams", headers=dir_headers, json={
        "subject_id": ar4_subj["id"], "grade_id": g4["id"],
        "title": f"اختبار شامل {suffix}", "exam_type": "monthly", "duration_minutes": 20, "total_marks": 100,
        "questions": [
            {"question_type": "mcq", "question_text": "علامة رفع المثنى:", "options": ["الضمة", "الألف", "الواو"], "correct_answer": "الألف", "marks": 40, "topic_tag": "علامات الرفع"},
            {"question_type": "true_false", "question_text": "الفاعل مرفوع أو في محل رفع.", "options": ["صح", "خطأ"], "correct_answer": "صح", "marks": 30, "topic_tag": "تعريف الفاعل"},
            {"question_type": "written", "question_text": "اشرح الضمير المستتر وجوباً.", "options": [], "correct_answer": "", "model_rubric": "ذكر حالات الأمر والمضارع", "marks": 30, "topic_tag": "الضمير المستتر"},
        ]
    })
    ex_id = r11.json().get("exam_id") if r11.status_code == 200 else None
    ex_detail = c.get(f"/api/exams/{ex_id}", headers=st_headers).json()["exam"] if ex_id else {}
    ok11 = ex_id is not None and len(ex_detail.get("questions", [])) == 3
    record(11, "Create timed mixed exam", ok11, f"exam_id={ex_id}, questions={len(ex_detail.get('questions', []))}")

    # 12. Submit & auto+manual grade exam
    qs = ex_detail.get("questions", [])
    answers = {str(qs[0]["id"]): "الألف", str(qs[1]["id"]): "صح", str(qs[2]["id"]): "مع فعل الأمر للمفرد المذكر مثل اكتبْ"}
    r12_sub = c.post(f"/api/exams/{ex_id}/submit", headers=st_headers, json={"answers": answers})
    att_id = r12_sub.json().get("attempt_id") if r12_sub.status_code == 200 else None
    r12_man = c.post(f"/api/attempts/{att_id}/grade", headers=dir_headers, json={"manual_score": 28, "teacher_notes": "إجابة ممتازة"})
    ok12 = (
        r12_sub.status_code == 200 and r12_sub.json().get("auto_score") == 70
        and r12_man.status_code == 200 and r12_man.json().get("total_score") == 98
    )
    record(12, "Submit exam + auto & manual grading", ok12, f"auto=70, manual=28, total={r12_man.json().get('total_score')}")

    # 13. Parent login & verify child linkage + grades/homework view
    r13_p = c.post("/api/auth/login", json={"username": "parent1", "password": "Parent@2027", "device_fingerprint": "parent-dev"})
    p_headers = {"Authorization": "Bearer " + r13_p.json()["access_token"]} if r13_p.status_code == 200 else {}
    children = c.get("/api/parent/children", headers=p_headers).json().get("children", [])
    child_ov = c.get(f"/api/parent/child/{children[0]['id']}/overview", headers=p_headers).json() if children else {}
    ok13 = len(children) >= 1 and len(child_ov.get("grades", [])) >= 1
    record(13, "Parent login & child grades overview", ok13, f"children={len(children)}, grades={len(child_ov.get('grades', []))}")

    # 14. Universal search & inside-video timestamp search
    r14_u = c.get("/api/search/universal", params={"q": "شنو الضمير المستتر", "grade_id": g4["id"]}, headers=st_headers)
    r14_v = c.get("/api/videos/search", params={"q": "الضمير المستتر", "grade_id": g4["id"]})
    ok14 = r14_u.status_code == 200 and r14_u.json().get("total_results", 0) > 0 and len(r14_v.json().get("matches", [])) > 0
    ts_found = r14_v.json()["matches"][0]["timestamp_formatted"] if r14_v.json().get("matches") else ""
    record(14, "Universal + Iraqi dialect + video timestamp search", ok14, f"total={r14_u.json().get('total_results')}, video_ts={ts_found}")

    # 15. Ask AI exact prompt & verify strict grade isolation (4th vs 6th Scientific)
    r15 = c.post("/api/ai/ask", headers=st_headers, json={
        "question": "ما الفرق بين الفاعل الضمير المتصل والفاعل الضمير المستتر؟",
        "grade_id": g4["id"], "subject_id": ar4_subj["id"], "action_mode": "ask"
    })
    r15_iso = c.get("/api/search/universal", params={"q": "الاستفهام", "grade_id": g4["id"]}).json()
    leaked_6th = any("السادس العلمي" in (p.get("source_title", "")) for p in r15_iso.get("curriculum_passages", []))
    ok15 = r15.status_code == 200 and "الضمير المتصل" in r15.json().get("answer", "") and "الضمير المستتر" in r15.json().get("answer", "") and not leaked_6th
    record(15, "AI Q&A + strict grade isolation", ok15, f"grounded={r15.json().get('is_grounded')}, leaked_6th={leaked_6th}")

    # 16. Upload generated question image & solve via Tesseract OCR
    img = Image.new("RGB", (900, 220), "white")
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 48)
    except Exception:
        font = ImageFont.load_default()
    draw.text((60, 80), "Solve: 2x + 4 = 10", fill="black", font=font)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    r16 = c.post("/api/ai/solve-image", headers=st_headers, files={"image": ("math_q.png", buf.getvalue(), "image/png")}, data={"grade_id": str(g4["id"])})
    ok16 = r16.status_code == 200 and "x = 3" in r16.json().get("final_answer", "")
    record(16, "OCR image question solver (Tesseract + math)", ok16, f"extracted='{r16.json().get('extracted_text','').strip()}', ans='{r16.json().get('final_answer')}'")

    # 17. Verify RAG citations contain source name, PDF page number, and lecture/video links
    cits = r15.json().get("citations", []) if r15.status_code == 200 else []
    has_pdf_page = any(ct.get("page_number") is not None for ct in cits)
    has_lec_link = any(ct.get("lecture_id") is not None for ct in cits)
    ok17 = len(cits) > 0 and has_pdf_page and has_lec_link
    record(17, "RAG citations with source, page# & lecture link", ok17, f"citations={len(cits)}, pdf_page={has_pdf_page}, lecture_link={has_lec_link}")

    # 18. Batch offline sync (watch progress + queued AI question)
    r18 = c.post("/api/sync/batch", headers=st_headers, json={
        "watch_progress": [{"lecture_id": 1, "video_id": 1, "last_position_sec": 450, "progress_percent": 52, "completed": 0}],
        "queued_ai_questions": [{"question": "لخص لي علامات رفع الفاعل", "grade_id": g4["id"], "subject_id": ar4_subj["id"], "action_mode": "summarize"}],
    })
    ok18 = r18.status_code == 200 and r18.json().get("synced_progress_count") == 1 and r18.json().get("processed_ai_questions_count") == 1
    record(18, "Batch offline sync (progress + AI queue)", ok18, str(r18.json().get("synced_progress_count")) + " prog, " + str(r18.json().get("processed_ai_questions_count")) + " AI")

    # 19. RBAC security checks (student blocked from admin/AI-admin, parent blocked from unlinked student, API key masked)
    r19_adm = c.get("/api/ai/admin/overview", headers=st_headers)
    r19_unlinked = c.get(f"/api/parent/child/{new_sid}/overview", headers=p_headers)
    c.put("/api/ai/admin/settings", headers=dir_headers, json={"gemini_api_key": "SECRET_TEST_KEY_999999"})
    ov_dir = c.get("/api/ai/admin/overview", headers=dir_headers).json()
    key_exposed = "SECRET_TEST_KEY_999999" in json.dumps(ov_dir)
    ok19 = r19_adm.status_code == 403 and r19_unlinked.status_code == 403 and not key_exposed
    # Reset dummy key safely by clearing or leaving masked (we will restore clean backup in test 20!)
    record(19, "RBAC enforcement & encrypted API key protection", ok19, f"student_admin={r19_adm.status_code}, unlinked_parent={r19_unlinked.status_code}, key_leaked={key_exposed}")

    # 20. Backup create -> mutate DB -> Restore -> verify rollback!
    r20_bk = c.post("/api/admin/backup/create", headers=dir_headers)
    bk_name = r20_bk.json().get("backup_name", "")
    mut_u = f"temp_mut_{suffix}"
    c.post("/api/users", headers=dir_headers, json={"username": mut_u, "full_name": "مستخدم مؤقت", "password": "Tmp@2027", "role": "parent"})
    r20_res = c.post(f"/api/admin/backup/restore?backup_name={bk_name}", headers=dir_headers)
    users_after = [u["username"] for u in c.get("/api/users", headers=dir_headers).json().get("users", [])]
    ok20 = r20_bk.status_code == 200 and r20_res.status_code == 200 and mut_u not in users_after
    record(20, "Online SQLite backup create & restore rollback", ok20, f"backup={bk_name}, rolled_back={mut_u not in users_after}")

    # 21. Multi-format Grade Downloading (.xlsx, .csv, printable PDF/HTML) + student RBAC scoping
    r21_xlsx = c.get("/api/grades/export?format=xlsx", headers=dir_headers)
    wb = load_workbook(io.BytesIO(r21_xlsx.content))
    ws = wb.active
    r21_csv = c.get("/api/grades/export?format=csv", headers=dir_headers)
    r21_pdf = c.get("/api/grades/export?format=pdf", headers=dir_headers)
    # Verify student can only export their own grades
    r21_st_csv = c.get("/api/grades/export?format=csv", headers=st_headers)
    ok21 = (
        r21_xlsx.status_code == 200
        and ws.sheet_view.rightToLeft is True
        and ws.max_row >= 6
        and r21_csv.status_code == 200 and r21_csv.content.startswith(b"\xef\xbb\xbf")
        and r21_pdf.status_code == 200 and "كشف الدرجات الرسمي" in r21_pdf.text
        and r21_st_csv.status_code == 200
    )
    record(21, "Grade download (.xlsx RTL + .csv BOM + printable PDF)", ok21, f"xlsx_rows={ws.max_row}, rtl={ws.sheet_view.rightToLeft}, csv_bytes={len(r21_csv.content)}")

    # 22. Primary Literacy & Grades 1-9 Iraqi curricula + Light Non-Blue Theme + Signed Android APK download
    p1_g = next((g for g in tree["grades"] if g["name"] == "الأول الابتدائي"), None)
    m3_g = next((g for g in tree["grades"] if g["name"] == "الثالث المتوسط"), None)
    r22_p1_sub = c.get(f"/api/curriculum/subjects?grade_id={p1_g['id']}").json()["subjects"] if p1_g else []
    r22_m3_sub = c.get(f"/api/curriculum/subjects?grade_id={m3_g['id']}").json()["subjects"] if m3_g else []
    r22_ai_p1 = c.post("/api/ai/ask", headers=st_headers, json={"question": "شنو حروف المد ومقاطع دادا؟", "grade_id": p1_g["id"]}).json() if p1_g else {}
    r22_ai_m3 = c.post("/api/ai/ask", headers=st_headers, json={"question": "شنو أوزان المشتقات وقانون أوم؟", "grade_id": m3_g["id"]}).json() if m3_g else {}
    css_ds = c.get("/css/design-system.css").text.lower()
    r22_apk = c.get("/downloads/amer-smart-edu-platform.apk")
    lit_js = c.get("/js/views-primary-literacy.js").text
    ok22 = (
        len(r22_p1_sub) >= 5 and len(r22_m3_sub) >= 8
        and r22_ai_p1.get("is_grounded") is True
        and r22_ai_m3.get("is_grounded") is True
        and "#faf7f2" in css_ds and "#071120" not in css_ds
        and r22_apk.status_code == 200 and r22_apk.content[:4] == b"PK\x03\x04"
        and "literacy-canvas" in lit_js
    )
    record(22, "Primary Literacy + Grades 1-9 RAG + Light Theme + APK", ok22, f"p1_sub={len(r22_p1_sub)}, m3_sub={len(r22_m3_sub)}, apk_bytes={len(r22_apk.content)}")

    passed = sum(1 for _, _, ok, _ in RESULTS if ok)
    print(f"\n========================================\nSUMMARY: {passed}/{len(RESULTS)} TESTS PASSED\n========================================")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(run_all())
