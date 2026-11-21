# سجل التقدم — PROGRESS LOG
المصدر الوحيد للحقيقة المنظَّم: `docs/progress.json` (هذا الملف سجل سردي).

## 2026-11-16
- **P0 مكتمل**: تدقيق شامل → `docs/AUDIT_PHASE0.md` (تصنيف A/B/C/D/E لكل مكوّن + خطة 12 مرحلة).
- إنشاء نظام التتبع: `progress.json` (مصدر الحقيقة) + هذه الملفات + صفحة الداشبورد.
- أُنجز سابقًا (موثق في الجلسة): استيراد تزايدي مُختبر، تدريب walk-forward 5 folds، نماذج محمّلة وتنشر إشارات، وكلاء محليون (Ollama)، إصلاح CORS، شاشة Data Import.
- **النقطة التالية (checkpoint):** تشغيل pytest كاملة (T0.5) وتوثيق النتائج.

## قاعدة التحديث
بعد كل مهمة: حدّث `progress.json` (الحالة/الدليل/الاختبارات) + أضف سطرًا هنا + حدّث `RESUME_STATE.md`.

## 2026-11-16 (P05)
- **T0.5 مكتملة**: تشغيل حزمة الاختبارات كاملة.
- إصلاح 3 اختبارات قديمة (استورادات أسماء/class factory تغيّرت + mock LLM قديم في test_market_analyst) — بدون تغيير سلوك الخدمات.
- النتيجة النهائية: **199 passed, 0 failed** (logs/pytest_run1.log).
- صفحة Roadmap أُنشئت في الداشبورد + endpoint `/api/dev/plan` في nexus-api؛ البناء ناجح (20 صفحة).
- **النقطة التالية:** P1 — قراءة مواصفات XAUUSD الفعلية من OneRoyal (يتطلب تشغيل MT5 terminal).

## 2026-11-16 (P1 مكتملة)
- **T1.1**: قراءة مواصفات XAUUSD/BTCUSD الحقيقية من OneRoyal-Demo مباشرة (symbol_info عبر worker معزول، قراءة فقط) → `config/broker_specs.json`.
  - XAUUSD: 100 oz/لوت، قيمة التيك $1 لكل 0.01 حركة، لوت 0.01–35 خطوة 0.01، سبريد 7 نقاط ($0.07)
  - BTCUSD: عقد 1 عملة، سبريد 2013 نقطة (~$20) — تكلفة عالية تستوجب حذر التكاليف
- **T1.2**: `shared/risk_sizing.py` — حساب اللوت من مخاطرة نقدية بالمواصفات الحقيقية + التحقق من حدود SL/TP (9 اختبارات).
- **T1.3**: endpoint `/api/data/symbol-spec/{symbol}` في nexus-data (كاش 1 ساعة + fallback للملف).
- الحزمة الكاملة: **208 passed**.
- **النقطة التالية:** P2 — اختبار تاريخ التيكات من OneRoyal (copy_ticks_range).

## 2026-11-16 (P2 مكتملة — قرارات T2.2)
- **T2.1 مكتملة**: فحص حي لتاريخ التيكات لدى OneRoyal عبر copy_ticks_range:
  - 1 يوم = 256,048 · 7 أيام = 2,119,258 · 30 يوم = 9,138,823 · 60 يوم = 18,416,178 تيك (bid/ask موجودان)
  - 90 يوم: timeout حتى 300 ثانية → يجب التقسيم لنوافذ ≤30 يومًا
  - 180+ يوم: لا بيانات — حدود تاريخ التيكات لدى الوسيط
  - volume=0 وlast=0 → وسيط OTC بلا حجم حقيقي/سعر أخير (مهم لنماذج volume)
- **T2.2 مؤجلة (D-005)**: التخزين الكامل للتيكات مؤجل — تاريخ الشموع (10 أشهر) كافٍ للتدريب؛ التيكات لاحقًا لنمذجة السبريد/الانزلاق على دفعات 30 يوم.
- **النقطة التالية:** P3 — سجل التنفيذ الموحد.

