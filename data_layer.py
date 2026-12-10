"""
資料層：把 CoinGlass 的資料，整理成新版「戰情室」畫面需要的格式 (payload)

做三件事：
  1. 抓熱力圖 (Model 2)，整理成現價 ±10% 的「價格 / 清算強度」清單
  2. 抓爆倉歷史 (主要交易所合計，單位：美元)，加總成 12H ~ 90D 各自的多單／空單爆倉
  3. 把兩者組成 payload，交給 dashboard.py 畫成網頁

需要與 liquidation_table.py 放在同一個資料夾，.env 需有 COINGLASS_API_KEY。
單獨執行 (python data_layer.py) 會把結果摘要印在終端機，方便檢查數字。
"""
import json
import os
import time
from datetime import datetime, timedelta, timezone

import requests
from dotenv import load_dotenv

import liquidation_table as lt

# ===== 可調整設定 =====
# (API 時間範圍, 按鈕名稱)
RANGES = [("12h", "12H"), ("24h", "24H"), ("3d", "3D"), ("7d", "7D"), ("30d", "30D"), ("90d", "90D")]
DEFAULT_TAB = "24h"
SPAN_PCT = 10          # 熱力圖只取現價上下幾 %
SYMBOL = lt.SYMBOL     # 目前是 BTC

# 實際爆倉：各分頁要用「哪種時間間隔、加總最近幾筆」。
# 12h / 24h / 3d 共用同一次 1 小時資料，30d / 90d 共用同一次 1 天資料，所以只需要 3 次請求。
LIQ_PLAN = {
    "12h": ("1h", 12),
    "24h": ("1h", 24),
    "3d": ("1h", 72),
    "7d": ("4h", 42),
    "30d": ("1d", 30),
    "90d": ("1d", 90),
}
# 多交易所合計 (名稱不支援的會被略過，不會報錯)
EXCHANGES = "Binance,OKX,Bybit,Bitget,Gate,Hyperliquid,BingX,Bitmex,Deribit,Coinbase,Kraken,KuCoin,HTX,MEXC"
LIQ_ENDPOINT = "/api/futures/liquidation/aggregated-history"
TZ8 = timezone(timedelta(hours=8))


# ===================== 熱力圖 =====================
def heatmap_bins(data):
    """沿用原本的 build_table，只是把範圍放寬到 ±SPAN_PCT%。
    回傳 (現價, 每格價格區間, [[價格, 清算強度], ...])。"""
    old = lt.SPAN_PCT
    lt.SPAN_PCT = SPAN_PCT
    try:
        price, df = lt.build_table(data)
    finally:
        lt.SPAN_PCT = old
    df = df.sort_values("價格").reset_index(drop=True)
    prices = df["價格"].tolist()
    bin_size = (prices[1] - prices[0]) if len(prices) > 1 else 0.0
    bins = [[round(float(p), 1), int(round(float(v)))] for p, v in zip(df["價格"], df["清算強度"])]
    return float(price), float(bin_size), bins


# ===================== 實際爆倉 =====================
def fetch_liq_history(interval, limit):
    """多交易所合計的爆倉歷史，回傳每個時間間隔一筆的 list"""
    load_dotenv()
    key = os.getenv("COINGLASS_API_KEY")
    if not key:
        raise SystemExit("找不到 COINGLASS_API_KEY，請檢查 .env 檔")
    r = requests.get(
        lt.BASE_URL + LIQ_ENDPOINT,
        headers={"accept": "application/json", "CG-API-KEY": key},
        params={"symbol": SYMBOL, "exchange_list": EXCHANGES, "interval": interval, "limit": limit},
        timeout=60,
    )
    r.raise_for_status()
    js = r.json()
    if str(js.get("code")) != "0":
        raise RuntimeError(f"爆倉 API 回傳錯誤: {js}")
    return js["data"]


