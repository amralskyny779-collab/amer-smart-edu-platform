"""Arabic NLP normalization, Iraqi dialect understanding, and subject/intent detection."""
from __future__ import annotations

import re
import unicodedata

TASHKEEL_RE = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")
MULTISPACE_RE = re.compile(r"\s+")
NON_WORD_AR_RE = re.compile(r"[^\u0600-\u06FF0-9a-zA-Z\s]+")

IRAQI_DIALECT_MAP = [
    (r"\bشنو\b", "ما هو"),
    (r"\bشنهو\b", "ما هو"),
    (r"\bشلون\b", "كيف"),
    (r"\bشكم\b", "كم"),
    (r"\bشكد\b", "كم"),
    (r"\bوين\b", "اين"),
    (r"\bليش\b", "لماذا"),
    (r"\bانطيني\b", "اعطني"),
    (r"\bاطيني\b", "اعطني"),
    (r"\bنطيني\b", "اعطني"),
    (r"\bفرقلي\b", "الفرق بين"),
    (r"\bافرق\b", "الفرق"),
    (r"\bفهمني\b", "اشرح لي"),
    (r"\bوضحلي\b", "اشرح لي"),
    (r"\bاشرحلي\b", "اشرح لي"),
    (r"\bلخصلي\b", "ملخص"),
    (r"\bاعربلي\b", "اعراب"),
    (r"\bسويلي\b", "انشئ لي"),
    (r"\bطلعلي\b", "استخرج لي"),
    (r"\bوزاريات\b", "اسئلة وزارية"),
    (r"\bالوزاري\b", "الاسئلة الوزارية"),
    (r"\bهواي\b", "كثير"),
    (r"\bخوش\b", "جيد"),
    (r"\bدزلي\b", "اعطني"),
    (r"\bاريد\b", "اريد"),
    (r"\bعوف\b", "اترك"),
]

ARABIC_STOPWORDS = {
    "في", "من", "الى", "على", "عن", "مع", "هل", "ما", "هو", "هي", "هم",
    "هذا", "هذه", "ذلك", "تلك", "التي", "الذي", "الذين", "اللذان", "اللتان",
    "او", "ثم", "بل", "لكن", "ان", "أن", "كان", "يكون", "بين", "كل",
    "بعض", "كيف", "متى", "اين", "لماذا", "كم", "لي", "لك", "له", "لها",
    "اريد", "اعطني", "اشرح", "يا", "اي", "قد", "لا", "لم", "لن",
}

SUBJECT_KEYWORDS = {
    "اللغة العربية": [
        "فاعل", "مفعول", "مبتدا", "خبر", "ضمير", "متصل", "مستتر", "منفصل",
        "مصدر", "مؤول", "اعراب", "نحو", "قواعد", "ادب", "شعر", "قصيدة",
        "شاعر", "بلاغة", "تانيث", "فعل", "اسم", "حرف", "حال", "تمييز",
        "استثناء", "نفي", "توكيد", "استفهام", "مضارع", "ماضي", "امر",
        "ملزمة", "شاهد", "اية", "بيت", "ابيات", "تقويم اللسان", "مرفوع", "منصوب", "مجرور",
        "الضمة", "الالف", "الواو", "النون", "الاسماء الخمسة", "جمع المذكر", "المثنى",
        "امرؤ", "متنبي", "البحتري", "قواعد اللغة العربية", "الوحدة", "الفاعل",
    ],
    "الرياضيات": [
        "معادلة", "متباينة", "دالة", "اسس", "جذور", "لوغاريتم", "متجه",
        "متجهات", "مثلث", "زاوية", "جا", "جتا", "ظا", "sin", "cos", "tan",
        "احصاء", "هندسة", "مشتقة", "تكامل", "مصفوفة", "حساب", "جمع", "طرح",
        "ضرب", "قسمة", "مساحة", "محيط", "نقطة", "ميل", "مستقيم", "x", "y",
    ],
    "الفيزياء": [
        "سرعة", "تعجيل", "قوة", "نيوتن", "كتلة", "وزن", "شغل", "طاقة",
        "قدرة", "ضغط", "كثافة", "حرارة", "بصريات", "عدسة", "مراة", "انكسار",
        "انعكاس", "كهرباء", "تيار", "فولتية", "مقاومة", "مغناطيس", "اوم",
        "موجة", "تردد", "فوتون", "ذرة", "جول", "واط",
    ],
    "الكيمياء": [
        "ذرة", "جزيء", "مول", "كتلة مولية", "تفاعل", "معادلة كيميائية", "عنصر",
        "مركب", "حامض", "قاعدة", "ملح", "ph", "اكسدة", "اختزال", "غاز",
        "ضغط الغاز", "عضوية", "الكين", "الكان", "الكترون", "مدار",
    ],
    "الأحياء": [
        "خلية", "نبات", "حيوان", "تكيف", "بيئة", "وراثة", "dna", "دم", "قلب",
        "جهاز تنفسي", "جهاز عصبي", "بناء ضوئي", "تكاثر", "كائن", "تصنيف",
    ],
    "اللغة الإنكليزية": [
        "english", "grammar", "present", "past", "passive", "verb", "noun",
        "adjective", "unit", "story", "vocabulary", "tense", "انكليزي",
    ],
    "التربية الإسلامية": [
        "سورة", "اية", "حديث", "نبي", "قران", "تجويد", "ادغام", "اظهار",
        "اقلاب", "اخفاء", "احكام التلاوة", "عقيدة", "صلاة", "زكاة", "صوم",
    ],
}


