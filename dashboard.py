"""
加密基地 戰情室：新版畫面 (只負責「長相」，不負責抓資料)

用法：
  python dashboard.py        -> 用假資料產生 preview/index.html，用瀏覽器打開就能看設計

之後 build_site.py 會把真實資料整理成 payload (格式見 make_sample_payload)，
再呼叫 build_dashboard_html(payload) 取得整頁 HTML。
"""
import json
import math
import os
import random

BRAND = "加密基地"

# ============================ 樣式 ============================
CSS = """
*{box-sizing:border-box}
html{background:#050912}
body{
  margin:0;min-height:100vh;padding:22px 14px 44px;position:relative;color:#e6ebf4;
  font-family:"Noto Sans TC","PingFang TC","Microsoft JhengHei","Heiti TC",sans-serif;
  font-variant-numeric:tabular-nums;
  background:
    radial-gradient(900px 420px at 92% -4%,rgba(255,176,60,.16),transparent 62%),
    radial-gradient(800px 460px at -6% 104%,rgba(61,220,151,.09),transparent 62%),
    linear-gradient(rgba(255,255,255,.022) 1px,transparent 1px) 0 0/100% 34px,
    #050912;
}
body::before{
  content:"";position:absolute;top:0;left:0;width:100%;height:100%;
  background-image:url("__WM__");background-repeat:repeat;pointer-events:none;z-index:9999;
}
.wrap{max-width:980px;margin:0 auto;position:relative}
.amber{color:#ffb03c}.red{color:#ff5c5c}.green{color:#3ddc97}.mut{color:#6f7b90}.mid{color:#aab4c6}

/* ---- 頁首 ---- */
.top{display:flex;justify-content:space-between;align-items:center;gap:12px;padding-bottom:12px;
  border-bottom:1px solid rgba(255,176,60,.25)}
.brand{display:flex;align-items:center;gap:12px}
.brand h1{margin:0;font-size:21px;font-weight:700;letter-spacing:.14em;color:#ffb03c}
.brand small{display:block;font-size:10px;letter-spacing:.24em;color:#6f7b90;margin-top:2px}
.sat{text-align:right;font-size:11px;line-height:1.7;color:#6f7b90}
.sat b{font-weight:500;color:#3ddc97}
.dot{display:inline-block;width:7px;height:7px;border-radius:50%;background:#3ddc97;margin-right:5px;
  box-shadow:0 0 0 0 rgba(61,220,151,.6);animation:pulse 2.4s infinite}
@keyframes pulse{70%{box-shadow:0 0 0 7px rgba(61,220,151,0)}100%{box-shadow:0 0 0 0 rgba(61,220,151,0)}}


/* ---- 頁首橫幅 (主視覺圖 + 砲火動畫層) ---- */
.banner{position:relative;width:100%;aspect-ratio:1220/298;overflow:hidden;border:2px solid transparent;
  background:url("hero-bg.webp") center/cover no-repeat padding-box,
             linear-gradient(135deg,#ffb03c,#5a4220 40%,#ffb03c) border-box;
  background-color:#050912;
  clip-path:polygon(16px 0,calc(100% - 16px) 0,100% 16px,100% 100%,0 100%,0 16px)}
.banner.nohero{background:radial-gradient(700px 240px at 50% 0%,rgba(255,176,60,.14),transparent 70%),#070c18;
  display:flex;align-items:center;justify-content:center;text-align:center}
.banner.nohero h1{margin:0;font-size:34px;letter-spacing:.16em;color:#ffb03c}
.banner.nohero small{display:block;font-size:11px;letter-spacing:.3em;color:#8794ab;margin-top:6px}
.banner canvas{position:absolute;left:0;top:0;width:100%;height:100%;pointer-events:none}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.status{display:flex;flex-wrap:wrap;justify-content:center;gap:10px;padding:10px 12px;margin-top:-2px;
  background:linear-gradient(180deg,#101a2d,#070c17);border:1px solid #26324a;border-top:2px solid rgba(255,176,60,.4)}
.chip{font-size:12px;color:#c4cddd;border:1px solid rgba(255,176,60,.45);padding:5px 14px;
  background:linear-gradient(180deg,#141f33,#0a101c);display:inline-flex;align-items:center;gap:8px;letter-spacing:.04em;
  clip-path:polygon(8px 0,calc(100% - 8px) 0,100% 8px,100% calc(100% - 8px),calc(100% - 8px) 100%,8px 100%,0 calc(100% - 8px),0 8px)}
.chip b{font-weight:500;color:#3ddc97}
.dot{display:inline-block;width:8px;height:8px;border-radius:50%;background:#3ddc97;
  box-shadow:0 0 8px #3ddc97,0 0 0 0 rgba(61,220,151,.6);animation:pulse 2.4s infinite}
@keyframes pulse{70%{box-shadow:0 0 8px #3ddc97,0 0 0 7px rgba(61,220,151,0)}100%{box-shadow:0 0 8px #3ddc97,0 0 0 0 rgba(61,220,151,0)}}
@media (prefers-reduced-motion:reduce){.dot{animation:none}}

/* ---- 控制列 ---- */
.bar{display:flex;justify-content:space-between;align-items:center;gap:10px 18px;flex-wrap:wrap;margin:14px 0}
.grp{display:flex;align-items:center;gap:6px;flex-wrap:wrap}
.lab{font-size:10px;letter-spacing:.18em;color:#6f7b90;margin-right:4px}
.btn{font:inherit;font-size:13px;cursor:pointer;padding:6px 14px;color:#aab4c6;background:transparent;
  border:1px solid rgba(255,255,255,.16);border-radius:2px}
.btn:hover{border-color:rgba(255,176,60,.6);color:#e6ebf4}
.btn.on{color:#ffb03c;border-color:#ffb03c;background:rgba(255,176,60,.14);font-weight:700}

/* ---- 價格列 ---- */
.px{display:flex;align-items:baseline;gap:12px;margin:2px 0 14px;flex-wrap:wrap}
.px .sym{font-size:13px;color:#aab4c6;letter-spacing:.1em}
.px .v{font-size:30px;font-weight:700;color:#ffb03c;letter-spacing:.02em}

/* ---- HUD 面板 ---- */
.hud{position:relative;border:1px solid rgba(255,176,60,.26);background:linear-gradient(180deg,rgba(255,176,60,.04),rgba(255,255,255,.01));padding:14px 16px}
.hud .k{position:absolute;width:11px;height:11px;border:0 solid #ffb03c}
.hud .k.a{left:-1px;top:-1px;border-left-width:2px;border-top-width:2px}
.hud .k.b{right:-1px;top:-1px;border-right-width:2px;border-top-width:2px}
.hud .k.c{left:-1px;bottom:-1px;border-left-width:2px;border-bottom-width:2px}
.hud .k.d{right:-1px;bottom:-1px;border-right-width:2px;border-bottom-width:2px}
.pan{border:1px solid rgba(255,255,255,.12);background:rgba(255,255,255,.02);padding:14px 16px}
.ttl{display:flex;justify-content:space-between;align-items:baseline;gap:8px;font-size:14px;font-weight:700;letter-spacing:.12em;margin-bottom:10px}
.ttl small{font-size:11px;font-weight:400;letter-spacing:.04em;color:#6f7b90}

/* ---- 引力偏向 ---- */
.bias-top{display:flex;justify-content:space-between;align-items:baseline;gap:8px;flex-wrap:wrap}
.bias-big{display:flex;justify-content:space-between;align-items:baseline;margin:4px 0 9px}
.bias-big .a{font-size:34px;font-weight:700;letter-spacing:.04em}
.bias-big .b{font-size:20px;font-weight:700}
.split{display:flex;height:8px;gap:3px}
.split i{display:block;height:8px;transition:width .35s}

/* ---- 目標卡 ---- */
.two{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:12px 0}
.tg{padding:14px 16px;border:1px solid}
.tg.u{border-color:rgba(255,92,92,.5);background:rgba(255,92,92,.06)}
.tg.d{border-color:rgba(61,220,151,.45);background:rgba(61,220,151,.05)}
.tg .h{font-size:11px;letter-spacing:.14em}
.tg .p{font-size:30px;font-weight:700;margin:4px 0 8px;letter-spacing:.02em}
.stat3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;font-size:13.5px;color:#8c98ad;padding-bottom:6px}
.stat3 b{display:block;font-size:20px;font-weight:700;color:#f1f5fb;margin-top:2px}

/* ---- 雷達與清單 ---- */
.main{display:grid;grid-template-columns:minmax(0,1.2fr) minmax(0,1fr);gap:12px;align-items:start}
svg.radar{display:block;width:100%;height:auto}
.rows{display:grid;grid-template-columns:18px 54px minmax(0,1fr) 26px 44px 48px;gap:6px;align-items:center;font-size:12px;padding:5px 4px}
.rows.hd{font-size:10px;color:#6f7b90;padding-top:0;padding-bottom:2px}
.rows .num{text-align:right}
.rows.first{outline:1px solid rgba(255,92,92,.45);background:rgba(255,92,92,.07)}
.rows.firstd{outline:1px solid rgba(61,220,151,.45);background:rgba(61,220,151,.06)}
.meter{height:5px;background:rgba(255,255,255,.08)}
.meter i{display:block;height:5px}
.sec{font-size:11px;letter-spacing:.1em;margin:10px 0 3px}

.hit{fill:transparent;cursor:crosshair}
.hit:hover{fill:rgba(255,255,255,.1)}
.tip{position:fixed;z-index:60;pointer-events:none;display:none;background:rgba(8,13,24,.96);border:1px solid rgba(255,176,60,.55);padding:7px 10px;font-size:12px;line-height:1.55;color:#e9eef7;box-shadow:0 6px 18px rgba(0,0,0,.55)}
.tip b{font-size:13px}
.tip .mut{color:#8c98ad}
@property --ang{syntax:"<angle>";initial-value:0deg;inherits:false}
@keyframes orbit{to{--ang:360deg}}
.rows.first,.rows.firstd{position:relative;outline:none;--c:#ff5c5c;background:linear-gradient(180deg,rgba(255,92,92,.14),rgba(255,92,92,.04));box-shadow:inset 0 1px 0 rgba(255,255,255,.22),inset 0 -2px 0 rgba(0,0,0,.45),0 0 14px rgba(255,92,92,.28),0 5px 10px rgba(0,0,0,.5);z-index:1}
.rows.firstd{--c:#3ddc97;background:linear-gradient(180deg,rgba(61,220,151,.14),rgba(61,220,151,.04));box-shadow:inset 0 1px 0 rgba(255,255,255,.22),inset 0 -2px 0 rgba(0,0,0,.45),0 0 14px rgba(61,220,151,.28),0 5px 10px rgba(0,0,0,.5)}
.rows.first::before,.rows.firstd::before{content:"";position:absolute;inset:-1px;padding:2px;pointer-events:none;background:conic-gradient(from var(--ang),transparent 0 55%,var(--c) 85%,#fff 100%);-webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);-webkit-mask-composite:xor;mask:linear-gradient(#000 0 0) content-box exclude,linear-gradient(#000 0 0);animation:orbit 3.2s linear infinite}
@media (prefers-reduced-motion:reduce){.rows.first::before,.rows.firstd::before{animation:none}}
.fxsvg{display:block}
@media (prefers-reduced-motion:reduce){.fxsvg{display:none}}
.now{display:flex;align-items:center;gap:10px;margin:6px 0;color:#ffb03c;font-size:12px;letter-spacing:.08em}
.now::before,.now::after{content:"";flex:1;border-top:1px dashed rgba(255,176,60,.7)}
.now span{padding:3px 12px;border:1px solid rgba(255,176,60,.55);background:rgba(255,176,60,.1)}
.info{font:inherit;font-size:11px;cursor:pointer;color:#ffb03c;background:transparent;border:1px solid rgba(255,176,60,.5);
  border-radius:50%;width:17px;height:17px;line-height:15px;padding:0;margin-left:6px}
.help{display:none;font-size:12px;line-height:1.7;color:#aab4c6;border:1px solid rgba(255,176,60,.35);
  background:rgba(255,176,60,.06);padding:9px 11px;margin:0 0 8px}
.help.show{display:block}

/* ---- 戰況簡報 ---- */
.brief{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin-top:12px}
.brief .t{font-size:11px;color:#6f7b90;letter-spacing:.06em}
.brief .n{font-size:20px;font-weight:700;margin-top:2px}
.brief .s{display:flex;height:5px;gap:2px;margin-top:7px}

/* ---- 數據表 ---- */
details{margin-top:12px;border:1px solid rgba(255,255,255,.12)}
summary{cursor:pointer;list-style:none;padding:11px 16px;font-size:14px;font-weight:700;letter-spacing:.12em;color:#aab4c6;display:flex;justify-content:space-between}
summary::-webkit-details-marker{display:none}
summary small{font-size:11px;font-weight:400;color:#6f7b90;letter-spacing:.04em}
.tbl{width:100%;border-collapse:collapse;font-size:16px;table-layout:fixed}
.tbl th{font-size:15.5px;font-weight:700;color:#d6deec;text-align:center;padding:12px 8px;background:linear-gradient(180deg,#1d2a45,#131d33);border-top:1px solid rgba(255,176,60,.45);border-bottom:2px solid rgba(255,176,60,.5);white-space:nowrap;letter-spacing:.04em}
.tbl td{text-align:center;padding:9px 8px;border-bottom:1px solid rgba(255,255,255,.05);font-variant-numeric:tabular-nums}
.tbl th:first-child,.tbl td:first-child{text-align:left;padding-left:16px}
.tbl .info{margin-left:6px;width:18px;height:18px;font-size:11px;padding:0;line-height:1}
.thelp{margin:0 16px 8px}
.tbl th:nth-child(1){width:15%}.tbl th:nth-child(2){width:15%}.tbl th:nth-child(3){width:13%}.tbl th:nth-child(4){width:14%}.tbl th:nth-child(5){width:12%}.tbl th:nth-child(6){width:15%}.tbl th:nth-child(7){width:16%}
.pill{display:inline-block;min-width:54px;padding:3px 10px;border-radius:6px;font-weight:800;font-size:15px;color:#1a1205;box-shadow:inset 0 1px 0 rgba(255,255,255,.3)}
.pill.lv0{background:#c9ced8}
.pill.lv1{background:#ffc21a}
.pill.lv2{background:#ff9d1f}
.pill.lv3{background:#ff7a2b}
.pill.lv4{background:#ff5a2e;color:#fff}
.pill.lv5{background:#ff3d4a;color:#fff;box-shadow:0 0 10px rgba(255,61,74,.5),inset 0 1px 0 rgba(255,255,255,.35)}
.vol1{color:#ffc65c;font-weight:800}
.vol2{color:#ff6a3d;font-weight:800;text-shadow:0 0 10px rgba(255,106,61,.55)}
.tlegend{display:flex;flex-wrap:wrap;gap:6px 18px;align-items:center;padding:8px 16px;font-size:13px;color:#8c98ad}
.tbl tr.up td:first-child{color:#ff8a8a}.tbl tr.dn td:first-child{color:#7ee8b8}
.tbl tr.base td{text-align:center;color:#ffb03c;background:rgba(255,176,60,.08);padding:5px}
.tw{overflow-x:auto}

/* ---- 頁尾 ---- */
.foot{margin-top:18px;text-align:center;font-size:11px;line-height:1.9;color:#6f7b90;letter-spacing:.04em}
.gate{vertical-align:-3px;margin-right:6px}
.nw{white-space:nowrap}
.err{padding:46px 16px;text-align:center;color:#aab4c6}


/* ---- 金屬科技外框 (覆蓋前面的簡單框線) ---- */
body{background:
  radial-gradient(900px 420px at 92% -4%,rgba(255,176,60,.14),transparent 62%),
  radial-gradient(800px 460px at -6% 104%,rgba(61,220,151,.08),transparent 62%),
  url("data:image/svg+xml;utf8,%3Csvg xmlns='http://www.w3.org/2000/svg' width='56' height='100' viewBox='0 0 56 100'%3E%3Cpath d='M28 66L0 50L0 16L28 0L56 16L56 50L28 66L28 100' fill='none' stroke='%23588ad0' stroke-opacity='.09'/%3E%3Cpath d='M28 0L28 34L0 50L0 84L28 100L56 84L56 50L28 34' fill='none' stroke='%23588ad0' stroke-opacity='.09'/%3E%3C/svg%3E") 0 0/56px 100px,#050912}
.wrap{max-width:1100px}
.hud,.pan,.tg,details{border:2px solid transparent;
  clip-path:polygon(12px 0,calc(100% - 12px) 0,100% 12px,100% calc(100% - 12px),calc(100% - 12px) 100%,12px 100%,0 calc(100% - 12px),0 12px)}
.hud{background:linear-gradient(180deg,#0d1626,#070c17) padding-box,
  linear-gradient(135deg,#ffb03c 0%,#6b4d1c 28%,#2a3550 55%,#6b4d1c 78%,#ffb03c 100%) border-box;
  box-shadow:inset 0 0 30px rgba(255,176,60,.08)}
.pan,details{background:linear-gradient(180deg,#0b1322,#070b15) padding-box,
  linear-gradient(135deg,#9aa7c2 0%,#2b3652 30%,#1a2237 62%,#9aa7c2 100%) border-box}
.tg{position:relative;overflow:hidden}
.tg::before{content:"";position:absolute;left:0;right:0;top:0;height:46%;background:linear-gradient(180deg,rgba(255,255,255,.16),rgba(255,255,255,.02));pointer-events:none}
.tg::after{content:"";position:absolute;left:-30%;top:-40%;width:40%;height:180%;transform:rotate(22deg);background:linear-gradient(90deg,transparent,rgba(255,255,255,.08),transparent);pointer-events:none}
.tg>*{position:relative;z-index:1}
.tg.u{background:linear-gradient(180deg,#6e1c2a 0%,#3a0d16 38%,#0b0810 100%) padding-box,linear-gradient(135deg,#ff8a8a,#7a1b26 45%,#ff5c5c) border-box;
  box-shadow:inset 0 2px 0 rgba(255,200,200,.38),inset 0 -7px 0 rgba(0,0,0,.5),inset 0 -8px 0 rgba(255,92,92,.28),inset 0 0 34px rgba(255,92,92,.2)}
.tg.d{background:linear-gradient(180deg,#15664a 0%,#0b3125 38%,#07100d 100%) padding-box,linear-gradient(135deg,#7dffc4,#17664a 45%,#3ddc97) border-box;
  box-shadow:inset 0 2px 0 rgba(200,255,230,.36),inset 0 -7px 0 rgba(0,0,0,.5),inset 0 -8px 0 rgba(61,220,151,.26),inset 0 0 34px rgba(61,220,151,.18)}
.hud .k{display:none}
.btn{background:linear-gradient(180deg,#1b263c,#0c1322);border:1px solid #3a4866;border-radius:3px;color:#c4cddd;
  box-shadow:inset 0 1px 0 rgba(255,255,255,.08)}
.btn:hover{border-color:#ffb03c;color:#fff}
.btn.on{background:linear-gradient(180deg,#6a4a14,#2d1e08);border-color:#ffb03c;color:#ffd98a;
  text-shadow:0 0 8px rgba(255,176,60,.7);box-shadow:0 0 14px rgba(255,176,60,.35),inset 0 1px 0 rgba(255,220,150,.35)}
.bias-big .a{text-shadow:0 0 22px currentColor}
.tg .p{text-shadow:0 0 16px rgba(255,255,255,.25)}
.px .v{text-shadow:0 0 20px rgba(255,176,60,.45)}

/* ---- 電腦版：狀態列放進橫幅底部 (手機版維持在橫幅下方) ---- */
.heroWrap{position:relative}
@media (min-width:980px){
  .status{position:absolute;left:50%;bottom:5px;transform:translateX(-50%);margin:0;padding:3px 6px;gap:0;flex-wrap:nowrap;white-space:nowrap;
    background:linear-gradient(180deg,rgba(14,22,38,.88),rgba(5,9,18,.92));border:1px solid rgba(255,176,60,.6);
    box-shadow:0 0 18px rgba(0,0,0,.6),inset 0 0 14px rgba(255,176,60,.08);z-index:3;
    clip-path:polygon(10px 0,calc(100% - 10px) 0,100% 10px,100% calc(100% - 10px),calc(100% - 10px) 100%,10px 100%,0 calc(100% - 10px),0 10px)}
  .status .chip{border:0;background:transparent;clip-path:none;padding:4px 18px;font-size:12px}
  .status .chip+.chip{border-left:1px solid rgba(255,176,60,.4)}
}

@media (max-width:760px){
  body{padding:14px 10px 36px}
  .banner{aspect-ratio:2.1/1}
  .banner.nohero h1{font-size:23px}
  .status{gap:6px;padding:8px}
  .chip{font-size:10.5px;padding:4px 10px}
  .main{grid-template-columns:1fr}
  .brief{grid-template-columns:repeat(2,minmax(0,1fr))}
  .bias-big .a{font-size:28px}
  .tg .p{font-size:24px}
  .tg{padding:11px 12px}
  .stat3{font-size:11.5px;gap:10px}
  .stat3 b{font-size:14.5px;white-space:nowrap}
  .px .v{font-size:26px}
  .btn{padding:6px 11px;font-size:12px}
  .hide-m{display:none}
  .tbl{font-size:13px;table-layout:auto}
  .tbl th{width:auto!important}
  .tbl .info{margin-left:2px}
  .tbl th{font-size:11.5px;padding:8px 3px}
  .tbl td{padding:7px 3px}
  .tbl th:first-child,.tbl td:first-child{padding-left:8px}
  .pill{min-width:36px;padding:1px 5px;font-size:13px}
  .tbl th{font-size:12.5px}
}
"""