def sum_liq(rows, n):
    """加總最近 n 筆的多單、空單爆倉金額 (美元)"""
    rows = rows[-n:]
    if not rows:
        return None
    long_ = sum(float(x.get("aggregated_long_liquidation_usd") or 0) for x in rows)
    short = sum(float(x.get("aggregated_short_liquidation_usd") or 0) for x in rows)
    return {"long": long_, "short": short, "n": len(rows)}


def load_liquidations():
    """依 LIQ_PLAN 抓爆倉資料；每種間隔只請求一次。回傳 {範圍: {long, short, n} 或 None}"""
    need = {}
    for _, (interval, n) in LIQ_PLAN.items():
        need[interval] = max(need.get(interval, 0), n)
    cache = {}
    for interval, limit in need.items():
        try:
            cache[interval] = fetch_liq_history(interval, limit)
            print(f"[爆倉 {interval}] 取得 {len(cache[interval])} 筆")
        except Exception as e:
            print(f"[爆倉 {interval}] 失敗: {e}")
            cache[interval] = None
        time.sleep(1.2)
    out = {}
    for key, (interval, n) in LIQ_PLAN.items():
        rows = cache.get(interval)
        out[key] = sum_liq(rows, n) if rows else None
    return out


# ===================== 組成 payload =====================
def build_payload(ranges=None):
    ranges = ranges or RANGES
    liq = load_liquidations()
    out, ok = [], 0
    for key, label in ranges:
        item = {"key": key, "label": label, "ok": False, "price": 0, "bin": 0, "bins": [], "liq": liq.get(key)}
        try:
            data = lt.fetch(key)
            price, bin_size, bins = heatmap_bins(data)
            item.update({"ok": True, "price": price, "bin": bin_size, "bins": bins})
            ok += 1
            print(f"[{key}] 完成，現價 {price:,.0f}，{len(bins)} 格")
        except SystemExit:
            raise
        except Exception as e:  # 單一範圍失敗，不影響其他分頁
            print(f"[{key}] 熱力圖失敗: {e}")
        out.append(item)
        time.sleep(1.2)
    if ok == 0:
        raise SystemExit("所有時間範圍的熱力圖都抓取失敗，不產生網頁")
    # 各範圍的 K 線週期不同，抓到的「現價」會差幾美元；統一用最短範圍 (最新) 的價格，所有分頁顯示一致
    ref = next(x["price"] for x in out if x["ok"])
    for x in out:
        if x["ok"]:
            x["price"] = ref
    print(f"統一現價：{ref:,.0f}")
    return {
        "symbol": SYMBOL,
        "brand": lt.BRAND,
        "updated": datetime.now(TZ8).strftime("%Y-%m-%d %H:%M"),
        "default": DEFAULT_TAB,
        "ranges": out,
    }


def main():
    p = build_payload()
    print("\n===== 檢查摘要 =====")
    for r in p["ranges"]:
        if r["ok"]:
            vals = [b[1] for b in r["bins"]]
            up = sum(b[1] for b in r["bins"] if b[0] > r["price"])
            dn = sum(vals) - up
            liq = r["liq"]
            liq_txt = (f"爆倉 多 ${liq['long'] / 1e6:,.1f}M / 空 ${liq['short'] / 1e6:,.1f}M ({liq['n']} 筆)" if liq else "爆倉：無資料")
            print(f"{r['label']:>4} 現價 {r['price']:,.0f} | 格寬 {r['bin']:.0f} | 上方強度 {up / 1e6:,.0f}M / 下方 {dn / 1e6:,.0f}M | {liq_txt}")
        else:
            print(f"{r['label']:>4} 無資料")
    os.makedirs("data", exist_ok=True)
    with open("data/payload.json", "w", encoding="utf-8") as f:
        json.dump(p, f, ensure_ascii=False)
    print("\n已存到 data/payload.json (只存在你的電腦)")


if __name__ == "__main__":
    main()
