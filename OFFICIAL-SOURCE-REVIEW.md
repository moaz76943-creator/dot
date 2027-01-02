# مراجعة المصادر الرسمية — 32 أداة من الألف + مراجعة إصدار مستقلة

هذه معلومات من وثائق عامة؛ ليست تأهيلاً شاملاً للتشغيل أو تدقيق جميع التبعيات والأوزان. الإشارات القصيرة ليست بصمة commit كاملة. لا يوجد تقييم جودة رقمي هنا. توجد نتيجتان محدودتان لاختبار اصطناعي محلي مستقل، موضحتان في الخاتمة.

<a id="paddlepaddle-paddleocr"></a>
## PaddlePaddle/PaddleOCR — #173 (95,289 stars)
- الوظيفة: Image/document OCR. قراءة النصوص في اللقطات والمستندات؛ الأوزان والسرعة والدقة على CPU تحتاج مراجعة.
- ترخيص الوثائق: Apache-2.0 code; model/runtime rights separate.
- الإصدار الموثق: v3.7.0 ([المصدر](https://github.com/PaddlePaddle/PaddleOCR/releases/tag/v3.7.0))
- المرجع: b03f46425e8ff4442b268ce449e3eef758146cd4
- ملاءمة CPU: CPU routes documented; performance unmeasured.
- المصادر: [وثيقة عامة 1](https://github.com/PaddlePaddle/PaddleOCR), [وثيقة عامة 2](https://github.com/PaddlePaddle/PaddleOCR/blob/main/LICENSE)
- التشغيل والكلفة الفعلية: غير متحققين. لا اعتماد تلقائياً.

<a id="astral-sh-uv"></a>
## astral-sh/uv — #176 (94,193 stars)
- الوظيفة: Python environment and dependency locking. قفل بيئة Python؛ التنزيل والتثبيت يحتاجان مراجعة التبعيات ولا يُشغّلان تلقائياً.
- ترخيص الوثائق: MIT OR Apache-2.0.
- الإصدار الموثق: 0.14.0 ([المصدر](https://github.com/astral-sh/uv/releases/tag/0.14.0))
- المرجع: 5fa93ac02c84eea0a6dd6eb672562b94d79a75a6
- ملاءمة CPU: Local CPU environment manager; offline requires existing cache.
- المصادر: [وثيقة عامة 1](https://github.com/astral-sh/uv/blob/main/docs/reference/policies/license.md), [وثيقة عامة 2](https://docs.astral.sh/uv/concepts/projects/sync/)
- التشغيل والكلفة الفعلية: غير متحققين. لا اعتماد تلقائياً.

<a id="rtk-ai-rtk"></a>
## rtk-ai/rtk — #187 (92,175 stars)
- الوظيفة: OSS shell-output summarization (edition-specific). مراجعة إصدار OSS فقط؛ النسخة الافتراضية والوسيط BUSL وليسا معتمدين، ولا دليل على توفير حصة فعلية.
- ترخيص الوثائق: rtk-oss Apache-2.0; default/proxy BUSL-1.1.
- الإصدار الموثق: v1.4.0 ([المصدر](https://github.com/rtk-ai/rtk/tree/53db0fe8254ac6589b4c7f8ff8e4d00b880a3a56))
- المرجع: 53db0fe8254ac6589b4c7f8ff8e4d00b880a3a56
- ملاءمة CPU: Local OSS output filter; no proxy, hook or runtime test.
- المصادر: [وثيقة عامة 1](https://github.com/rtk-ai/rtk/blob/53db0fe8254ac6589b4c7f8ff8e4d00b880a3a56/docs/guide/resources/editions.md)
- التشغيل والكلفة الفعلية: غير متحققين. لا اعتماد تلقائياً.

<a id="storytold-photocraft"></a>
## storytold/photocraft — #206 (87,360 stars)
- الوظيفة: Layered raster editing and alpha masks. تحرير طبقات ومقاطع Alpha؛ نسخة مبكرة وحقوق الخطوط والأصول منفصلة.
- ترخيص الوثائق: MIT OR Apache-2.0 as documented; assets separate.
- الإصدار الموثق: v0.25.0 ([المصدر](https://github.com/storytold/photocraft/releases/tag/v0.25.0))
- المرجع: ce1b4ec6683c161b9686fd20ccd735539a729eaa
- ملاءمة CPU: Local raster path; CPU throughput unknown.
- المصادر: [وثيقة عامة 1](https://github.com/storytold/photocraft#license-and-credits)
- التشغيل والكلفة الفعلية: غير متحققين. لا اعتماد تلقائياً.

<a id="colbymchenry-codegraph"></a>
## colbymchenry/codegraph — #244 (81,652 stars)
- الوظيفة: Local code dependency graph. فهرسة العلاقات البرمجية؛ يلزم عزل الشبكة ومراجعة القياس والتثبيت.
- ترخيص الوثائق: MIT.
- الإصدار الموثق: v1.6.7 ([المصدر](https://github.com/colbymchenry/codegraph/releases/tag/v1.6.7))
- المرجع: بصمة commit غير مثبتة
- ملاءمة CPU: Local CPU indexing documented; background connectivity requires review.
- المصادر: [وثيقة عامة 1](https://github.com/colbymchenry/codegraph/blob/v1.6.7/LICENSE), [وثيقة عامة 2](https://github.com/colbymchenry/codegraph/blob/v1.6.7/README.md), [وثيقة عامة 3](https://github.com/colbymchenry/codegraph/blob/v1.6.7/TELEMETRY.md)
- التشغيل والكلفة الفعلية: غير متحققين. لا اعتماد تلقائياً.

<a id="nektos-act"></a>
## nektos/act — #302 (73,090 stars)
- الوظيفة: Local GitHub Actions workflow simulation. محاكاة CI محلياً عبر Docker؛ تحتاج صوراً معتمدة وعزلاً ولا تطابق الخدمة تماماً.
- ترخيص الوثائق: MIT.
- الإصدار الموثق: v0.2.99 ([المصدر](https://github.com/nektos/act/releases/tag/v0.2.99))
- المرجع: بصمة commit غير مثبتة
- ملاءمة CPU: Docker/runtime resources required.
- المصادر: [وثيقة عامة 1](https://github.com/nektos/act/blob/main/README.md)
- التشغيل والكلفة الفعلية: غير متحققين. لا اعتماد تلقائياً.

<a id="burntsushi-ripgrep"></a>
## BurntSushi/ripgrep — #317 (71,512 stars)
- الوظيفة: Local text search. بحث محلي في النصوص مع حدود ملفات ومخرجات؛ ليس توفير توكنز مثبتاً.
- ترخيص الوثائق: MIT OR Unlicense.
- الإصدار الموثق: 16.0.0 ([المصدر](https://github.com/BurntSushi/ripgrep/releases/tag/16.0.0))
- المرجع: بصمة commit غير مثبتة
- ملاءمة CPU: CPU local search documented; no runtime proof.
- المصادر: [وثيقة عامة 1](https://github.com/BurntSushi/ripgrep/blob/16.0.0/README.md)
- التشغيل والكلفة الفعلية: غير متحققين. لا اعتماد تلقائياً.

<a id="facebookresearch-segment-anything"></a>
## facebookresearch/segment-anything — #482 (55,332 stars)
- الوظيفة: One-time image subject segmentation. فصل العنصر عن الخلفية؛ حقوق الأوزان وكلفة CPU تحتاج فحصاً منفصلاً.
- ترخيص الوثائق: Apache-2.0 code; weights/data separate.
- الإصدار الموثق: UNKNOWN؛ غير مثبت
- المرجع: بصمة commit غير مثبتة
- ملاءمة CPU: CPU encoder cost unknown; ONNX decoder only.
- المصادر: [وثيقة عامة 1](https://github.com/facebookresearch/segment-anything), [وثيقة عامة 2](https://github.com/facebookresearch/segment-anything/blob/main/LICENSE)
- التشغيل والكلفة الفعلية: غير متحققين. لا اعتماد تلقائياً.

<a id="astral-sh-ruff"></a>
## astral-sh/ruff — #518 (52,423 stars)
- الوظيفة: Python static lint. فحص أخطاء Python بلا تشغيل المشروع؛ لا يعوّض اختبار السلوك.
- ترخيص الوثائق: MIT.
- الإصدار الموثق: 0.17.8 ([المصدر](https://github.com/astral-sh/ruff/releases/tag/0.17.8))
- المرجع: 9c57bfb5156c57d704518ceee4fbbc39545a5ace
- ملاءمة CPU: Local static CPU analysis documented.
- المصادر: [وثيقة عامة 1](https://github.com/astral-sh/ruff/blob/0.17.8/README.md)
- التشغيل والكلفة الفعلية: غير متحققين. لا اعتماد تلقائياً.

<a id="roboflow-supervision"></a>
## roboflow/supervision — #519 (52,402 stars)
- الوظيفة: Mask and tracking QA utilities. قياس الأقنعة وتتبع العناصر؛ الأداة لا تثبت صحة كاشف أو ترخيص أوزانه.
- ترخيص الوثائق: MIT code metadata; detector rights separate.
- الإصدار الموثق: 0.34.4 ([المصدر](https://github.com/roboflow/supervision/releases/tag/0.34.4))
- المرجع: c8f18c0 (short reference only)
- ملاءمة CPU: Model-agnostic CPU metrics possible; dependencies untested.
- المصادر: [وثيقة عامة 1](https://github.com/roboflow/supervision)
- التشغيل والكلفة الفعلية: غير متحققين. لا اعتماد تلقائياً.

<a id="mifi-lossless-cut"></a>
## mifi/lossless-cut — #602 (47,904 stars)
- الوظيفة: Source-span review and EDL editing. مراجعة مقاطع المصدر والقص؛ النسخ دون ترميز ليس مضمون الدقة لكل إطار.
- ترخيص الوثائق: GPL-2.0 metadata; standalone obligations.
- الإصدار الموثق: v3.70.2 ([المصدر](https://github.com/mifi/lossless-cut/releases/tag/v3.70.2))
- المرجع: 2610284 (short reference only)
- ملاءمة CPU: GUI/FFmpeg dependencies; headless speed unknown.
- المصادر: [وثيقة عامة 1](https://github.com/mifi/lossless-cut)
- التشغيل والكلفة الفعلية: غير متحققين. لا اعتماد تلقائياً.

<a id="wrong-nebula-sculta"></a>
## wrong-nebula/sculta — #708 (43,749 stars)
- الوظيفة: Rust B-rep modeling / GLB export. تشكيل هندسة CAD ومسار GLB؛ التصدير والتبعيات ومسار CPU غير مثبتة بالتشغيل.
- ترخيص الوثائق: MIT metadata and upstream license reviewed.
- الإصدار الموثق: UNKNOWN؛ غير مثبت
- المرجع: بصمة commit غير مثبتة
- ملاءمة CPU: Headless CPU route not tested.
- المصادر: [وثيقة عامة 1](https://github.com/wrong-nebula/sculta), [وثيقة عامة 2](https://github.com/wrong-nebula/sculta/blob/main/LICENSE)
- التشغيل والكلفة الفعلية: غير متحققين. لا اعتماد تلقائياً.

<a id="koalaman-shellcheck"></a>
## koalaman/shellcheck — #806 (40,704 stars)
- الوظيفة: Shell script static lint. فحص النصوص دون تشغيلها؛ أداة مستقلة GPL تحتاج مراجعة الالتزامات.
- ترخيص الوثائق: GPLv3 (standalone review).
- الإصدار الموثق: v0.12.0 ([المصدر](https://github.com/koalaman/shellcheck/releases/tag/v0.12.0))
- المرجع: بصمة commit غير مثبتة
- ملاءمة CPU: Local standalone CPU analysis.
- المصادر: [وثيقة عامة 1](https://github.com/koalaman/shellcheck/blob/v0.12.0/README.md)
- التشغيل والكلفة الفعلية: غير متحققين. لا اعتماد تلقائياً.

<a id="xinntao-real-esrgan"></a>
## xinntao/Real-ESRGAN — #882 (38,568 stars)
- الوظيفة: Conditional image restoration/upscaling. رفع دقة الصور بشروط؛ التفاصيل المختلقة عيب، ومسار GPU المحمول لا يثبت أداء CPU.
- ترخيص الوثائق: BSD-3-Clause code metadata; weights separate.
- الإصدار الموثق: v0.3.0 ([المصدر](https://github.com/xinntao/Real-ESRGAN/releases/tag/v0.3.0))
- المرجع: fa4c8a03ae3dbc9ea6ed471a6ab5da94ac15c2ea
- ملاءمة CPU: Portable Vulkan GPU path; CPU performance unknown.
- المصادر: [وثيقة عامة 1](https://github.com/xinntao/Real-ESRGAN)
- التشغيل والكلفة الفعلية: غير متحققين. لا اعتماد تلقائياً.

<a id="casey-just"></a>
## casey/just — #939 (37,277 stars)
- الوظيفة: Named local task runner. تبسيط الأوامر المعروفة؛ الوصفات قد تشغّل أوامر ويجب فحصها.
- ترخيص الوثائق: CC0.
- الإصدار الموثق: 1.60.0 ([المصدر](https://github.com/casey/just/releases/tag/1.60.0))
- المرجع: بصمة commit غير مثبتة
- ملاءمة CPU: Local task runner; recipe-dependent compute.
- المصادر: [وثيقة عامة 1](https://github.com/casey/just/blob/1.60.0/LICENSE)
- التشغيل والكلفة الفعلية: غير متحققين. لا اعتماد تلقائياً.

<a id="freecad-freecad"></a>
## FreeCAD/FreeCAD — #940 (37,251 stars)
- الوظيفة: CAD/B-rep product geometry. هندسة CAD للمجسمات الدقيقة؛ مسار CPU بلا واجهة رسومية يحتاج اختباراً والتزامات LGPL.
- ترخيص الوثائق: LGPL metadata; verify component obligations.
- الإصدار الموثق: 26.3 ([المصدر](https://github.com/FreeCAD/FreeCAD/releases/tag/26.3))
- المرجع: bdfd04f951df2520c80ef7229a83e37b1d89d4a2
- ملاءمة CPU: CPU tessellation plausible; headless Qt not verified.
- المصادر: [وثيقة عامة 1](https://github.com/FreeCAD/FreeCAD), [وثيقة عامة 2](https://github.com/FreeCAD/FreeCAD/blob/main/LICENSE)
- التشغيل والكلفة الفعلية: غير متحققين. لا اعتماد تلقائياً.

<a id="jqlang-jq"></a>
## jqlang/jq — #967 (36,612 stars)
- الوظيفة: Structured JSON output filtering. تلخيص JSON للعرض؛ لا يبدّل حقيقة البوابات والترخيص يشمل مكونات إضافية.
- ترخيص الوثائق: MIT code; distribution components differ.
- الإصدار الموثق: jq-1.8.2 ([المصدر](https://github.com/jqlang/jq/releases/tag/jq-1.8.2))
- المرجع: بصمة commit غير مثبتة
- ملاءمة CPU: Local CPU JSON processor.
- المصادر: [وثيقة عامة 1](https://github.com/jqlang/jq/blob/jq-1.8.2/README.md)
- التشغيل والكلفة الفعلية: غير متحققين. لا اعتماد تلقائياً.

## أدوات خارج ترتيب الألف — سياق منفصل
- OpenTimelineIO 0.18.1: تبادل التايملاين، لا رندر أو محرر كامل؛ Apache-2.0، [المصدر المثبت](https://github.com/AcademySoftwareFoundation/OpenTimelineIO/tree/44236713c1db295a6ffc66189ae98dbdfd0cb9c4)، [الترخيص](https://github.com/AcademySoftwareFoundation/OpenTimelineIO/blob/44236713c1db295a6ffc66189ae98dbdfd0cb9c4/LICENSE.txt). غير مثبت التشغيل هنا ولا تحوّل الكابشن/المؤثرات تلقائياً.
- RTK أعلاه ضمن الألف، لكن توثيق إصدار OSS منفصل عن مراجعة الـ16 الأساسية. رخصة النسخة الافتراضية/الوسيط مختلفة؛ لا ضمان مجاني لكل نسخة.

## نتائج محدودة لوظيفتين محليتين
- ripgrep المثبت 15.2.0: نجح اختبار اصطناعي في 16 مطابقة حرفية؛ تطابق الناتج مع المرجع. يختلف عن الإصدار الأحدث الموثق أعلاه.
- jq المثبت 1.7: نجح اختبار اصطناعي لاستخراج الحالة HOLD والعدد وحالة الخروج والخطأ، مع تطابق الناتج بالمرجع وعدم تغيير المدخل الأصلي. يختلف عن الإصدار الموثق أعلاه.
- uv المثبت 0.13.15: وجود الإصدار فقط؛ لا تأهيل وظائف.

لا تُعمّم هاتان النتيجتان على كل وظائف الأدوات أو السرعة أو التوكنز أو المجانية الشاملة. لا درجات جودة رقمية.

## مراجعة وثائق إضافية — وظائف وسائط محددة

الإصدارات أدناه وسوم موثقة أو نسخة معلنة، وليست بصمات مصدر ثابتة. لا تشغيل أو تأهيل أو درجة جودة؛ الاختبارات المقترحة ليست نتائج.

<a id="naptha-tesseract-js"></a>
### naptha/tesseract.js — #864 (38,926 stars)
- الوظيفة والمقارنة: Browser/Node portable WASM OCR for preview-side caption QA. Same underlying Tesseract recognition family, not improved recognition by default; native OCR already available. Docs say no PDF support and no core recognition changes. Only valuable if portable local UI needs independent OCR access without native install.
- الإصدار والترخيص والمصادر: [v7.0.0](https://github.com/naptha/tesseract.js/releases/tag/v7.0.0), [Apache-2.0 repository](https://github.com/naptha/tesseract.js), WASM wrapper. Language packs, WASM binary, worker/local cache separate; verify each exact asset, do not auto-fetch from CDN.
- اختبار مقترح: Same eight authorized caption crops including decimal punctuation, clipping, low contrast and small text against native Tesseract, compare exact words/CER and per-crop latency/RSS, deterministic worker reuse. No face/visual-semantic assessment; if native route suffices, no install.
- الحالة: HOLD؛ لا تشغيل أو إثبات كلفة الاستخدام الكامل.

## مراجعة وثائق إضافية — وظائف وسائط محددة

الإصدارات أدناه وسوم موثقة أو نسخة معلنة، وليست بصمات مصدر ثابتة. لا تشغيل أو تأهيل أو درجة جودة؛ الاختبارات المقترحة ليست نتائج.

<a id="mpv-player-mpv"></a>
### mpv-player/mpv — #863 (38,950 stars)
- الوظيفة والمقارنة: مشغل مراجعة مستقل لتجميد لقطة القطع وتقديم/رجوع إطار ومراجعة الصورة والصوت؛ ليس أداة معناها نجاح آلي. الوضع الافتراضي GPL2+، بناء LGPL منفصل مع خصائص معطلة؛ الإصدار يتطلب FFmpeg>=6.1 وlibplacebo>=7.387.0، GPU renderer/software path يتوقف على build/stack، فك تشفير CPU ممكن لكن جهاز اللابتوب غير مختبر. لا تثبيت أو تشغيل URL/playlist/scripts/auto config/IPCs، فقط ملف محلي معروف في بيئة مراجعة معتمدة. لا بديل ffprobe/OpenCV/QA. مفيد عند مراجعة حقيقية لا لإجراء صوري للمشاهد.
- الإصدار والترخيص والمصادر: **v0.42.0**, 5 Nov, short commit b0841e8, [release](https://github.com/mpv-player/mpv/releases/tag/v0.42.0) · [copyright policy](https://github.com/mpv-player/mpv/blob/master/Copyright) · [manual](https://mpv.io/manual/stable/).
- اختبار مقترح: A/B: clip سلبي synthetic ذو إطار خاطئ معروف عند قطع ومقطع صحيح، frame-step بصري مستقل مع إحداثيات native PTS من ffprobe. قارن اكتمال اكتشاف 2 anomalies وزمن المراجعة مقابل contact sheet/current review؛ لا قياس pixel equality من screenshots viewer بسبب scaling/color management. لا تضف إذا لديك نفس الوظيفة بمشغل قائم.
- الحالة: HOLD؛ لا تشغيل أو إثبات كلفة الاستخدام الكامل.

## مراجعة وثائق إضافية — وظائف وسائط وتطوير محددة

الإصدارات أدناه وسوم موثقة أو نسخة معلنة، وليست بصمات مصدر ثابتة. لا تشغيل أو تأهيل أو درجة جودة؛ الاختبارات المقترحة ليست نتائج.

<a id="ggml-org-whisper-cpp"></a>
### ggml-org/whisper.cpp — #470 (56,671 stars)
- الوظيفة والمقارنة: Native C/C++ CPU transcription with quantized model and SIMD options; مستقل عن faster-whisper CTranslate2 من ناحية backend والنقل. قد يساعد مراجعة النص الفعلي على جهاز ضعيف، وليس TTS، ولا بديل ASS/word clock النهائي. المصدر يصف word-level timestamps بأنها experimental وrelease يصلح output wts؛ لا تشغيل script مولّد من التوقيت ولا model auto-download، استخدم أوزان مصادق على نسختها وحقوقها وإغلاقها فقط. CPU x86/ARM possible حسب build، لا ضمان سرعة الهاتف, no heavy run on phone. موجود في المكتبة المركزية، لا تثبيت إضافي قبل مقارنة.
- الإصدار والترخيص والمصادر: **v1.9.6**, 23 Nov، short 96ec4d9، [release](https://github.com/ggml-org/whisper.cpp/releases/tag/v1.9.6) · [MIT at tag](https://github.com/ggml-org/whisper.cpp/blob/v1.9.6/LICENSE) · [official README](https://github.com/ggml-org/whisper.cpp).
- اختبار مقترح: A/B: ثلاث voice-only clips أصلية من 10–25s تشمل decimal 12.5، pause قصير، نطق اصطلاحي؛ manual word boundaries مستقلة. قارن exact transcript strict normalization/WER، لكل token timing absolute error، عدد المفقود/المتداخل، نسبة ضمن 180ms وP95، cold/warm CPU/RSS مع faster-whisper existing. إذا تحسن وقت المعالجة وفشل التوقيت أو نقض decimal HOLD؛ لا ملء مفقود بالتخمين.
- الحالة: HOLD؛ لا تشغيل أو إثبات كلفة الاستخدام الكامل.

<a id="evanw-esbuild"></a>
### evanw/esbuild — #812 (40,416 stars)
- الوظيفة والمقارنة: Fast CPU static JS bundling/import closure for portable visuals and reduced file-count overhead: deterministic source bundle evidence, not rendering time proof. Native binary platform-specific; upstream notes install fallback can invoke npm or HTTP registry; no implicit install or script. Fixed trusted original entrypoint/module sources only, pinned binary + actual dependency notices checked; exclude arbitrary plugin, serve/watch/url loader and dynamic import not accounted for. Metafile reveals dependency graph but is not authenticity signature. Current exact source locks stronger than bundle metadata; source files/receipts remain.
- الإصدار والترخيص والمصادر: **v0.28.2**, 08 Aug (year not shown in excerpt)، short 609683d؛ [release](https://github.com/evanw/esbuild/releases/tag/v0.28.2) · [MIT at tag](https://github.com/evanw/esbuild/blob/v0.28.2/LICENSE.md) · [official API/metafile](https://esbuild.github.io/api/).
- اختبار مقترح: A/B: use existing synthetic geometry source + one motion timeline module only, cold build twice in separate scratch dirs with disjoint private path roots; bundle hash and relative dependency set identical or explain metadata differences, reject external unresolved imports, source maps with host paths or actual render callback behavior change. Compare first frame and random-access frame seek 0/15/29 against existing source after separate render authorization; benchmark source prep cold/warm/RSS not actual MP4 throughput. If stable existing imports already efficient, no new build step.
- الحالة: HOLD؛ لا تشغيل أو إثبات كلفة الاستخدام الكامل.

<a id="restic-restic"></a>
### restic/restic — #886 (38,486 stars)
- الوظيفة والمقارنة: Independent encrypted deduplicated local backup for recoverable source and small approved assets; version fixes restore ordering/path handling and ownership pitfalls, build Go>=1.26.10. Backup not production cache, cannot verify without restore. CPU+disk, heavy current local disk pressure; not run/initialize now, no secret/password creation, no remote S3/account/self-update, no forget/prune/mount. A local backup on same storage is not disaster immunity and does not replace Git/source proof. Only owner-selected separate storage and approved scopes. No phone background backup.
- الإصدار والترخيص والمصادر: **v0.20.0**, 19 Nov 2026, short 9c88ff7؛ [release](https://github.com/restic/restic/releases/tag/v0.20.0) · [BSD2 at tag](https://github.com/restic/restic/blob/v0.20.0/LICENSE) · [local backup scope](https://github.com/restic/restic) · [check docs](https://github.com/restic/restic/blob/master/doc/man/restic-check.1) · [restore docs](https://github.com/restic/restic/blob/master/doc/050_restore.rst).
- اختبار مقترح: A/B after approval: synthetic 8MB fixture, three versions with duplicates and one changed byte, isolated encrypted local store on intended other disk, restore each into empty fresh dir, compare entire explicit SHA256 manifest and file mode, read-data check, byte-usage/time vs tar snapshots. Reject if any missing/mismatched files; no delete original or actual secrets. No claim of current backup or storage capacity.
- الحالة: HOLD؛ لا تشغيل أو إثبات كلفة الاستخدام الكامل.

## مراجعة وثائق إضافية — فهرسة الوسائط، التشخيص والطباعة

هذه مراجعة الوثائق فقط؛ جميع الأدوات الجديدة HOLD حتى اختبار معزول مستقل، بلا تثبيت أو تشغيل أو درجة رقمية.

<a id="9001-copyparty"></a>
### 9001/copyparty — #604 (47,824 stars)
- المصدر والإصدار: v1.20.29؛ MIT root source tag; optional dependencies separately licensed.
- الوظيفة: واجهة بحث وتصغيرات للوسائط وdedup واستعراض metadata لمجلد archive محدود. ليس سجل اعتماد أو نشر، ولا يحل hash manifest الموجود.
- الحدود: Python محلي، optional deps؛ CPU ومساحة indexing غير مقاسة. خادم شبكة يحتوي uploads/hooks/metadata parsers يمكنها تشغيل أوامر؛ HOLD أي إطلاق، لا مشاركة مجلدات حقيقية، لا plugins/hooks/رفع/إزالة/تعريض للإنترنت، ولا فتح منفذ في هذه الجولة. استضافة ذاتية لا تعني تخزين مجاني.
- اختبار مقترح غير منفذ: إذا وافق لاحقاً على fixture معزول read-only/loopback: 12 ملفات مولدة مع 2 byte duplicates وبحث tags؛ تطابق exact SHA ledger، منع طلب خارج جذر fixture، لا outbound أو تعديل، وقارن مساحة وفائدة مع manifest الحالي.
- القرار: P2/HOLD أقل أولوية، يفضل أولاً catalog JSON المحلي ولا يضاف إن فشل عزل الشبكة أو لم يقلل وقت البحث.
- المصادر الرسمية: [official source 1](https://github.com/9001/copyparty/releases/tag/v1.20.29) · [official source 2](https://github.com/9001/copyparty/blob/v1.20.29/LICENSE) · [official source 3](https://github.com/9001/copyparty/blob/v1.20.29/README.md)
- الحالة: HOLD؛ لا تشغيل أو إثبات كلفة الاستخدام الكامل أو درجة رقمية.

## مراجعة وثائق إضافية — محاذاة الصوت والنقل المحلي ومعالجة الصور المحمولة

هذه مراجعة الوثائق فقط؛ جميع الأدوات الجديدة HOLD حتى اختبار معزول مستقل، بلا تثبيت أو تشغيل أو درجة رقمية.

<a id="syncthing-syncthing"></a>
### syncthing/syncthing — #184 (92,434 stars)
- المصدر والإصدار: v2.2.0؛ MPL-2.0 exact root tag; dependency licenses separate.
- الوظيفة: نقل ومزامنة مواد export بين حاسوبين مملوكين مستقبلاً (ليس backup أو إثبات منشأ). مفيد فقط إذا أصبح النقل المحلي للمعاينات/manifest عنق زجاجة؛ hash manifest ونسخ الاسترجاع تظل المرجع.
- الحدود: خدمة P2P محلية لكن الشبكة مطلوبة، discovery الخارجي default on وauto-upgrade، قد تكشف device ID/IP؛ لا إطلاق daemon أو حساب أو فتح منفذ أو وصل هاتف. وثائق send-only/receive-only لا تمنع propagation للحذف أو override/revert؛ ليس backup. لا خدمة مدفوعة مطلوبة للبرنامج، لكن تخزين/نقل قد يكلف. إتاحة client Android/نسخته الرسمية ليست مثبتة هنا.
- اختبار مقترح غير منفذ: عند تصريح صريح مستقبلاً ومع عزل قابل للإثبات فقط: مجلدان fixture فيهما 6 ملفات مولدة + manifest SHA، لا ملفات مستخدم ولا خارجية، نقل مرجعي ثم نسخة معدلة متعارضة دون override/revert. تحقق hashes وملفات conflict، no egress/auto-update، عدم تغيير المصدر؛ إذا لم يمكن العزل HOLD مطلقاً.
- القرار: P3/HOLD، لا حاجة ما دام Library/النقل الموجود يعمل. لا يضاف لعمليات الإنتاج أو مزامنة مستمرة بلا طلب.
- المصادر الرسمية: [official source 1](https://github.com/syncthing/syncthing/releases/tag/v2.2.0) · [official source 2](https://github.com/syncthing/syncthing/blob/v2.2.0/LICENSE) · [official source 3](https://github.com/syncthing/syncthing/blob/v2.2.0/README.md) · [official source 4](https://docs.syncthing.net/users/foldertypes.html) · [official source 5](https://docs.syncthing.net/users/security.html)
- الحالة: HOLD؛ لا تشغيل أو إثبات كلفة الاستخدام الكامل أو درجة رقمية.

## مراجعة وثائق إضافية — إمكانات مراجعة الفيديو الطويل مستقبلاً فقط

هذه مراجعة الوثائق فقط؛ جميع الأدوات الجديدة HOLD حتى اختبار معزول مستقل، بلا تثبيت أو تشغيل أو درجة رقمية.

<a id="obsproject-obs-studio"></a>
### obsproject/obs-studio — #240 (82,188 stars)
- المصدر والإصدار: 33.1.0؛ GPL-2.0-or-later source per exact tagged README/COPYING; third-party plugins/backend codecs separate.
- الوظيفة: تسجيل نافذة/مادة تعليمية مصرح بها محلياً وإدارة مصادر التسجيل وtracks مستقلة؛ لاحقاً مناسب لفيديو شرح طويل من شاشة فعلية دون رسم واجهة مزيفة. ليس renderer حتمي ولا مونتاج نهائي.
- الحدود: مجاني كبرنامج desktop منفصل؛ الوثائق تتطلب GPU compatible (OpenGL3.3 على Mac/Linux، DirectX10.1 على Windows)، ولو خوارزمية الترميز CPU. لا ادعاء أنه يعمل في headless/cloud CPU-only. لا بثّ ولا كاميرا/ميكروفون ولا تسجيل سطح مكتب أو حساب المستخدم، لا web source/plug-ins. MKV توصية رسمية لمقاومة الانقطاع، remux ليس render. GPL الخارجي لا نسخ/ربط بالمحرك.
- اختبار مقترح غير منفذ: على لابتوب المستخدم فقط بعد تصريح وقدرة جهاز: نافذة sandbox اصطناعية بحركة مربعات لا بيانات شخصية 30 ثانية 720p30، تسجيل MKV بلا صوت أو مسار صوت مملوك فقط ثم remux. FFprobe يقيس frame count/فقد الإطار ودقة اللون/طول الصوت، مقارنة screenshot المرجعي؛ تحقق file playback عند انقطاع التسجيل المنظم في fixture. لا استخدام direct live stream.
- القرار: P2 future capture فقط، لا بديل للأداة المثبتة أو تشغيل أثناء recovery. HOLD hardware/disk, لا claim CPU-only.
- المصادر الرسمية: [official source 1](https://github.com/obsproject/obs-studio/releases/tag/33.1.0) · [official source 2](https://github.com/obsproject/obs-studio/blob/33.1.0/COPYING) · [official source 3](https://github.com/obsproject/obs-studio/blob/33.1.0/README.rst) · [official source 4](https://obsproject.com/kb/system-requirements) · [official source 5](https://obsproject.com/kb/standard-recording-output-guide)
- الحالة: HOLD؛ لا تشغيل أو إثبات كلفة الاستخدام الكامل أو درجة رقمية.

<a id="videojs-video-js"></a>
### videojs/video.js — #815 (40,367 stars)
- المصدر والإصدار: video.js@10.10.0؛ Apache-2.0 exact tagged root LICENSE; optional extensions/dependencies separate.
- الوظيفة: الأقوى لهذه الجولة: واجهة مراجعة فيديو طويل في متصفح الهاتف/اللابتوب تدعم فصول، قفز بالزمن، نص captions قابل للتبديل، وmetadata cues؛ هذا لا يرندر الفيديو، ولا يعد مشغل مبنيّاً أو خدمة جديدة. مناسبة لتبادل ملاحظات عند timestamp محدد بدلاً من إرسال كل الفيديو لمراجع.
- الحدود: المكتبة محلية مفتوحة، decoding يعتمد على المتصفح/الجهاز والcodec؛ لا خدمة Mux أو analytics أو CDN خارجي أو بثّ أو أي plugin لازم، لا نفعّلها. v10 مختلف عن v8، استخدم الوثيقة الحديثة وليس legacy text tracks؛ لم نثبت مطابقة API الحية بالtag عبر runtime. لا صلاحية لرفع ملفات أو إنشاء site.
- اختبار مقترح غير منفذ: لاحقاً فقط: ملف MP4 اصطناعي 45 ثانية منخفض الدقة، 3 chapters + transcript VTT (أحدها decimal)، جرّب local browser ملف مرجعي وشاشة 360px. التنقل 5 أوقات محددة يجب أن يعود للفصل الصحيح ±0.15s هدف مقترح؛ تبديل captions والتفاعل بالكيبورد دون ازدواجية النص، لا شبكة، source hash لا يتغير. قارن native HTML video ووقت الوصول للنقطة؛ إن لم يعط فائدة، ابق native.
- القرار: P1 future-only لا عمل في مصنع طويل الآن. استخدام مشغل واحد للمراجعة لا بديل FFmpeg/libass ولا ثقة جودة نهائية.
- المصادر الرسمية: [official source 1](https://github.com/videojs/video.js/releases/tag/video.js@10.10.0) · [official source 2](https://github.com/videojs/video.js/blob/video.js@10.10.0/LICENSE) · [official source 3](https://github.com/videojs/video.js/blob/video.js@10.10.0/README.md) · [official source 4](https://videojs.org/docs/framework/html/reference/api/feature-text-tracks)
- الحالة: HOLD؛ لا تشغيل أو إثبات كلفة الاستخدام الكامل أو درجة رقمية.

## مراجعة وثائق إضافية — المواد والواقعية البصرية: مراجع PBR وهندسة وتلوين

هذه مراجعة الوثائق فقط؛ مراجعة مرجع Three.js الموجود ومراجع مشروطة أخرى؛ لا ادعاء تشغيل جديد أو اعتماد أو درجة رقمية، وكل اختبار جديد HOLD حتى تجربة مستقلة.

<a id="mrdoob-three-js"></a>
### mrdoob/three.js — #110 (123,878 stars)
- المصدر والإصدار: r184 / 0.184.0 (existing local source pin d6477d8bdad6a6c815455de5c5697d9ef9a49b5f; not a new install)؛ MIT exact tag; env maps, textures, example mesh, fonts separate.
- الوظيفة: أفضل قرار فوري معرفي هو إصلاح baseline الحالي، لا استبدال Three. MeshStandardMaterial يحكم roughness/metalness/normal/env reflection. MeshPhysicalMaterial يحتوي خصائص إضافية بتكلفة rendering؛ استخدمها فقط إذا تحتاج glass/transmission أو clearcoat. حجم highlight وبيئة الانعكاس ومقياس bevel والظل المتصل بالأرض عوامل تشخيص toy/plastic، وليست كل مادة metalness=1.
- الحدود: المحرك الموجود يستخدم WebGL وبيئة CPU software rendering المثبتة في المشروع، ليس ضمان أن كل feature أو HDR جديد مناسب. لا تنزيل. اللون sRGB للخرائط اللونية وبيانات roughness/normal ليست sRGB؛ راجع color management وtone mapping ثابتاً. لا sample textures أو HDR خارج provenance. لا زمن أو تحسين جديد مقاس، لا تغيير engine.
- اختبار مقترح غير منفذ: مشهد اصطناعي ثابت لا ريلز (سطح مطفي، معدن، زجاج إن لزم، أشكال هندسية bevel بنفس الحجم، shadow contact). A baseline/B material response فقط مع نفس إضاءة/كاميرا/exposure. قارن highlight width/edge contrast/alpha/ground-contact وأربع عينات roughness monotonic، frame time/RSS، وتحكيم بصري أعمى محايد؛ رفض sheen بلا سبب أو عكس roughness، ثم اختبر B مع إضاءة ثانية لقياس الثبات.
- القرار: P0 تثبيت مبادئ ضمن الموجود مرجعياً، لا أداة إضافية. هذه أول مراجعة focused في الكاتالوج فقط؛ المصدر مستخدم سابقاً. لا ادعاء ناتج جديد.
- المصادر الرسمية: [official source 1](https://github.com/mrdoob/three.js/releases/tag/r184) · [official source 2](https://github.com/mrdoob/three.js/blob/r184/LICENSE) · [official source 3](https://github.com/mrdoob/three.js/blob/r184/src/materials/MeshStandardMaterial.js) · [official source 4](https://github.com/mrdoob/three.js/blob/r184/src/materials/MeshPhysicalMaterial.js) · [official source 5](https://threejs.org/manual/en/color-management.html)
- الحالة: HOLD؛ لا تشغيل أو إثبات كلفة الاستخدام الكامل أو درجة رقمية.

## مراجعة وثائق إضافية — مراجع الحركة وتبادل الرسوم ومراجعة الصور وحدود الترخيص

هذه مراجعة الوثائق فقط؛ مراجعة وثائق؛ لا تثبيت أو تشغيل أو اعتماد جديد. Palmier binary الحالي مستبعد صراحة، وباقي الاختبارات المقترحة HOLD.

<a id="motiondivision-motion"></a>
### motiondivision/motion — #903 (38,079 stars)
- المصدر والإصدار: v15.1.0 (exact source tag, package manifest)؛ MIT GitHub source tag; Motion+ premium features and dependencies separate.
- الوظيفة: بديل اختبار لمكتبة الحركة الحالية فقط: Motion animate يدعم عناصر DOM/SVG وكائنات JS وThree في timeline مع التحكم بالتشغيل والزمن، مناسب لمعاينة حركة rigid بدلاً من قطع مفاجئ. لا يضيف محاكاة أو فيزياء حقيقة بذاته. سبق بحثه خارج قائمة focused؛ ليس تثبيتاً جديداً.
- الحدود: مكتبة JavaScript محلية، WAAPI أو JS backend حسب المسار. لا خدمة أو اشتراك للمكوّن المفتوح، Motion+ منفصل ويستبعد. لا تعتمد على wall clock/callback أو GPU support. الوثيقة الحية ليست اختباراً لـv15.1.0؛ exact tag source موجود، commit/full package hash غير مثبت. لا auto-updates.
- اختبار مقترح غير منفذ: fixture 60 frame فيه طبقتا صورة وقناع وفاصل 15f، seek 0,59,15,3,15,0 عبر time controls، افحص قيم transform/opacity وpixel digest لكل seek مكرر؛ قارن output وp95 frame time مع Anime/Givemotion. إذا تداخل property-write أو تتغير قيمة لنفس frame أخرج المرشح.
- القرار: P2 بديل فقط إذا حل مشكلة seek/توقيت غير محلولة بالمسار الحالي. لا تنافس أداة موجودة بلا فرق مثبت؛ no runtime.
- حقول إثبات مقترحة مستقبلاً (ليست إيصال تنفيذ): upstream_tag, resolved_commit_sha (null until verified), license_path_and_sha256 (not acquired), manifest_sha256, backend=WAAPI_or_JS, fixed_frame_fps, seek_order_and_expected_values, synthetic_fixture_sha256, actual_output_hash (null), runtime_status=unexecuted
- المصادر الرسمية: [official source 1](https://github.com/motiondivision/motion/blob/v15.1.0/LICENSE.md) · [official source 2](https://github.com/motiondivision/motion/blob/v15.1.0/packages/motion/package.json) · [official source 3](https://motion.dev/docs/animate)
- الحالة: HOLD؛ لا تشغيل أو إثبات كلفة الاستخدام الكامل أو درجة رقمية.

## مراجعة وثائق إضافية — التحقق من الحركة المحلية وفصل تحرك الكاميرا

مراجعة وثائق فقط؛ لا ترقية أو تثبيت أو تنفيذ أو تأهيل جديد. المقارنة مع المحرك الحالي إلزامية، والاختبارات المقترحة معلقة.

<a id="opencv-opencv"></a>
### opencv/opencv — #183 (92,467 stars)
- المصدر والإصدار: 5.1.0 exact release tag; existing OpenCV baseline version elsewhere not inferred؛ Apache-2.0 upstream tag; bundled codec/dependency notices independently.
- الوظيفة: تقييم الحركة المحلية بعد فصل أثر الكاميرا باستخدام sparse/dense optical flow وECC/affine registration. يدعم قياس عنصر مقابل الخلفية؛ لا يصنع حركة ولم تثبت ترقية إصدار 5.1 للمحرك الحالي.
- الحدود: الوظائف السابقة موثقة في 4.13 أيضاً؛ CPU فعلي مناسب نظرياً لكن السرعة/خصائص نسخة 5.1 غير مقاسة. لا ترقية دون مقارنة API وbuild/codec licenses. لا نعدّه أداة جديدة إذا مستخدم فعلاً.
- اختبار مقترح غير منفذ: 3 clips synthetic 60 frames each: fixed background+moving rigid crop, camera-only slide, static/repeated frame. Fit registration using background mask alone, measure residual subject displacement vs known ground truth and false positives; compare existing relative-motion gate/version. No pass if low texture/occlusion makes fit unreliable.
- القرار: EXISTING_BASELINE_UPGRADE_HOLD
- المصادر الرسمية: [official source 1](https://github.com/opencv/opencv/releases/tag/5.1.0) · [official source 2](https://github.com/opencv/opencv/blob/5.1.0/LICENSE) · [official source 3](https://docs.opencv.org/4.13.0/dc/d6b/group__video__track.html) · [official source 4](https://github.com/opencv/opencv/wiki/OpenCV-5)
- الحالة: HOLD؛ لا تشغيل أو إثبات كلفة الاستخدام الكامل أو درجة رقمية.

## مراجعة وثائق إضافية — شبكات الخامة والحركة المستقلة والقيود الفيزيائية

مراجعة وثائق رسمية فقط، وليست تدقيق مصدر أو اختبار تشغيل. جميع المقارنات المقترحة مشروطة، ولا تثبيت أو تغيير محرك أو رندر. الرتب والنجوم من اللقطة المجمدة.

<a id="juliangarnier-anime"></a>
### juliangarnier/anime — #277 (76,844 stars)
- المصدر والإصدار: master package lists 5.1.0; exact tag/commit not checked; existing factory requests v4, never assume v5 is drop-in.؛ MIT engine source; editor, sample assets, optional adapters and dependency closure separately reviewed.
- الوظيفة: Absolute timeline seeking and value interpolation for independent part motion; numerical spring curves are useful for clips opening or returning to rest.
- CPU والحدود: JavaScript interpolation suitable for CPU in principle, browser rasterization and full scene costs unknown. Seek can still fire synchronized callbacks; no side-effectful callbacks, no random or realtime clocks. Existing GSAP covers similar function; not a physics or realism guarantee.
- اختبار مقترح غير منفذ: Proposed: 60-frame simple hinged lid, 10 shuffled seek indices, equal transforms per frame; compare existing GSAP wall p95/RSS, no dependency change unless speed and equivalence proven.
- القرار: HOLD_KNOWN_COMPARATOR
- المصادر الرسمية: [official source 1](https://github.com/juliangarnier/anime/blob/master/LICENSE.md) · [official source 2](https://github.com/juliangarnier/anime/blob/master/package.json) · [official source 3](https://animejs.com/documentation/timeline/timeline-methods/seek/)
- الحالة: HOLD؛ صفر اختبار تشغيل جديد، لا درجة رقمية أو إثبات حق أو تكلفة استخدام كاملة.

<a id="pixijs-pixijs"></a>
### pixijs/pixijs — #569 (49,425 stars)
- المصدر والإصدار: dev package lists 8.24.0, official 8.x mesh guide; commit/tag not pinned.؛ MIT repository source; demo textures, external 3D package and transcoders separately reviewed.
- الوظيفة: 2D MeshSimple/MeshGeometry direct UV/vertex updates can deform a textured cutout while backdrop remains fixed; explicit buffers support frame-index driven updates.
- CPU والحدود: WebGL/WebGPU documented; CPU software fallback, deterministic output and speed not established. Not equivalent to solid 3D or hidden-face reconstruction; texture stretch/foldover and alpha seams need checks. Do not adopt separate Pixi3D solely from this source; existing Three mesh can already implement same map.
- اختبار مقترح غير منفذ: Proposed: original RGBA pouch patch 16x16 grid, fixed UV, anchored lower edge, 60 frames at 540x960, exact shuffled seek, positive triangle area and matte leakage outside ROI, compare native Three frame p95/RSS.
- القرار: HOLD_KNOWN_COMPARATOR
- المصادر الرسمية: [official source 1](https://github.com/pixijs/pixijs/blob/dev/LICENSE) · [official source 2](https://github.com/pixijs/pixijs/blob/dev/package.json) · [official source 3](https://pixijs.com/8.x/guides/components/scene-objects/mesh) · [official source 4](https://pixijs.download/v8.21.0/docs/scene.MeshSimple.html)
- الحالة: HOLD؛ صفر اختبار تشغيل جديد، لا درجة رقمية أو إثبات حق أو تكلفة استخدام كاملة.

## مراجعة وثائق إضافية — محركات مشاهد CPU

مراجعة الوثائق الرسمية فقط؛ لا اعتماد أو اختبار فعلي.

<a id="godotengine-godot"></a>
### godotengine/godot — #111 · 123,431 stars
Official version 4.8-stable MIT code: https://github.com/godotengine/godot/blob/4.8-stable/LICENSE.txt ; https://github.com/godotengine/godot/releases/tag/4.8-stable
Official functionality: https://docs.godotengine.org/en/4.8/tutorials/animation/creating_movies.html ; https://docs.godotengine.org/en/4.8/tutorials/rendering/renderers.html ; https://docs.godotengine.org/en/stable/tutorials/editor/command_line_tutorial.html
Role: alternate scene authoring/rigging and fixed-frame offline capture for a genuinely articulated product shot, rather than default renderer replacement. Movie Maker fixed-time capture avoids real-time frame-drop pacing, which is not proof of determinism or of CPU throughput. Compatibility supports basic 3D shading, not all higher-end reflection/material effects; does not itself prove GPU-independent software output (headless dummy render is not evidence of pixels). Actual Linux software graphics driver/render output, headless display support, release binary, third-party license notices and asset rights are still unqualified. Existing library comparator; no new tool count. Proposed benchmark: 60 fixed frames at 540x960 of one benign ceramic hinge and actual contact shadow with original geometry; fixed camera, materials and deterministic transform track. Require real pixels, all frame IDs and timestamps, replay/reordered transform agreement, no clipped part, exact static-background controls and wall/RSS versus current Three; then no replacement if quality/cost not better. HOLD_CPU_BACKEND_UNPROVEN.

<a id="raysan5-raylib"></a>
### raysan5/raylib — #982 · 36,231 stars
Exact version 6.0 source license Zlib/libpng-style: https://github.com/raysan5/raylib/blob/6.0/LICENSE
Official 6.0 release design: https://github.com/raysan5/raylib/discussions/5783 ; https://github.com/raysan5/raylib/releases/tag/6.0 ; https://github.com/raysan5/raylib/blob/6.0/src/external/rlsw.h
Role: narrow alternative for geometry/ID matte and contact visualization on CPU without a browser. Maintainer describes new rlsw software backend emulating OpenGL 1.1+ and PLATFORM_MEMORY direct framebuffer output. Do not transfer upstream basic application frame-rate claims to 1080x1920, and do not assume all programmable PBR shaders or modern post-processing supported by software backend. Exact external header notices, C build configuration/platform dependencies, texture assets and safe runtime still require admission. Test only after approval: same original solid color-ID rounded rail slider at 540x960 60 frames, predeclared absolute poses, explicit depth order and opaque masks, read framebuffer alignment/orientation and exact duplicate/reorder hashes; compare edge/color pixels, frame time and memory versus currently used native scene path. Then optional second fixture with simple textured sphere/lighting only if supported; no claim photoreal, no need to replace renderer for full reels. Strongest first narrow candidate because true CPU API is documented, not yet measured. HOLD_RLSW_NATIVE_UNTESTED.

