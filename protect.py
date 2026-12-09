"""帳號密碼保護：把整個網頁加密，訪客輸入正確的帳號密碼後，才會在瀏覽器裡解開並顯示。

運作方式 (全部都是靜態檔案，不需要伺服器)：
  1. 每次建置時隨機產生一把「內容金鑰」，用它把整個網頁加密 (AES-256-GCM)。
  2. 對每個帳號，用「帳號 + 密碼」經過 PBKDF2 (60 萬次) 算出一把金鑰，專門用來鎖住內容金鑰。
  3. 公開的 index.html 只含：登入畫面 + 加密後的資料。沒有帳號密碼就看不到內容。

帳號清單放在 GitHub Secret (SITE_USERS)，每行一組，格式：  帳號:密碼
"""
import base64
import hashlib
import json
import secrets
import unicodedata

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ITERATIONS = 600_000      # 越大越難被暴力破解，但登入時也會稍微慢一點
MIN_PASSWORD_LEN = 10     # 密碼最短長度 (不符合就拒絕建置)


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def _norm_user(name: str) -> str:
    return unicodedata.normalize("NFKC", name.strip()).lower()


def _norm_pass(pw: str) -> str:
    return unicodedata.normalize("NFC", pw)


def parse_users(text: str):
    """解析帳號清單：每行 帳號:密碼 (以第一個冒號分隔，密碼裡可以有冒號)"""
    text = text.replace("\\n", "\n")          # 支援寫在 .env 裡的 \n
    users, seen = [], set()
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            raise SystemExit(f"帳號清單格式錯誤 (每行要是 帳號:密碼)：{line[:1]}***")
        name, pw = line.split(":", 1)
        uname = _norm_user(name)
        if not uname:
            raise SystemExit("帳號清單裡有空白的帳號名稱")
        if uname in seen:
            raise SystemExit(f"帳號重複 (不分大小寫)：{name}")
        if len(pw) < MIN_PASSWORD_LEN:
            raise SystemExit(f"帳號「{name}」的密碼太短，至少要 {MIN_PASSWORD_LEN} 個字元")
        seen.add(uname)
        users.append((uname, pw))
    if not users:
        raise SystemExit("帳號清單是空的")
    return users


# ---------------------------------------------------------------------------
# 登入畫面
#   SHELL_SCENE：用附圖 (login-bg.webp) 當背景，真正的輸入欄位疊在圖上對應位置
#   SHELL_PLAIN：找不到背景圖時的備用簡易版
# 兩者共用同一段登入 / 解密的 JavaScript (JS_CORE)
# ---------------------------------------------------------------------------
JS_CORE = """
var DATA = __DATA__;
function b64(s){return Uint8Array.from(atob(s),function(c){return c.charCodeAt(0);});}
function hex(buf){return Array.from(new Uint8Array(buf)).map(function(x){return x.toString(16).padStart(2,"0");}).join("");}
async function unlock(user, pass){
  var enc = new TextEncoder();
  var uname = user.trim().normalize("NFKC").toLowerCase();
  var pw = pass.normalize("NFC");
  var id = hex(await crypto.subtle.digest("SHA-256", enc.encode("uid:" + uname))).slice(0,16);
  var e = DATA.u[id];
  if(!e){ throw new Error("no user"); }
  var base = await crypto.subtle.importKey("raw", enc.encode(uname + "\\n" + pw), "PBKDF2", false, ["deriveKey"]);
  var dk = await crypto.subtle.deriveKey({name:"PBKDF2", salt:b64(e.s), iterations:DATA.it, hash:"SHA-256"},
    base, {name:"AES-GCM", length:256}, false, ["decrypt"]);
  var raw = await crypto.subtle.decrypt({name:"AES-GCM", iv:b64(e.n)}, dk, b64(e.k));
  var ck = await crypto.subtle.importKey("raw", raw, "AES-GCM", false, ["decrypt"]);
  var plain = await crypto.subtle.decrypt({name:"AES-GCM", iv:b64(DATA.n)}, ck, b64(DATA.c));
  return new TextDecoder().decode(plain);
}
function show(html){
  var y = 0; try{ y = parseInt(sessionStorage.getItem("sy") || "0", 10) || 0; sessionStorage.removeItem("sy"); }catch(x){}
  document.open(); document.write(html); document.close();
  if(y){ setTimeout(function(){ window.scrollTo(0, y); }, 0); }
}
var form = document.getElementById("f");
var btn = document.getElementById("b");
var errBox = document.getElementById("err");
var eye = document.getElementById("eye");
var btnLabel = btn.innerHTML;
form.addEventListener("submit", async function(ev){
  ev.preventDefault();
  var u = document.getElementById("u").value, p = document.getElementById("p").value;
  btn.disabled = true; btn.textContent = "驗證中…"; errBox.textContent = "";
  try{
    var html = await unlock(u, p);
    try{ sessionStorage.setItem("cred", JSON.stringify({u:u,p:p})); }catch(x){}
    show(html);
  }catch(x){
    errBox.textContent = "帳號或密碼錯誤";
    btn.disabled = false; btn.innerHTML = btnLabel;
    form.classList.remove("shake"); void form.offsetWidth; form.classList.add("shake");
  }
});
if(eye){
  eye.addEventListener("click", function(){
    var p = document.getElementById("p");
    var reveal = p.type === "password";
    p.type = reveal ? "text" : "password";
    eye.classList.toggle("on", reveal);
  });
}
(async function(){   // 同一個分頁重新整理時，自動沿用剛剛的登入
  try{
    var c = JSON.parse(sessionStorage.getItem("cred") || "null");
    if(c){ show(await unlock(c.u, c.p)); }
  }catch(x){ try{ sessionStorage.removeItem("cred"); }catch(y){} }
})();
"""

