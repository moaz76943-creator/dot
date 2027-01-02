# قائمة الأولوية للمراجعة

هذه قائمة لمراجعة مفيدة بحسب الدور، وليست أفضل أدوات مؤكدة أو معتمدة. التفاصيل والمصادر في [مراجعة الوثائق الرسمية](OFFICIAL-SOURCE-REVIEW.md). لا يُنصح بتثبيت مجموعة أدوات دفعة واحدة، ولا باستبدال محرك كامل إذا كانت وظيفة واحدة تكفي.

| الدور | المرشحون والملاحظات |
|---|---|
| هندسة مجسمات دقيقة | [FreeCAD](https://github.com/FreeCAD/FreeCAD) و[Sculta](https://github.com/wrong-nebula/sculta): مقارنة نموذج CAD واحد؛ CPU والتبعيات وحقوق الاستخدام بحاجة اختبار. |
| أقنعة صور ومونتاج طبقات | [Segment Anything](https://github.com/facebookresearch/segment-anything) و[PhotoCraft](https://github.com/storytold/photocraft): هوية المنتج وحواف القناع؛ حقوق الأوزان والأصول منفصلة. |
| فحص بصري | [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) و[Supervision](https://github.com/roboflow/supervision): قارئ نصوص وقياسات تتبع/أقنعة؛ لا ضمان جودة محتوى أو كشف جميع العيوب. |
| تحسين الصور اختياري | [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN): فقط إذا ثبت نقص الدقة، والتفاصيل المختلقة سبب رفض. |
| قص وتبادل مونتاج | [LosslessCut](https://github.com/mifi/lossless-cut) مصدر قص مستقل، مع مراجعة GPL والتوافق؛ [OpenTimelineIO](https://github.com/AcademySoftwareFoundation/OpenTimelineIO) خارج الألف، تنسيق تبادل زمني وليس محرك رندر. |
| تطوير محلي وتكرار البيئات | [ripgrep](https://github.com/BurntSushi/ripgrep)، [uv](https://github.com/astral-sh/uv)، [Ruff](https://github.com/astral-sh/ruff)، [ShellCheck](https://github.com/koalaman/shellcheck): أدوار مختلفة محلياً؛ لا تثبيت أو تشغيل من هذه القائمة. |
| تقليل ضجيج التقارير | [jq](https://github.com/jqlang/jq) للعرض، و[RTK](https://github.com/rtk-ai/rtk) إصدار OSS فقط؛ لا وسيط BUSL ولا ادعاء توكنز مقاسة. |
| اللابتوب والعمل المحلي | [just](https://github.com/casey/just)، [CodeGraph](https://github.com/colbymchenry/codegraph)، [act](https://github.com/nektos/act): أتمتة أو فهرسة أو محاكاة عند الحاجة؛ مراجعة عزل الشبكة وDocker ومكونات التنفيذ. |

مصدر كل اسم عام؛ لا درجات أداء أو ادعاءات تشغيل بلا أدلة. لكل مرشح لاحقاً اختبار وظيفة متطابقة ومعيار نجاح وحقوق واضحة، ثم قرار اعتماد مستقل.
