# مراجعة مصادر أدوات تطوير التطبيقات — 2 يناير 2027

هذه إضافة مرجعية إلى قائمة الـ65، لا قائمة أدوات جديدة ولا تمثيل نتيجة اختبار. 8 رخص في tag محدد، 2 HOLD. لا تثبيت ولا تشغيل ولا تعديل لمستودعات التطبيقات. الأولوية Flutter الموجود والإتاحة/RTL، Maestro على جهاز اختبار، Gitleaks وOSV بمادة اصطناعية فقط، ثم توثيق ونسخ قابل للاسترجاع، ثم API عند الحاجة. لا يثبت وجود مصدر مفتوح أن جميع اعتمادياته أو خدماته مجانية.

## flutter/flutter — 3.50.0
- SOURCE_REVIEWED_AWAITING_ISOLATED_TEST. رخصة المصدر: BSD-3-Clause
- الوظيفة: الأساس الحالي؛ اختبارات widget/semantics وARB/ICU؛ لا حاجة لترحيل التطبيق.
- القيود: SDK محلي Windows/macOS/Linux؛ Android يحتاج SDK/JDK وجهاز أو محاكي، iOS يحتاج macOS/Xcode. لا نعد بزمن محاكاة أو موارد محددة. 3.50.0 إصدار موثق لا أمر ترقية؛ حافظ على قفل المشروع.
- اختبار مقترح: شاشة مصغرة وهمية En/Ar/De، جمع 0/1/2/5، label واضح، RTL، تكبير الخط 200%؛ اختبر التنقل بلا overflow والفشل عند حذف ترجمة.
- المصادر الرسمية: https://github.com/flutter/flutter/blob/3.50.0/LICENSE، https://docs.flutter.dev/release/release-notes/release-notes-3.50.0، https://docs.flutter.dev/install، https://docs.flutter.dev/ui/accessibility/accessibility-testing، https://docs.flutter.dev/ui/internationalization

## mobile-dev-inc/Maestro — cli-2.14.0
- SOURCE_REVIEWED_AWAITING_ISOLATED_TEST. رخصة المصدر: Apache-2.0
- الوظيفة: اختبار UI فعلي مستقل؛ لا يستبدل اختبارات Flutter أو مراجعة الإتاحة.
- القيود: CLI محلي Java 17+ على Linux/macOS/Windows، يحتاج جهاز أو محاكي Android متوافق؛ iOS على Mac/Xcode. الخدمة السحابية منفصلة؛ لا نفترض مجانيتها ولا نستخدم خيار تعطيل sandbox.
- اختبار مقترح: APK اصطناعي بثلاث شاشات، رحلة إضافة بطاقة ثم رجوع؛ 3 إعادة تشغيل وتحقق نص الشاشة وإتاحة selector؛ غيّر selector عمداً في نسخة منفصلة لإثبات الفشل.
- المصادر الرسمية: https://github.com/mobile-dev-inc/Maestro/releases/tag/cli-2.14.0، https://github.com/mobile-dev-inc/Maestro/blob/cli-2.14.0/LICENSE، https://github.com/mobile-dev-inc/maestro-docs/blob/main/maestro-cli/how-to-install-maestro-cli/README.md، https://docs.maestro.dev/get-started/quickstart.md

## excalidraw/excalidraw — v0.18.1
- SOURCE_REVIEWED_AWAITING_ISOLATED_TEST. رخصة المصدر: MIT
- الوظيفة: رسم تدفق واجهات وتوثيق UI قبل تنفيذ الكود، ليس مولد Flutter.
- القيود: متصفح محلي/PWA بعد تجهيز الموارد؛ لا GPU خاص مثبت ولا اشتراك مطلوب للمحرر مفتوح المصدر؛ خدمة Excalidraw+ وAI منفصلة. الإصدار يتضمن patch أمني Merlin/Mermaid؛ لا تستورد محتوى غير موثوق.
- اختبار مقترح: ارسم 3 شاشات وهمية مع empty/error، احفظ JSON وSVG محلياً، أعد الفتح دون شبكة وتحقق أن الروابط والحالات لم تتغير.
- المصادر الرسمية: https://github.com/excalidraw/excalidraw/releases/tag/v0.18.1، https://github.com/excalidraw/excalidraw/blob/v0.18.1/LICENSE، https://github.com/excalidraw/excalidraw/blob/v0.18.1/README.md