# 欄位位置都以「附圖的像素座標 (圖寬 1850 x 圖高 850)」換算成百分比，所以圖片怎麼縮放，欄位都會跟著對齊。
# 想微調位置，改下面 .fld / #fu / #fp / #b / #err 的數字即可 (單位是圖片上的像素)。
SHELL_SCENE = """<!DOCTYPE html><html lang="zh-Hant"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>會員登入</title>
<style>
/* --s = 「圖片上 1 像素」在螢幕上的實際大小；橫向螢幕以圖片寬為準，直式手機以圖片高為準，並確保欄位不被裁掉 */
:root{--s:min(max(calc(100vw / 1850), calc(100vh / 850)), calc(100vw / 400))}
*{box-sizing:border-box}
html,body{margin:0;height:100%}
body{overflow:hidden;background:#050912;color:#e8edf5;
 font-family:"Noto Sans TC","PingFang TC","Microsoft JhengHei","Heiti TC",sans-serif}
.stage{position:absolute;left:50%;top:50%;width:calc(var(--s) * 1850);height:calc(var(--s) * 850);
 transform:translate(-50%,-50%);background:#050912 url("login-bg.webp") center / 100% 100% no-repeat}

/* 輸入欄位 (蓋在圖上原本的欄位位置) */
.fld{position:absolute;left:calc(743 / 1850 * 100%);width:calc(364 / 1850 * 100%);height:calc(59 / 850 * 100%);
 background:#141822;border:1px solid rgba(165,168,178,.62);border-radius:calc(var(--s) * 13);
 display:flex;align-items:center;transition:box-shadow .15s,border-color .15s}
.fld:focus-within{border-color:#ffb020;
 box-shadow:0 0 0 1px rgba(255,176,32,.55),0 0 calc(var(--s) * 18) rgba(255,160,0,.38)}
#fu{top:calc(414 / 850 * 100%)}
#fp{top:calc(484 / 850 * 100%)}
.fld svg.ic{flex:none;width:calc(var(--s) * 26);height:calc(var(--s) * 26);margin-left:calc(var(--s) * 19);
 fill:none;stroke:#d5d9e1;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}
.fld input{flex:1;min-width:0;height:100%;margin-left:calc(var(--s) * 16);padding:0;border:0;outline:0;background:transparent;
 color:#fff;font:inherit;font-size:max(16px,calc(var(--s) * 21))}
#fp input{margin-right:calc(var(--s) * 4)}
.fld input::placeholder{color:#8c919c}
.fld input:-webkit-autofill{-webkit-text-fill-color:#fff;box-shadow:0 0 0 1000px #141822 inset;caret-color:#fff}
#eye{flex:none;width:calc(var(--s) * 52);height:100%;padding:0;border:0;background:transparent;cursor:pointer;
 display:grid;place-items:center}
#eye svg{width:calc(var(--s) * 28);height:calc(var(--s) * 28);fill:none;stroke:#aab0bc;stroke-width:1.7;
 stroke-linecap:round;stroke-linejoin:round}
#eye:hover svg{stroke:#ffc24d}
#eye .open{display:none}
#eye.on .open{display:block}
#eye.on .shut{display:none}

/* 登入按鈕 */
#b{position:absolute;left:calc(745 / 1850 * 100%);top:calc(566 / 850 * 100%);
 width:calc(360 / 1850 * 100%);height:calc(57 / 850 * 100%);border:0;cursor:pointer;
 font:inherit;font-size:max(17px,calc(var(--s) * 25));font-weight:800;letter-spacing:.06em;color:#1a1200;
 background:linear-gradient(180deg,#ffd84d 0%,#ffb21a 48%,#f58f00 100%);
 box-shadow:inset 0 1px 0 rgba(255,255,255,.65),inset 0 -2px 0 rgba(150,70,0,.35);
 clip-path:polygon(calc(var(--s) * 7) 0,calc(100% - var(--s) * 7) 0,100% calc(var(--s) * 7),
  100% calc(100% - var(--s) * 7),calc(100% - var(--s) * 7) 100%,calc(var(--s) * 7) 100%,
  0 calc(100% - var(--s) * 7),0 calc(var(--s) * 7));
 transition:filter .15s}
#b:hover{filter:brightness(1.1) saturate(1.1)}
#b:active{filter:brightness(.95)}
#b:disabled{filter:grayscale(.3) brightness(.85);cursor:wait}
#b span{display:inline-block;margin-left:.35em;font-weight:600}

/* 錯誤訊息 */
#err{position:absolute;left:0;width:100%;top:calc(632 / 850 * 100%);text-align:center;
 color:#ff8f8f;font-size:max(14px,calc(var(--s) * 18));text-shadow:0 0 8px rgba(0,0,0,.8)}

@keyframes shake{0%,100%{transform:translateX(0)}20%{transform:translateX(-7px)}40%{transform:translateX(7px)}
 60%{transform:translateX(-5px)}80%{transform:translateX(5px)}}
.shake .fld{animation:shake .4s}
noscript p{position:absolute;bottom:20px;width:100%;margin:0;text-align:center;color:#ffb020}
</style></head><body>
<div class="stage">
<form id="f" autocomplete="on">
<div class="fld" id="fu">
<svg class="ic" viewBox="0 0 24 24"><circle cx="12" cy="8" r="4"/><path d="M4 21c0-4.4 3.6-7 8-7s8 2.6 8 7"/></svg>
<input id="u" name="username" placeholder="帳號" aria-label="帳號" autocomplete="username" autocapitalize="none" spellcheck="false" required>
</div>
<div class="fld" id="fp">
<svg class="ic" viewBox="0 0 24 24"><rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg>
<input id="p" name="password" type="password" placeholder="密碼" aria-label="密碼" autocomplete="current-password" required>
<button type="button" id="eye" aria-label="顯示或隱藏密碼">
<svg class="shut" viewBox="0 0 24 24"><path d="M3 12s3.5-6 9-6 9 6 9 6-3.5 6-9 6-9-6-9-6z"/><circle cx="12" cy="12" r="2.6"/><path d="M4 4l16 16"/></svg>
<svg class="open" viewBox="0 0 24 24"><path d="M3 12s3.5-6 9-6 9 6 9 6-3.5 6-9 6-9-6-9-6z"/><circle cx="12" cy="12" r="2.6"/></svg>
</button>
</div>
<button id="b" type="submit">登入<span>&#8250;</span></button>
<div id="err" role="alert"></div>
</form>
</div>
<noscript><p>需要開啟 JavaScript 才能登入。</p></noscript>
<script>__JS__</script></body></html>"""