## 2026-11-16 (P3 مكتملة — كود + اختبارات)
- **T3.1**: `services/nexus_data/execution_journal.py` — مطابقة Order/Deal/Position ككيانات منفصلة، حساب **الانزلاق الفعلي** (السعر المطلوب مقابل المنفذ، اتجاهًا ونقاطًا).
- 3 جداول DuckDB جديدة: `execution_journal_orders/deals/slippage` مع upsert idempotent (لا تكرار عند إعادة المطابقة).
- endpoint `GET /api/data/journal/{symbol}?days=` في nexus-data.
- الحزمة الكاملة: **212 passed**. التحقق الحي على صفقات فعلية مؤجل إلى P10 (demo) — الحالة NEEDS_REVIEW.
- **النقطة التالية:** P4 — كتابة EA بلغة MQL5 للتقويم الاقتصادي.

## 2026-11-16 (P4 — T4.1)
- كُتب `mql5/economic_calendar_export.mq5` كاملًا وفق الملحق:
  - استيراد عميق عبر CalendarValueHistory + تحديث تزايدي عبر CalendarValueLast مع Change ID محفوظ في ملف حالة
  - معالجة ERR_CALENDAR_TIMEOUT (إعادة محاولة) وERR_CALENDAR_MORE_DATA (قبول صفحة جزئية)
  - تطبيع القيم ×1e6 وLONG_MIN → N/A (لا صفر)، حفظ وقت الوسيط + UTC + فرق التوقيت عند الجلب
  - فلترة العملات (USD افتراضيًا) وأدنى أهمية؛ CSV في Common\Files
- `mql5/README.md` — خطوات التثبيت/الترجمة/التحقق (تحتاج من صاحب المشروع: ترجمة F7 في MetaEditor وتشغيل الـ EA)
- **النقطة التالية:** T4.2 — بعد تشغيلك للـ EA: أرسل عدد الصفوف وأول/آخر تاريخ لقياس نطاق OneRoyal.

## 2026-11-16 (P4 إصلاح + P5 نواة مبكرة)
- إصلاح خطأ ترجمة الـ EA من لقطة صاحب المشروع: CalendarValueLast يتطلب `ulong&` — غيّرنا change_id إلى ulong (3 مواضع). جاهز لإعادة الترجمة (F7).
- قرارة D-006: nexus-economic كمكتبة Python تستهلكها الخدمات الموجودة (لا خدمة جديدة).
- **P5 نواة مبكرة** `services/nexus_economic/__init__.py`:
  - قارئ CSV بمواصفات EA (×1e6، LONG_MIN → None لا صفر)
  - `events_available_at()` point-in-time: يفرض وقت الصدور + وقت الجلب (منع تسرب إلزامي)
  - `next_upcoming()` لمحرك مخاطر الأخبار + `build_features()` (minutes_to_event, surprise, importance)
  - 7 اختبارات بـ CSV اصطناعي — الحزمة الكاملة **219 passed**
- **النقطة التالية:** إعادة ترجمة وتشغيل EA من صاحب المشروع → توثيق نطاق OneRoyal (T4.2) → ربط الوحدة بنexus-news/features (P5.2).

## 2026-11-16 (T4.2 — نطاق OneRoyal مقاس عمليًا)
- **EA نجح فعليًا**: 432 حدثًا أمريكيًا (HIGH=120، MODERATE=309) للنطاق **2026-08-19 → 2026-11-16** (~89 يومًا).
- Change ID حي ومحفوظ (294,028,032) — التحديث التزايدي يعمل.
- نسخنا CSV إلى `data/economic/` وقرأته بنواة nexus_economic: التوقيتات UTC صحيحة، وفلتر point-in-time يمنع رؤية الأحداث قبل وقت جلبها (سلوك مضاد للتسرب صحيح).
- تحسين EA: نافذة مستقبلية `InpDaysForward=21` لالتقاط الأحداث القادمة (FOMC مثلاً) — تتطلب إعادة ترجمة واحدة (تشمل إصلاح ulong السابق).
- **النقطة التالية:** إعادة ترجمة EA مرة واحدة → التحقق من ظهور حدث قادم → P5.2 (ربط بوابة مخاطر الأخبار).

