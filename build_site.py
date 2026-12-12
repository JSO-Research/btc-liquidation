"""產生「加密基地 戰情室」網站 (新版)

流程：抓資料 (data_layer.py) → 畫成網頁 (dashboard.py) → 加密 (protect.py) → 輸出 site/

執行後會輸出：
  site/index.html      網站首頁 (單一檔案；開啟密碼保護時會是加密過的)
  site/hero-bg.webp    戰情室頁首圖片
  site/login-bg.webp   登入畫面背景圖 (有密碼保護時)

需要與 data_layer.py、dashboard.py、liquidation_table.py、protect.py 放在同一個資料夾，
.env 需有 COINGLASS_API_KEY；開啟密碼保護時還需要 SITE_USERS (每行一組 帳號:密碼)。
"""
import os
import shutil

from dotenv import load_dotenv

import dashboard
import data_layer
import liquidation_table as lt
import protect

# ===== 可調整設定 =====
REFRESH_SECONDS = 60         # 網頁開著時，每幾秒檢查一次有沒有新資料 (資料本身多久更新，看 cron-job.org 的排程)
UPDATE_NOTE = "資料約每 5 分鐘更新一次"   # 頁尾說明，要和排程頻率一致
PROTECT = True               # True = 需要帳號密碼才能看；False = 公開 (不加密)
HERO_IMG = "hero-bg.webp"    # 戰情室頁首圖片 (放在和程式同一層)；找不到就改用文字版頁首
LOGIN_BG = "login-bg.webp"   # 登入畫面的背景圖；找不到就改用簡易登入畫面
OUT_DIR = "site"


def main():
    load_dotenv()
    users_text = os.getenv("SITE_USERS", "")
    if PROTECT:
        # 先檢查帳號清單，有問題就直接停止，不浪費 API 次數；寧可不發布，也不要不小心公開
        if not users_text.strip():
            raise SystemExit("已開啟密碼保護，但找不到 SITE_USERS (帳號清單)，不更新網站")
        protect.parse_users(users_text)
    os.makedirs(OUT_DIR, exist_ok=True)

    # 全部熱力圖都失敗時，這行會直接停止，不覆蓋網站，讓舊的版本繼續顯示
    payload = data_layer.build_payload()

    hero = os.path.exists(HERO_IMG)
    if hero:
        shutil.copy(HERO_IMG, f"{OUT_DIR}/{HERO_IMG}")
    else:
        print(f"提醒：找不到 {HERO_IMG}，頁首改用文字版")

    html = dashboard.build_dashboard_html(
        payload,
        watermark=lt.watermark_url(),
        note=UPDATE_NOTE,
        hero=hero,
        refresh=REFRESH_SECONDS,
    )

    if PROTECT:
        scene = os.path.exists(LOGIN_BG)
        if scene:
            shutil.copy(LOGIN_BG, f"{OUT_DIR}/login-bg.webp")
        else:
            print(f"提醒：找不到 {LOGIN_BG}，改用簡易登入畫面")
        html = protect.build_locked_page(html, users_text, scene=scene)
        print("已加密，需要帳號密碼才能查看")

    with open(f"{OUT_DIR}/index.html", "w", encoding="utf-8") as f:
        f.write(html)
    # 診斷用：記錄這一版建置的時間 (網址 /version.txt 可直接打開看，不含任何資料內容)
    with open(f"{OUT_DIR}/version.txt", "w", encoding="utf-8") as f:
        f.write("build " + payload.get("updated", "") + "\n")
    print(f"\n已輸出 {OUT_DIR}/index.html")


if __name__ == "__main__":
    main()
