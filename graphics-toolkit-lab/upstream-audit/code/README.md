# Source slices — pinned and reviewed as inert code

ثلاث مجموعات سُحبت من blobs عند commits المحددة مسبقاً. لا package manifests قابلة لتشغيل scripts، ولا build scripts، ولا binaries، أو agent instructions، أو تراخيص لأصول غير مستخدمة. لم تُشغّل الأكواد أو تختبر في runtime. جميع الملفات مطابقة لـ Git blob الأصلي وSHA-256 في CODE-MANIFEST.json. الاحتفاظ بترخيص المصدر بجانب كل مجموعة.

| المصدر | المكونات المنسوخة | الحجم مع LICENSE | الحالة |
|---|---|---:|---|
| Anime.js MIT | 33 ملف JS: closures الفعلية لـ timeline، engine، easings، بما فيها animation/timer/render/adapter registry | 235,715 B | STATIC_RUNTIME_IMPORT_CLOSURE |
| HyperFrames Apache-2.0 | 9 ملفات TS: composition timing contract، duration، rational fps، timeline lanes/schema، media offset، timeline values، clip facts، time spans | 55,749 B | STATIC_TIMELINE_CONTRACT_CLOSURE |
| Sculta MIT | analytic.rs وmath.rs: السطوح الهندسية ومعادلات normal/projection/signed distance وVector3/AABB | 45,159 B | STATIC_ANALYTIC_GEOMETRY_SUBSET؛ FULL_CAD_HOLD |

**المجموع: 44 ملف مصدر و3 ملفات ترخيص؛ 336,623 بايت.**

- Anime.js: نقطة الدخول الأصلية هي src/timeline/index.js وsrc/engine/index.js وsrc/easings/index.js. تتبع static imports أثبت أن كل مسار محلي مطلوب وقت التشغيل موجود؛ فحص JSDoc/TypeScript الكامل غير مشمول. لا Three adapter أو API package الكامل؛ لا نعدّها runtime مثبتاً.
- HyperFrames: العقود مكتفية من ناحية شجرة المصدر المحلية؛ يلزم mapping صريح لـ @hyperframes/parsers/time-spans إلى packages/parsers/src/timeSpans.ts في build المستقل، وTypeScript compiler موثوق. هذا ليس renderer ولا CLI؛ فائدته solver لتوقيت اللقطات والـschema وربط بيانات الإطار والكابشن. لا GSAP مضمن.
- Sculta: معادلات تحليلية مفيدة لتوحيد هندسة الأجسام والضوء والسطوح. يحتاج serde 1.0 derive وcrate modules math/analytic في host crate بعد تدقيق تبعياته. ليس primitive/Boolean mesher/GLB. تلك الوظائف مترابطة (ملفات primitives/mesh/invariants/boolean وحدها ~1.09MB قبل بقية الـclosure) ولذلك حُجز استنساخ النواة الكاملة حتى مراجعة Cargo dep closure وتراخيصها. لا JPEG vendor أو build.rs. استعمل المسطح التحليلي على مراحل تحضير الأصول فقط.

## قيود
هذه مراجع مصدر open source حقيقية مثبتة؛ لا تستوردها تلقائياً إلى مسار الإنتاج. قبل الانتقال إلى sandbox منفصل: تدقيق التبعيات، تثبيت بإصدارات lock، اختبارات الوظائف، قياس A/B مع محرك Dot، وفحص GPU/CPU والبيئة. لا ادعاء رندر أو تحسين جودة. شجرة مصادر محددة فقط، لا fork كامل. فحص البصمات وعدم وجود أنماط مفاتيح ظاهرة نجح؛ ليس ضمان أمان شامل.