## 2026-11-16 (P5 مكتملة)
- **P5.2**: بوابة مخاطر الأخبار الحقيقية داخل A2 NewsSentinel:
  - حدث HIGH من تقويم OneRoyal المحلي ضمن نافذة `NEXUS_ECONOMIC_BLACKOUT_MIN` (افتراضي 30د) → **recommendation = AVOID** فورًا بغض النظر عن feed الأخبار البعيد
  - أحداث MODERATE+ تدخل قائمة high-impact للسياق
  - فشل ملف التقويم ليس قاتلًا (يُسجل في errors ويتابع) — مُختبَر
  - knobs بيئية بلا أرقام سحرية
- الحزمة الكاملة: **222 passed** (7 نواة + 3 بوابة).
- **النقطة التالية:** P6 — إعادة تصميم Labels (triple-barrier بتكاليف، آفاق 5/15/60د) + اختبارات منع التسرب للخصائص.

## 2026-11-16 (P6 مكتملة — قلب النظام)
- **T6.1**: `services/nexus_ml/labels.py` — Triple-barrier حقيقي:
  - TP/SL تكيّفيان مع التذبذب (×ATR لحظة الدخول) بدل أهداف ثابتة
  - **التكاليف داخل الهدف**: الدخول يدفع السبريد؛ مهلة النهاية تتطلب حركة > التكلفة (dead zone)
  - شمعة تمس الحاجزين معًا → سياسة موثقة (conservative=SL افتراضيًا)
  - `multi_horizon_labels(5/15/60)` بأعمدة منفصلة — لا خلط بين الآفاق
- **T6.2**: اختبارات تسرب:
  - قيم المؤشرات عند t متطابقة مع/إضافة مستقبل (لا look-ahead في indicators)
  - label عند t لا يتأثر بتغيير شموع بعد نافذته
- الحزمة الكاملة: **234 passed**.
- **النقطة التالية:** P7 — إعادة تدريب XGBoost/LightGBM على الـ labels الجديدة (walk-forward + baseline موثق).

## 2026-11-16 (P7/T7.1 — خط أساس موثق)
- `scripts/train_baseline.py` — قابل لإعادة الإنتاج بالكامل: DuckDB → calculate_all (نفس محرك الحي) → triple-barrier (تكلفة من مواصفات OneRoyal) → walk-forward شهري.
- **XAUUSD H1: 6378 شمعة، 6164 label**، توازن فئات صحي (39% صعود / 61% تراجع).
- 8 folds لكل أفق (h15/h60): النتائج **صادقة ومتحدة الملك حول ضعف الحافة حاليًا**:
  - h60 أفضل من h15 (auc حتى 0.65، acc 0..mid~0.53 وسط)
  - تقلب حاد بين الأشهر (acc 0.33–0.62) — طبيعي مع ~3000 عينة تدريب
  - النماذج المحفوظة تجريبية في models_store/XAUUSD/baseline_h* — **ليست للإنتاج**
- أُثبت أن خط الأنابيب كامل وسليم إحصائيًا؛ تحسين الحافة يأتي من: مزيد من البيانات + خصائص أغنى + معايرة عتبات الثقة (P8/P9).
- **النقطة التالية:** P8 — محاكاة أرباح بتكاليف حقيقية (Profit Factor/Expectancy/DD/Sharpe) على تنبؤات الـ folds.