## OpenAPITools/openapi-generator — v7.29.0
- SOURCE_REVIEWED_AWAITING_ISOLATED_TEST. رخصة المصدر: Apache-2.0
- الوظيفة: بناء عقد API وعميل Dart وفق schema عند وجود backend حقيقي؛ لا يولد بنية تطبيق كاملة.
- القيود: CLI/JAR محلي Java 11+ بحسب README؛ النظام Linux/macOS/Windows؛ لا API مدفوع لازم، لا launcher auto-update ولا مواصفات خارجية أو قوالب غير موثوقة. README داخل tag يعرض مثال JAR 7.28.0 لا إثبات وجود artifact 7.29.0؛ افحصه منفصلاً. ترخيص التبعيات والكود الناتج منفصل.
- اختبار مقترح: عقد اصطناعي 3 endpoints مع nullable وenum وحالة 400؛ توليد مرتين يقارن الملفات بعد استبعاد metadata المتغيرة، compile واختبار JSON، وكسر نوع عمدًا يجب أن يفشل.
- المصادر الرسمية: https://github.com/OpenAPITools/openapi-generator/releases/tag/v7.29.0، https://github.com/OpenAPITools/openapi-generator/blob/v7.29.0/LICENSE، https://github.com/OpenAPITools/openapi-generator/blob/v7.29.0/README.md، https://openapi-generator.tech/docs/installation/

## usebruno/bruno — v4.4.0
- HOLD_SOURCE_PIN_OR_LICENSE. رخصة المصدر: MIT (catalog snapshot only; root exact tag not retrieved)
- الوظيفة: اختبار REST المحلي من مجموعة requests وليست إدارة أسرار أو API production.
- القيود: README يوثق local-first وCLI Node؛ Linux/macOS/Windows. عروض مدفوعة منفصلة؛ تحقق من حدود الإصدار المفتوح قبل التجربة. لا ملفات collection/scripts غير موثوقة، لا تقارير فيها request body حساس.
- اختبار مقترح: خادم loopback وهمي مع 200/400/404؛ اختبارات استجابات وtimeouts دون أسرار/اتصال خارجي؛ قارِن مع اختبار HTTP بسيط.
- تعليق: فشل فتح LICENSE وREADME على v4.4.0 وLICENSE على main؛ لا أعمم MIT للنسخة التجارية أو الحزمة قبل تحقق المصدر الدقيق.
- المصادر الرسمية: https://github.com/usebruno/bruno/releases/tag/v4.4.0، https://github.com/usebruno/bruno، https://github.com/usebruno/bruno/blob/main/packages/bruno-cli/readme.md

## gitleaks/gitleaks — v8.30.1
- SOURCE_REVIEWED_AWAITING_ISOLATED_TEST. رخصة المصدر: MIT
- الوظيفة: فحص تسرب مفاتيح محتمل في source وcommit history، بلا اتصال أو وصول فعلي لخزائن.
- القيود: CLI محلي مبني Go، لا GPU أو خدمة لازمة. ميّز GitHub Action/service عن CLI، لا hooks تلقائية. redaction مطلوب وعدم حفظ raw findings.
- اختبار مقترح: git مصغر اصطناعي بسر اختبار وهمي يطابق قاعدة معروفة + نص بريء، تحقق exit codes وفحص commit قديم رغم حذف الملف؛ تقرير redacted فقط.
- المصادر الرسمية: https://github.com/gitleaks/gitleaks/releases/tag/v8.30.1، https://github.com/gitleaks/gitleaks/blob/v8.30.1/LICENSE، https://github.com/gitleaks/gitleaks/blob/v8.30.1/README.md

