/* ==========================================================================
   بنك الأسئلة الوزارية — الثالث المتوسط والسادس الإعدادي (العراق)
   كل مادة في خانة مستقلة مع بحث فوري وتصفية حسب السنة والدور وإظهار الأجوبة النموذجية
   ========================================================================== */

(function () {
  const MINISTERIAL_DATA = window.MINISTERIAL_BANK = {
    grade3: {
      id: 'grade3',
      title: 'الثالث المتوسط',
      badge: 'امتحانات وزارية',
      subjects: [
        {
          id: 'islamic',
          name: 'التربية الإسلامية',
          icon: '☪',
          questions: [
            { year: 2025, round: 'دور أول', q: 'اكتب ما تحفظ من سورة الرحمن من قوله تعالى (الرَّحْمَنُ * عَلَّمَ الْقُرْآنَ) إلى قوله (بِحُسْبَانٍ) مع بيان المعنى العام.', a: 'الرَّحْمَنُ * عَلَّمَ الْقُرْآنَ * خَلَقَ الْإِنسَانَ * عَلَّمَهُ الْبَيَانَ * الشَّمْسُ وَالْقَمَرُ بِحُسْبَانٍ. وتدور الآيات حول نعم الله الكبرى على الإنسان من تعليم القرآن والخلق وتنظيم الكون.' },
            { year: 2024, round: 'دور أول', q: 'ما هي شروط وجوب الحج؟ وما المقصود بـ (الميقات المكاني)؟', a: 'الشروط: الإسلام، البلوغ، العقل، الحرية، الاستطاعة المادية والبدنية وأمن الطريق. الميقات المكاني: الأماكن التي حددها النبي ﷺ ليحرم منها الحاج أو المعتمر.' },
            { year: 2024, round: 'دور ثاني', q: 'عرّف المد المتصل والمد المنفصل ومقدار كل منهما مع مثال.', a: 'المد المتصل: اجتماع حرف المد والهمزة في كلمة واحدة (مثل: السماء، وجاء) ويمد 4-5 حركات وجوباً. المد المنفصل: حرف المد في آخر كلمة والهمزة في أول الكلمة التي تليها (مثل: يا أيها) ويمد 4-5 حركات جوازاً.' },
            { year: 2023, round: 'دور أول', q: 'اذكر خمسة من حقوق الجار في الإسلام كما ورد في الحديث النبوي الشريف.', a: 'إعانته عند الحاجة، عيادته عند المرض، مواساته عند المصيبة، تهنئته عند الفرح، ستر عيوبه وكفّ الأذى عنه.' },
            { year: 2022, round: 'دور أول', q: 'ما أهمية الأخوة الإسلامية وكيف تتحقق؟', a: 'توحّد الصف وتنشر المحبة والتعاون وتزيل الأحقاد، وتتحقق بالتناصر في الحق والتواضع وإفشاء السلام والتسامح.' }
          ]
        },
        {
          id: 'arabic',
          name: 'اللغة العربية',
          icon: 'ض',
          questions: [
            { year: 2025, round: 'دور أول', q: 'هات الميزان الصرفي للكلمات الآتية: (قِ، عِ، سِرْ، اسْتَغْفَرَ، بَعْثَرَ).', a: 'قِ: عِ، عِ: عِ، سِرْ: فِلْ، اسْتَغْفَرَ: اسْتَفْعَلَ، بَعْثَرَ: فَعْلَلَ.' },
            { year: 2024, round: 'دور أول', q: 'ما الفرق بين اسم الفاعل واسم المفعول من الفعل غير الثلاثي مع مثال لكل منهما؟', a: 'اسم الفاعل: إبدال حرف المضارعة ميماً مضمومة وكسر ما قبل الآخر (مُستخرِج). اسم المفعول: إبدال حرف المضارعة ميماً مضمومة وفتح ما قبل الآخر (مُستخرَج).' },
            { year: 2024, round: 'دور ثاني', q: 'اذكر أبواب الأفعال الثلاثية الستة مع مثال لكل باب.', a: '1) فتح ضم: نصرَ ينصُرُ. 2) فتح كسر: ضربَ يضرِبُ. 3) فتحتان: فتحَ يفتَحُ. 4) كسر فتح: فرحَ يفرَحُ. 5) ضم ضم: كرُمَ يكرُمُ. 6) كسرتان: حسِبَ يحسِبُ.' },
            { year: 2023, round: 'دور أول', q: 'من الشاعر الذي عُرف بـ (شاعر العرب الأكبر)؟ وما عنوان قصيدته المقررة؟', a: 'محمد مهدي الجواهري، وقصيدته المقررة: (يا دجلة الخير).' },
            { year: 2022, round: 'دور أول', q: 'عرّف الصفة المشبهة واذكر ثلاثة أوزان لها من الباب الرابع.', a: 'اسم مشتق من فعل ثلاثي لازم يدل على صفة ثابتة في الموصوف. من أوزانها: أَفْعَل/فَعْلَاء (أحمر/حمراء)، فَعْلَان/فَعْلَى (عطشان/عطشى)، فَعِل (فَرِح).' }
          ]
        },
        {
          id: 'english',
          name: 'اللغة الإنكليزية',
          icon: 'A',
          questions: [
            { year: 2025, round: 'دور أول', q: 'Do as required: (1) She (play) tennis yesterday. [Correct] (2) Ali is fast. [Make it negative]', a: '(1) She played tennis yesterday. (2) Ali is not (isn\'t) fast.' },
            { year: 2024, round: 'دور أول', q: 'Choose: I haven\'t seen him (since / for) 2020. / He was driving fast (when / while) the police stopped him.', a: 'since 2020. / when the police stopped him.' },
            { year: 2024, round: 'دور ثاني', q: 'Define a doctor using: (helps sick people).', a: 'A doctor is someone who helps sick people.' },
            { year: 2023, round: 'دور أول', q: 'Write the opposite of: (fast, safe, old, expensive, happy).', a: 'slow, dangerous, young/new, cheap, sad/unhappy.' },
            { year: 2022, round: 'دور أول', q: 'Make a suggestion to your friend to go to the cinema. (Use: Let\'s)', a: 'Let\'s go to the cinema.' }
          ]
        },
        {
          id: 'math',
          name: 'الرياضيات',
          icon: '∑',
          questions: [
            { year: 2025, round: 'دور أول', q: 'جد مجموعة حل المعادلة بطريقة التجربة: x² - 7x + 12 = 0.', a: '(x - 3)(x - 4) = 0 ⇒ x = 3 أو x = 4. مجموعة الحل S = {3, 4}.' },
            { year: 2024, round: 'دور أول', q: 'بسّط المقدار الجبري: (x² - 9) / (x² + 5x + 6).', a: 'البسط (x-3)(x+3) والمقام (x+2)(x+3). بعد الاختصار: (x - 3) / (x + 2).' },
            { year: 2024, round: 'دور ثاني', q: 'جد الحد العاشر من المتتابعة الحسابية التي حدها الأول a = 3 وأساسها d = 5.', a: 'Un = a + (n - 1)d ⇒ U10 = 3 + (9)(5) = 3 + 45 = 48.' },
            { year: 2023, round: 'دور أول', q: 'جد ميل المستقيم المار بالنقطتين A(2, 3) و B(5, 9).', a: 'm = (y2 - y1) / (x2 - x1) = (9 - 3) / (5 - 2) = 6 / 3 = 2.' },
            { year: 2022, round: 'دور أول', q: 'استخدم قانون المميز Δ لمعرفة نوع جذري المعادلة: x² + 4x + 4 = 0.', a: 'Δ = b² - 4ac = 16 - 16 = 0 ⇒ للمعادلة جذران حقيقيان متساويان.' }
          ]
        },
        {
          id: 'physics',
          name: 'الفيزياء',
          icon: '⚡',
          questions: [
            { year: 2025, round: 'دور أول', q: 'ما نص قانون أوم؟ وما الصيغة الرياضية له؟', a: 'يتناسب فرق الجهد الكهربائي بين طرفي موصل تناسباً طردياً مع التيار المار فيه بثبوت درجة الحرارة: V = I × R.' },
            { year: 2024, round: 'دور أول', q: 'ثلاث مقاومات (6Ω, 3Ω, 2Ω) ربطت على التوازي مع بطارية 12V. احسب المقاومة المكافئة والتيار الكلي.', a: '1/Req = 1/6 + 1/3 + 1/2 = 1 ⇒ Req = 1Ω. التيار الكلي I = V / Req = 12 / 1 = 12A.' },
            { year: 2024, round: 'دور ثاني', q: 'اذكر العوامل التي يعتمد عليها مقدار مقاومة الموصل.', a: 'طول الموصل (طردي)، مساحة مقطعه العرضي (عكسي)، نوع المادة، ودرجة الحرارة.' },
            { year: 2023, round: 'دور أول', q: 'ما الفرق بين ربط المقاومات على التوالي وربطها على التوازي من حيث التيار وفرق الجهد؟', a: 'في التوالي: التيار متساوٍ وفرق الجهد يتوزع. في التوازي: فرق الجهد متساوٍ والتيار يتوزع.' },
            { year: 2022, round: 'دور أول', q: 'علل: تصنع أسلاك التوصيل الكهربائي من النحاس؟', a: 'لأن مقاومته النوعية صغيرة وموصل للتيار الكهربائي بشكل ممتاز وكلفته مناسبة.' }
          ]
        },
        {
          id: 'chemistry',
          name: 'الكيمياء',
          icon: '⚗',
          questions: [
            { year: 2025, round: 'دور أول', q: 'ما الترتيب الإلكتروني لذرة الصوديوم (11Na)؟ وما رمز لويس لها؟', a: '1s² 2s² 2p⁶ 3s¹. الغلاف الأخير يحوي إلكتروناً واحداً لذا رمز لويس نقطة واحدة: Na•' },
            { year: 2024, round: 'دور أول', q: 'اذكر أهم خواص غاز الميثان (CH4) الفيزيائية والكيميائية.', a: 'غاز عديم اللون والرائحة، قليل الذوبان جداً في الماء، قابل للاشتعال ويكون لهباً أزرق غير مدخن مع الأوكسجين منتجاً CO2 و H2O وطاقة.' },
            { year: 2024, round: 'دور ثاني', q: 'ما المقصود بـ (الكلوريدات) و (الثرميت)؟', a: 'تفاعل الثرميت: تفاعل مسحوق الألمنيوم مع أوكسيد الحديد (III) بتسخين شديد فينتج حديد منصهر وأوكسيد الألمنيوم ويستخدم في لحيم السكك الحديدية.' },
            { year: 2023, round: 'دور أول', q: 'علل: يحفظ الصوديوم في النفط الأبيض (الكيروسين)؟', a: 'لأنه شديد الفعالية يتفاعل مع أوكسجين الهواء والرطوبة فيشتعل عند تعرضه للهواء.' },
            { year: 2022, round: 'دور أول', q: 'اكتب معادلة تحضير غاز الأستيلين (C2H2) في المختبر.', a: 'CaC2 + 2H2O → C2H2↑ + Ca(OH)2.' }
          ]
        },
        {
          id: 'biology',
          name: 'الأحياء',
          icon: '🧬',
          questions: [
            { year: 2025, round: 'دور أول', q: 'اذكر وظائف الكلية في الإنسان وما هي مكونات الجهاز البولي؟', a: 'تصفية الدم من الفضلات النيتروجينية والماء الزائد وتنظيم الأملاح. مكونات الجهاز البولي: الكليتان، الحالبان، المثانة، الإحليل.' },
            { year: 2024, round: 'دور أول', q: 'قارن بين الشرايين والأوردة من حيث سمك الجدار واتجاه الدم.', a: 'الشرايين: جدران سميكة ومرنة، تنقل الدم من القلب إلى الجسم. الأوردة: جدران رقيقة وتحوي صمامات، تنقل الدم من الجسم إلى القلب.' },
            { year: 2024, round: 'دور ثاني', q: 'ما المقصود بـ (الصفيحات الدموية) وما وظيفتها؟', a: 'أجسام صغيرة جداً خالية من النواة تساعد في تخثر الدم عند حدوث الجروح ومنع النزف.' },
            { year: 2023, round: 'دور أول', q: 'عدد أقسام الجهاز العصبي في الإنسان.', a: '1) الجهاز العصبي المركزي (الدماغ والحبل الشوكي). 2) الجهاز العصبي المحيطي. 3) الجهاز العصبي الذاتي.' },
            { year: 2022, round: 'دور أول', q: 'ما هي أهمية الهضم الميكانيكي والهضم الكيميائي في المعدة؟', a: 'الميكانيكي: سحق وخلط الطعام. الكيميائي: تحويل البروتينات إلى مواد أبسط بفعل إنزيم الببسين وحامض HCl.' }
          ]
        },
        {
          id: 'social',
          name: 'الاجتماعيات',
          icon: '🌍',
          questions: [
            { year: 2025, round: 'دور أول', q: 'اذكر أقسام سطح العراق الأربعة مع بيان نسبة كل منها تقريباً.', a: 'المنطقة الجبلية، المنطقة المتموجة، السهل الرسوبي، والهضبة الغربية.' },
            { year: 2024, round: 'دور أول', q: 'علل: يُعدّ السهل الرسوبي من أكثر مناطق العراق سكاناً؟', a: 'لانبساط سطحه، وخصوبة تربته، ووفرة المياه السطحية (دجلة والفرات)، وسهولة النقل والمواصلات.' },
            { year: 2023, round: 'دور أول', q: 'ما هي أبرز أسباب قيام ثورة العشرين في العراق عام 1920؟', a: 'الاحتلال البريطاني وسياسة الضرائب الثقيلة، ونفي القادة الوطنيين، وتطلع العراقيين للاستقلال والحرية.' },
            { year: 2022, round: 'دور أول', q: 'اذكر ثلاثة من روافد نهر دجلة في العراق.', a: 'الخابور، الزاب الكبير، الزاب الصغير، العظيم، ديالى.' }
          ]
        }
      ]
    },
    grade6: {
      id: 'grade6',
      title: 'السادس الإعدادي',
      badge: 'بكالوريا العراق',
      subjects: [
        {
          id: 'islamic',
          name: 'التربية الإسلامية',
          icon: '☪',
          questions: [
            { year: 2025, round: 'دور أول', q: 'اذكر ما تحفظ من سورة البقرة (آية الكرسي) مع شرح معنى (لا تأخذه سنة ولا نوم).', a: 'اللَّهُ لَا إِلَهَ إِلَّا هُوَ الْحَيُّ الْقَيُّومُ... المعنى: لا يصيب الله نعاس ولا نوم لأنه قائم على تدبير الكون في كل لحظة.' },
            { year: 2024, round: 'دور أول', q: 'بيّن حكم النون الساكنة والتنوين في الكلمات: (مِنْ بَعْدِ، أَنْعَمْتَ، مَنْ يَعْمَلْ، مِنْ رَبِّهِمْ).', a: 'مِنْ بَعْدِ: إقلاب. أَنْعَمْتَ: إظهار حلقي. مَنْ يَعْمَلْ: إدغام بغنة. مِنْ رَبِّهِمْ: إدغام بغير غنة.' },
            { year: 2024, round: 'دور ثاني', q: 'ما أسباب النهي عن الغيبة والنميمة في المجتمع الإسلامي؟', a: 'لأنها تزرع العداوة والبغضاء، وتهدم العلاقات الأسرية والاجتماعية، وتُفقد الثقة بين أفراد المجتمع.' },
            { year: 2023, round: 'دور أول', q: 'ما المقصود بـ (الإيثار) في القرآن الكريم؟ وهات مثلاً من قصة أصحاب الرسول ﷺ.', a: 'تفضيل الآخرين على النفس عند الحاجة؛ ومن أبرز أمثلته إيثار الأنصار للمهاجرين في المدينة المنورة.' }
          ]
        },
        {
          id: 'arabic',
          name: 'اللغة العربية',
          icon: 'ض',
          questions: [
            { year: 2025, round: 'دور أول', q: 'ما نوع الاستفهام في قوله تعالى: (هَلْ أَتَىٰ عَلَى الْإِنسَانِ حِينٌ مِّنَ الدَّهْرِ)؟ وما خصيصة الأداة؟', a: 'استفهام تصديقي (يجوز الإجابة عنه بنعم أو لا)؛ والأداة (هل) حرف استفهام لا محل له من الإعراب.' },
            { year: 2024, round: 'دور أول', q: 'وضّح الفرق بين (لا) النافية للجنس و(لا) المعترضة مع مثال لكل منهما.', a: 'لا النافية للجنس تنفي خبرها عن جنس اسمها وتعمل عمل إنّ (لا طالبَ علمٍ خائبٌ). لا المعترضة تتوسط بين الجار والمجرور أو الناصب والمنصوب أو المبتدأ والخبر ولا تعمل شيئاً.' },
            { year: 2024, round: 'دور ثاني', q: 'ما حكم تقديم الخبر على المبتدأ إذا كان في المبتدأ ضمير يعود على بعض الخبر؟', a: 'واجب التقديم، مثل: (في الدارِ صاحبُها).' },
            { year: 2023, round: 'دور أول', q: 'من هو مؤسس مدرسة الشعر الحر في العراق؟ وما عنوان قصيدته الشهيرة؟', a: 'نازك الملائكة (الكوليرا) وبدر شاكر السياب (هل كان حباً / أنشودة المطر).' },
            { year: 2022, round: 'دور أول', q: 'أعرب ما تحته خط: (لَئِنْ شَكَرْتُمْ لَأَزِيدَنَّكُمْ) — ما نوع اللام في (لأزيدنّكم)؟', a: 'اللام واقعة في جواب القسم (موطئة/مؤكدة)، والفعل المضارع مبني على الفتح لاتصاله بنون التوكيد الثقيلة.' }
          ]
        },
        {
          id: 'english',
          name: 'اللغة الإنكليزية',
          icon: 'A',
          questions: [
            { year: 2025, round: 'دور أول', q: 'Report the question: "Where do you live?" — He asked me ...', a: 'He asked me where I lived.' },
            { year: 2024, round: 'دور أول', q: 'Use "I wish" to express regret: You ate too much chocolate and now you feel sick.', a: 'I wish I hadn\'t eaten too much chocolate.' },
            { year: 2024, round: 'دور ثاني', q: 'Rewrite in the passive voice: "Someone stole my wallet yesterday."', a: 'My wallet was stolen yesterday.' },
            { year: 2023, round: 'دور أول', q: 'Choose: If I (had / have) enough money, I would buy a car.', a: 'had (Second Conditional).' },
            { year: 2022, round: 'دور أول', q: 'Complete with a relative pronoun: "The man ___ car was stolen called the police."', a: 'whose.' }
          ]
        },
        {
          id: 'math',
          name: 'الرياضيات',
          icon: '∑',
          questions: [
            { year: 2025, round: 'دور أول', q: 'جد قيمة (x, y ∈ R) التي تحقق المعادلة: (2x - y) + (x + y)i = 5 + 4i.', a: 'بمساواة الحقيقي والتخيلي: 2x - y = 5 و x + y = 4. بالجمع: 3x = 9 ⇒ x = 3، وبالتعويض: y = 1.' },
            { year: 2024, round: 'دور أول', q: 'احسب التكامل غير المحدد: ∫ (3x² + 4x - 5) dx.', a: 'x³ + 2x² - 5x + C.' },
            { year: 2024, round: 'دور ثاني', q: 'جد معادلة القطع المكافئ الذي بؤرته F(3, 0) ورأسه نقطة الأصل.', a: 'القطع سيني موجب (p = 3) ⇒ y² = 4px = 12x.' },
            { year: 2023, round: 'دور أول', q: 'استخدم مبرهنة ديموافر لإيجاد (1 + i)⁴.', a: 'r = √2, θ = π/4 ⇒ (√2)⁴ [cos(π) + i sin(π)] = 4(-1 + 0) = -4.' },
            { year: 2022, round: 'دور أول', q: 'جد المشتقة الأولى للدالة f(x) = e^(3x) + ln(x² + 1).', a: 'f\'(x) = 3e^(3x) + (2x) / (x² + 1).' }
          ]
        },
        {
          id: 'physics',
          name: 'الفيزياء',
          icon: '⚡',
          questions: [
            { year: 2025, round: 'دور أول', q: 'ما نص قانون فاراداي في الحث الكهرومغناطيسي؟', a: 'مقدار القوة الدافعة الكهربائية المحتثة في حلقة موصلة يتناسب طردياً مع المعدل الزمني لتغير الفيض المغناطيسي الذي يخترقها: E_ind = -N (ΔΦ_B / Δt).' },
            { year: 2024, round: 'دور أول', q: 'متسعتان (C1 = 6µF, C2 = 3µF) ربطتا على التوالي مع بطارية 12V. احسب السعة المكافئة والشحنة الكلية.', a: '1/Ceq = 1/6 + 1/3 = 1/2 ⇒ Ceq = 2µF. الشحنة الكلية Q = Ceq × V = 2 × 12 = 24µC.' },
            { year: 2024, round: 'دور ثاني', q: 'اذكر فرضيات أينشتاين في النظرية النسبية الخاصة.', a: '1) قوانين الفيزياء واحدة في جميع الأطر المرجعية القصورية. 2) سرعة الضوء في الفراغ ثابتة (c = 3×10⁸ m/s) ولا تعتمد على حركة المصدر أو الراصد.' },
            { year: 2023, round: 'دور أول', q: 'ما المقصود بالظاهرة الكهروضوئية وما المقصود بـ (دالة الشغل W)؟', a: 'انبعاث الإلكترونات من سطح معدن عند سقوط ضوء ذي تردد مؤثر. دالة الشغل: أقل طاقة يرتبط بها الإلكترون بالمعدن.' }
          ]
        },
        {
          id: 'chemistry',
          name: 'الكيمياء',
          icon: '⚗',
          questions: [
            { year: 2025, round: 'دور أول', q: 'ما نص قانون هيس (Hess\'s Law)؟ ولماذا يُستخدم؟', a: 'عند تحويل المتفاعلات إلى نواتج فإن التغير في الإنثالبي (ΔHr) هو نفسه سواء تم التفاعل بخطوة واحدة أو بسلسلة خطوات. ويستخدم لحساب انثالبي التفاعلات التي يصعب قياسها مباشرة.' },
            { year: 2024, round: 'دور أول', q: 'اكتب علاقة طاقة كبس الحرة (ΔG) ومتى يكون التفاعل تلقائياً عند جميع درجات الحرارة؟', a: 'ΔG = ΔH - TΔS. يكون تلقائياً دائماً عندما يكون التفاعل باعثاً للحرارة (ΔH < 0) وتزداد العشوائية (ΔS > 0).' },
            { year: 2024, round: 'دور ثاني', q: 'احسب pH لمحلول مائي تركيز أيون الهيدروجين فيه [H⁺] = 1 × 10⁻⁴ M.', a: 'pH = -log[H⁺] = -log(10⁻⁴) = 4 (محلول حامضي).' },
            { year: 2023, round: 'دور أول', q: 'اذكر قاعدة لوشاتليه وتأثير زيادة الضغط على نظام متزن غازي.', a: 'إذا أُثّر بمؤثر خارجي على نظام متزن فإن التفاعل ينحرف بالاتجاه الذي يقلل من تأثير المؤثر؛ زيادة الضغط تنحرف بالتفاعل نحو عدد المولات الغازية الأقل.' }
          ]
        },
        {
          id: 'biology',
          name: 'الأحياء',
          icon: '🧬',
          questions: [
            { year: 2025, round: 'دور أول', q: 'قارن بين الميتوكوندريا والبلاستيدات الخضر من حيث الوظيفة والوجود.', a: 'الميتوكوندريا: في الخلايا حقيقية النوى، مسؤولة عن التنفس الخلوي وإنتاج ATP. البلاستيدات الخضر: في الخلايا النباتية فقط، مسؤولة عن البناء الضوئي.' },
            { year: 2024, round: 'دور أول', q: 'ما أهمية (الطور البيني) في الانقسام الخلوي؟', a: 'يتم فيه مضاعفة جزيئات DNA، ومضاعفة الجسيم المركزي، وبناء البروتينات والأحماض النووية تمهيداً للانقسام.' },
            { year: 2024, round: 'دور ثاني', q: 'عرّف (الوراثة المندلية) وما نص قانون مندل الأول (قانون الانعزال)؟', a: 'العوامل الوراثية المزدوجة في الفرد تنعزل عن بعضها عند تكوين الأمشاج، ثم تعود لتزدوج عند الإخصاب.' },
            { year: 2023, round: 'دور أول', q: 'ما وظيفة الشبكة البلازمية الداخلية الخشنة؟', a: 'بناء البروتينات لاحتوائها على الرايبوسومات، ونقل المواد داخل الخلية.' }
          ]
        }
      ]
    }
  };

  let state = {
    grade: 'grade3',
    subject: 'all',
    year: 'all',
    query: '',
    revealed: {}
  };

  function getFilteredItems() {
    const g = MINISTERIAL_DATA[state.grade];
    if (!g) return [];
    const q = state.query.trim().toLowerCase();
    const out = [];
    g.subjects.forEach((subj) => {
      if (state.subject !== 'all' && subj.id !== state.subject) return;
      subj.questions.forEach((item, idx) => {
        if (state.year !== 'all' && String(item.year) !== String(state.year)) return;
        if (q) {
          const hay = `${subj.name} ${item.year} ${item.round} ${item.q} ${item.a}`.toLowerCase();
          if (!hay.includes(q)) return;
        }
        out.push({
          key: `${g.id}_${subj.id}_${idx}`,
          subjectId: subj.id,
          subjectName: subj.name,
          subjectIcon: subj.icon,
          ...item
        });
      });
    });
    return out;
  }

  function getAvailableYears(gradeKey) {
    const set = new Set();
    MINISTERIAL_DATA[gradeKey].subjects.forEach((s) => s.questions.forEach((q) => set.add(q.year)));
    return Array.from(set).sort((a, b) => b - a);
  }

  function renderBody(container) {
    const g = MINISTERIAL_DATA[state.grade];
    const years = getAvailableYears(state.grade);
    const items = getFilteredItems();

    container.innerHTML = `
      <div class="hero-banner">
        <div>
          <div class="flex items-center gap-2 mb-2">
            <span class="badge badge-gold">📚 بنك الأسئلة الوزارية</span>
            <span class="badge badge-emerald">${g.badge}</span>
          </div>
          <h1 style="font-size:24px;margin-bottom:6px;">الأسئلة الوزارية — الثالث المتوسط والسادس الإعدادي</h1>
          <p style="margin:0;color:var(--text-secondary);font-size:13.8px;">
            اختر المرحلة الدراسية ثم اضغط على خانة المادة، أو ابحث مباشرة في جميع المواد والسنوات مع إمكانية إظهار الأجوبة النموذجية.
          </p>
        </div>
        <img class="hero-crest" src="./assets/icon-192.png" alt="شعار المنصة" />
      </div>

      <div class="card mb-4">
        <div class="flex flex-wrap items-center justify-between gap-3 mb-3">
          <div class="flex flex-wrap gap-2">
            <button class="btn ${state.grade === 'grade3' ? 'btn-gold' : 'btn-outline'}" onclick="MinisterialViews.setGrade('grade3')">
              🎓 الثالث المتوسط (${MINISTERIAL_DATA.grade3.subjects.length} مواد)
            </button>
            <button class="btn ${state.grade === 'grade6' ? 'btn-gold' : 'btn-outline'}" onclick="MinisterialViews.setGrade('grade6')">
              🏅 السادس الإعدادي (${MINISTERIAL_DATA.grade6.subjects.length} مواد)
            </button>
          </div>
          <div class="flex flex-wrap items-center gap-2">
            <div class="text-muted" style="font-size:13px;font-weight:700;">
              النتائج المعروضة: <span style="color:var(--gold-text);">${items.length}</span> سؤال وزاري
            </div>
            <button class="btn btn-danger btn-sm" onclick="MinisterialViews.resetAllData()" title="تصفير البحث والفلاتر وإخفاء الأجوبة">
              ↺ تصفير البيانات
            </button>
          </div>
        </div>

        <div class="flex flex-wrap gap-2 mb-3">
          <input
            id="min-search-input"
            class="input"
            style="flex:1;min-width:220px;"
            type="search"
            value="${escapeHtml(state.query)}"
            placeholder="ابحث في الأسئلة الوزارية (مثال: قانون أوم، الاستفهام، التكامل، 2024)..."
            oninput="MinisterialViews.setQuery(this.value)"
          />
          <select class="select" style="min-width:140px;" onchange="MinisterialViews.setYear(this.value)">
            <option value="all" ${state.year === 'all' ? 'selected' : ''}>جميع السنوات</option>
            ${years.map((y) => `<option value="${y}" ${String(state.year) === String(y) ? 'selected' : ''}>سنة ${y}</option>`).join('')}
          </select>
          ${state.query || state.year !== 'all' || state.subject !== 'all'
            ? `<button class="btn btn-outline btn-sm" onclick="MinisterialViews.resetFilters()">مسح الفلاتر</button>`
            : ''}
        </div>

        <div style="font-size:12.5px;font-weight:800;color:var(--text-muted);margin-bottom:8px;">خانات السنوات الوزارية (كل سنة بأسئلتها كاملة):</div>
        <div class="flex flex-wrap gap-2 mb-3">
          <button
            class="btn btn-sm ${state.year === 'all' ? 'btn-emerald' : 'btn-outline'}"
            onclick="MinisterialViews.setYear('all')"
          >كل السنوات (${g.subjects.reduce((acc, s) => acc + s.questions.length, 0)})</button>
          ${years.map((y) => {
            const cnt = g.subjects.reduce((acc, s) => acc + s.questions.filter((q) => q.year === y).length, 0);
            return `<button
              class="btn btn-sm ${String(state.year) === String(y) ? 'btn-emerald' : 'btn-outline'}"
              onclick="MinisterialViews.setYear('${y}')"
            >سنة ${y} (${cnt})</button>`;
          }).join('')}
        </div>

        <div style="font-size:12.5px;font-weight:800;color:var(--text-muted);margin-bottom:8px;">خانات المواد (${g.title}):</div>
        <div class="grid-kpi" style="grid-template-columns:repeat(auto-fill, minmax(145px, 1fr));gap:8px;">
          <button
            class="card"
            style="padding:10px 12px;text-align:center;cursor:pointer;border:${state.subject === 'all' ? '2px solid var(--gold-500)' : '1px solid var(--border)'};background:${state.subject === 'all' ? 'rgba(201,154,46,0.12)' : 'var(--bg-card)'};"
            onclick="MinisterialViews.setSubject('all')"
          >
            <div style="font-size:18px;">📚</div>
            <div style="font-weight:800;font-size:13px;">جميع المواد</div>
          </button>
          ${g.subjects.map((s) => `
            <button
              class="card"
              style="padding:10px 12px;text-align:center;cursor:pointer;border:${state.subject === s.id ? '2px solid var(--gold-500)' : '1px solid var(--border)'};background:${state.subject === s.id ? 'rgba(201,154,46,0.12)' : 'var(--bg-card)'};"
              onclick="MinisterialViews.setSubject('${s.id}')"
            >
              <div style="font-size:18px;">${s.icon}</div>
              <div style="font-weight:800;font-size:13px;">${escapeHtml(s.name)}</div>
              <div style="font-size:11px;color:var(--text-muted);">${s.questions.length} أسئلة</div>
            </button>
          `).join('')}
        </div>
      </div>

      ${items.length === 0 ? `
        <div class="card text-center" style="padding:32px;">
          <div style="font-size:28px;margin-bottom:8px;">🔍</div>
          <div style="font-weight:800;margin-bottom:4px;">لا توجد أسئلة مطابقة لبحثك</div>
          <div class="text-muted" style="font-size:13px;">جرّب كلمات أخرى أو اختر «جميع المواد» و«جميع السنوات».</div>
        </div>
      ` : (() => {
        const byYear = {};
        items.forEach((it) => {
          const y = String(it.year);
          if (!byYear[y]) byYear[y] = [];
          byYear[y].push(it);
        });
        const sortedYears = Object.keys(byYear).sort((a, b) => Number(b) - Number(a));
        return `<div style="display:flex;flex-direction:column;gap:18px;">
          ${sortedYears.map((yr) => `
            <section style="display:flex;flex-direction:column;gap:10px;">
              <div class="card" style="padding:10px 16px;margin:0;border-right:5px solid var(--gold-500);background:linear-gradient(90deg,var(--bg-card),rgba(201,154,46,0.1));display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;">
                <div style="font-size:16px;font-weight:900;color:var(--text-primary);">📅 الأسئلة الوزارية — سنة ${yr}</div>
                <div class="flex flex-wrap items-center gap-2">
                  <span class="badge badge-gold">${byYear[yr].length} سؤال وزاري</span>
                  ${state.subject !== 'all' ? `<button class="btn btn-outline btn-sm" onclick="MinisterialViews.setYear('all')">كل سنوات المادة</button>` : ''}
                  <a class="btn btn-emerald btn-sm" target="_blank" rel="noopener noreferrer" href="https://www.google.com/search?q=${encodeURIComponent(`اسئلة وزارية ${g.title} ${state.subject !== 'all' ? ((g.subjects.find((s)=>s.id===state.subject)||{}).name||'') : 'جميع المواد'} ${yr} pdf العراق`)}">📥 بحث عن نسخة PDF</a>
                </div>
              </div>
              ${byYear[yr].map((it) => {
                const isOpen = !!state.revealed[it.key];
                return `
                  <div class="card" style="padding:16px;margin:0;">
                    <div class="flex flex-wrap items-center justify-between gap-2 mb-2">
                      <div class="flex flex-wrap items-center gap-2">
                        <span class="badge badge-gold">${it.subjectIcon} ${escapeHtml(it.subjectName)}</span>
                        <span class="badge badge-emerald">وزاري ${it.year}</span>
                        <span class="badge">${escapeHtml(it.round)}</span>
                      </div>
                      <div class="flex items-center gap-2">
                        <button class="btn btn-outline btn-sm" onclick="MinisterialViews.toggleAnswer('${it.key}')">
                          ${isOpen ? 'إخفاء الجواب' : 'إظهار الجواب النموذجي'}
                        </button>
                      </div>
                    </div>
                    <div style="font-size:15px;font-weight:700;line-height:1.7;color:var(--text-primary);">
                      ${escapeHtml(it.q)}
                    </div>
                    ${isOpen ? `
                      <div style="margin-top:12px;padding:12px 14px;border-radius:12px;background:rgba(21,128,61,0.08);border-right:4px solid var(--emerald-500);font-size:14px;line-height:1.75;color:var(--text-primary);">
                        <div style="font-weight:800;color:var(--emerald-500);margin-bottom:4px;">✓ الجواب النموذجي:</div>
                        ${escapeHtml(it.a)}
                      </div>
                    ` : ''}
                  </div>
                `;
              }).join('')}
            </section>
          `).join('')}
        </div>`;
      })()}
    `;
  }

  function rerender() {
    const container = document.getElementById('page-content');
    if (container && window.AppState.view === 'ministerial') {
      renderBody(container);
      const inp = document.getElementById('min-search-input');
      if (inp && state.query) {
        inp.focus();
        inp.setSelectionRange(inp.value.length, inp.value.length);
      }
    }
  }

  window.MinisterialViews = {
    async renderMinisterialHub(container) {
      renderBody(container);
    },
    setGrade(grade) {
      state.grade = grade;
      state.subject = 'all';
      state.year = 'all';
      rerender();
    },
    setSubject(subject) {
      state.subject = subject;
      rerender();
    },
    setYear(year) {
      state.year = year;
      rerender();
    },
    setQuery(query) {
      state.query = query;
      rerender();
    },
    toggleAnswer(key) {
      state.revealed[key] = !state.revealed[key];
      rerender();
    },
    resetFilters() {
      state.subject = 'all';
      state.year = 'all';
      state.query = '';
      rerender();
    },
    resetAllData() {
      if (!confirm('هل أنت متأكد من تصفير جميع الفلاتر والبحث وإخفاء الأجوبة المفتوحة؟')) return;
      state.grade = 'grade3';
      state.subject = 'all';
      state.year = 'all';
      state.query = '';
      state.revealed = {};
      if (typeof showToast === 'function') showToast('تم تصفير البيانات بنجاح');
      rerender();
    }
  };
})();