## 2026-11-16 (P8 — نتيجة سلبية صادقة وموثقة)
- `scripts/backtest_strategy.py`: تنبؤات خارج العينة → صفقات بلوت محسوب من مواصفات OneRoyal (1% مخاطرة)، نصف سبريد + 2 نقطة انزلاق مدفوعة من الطرفين، حواجز ATR نفسها، سياسة ambiguous=SL.
- **النتيجة الحاسمة: الخسارة بعد التكاليف** (PF 0.86–0.90، توقع −$6 إلى −$9/صفقة، ~1800 صفقة OOS، h60 الأفضل).
- رفع عتبة الثقة 0.5→0.6 لا ينقذ (التقليص يقلل الخسارة فقط) — المشكلة في حافة النموذج نفسها وليس العتبة.
- الرافعة الأقوى الموثقة: مرشح النظام السعري (LGBM regime AUC 0.82+) — التداول في TRENDING فقط قد يرفع PF فوق 1.
- I-006 مسجلة (severity=high): لا اعتبار للنشر قبل PF>1 خارج العينة.
- **النقطة التالية:** P9 — Decision Engine (بوابة ثقة + مرشح نظام + بوابة تقويم) ثم إعادة قياس P8 بالاستراتيجية المقيّدة.

## 2026-11-16 (P9 مكتملة — اختراق)
- **`services/nexus_decision/`** محرك قرار منفصل بثلاث بوابات مستقلة (اقتصادية ← نظام سعري ← قناعة) ثم تحجيم من المواصفات الحقيقية + تحقق حدود SL/TP (5 اختبارات).
- **Backtest مقيّد (`--gated`, TRENDING-only)**: 
  - PF: 0.893 → **1.056** خارج العينة (h60, th=0.5, 1319 صفقة)
  - توقع/صفقة: −$6.68 → **+$3.28** · إجمالي **+$4,327** على 10k · Sharpe 0.968
- القرار D-007: **الفلتر النظامي إلزامي** في مسار القرار.
- **تحذير موثق I-007**: MaxDD −$9.6k كبير — يلزم ربط حدود يومية/تزامن من risk_rules قبل أي demo.
- **النقطة التالية:** P10 — تشغيل demo خلف المحرك (يتطلب موافقة صاحب المشروع وفق D-004).

## 2026-11-17 (المرحلة ب مكتملة — التشغيل الكامل الحي)
- **الحزمة كاملة تعمل**: 9 خدمات 200 + dashboard 307.
- **دورات الوكلاء تكتمل من أول لآخر** (التحديد=NEXUS_CYCLE_TIMEOUT_SEC=900 لأن LLM المحلي على CPU بطيء): verdict=WATCH conviction=68 ×3 — المناقشة والمحكم والمخاطر تعمل فعليًا.
- **DecisionEngine مدمج حيًا** في مستهلك بوابة nexus-risk: يفحص (اقتصادي←نظام←قناعة←حدود محفظة) لكل اقتراح BUY/SELL قبل الموافقة (fail-open ضد الأعطال).
- **إصلاحات تشغيلية**: سطر .env مكسور (dotenv)؛ انهيار GIL في nexus-news (torch threads=1)؛ شبكة WSL→redis (docker-proxy loopback فقط → redis-server أصلي داخل WSL + دعم سكربت START + portproxy).
- **النقطة التالية:** P8.5 — Dukascopy للتاريخ الطويل ثم إعادة تدريب لرفع PF.

## 2026-11-19 — P14/T14.0 + T14.1 (T0 + T1) مكتملتان
- **T0 الحماية:** branch `audit/remediation-baseline` · نسخ DB (nexus.duckdb + train_copy.duckdb) إلى `data/backups/pre_T14/` مع SHA256 · نسخة Redis ثنائية كاملة 59MB (`data/backups/pre_T14/redis/data_full/` — dump.rdb 9.4MB + appendonlydir) · خط أساس رقمي `docs/BASELINE_PRE_T14.json` (production 115,471/41,127 مكرر · train_copy 114,712/40,976).
- **T1 dedup:** حذف المكررات (إبقاء الأحدث بـ ROW_NUMBER): production 115,471→74,344 (−41,127) · train_copy 114,712→73,736 (−40,976). فهرس فريد `uq_ohlcv_bar(symbol,timeframe,timestamp)` مُنشأ في القاعدتين + تحقق إدراج مكرر يُرفض (ConstraintException). اختبار جديد `tests/test_data/test_uq_ohlcv_bar.py` — 6/6 passed.
- التالي: T2 استيراد بيانات الوسيط من `C:/Users/rd66/Downloads/بيانات حقيقيه` (M15→H1→M5→تِكات).

