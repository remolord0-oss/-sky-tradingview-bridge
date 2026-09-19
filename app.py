import os, json, sqlite3
from datetime import datetime, timezone
from pathlib import Path
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse

DB = Path(os.getenv('DB_PATH', 'sky_tv.db'))
SECRET = os.getenv('TV_WEBHOOK_SECRET', '')
app = FastAPI(title='Sky Global Academy TradingView Bridge', version='1.0.0')


def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    con = db()
    con.execute('''CREATE TABLE IF NOT EXISTS events (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      received_at TEXT NOT NULL,
      event TEXT NOT NULL,
      symbol TEXT,
      ticker TEXT,
      timeframe TEXT,
      side TEXT,
      trigger_type TEXT,
      entry REAL,
      sl REAL,
      tp1 REAL,
      tp2 REAL,
      tp3 REAL,
      confidence REAL,
      result_r REAL,
      reason TEXT,
      payload TEXT NOT NULL
    )''')
    con.commit(); con.close()

init_db()


def check_secret(payload):
    if SECRET and payload.get('secret') != SECRET:
        raise HTTPException(status_code=401, detail='Invalid webhook secret')


@app.get('/health')
def health():
    return {'ok': True, 'service': 'sky-tv-bridge', 'time': datetime.now(timezone.utc).isoformat()}


@app.post('/webhook')
async def webhook(request: Request):
    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail='Body must be valid JSON')
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail='JSON object required')
    check_secret(payload)
    event = str(payload.get('event', 'unknown'))
    con = db()
    con.execute('''INSERT INTO events
      (received_at,event,symbol,ticker,timeframe,side,trigger_type,entry,sl,tp1,tp2,tp3,confidence,result_r,reason,payload)
      VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''', (
        datetime.now(timezone.utc).isoformat(), event,
        payload.get('symbol'), payload.get('ticker'), payload.get('timeframe'),
        payload.get('side'), payload.get('trigger_type'), payload.get('entry'),
        payload.get('sl'), payload.get('tp1'), payload.get('tp2'), payload.get('tp3'),
        payload.get('confidence'), payload.get('result_r'), payload.get('reason'),
        json.dumps(payload, separators=(',', ':'))
    ))
    con.commit(); con.close()
    return {'ok': True, 'event': event}


@app.get('/api/events')
def events(limit: int = 100):
    limit = max(1, min(limit, 1000))
    con = db(); rows = con.execute('SELECT * FROM events ORDER BY id DESC LIMIT ?', (limit,)).fetchall(); con.close()
    return [dict(r) for r in rows]


@app.get('/api/stats')
def stats():
    con = db()
    signals = con.execute("SELECT COUNT(*) FROM events WHERE event='ict_m15_multi_agent_signal'").fetchone()[0]
    closes = con.execute("SELECT COUNT(*) FROM events WHERE event='ict_m15_multi_agent_trade_close'").fetchone()[0]
    wins = con.execute("SELECT COUNT(*) FROM events WHERE event='ict_m15_multi_agent_trade_close' AND result_r > 0").fetchone()[0]
    losses = con.execute("SELECT COUNT(*) FROM events WHERE event='ict_m15_multi_agent_trade_close' AND result_r <= 0").fetchone()[0]
    total_r = con.execute("SELECT COALESCE(SUM(result_r),0) FROM events WHERE event='ict_m15_multi_agent_trade_close'").fetchone()[0]
    by_trigger = con.execute("SELECT COALESCE(trigger_type,'UNKNOWN') t, COUNT(*) n, COALESCE(SUM(result_r),0) r FROM events WHERE event='ict_m15_multi_agent_signal' GROUP BY t ORDER BY n DESC").fetchall()
    con.close()
    wr = (wins / closes * 100) if closes else 0
    return {'signals':signals,'closed_trades':closes,'wins':wins,'losses':losses,'win_rate':round(wr,2),'total_r':round(total_r,2),'by_trigger':[dict(r) for r in by_trigger]}


@app.get('/', response_class=HTMLResponse)
def dashboard():
    return '''<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Sky TV Bridge</title><style>body{font-family:system-ui;margin:20px;max-width:900px} .grid{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}.card{border:1px solid #ddd;border-radius:12px;padding:14px}.n{font-size:26px;font-weight:700}table{width:100%;border-collapse:collapse;margin-top:20px}td,th{padding:8px;border-bottom:1px solid #ddd;text-align:left}@media(max-width:650px){.grid{grid-template-columns:repeat(2,1fr)}}</style></head><body><h2>Sky Global Academy — TradingView Bridge</h2><div class="grid" id="cards"></div><h3>Latest Events</h3><table><thead><tr><th>Time</th><th>Event</th><th>Symbol</th><th>Side</th><th>Trigger</th><th>R</th></tr></thead><tbody id="rows"></tbody></table><script>async function load(){let s=await (await fetch('/api/stats')).json();document.getElementById('cards').innerHTML=[['Signals',s.signals],['Closed',s.closed_trades],['Win rate',s.win_rate+'%'],['Total R',s.total_r]].map(x=>`<div class="card"><div>${x[0]}</div><div class="n">${x[1]}</div></div>`).join('');let e=await (await fetch('/api/events?limit=50')).json();document.getElementById('rows').innerHTML=e.map(x=>`<tr><td>${new Date(x.received_at).toLocaleString()}</td><td>${x.event}</td><td>${x.ticker||''}</td><td>${x.side||''}</td><td>${x.trigger_type||''}</td><td>${x.result_r??''}</td></tr>`).join('')}load();setInterval(load,10000)</script></body></html>'''
