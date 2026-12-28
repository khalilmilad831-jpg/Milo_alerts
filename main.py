import os, json, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

def get_data(interval, rng):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/GC%3DF?interval={interval}&range={rng}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    d = json.load(urllib.request.urlopen(req))["chart"]["result"][0]
    q = d["indicators"]["quote"][0]
    rows = []
    for i, t in enumerate(d["timestamp"]):
        if None not in (q["open"][i], q["high"][i], q["low"][i], q["close"][i]):
            rows.append((t, q["open"][i], q["high"][i], q["low"][i], q["close"][i]))
    return rows[:-1]

def ema(vals, n):
    k = 2 / (n + 1); e = vals[0]; out = [e]
    for v in vals[1:]:
        e = v * k + e * (1 - k); out.append(e)
    return out

def atr_adx(rows, n=14):
    trs, pdms, mdms = [], [], []
    for i in range(1, len(rows)):
        h, l = rows[i][2], rows[i][3]
        ph, pl, pc = rows[i-1][2], rows[i-1][3], rows[i-1][4]
        trs.append(max(h-l, abs(h-pc), abs(l-pc)))
        up, dn = h-ph, pl-l
        pdms.append(up if up > dn and up > 0 else 0)
        mdms.append(dn if dn > up and dn > 0 else 0)
    atr = sum(trs[-n:]) / n
    pdi = 100 * (sum(pdms[-n:]) / n) / atr
    mdi = 100 * (sum(mdms[-n:]) / n) / atr
    return atr, 100 * abs(pdi-mdi) / (pdi+mdi)

def send(msg):
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat = os.environ["TELEGRAM_CHAT_ID"]
    data = json.dumps({"chat_id": chat, "text": msg}).encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage",
        data=data, headers={"Content-Type": "application/json"})
    urllib.request.urlopen(req)

m5 = get_data("5m", "5d")
h1 = get_data("60m", "1mo")
h1_closes = [r[4] for r in h1]
ema50_h1 = ema(h1_closes, 50)[-1]
up_trend = h1_closes[-1] > ema50_h1
dn_trend = h1_closes[-1] < ema50_h1
atr, adx = atr_adx(m5)
t, o, h, l, c = m5[-1]
hour = datetime.fromtimestamp(t, ZoneInfo("Asia/Beirut")).hour
session = 9 <= hour < 23

print(f"price={c:.2f} adx={adx:.1f} up={up_trend} dn={dn_trend}")

signal = sl = tp = None
if session and adx > 20 and up_trend:
    for j in range(len(m5)-2, len(m5)-32, -1):
        if m5[j][4] < m5[j][1] and m5[j+1][4] > m5[j][2]:
            if l <= m5[j][2] and c > m5[j][2]:
                signal, sl = "BUY", m5[j][3] - atr * 0.2
                tp = c + (c - sl) * 1.5
            break

if session and adx > 20 and dn_trend:
    for j in range(len(m5)-2, len(m5)-32, -1):
        if m5[j][4] > m5[j][1] and m5[j+1][4] < m5[j][3]:
            if h >= m5[j][3] and c < m5[j][3]:
                signal, sl = "SELL", m5[j][2] + atr * 0.2
                tp = c - (sl - c) * 1.5
            break

if signal and 0 < abs(c - sl) <= 12:
    icon = "🟢" if signal == "BUY" else "🔴"
    send(f"{icon} {signal} دهب 5m\nدخول: {c:.2f}\nSL: {sl:.2f}\nTP: {tp:.2f}\nADX: {adx:.1f}")
else:
    print("ما في إشارة هلّق")
send("test")