## 2026-11-19 — P14/T14.8 (T2) مكتملة — استيراد بيانات الوسيط الرسمي
- **التحدي الأول — اصطلاح التوقيت:** قياس تجريبي بمطابقة قيم الإغلاق أثبت: صفوف ما قبل الاستيراد من مسار البث الحي (H1/M15/M5) مخزنة بعرض +3h عن ملف الوسيط، بينما صفوف الملفات (D1/H2-H12) بعرض = وقت الملف. **الإجراء:** إزاحة −3h لصفوف H1/M15/M5 الحية (بدون تصادمات) لتوحيد الاصطلاح.
- **التحدي الثاني — بطء executemany ON CONFLICT:** استبدال بجدول مرحلي + INSERT/UPDATE جماعي — 100k صف بثوانٍ.
- **التحدي الثالث — فروقات البث الحي:** التداخل H1/M15/M5 فروقات أسعار متوسطة ~0.07$ (تجميع البث مقابل الرسمي) — اعتُمدت قيم المصدر الرسمي (--force-overlap).
- **النتيجة:** 1,032,947 صف إجمالي · XAUUSD: M15=71,381 (3 سنوات) · H1=17,856 (3 سنوات) · M5=100,000 (17 شهراً) + M1/M2/M3/M4/M6/M10/M12/M20/M30/H2/H3/H6/H8/H12/D1/W1/MN1 — كلها مطابقة لتقرير REAL_DATA_AUDIT حرفياً · **صفر مكررات** عامة (فهرس uq_ohlcv_bar يحمي) · صفر صفوف مرفوضة (فحص OHLC الصارم داخل المحلل).
- **التِكات (عينة أسبوع):** 1,991,284 تيك (2026-10-01→07) في جدول ticks — سبريد حقيقي OneRoyal: وسيط 24 نقطة (0.24$) · avg 24.44 · p95 28 · min 21 · max 49.
- سكربت دائم قابل لإعادة الاستخدام: scripts/import_broker_data.py · تقرير: docs/IMPORT_BROKER_T2.json.
- التالي: T3 عقد البيانات (bar_id + dedup stream + تحقق صارم + حارس سباق).

## 2026-11-19 — P14/T14.2 (T3) مكتملة — عقد البيانات
- وحدة مركزية `shared/bar_contract.py`: `make_bar_id` (symbol:tf:timestamp_iso) + `validate_ohlcv_bar` (مفاتيح مطلوبة + isfinite + high≥max(open,close) + low≤min(open,close) → ValueError) + `race_guard_accept` (رفض ts ≤ آخر bar معالج) + قالب dedup `nexus:features:bar:{bar_id}` بـ SET NX EX 30d.
- nexus-data: الناشر يتحقق صارماً + يبني bar_id/bar_timestamp + حارس سباق في الذاكرة لكل (symbol,tf).
- nexus-features: dedup بـ SET NX (replay نفس الحدث = معالجة واحدة) + إعادة تحقق الشمعة المستخدمة فعلياً + bar_id يمر للـ FeatureEvent وpayload.
- nexus-ml: رفض تسجيل سجل تدريب إذا آخر bar مطابق (bar_id).
- اختبارات: test_bar_contract.py 15/15 (replay/validation/race/dedup/roundtrip عبر parse_event) — الحزمة الكاملة 265 passed.

