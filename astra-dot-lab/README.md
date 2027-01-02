# Astra • Dot research handoff

هذه نسخة مستقلة من مختبر أسترا لمراجعة Dot وسليم. الحالة HOLD. لا تشغيل نشر أو جدولة أو تغيير للحارس. لا تدمج الفرع بكامله.

1. افتح Astra-70-AR.html محلياً أو راجع REPORT-AR.md.
2. راجع PHASE2.md للنتائج المصححة والقياسات الأحدث وphase2/review.json لحالة كل تجربة.
3. من داخل astra-dot-lab نفّذ python -m unittest -v في بيئة موثوقة فيها Python 3.12 وNumPy وFFmpeg وFFprobe.
4. ملفات الاختبار ذات HOLD هي أدلة مخبرية. النسخة العلنية تستثني وسائط المالك الخاصة الموضحة بالبصمة في PRIVATE-INPUTS.json. إثبات الإنتاج يحتاج مدخلات خاصة مستقلة موضحة في inputs.sha256. لا ترفعها تلقائياً إلى هذا المجلد.
5. ملفات استئناف Git وتوجيهات NEXT وcheckpoint تخص نسخة المختبر الخاصة. لا تعد تشغيل أداة الحزم من جذر مستودع Dot. لا ملف Actions في هذه الإضافة.

Source checkpoint: a5d9123389abcc4be83ccbc792e00d3f45c537dc

اختبارا النافذة متاحان في private_window_test.py. شغّلهما صراحة عبر python -m unittest private_window_test عند توفر الوسيط الموثق phase2/Window-ABC.mp4. لا يُحتسب غيابه نجاحاً للنسخة الخاصة. مجموعة التحقق العلنية تضم 24 اختباراً. لضمان تطابق ملفات الرفع استخدم sha256sum -c PUBLIC.sha256.
