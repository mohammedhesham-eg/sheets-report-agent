# وكيل تقارير Google Sheets

وكيل بايثون بيقرأ أرقام من Google Sheets (أو CSV محلي لو مفيش اتصال)، يطلع ملخص يومي بالعربي، يكشف الأرقام الشاذة، ويبعت التقرير على ملف / تليجرام / إيميل بجدولة يومية.

**بيشتغل من غير أي مفاتيح**: بدون إعدادات بيقرأ `data/sample.csv` ويكتب التقرير في `output/`. لا توجد اعتماديات خارجية (مكتبة بايثون القياسية فقط، بايثون 3.9+).

## تشغيل سريع
```bash
PYTHONPATH=src python -m sheets_report_agent --once          # بيانات تجريبية
PYTHONPATH=src python -m sheets_report_agent --csv my.csv --once
PYTHONPATH=src python -m sheets_report_agent --schedule      # يوميًا الساعة SCHEDULE_TIME
python -m unittest discover -s tests -v                      # التيستات
```

## شكل البيانات
أعمدة: `date` (YYYY-MM-DD) و`metric` (اسم المؤشر) و`value` (رقم). الصفوف التالفة بتتسجل في اللوج وتتخطى.

## ربط Google Sheets
اضبط `SHEET_ID` في `.env` (من رابط الشيت) واجعل الشيت "أي حد معاه الرابط يقدر يشوف". القراءة بتتم عبر تصدير CSV العام، فمفيش API key. لو الشيت خاص أو الاتصال فاشل، الوكيل بيعيد المحاولة ثم يرجع للـ CSV المحلي ويسجل ذلك. (الشيت الخاص يحتاج Service Account وهو غير مدعوم حاليًا.)

## كشف الشذوذ
لكل مؤشر، قيمة آخر يوم تتقارن بتاريخ الأيام السابقة بـ modified z-score (على أساس الوسيط وMAD)، والعتبة `Z_THRESHOLD` (افتراضي 3.5). لازم `MIN_HISTORY` يوم تاريخ على الأقل (افتراضي 5). لو التاريخ ثابت تمامًا، أي انحراف أكبر من 5٪ يعتبر شاذ.

## القنوات
`CHANNELS=file,telegram,email`. ملف `output/report-<date>.txt` بيتكتب دايمًا كنسخة أمان. فشل قناة لا يوقف الباقي، وكود الخروج 2 لو أي قناة فشلت. تليجرام يحتاج `TELEGRAM_BOT_TOKEN` و`TELEGRAM_CHAT_ID`، والإيميل يحتاج `SMTP_*` و`MAIL_TO`.

## معالجة الأخطاء والتسجيل
- إعادة محاولة بتأخير متضاعف (`RETRIES`, `BACKOFF_SECONDS`) للقراءة والإرسال.
- أي خطأ في تشغيل مجدول يتسجل ولا يوقف الجدولة.
- اللوج في الكونسول وفي `LOG_FILE`.

## Docker
```bash
docker build -t sheets-report-agent .
docker run --env-file .env -v $(pwd)/output:/app/output sheets-report-agent          # مجدول
docker run --env-file .env -v $(pwd)/output:/app/output sheets-report-agent --once   # مرة واحدة
```

## هيكل المشروع
`src/sheets_report_agent/`: `sources` (قراءة) · `analysis` (تلخيص وشذوذ) · `report` (صياغة عربي) · `senders` (قنوات) · `scheduler` · `retry` · `config`.