## 2026-11-19 — P14/T14.3 (T4) مكتملة — عقد Labels
- `shared/label_contract.py`: LABEL_HORIZONS_BARS موثق مركزياً + future_return/future_label (ق19.7) + validate_labeled_record (future_timestamp > timestamp + الاتجاه متسق) + label_distribution + assert_class_minimum (رفض التدريب إذا أحد الاتجاهين < NEXUS_MIN_CLASS_SAMPLES=500) + drop_last_horizon.
- scripts/train_traders_clean.py: التسمية عبر العقدة + استبعاد آخر HORIZON + طباعة التوزيع ورفض التدريب تحت الحد الأدنى.
- nexus-ml: توزيع labels في السجل يومياً/كل 500 تسمية (labels.daily_distribution).
- اختبارات: test_label_contract.py 14/14 — الحزمة الكاملة 279 passed.

## 2026-11-19 — P14/T14.5 (T5) مكتملة — sample_weight بدل التكرار
- `_fetch_training_data` (traders_api): عمود sample_weight — history=1.0، آخر 500=2.0، outcomes=5.0 — **بلا أي نسخ صفوف**.
- ml_trader: XGBClassifier.fit(sample_weight=...). dl_trader: خسارة مصنفة موزونة لكل عينة (bلا تكرار) + الأوزان تتبع الصفوف عبر oversampling.
- trade_memory: outcome يحمل trade_id + فحص تكرار قبل push (idempotency).
- اختبارات: test_sample_weight.py 2/2 — الحزمة الكاملة 281 passed.

## 2026-11-19 — P14/T14.6a (T6) مكتملة — Dataset منظم دائم
- جدول `training_dataset` في nexus.duckdb (schema_version=2): M5=98,911 / M15=33,000 / H1=8,253 صفاً — كل صف: dataset_id + feature_schema_hash + data_source + created_at + split(train/val/test) + timestamp + y + sample_weight + 24 عمود ميزات.
- split زمني 70/15/15 محفوظ في الجدول — كتل متتالية لا تعبر الحدود (اختبار).
- feature_schema_hash = sha256(feature_names.json) = 9b7d7742 — أي تغيير ميزات = dataset جديد (اختبار).
- dataset_id حتمي — إعادة البناء بنفس المدخلات = نفس الـid ونفس الأرقام (تحقق حي مزدوج).
- builder: scripts/build_training_dataset.py (يقرأ OHLCV المنظف + محرك الإنتاج + عقد T4 + assert_class_minimum).
- اختبار: tests/test_ml/test_training_dataset.py 2/2.

## 2026-11-19 — P14/T14.6b (T7) مكتملة — Walk-forward موحد
- `_fetch_training_data` (main.py): timestamps حقيقية للشمعة (bar_timestamp) بدل وقت الوصول — تحدد نافذة walk-forward الزمنية الحقيقية.
- `WalkForwardTrainer`: بذرة 42 قبل كل تمرير + فولز زمنية صارمة (val.min() > train.max() اختبار).
- **توحيد المسارين**: `_load_dataset_training_data` يقرأ من جدول training_dataset (T6) أولاً في مسار traders (NEXUS_TRAIN_DATASET_ID/أحدث dataset) مع أعمدة OHLCV الخام لـSL/TP — الـRedis fallback فقط عند غياب dataset.
- جدول training_dataset اتسع بأعمدة o_open..o_volume وأعيد بناء المجموعات الثلاث (M5/M15/H1) بنفس dataset_id الحتمي.
- اختبارات: test_walkforward_unified.py 3/3 — الحزمة الكاملة 286 passed.

## 2026-11-19 — P14/T14.6c (T8) مكتملة — التدريب الصادق الشامل
- `scripts/train_traders_clean.py` أعيد كتابته: يقرأ من training_dataset (T6) — split محفوظ — يدرّب ML+DL+RL على train فقط ويقيم **train/val/test منفصلة**.
- النتائج الصادقة (M5, ds_34e6e945): ML 0.700/0.508/**0.505** · DL 0.493/0.506/**0.511** · baseline test: majority **0.511**/last-direction 0.496 — **ML/DL على test ≈ baseline = لا حافة خارج العينة (I-006 يؤكد مرة أخرى) — النماذج ليست جاهزة للتداول الحي**.
- baseline إلزامي في metadata + metadata كاملة لكل نموذج (model_source, trained_at, training_samples, data_source, is_synthetic, feature_schema_hash, dataset_id, seed=42).
- قابلية الإعادة: تشغيلان ML بفرق **0.000** (بذرة 42) ✓ (<0.02).
- RL نظيف: PPO تدرب على 69,237 صف حقيقي (بدلاً من 268 صف قديم).
- HMM: أعيد تدريبه على 100k شمعة حقيقية من DuckDB — hmm_metadata.json (is_synthetic=False) + بوابة live ترفض synthetic إلا بإعداد صريح.