# ============================ 前端程式 ============================
JS = """
(function () {
  var DATA = JSON.parse(document.getElementById("dash-data").textContent);
  var LAMS = { near: 1, mid: 2, far: 4 };
  var NAMES = { near: "近程", mid: "中程", far: "遠程" };
  var mode = "mid";
  try { var m0 = localStorage.getItem("lam"); if (LAMS[m0]) { mode = m0; } } catch (e) {}
  var cur = null, helpOpen = false, tHelp = null, tblOpen = true;
  var $ = function (id) { return document.getElementById(id); };
  var K = '<i class="k a"></i><i class="k b"></i><i class="k c"></i><i class="k d"></i>';

  function fp(x) { return Math.round(x).toLocaleString("en-US"); }
  function fm(v) { return (v / 1e6).toFixed(1) + "M"; }
  function fu(v) { var m = v / 1e6; return "$" + (m >= 1000 ? (m / 1000).toFixed(2) + "B" : m.toFixed(1) + "M"); }
  function sg(d) { return (d >= 0 ? "+" : "\\u2212") + Math.abs(d).toFixed(2) + "%"; }
  var tip = document.createElement("div"); tip.className = "tip"; document.body.appendChild(tip);
  function tipMove(e) {
    var t = e.target;
    if (!(t && t.classList && t.classList.contains("hit"))) { tip.style.display = "none"; return; }
    var u = t.getAttribute("data-s") === "u", d = +t.getAttribute("data-d");
    tip.innerHTML = '<b>$' + fp(+t.getAttribute("data-p")) + '</b><br>清算大小 <b style="color:' + (u ? "#ff5c5c" : "#3ddc97") + '">' + fm(+t.getAttribute("data-v")) + '</b><br><span class="mut">' + (u ? "上方 · 空單清算 " : "下方 · 多單清算 ") + sg(d) + '</span>';
    tip.style.display = "block";
    var x = e.clientX + 14, y = e.clientY + 14;
    if (x + tip.offsetWidth > window.innerWidth - 6) { x = e.clientX - tip.offsetWidth - 14; }
    if (y + tip.offsetHeight > window.innerHeight - 6) { y = e.clientY - tip.offsetHeight - 14; }
    tip.style.left = Math.max(4, x) + "px"; tip.style.top = Math.max(4, y) + "px";
  }
  document.addEventListener("pointermove", tipMove);
  document.addEventListener("pointerdown", tipMove);

  function analyze(r) {
    var lam = LAMS[mode], rows = [], maxG = 0, maxV = 0, su = 0, sd = 0, ru = 0, rd = 0;
    r.bins.forEach(function (b) {
      var d = (b[0] - r.price) / r.price * 100, g = b[1] * Math.exp(-Math.abs(d) / lam);
      rows.push({ p: b[0], v: b[1], d: d, s: d > 0 ? "u" : "d", g: g });
      if (g > maxG) { maxG = g; }
      if (b[1] > maxV) { maxV = b[1]; }
    });
    rows.forEach(function (x) {
      x.i = maxG ? x.g / maxG * 100 : 0;
      if (x.s === "u") { su += x.g; ru += x.v; } else { sd += x.g; rd += x.v; }
    });
    var up = rows.filter(function (x) { return x.s === "u"; }).sort(function (a, b) { return b.g - a.g; });
    var dn = rows.filter(function (x) { return x.s === "d"; }).sort(function (a, b) { return b.g - a.g; });
    var hot = rows.reduce(function (a, b) { return b.g > a.g ? b : a; }, rows[0]);
    return { rows: rows, up: up, dn: dn, su: su, sd: sd, ru: ru, rd: rd, maxV: maxV, hot: hot };
  }

  function pct(a, b) { return (a + b) ? Math.round(a / (a + b) * 100) : 50; }

  function renderBias(a) {
    var pu = pct(a.su, a.sd), pd = 100 - pu, ru = pct(a.ru, a.rd);
    var label = pu >= 55 ? "偏上方" : (pu <= 45 ? "偏下方" : "均衡");
    var col = pu >= 55 ? "red" : (pu <= 45 ? "green" : "amber");
    return '<div class="hud">' + K +
      '<div class="bias-top"><span class="lab">引力偏向 (已計入距離)</span>' +
      '<span class="mut" style="font-size:11px">原始密度：上 ' + ru + '% ／ 下 ' + (100 - ru) + '%</span></div>' +
      '<div class="bias-big"><span class="a ' + col + '">' + label + '　' + (pu >= 50 ? pu : pd) + '%</span>' +
      '<span class="mid" style="font-size:13px">上方 <b class="red">' + pu + '%</b>　下方 <b class="green">' + pd + '%</b></span></div>' +
      '<div class="split"><i style="width:' + pu + '%;background:#ff5c5c"></i><i style="width:' + pd + '%;background:#3ddc97"></i></div></div>';
  }

  function card(x, side) {
    var up = side === "u";
    return '<div class="tg ' + side + '"><div class="h ' + (up ? "red" : "green") + '">' +
      (up ? "上方最危險目標 · 空單清算" : "下方最危險目標 · 多單清算") + '</div>' +
      '<div class="p">$' + fp(x.p) + '</div><div class="stat3">' +
      '<span>距離<b>' + sg(x.d) + '</b></span>' +
      '<span>引力<b class="' + (up ? "red" : "green") + '">' + Math.round(x.i) + '</b></span>' +
      '<span>密度<b>' + fm(x.v) + '</b></span></div></div>';
  }

  function radar(r, a) {
    var rows = a.rows.slice().sort(function (x, y) { return y.p - x.p; });
    var L = 56, Wm = 212, W = 360, top = 16, step = Math.max(3.4, Math.min(28, 340 / rows.length));
    var bot = top + rows.length * step, H = bot + 40, s = "";
    var nUp = rows.filter(function (x) { return x.s === "u"; }).length;
    var yBase = top + nUp * step;
    var topSet = {};
    a.up.slice(0, 5).concat(a.dn.slice(0, 5)).forEach(function (x) { topSet[x.p] = 1; });
    // X 軸：清算大小 (M)，取「漂亮」的刻度
    var maxM = a.maxV / 1e6, raw = maxM / 4, mag = Math.pow(10, Math.floor(Math.log(raw) / Math.LN10)), f = raw / mag;
    var stepM = (f < 1.5 ? 1 : f < 3.5 ? 2 : f < 7.5 ? 5 : 10) * mag;
    for (var k = 0; k * stepM <= maxM * 1.001; k++) {
      var xm = L + 2 + (k * stepM * 1e6) / a.maxV * Wm, lab = k === 0 ? "0" : (stepM < 1 ? (k * stepM).toFixed(1) : Math.round(k * stepM)) + "M";
      s += '<line x1="' + xm + '" x2="' + xm + '" y1="' + top + '" y2="' + (bot + 3) + '" stroke="rgba(255,255,255,' + (k === 0 ? 0 : .05) + ')"/>' +
        '<text x="' + xm + '" y="' + (bot + 14) + '" text-anchor="middle" font-size="9" fill="#6f7b90">' + lab + '</text>';
    }
    s += '<line x1="' + L + '" x2="' + (L + 2 + Wm) + '" y1="' + (bot + 3) + '" y2="' + (bot + 3) + '" stroke="rgba(255,255,255,.2)"/>';
    s += '<text x="' + (L + 2 + Wm / 2) + '" y="' + (bot + 29) + '" text-anchor="middle" font-size="9.5" fill="#8c98ad">清算大小 (M = 百萬美元)</text>';
    // Y 軸：距離現價 %
    s += '<line x1="' + L + '" x2="' + L + '" y1="' + top + '" y2="' + (bot + 3) + '" stroke="rgba(255,255,255,.2)"/>';
    s += '<text transform="translate(11,' + ((top + bot) / 2) + ') rotate(-90)" text-anchor="middle" font-size="9.5" fill="#8c98ad">距離現價 (%)</text>';
    [10, 5, -5, -10].forEach(function (t) {
      var best = null;
      rows.forEach(function (x, i) { if (best === null || Math.abs(x.d - t) < Math.abs(rows[best].d - t)) { best = i; } });
      var y = top + best * step + step / 2;
      s += '<line x1="' + L + '" x2="' + (L + 2 + Wm) + '" y1="' + y + '" y2="' + y + '" stroke="rgba(255,255,255,.05)"/>' +
        '<text x="' + (L - 6) + '" y="' + (y + 3) + '" text-anchor="end" font-size="9" fill="#6f7b90">' + (t > 0 ? "+" : "\\u2212") + Math.abs(t) + '%</text>';
    });
    var hotY = 0, hotX = 0;
    rows.forEach(function (x, i) {
      var y = top + i * step, w = Math.max(1.5, x.v / a.maxV * Wm), hot = x === a.hot;
      var on = topSet[x.p], base = x.s === "u" ? "255,92,92" : "61,220,151";
      s += '<rect x="' + (L + 2) + '" y="' + (y + 0.6) + '" width="' + w + '" height="' + (step - 1.4) + '" fill="rgba(' + base + ',' + (hot ? 1 : (on ? .88 : .42)) + ')"/>';
      if (hot) { hotY = y + step / 2; hotX = L + 2 + w; }
    });
    s += '<line x1="' + L + '" x2="' + W + '" y1="' + yBase + '" y2="' + yBase + '" stroke="#ffb03c" stroke-dasharray="5 3"/>';
    var hs = 1.7;
    s += '<g transform="translate(' + (L + 8) + ',' + (yBase - 15 * hs) + ') scale(' + hs + ')"><path d="M0 8 L9 -1 L18 8 V15 H0Z" fill="#050912" stroke="#ffb03c" stroke-width="1.2"/><rect x="7" y="9" width="4" height="6" fill="#ffb03c"/></g>';
    var near = Math.abs(hotY - yBase) < 26, ply = near && a.hot.s === "u" ? yBase + 15 : yBase - 5;   // 最強目標貼近現價線時，價格文字換到另一側，避免和準星重疊
    s += '<text x="' + (W - 2) + '" y="' + ply + '" text-anchor="end" font-size="10" fill="#ffb03c" stroke="#050912" stroke-width="3" paint-order="stroke">基地 · 現價 $' + fp(cur.price) + '</text>';
    var c = a.hot.s === "u" ? "#ff5c5c" : "#3ddc97";
    var fat = step >= 22, lk = "#ffe3a0", ink = "#04101a", rr;
    if (fat) {            // 粗條(30D/90D)：準星放在長條末端「裡面」，深色線條
      rr = Math.min(12, step / 2 - 4);
      var cx = hotX - rr - 8;
      s += '<g transform="translate(' + cx + ',' + hotY + ')" fill="none" stroke="' + ink + '" stroke-width="1.8"><circle r="' + rr + '"/><path d="M0-' + (rr + 5) + 'V-' + (rr - 4) + 'M0 ' + (rr - 4) + 'V' + (rr + 5) + 'M-' + (rr + 5) + ' 0H-' + (rr - 4) + 'M' + (rr - 4) + ' 0H' + (rr + 5) + '"/><circle r="2.2" fill="' + ink + '" stroke="none"/></g>';
    } else {              // 細條：準星放在末端外側，加深色底
      rr = 10;
      s += '<g transform="translate(' + hotX + ',' + hotY + ')" fill="none"><circle r="' + rr + '" fill="rgba(5,9,18,.88)" stroke="#050912" stroke-width="4"/>' +
        '<g stroke="' + lk + '" stroke-width="1.5"><circle r="' + rr + '"/><path d="M0-' + (rr + 7) + 'V-' + (rr - 3) + 'M0 ' + (rr - 3) + 'V' + (rr + 7) + 'M-' + (rr + 7) + ' 0H-' + (rr - 3) + 'M' + (rr - 3) + ' 0H' + (rr + 7) + '"/></g><circle r="2" fill="' + lk + '"/></g>';
    }
    var tx = fat ? hotX - rr - 8 : hotX, ty = hotY, x0 = L + 8 + 9 * hs, y0 = yBase - 15 * hs - 1.5;
    var hgt = Math.max(50, Math.min(170, (tx - x0) * 0.5));
    var cy = Math.min(y0, ty) - hgt * 1.6;
    cy = Math.max(cy, (8 - 0.25 * (y0 + ty)) * 2);
    var d = 'M' + x0 + ' ' + y0 + ' Q ' + ((x0 + tx) / 2) + ' ' + cy + ' ' + tx + ' ' + ty;
    s += '<path d="M' + x0 + ' ' + (yBase + 1) + ' L' + tx + ' ' + (yBase + 1) + '" stroke="rgba(255,255,255,.22)" stroke-width="3" stroke-linecap="round" fill="none"/>';
    s += '<path d="' + d + '" fill="none" stroke="rgba(255,255,255,.18)" stroke-width="5" stroke-linecap="round"/>';
    s += '<path d="' + d + '" fill="none" stroke="#ffffff" stroke-width="1.8" stroke-dasharray="7 5" stroke-linecap="round"><animate attributeName="stroke-dashoffset" from="24" to="0" dur="1.2s" repeatCount="indefinite"/></path>';
    s += '<g class="fxsvg"><circle r="3.6" fill="#fff"><animateMotion dur="2.6s" repeatCount="indefinite" path="' + d + '" keyPoints="0;1;1" keyTimes="0;.8;1" calcMode="linear"/></circle>' +
      '<circle cx="' + tx + '" cy="' + ty + '" r="3" fill="none" stroke="#fff" stroke-width="2"><animate attributeName="r" values="3;3;22" keyTimes="0;.8;1" dur="2.6s" repeatCount="indefinite"/><animate attributeName="opacity" values="0;1;0" keyTimes="0;.8;1" dur="2.6s" repeatCount="indefinite"/></circle></g>';
    s += '<g fill="rgba(255,255,255,.13)"><circle cx="' + (W - 14) + '" cy="' + (H - 12) + '" r="2.2"/><circle cx="' + (W - 24) + '" cy="' + (H - 6) + '" r="1.5"/></g>';
    // 滑鼠移到每一列上：顯示價位與清算大小（透明感應區，放在最上層）
    rows.forEach(function (x, i) {
      s += '<rect class="hit" x="' + L + '" y="' + (top + i * step) + '" width="' + (W - L) + '" height="' + step + '" data-p="' + x.p + '" data-v="' + x.v + '" data-d="' + x.d + '" data-s="' + x.s + '"/>';
    });
    var pw = 118, px = W - pw - 3, py = 4;
    s += '<g><rect x="' + px + '" y="' + py + '" width="' + pw + '" height="60" fill="rgba(5,9,18,.92)" stroke="' + c + '" stroke-opacity=".75"/>' +
      '<path d="M' + px + ' ' + (py + 7) + 'V' + py + 'H' + (px + 7) + 'M' + (px + pw - 7) + ' ' + (py + 60) + 'H' + (px + pw) + 'V' + (py + 53) + '" fill="none" stroke="' + c + '" stroke-width="2"/>' +
      '<text x="' + (px + 8) + '" y="' + (py + 14) + '" font-size="9.5" fill="' + c + '" letter-spacing=".08em">最強目標 · ' + (a.hot.s === "u" ? "上方" : "下方") + '</text>' +
      '<text x="' + (px + 8) + '" y="' + (py + 31) + '" font-size="15" font-weight="700" fill="#fff">$' + fp(a.hot.p) + '</text>' +
      '<text x="' + (px + 8) + '" y="' + (py + 43) + '" font-size="9.5" fill="#8c98ad">距離 <tspan fill="#e6ebf4" font-weight="700">' + sg(a.hot.d) + '</tspan></text>' +
      '<text x="' + (px + 8) + '" y="' + (py + 55) + '" font-size="9.5" fill="#8c98ad">清算大小 <tspan fill="#e6ebf4" font-weight="700">' + fm(a.hot.v) + '</tspan></text></g>';
    return '<svg class="radar" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="清算強度雷達圖">' + s + '</svg>';
  }

  function list(a, r) {
    var N = 10;
    function pick(arr) {            // 取引力最大的 N 檔，再依價位由高到低排列 (和詳細表格一樣)
      return arr.slice(0, N).sort(function (x, y) { return y.p - x.p; });
    }
    function group(arr, side) {
      var col = side === "u" ? "#ff5c5c" : "#3ddc97", h = "";
      pick(arr).forEach(function (x) {
        var first = (a.hot === x) ? (side === "u" ? " first" : " firstd") : "";
        h += '<div class="rows' + first + '">' +
          '<svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true"><circle cx="7" cy="7" r="4" fill="none" stroke="' + col + '"/><path d="M7 0v4M7 10v4M0 7h4M10 7h4" stroke="' + col + '"/></svg>' +
          '<span>' + fp(x.p) + '</span>' +
          '<div class="meter"><i style="width:' + Math.max(2, x.i) + '%;background:' + col + '"></i></div>' +
          '<b class="num" style="color:' + col + '">' + Math.round(x.i) + '</b>' +
          '<span class="num mid">' + fm(x.v) + '</span>' +
          '<span class="num mut" style="font-size:11px">' + sg(x.d) + '</span></div>';
      });
      return h;
    }
    return '<div class="pan"><div class="ttl"><span>鎖定目標<button class="info" id="info" aria-label="引力說明">?</button></span><small>上下各引力前 ' + N + ' 名 · 依價位排列</small></div>' +
      '<div class="help' + (helpOpen ? " show" : "") + '" id="help"><b class="amber">引力 0–100 是什麼意思？</b><br>' +
      '先把每個價位的清算強度，依離現價的距離打折（越遠折越多），再以全部價位中最高的一個當作 100，其餘按比例換算。' +
      '100 代表在目前「引力射程」下最值得注意的價位，數字越小，優先度越低。清單只列出上下各引力最大的 ' + N + ' 檔，並照價位由高到低排列，不是依引力排序。這是關注度排序，不是價格預測。</div>' +
      '<div class="rows hd"><span></span><span>價位</span><span></span><span class="num">引力</span><span class="num">密度</span><span class="num">距離</span></div>' +
      group(a.up, "u") +
      '<div class="now"><span>當前價格 $' + fp(r.price) + '</span></div>' +
      group(a.dn, "d") + '</div>';
  }

  function brief(r, a) {
    var L = r.liq, lg = L ? L.long : 0, sh = L ? L.short : 0, tot = lg + sh, pl = tot ? Math.round(lg / tot * 100) : 50;
    return '<div class="pan brief">' +
      '<div><div class="t">' + r.label + ' 實際爆倉 (主要交易所)</div><div class="n">' + (L ? fu(tot) : "—") + '</div>' +
      (L ? '<div class="s"><i style="width:' + pl + '%;background:#3ddc97"></i><i style="width:' + (100 - pl) + '%;background:#ff5c5c"></i></div>' : "") + '</div>' +
      '<div><div class="t">多單爆倉</div><div class="n green">' + (L ? fu(lg) : "—") + '</div></div>' +
      '<div><div class="t">空單爆倉</div><div class="n red">' + (L ? fu(sh) : "—") + '</div></div>' +
      '<div><div class="t">單點最大密度</div><div class="n">' + fm(a.maxV) + '</div></div></div>';
  }

  function lv(n) { return n >= 90 ? "lv5" : n >= 80 ? "lv4" : n >= 60 ? "lv3" : n >= 40 ? "lv2" : n >= 25 ? "lv1" : "lv0"; }
  function vcls(v) { return v >= 2e8 ? "vol2" : (v >= 1e8 ? "vol1" : ""); }
  function tHelpHtml() {
    var leg = '<br>顏色分級：<span class="pill lv0">0–24</span> <span class="pill lv1">25–39</span> <span class="pill lv2">40–59</span> <span class="pill lv3">60–79</span> <span class="pill lv4">80–89</span> <span class="pill lv5">90 以上</span>';
    if (tHelp === "g") {
      return '<b class="amber">引力 0–100 是什麼意思？</b><br>先把每個價位的清算強度，依離現價的距離打折（越遠折越多），再以全部價位中最高的一個當作 100，其餘按比例換算。100 代表在目前「引力射程」下最值得注意的價位，數字越小，優先度越低。這是關注度排序，不是價格預測。' + leg;
    }
    if (tHelp === "d") {
      return '<b class="amber">危險程度 0–100 是什麼意思？</b><br>舊版算法：只看該價位的清算強度，不考慮距離，以全部價位中最大的一個當作 100，其餘按比例換算。它代表「這裡有多密集」，而引力則多考慮了「離現價多遠」。兩者一起看，就能分辨「又密又近」和「很密但很遠」。' + leg;
    }
    return "";
  }
  function table(r, a) {
    var rows = a.rows.slice().sort(function (x, y) { return y.p - x.p; }), h = "", baseDone = false;
    rows.forEach(function (x) {
      if (!baseDone && x.s === "d") { h += '<tr class="base"><td colspan="7">▬▬ 當前價格 $' + fp(r.price) + ' ▬▬</td></tr>'; baseDone = true; }
      var g = Math.round(x.i), dg = Math.round(x.v / a.maxV * 100);
      h += '<tr class="' + (x.s === "u" ? "up" : "dn") + '"><td>$' + fp(x.p) + '</td>' +
        '<td class="hide-m ' + (x.s === "u" ? "red" : "green") + '">' + (x.s === "u" ? "空單清算 ↑" : "多單清算 ↓") + '</td>' +
        '<td class="' + vcls(x.v) + '">' + fm(x.v) + '</td>' +
        '<td class="hide-m">' + (x.p >= r.price ? "+" : "\\u2212") + "$" + fp(Math.abs(x.p - r.price)) + '</td><td>' + sg(x.d) + '</td>' +
        '<td><span class="pill ' + lv(g) + '">' + g + '</span></td>' +
        '<td><span class="pill ' + lv(dg) + '">' + dg + '</span></td></tr>';
    });
    return '<details id="tbld"' + (tblOpen ? " open" : "") + '><summary><span>戰術數據表</span><small>點此收合 / 展開</small></summary>' +
      '<div class="help' + (tHelp ? " show" : "") + ' thelp" id="thelp">' + tHelpHtml() + '</div>' +
      '<div class="tlegend"><span>清算強度：</span><span class="vol1">100M 以上</span><span class="vol2">200M 以上</span><span>其餘為一般</span></div>' +
      '<div class="tw"><table class="tbl">' +
      '<tr><th>價格<span class="hide-m"> (USDT)</span></th><th class="hide-m">方向</th><th>清算強度</th><th class="hide-m">距現價 $</th><th>距現價 %</th>' +
      '<th>引力<button class="info" data-th="g" aria-label="引力說明">?</button></th><th>危險程度<button class="info" data-th="d" aria-label="危險程度說明">?</button></th></tr>' + h + '</table></div></details>';
  }

  // ---- 無感更新：把「新畫面」和「現有畫面」逐個比對，只改有變的文字與屬性，沒變的節點完全不動 ----
  function morphNode(a, b) {
    if (a.nodeType !== 1) { if (a.nodeValue !== b.nodeValue) { a.nodeValue = b.nodeValue; } return; }
    var i, n;
    for (i = 0; i < b.attributes.length; i++) {
      n = b.attributes[i].name;
      if (n === "open") { continue; }
      if (a.getAttribute(n) !== b.attributes[i].value) { a.setAttribute(n, b.attributes[i].value); }
    }
    for (i = a.attributes.length - 1; i >= 0; i--) {
      n = a.attributes[i].name;
      if (n !== "open" && !b.hasAttribute(n)) { a.removeAttribute(n); }
    }
    morphKids(a, b);
  }
  function morphKids(a, b) {
    var i, ac, bc;
    for (i = 0; i < b.childNodes.length; i++) {
      bc = b.childNodes[i]; ac = a.childNodes[i];
      if (!ac) { a.appendChild(bc.cloneNode(true)); continue; }
      if (ac.nodeType === bc.nodeType && (ac.nodeType !== 1 || (ac.nodeName === bc.nodeName && ac.namespaceURI === bc.namespaceURI))) { morphNode(ac, bc); }
      else { a.replaceChild(bc.cloneNode(true), ac); }
    }
    while (a.childNodes.length > b.childNodes.length) { a.removeChild(a.lastChild); }
  }
  function put(el, html, soft) {
    if (soft && el.firstChild) { var t = document.createElement("div"); t.innerHTML = html; morphKids(el, t); }
    else { el.innerHTML = html; }
  }

  function view(soft) {
    cur = null;
    DATA.ranges.forEach(function (r) { if (r.key === curKey) { cur = r; } });
    if (!cur) { cur = DATA.ranges[0]; curKey = cur.key; }
    document.querySelectorAll("[data-tab]").forEach(function (b) { b.classList.toggle("on", b.dataset.tab === curKey); });
    document.querySelectorAll("[data-lam]").forEach(function (b) { b.classList.toggle("on", b.dataset.lam === mode); });
    if (!cur.ok || !cur.bins || !cur.bins.length) { $("view").innerHTML = '<div class="pan err">此時間範圍暫時無法取得資料，稍後會自動重試。</div>'; return; }
    var a = analyze(cur);
    put($("px"), '<span class="sym">' + DATA.symbol + ' / USDT</span><span class="v">$' + fp(cur.price) + '</span><span class="mut" style="font-size:12px">現價</span>', soft);
    put($("view"), renderBias(a) +
      '<div class="two">' + card(a.up[0], "u") + card(a.dn[0], "d") + '</div>' +
      '<div class="main"><div class="hud">' + K + '<div class="ttl"><span>戰場雷達</span><small>±10% · 每格約 ' + (cur.bin / cur.price * 100).toFixed(2) + '% · 橫條 = 密度</small></div>' + radar(cur, a) + '</div>' + list(a, cur) + '</div>' +
      brief(cur, a) + table(cur, a), soft);
    var ib = $("info");
    if (ib) { ib.onclick = function () { helpOpen = !helpOpen; $("help").classList.toggle("show", helpOpen); }; }
    document.querySelectorAll("[data-th]").forEach(function (bt) {
      bt.onclick = function (e) {
        e.stopPropagation(); var k = bt.getAttribute("data-th"); tHelp = (tHelp === k ? null : k);
        var hp = $("thelp"); hp.innerHTML = tHelpHtml(); hp.classList.toggle("show", !!tHelp);
      };
    });
    var td = $("tbld"); if (td && !td._tg) { td._tg = 1; td.addEventListener("toggle", function () { tblOpen = td.open; }); }
  }

  var curKey = (location.hash.slice(1) || DATA.default);
  document.querySelectorAll("[data-tab]").forEach(function (b) {
    b.addEventListener("click", function () { curKey = b.dataset.tab; history.replaceState(null, "", "#" + curKey); view(); });
  });
  document.querySelectorAll("[data-lam]").forEach(function (b) {
    b.addEventListener("click", function () { mode = b.dataset.lam; try { localStorage.setItem("lam", mode); } catch (e) {} view(); });
  });
  window.addEventListener("hashchange", function () { curKey = location.hash.slice(1) || DATA.default; view(); });
  var lastS = JSON.stringify(DATA);
  window.__dashUpdate = function (nd) {
    var t = JSON.stringify(nd);
    if (t === lastS) { return; }                       // 資料完全沒變，就什麼都不做
    lastS = t; DATA = nd;
    $("upd").textContent = DATA.updated;
    try { view(true); }                                // 只更新有變的數字，不重畫整個畫面
    catch (e) { console.warn("增量更新失敗，改用整頁重畫", e); view(false); }
  };
  view();
})();
"""


