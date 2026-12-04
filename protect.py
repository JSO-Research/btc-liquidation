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


SHELL = """<!DOCTYPE html><html lang="zh-Hant"><head><meta charset="utf-8">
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
<script>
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
function show(html){ document.open(); document.write(html); document.close(); }
document.getElementById("f").addEventListener("submit", async function(ev){
  ev.preventDefault();
  var b = document.getElementById("b"), err = document.getElementById("err");
  var u = document.getElementById("u").value, p = document.getElementById("p").value;
  b.disabled = true; b.textContent = "驗證中…"; err.textContent = "";
  try{
    var html = await unlock(u, p);
    try{ sessionStorage.setItem("cred", JSON.stringify({u:u,p:p})); }catch(x){}
    show(html);
  }catch(x){
    err.textContent = "帳號或密碼錯誤"; b.disabled = false; b.textContent = "登入";
  }
});
(async function(){   // 同一個分頁重新整理時，自動沿用剛剛的登入
  try{
    var c = JSON.parse(sessionStorage.getItem("cred") || "null");
    if(c){ show(await unlock(c.u, c.p)); }
  }catch(x){ try{ sessionStorage.removeItem("cred"); }catch(y){} }
})();
</script></body></html>"""


def build_locked_page(inner_html: str, users_text: str) -> str:
    """把完整網頁 inner_html 加密，回傳含登入畫面的 HTML"""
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
    return SHELL.replace("__DATA__", json.dumps(data))
