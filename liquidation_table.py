"""BTC 清算熱力圖表格 (CoinGlass API v4, Model 2)

輸出：
  - 終端機印出表格
  - liquidation_table.csv  (可用 Excel 開啟)
  - liquidation_table.html (深色版面，用瀏覽器開啟，可直接截圖分享)
"""
import math
import os
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

import pandas as pd
import requests
from dotenv import load_dotenv

# ===== 資料設定 =====
SYMBOL = "BTC"
RANGE = "24h"         # API 支援：12h, 24h, 3d, 7d, 30d, 90d, 180d, 1y (沒有 4h)
BIN_MULTIPLE = 1      # 每列 = API 原生價格間距的幾倍 (1 = 最細；2、3 = 更粗)
SPAN_PCT = 5          # 只顯示現價上下幾 %
LATEST_ONLY = True    # True = 只取最新一欄(目前仍未被觸及的清算強度)

# ===== 版面設定 =====
BRAND = "加密基地"                 # 標題右側的品牌名稱 (留空 "" 就不顯示)
COIN_NAMES = {"BTC": "Bitcoin", "ETH": "Ethereum", "SOL": "Solana"}
WATERMARK_TEXT = "加密基地 版權所有 轉發必究"
WATERMARK_COLOR = "#ffffff"        # 深色底用白色；想關閉浮水印就把透明度設成 0
WATERMARK_SIZE = 22                # 字體大小
WATERMARK_OPACITY = 0.07           # 透明度，0~1，越大越明顯

# 危險度底色：25% 以下灰色；25% 以上依百分比由黃 → 橘 → 紅漸層
# (百分比, (R, G, B))，想換顏色改這裡
RISK_GRAY = (201, 204, 209)
RISK_STOPS = [(25, (255, 196, 26)), (55, (255, 150, 30)), (80, (255, 105, 45)), (100, (255, 70, 75))]

BASE_URL = "https://open-api-v4.coinglass.com"
ENDPOINT = "/api/futures/liquidation/aggregated-heatmap/model2"


# ===================== 抓資料與整理 =====================
def fetch(range_=None):
    load_dotenv()
    api_key = os.getenv("COINGLASS_API_KEY")
    if not api_key:
        raise SystemExit("找不到 COINGLASS_API_KEY，請檢查 .env 檔")
    r = requests.get(
        BASE_URL + ENDPOINT,
        headers={"accept": "application/json", "CG-API-KEY": api_key},
        params={"symbol": SYMBOL, "range": range_ or RANGE},
        timeout=60,
    )
    r.raise_for_status()
    js = r.json()
    if str(js.get("code")) != "0":
        raise RuntimeError(f"API 回傳錯誤: {js}")
    return js["data"]


def risk_percent(amounts):
    """清算強度換算成 0~100%：全表最大強度 = 100%"""
    top = amounts.max()
    if top <= 0:
        return amounts * 0.0
    return amounts / top * 100