SHELL_PLAIN = """<!DOCTYPE html><html lang="zh-Hant"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>會員登入</title>
<style>
*{box-sizing:border-box}
html,body{margin:0;min-height:100%}
body{min-height:100vh;display:flex;align-items:center;justify-content:center;padding:20px;color:#e8edf5;
 font-family:"Noto Sans TC","PingFang TC","Microsoft JhengHei","Heiti TC",sans-serif;
 background:radial-gradient(900px 420px at 88% 0%,rgba(255,150,30,.20),transparent 62%),
 radial-gradient(800px 420px at 0% 100%,rgba(0,210,170,.14),transparent 62%),#060a12}
.box{width:100%;max-width:380px;padding:32px 28px;border-radius:18px;background:rgba(10,16,28,.9);
 border:1px solid rgba(255,190,80,.30);box-shadow:0 0 40px rgba(255,140,0,.10)}
.logo{width:56px;height:56px;margin:0 auto 14px;border-radius:50%;display:grid;place-items:center;
 font-size:32px;font-weight:700;color:#fff;background:radial-gradient(circle at 35% 30%,#ffc24d,#f08a00)}
h1{margin:0 0 6px;text-align:center;font-size:22px}
p.sub{margin:0 0 22px;text-align:center;color:#8d99ad;font-size:14px}
label{display:block;margin:0 0 6px;font-size:14px;color:#cfd6e2}
input{width:100%;padding:12px 14px;margin-bottom:16px;border-radius:10px;font:inherit;font-size:16px;color:#fff;
 background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.16);outline:none}
input:focus{border-color:#ffb020}
button{width:100%;padding:12px;border:0;border-radius:10px;font:inherit;font-size:16px;font-weight:700;
 cursor:pointer;color:#2b1700;background:linear-gradient(90deg,#ffc24d,#ff9a1f)}
button:disabled{opacity:.6;cursor:wait}
#err{min-height:22px;margin:12px 0 0;text-align:center;color:#ff8f8f;font-size:14px}
</style></head><body>
<form class="box" id="f" autocomplete="on">
<div class="logo">&#8383;</div>
<h1>會員登入</h1>
<p class="sub">請輸入帳號與密碼以查看內容</p>
<label for="u">帳號</label><input id="u" name="username" autocomplete="username" autocapitalize="none" required>
<label for="p">密碼</label><input id="p" name="password" type="password" autocomplete="current-password" required>
<button id="b" type="submit">登入</button>
<div id="err"></div>
</form>
<noscript><p style="text-align:center">需要開啟 JavaScript 才能登入。</p></noscript>
<script>__JS__</script></body></html>"""