FX_JS = """
(function () {
  var banner = document.getElementById("banner"), cv = document.getElementById("fx");
  if (!banner || !cv || !cv.getContext) { return; }
  try { if (window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches) { return; } } catch (e) {}
  var ctx = cv.getContext("2d"), IW = 1220, IH = 298, W = 0, H = 0, S = 1, OX = 0, OY = 0, dpr = 1, small = false;
  function resize() {
    var r = banner.getBoundingClientRect();
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    W = r.width; H = r.height; cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
    S = Math.max(W / IW, H / IH); OX = (W - IW * S) / 2; OY = (H - IH * S) / 2; small = W < 560;
  }
  resize(); window.addEventListener("resize", resize);
  function X(x) { return OX + x * S; }
  function Y(y) { return OY + y * S; }
  function rnd(a, b) { return a + Math.random() * (b - a); }
  var SRC = {
    L: { x: 132, y: 206, c: "90,255,190", tx: [880, 1120], ty: [214, 262] },
    R: { x: 1016, y: 234, c: "255,110,80", tx: [180, 430], ty: [216, 264] }
  };
  var JETS = [[372, 54, "L"], [824, 68, "R"], [952, 40, "R"]];
  var shells = [], parts = [], rings = [], flashes = [], bolts = [];
  var tShot = 0.5, tMis = 2.2, tBolt = 1.0, tEmb = 0, side = 0, shake = 0, last = 0, visible = true;

  function glow(x, y, r, c, a) {
    var g = ctx.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, "rgba(" + c + "," + a + ")"); g.addColorStop(1, "rgba(" + c + ",0)");
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, r, 0, 6.2832); ctx.fill();
  }
  function push(p) { parts.push(p); if (parts.length > (small ? 260 : 520)) { parts.shift(); } }

  function launch(kind, x0, y0, x1, y1, c, dur) {
    var apex = kind === "shell" ? rnd(36, 96) : (y0 + y1) / 2 - 10;
    var cy = kind === "shell" ? 2 * (apex - 0.25 * (y0 + y1)) : (y0 + y1) / 2 - 24;
    shells.push({ kind: kind, c: c, x0: x0, y0: y0, x1: x1, y1: y1, cx: (x0 + x1) / 2, cy: cy, t: 0, dur: dur, trail: [] });
  }
  function fire(sd) {
    var s = SRC[sd], tx = rnd(s.tx[0], s.tx[1]), ty = rnd(s.ty[0], s.ty[1]), dir = tx > s.x ? 1 : -1;
    launch("shell", s.x, s.y, tx, ty, s.c, rnd(1.5, 2.1));
    flashes.push({ x: s.x + dir * 16, y: s.y - 4, r: 46, t: 0, dur: 0.18, c: "255,200,120" });
    for (var i = 0; i < 12; i++) {
      push({ k: "spark", x: s.x + dir * 14, y: s.y - 4, vx: dir * rnd(80, 320), vy: rnd(-120, 60), g: 260, t: 0, life: rnd(0.15, 0.4), c: "255,214,140" });
    }
    for (var j = 0; j < 4; j++) {
      push({ k: "smoke", x: s.x + dir * 12, y: s.y - 2, vx: dir * rnd(10, 50), vy: rnd(-26, -6), r: rnd(6, 11), t: 0, life: rnd(0.8, 1.3), a: 0.22 });
    }
  }
  function explode(x, y, c, big) {
    var m = big ? 1 : 0.7, n = small ? 0.6 : 1;
    flashes.push({ x: x, y: y, r: 92 * m, t: 0, dur: 0.34, c: "255,170,70" });
    rings.push({ x: x, y: y, t: 0, dur: 0.75, rx: 140 * m, ry: 30 * m, c: c });
    var i;
    for (i = 0; i < 12 * n; i++) { push({ k: "fire", x: x + rnd(-12, 12), y: y + rnd(-6, 6), vx: rnd(-60, 60), vy: rnd(-130, -20), r: rnd(12, 28) * m, t: 0, life: rnd(0.45, 0.95) }); }
    for (i = 0; i < 40 * n; i++) { var a = rnd(-3.1, 0.1), v = rnd(140, 460) * m; push({ k: "spark", x: x, y: y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, g: 520, t: 0, life: rnd(0.45, 1.1), c: i % 3 ? "255,190,90" : c }); }
    for (i = 0; i < 9 * n; i++) { push({ k: "deb", x: x, y: y, vx: rnd(-200, 200) * m, vy: rnd(-300, -90) * m, g: 620, s: rnd(1.5, 4), rot: rnd(0, 6), t: 0, life: rnd(0.8, 1.3) }); }
    for (i = 0; i < 8 * n; i++) { push({ k: "smoke", x: x + rnd(-20, 20), y: y + rnd(-8, 6), vx: rnd(-22, 22), vy: rnd(-48, -14), r: rnd(14, 26) * m, t: 0, life: rnd(1.5, 2.4), a: 0.34 }); }
    shake = Math.max(shake, big ? 0.22 : 0.12);
  }
  function bolt(sd) {
    var bx = sd === "R" ? rnd(930, 1110) : rnd(170, 330), by = rnd(130, 200), pts = [[bx, by]], k;
    for (k = 1; k < 7; k++) { pts.push([bx + rnd(-26, 26) + k * (sd === "R" ? 6 : -6), by + k * rnd(9, 15)]); }
    bolts.push({ pts: pts, t: 0, dur: rnd(0.1, 0.22), c: sd === "R" ? "255,120,90" : "120,255,200" });
  }

  function step(dt) {
    tShot -= dt; tMis -= dt; tBolt -= dt; tEmb -= dt;
    if (tShot <= 0) { fire(side ? "R" : "L"); side = 1 - side; tShot = rnd(small ? 0.9 : 0.55, small ? 1.6 : 1.15); if (Math.random() < 0.25) { tShot = 0.18; } }
    if (tMis <= 0) {
      var j = JETS[Math.floor(Math.random() * JETS.length)], s = SRC[j[2]];
      launch("missile", j[0], j[1], rnd(s.tx[0], s.tx[1]), rnd(s.ty[0], s.ty[1]), s.c, rnd(0.8, 1.2));
      tMis = rnd(2.4, 4.4);
    }
    if (tBolt <= 0) { bolt(Math.random() < 0.5 ? "L" : "R"); tBolt = rnd(0.8, 2.4); }
    if (tEmb <= 0) {
      var rs = Math.random() < 0.55;
      push({ k: "ember", x: rs ? rnd(880, 1215) : rnd(5, 360), y: rnd(236, 298), vx: rnd(-8, 8), vy: rnd(-70, -22), r: rnd(1.1, 2.6), t: 0, life: rnd(1.6, 3.2), c: rs ? "255,150,60" : "120,255,190" });
      tEmb = small ? 0.14 : 0.07;
    }
    var i, sh;
    for (i = shells.length - 1; i >= 0; i--) {
      sh = shells[i]; sh.t += dt / sh.dur;
      var t = Math.min(1, sh.t), u = 1 - t;
      sh.x = u * u * sh.x0 + 2 * u * t * sh.cx + t * t * sh.x1;
      sh.y = u * u * sh.y0 + 2 * u * t * sh.cy + t * t * sh.y1;
      sh.trail.push([sh.x, sh.y]);
      if (sh.trail.length > (sh.kind === "missile" ? 26 : 16)) { sh.trail.shift(); }
      if (sh.kind === "missile" && Math.random() < 0.6) { push({ k: "smoke", x: sh.x, y: sh.y, vx: rnd(-6, 6), vy: rnd(-8, 4), r: rnd(3, 6), t: 0, life: rnd(0.5, 0.9), a: 0.18 }); }
      if (sh.t >= 1) { explode(sh.x1, sh.y1, sh.c, sh.kind === "shell"); shells.splice(i, 1); }
    }
    for (i = parts.length - 1; i >= 0; i--) {
      var p = parts[i]; p.t += dt;
      if (p.t >= p.life) { parts.splice(i, 1); continue; }
      if (p.g) { p.vy += p.g * dt; }
      p.x += p.vx * dt; p.y += p.vy * dt;
      if (p.k === "smoke") { p.r += 14 * dt; }
    }
    [flashes, rings, bolts].forEach(function (arr) {
      for (var q = arr.length - 1; q >= 0; q--) { arr[q].t += dt; if (arr[q].t >= arr[q].dur) { arr.splice(q, 1); } }
    });
    if (shake > 0) {
      shake -= dt; var m = shake > 0 ? Math.min(3, shake * 14) : 0;
      banner.style.transform = m ? "translate(" + rnd(-m, m).toFixed(1) + "px," + rnd(-m, m).toFixed(1) + "px)" : "";
    }
  }

  function draw() {
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H);
    var i, p, k;
    ctx.globalCompositeOperation = "source-over";
    parts.forEach(function (p) {
      var f = p.t / p.life;
      if (p.k === "smoke") { ctx.fillStyle = "rgba(24,20,20," + (p.a * (1 - f)).toFixed(3) + ")"; ctx.beginPath(); ctx.arc(X(p.x), Y(p.y), p.r * S, 0, 6.2832); ctx.fill(); }
      else if (p.k === "deb") { ctx.save(); ctx.translate(X(p.x), Y(p.y)); ctx.rotate(p.rot + p.t * 9); ctx.fillStyle = "rgba(20,14,10," + (1 - f).toFixed(2) + ")"; ctx.fillRect(-p.s * S, -p.s * S * 0.6, p.s * 2 * S, p.s * 1.2 * S); ctx.restore(); }
    });
    ctx.globalCompositeOperation = "lighter";
    rings.forEach(function (r) {
      var f = r.t / r.dur, e = 1 - Math.pow(1 - f, 2);
      ctx.strokeStyle = "rgba(" + r.c + "," + (0.8 * (1 - f)).toFixed(3) + ")"; ctx.lineWidth = 2.2 * S + 1;
      ctx.beginPath(); ctx.ellipse(X(r.x), Y(r.y + 12), r.rx * e * S, r.ry * e * S, 0, 0, 6.2832); ctx.stroke();
    });
    flashes.forEach(function (fl) { var f = fl.t / fl.dur; glow(X(fl.x), Y(fl.y), fl.r * S * (0.6 + 0.4 * f), fl.c, 0.62 * (1 - f)); });
    parts.forEach(function (p) {
      var f = p.t / p.life;
      if (p.k === "fire") {
        glow(X(p.x), Y(p.y), p.r * S * (0.7 + f * 0.8), f < 0.4 ? "255,190,80" : "255,90,30", 0.62 * (1 - f));
      } else if (p.k === "spark") {
        var sx = X(p.x), sy = Y(p.y);
        ctx.strokeStyle = "rgba(" + p.c + "," + (1 - f).toFixed(2) + ")"; ctx.lineWidth = Math.max(1, 1.8 * S);
        ctx.beginPath(); ctx.moveTo(sx, sy); ctx.lineTo(sx - p.vx * 0.03 * S, sy - p.vy * 0.03 * S); ctx.stroke();
      } else if (p.k === "ember") {
        var fl = 0.6 + 0.4 * Math.sin(p.t * 14 + p.x);
        glow(X(p.x), Y(p.y), p.r * 3.2 * S + 1, p.c, 0.8 * (1 - f) * fl);
      }
    });
    shells.forEach(function (sh) {
      var n = sh.trail.length, depth = 1 - sh.t * 0.5, base = (sh.kind === "missile" ? 2.0 : 4.0) * depth;
      for (i = 1; i < n; i++) {
        var a = i / n, A = sh.trail[i - 1], B = sh.trail[i];
        ctx.strokeStyle = "rgba(" + sh.c + "," + (0.75 * a).toFixed(3) + ")"; ctx.lineWidth = Math.max(1, base * a * 2.4 * S);
        ctx.beginPath(); ctx.moveTo(X(A[0]), Y(A[1])); ctx.lineTo(X(B[0]), Y(B[1])); ctx.stroke();
        ctx.strokeStyle = "rgba(255,255,255," + (0.6 * a).toFixed(3) + ")"; ctx.lineWidth = Math.max(0.8, base * a * 0.9 * S);
        ctx.beginPath(); ctx.moveTo(X(A[0]), Y(A[1])); ctx.lineTo(X(B[0]), Y(B[1])); ctx.stroke();
      }
      glow(X(sh.x), Y(sh.y), base * 5 * S + 2, sh.c, 0.8); glow(X(sh.x), Y(sh.y), base * 1.6 * S + 1, "255,255,255", 1);
    });
    bolts.forEach(function (b) {
      var f = b.t / b.dur, al = (1 - f) * (0.6 + 0.4 * Math.random());
      ctx.strokeStyle = "rgba(" + b.c + "," + (al * 0.6).toFixed(2) + ")"; ctx.lineWidth = 4 * S + 1; ctx.beginPath();
      for (k = 0; k < b.pts.length; k++) { ctx[k ? "lineTo" : "moveTo"](X(b.pts[k][0]), Y(b.pts[k][1])); } ctx.stroke();
      ctx.strokeStyle = "rgba(255,255,255," + al.toFixed(2) + ")"; ctx.lineWidth = Math.max(1, 1.3 * S); ctx.beginPath();
      for (k = 0; k < b.pts.length; k++) { ctx[k ? "lineTo" : "moveTo"](X(b.pts[k][0]), Y(b.pts[k][1])); } ctx.stroke();
    });
    ctx.globalCompositeOperation = "source-over";
  }

  function frame(ts) {
    requestAnimationFrame(frame);
    if (document.hidden || !visible) { last = 0; return; }
    if (!last) { last = ts; }
    var dt = Math.min(0.05, (ts - last) / 1000); last = ts;
    step(dt); draw();
  }
  try { new IntersectionObserver(function (e) { visible = e[0].isIntersecting; }).observe(banner); } catch (e) {}
  requestAnimationFrame(frame);
})();
"""