def build_table(data):
    y_axis = data["y_axis"]
    cells = data["liquidation_leverage_data"]
    price = float(data["price_candlesticks"][-1][4])  # 最新一根 K 線收盤價

    if LATEST_ONLY:
        x_last = max(c[0] for c in cells)
        cells = [c for c in cells if c[0] == x_last]

    raw = pd.DataFrame(
        [(y_axis[int(y)], float(v)) for _, y, v in cells],
        columns=["price", "usd"],
    )

    # 每列的價格區間，必須 >= API 熱力圖本身的價格間距，否則有些列會剛好沒有資料而顯示 0
    step = float(pd.Series(y_axis).diff().median())
    bin_size = step * BIN_MULTIPLE

    raw["bin"] = ((raw["price"] - price) // bin_size).astype(int)
    by_bin = raw.groupby("bin")["usd"].sum()

    n = int(price * SPAN_PCT / 100 / bin_size)
    by_bin = by_bin.reindex(range(-n, n), fill_value=0.0)

    df = pd.DataFrame({"bin": by_bin.index, "清算強度": by_bin.values})
    df["價格"] = price + df["bin"] * bin_size + bin_size / 2
    df["清算強度(M)"] = df["清算強度"] / 1e6
    df["方向"] = df["價格"].apply(lambda p: "做空清算 ↑" if p > price else "做多清算 ↓")
    df["距現價($)"] = df["價格"] - price
    df["距現價(%)"] = df["距現價($)"] / price * 100
    df["危險度(%)"] = risk_percent(df["清算強度"])

    df = df.sort_values("價格", ascending=False).reset_index(drop=True)
    return price, df[["價格", "清算強度", "清算強度(M)", "方向", "距現價($)", "距現價(%)", "危險度(%)"]]


# ===================== 輸出 HTML =====================
# 樣式寫在這裡。這是一般字串(不是 f-string)，所以大括號只要寫一層，註解用 /* ... */
CSS = """
*{box-sizing:border-box}
html{background:#060a12}
body{
  margin:0;min-height:100vh;padding:28px 14px 40px;position:relative;color:#e8edf5;
  font-family:"Noto Sans TC","PingFang TC","Microsoft JhengHei","Heiti TC",sans-serif;
  background:
    radial-gradient(900px 420px at 88% 0%,rgba(255,150,30,.20),transparent 62%),
    radial-gradient(800px 420px at 0% 100%,rgba(0,210,170,.14),transparent 62%),
    #060a12;
}
/* 浮水印：蓋滿整個頁面 */
body::before{
  content:"";position:absolute;top:0;left:0;width:100%;height:100%;
  background-image:url("__WM__");background-repeat:repeat;pointer-events:none;z-index:9999;
}
.card{max-width:900px;margin:0 auto;position:relative}

/* ---- 上方標題區 ---- */
.head{position:relative;min-height:150px}
.deco{position:absolute;right:-30px;top:-34px;width:260px;height:190px;pointer-events:none}
.brand{display:flex;align-items:center;gap:10px;position:relative}
.logo{width:44px;height:44px;border-radius:50%;display:grid;place-items:center;
  font-size:26px;font-weight:700;color:#fff;
  background:radial-gradient(circle at 35% 30%,#ffc24d,#f08a00)}
.brand b{font-size:26px;letter-spacing:.5px}
.brand i{font-style:normal;color:#8d99ad;font-size:22px}
.title{margin:8px 0 14px;font-size:clamp(22px,4.6vw,40px);line-height:1.15;
  font-weight:800;position:relative;white-space:nowrap}              /* 標題字體大小改這裡 */
.title em{font-style:normal;color:#ffb020}
.title .sep{color:#6b7688;font-weight:300;margin:0 .15em}
.pills{display:inline-flex;align-items:center;gap:18px;padding:10px 20px;border-radius:14px;
  background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.10);
  font-size:16px;color:#cfd6e2;position:relative;flex-wrap:wrap}      /* 價格/時間那行字體大小改這裡 */
.pills b{color:#ffc24d;font-size:22px}
.pills span{display:inline-flex;align-items:center;gap:8px}
.pills svg{width:20px;height:20px}
.vline{width:1px;height:22px;background:rgba(255,255,255,.2)}

/* ---- 表格 ---- */
.tbl{margin-top:22px;border:1px solid rgba(255,190,80,.30);border-radius:16px;overflow-x:auto;
  background:rgba(10,16,28,.88);box-shadow:0 0 40px rgba(255,140,0,.08)}
table{width:100%;min-width:720px;border-collapse:collapse;font-variant-numeric:tabular-nums}
th{padding:14px 8px;font-weight:600;font-size:15px;color:#fff;
  background:rgba(255,255,255,.04);border-bottom:1px solid rgba(255,255,255,.08)}
td{padding:6px 8px;text-align:center;font-size:15px;border-bottom:1px solid rgba(255,255,255,.04)}
tr.short td{background:rgba(255,70,70,.07);color:#ff8f8f}      /* 上方(做空清算)的底色與文字色 */
tr.long td{background:rgba(40,200,120,.07);color:#5ee6a0}      /* 下方(做多清算)的底色與文字色 */
.risk{display:inline-block;min-width:96px;padding:3px 0;border-radius:6px;font-weight:700}

/* ---- 現價分隔列 ---- */
tr.mid td{padding:8px 12px;background:rgba(255,255,255,.02)}
.midbar{display:flex;align-items:center;gap:14px}
.midpill{display:inline-flex;align-items:center;gap:8px;padding:5px 16px;border-radius:999px;
  border:1px solid #f5a623;background:rgba(255,160,0,.14);color:#fff;font-weight:600;font-size:16px}
.midpill b{color:#ffc24d;font-size:20px}
.midpill .dot{width:22px;height:22px;border-radius:50%;display:grid;place-items:center;
  font-size:14px;color:#fff;background:radial-gradient(circle at 35% 30%,#ffc24d,#f08a00)}
.midline{flex:1;height:2px;background:linear-gradient(90deg,#ffb020,rgba(255,176,32,0))}

.wave{display:block;width:100%;height:70px;margin-top:14px}

/* 窄螢幕(手機)時隱藏右上角金幣，避免擋到標題 */
@media (max-width:760px){.deco{display:none}}
"""

CLOCK_ICON = ("<svg viewBox='0 0 24 24' fill='none' stroke='#cfd6e2' stroke-width='1.8'>"
              "<circle cx='12' cy='12' r='9'/><path d='M12 7v5l3 2'/></svg>")
COIN_ICON = ("<svg viewBox='0 0 24 24'><ellipse cx='12' cy='8' rx='7' ry='3' fill='#f3b43a'/>"
             "<path d='M5 8v4c0 1.7 3.1 3 7 3s7-1.3 7-3V8' fill='#d98a00'/>"
             "<path d='M5 12v4c0 1.7 3.1 3 7 3s7-1.3 7-3v-4' fill='#b86a00'/></svg>")

# 右上角的金幣與 K 線裝飾圖
DECO_SVG = """<svg class="deco" viewBox="0 0 300 220" aria-hidden="true">
<defs>
<radialGradient id="coinG" cx="35%" cy="30%" r="80%">
<stop offset="0" stop-color="#ffe08a"/><stop offset=".55" stop-color="#f0a21a"/><stop offset="1" stop-color="#b86a00"/>
</radialGradient>
<filter id="blur"><feGaussianBlur stdDeviation="10"/></filter>
</defs>
<circle cx="205" cy="120" r="82" fill="#ff9a1f" opacity=".35" filter="url(#blur)"/>
<g stroke-width="2">
<line x1="30" y1="75" x2="30" y2="135" stroke="#ff4d4d"/><rect x="24" y="88" width="12" height="30" fill="#ff4d4d"/>
<line x1="52" y1="62" x2="52" y2="118" stroke="#2ecc71"/><rect x="46" y="72" width="12" height="34" fill="#2ecc71"/>
<line x1="74" y1="78" x2="74" y2="142" stroke="#ff4d4d"/><rect x="68" y="92" width="12" height="40" fill="#ff4d4d"/>
<line x1="96" y1="58" x2="96" y2="122" stroke="#2ecc71"/><rect x="90" y="68" width="12" height="38" fill="#2ecc71"/>
<line x1="118" y1="40" x2="118" y2="100" stroke="#2ecc71"/><rect x="112" y="50" width="12" height="34" fill="#2ecc71"/>
</g>
<circle cx="205" cy="120" r="68" fill="url(#coinG)"/>
<circle cx="205" cy="120" r="56" fill="none" stroke="#fff3c4" stroke-opacity=".6" stroke-width="3"/>
<text x="205" y="148" text-anchor="middle" font-size="84" font-weight="700" fill="#fff6dc"
 font-family="Arial,sans-serif" transform="rotate(14 205 120)">&#8383;</text>
</svg>"""

WAVE_SVG = """<svg class="wave" viewBox="0 0 900 70" preserveAspectRatio="none" aria-hidden="true">
<defs><linearGradient id="waveG" x1="0" x2="1">
<stop offset="0" stop-color="#19d3b0" stop-opacity=".9"/><stop offset=".6" stop-color="#ffb020" stop-opacity=".9"/>
<stop offset="1" stop-color="#ff8a00" stop-opacity=".2"/></linearGradient></defs>
<path d="M0 55 C120 20 220 70 340 45 S560 10 700 38 S840 55 900 30" fill="none" stroke="url(#waveG)" stroke-width="2.5"/>
<path d="M0 62 C140 35 240 75 360 55 S580 25 720 50 S850 62 900 42" fill="none" stroke="url(#waveG)" stroke-width="1.5" opacity=".6"/>
</svg>"""


def watermark_url():
    """把浮水印文字做成斜向平鋪的 SVG 圖片 (data URI)。
    平鋪單元的大小會依字體大小與文字長度自動計算，所以改字體也不會被切掉。"""
    angle = 30
    c, sn = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    length = len(WATERMARK_TEXT) * WATERMARK_SIZE            # 中文字寬約等於字體大小
    w = int(length * c + WATERMARK_SIZE * sn + WATERMARK_SIZE * 4)   # 文字斜放後的寬 + 左右留白
    h = int(length * sn + WATERMARK_SIZE * c + WATERMARK_SIZE * 5)   # 文字斜放後的高 + 上下留白
    svg = (
        f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}'>"
        f"<text x='{w / 2}' y='{h / 2}' text-anchor='middle' dominant-baseline='central' "
        f"font-size='{WATERMARK_SIZE}' font-family='sans-serif' fill='{WATERMARK_COLOR}' "
        f"fill-opacity='{WATERMARK_OPACITY}' transform='rotate(-{angle} {w / 2} {h / 2})'>"
        f"{WATERMARK_TEXT}</text></svg>"
    )
    return "data:image/svg+xml;utf8," + quote(svg)