GUARD = '<script>try{if(sessionStorage.getItem("cred")){document.write(\'<style>html{background:#060a12}body{visibility:hidden}</style>\');}}catch(e){}</script>'


def build_locked_page(inner_html: str, users_text: str, scene: bool = False) -> str:
    """把完整網頁 inner_html 加密，回傳含登入畫面的 HTML (scene=True 使用附圖背景版)"""
    users = parse_users(users_text)

    content_key = secrets.token_bytes(32)       # 每次建置都換新的
    nonce = secrets.token_bytes(12)
    ciphertext = AESGCM(content_key).encrypt(nonce, inner_html.encode("utf-8"), None)

    entries = {}
    for uname, pw in users:
        uid = hashlib.sha256(("uid:" + uname).encode("utf-8")).hexdigest()[:16]
        salt = secrets.token_bytes(16)
        n2 = secrets.token_bytes(12)
        derived = hashlib.pbkdf2_hmac(
            "sha256", (uname + "\n" + _norm_pass(pw)).encode("utf-8"), salt, ITERATIONS, dklen=32
        )
        wrapped = AESGCM(derived).encrypt(n2, content_key, None)
        entries[uid] = {"s": _b64(salt), "n": _b64(n2), "k": _b64(wrapped)}

    data = {"it": ITERATIONS, "n": _b64(nonce), "c": _b64(ciphertext), "u": entries}
    shell = SHELL_SCENE if scene else SHELL_PLAIN
    shell = shell.replace("<title>", GUARD + "<title>", 1)   # 已登入的自動重新整理：不要閃出登入畫面
    return shell.replace("__JS__", JS_CORE).replace("__DATA__", json.dumps(data))
