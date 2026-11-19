# RESUME_STATE — نقطة الاستئناف
آخر تحديث: 2026-11-19 (P14 مكتملة T0→T10)

## الحالة الحالية
- **P14 (PLAN_MASTER T0→T10) مكتملة بالكامل — كل المراحل منفذة بأدلة (docs/ACCEPTANCE_Q21.md).**
- **الحالة التشغيلية: shadow-only — لا نموذج معتمد للتداول بعد.** دورة Shadow الصادقة (14,838 صف test خارج العينة): ML 0.5053 / DL 0.5115 مقابل baseline 0.5115 → **لا نموذج اجتاز** → البقاء shadow حتى حافة حقيقية (I-006).
- الخدمات متوقفة (وضع الإيقاف كالعادة). MT5/Redis(WSL docker)/Ollama تعمل بلا ضرر.
- التصنيف الجديد بعد P14: **E (طبقة البيانات مغلقة) — الأداء بلا حافة بعد** (صادق).

## ما أُنجز في هذه الجلسة (branch audit/remediation-baseline)
1. **T0**: branch + نسخ أمنية data/backups/pre_T14 (DB+SHA256+Redis 59MB) + خط أساس docs/BASELINE_PRE_T14.json
2. **T1**: dedup (−41,127/−40,976) + فهرس فريد uq_ohlcv_bar (يرفض المكرر فعلياً)
3. **T2**: استيراد بيانات الوسيط كاملة من Downloads (928,641 صف XAUUSD كل الفريمات) + تِكات أسبوع (1.99M، سبريد حقيقي median 24 نقطة) — docs/IMPORT_BROKER_T2.json — إزاحة تصحيحية −3h لصفوف البث الحي (اصطلاح موحد)
4. **T3**: عقد البيانات shared/bar_contract.py (bar_id + تحقق صارم + حارس سباق + SET NX EX 30d)
5. **T4**: عقد Labels shared/label_contract.py (ق19.7 + حد أدنى 500/اتجاه + توزيع يومي)
6. **T5**: sample_weight (1/2/5) بدل التكرار + trade_id idempotency
7. **T6**: جدول training_dataset دائم (M5=98,911/M15=33,000/H1=8,253 — split 70/15/15 محفوظ + hash حتمي)
8. **T7**: Walk-forward موحد (timestamps حقيقية + بذرة 42 + قراءة dataset الموحد أولياً)
9. **T8**: تدريب صادق شامل ML+DL+RL (train/val/test منفصلة + baseline + metadata + إعادة بفرق 0.000) + HMM حقيقي 100k شمعة + بوابة منع synthetic
10. **T9**: /api/capabilities (defined≠loaded≠used_live) + صفحة Capabilities + NEXUS_DATA_URL مركزي fail-fast + حذف المهجور + عقد trades الكامل
11. **T10**: قائمة ق21 موقعة (docs/ACCEPTANCE_Q21.md) + وضع SHADOW رسمي + بوابة executor shadow-only + دورة shadow كاملة + kill switch فعلي

## قواعد الاستئناف (لأي وكيل)
1. اقرأ docs/ACCEPTANCE_Q21.md ثم docs/progress.json ثم هذا الملف.
2. **لا تفعيل أي نموذج للتداول** حتى دورة shadow حية تتفوق على baseline (majority).
3. وضع shadow جاهز: session:state mode=shadow → المنفذ يسجل shadow_trades فقط.
4. القاعدة الآن: 1,032,947 صف (كل الفريمات XAUUSD+BTCUSD) — مصدر رسمي من الوسيط.
5. بيانات Downloads للقراءة فقط · القاعدة القديمة Z للقراءة فقط.
6. الردود بالعربية دائماً · لا تداول حقيقي قبل P10 بقرار المستخدم.

## خطوات ما بعد P14 (مقترحة)
- **P10 مراجعة**: عرض نتائج T8 الصادقة على المستخدم (لا حافة) → قرار: إما تدريب أفضل (ميزات/آفاق مختلفة triple-barrier 5/15/60 بدل 1-bar) أو مراقبة shadow حية أطول.
- عينة تِكات أوسع (9 أشهر متاحة) → ميزة spread حقيقي في T6.
- كشف spark: BDucsacopy مؤجل.

## أوامر وتشغيل
- إطلاق خدمة: `set -a; eval "$(grep -E '^[A-Za-z_][A-Za-z0-9_]*=' .env)" 2>/dev/null; set +a; export NEXUS_SERVICE_NAME=<svc> NEXUS_SERVICE_PORT=<port>; nohup .venv/Scripts/python.exe -m uvicorn services.<svc>.main:app --host 0.0.0.0 --port <port> > logs/<svc>.log 2>&1 &`
- المنافذ: API 9000 · data 9001 · features 9002 · ml 9003 · agents 9004 · news 9005 · risk 9006 · executor 9007 · monitor 9008 · dashboard 3100 · Redis 6379 (docker WSL) · Ollama 11434
- اختبار MT5: `mt5.initialize(path=MT5_PATH, login=..., password=..., server='OneRoyal-Demo')` → الرمز `XAUUSDs` (alias في .env)
- dataset: `.venv/Scripts/python.exe scripts/build_training_dataset.py --timeframe M5 [--rebuild]`
- تدريب صادق: `.venv/Scripts/python.exe scripts/train_traders_clean.py --timeframe M5 --dataset-id ds_34e6e9459d66ba296b5e5199`
- دورة shadow: `.venv/Scripts/python.exe scripts/shadow_evaluate.py ds_34e6e9459d66ba296b5e5199`
