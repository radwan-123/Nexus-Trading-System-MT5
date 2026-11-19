# تقرير المرحلة صفر — التدقيق الشامل (Phase 0 Audit)
## Nexus Trading System MT5 · XAUUSD · OneRoyal
تاريخ التدقيق: 2026-11-16 · بيئة الفحص: الجهاز المحلي (المشروع متوقف للتطوير)
قاعدة التصنيف: **A** موجود ومتحقق من عمله فعليًا · **B** موجود بالكود ولم يُختبر تشغيله · **C** ذُكر في الوثائق فقط · **D** غير موجود · **E** يحتاج تطوير/إصلاح

---

## 1) البنية الفعلية المكتشفة

9 خدمات Python (FastAPI) + Redis Streams + DuckDB + Dashboard (Next.js 14):

| الخدمة | المنفذ | الحالة المُتحقَّقة هذه الجلسة |
|---|---|---|
| nexus-data | 9001 | **A** — بث ticks + شموع MT5 حية، DuckDB، + محرك الاستيراد التزايدي الجديد (backfill) مُختبر عمليًا |
| nexus-features | 9002 | **A** — يعمل، يحسب المؤشرات حيًا ويغذي nexus-features:history في Redis |
| nexus-api | 9000 | **A** — صحي، Redis+DuckDB متصلان، واجهة REST كاملة |
| nexus-ml | 9003 | **A** — تدريب walk-forward نجح فعليًا (5 folds)، نماذج XGBoost/LGBM/Anomaly/RF محمّلة وتنشر إشارات |
| nexus-agents | 9004 | **A** — دورات تعمل، LangGraph بـ 13 وكيلًا، LLM المحلي (Ollama llama3.2:3b) مُتحقق منه |
| nexus-news | 9005 | **B** — صحي لكن مصدره غير مثبت (لا مفتاح API) |
| nexus-risk | 9006 | **B** — صحي، لم يُختبر قرار رفض/قبول فعلي مُسجل |
| nexus-executor | 9007 | **A** — متصل بـ MT5، حسابات demo، أرسل/أدار صفقات paper |
| nexus-monitor | 9008 | **B** — صحي، لم تُراجع تنبيهاته |

Dashboard: **A** — يعمل، صفحات: Trading, Strategies, Models, Compare, History, Data Import, Settings. البناء (next build) ناجح.

## 2) ما هو موجود ويعمل فعليًا (A)

- **الاتصال MT5 عبر OneRoyal**: worker معزول (`mt5_worker.py`) يمنع انهيار الخدمة، إعادة اتصال تلقائية مُختبرة (حدث انقطاع عابر وتراجع بنجاح).
- **البيانات التاريخية**: 5000+ شمعة H1 (يناير→نوفمبر 2026) + M5/M15/H4/D1 عبر الاستيراد التزايدي — لم يعد يعيد تحميل نفس الشموع (مثبت: تشغيل ثانٍ حمّل 10 شموع فقط).
- **سجل الاستيراد الدائم** (Redis registry) + نقطة توقف عند الإغلاق + شاشة Data Import في الداشبورد (بعد إصلاح CORS).
- **هندسة الخصائص**: 24 عمودًا (EMA/RSI/MACD/ADX/Bollinger/Stoch/ATR/tick flow…) في `nexus_features/indicators.py` — نفس المحرك للتدريب والاستدلال الحي (لا تسرب مخطط).
- **التدريب walk-forward**: 5 folds فعلية بأبعاد زمنية (6 أشهر تدريب + 1 تحقق)، حفظ في `models_store/XAUUSD/`.
- **نشر إشارات ML حية**: `Signal published [ml_ensemble]: XAUUSD BUY conf=0.54 regime=MEDIUM` — مسار كامل من التدريب إلى الإشارة.
- **مجلس الوكلاء**: 13 وكيلًا (A0–A12) عبر LangGraph، دورات كل ~2 دقيقة، بوابة جلسات (OFF_HOURS توقف صحيح)، مناقشة bull/bear + محكّم + بوابة مخاطر.
- **LLM محلي مجاني**: Ollama llama3.2:3b مُتحقق منه (JSON صحيح خلال ~15 ثانية) — لا اعتماد على مفتاح خارجي.
- **اتجاه الورق (paper)**: مفروض في `.env` والـ START يمنع غيره.
- **Redis**: حاوية docker بأقراص دائمة (AOF) مُختبرة عبر عدة إيقاف/تشغيل.
- **المكتبات مثبتة وتعمل**: MetaTrader5, pandas, numpy, xgboost, lightgbm, torch 2.15.0+cpu, sklearn, duckdb, langchain/langgraph, openai-compatible (Ollama).