LOGO = ('<svg width="34" height="30" viewBox="0 0 30 26" aria-hidden="true"><rect x="3" y="12" width="3.4" height="10" fill="#3ddc97"/>'
        '<line x1="4.7" y1="8" x2="4.7" y2="25" stroke="#3ddc97"/><rect x="11" y="6" width="3.4" height="9" fill="#ff5c5c"/>'
        '<line x1="12.7" y1="2" x2="12.7" y2="19" stroke="#ff5c5c"/><rect x="19" y="9" width="3.4" height="11" fill="#3ddc97"/>'
        '<line x1="20.7" y1="4" x2="20.7" y2="23" stroke="#3ddc97"/></svg>')
GATE = ('<svg class="gate" width="15" height="15" viewBox="0 0 14 14" aria-hidden="true"><rect x="1.5" y="1.5" width="11" height="11" '
        'fill="none" stroke="#6f7b90"/><line x1="7" y1="1.5" x2="7" y2="12.5" stroke="#6f7b90"/><circle cx="5.3" cy="7" r=".8" fill="#6f7b90"/>'
        '<circle cx="8.7" cy="7" r=".8" fill="#6f7b90"/></svg>')


# 自動更新 (無感)：定時抓最新網頁，有新資料就只重畫畫面，不重新載入頁面
REFRESH_JS = """
(function () {
  var EVERY = __REFRESH__ * 1000, loadedAt = Date.now(), lastC = null, busy = false, fails = 0;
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
    var nd = doc.getElementById("dash-data");
    if (!nd) { throw new Error("no data"); }
    window.__dashUpdate(JSON.parse(nd.textContent));
    var nf = doc.querySelector(".foot"), of = document.querySelector(".foot");
    if (nf && of) { of.innerHTML = nf.innerHTML; }
  }
  function refresh() {
    if (busy) { return; }
    busy = true; loadedAt = Date.now();
    softRefresh().then(function () { fails = 0; })
      .catch(function (e) {
        fails++; console.warn("自動更新失敗 (" + fails + ")", e);
        if (fails >= 3) { location.reload(); }          // 連續失敗 3 次，才整頁重新載入一次，避免畫面卡在舊資料
      })
      .then(function () { busy = false; });
  }
  setTimeout(refresh, 3000);                                    // 剛打開 3 秒後先檢查一次，立刻換成最新版
  setInterval(function () { if (!document.hidden && Date.now() - loadedAt >= EVERY) { refresh(); } }, 15000);
  document.addEventListener("visibilitychange", function () {
    if (!document.hidden && Date.now() - loadedAt >= EVERY) { refresh(); }
  });
})();
"""


