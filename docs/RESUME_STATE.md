# RESUME_STATE — نقطة الاستئناف
آخر تحديث: 2026-11-19 (الخطة الرئيسية المعتمدة)

## الحالة الحالية
- **المشروع متوقف (PAUSED_BY_USER) — كل الخدمات متوقفة. MT5/Redis/Ollama يعملون بلا ضرر.**
- **الخطة الرسمية: docs/PLAN_MASTER.md (T0→T10) — اقرأها أولاً ثم نفّذ بالترتيب الحرفي.**
- المرجعية: تقرير التدقيق الخارجي + ردنا docs/REPLY_TO_AUDIT.md + فحص القواعد database_model_data_audit.txt/.json + بيانات الوسيط docs/REAL_DATA_AUDIT.md
- التقرير الجنائي الخارجي: تمت قراءته كاملاً + رد رسمي بندياً: `docs/REPLY_TO_AUDIT.md`
- التقرير الجنائي الداخلي (فحصنا للقواعد): `database_model_data_audit.txt` + `.json` (سكربت `scripts/audit_readonly_v2.py` — قراءة فقط)

## أهم اكتشافات الفحص الشامل (2026-11-19)
1. **مكررات الإنتاجية: 41,127/115,471 شمعة (35.6%!)** — فهرس uq_ohlcv_bar غير منشأ فعلياً → **T14.1 أولوية قصوى، لا تدريب على القاعدة قبل التنظيف**
2. **rl_ppo.pkl بنافذة صغيرة (268 عينة)** من المجدول القديم — إعادة تدريب RL نظيفة مطلوبة في T14.6 (سكربت التدريب النظيف الحالي يغطي ml+dl فقط)
3. **آلية shadow موجودة أصلاً**: Redis مفاتيح shadow_trades:pending(3)/resolved(12) — تُستخدم للمرحلة الرابعة
4. **الربط الحي مثبت**: 4 صفقات strategy=automl صافي +$2,048.07 (المكسب: +666.52/+497.80/−13.30/+897.05)
5. سجل التدريب النظيف: 162 labels مستقبلية حقيقية (Redis) · الأوزان 7/7 قابلة للتحميل
6. قاعدتنا 22MB (ليست 6.5GB — تلك القديمة Z)
7. التصنيف: **D** — الفجوات نحو E: dedup + Dataset منظم + تقييم خارج العينة

## خطوات الاستئناف — PLAN_MASTER حرفياً (لا ترتيب غيره)
1. **T0** حماية: branch + نسخ DB/Redis + خط أساس رقمي
2. **T1** dedup (41,127 مكرر → فهرس فعلي)
3. **T2** استيراد بيانات الوسيط: M15(3 سنوات) → H1 → M5(17 شهر) → تِكات سبريد
4. **T3** عقد البيانات (bar_id + تحقق صارم + حارس سباق)
5. **T4** عقد Labels (اختبار مؤتمت ق19.7)
6. **T5** sample_weight بدل تكرار outcomes
7. **T6** Dataset دائم (جدول training_dataset بـdataset_id+hash+split محفوظ)
8. **T7** Walk-forward موحد (timestamps حقيقية + مسار واحد)
9. **T8** تدريب صادق شامل (ML+DL+RL نظيف + baseline + metadata)
10. **T9** Capabilities + واجهة نظيفة
11. **T10** بوابة قبول ق21 + shadow mode (آلية shadow_trades الموجودة) → P10

## حقائق القاعدة القديمة (مفحوصة قراءة فقط — المصدر T14.8)
- المسار: `D:/Nexus-Trading-System-MT5_Z/data/nexus.duckdb` (6.26GB)
- مطابقة 100% مع الحاضر (20 يوم، 0.000%) · M1 كثافة 99.9% · 49.8M تِك · M15/M5 ناقصة 50% (مرفوضة — نجمّع من M1)
- Dukascopy: `data/dukascopy/xauusd-h1-bid-2022-01-03-2024-01-14.csv` (17,646 شمعة H1)

## قواعد الاستئناف (لأي وكيل)
1. اقرأ `docs/RESUME_STATE.md` ثم `docs/progress.json` ثم `docs/REPLY_TO_AUDIT.md` ثم `database_model_data_audit.txt`.
2. تحقق أن آخر إنجاز موثق لا يزال يعمل قبل البناء عليه.
3. لا تعِد مهمة COMPLETED إلا بدليل فشل تقني.
4. **لا تدرّب على قاعدة إنتاجية قبل T14.1 (dedup) — مكررات 35.6%.**
5. **لا تُعرض أي رقم أداء كمقياس اعتماد قبل T14.6 — كل الأرقام الحالية on-sample.**
6. بعد كل مهمة: حدّث progress.json + PROGRESS_LOG + هذا الملف.
7. **الردود للمستخدم بالعربية دائماً.** لا تداول حقيقي قبل قبول Shadow mode.

## أوامر وتشغيل
- **لا مدير يعمل** — الخدمات تعمل يدوياً. إطلاق خدمة:
  `set -a; eval "$(grep -E '^[A-Za-z_][A-Za-z0-9_]*=' .env)" 2>/dev/null; set +a; export NEXUS_SERVICE_NAME=<svc> NEXUS_SERVICE_PORT=<port>; nohup .venv/Scripts/python.exe -m uvicorn services.<svc>.main:app --host 0.0.0.0 --port <port> > logs/<svc>.log 2>&1 &`
- المنافذ: API 9000 · data 9001 · features 9002 · ml 9003 · agents 9004 · news 9005 · risk 9006 · executor 9007 · monitor 9008 · dashboard 3100 · Redis 6379 (WSL) · Ollama 11434
- nexus-data/nexus-ml بطيئان في الإقلاع (~60-90ث) — لا تقتل العملية أثناء الانتظار
- نسخة التدريب: `NEXUS_TRAIN_DB=data/train_copy.duckdb` (قرار D-010)
- سجل التدريب القديم المسموم مؤرشف: `data/train_history_backup_pre_clean_20261118.jsonl` — **لا تخلطه أبداً**
- اختبار MT5: `mt5.initialize(path=MT5_PATH, login=..., password=..., server='OneRoyal-Demo')` → الرمز `XAUUSDs` (alias في .env)
- عقد PUT لخطر الإعدادات يتطلب `{"rules":{...}}` متداخلاً