## 3) موجود بالكود ولم يُختبر تشغيله (B)

| المكوّن | الملف | الملاحظة |
|---|---|---|
| LSTM sequence model | `nexus_ml/models/lstm_sequence.py` | تُخطى التدريب (فئة واحدة في النافذة القصيرة) — يحتاج بيانات أكثر |
| FinBERT sentiment | `nexus_ml/models/finbert_sentiment.py` | غير محمّل |
| HMM regime | `nexus_ml/models/hmm_regime.py` + `models_store/hmm_regime.pkl` | ملف موجود، لم يُتحقق من استدعائه حيًا |
| PPO (RL) | `models_store/traders/rl_ppo.pkl` | مُدرّب سطحيًا (360 episodes، win_rate=0) — غير صالح للاستخدام |
| Backtester | `nexus_ml/backtester.py` | موجود — لم يُشغَّل اختبار تاريخي فعلي بتكاليف تنفيذ |
| Smart routing | `nexus_executor/smart_routing.py` | موجود، غير مُثبت |
| Anti-tilt / correlation checker | `nexus_risk/anti_tilt.py`, `correlation_checker.py` | موجودان، قرار الرفض غير مُوثق بتجربة حية |
| IBKR/CCXT connectors | `nexus_data/*_connector.py` | بديلات، معطلة عمدًا (ENABLE_*=فارغ) — مقبول |
| الاختبارات | `tests/` — **133 اختبارًا** | لم تُنفَّذ كحزمة في هذه الجلسة (النظام متوقف) — مطلوب تشغيلها لرفعها إلى A |
| Deep-learning pages | `dashboard/deep-learning`, `reinforcement-learning` | واجهات موجودة تعرض ما يقدمه nexus-ml فقط |

## 4) مذكور في الوثائق فقط (C) / غير موجود (D)

- **التقويم الاقتصادي MT5 (MQL5 CalendarValueHistory...)**: **D** — لا يوجد أي مكون MQL5 في المستودع (لا مجلد MQL5/ ولا ملف .mq5). Python lib لا توفر Calendar.
- **Tick history من OneRoyal (copy_ticks_range)**: **B/D** — الكود يبني شموع M1 من التيكات الحية فقط؛ لم يُختبر استخراج تاريخ تيكات من الوسيط.
- **مواصفات العقد الحقيقية (SYMBOL_TRADE_TICK_VALUE…)**: **B** — الحسابات تستخدم إعدادات عامة؛ لم تُوثق قراءة مواصفات OneRoyal الفعلية وتخزينها.
- **عمق السوق (MarketBook)**: **D** — غير موجود.
- **Dukascopy كمصدر تاريخ مجاني**: **D** — غير موجود (قرار لاحق حسب الحاجة).
- **FRED / ALFRED**: **D** — غير موجود (مجاني وممكن لاحقًا).
- **Strategy Tester integration**: **D** — غير موجود.

## 5) يحتاج تطويرًا/إصلاحًا (E)

1. **نافذة تاريخ ML قصيرة**: أحدث تدريب ناجح استخدم ~5000 شمعة H1 ≈ 10 أشهر؛ يُحدَّث تلقائيًا مع الاستيراد اليومي.
2. **LSTM لا يُدرَّب** حتى تتنوع فئات الـ labels في نافذة التدريب — مرتبط بـ (1) وتصميم الـ labels.
3. **Labels الأحادية**: الهدف الحالي اتجاه الشمعة التالية فقط — المطلوب (حسب الملحق) Triple-barrier / TP-before-SL / آفاق متعددة (5/15/60 د).
4. **التقويم الاقتصادي**: من الصفر (MQL5 EA → CSV → Python `nexus-economic`).
5. **مواصفات العقد الديناميكية**: قراءة `symbol_info` من OneRoyal وحساب اللوت منها.
6. **سجل التنفيذ الموحد**: الوسيط يسجل صفقاته في DuckDB لكن ربط Order/Deal/Position والانزلاق الفعلي غير موثق.
7. **تشغيل حزمة الاختبارات الـ133** وتوثيق نتائجها.
8. **sentiment/news**: يعمل بدون مفتاح؟ يجب إثبات مصدر مجاني أو تعطيله رسميًا.

