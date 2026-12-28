
import os, json, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

def get_data(interval, rng):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/GC=F?interval={interval}&range={rng}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    d = json.load(urllib.request.urlopen(req))["chart"]["result"][0]
    q = d["indicators"]["quote"][0]
    rows = []
    for i, t in enumerate(d["timestamp"]):
        if q["close"][i] is not None:
            rows.append((t, q["open"][i], q["high"][i], q["low"][i], q["close"][i]))
    return rows[:-1]  # آخر شمعة مسكرة بس

def ema(vals, n):
    k = 2 / (n + 1)
    e = vals[0]
    out = [e]
    for v in vals[1:]:
        e = v * k + e * (1 - k)
        out.append(e)
    return out

def rsi(closes, n=14):
    gains, losses = [], []
    for i in range(1, len(closes)):
        diff = closes[i] - closes[i-1]
        gains.append(max(diff, 0)); losses.append(max(-diff, 0))
    ag = sum(gains[-n:]) / n; al = sum(losses[-n:]) / n
    return 100 if al == 0 else 100 - 100 / (1 + ag / al)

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
    adx = 100 * abs(pdi-mdi) / (pdi+mdi) if pdi+mdi else 0
    return atr, adx

def send(msg):
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat = os.environ["TELEGRAM_CHAT_ID"]
    data = json.dumps({"chat_id": chat, "text": msg}).encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=data, headers={"Content-Type": "application/json"})
    urllib.request.urlopen(req)

m15 = get_data("15m", "5d")
h1 = get_data("60m", "1mo")
closes = [r[4] for r in m15]
ema20 = ema(closes, 20)
h1_closes = [r[4] for r in h1]
ema50_h1 = ema(h1_closes, 50)[-1]
up_trend = h1_closes[-1] > ema50_h1
dn_trend = h1_closes[-1] < ema50_h1
r = rsi(closes)
atr, adx = atr_adx(m15)
t, o, h, l, c = m15[-1]
hour = datetime.fromtimestamp(t, ZoneInfo("Asia/Beirut")).hour
session = 9 <= hour < 23
cross_up = closes[-2] <= ema20[-2] and c > ema20[-1]
cross_dn = closes[-2] >= ema20[-2] and c < ema20[-1]

print(f"price={c:.2f} rsi={r:.1f} adx={adx:.1f} up={up_trend} session={session}")

buy = session and adx > 20 and up_trend and c > o and 50 < r < 65 and cross_up
sell = session and adx > 20 and dn_trend and c < o and 35 < r < 50 and cross_dn

if buy:
    sl = min(x[3] for x in m15[-5:]) - atr * 0.1
    d = c - sl
    if 0 < d <= 10:
        send(f"🟢 BUY دهب\nدخول: {c:.2f}\nستوب: {sl:.2f}\nهدف: {c + d*2:.2f}")
elif sell:
    sl = max(x[2] for x in m15[-5:]) + atr * 0.1
    d = sl - c
    if 0 < d <= 10:
        send(f"🔴 SELL دهب\nدخول: {c:.2f}\nستوب: {sl:.2f}\nهدف: {c - d*2:.2f}")
else:
    print("ما في إشارة هلق")