## google/osv-scanner — v2.8.1
- SOURCE_REVIEWED_AWAITING_ISOLATED_TEST. رخصة المصدر: Apache-2.0
- الوظيفة: كشف ثغرات التبعيات بما فيها Dart؛ ليس فحص أسرار ولا إثبات قانونية مكونات.
- القيود: CLI محلي؛ offline بعد تنزيل قاعدة بيانات، هكذا يذكر README، لا API credential لازم لفحص offline، صلاحية زمن القاعدة أساسية. صفحة usage/scan-source لم تفتح. كشف الترخيص يستخدم deps.dev فلا نفترض offline لتلك الوظيفة.
- اختبار مقترح: lockfile اصطناعي بإصدار مصاب معروف وآخر مصحح مع OSV DB مثبتة بتاريخ/hash؛ اكتشاف الأول وعدم اكتشاف الثاني عند نفس DB، فشل واضح عند قاعدة قديمة/ناقصة.
- المصادر الرسمية: https://github.com/google/osv-scanner/releases/tag/v2.8.1، https://github.com/google/osv-scanner/blob/v2.8.1/LICENSE، https://github.com/google/osv-scanner/blob/v2.8.1/README.md

## restic/restic — v0.20.0
- SOURCE_REVIEWED_AWAITING_ISOLATED_TEST. رخصة المصدر: BSD-2-Clause
- الوظيفة: نسخ احتياطي محلي مشفر لمخرجات وملفات مشروع اصطناعية؛ لا ينسخ التطبيق/الخزائن فعلياً.
- القيود: CLI محلي ونظام ملفات ذي مساحة كافية، ليس خدمة تخزين مجانية. remote قد يكلف مالاً، لا تفعيله. لا نسخ ملفات أسرار أو أوامر forget/prune. لا زمن/ذاكرة مقاسة.
- اختبار مقترح: 10 ملفات وهمية، نسختان بعد تعديل واحد، استرجاعهما إلى مجلدين جديدين ومقارنة SHA-256 لكل مادة؛ فساد نسخة تجريبية يجب أن يظهر في check.
- المصادر الرسمية: https://github.com/restic/restic/releases/tag/v0.20.0، https://github.com/restic/restic/blob/v0.20.0/LICENSE، https://restic.readthedocs.io/en/stable/030_preparing_a_new_repo.html

## mkdocs/mkdocs — 1.6.1
- SOURCE_REVIEWED_AWAITING_ISOLATED_TEST. رخصة المصدر: BSD-2-Clause
- الوظيفة: توثيق محلي ثابت لإعداد المشروع، دليل المساهمين، release notes لا تحتوي بيانات خاصة.
- القيود: Python/pip وbrowser محلي؛ لا GPU/اشتراك لازم؛ dependencies/themes/plugins منفصلة، لا plugins قبل مراجعة. لا نفترض استضافة مجانية دائمة.
- اختبار مقترح: 3 صفحات Markdown محلية وlinks وصور fixture؛ build strict مع رابط صحيح ثم رابط مكسور، قارن SHA الملفات الأساسية وافتح HTML محلياً.
- المصادر الرسمية: https://github.com/mkdocs/mkdocs/releases/tag/1.6.1، https://github.com/mkdocs/mkdocs/blob/1.6.1/LICENSE، https://www.mkdocs.org/user-guide/installation/

## formatjs/formatjs — unresolved intl-messageformat package version
- HOLD_SOURCE_PIN_OR_LICENSE. رخصة المصدر: BSD-style for intl-messageformat main only; other packages differ
- الوظيفة: تعدد لغات web/JS فقط عند وجود مشروع JS؛ Flutter لديه أدوات localization الأصلية.
- القيود: Node أو متصفح، ICU/CLDR plurals، لا API خارجي لازم للوظيفة. الإصدار الأخير الظاهر temporal، لا يمثل intl-messageformat أو رخص كل monorepo.
- اختبار مقترح: عند وجود web حقيقي فقط: رسالة ICU وهمية للـ Arabic plural 0/1/2/5/11/100 وGerman وEnglish، تحقق مقابل fixture مترجم مع placeholders، فشل عند فقد placeholder.
- تعليق: نسخة الحزمة المعنية غير مثبتة؛ تقييم مستقل لكل package/license؛ لا إضافة للتطبيق Flutter لمجرد تواجدها في القائمة.
- المصادر الرسمية: https://github.com/formatjs/formatjs/releases/tag/formatjs_temporal_v2.0.10، https://github.com/formatjs/formatjs/blob/main/packages/intl-messageformat/LICENSE.md، https://formatjs.github.io/docs/intl-messageformat/