def normalize_arabic(text: str, expand_dialect: bool = True) -> str:
    if not text:
        return ""
    # Convert Arabic presentation forms (common in extracted PDFs) to logical standard Unicode
    s = unicodedata.normalize("NFKC", text)
    s = TASHKEEL_RE.sub("", s)
    s = s.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ٱ", "ا")
    s = s.replace("ى", "ي").replace("ؤ", "ء").replace("ئ", "ء")
    s = s.replace("ة", "ه")
    # Convert Arabic-Indic digits to Western ASCII digits for unified search
    s = s.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
    if expand_dialect:
        for pat, rep in IRAQI_DIALECT_MAP:
            s = re.sub(pat, rep, s)
    s = NON_WORD_AR_RE.sub(" ", s)
    s = MULTISPACE_RE.sub(" ", s).strip().lower()
    return s


def expand_iraqi_query(text: str) -> str:
    if not text:
        return ""
    s = unicodedata.normalize("NFKC", text)
    for pat, rep in IRAQI_DIALECT_MAP:
        s = re.sub(pat, rep, s)
    return s


def extract_search_tokens(text: str) -> list[str]:
    norm = normalize_arabic(text, expand_dialect=True)
    raw_tokens = [t for t in norm.split() if len(t) >= 2 and t not in ARABIC_STOPWORDS]
    expanded = []
    seen = set()
    for t in raw_tokens:
        if t not in seen:
            seen.add(t)
            expanded.append(t)
        # Lightweight Arabic prefix stemming (ال، و، ب، ل، ك، ف)
        stripped = t
        if stripped.startswith(("وال", "بال", "كال", "فال")) and len(stripped) > 4:
            stripped = stripped[3:]
        elif stripped.startswith(("ال", "لل")) and len(stripped) > 3:
            stripped = stripped[2:]
        if stripped != t and len(stripped) >= 2 and stripped not in seen:
            seen.add(stripped)
            expanded.append(stripped)
    return expanded


def is_probably_reversed_arabic(text: str) -> bool:
    """Heuristic for PDF pages where Arabic glyphs were stored in visual LTR order."""
    if not text:
        return False
    arabic_words = re.findall(r"[\u0621-\u064A]{3,}", text)
    if len(arabic_words) < 6:
        return False
    # Words ending with 'لا' (reversed 'ال') are a classic visual-order indicator
    reversed_markers = sum(1 for w in arabic_words if w.endswith(("لا", "ةم", "ةي")))
    normal_markers = sum(1 for w in arabic_words if w.startswith("ال"))
    return reversed_markers > normal_markers + 2


def fix_pdf_page_text(text: str) -> str:
    if not text:
        return ""
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("\x00", "")
    lines_out = []
    for raw_line in text.splitlines():
        line = MULTISPACE_RE.sub(" ", raw_line).strip()
        if not line:
            continue
        if is_probably_reversed_arabic(line):
            # Reverse Arabic tokens/line carefully while keeping ASCII numbers intact
            line = re.sub(
                r"[\u0600-\u06FF\s]+",
                lambda m: m.group(0)[::-1],
                line,
            )
            line = " ".join(reversed(line.split()))
        lines_out.append(line)
    return "\n".join(lines_out)


def detect_subject_name(query: str, available_subjects: list[str] | None = None) -> str:
    norm = normalize_arabic(query)
    if not norm:
        return "اللغة العربية"
    best_subj = ""
    best_score = 0
    for subj, kws in SUBJECT_KEYWORDS.items():
        if available_subjects and subj not in available_subjects:
            continue
        score = 0
        for kw in kws:
            nkw = normalize_arabic(kw, expand_dialect=False)
            if nkw and nkw in norm:
                score += 2 if " " in nkw else 1
        if score > best_score:
            best_score = score
            best_subj = subj
    if best_subj:
        return best_subj
    # Fallback: check direct subject name mention
    if available_subjects:
        for subj in available_subjects:
            if normalize_arabic(subj, expand_dialect=False) in norm:
                return subj
    return "اللغة العربية"


def format_timestamp(seconds: float | int | None) -> str:
    if seconds is None:
        return "00:00"
    sec = max(0, int(round(float(seconds))))
    m, s = divmod(sec, 60)
    h, m = divmod(m, 60)
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"