def risk_style(pct):
    """回傳 (底色, 文字色)：25% 以下灰色，以上依百分比由黃漸層到紅"""
    if pct < RISK_STOPS[0][0]:
        return "rgb(%d,%d,%d)" % RISK_GRAY, "#2a2f38"
    rgb = RISK_STOPS[-1][1]
    for (p0, c0), (p1, c1) in zip(RISK_STOPS, RISK_STOPS[1:]):
        if pct <= p1:
            t = (pct - p0) / (p1 - p0)
            rgb = tuple(round(a + (b - a) * t) for a, b in zip(c0, c1))
            break
    return "rgb(%d,%d,%d)" % rgb, ("#ffffff" if pct >= 80 else "#2b1700")


def fmt_money(x):
    return f"{'+' if x >= 0 else '−'}${abs(x):,.0f}"


def fmt_pct(x):
    return f"{'+' if x >= 0 else '−'}{abs(x):.2f}%"


def _title_html(range_label):
    title = f"{SYMBOL}清算熱力圖數據 <span class='sep'>|</span> <em>{range_label}</em>"
    if BRAND:
        title += f" <span class='sep'>|</span> <em>{BRAND}</em>"
    return title


def _logo_char():
    return "&#8383;" if SYMBOL == "BTC" else SYMBOL[:1]