## 6) تصنيف قدرات MT5/Python (الملحق الهندسي)

| الفئة | الوظائف | القرار |
|---|---|---|
| متاح ويعمل | copy_rates_from_pos (worker)، symbol_info_tick، positions/orders، order_send، إعادة الاتصال | **إبقاء** |
| متاح في Python API ولم يُستثمر | **copy_ticks_range** (تاريخ تيكات)، **symbol_info** (مواصفات العقد)، **order_calc_profit/order_calc_margin/order_check**، history_deals_get (سجل التنفيذ)، copy_rates_range (جُرب: الوسيط يرفض النوافذ البعيدة للم5) | **أولوية دمج مباشر، بلا MQL5** |
| يحتاج MQL5 | كل دوال **Calendar***، MarketBook (إن دعمه OneRoyal) | **نموذج أولي MQL5 → CSV → Python** |
| يعتمد على OneRoyal | تاريخ التيكات، عمق السوق، جودة التاريخ بعيد المدى، سبريد حقيقي تاريخي | اختبار توفر قبل أي بناء |
| اختياري/مؤجل | iCustom/مؤشرات MT5 (Python يحسبها بالفعل)، OnBookEvent، PPO | مؤجل |

## 7) خطة التنفيذ (أولويات + تبعيات + مخاطر — كلها مجانية)

| # | المرحلة | التبعية | المخاطر | التكلفة |
|---|---|---|---|---|
| 0.5 | تشغيل حزمة الاختبارات (133) + توثيق نتائج | — | منخفض | 0 |
| 1 | مواصفات XAUUSD الفعلية من OneRoyal + حساب لوت/قيمة نقطة/OrderCheck | — | منخفض | 0 |
| 2 | استخراج تاريخ التيكات (copy_ticks_range) واختبار جودته لدى OneRoyal | — | متوسط (قد لا يوفر تاريخًا) | 0 |
| 3 | سجل التنفيذ الموحد (Order/Deal/Position/انزلاق) | 1 | منخفض | 0 |
| 4 | نموذج أولي MQL5 للتقويم الاقتصادي (CalendarValueHistory + Change ID → CSV) | MT5 terminal | متوسط (نطاق التاريخ لدى الوسيط غير مضمون) | 0 |
| 5 | `nexus-economic` كاملة (جداول + منع تسرب point-in-time + خصائص الأحداث) | 4 | متوسط | 0 |
| 6 | إعادة تصميم Labels (triple-barrier، آفاق 5/15/60د، تكاليف داخل الهدف) + إثراء الخصائص | 1,2 | متوسط (إعادة تدريب) | 0 |
| 7 | إعادة تدريب XGBoost/LightGBM خط أساس موثق + LSTM تدريجيًا | 6 | منخفض | 0 (CPU) |
| 8 | Backtesting بتكاليف حقيقية + walk-forward صارم | 6,7 | متوسط | 0 |
| 9 | Decision Engine منفصل + Risk Engine بصلاحيات إعدادات معتمدة | 7 | منخفض | 0 |
| 10 | Demo على OneRoyal + مراقبة انزلاق/أداء | 9 | متوسط | 0 |
| 11 | PPO + محاكي واقعي | نجاح 7–10 | عالٍ | 0 |
| 12 | Dukascopy/FRED كمصادر مجانية مساندة (اختياري، مع هوية مصدر منفصلة) | 2,4 | منخفض | 0 |

**أوزان خطة التطوير (لنظام التتبع):** البيانات والمخاطر 35% · النماذج والتدريب 25% · الاختبارات 15% · التقويم الاقتصادي 10% · الواجهات والتتبع 10% · محاكاة/RL 5%.

## 8) قرارات مطلوبة من صاحب المشروع قبل المرحلة التالية

1. اعتماد ترتيب المراحل أعلاه (أو تعديله).
2. بناء صفحة "خطة التطوير" في الداشبورد مع `docs/DEVELOPMENT_PLAN.md` + `PROGRESS_LOG.md` + `DECISIONS.md` + `RESUME_STATE.md` (الملحق الثالث) — التصميم مقترح: ملف `docs/progress.json` كمصدر وحيد للحقيقة تقرأه الصفحة من nexus-api.
3. تأكيد أن حساب OneRoyal الحالي **demo** ولن يُنفَّذ أمر حقيقي قبل المرحلة 10.