PAGE = """<!DOCTYPE html><html lang="zh-Hant"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>__BRAND__ 戰情室</title>
<style>__CSS__</style></head><body>
<div class="wrap">
  <div class="heroWrap">
  <div class="banner__CLS__" id="banner" role="img" aria-label="加密基地 戰情室：多空激戰">__BANNER__<canvas id="fx"></canvas></div>
  <div class="status">
    <span class="chip"><span class="dot"></span><b>衛星連線 · 正常</b></span>
    <span class="chip">情報更新 <span id="upd">__UPDATED__</span> (UTC+8)</span>
    <span class="chip">__GATE__基地通行：已授權</span>
  </div>
  </div>
  <div class="bar">
    <div class="grp"><span class="lab">作戰範圍</span>__TABS__</div>
    <div class="grp"><span class="lab">引力射程</span>
      <button class="btn" data-lam="near">近程</button><button class="btn" data-lam="mid">中程</button><button class="btn" data-lam="far">遠程</button></div>
  </div>
  <div class="px" id="px"></div>
  <div id="view"></div>
  <div class="foot"><span class="nw">資料來源：CoinGlass</span>　｜　<span class="nw">__NOTE__</span><br>
  清算強度為模型的相對強度，不是實際清算金額；引力為依距離加權後的關注度，不是價格預測；僅供參考，不構成投資建議</div>
</div>
<script type="application/json" id="dash-data">__DATA__</script>
<script>__JS__</script>
<script>__FX__</script>
<script>__RF__</script>
</body></html>"""