def _card_shell(inner_after_title, sfx, range_label):
    """標題區 + 內容 + 底部波浪。sfx 用來讓同一頁多張卡片的 SVG id 不重複"""
    coin_name = COIN_NAMES.get(SYMBOL, SYMBOL)
    deco = DECO_SVG.replace("coinG", "coinG" + sfx).replace("blur", "blur" + sfx)
    wave = WAVE_SVG.replace("waveG", "waveG" + sfx)
    return f"""<div class="card">
<div class="head">
{deco}
<div class="brand"><span class="logo">{_logo_char()}</span><b>{SYMBOL}</b><i>/ {coin_name}</i></div>
<div class="title">{_title_html(range_label)}</div>
{inner_after_title[0]}
</div>
{inner_after_title[1]}
{wave}
</div>"""


def render_card(price, df, sfx="", range_label=None):
    """產生一張完整的清算卡片 (HTML 片段)"""
    range_label = range_label or RANGE
    now = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M")

    rows = []
    prev_short = None
    for _, r in df.iterrows():
        is_short = r["方向"].startswith("做空")
        if prev_short is True and not is_short:      # 由上方(空)切換到下方(多)時，插入現價分隔列
            rows.append(
                "<tr class='mid'><td colspan='7'><div class='midbar'>"
                f"<span class='midpill'><span class='dot'>{_logo_char()}</span>當前價格 <b>${price:,.0f}</b></span>"
                "<span class='midline'></span></div></td></tr>"
            )
        prev_short = is_short

        bg, fg = risk_style(r["危險度(%)"])
        rows.append(
            f"<tr class='{'short' if is_short else 'long'}'>"
            f"<td>${r['價格']:,.0f}</td>"
            f"<td>{r['清算強度']:,.0f}</td>"
            f"<td>{r['清算強度(M)']:.1f}M</td>"
            f"<td>{r['方向']}</td>"
            f"<td>{fmt_money(r['距現價($)'])}</td>"
            f"<td>{fmt_pct(r['距現價(%)'])}</td>"
            f"<td><span class='risk' style='background:{bg};color:{fg}'>{r['危險度(%)']:.0f}%</span></td>"
            "</tr>"
        )

    heads = ["價格 (USDT)", "清算強度", "清算強度 (M)", "方向", "距當前價", "距當前價 %", "危險度 %"]
    head_html = "".join(f"<th>{c}</th>" for c in heads)

    pills = f"""<div class="pills">
<span>{COIN_ICON}當前價格: <b>${price:,.0f}</b></span><span class="vline"></span>
<span>{CLOCK_ICON}採集時間(UTC+8): {now}</span>
</div>"""
    table = f"<div class='tbl'><table><tr>{head_html}</tr>{''.join(rows)}</table></div>"
    return _card_shell((pills, table), sfx, range_label)