## 2026-11-19 — P14/T14.7 (T9) مكتملة — Capabilities + واجهة نظيفة
- GET /api/capabilities: كل قدرة → endpoint/الحالة الثلاثية (defined≠loaded≠used_live بمبادئ ملفات وmetadata وليس ادعاء) + صفحة /dashboard/capabilities في شريط القائمة.
- NEXUS_DATA_URL من مصدر واحد shared/service_urls.py — استُبدلت 8 قراءات متفرقة + فحص startup fail-fast (ق19.6) في nexus-api وnexus-features.
- ohlcv-source (F-06) يبقى المصدر الوحيد للتعريف بالواجهة.
- زر LogOut أُزيل (لا جلسات محلية) · زر Mod أُزيل (executor لا يوفر تعديل SL/TP — البديل إزالة).
- حذف المهجور: ModeSelector.tsx + NeonGauge.tsx + PulseIndicator.tsx + NeonBadge.tsx (+ تنظيف index exports).
- عقد trades الكامل: {"trades","total","page","page_size"} في اختبار ق19.7.
- tsc --noEmit نظيف + 286 passed.

## 2026-11-19 — P14/T14.9 (T10) مكتملة — بوابة القبول + Shadow
- قائمة ق21 موقعة بنداً-بنداً بدليل: docs/ACCEPTANCE_Q21.md.
- وضع SHADOW رسمي (shared/constants.py) + بوابة executor: mode=shadow → تسجيل shadow_trades فقط، لا تنفيذ أبداً.
- دورة تقييم shadow كاملة (offline على test split — خارج العينة): scripts/shadow_evaluate.py → docs/SHADOW_CYCLE.json — **ML 0.5053 / DL 0.5115 مقابل baseline 0.5115 → لا نموذج اجتاز → لا تفعيل (بقاء shadow-only)** — نتيجة صادقة متسقة مع I-006.
- Kill switch فعلي: POST /api/system/kill-switch (PIN) → 200 — اختبار ضمن 13 اختبار عقود.
- الحزمة الكاملة: 288 passed.
- **P14 مكتملة (T0→T10)** — الحالة: shadow-only، لا تداول حتى دورة حية متفوقة.

## 2026-11-19 — بحث الحافة (ما بعد T10) — نتيجة صادقة
- توسيع builder: --label-mode triple_barrier --horizon/--tp-atr/--sl-atr/--cost (عقد P6).
- 3 datasets جديدة: h3 cost0.30 (ds_69830339) · h12 cost0.30 (ds_66b6f59f) · h3 cost0 تشخيصي (ds_336f7c96).
- كلها أقل من majority baseline خارج العينة (0.5851<0.6092 · 0.5641<0.6457 · 0.4986<0.5587).
- **استنتاج موثق: ميزات TA الحالية بلا حافة قابلة للتداول على أي مخطط تسمية** — docs/EDGE_SEARCH_REPORT.md مع الممرات المقترحة.
- الحزمة الكاملة ما زالت خضراء (288 passed).

## 2026-11-19 — ميزة السبريد الحقيقي (تحديث بحث الحافة)
- scripts/build_spread_feature.py: spread_by_minute من 4GB تِكات (266,287 دقيقة/9 أشهر — median 0.27$).
- builder --with-spread: dataset بالسبريد (49,804 صف) — future1: ML 0.4999 < 0.5062 · triple h3: 0.5624 < 0.6025.
- **6/6 تجارب تحت baseline — ميزات TA+spread بلا حافة.** الممر التالي: meta-labeling / backtest PF اقتصادي / shadow حي.