def build_dashboard_html(payload, watermark="", note="資料約每 5 分鐘更新一次", hero=True, refresh=0):
    tabs = "".join(
        f'<button class="btn" data-tab="{r["key"]}">{r["label"]}</button>' for r in payload["ranges"]
    )
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = PAGE
    for k, v in {
        "__CSS__": CSS.replace("__WM__", watermark),
        "__JS__": JS,
        "__FX__": FX_JS if hero else "",
        "__RF__": REFRESH_JS.replace("__REFRESH__", str(int(refresh))) if refresh else "",
        "__CLS__": "" if hero else " nohero",
        "__BANNER__": '<h1 class="sr">加密基地 戰情室</h1>' if hero else '<div><h1>加密基地　戰情室</h1><small>CRYPTO BASE · COMMAND CENTER</small></div>',
        "__GATE__": GATE,
        "__TABS__": tabs,
        "__BRAND__": payload.get("brand", BRAND),
        "__UPDATED__": payload.get("updated", ""),
        "__NOTE__": note,
        "__DATA__": data,
    }.items():
        html = html.replace(k, v)
    return html


# ============================ 假資料 (只用來看設計) ============================
def make_sample_payload():
    price = 48313.0
    bin_w = 128.0
    n = int(price * 0.10 / bin_w)
    liq = {  # 沿用你測試時的數字，單位：美元
        "12h": (77.9e6, 18.1e6), "24h": (151.7e6, 215.3e6), "3d": (336.8e6, 381.3e6),
        "7d": (3166.4e6, 1588.9e6), "30d": (8096.7e6, 3219.1e6), "90d": (12018.7e6, 5918.0e6),
    }
    scale = {"12h": 0.5, "24h": 1.0, "3d": 1.6, "7d": 2.4, "30d": 4.0, "90d": 6.0}
    labels = [("12h", "12H"), ("24h", "24H"), ("3d", "3D"), ("7d", "7D"), ("30d", "30D"), ("90d", "90D")]
    ranges = []
    for i, (key, label) in enumerate(labels):
        rnd = random.Random(100 + i)
        bins = []
        spikes = {rnd.randint(3, 8): 4.2, rnd.randint(14, 30): 2.2, -rnd.randint(3, 10): 1.5, -rnd.randint(14, 26): 1.3}
        for k in range(-n, n + 1):
            if k == 0:
                continue
            p = price + (k + 0.4) * bin_w
            base = rnd.lognormvariate(0, 0.55) * 30e6 * scale[key]
            base *= 1.0 + (1.8 if k > 0 else 0.0) * (1 - abs(k) / (n + 1))   # 上方偏密集
            base *= spikes.get(k, 1.0)
            if abs(k) <= 1:
                base *= 0.3
            bins.append([round(p, 1), round(base)])
        lg, sh = liq[key]
        ranges.append({"key": key, "label": label, "ok": True, "price": price, "bin": bin_w,
                       "bins": bins, "liq": {"long": lg, "short": sh}})
    return {"symbol": "BTC", "brand": BRAND, "updated": "2026-12-10 16:30", "default": "24h", "ranges": ranges}


def main():
    wm = ""
    try:  # 有 liquidation_table.py 的話，使用同一個浮水印
        import liquidation_table as lt
        wm = lt.watermark_url()
    except Exception as e:
        print("找不到浮水印設定，先略過：", e)
    os.makedirs("preview", exist_ok=True)
    hero = os.path.exists("hero-bg.webp")
    if hero:
        import shutil
        shutil.copy("hero-bg.webp", "preview/hero-bg.webp")
    else:
        print("提醒：找不到 hero-bg.webp，頁首先用文字版 (請把這個檔案放在同一個資料夾)")
    with open("preview/index.html", "w", encoding="utf-8") as f:
        f.write(build_dashboard_html(make_sample_payload(), watermark=wm, hero=hero))
    print("完成：請用瀏覽器打開 preview/index.html (資料是假的，只看設計)")


if __name__ == "__main__":
    main()
