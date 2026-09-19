# Sky Global Academy — TradingView V18 Bridge

ده Webhook Collector جاهز يستقبل Alerts من مؤشر ICT-M15-MULTI-AGENT-V18.1 ويخزنها في SQLite ويعرض Dashboard بسيط.

## 1) تشغيل محلي

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
set TV_WEBHOOK_SECRET=CHANGE_THIS_TO_A_RANDOM_TOKEN   # Windows CMD
# أو: export TV_WEBHOOK_SECRET=CHANGE_THIS_TO_A_RANDOM_TOKEN
uvicorn app:app --host 0.0.0.0 --port 8000
```

افتح `/` للـDashboard و`/health` للاختبار.

## 2) مهم جدًا لـTradingView

TradingView يحتاج URL عام عبر HTTPS للـWebhook. الـURL النهائي سيكون:

`https://YOUR-DOMAIN/webhook`

ضع نفس قيمة `TV_WEBHOOK_SECRET` في Input داخل المؤشر وفي السيرفر.

TradingView يقبل Webhooks على HTTP POST، ويجب أن يكون الـJSON صالحًا حتى يصل كـ`application/json`. المنافذ المدعومة للـWebhook هي 80 و443، وTradingView يلغي الطلب إذا استغرق السيرفر أكثر من 3 ثوانٍ.

## 3) إعداد Alert في TradingView

- أضف مؤشر V18.1 للشارت.
- فعّل Webhook URL في Alert.
- ضع: `https://YOUR-DOMAIN/webhook`
- استخدم شرط `ICT-M15-V18 Trade Signal` أو اختر `Any alert() function call` إذا أردت استقبال OPEN وCLOSE lifecycle events.
- لا تضع كلمات مرور أو بيانات دخول للوسيط داخل الرسالة.

## 4) ماذا نستقبل؟

### OPEN
`ict_m15_multi_agent_signal`

يحمل: symbol, timeframe, side, trigger_type, entry, SL, TP1/2/3, confidence, agents, POI وغيرها.

### CLOSE
`ict_m15_multi_agent_trade_close`

يحمل: side, result_r, reason (SL/TP3/TIMEOUT), total R, wins/losses.

## 5) المرحلة التالية

بعد وصول بيانات حقيقية، نستخدم `/api/stats` و`/api/events` لتحليل:

- Win rate حسب Trigger
- Total R حسب Trigger
- A+ vs EARLY vs MOMENTUM
- Boom vs Crash
- عدد الإشارات لكل يوم
- أسباب الخروج

وبعدها نعدل V18 بناءً على البيانات بدل تخمين الـthresholds.

## 6) ربط ChatGPT مباشرة

الـBridge مصمم بحيث يمكن لاحقًا وضع MCP/API أمامه. لكن استخدام Custom MCP داخل ChatGPT يعتمد على خطة ChatGPT/Workspace التي تدعم Developer Mode وfull MCP؛ لذلك لا نفترض أن الحساب الحالي يستطيع الاتصال المباشر من داخل تطبيق iPhone.
