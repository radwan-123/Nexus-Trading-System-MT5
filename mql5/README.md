# MQL5 — Economic Calendar Export (P4)

## التثبيت (خطوات يدوية مطلوبة — الترجمة تحتاج MetaEditor الرسومي)
1. انسخ `mql5/economic_calendar_export.mq5` إلى مجلد بيانات MT5:
   `File → Open Data Folder` في المنصة → `MQL5\Experts\`
2. افتح MetaEditor (F4) → افتح الملف → **Compile (F7)** — يجب أن يظهر `0 errors`
3. في MT5: اسحب الـ EA على أي شارت (يفضل XAUUSD) وفعّل **Allow DLL: غير مطلوب** — لا يستخدم DLL
   - إعدادات مقترحة: `InpDaysBack=90`, `InpTimerSeconds=300`, `InpMinImportance=2`, `InpCurrencies=USD`
4. تأكد أن خيار **Tools → Options → Charts/Community → Economic Calendar** مفعّل في المنصة

## المخرجات
- `MQL5\Files\nexus_economic_events.csv` (FILE_COMMON → عند `Terminal\Common\Files`) — أعمدة موثقة في ترويسة الملف:
  event_id, event_name, country, currency, importance, time_broker, time_utc, server_offset_sec,
  actual_raw/actual, forecast/previous/revised (raw + normalized ÷1e6), change_id, fetched_at_utc, source
- `nexus_calendar_state.txt` — آخر Change ID (استئناف بلا إعادة تحميل التاريخ)

## التحقق (T4.2 — فحص نطاق التاريخ لدى OneRoyal)
بعد التشغيل، افحص سجل Experts tab ثم أرسل لي أول/آخر تاريخ وعدد الصفوف — سأحفظه في progress.json.

## منع التسرب (مواءمة المرحلة 5)
- CSV يحفظ **وقت الوسيط + UTC + فرق التوقيت عند الجلب** — لا توجد دمج عمياء
- القيم المخزنة: raw + normalized؛ القيمة غير المتاحة = فراغ (لا صفر)
- Python لاحقًا (P5) سيقرأ الحدث فقط في نافذة `[fetched_at, ...]` للاستدلال الحي، وسيبني point-in-time snapshots للتدريب
