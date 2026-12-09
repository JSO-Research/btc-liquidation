"""產生多分頁清算網站 (12H / 24H / 7D)

執行後會輸出：
  site/index.html     網站首頁 (單一檔案，含三個分頁)
  data/*.csv          各時間範圍的資料 (只存在你的電腦，不會放上網站)

需要與 liquidation_table.py、protect.py 放在同一個資料夾，.env 需有
COINGLASS_API_KEY；開啟密碼保護時還需要 SITE_USERS (每行一組 帳號:密碼)。
"""
import os
import shutil
import time

from dotenv import load_dotenv

import liquidation_table as lt
import protect

# ===== 可調整設定 =====
# (API 時間範圍, 按鈕名稱)。API 只支援 12h, 24h, 3d, 7d, 30d, 90d, 180d, 1y，沒有 4h
RANGES = [("12h", "12H"), ("24h", "24H"), ("3d", "3D"), ("7d", "7D"), ("30d", "30D"), ("90d", "90D")]
DEFAULT_TAB = "24h"          # 打開網站時預設顯示哪一個分頁
REFRESH_SECONDS = 300        # 網頁開著時，每幾秒自動抓一次最新資料 (資料本身多久更新，看 update.yml 的排程)
UPDATE_NOTE = "資料約每 30 分鐘更新一次"   # 頁尾說明，要和排程頻率一致
PROTECT = True               # True = 需要帳號密碼才能看；False = 公開 (不加密)
LOGIN_BG = "login-bg.webp"   # 登入畫面的背景圖 (放在和程式同一層)；找不到就改用簡易登入畫面
OUT_DIR = "site"
DATA_DIR = "data"

TAB_CSS = """
.tabs{max-width:900px;margin:0 auto 18px;display:flex;flex-wrap:wrap;gap:10px;position:relative;z-index:2}
.tab{font:inherit;cursor:pointer;padding:10px 22px;border-radius:999px;font-size:17px;font-weight:700;
  color:#cfd6e2;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.14)}
.tab:hover{background:rgba(255,255,255,.12)}
.tab.active{color:#2b1700;background:linear-gradient(90deg,#ffc24d,#ff9a1f);border-color:transparent}
.panel{display:none}
.panel.active{display:block}
.foot{max-width:900px;margin:12px auto 0;text-align:center;color:#6b7688;font-size:13px;line-height:1.7}
"""

TAB_JS = """
(function () {
  var DEFAULT = "__DEFAULT__";
  var tabs = document.querySelectorAll(".tab");
  var panels = document.querySelectorAll(".panel");
  function show(id) {
    if (!document.getElementById("panel-" + id)) { id = DEFAULT; }
    tabs.forEach(function (t) { t.classList.toggle("active", t.dataset.tab === id); });
    panels.forEach(function (p) { p.classList.toggle("active", p.id === "panel-" + id); });
  }
  tabs.forEach(function (t) {
    t.addEventListener("click", function () {
      history.replaceState(null, "", "#" + t.dataset.tab);
      show(t.dataset.tab);
    });
  });
  window.addEventListener("hashchange", function () { show(location.hash.slice(1)); });
  show(location.hash.slice(1));

  // ---- 自動更新：定時抓最新版；切回此分頁 (手機從背景回來) 時，過期也會立刻更新 ----
  var EVERY = __REFRESH__ * 1000, loadedAt = Date.now();
  // ---- 無感更新：背景抓新版、解密後只替換表格內容，不重新載入頁面 (不閃、不跳、保留分頁與捲動位置) ----
  var lastC = null, busy = false;
  function b64(s) { return Uint8Array.from(atob(s), function (c) { return c.charCodeAt(0); }); }
  function hex(buf) { return Array.from(new Uint8Array(buf)).map(function (x) { return x.toString(16).padStart(2, "0"); }).join(""); }
  async function decryptPage(D, user, pass) {
    var enc = new TextEncoder();
    var uname = user.trim().normalize("NFKC").toLowerCase();
    var id = hex(await crypto.subtle.digest("SHA-256", enc.encode("uid:" + uname))).slice(0, 16);
    var e = D.u[id];
    var base = await crypto.subtle.importKey("raw", enc.encode(uname + "\\n" + pass.normalize("NFC")), "PBKDF2", false, ["deriveKey"]);
    var dk = await crypto.subtle.deriveKey({ name: "PBKDF2", salt: b64(e.s), iterations: D.it, hash: "SHA-256" }, base, { name: "AES-GCM", length: 256 }, false, ["decrypt"]);
    var raw = await crypto.subtle.decrypt({ name: "AES-GCM", iv: b64(e.n) }, dk, b64(e.k));
    var ck = await crypto.subtle.importKey("raw", raw, "AES-GCM", false, ["decrypt"]);
    return new TextDecoder().decode(await crypto.subtle.decrypt({ name: "AES-GCM", iv: b64(D.n) }, ck, b64(D.c)));
  }
  async function softRefresh() {
    var r = await fetch(location.pathname + "?t=" + Date.now(), { cache: "no-store" });
    var t = await r.text(), html = t;
    if (t.indexOf("var DATA = ") >= 0) {                      // 有密碼保護：先解密
      var s = t.indexOf("var DATA = ") + 11, e = t.indexOf(";\\nfunction b64", s);
      var D = JSON.parse(t.slice(s, e));
      if (D.c === lastC) { return; }                          // 沒有新版就什麼都不做
      var c = JSON.parse(sessionStorage.getItem("cred"));
      html = await decryptPage(D, c.u, c.p);
      lastC = D.c;
    }
    var doc = new DOMParser().parseFromString(html, "text/html");
    doc.querySelectorAll(".panel").forEach(function (np) {
      var op = document.getElementById(np.id);
      if (op) { op.innerHTML = np.innerHTML; }
    });
    var nf = doc.querySelector(".foot"), of = document.querySelector(".foot");
    if (nf && of) { of.innerHTML = nf.innerHTML; }
  }
  function refresh() {
    if (busy) { return; }
    busy = true; loadedAt = Date.now();
    softRefresh().catch(function () { location.reload(); })    // 萬一失敗，退回整頁重新載入
      .then(function () { busy = false; });
  }
  setInterval(function () { if (!document.hidden && Date.now() - loadedAt >= EVERY) { refresh(); } }, 15000);
  document.addEventListener("visibilitychange", function () {
    if (!document.hidden && Date.now() - loadedAt >= EVERY) { refresh(); }
  });
})();
"""