## 2026-11-20 — تشغيل النظام الحي (بأمر المستخدم للفحص اليدوي)
- Docker/systemd في WSL معطّلان → Redis أصلي داخل WSL (--protected-mode no — كان يرفض عملاء غير loopback) مع جلسة sleep infinity للإبقاء.
- إصلاح قفل DuckDB: nexus-api يبدأ أخيراً بعد nexus-data (قفل قراءة-كتابة).
- إصلاح حي مهم: **المحدد الآلي اختار M1 (ultra-scalp) فكان يقذف كل شموع M5 التدريبية** عبر بوابة operational-TF → فصل التجميع عن البوابة (دالة _accumulate_training_history تعمل لإطار التدريب M5 دائماً).
- النتيجة الحية: كل الخدمات التسع 200 · mt5:true · features تنشر بـbar_id (عقد T3 يعمل) · **سجل التدريب يتكدس حياً (history=2 ويزيد كل 5 دقائق)** · predict يعمل (BUY 0.60) · capabilities 200 · dashboard 200.
- ملاحظة: MT5 worker انقطع مرة وأُعيد تشغيل nexus-data — أضف مراقبة إعادة اتصال لاحقاً.

## 2026-11-21 — P16.5+T16.6+T16.7 — التقويم الاقتصادي في التدريب (نتيجة صادقة)
- economic_events جدول في nexus.duckdb (P16.5): 115 حدثاً فريداً (Aug19→Nov10 — ملف MT5 OneRoyal) · مزامنة تلقائية كل 5 دقائق · endpoints /api/data/economic/{events,stats}.
- builder --with-economic (T16.6): 3 ميزات سياق حدثي لكل شمعة (دقائق لأقرب حدث عالي · مفاجأة actual−forecast آخر 24س · عدد أحداث 24س).
- dataset جديد ds_87e330fa (T16.7): 49,816 صف · ML test 0.5588 < baseline 0.6026 (و< 0.5624 بدون تقويم) — 7/7 تحت baseline.
- **تحذير عدالة مقاس:** عمق تقويم MT5 الحالي 90 يوماً فقط مقابل dataset يمتد 10 أشهر — الممر لم يُرفض نهائياً؛ القياس العادل بعد T16.4 (EA: InpDaysBack≥365).
- حوادث أثناء التنفيذ موثقة: (1) دالة الحلقة انحشرت تحت @asynccontextmanager ففشل إقلاع data — أُصلح الترتيب؛ (2) تعليق init_tables عند أول إقلاع بعد القتل المتكرر = إعادة تشغيل WAL ضخم — الفحص اليدوي 0.2s والبيانات سليمة 100% (تحقق: 115 حدث · 49,816 dataset · 1,034,662 شمعة).
- الخدمات: START-NEXUS ناجح — 9/9 خدمات 200 + dashboard 200.

## 2026-11-21 ليل — إعادة التدريب الصادقة على dataset الميزات الحقيقية
- خلل الباني مُصلح: الميزات الجديدة (سبريد+3 تقويم) لم تكن تُخزَّن أصلاً + تصفية الحثثية لتقويم MT5 (HIGH/uppercase) — dataset صحيح ds_bf6bab9b: 28 ميزة · تغطية تقويم 100% (49,816/49,816 قرب حدث).
- EA محدّث: deep import 365 يوماً × 8 عملات — 12,613 صف (892 حدثاً فريداً) 2025-11-21→2027-01-21 · مزامنة تلقائية من Common/Files.
- **إعادة التدريب (ML): test 0.5631 · val 0.5719 · train 0.7419** مقابل baseline majority 0.6026 / last-direction 0.7314 → **لا حافة حتى بميزات التقويم الحقيقية** — 8/8 تحت baseline.
- الاستنتاج: سياق الحدثي وحده لا يحل المشكلة — المسار الميتا-ليبلينغ (XGBoost على نتائج إشارة أولية) هو المرشح الوحيد المتبقي للبوابة.