def render_error_card(range_label, sfx="", message="資料暫時無法取得，請稍後重新整理。"):
    box = f"<div class='tbl' style='padding:40px 16px;text-align:center;color:#cfd6e2'>{message}</div>"
    return _card_shell(("", box), sfx, range_label)


def page_html(body, title, extra_css="", head_extra=""):
    css = (CSS + extra_css).replace("__WM__", watermark_url())
    return f"""<!DOCTYPE html><html lang="zh-Hant"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{head_extra}<title>{title}</title>
<style>{css}</style></head><body>
{body}
</body></html>"""


def render_html(price, df, path):
    """單一頁面版本 (給 liquidation_table.py 單獨執行用)"""
    body = render_card(price, df)
    with open(path, "w", encoding="utf-8") as f:
        f.write(page_html(body, f"{SYMBOL} 清算熱力圖數據"))


def main():
    data = fetch()
    price, df = build_table(data)

    pd.set_option("display.width", 200)
    pd.set_option("display.max_rows", None)
    print(f"當前價格: {price:,.0f}")
    print(df.round(2).to_string(index=False))

    df.to_csv("liquidation_table.csv", index=False, encoding="utf-8-sig")
    render_html(price, df, "liquidation_table.html")
    print("\n已輸出 liquidation_table.csv 與 liquidation_table.html")


if __name__ == "__main__":
    main()