def main():
    load_dotenv()
    users_text = os.getenv("SITE_USERS", "")
    if PROTECT:
        # 先檢查帳號清單，有問題就直接停止，不浪費 API 次數；寧可不發布，也不要不小心公開
        if not users_text.strip():
            raise SystemExit("已開啟密碼保護，但找不到 SITE_USERS (帳號清單)，不更新網站")
        protect.parse_users(users_text)
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(DATA_DIR, exist_ok=True)

    panels = []
    ok = 0
    for i, (rng, label) in enumerate(RANGES):
        try:
            data = lt.fetch(rng)
            price, df = lt.build_table(data)
            df.to_csv(f"{DATA_DIR}/liquidation_{rng}.csv", index=False, encoding="utf-8-sig")
            card = lt.render_card(price, df, sfx=str(i), range_label=rng)
            ok += 1
            print(f"[{rng}] 完成，現價 {price:,.0f}")
        except Exception as e:  # 單一時間範圍失敗，不影響其他分頁
            print(f"[{rng}] 失敗: {e}")
            card = lt.render_error_card(rng, sfx=str(i))
        panels.append(f'<section class="panel" id="panel-{rng}">{card}</section>')
        time.sleep(1.2)  # 避免連續請求太快

    if ok == 0:
        # 全部失敗就不要覆蓋網站，讓舊的版本繼續顯示
        raise SystemExit("三個時間範圍都抓取失敗，不更新網站")

    tabs = "".join(
        f'<button class="tab" data-tab="{rng}">{label}</button>' for rng, label in RANGES
    )
    foot = (
        '<div class="foot">清算強度為模型的相對強度，不是實際清算金額；危險度 = 該列強度 ÷ 全表最大強度<br>'
        f"資料來源：CoinGlass ｜ {UPDATE_NOTE} ｜ 僅供參考，不構成投資建議</div>"
    )
    body = f'<div class="tabs">{tabs}</div>{"".join(panels)}{foot}<script>{TAB_JS.replace("__DEFAULT__", DEFAULT_TAB).replace("__REFRESH__", str(REFRESH_SECONDS))}</script>'

    html = lt.page_html(body, f"{lt.SYMBOL} 清算熱力圖", extra_css=TAB_CSS)

    if PROTECT:
        # 帳號密碼放在環境變數 SITE_USERS (GitHub Secret / 本機 .env)，每行一組：帳號:密碼
        scene = os.path.exists(LOGIN_BG)
        if scene:
            shutil.copy(LOGIN_BG, f"{OUT_DIR}/login-bg.webp")
        else:
            print(f"提醒：找不到 {LOGIN_BG}，改用簡易登入畫面")
        html = protect.build_locked_page(html, users_text, scene=scene)
        print("已加密，需要帳號密碼才能查看")
    with open(f"{OUT_DIR}/index.html", "w", encoding="utf-8") as f:
        f.write(html)
    print(f"\n已輸出 {OUT_DIR}/index.html")


if __name__ == "__main__":
    main()
