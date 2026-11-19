# T10 — بوابة قبول ق21 (قائمة موقعة بنداً-بنداً بدليل)

**التاريخ:** 2026-11-19 · **الحالة:** منفذة — بالأدلة أدناه · **المرجع:** تقرير التدقيق الخارجي ق21 + REPLY_TO_AUDIT §6

| بند ق21 | الحالة | الدليل |
|---|---|---|
| لا مكررات symbol/timeframe/timestamp | ✅ | T1: production 115,471→74,344 (−41,127) · train_copy −40,976 · **مكررات 0** (اختبار test_uq_ohlcv_bar 6/6 + فهرس uq_ohlcv_bar يرفض إدراجاً مكرراً فعلياً) |
| bar تدريبي بtimestamp وbar_id وOHLCV صالح | ✅ | T3: `shared/bar_contract.py` — bar_id=SYMBOL:TF:timestamp_iso في OHLCVEvent/FeatureEvent/sجل التدريب + تحقق isfinite + high≥max(o,c) (ValueError) — test_bar_contract 15/15 |
| labels مستقبلية + اختبار unit | ✅ | T4: `shared/label_contract.py` — ق19.7 (future_timestamp > timestamp + future_return صحيح) — test_label_contract 14/14 + التوزيع في السجل يومياً |
| رفض تدريب إذا فئة تحت الحد الأدنى | ✅ | assert_class_minimum (500/اتجاه) في train_traders_clean + build_training_dataset |
| split زمني + scaler على train فقط | ✅ | T6: split 70/15/15 محفوظ في training_dataset، كتل متتالية لا تعبر الحدود (اختبار) + DL scaler على train فقط (F-03 سابق) |
| لا oversampling في validation/test | ✅ | أُلغي بالكامل؛ DL oversampling في train فقط بعد split |
| outcome واحد لكل trade_id | ✅ | T5: idempotency في trade_memory + sample_weight (1/2/5) بدل التكرار — test_sample_weight 2/2 |
| test metrics خارج العينة مع baseline | ✅ | T8: M5 (ds_34e6e945): ML 0.700/0.508/**0.505** · DL 0.493/0.506/**0.511** · baseline test: majority 0.511/last-dir 0.496 — **الحكم الصادق: لا حافة خارج العينة** |
| قابلية الإعادة (بذرة 42) | ✅ | T8: تشغيلان ML بفرق **0.000** < 0.02 (logs/repro_check.txt) |
| metadata لكل نموذج | ✅ | models_store/XAUUSD/traders_metadata.json (model_source, trained_at, training_samples, data_source, is_synthetic, feature_schema_hash, dataset_id, seed) |
| HMM وسم synthetic\|real + منع synthetic في live | ✅ | T8: إعادة تدريب على 100k شمعة حقيقية — is_synthetic=False + بوابة NEXUS_ALLOW_SYNTHETIC_HMM في `_get_hmm_detector` |
| source في الاستجابة (F-06) | ✅ | /api/data/ohlcv-source — المصدر الوحيد في الواجهة |
| كل شاشة دون endpoint ميت + contract tests | ✅ | 13 اختبار عقود (404=فشل) + حذف المهجور (ModeSelector/NeonGauge/PulseIndicator/NeonBadge) — tsc نظيف |
| عقد trades الكامل {trades,total,page,page_size} | ✅ | T9: الاختبار يفرض الأربعة مفاتيح |
| loaded وused_live منفصلان | ✅ | T9: /api/capabilities + صفحة /dashboard/capabilities (ثلاثية بالدليل) |
| NEXUS_DATA_URL مركزي + fail-fast | ✅ | T9: shared/service_urls.py + فحص startup في nexus-api/features (ق19.6) |
| زر LogOut | ✅ | أُزيل (قرار: إخفاء — لا جلسات محلية) |
| زر Mod | ✅ | أُزيل (executor لا يوفر تعديل SL/TP بعد — البديل الإزالة حتى تنفيذ endpoint) |
| shadow mode قبل الحقيقي | ✅ (آلية + دورة) | T10: وضع SHADOW رسمي في الثوابت + بوابة executor (لا تنفيذ — تسجيل shadow_trades فقط) + دورة تقييم كاملة offline على test split (docs/SHADOW_CYCLE.json: ML 0.5053/DL 0.5115 مقابل baseline 0.5115) + kill switch endpoint فعلي 200 (اختبار) |
| Login/ManualTradePanel | ⏳ | مؤجلان بقرار صاحب المشروع الموثق (D-011 سابق) |
| تفعيل نموذج واحد بعد القبول | ❌ **غير مجتاز عمداً** | الدورة الصادقة: **لا نموذج يتجاوز baseline خارج العينة** (ML أقل، DL تعادل) — لا تفعيل حتى تظهر حافة حقيقية (I-006). البقاء shadow-only. |

## قرارات T10
1. **لا نموذج معتمد للتداول** — دورة Shadow الصادقة (14,838 صف test خارج العينة) أظهرت ML 0.5053 وDL 0.5115 مقابل baseline 0.5115. الاجتياز غير متحقق → البقاء shadow-only حتى دورة حية أفضل.
2. **وضع SHADOW جاهز تشغيلياً**: `system` mode=shadow → المنفذ يسجل shadow_trades ولا يرسل أي أمر.
3. **Kill switch فعلي**: POST /api/system/kill-switch مع PIN → 200 + بوابة في nexus-risk وexecutor (اختبار).
4. النافذة الحية لـshadow (بأدوات حية) تبقى شرط P10 — تُشغّل عند إعادة تشغيل الخدمات.

## توثيق تنفيذ الدورة
- سكربت: `scripts/shadow_evaluate.py` (بذرة 42 — قابل للإعادة) · النتيجة: docs/SHADOW_CYCLE.json
- توقيع: 2026-11-19 — وكيل التنفيذ الآلي (أمر المستخدم: "اكمل بشكل تلقائي حتى النهاية")
