#!/usr/bin/env python3
"""Mockup of the loading-dock web app from the RAB (Software CV Monitoring Loading Palet, Paket Hemat):
three sites (Daan Mogot 1, Daan Mogot 2, Semarang), the owner watching all of them from Daan Mogot 2, the people at
each site working the dock, and the owner's Telegram.

Each page is plain HTML and CSS (html/NN_name.html), rendered to a picture (pages/NN_name.png) by shoot.js. The camera
pictures are renders of a 3D loading dock (../scene), not footage; every figure is illustrative and every page says so.

    node ../scene/render.js        # once: the camera pictures (img/*.jpg + the overlay boxes, img/*.json)
    python3.13 build.py            # every page's HTML (+ img/plate_*.png crops)
    python3.13 build.py --icons    # refetch the icon subset after using a new icon (network)
    node shoot.js                  # every page to pages/*.png (shoot.js 03 05 for some)
"""

from __future__ import annotations

import html
import json
import sys
import urllib.request
from pathlib import Path

from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
HTML, IMG, FONTS = HERE / "html", HERE / "img", HERE / "fonts"
WM = "Mockup konsep · data dan angka ilustrasi · gambar kamera: render 3D, bukan rekaman"

# ------------------------------------------------------------------ the look
CSS = """
@font-face{font-family:Inter;src:url(../fonts/Inter-Regular.ttf);font-weight:400}
@font-face{font-family:Inter;src:url(../fonts/Inter-Medium.ttf);font-weight:500}
@font-face{font-family:Inter;src:url(../fonts/Inter-SemiBold.ttf);font-weight:600}
@font-face{font-family:Inter;src:url(../fonts/Inter-Bold.ttf);font-weight:700}
@font-face{font-family:MSL;src:url(../fonts/MaterialSymbolsRounded-Line.ttf)}
@font-face{font-family:MSF;src:url(../fonts/MaterialSymbolsRounded-Fill.ttf)}
:root{
 --bg:#f3f5f8;--surface:#fff;--surface-2:#f8fafc;--border:#e3e8ef;--border-2:#d3dae4;--hair:#eef1f5;
 --text:#0f172a;--text-2:#475569;--text-3:#8391a5;
 --brand:#2563eb;--brand-2:#1d4ed8;--brand-50:#eff5ff;
 --nav:#0b1220;--nav-text:#c5cfdd;--nav-muted:#5f6f86;--nav-on:rgba(59,130,246,.16);--nav-accent:#3b82f6;--nav-icon:#60a5fa;
 --gridc:#e9edf2;--axisc:#c9d1dc;
 --mk:#16a34a;--mp:#dc2626;--dm1:#2563eb;--dm2:#7c3aed;--smg:#0891b2;
 --ok:#079455;--bad:#dc2626;--warn:#d97706;
}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1920px;height:1080px;overflow:hidden}
body{font-family:Inter,sans-serif;font-size:14px;line-height:1.4;color:var(--text);background:var(--bg);-webkit-font-smoothing:antialiased;position:relative}
b{font-weight:600}
.i{font-family:MSL;font-weight:400;font-style:normal;font-size:20px;line-height:1;display:inline-block;white-space:nowrap;direction:ltr;font-feature-settings:'liga';-webkit-font-smoothing:antialiased;vertical-align:middle;flex:none}
.i.f{font-family:MSF}
.tn{font-variant-numeric:tabular-nums}
.mono{font-family:'Liberation Mono',monospace;letter-spacing:-.01em}
.mut{color:var(--text-3)} .sec{color:var(--text-2)}
.row{display:flex;align-items:center;gap:10px}
.col{display:flex;flex-direction:column}
.grow{flex:1;min-width:0}
.ell{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.wm{position:absolute;right:20px;bottom:7px;font-size:11px;color:var(--text-3);letter-spacing:.01em}
/* app shell */
.app{display:grid;grid-template-columns:252px 1fr;height:1080px}
.side{background:var(--nav);color:var(--nav-text);display:flex;flex-direction:column;padding:16px 12px 14px}
.brand{display:flex;align-items:center;gap:11px;padding:2px 8px 6px}
.logo{width:36px;height:36px;border-radius:10px;background:linear-gradient(135deg,#3b82f6,#1d4ed8);display:grid;place-items:center;color:#fff;flex:none}
.brand b{color:#fff;font-size:15px;display:block;line-height:1.2}
.brand small{color:var(--nav-muted);font-size:12px}
.sitebox{margin:12px 4px 2px;border:1px solid #1e293b;border-radius:10px;padding:9px 10px;display:flex;align-items:center;gap:10px;background:#0f1a2c}
.sitebox b{color:#fff;font-size:13px;display:block;line-height:1.2}
.sitebox small{color:var(--nav-muted);font-size:11.5px;display:block}
.ng{margin-top:14px}
.ng .t{font-size:10.5px;letter-spacing:.09em;text-transform:uppercase;color:var(--nav-muted);padding:0 10px 6px;font-weight:600}
.ni{display:flex;align-items:center;gap:11px;height:35px;padding:0 10px;border-radius:8px;font-size:13.5px;font-weight:500;position:relative;color:var(--nav-text)}
.ni .i{font-size:19px;color:#7d8da5}
.ni.on{background:var(--nav-on);color:#fff}
.ni.on .i{color:var(--nav-icon)}
.ni.on:before{content:"";position:absolute;left:-12px;top:8px;bottom:8px;width:3px;border-radius:0 3px 3px 0;background:var(--nav-accent)}
.ni .nb{margin-left:auto;background:#dc2626;color:#fff;font-size:11px;font-weight:600;border-radius:10px;padding:1px 7px;line-height:16px}
.ni .nt{margin-left:auto;font-size:10.5px;color:var(--nav-muted);font-weight:600;letter-spacing:.03em}
.sfoot{margin-top:auto;border-top:1px solid #1b2537;padding:14px 6px 0;display:flex;gap:10px;align-items:center}
.sfoot b{color:#fff;font-size:13px;display:block}
.sfoot small{color:var(--nav-muted);font-size:11.5px}
.main{display:flex;flex-direction:column;min-width:0;height:1080px}
.top{height:64px;background:var(--surface);border-bottom:1px solid var(--border);display:flex;align-items:center;gap:12px;padding:0 26px;flex:none}
.sel{display:flex;align-items:center;gap:10px;border:1px solid var(--border);border-radius:9px;height:42px;padding:0 10px 0 12px}
.sel b{display:block;font-size:13.5px;line-height:1.15}
.sel small{display:block;font-size:11.5px;color:var(--text-3);line-height:1.15}
.search{width:440px;display:flex;align-items:center;gap:10px;background:var(--surface-2);border:1px solid var(--border);border-radius:10px;height:42px;padding:0 12px;color:var(--text-3);font-size:13.5px}
.kbd{margin-left:auto;white-space:nowrap;font-size:11px;border:1px solid var(--border-2);border-radius:5px;padding:1px 6px;color:var(--text-3);background:var(--surface)}
.top .right{margin-left:auto;display:flex;align-items:center;gap:10px}
.chip{display:inline-flex;align-items:center;gap:6px;height:30px;padding:0 11px;border-radius:15px;background:var(--surface-2);border:1px solid var(--border);font-size:12.5px;font-weight:500;color:var(--text-2);white-space:nowrap}
.chip.ok{background:#ecfdf3;border-color:#c6f0d6;color:#067647}
.chip.warn{background:#fffaeb;border-color:#fde7b0;color:#b54708}
.chip.live{background:#fef2f2;border-color:#fecaca;color:#b42318;font-weight:700;letter-spacing:.03em}
.dot{width:8px;height:8px;border-radius:50%;background:currentColor;display:inline-block;flex:none}
.iconbtn{width:38px;height:38px;border-radius:9px;display:grid;place-items:center;color:var(--text-2);position:relative}
.iconbtn .nd{position:absolute;top:6px;right:5px;min-width:17px;height:17px;border-radius:9px;background:#dc2626;border:2px solid var(--surface);color:#fff;font-size:10px;font-weight:700;display:grid;place-items:center;padding:0 3px}
.av{border-radius:50%;display:inline-grid;place-items:center;color:#fff;font-weight:600;flex:none;letter-spacing:.02em}
.content{padding:20px 26px 28px;flex:1;min-height:0;display:flex;flex-direction:column;gap:16px}
.ph{display:flex;align-items:flex-end;gap:16px;flex:none}
.ph h1{font-size:24px;font-weight:600;letter-spacing:-.015em;line-height:1.2;display:flex;align-items:center;gap:10px}
.ph p{color:var(--text-2);margin-top:5px;font-size:14px}
.ph .acts{margin-left:auto;display:flex;gap:10px;align-items:center}
.crumb{font-size:13px;color:var(--text-3);margin-bottom:6px;display:flex;align-items:center;gap:4px}
.btn{height:38px;padding:0 14px;border-radius:9px;border:1px solid var(--border-2);background:var(--surface);display:inline-flex;align-items:center;gap:8px;font-weight:500;font-size:13.5px;color:var(--text);white-space:nowrap}
.btn .i{font-size:18px}
.btn.sm{height:30px;padding:0 10px;font-size:12.5px;border-radius:8px}
.btn.sm .i{font-size:16px}
.btn.pri{background:var(--brand);border-color:var(--brand);color:#fff}
.btn.ok{background:#079455;border-color:#079455;color:#fff}
.btn.red{background:#dc2626;border-color:#dc2626;color:#fff}
.btn.danger{color:#b42318;border-color:#fecdca;background:#fff5f4}
.btn.ghost{border-color:transparent;background:transparent;color:var(--text-2)}
.lnk{color:var(--brand);font-weight:500;font-size:13px;display:inline-flex;align-items:center;gap:2px;white-space:nowrap}
.card{background:var(--surface);border:1px solid var(--border);border-radius:14px;box-shadow:0 1px 2px rgba(16,24,40,.04);min-width:0;min-height:0;display:flex;flex-direction:column}
.ch{display:flex;align-items:center;gap:10px;padding:14px 18px 0;flex:none}
.ch h3{font-size:15px;font-weight:600;white-space:nowrap}
.ch .sub{color:var(--text-3);font-size:12.5px;white-space:nowrap}
.ch .r{margin-left:auto;color:var(--text-3);font-size:12.5px;display:flex;align-items:center;gap:10px}
.ch>.i{color:var(--text-3);font-size:19px}
.cb{padding:12px 18px 16px;min-height:0}
.it{width:34px;height:34px;border-radius:10px;display:grid;place-items:center;flex:none}
.it.red{background:#fef2f2;color:#dc2626}.it.amber{background:#fffaeb;color:#d97706}.it.blue{background:#eff5ff;color:#2563eb}
.it.green{background:#ecfdf3;color:#079455}.it.violet{background:#f4f0ff;color:#6d28d9}.it.slate{background:#f1f5f9;color:#475569}
.it.cyan{background:#ecfeff;color:#0e7490}
.kpi{padding:14px 18px;gap:6px}
.kpi .kl{display:flex;align-items:center;gap:10px;color:var(--text-2);font-weight:500;font-size:13px}
.kpi .v{font-size:29px;font-weight:600;letter-spacing:-.02em;line-height:1.05;display:flex;align-items:baseline;gap:8px}
.kpi .v small{font-size:15px;color:var(--text-3);font-weight:500;letter-spacing:0}
.kpi .s{color:var(--text-3);font-size:12.5px;display:flex;align-items:center;gap:6px;flex-wrap:wrap}
.up{color:#067647;font-weight:600;display:inline-flex;align-items:center}
.down{color:#b42318;font-weight:600;display:inline-flex;align-items:center}
.up .i,.down .i{font-size:16px}
.bd{display:inline-flex;align-items:center;gap:4px;height:22px;padding:0 8px;border-radius:6px;font-size:12px;font-weight:600;white-space:nowrap;flex:none}
.bd .i{font-size:15px}
.bd.red{background:#fef2f2;color:#b42318}.bd.amber{background:#fffaeb;color:#b54708}.bd.blue{background:#eff5ff;color:#1d4ed8}
.bd.slate{background:#f1f5f9;color:#475569}.bd.green{background:#ecfdf3;color:#067647}.bd.violet{background:#f4f0ff;color:#5b21b6}
.bd.cyan{background:#ecfeff;color:#0e7490}
.bd.mk{background:#ecfdf3;color:#15803d}.bd.mp{background:#fef2f2;color:#b91c1c}
.st{display:inline-flex;align-items:center;gap:7px;font-size:13px;font-weight:500;white-space:nowrap}
.st .dot{width:7px;height:7px}
.cam{display:inline-flex;align-items:center;gap:4px;height:22px;padding:0 7px;border-radius:6px;background:#f1f5f9;color:#334155;font-size:11.5px;font-weight:600;white-space:nowrap;flex:none}
.cam .i{font-size:14px}
.plate{display:inline-flex;align-items:center;height:24px;padding:0 8px;border:1.5px solid #111827;border-radius:4px;background:#fff;color:#111827;font-weight:700;font-size:12.5px;letter-spacing:.04em;white-space:nowrap;font-variant-numeric:tabular-nums}
.site{display:inline-flex;align-items:center;gap:6px;font-size:13px;font-weight:500;white-space:nowrap}
.site i{width:8px;height:8px;border-radius:2px;display:inline-block}
.tbl{width:100%;border-collapse:collapse}
.tbl th{text-align:left;font-size:12px;font-weight:600;color:var(--text-3);padding:9px 12px;border-bottom:1px solid var(--border);background:var(--surface-2);white-space:nowrap}
.tbl td{padding:9px 12px;border-bottom:1px solid var(--hair);vertical-align:middle;font-size:13.5px}
.tbl tr.on td{background:#f5f9ff}
.tbl tr.bad td{background:#fff8f7}
.tbl.cp td{padding-top:7px;padding-bottom:7px}
.tbl.cp th{padding-top:7px;padding-bottom:7px}
.tbl tr:last-child td{border-bottom:none}
.tbl td.r,.tbl th.r{text-align:right}
.thumb{border-radius:6px;object-fit:cover;display:block;background:#0b1220;flex:none}
.tg{width:36px;height:20px;border-radius:10px;background:#cbd5e1;position:relative;flex:none;display:inline-block}
.tg:after{content:"";position:absolute;top:2px;left:2px;width:16px;height:16px;border-radius:50%;background:#fff;box-shadow:0 1px 2px rgba(0,0,0,.25)}
.tg.on{background:var(--brand)}.tg.on:after{left:18px}
.seg{display:inline-flex;background:#e9edf2;border-radius:9px;padding:3px;gap:2px}
.seg>span{height:30px;padding:0 12px;border-radius:7px;font-size:13px;font-weight:500;color:var(--text-2);display:inline-flex;align-items:center;gap:6px;white-space:nowrap}
.seg>span.on{background:var(--surface);color:var(--text);box-shadow:0 1px 2px rgba(16,24,40,.1)}
.seg .i{font-size:18px}
.tabs{display:flex;gap:24px;border-bottom:1px solid var(--border);padding:0 18px;flex:none}
.tabs>span{padding:12px 2px 11px;font-weight:500;color:var(--text-2);display:inline-flex;gap:7px;align-items:center;font-size:13.5px;white-space:nowrap}
.tabs>span.on{color:var(--brand);box-shadow:inset 0 -2px 0 var(--brand)}
.tabs .n{background:#eef1f5;color:var(--text-2);border-radius:10px;padding:0 7px;font-size:12px;line-height:18px}
.tabs span.on .n{background:var(--brand-50);color:var(--brand)}
.flt{display:inline-flex;align-items:center;gap:6px;height:32px;padding:0 10px 0 12px;border:1px solid var(--border-2);border-radius:8px;font-size:13px;color:var(--text-2);background:var(--surface);white-space:nowrap}
.flt b{color:var(--text);font-weight:500}
.flt .i{font-size:17px;color:var(--text-3)}
.inp{display:flex;align-items:center;gap:8px;height:34px;padding:0 10px;border:1px solid var(--border-2);border-radius:8px;color:var(--text);font-size:13.5px;background:var(--surface)}
.inp.ph{color:var(--text-3)}
.fl{font-size:12px;font-weight:600;color:var(--text-2);margin-bottom:5px;display:flex;align-items:center;gap:6px}
.kv{display:grid;grid-template-columns:150px 1fr;row-gap:10px;column-gap:12px;font-size:13.5px;align-items:center}
.kv>span:nth-child(odd){color:var(--text-3)}
.lg{display:flex;gap:16px;font-size:12px;color:var(--text-2);align-items:center;flex-wrap:wrap}
.lg span{display:inline-flex;align-items:center;gap:6px}
.sw{width:10px;height:10px;border-radius:3px;display:inline-block;flex:none}
.hb{display:grid;grid-template-columns:var(--lw,160px) 1fr 70px;align-items:center;column-gap:12px;height:30px;font-size:13px}
.hb .hl{color:var(--text-2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.hb .ht{height:100%;display:flex;align-items:center}
.hb .ht i{height:12px;border-radius:0 4px 4px 0;display:block}
.hb .hv{text-align:right;font-weight:600}
.chart svg{display:block;overflow:visible}
.chart text{font-family:Inter}
.ax{font-size:11px;fill:var(--text-3);font-variant-numeric:tabular-nums}
.gl{stroke:var(--gridc);stroke-width:1;shape-rendering:crispEdges}
.bl{stroke:var(--axisc);stroke-width:1;shape-rendering:crispEdges}
.tile{position:relative;border-radius:8px;overflow:hidden;background:#000}
.tile img{width:100%;height:100%;object-fit:fill;display:block}
.tile svg{position:absolute;inset:0;width:100%;height:100%}
.tl{position:absolute;left:8px;top:8px;display:flex;align-items:center;gap:6px;background:rgba(10,14,19,.82);color:#e9eef4;font-size:11.5px;font-weight:600;padding:3px 8px;border-radius:6px;white-space:nowrap}
.tr{position:absolute;right:8px;top:8px;display:flex;align-items:center;gap:5px;background:rgba(10,14,19,.82);color:#e9eef4;font-size:11.5px;font-weight:500;padding:3px 8px;border-radius:6px;white-space:nowrap}
.tb{position:absolute;left:8px;bottom:8px;display:flex;align-items:center;gap:6px;background:rgba(10,14,19,.82);color:#e9eef4;font-size:11.5px;font-weight:600;padding:3px 8px;border-radius:6px;white-space:nowrap}
.tr .i,.tl .i,.tb .i{font-size:15px}
.tsep{width:1px;height:12px;background:rgba(255,255,255,.3);margin:0 2px}
.rec{width:8px;height:8px;border-radius:50%;background:#ef4444;display:inline-block;box-shadow:0 0 0 3px rgba(239,68,68,.25)}
.ev{display:flex;gap:12px;align-items:center;padding:9px 0;border-bottom:1px solid var(--hair)}
.ev:last-child{border-bottom:none}
.ev .t1{font-weight:600;font-size:13.5px;display:flex;align-items:center;gap:7px}
.ev .t2{color:var(--text-3);font-size:12.5px;margin-top:2px}
.prog{height:6px;border-radius:3px;background:#e9edf2;overflow:hidden}
.prog i{display:block;height:100%;border-radius:3px}
.sect{font-size:11.5px;font-weight:600;letter-spacing:.07em;text-transform:uppercase;color:var(--text-3);margin:2px 0 8px}
.note{display:flex;gap:10px;align-items:flex-start;background:#f8fafc;border:1px solid var(--border);border-radius:10px;padding:10px 12px;font-size:12.5px;color:var(--text-2)}
.note .i{font-size:18px;color:var(--text-3)}
.match{display:grid;grid-template-columns:150px 1fr 1fr 1fr 120px;border:1px solid var(--border);border-radius:10px;overflow:hidden}
.match>div{padding:10px 12px;border-bottom:1px solid var(--hair);font-size:13.5px;display:flex;align-items:center;gap:8px;min-height:44px}
.match>div.h{background:var(--surface-2);font-size:12px;font-weight:600;color:var(--text-3);min-height:36px}
.match>div.k{color:var(--text-2);font-weight:500}
.match>div.last{border-bottom:none}
.match>div.x{background:#fff6f5}
/* slides and phones */
.slide{padding:42px 60px 34px;height:1080px;display:flex;flex-direction:column;gap:18px;background:#fff}
.eyebrow{font-size:13px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:var(--brand)}
.slide h1{font-size:34px;font-weight:700;letter-spacing:-.02em;line-height:1.15;margin-top:6px}
.slide .lead{font-size:16.5px;color:var(--text-2);margin-top:8px;max-width:1500px}
.phone{width:372px;height:790px;border-radius:54px;background:#0b0f17;padding:11px;box-shadow:0 30px 70px rgba(15,23,42,.25),0 0 0 2px #2b3445 inset;flex:none}
.screen{width:100%;height:100%;border-radius:44px;overflow:hidden;background:#f3f5f8;position:relative;display:flex;flex-direction:column}
.notch{position:absolute;top:10px;left:50%;transform:translateX(-50%);width:108px;height:31px;border-radius:16px;background:#0b0f17;z-index:5}
.sbar{height:50px;display:flex;align-items:flex-end;justify-content:space-between;padding:0 28px 7px;font-weight:600;font-size:14px;flex:none}
"""

# ------------------------------------------------------------------ small parts
USED: dict[bool, set] = {False: set(), True: set()}


def I(name: str, fill: bool = False, size: int | None = None, color: str | None = None) -> str:
    USED[fill].add(name)
    st = ";".join(s for s in (f"font-size:{size}px" if size else "", f"color:{color}" if color else "") if s)
    return f'<span class="i{" f" if fill else ""}"{f" style={chr(34)}{st}{chr(34)}" if st else ""}>{name}</span>'


def num(v: float, dec: int = 0) -> str:
    """Indonesian figures: 12.475 and 88,5."""
    return f"{v:,.{dec}f}".replace(",", "_").replace(".", ",").replace("_", ".")


AV = ["#2563eb", "#0e7490", "#7c3aed", "#be185d", "#c2410c", "#15803d", "#475569", "#a16207"]


def avatar(name: str, size: int = 32) -> str:
    ini = "".join(w[0] for w in name.split()[:2]).upper()
    col = AV[sum(map(ord, name)) % len(AV)]
    return f'<span class="av" style="width:{size}px;height:{size}px;background:{col};font-size:{size * 0.38:.0f}px">{ini}</span>'


def bd(text: str, tone: str = "slate", icon: str | None = None) -> str:
    return f'<span class="bd {tone}">{I(icon, True) if icon else ""}{text}</span>'


def st(text: str, colour: str) -> str:
    return f'<span class="st"><span class="dot" style="color:{colour}"></span>{text}</span>'


def cam(label: str) -> str:
    return f'<span class="cam">{I("videocam", True)}{label}</span>'


def plate(p: str) -> str:
    return f'<span class="plate">{p}</span>'


def tg(on: bool = True) -> str:
    return f'<span class="tg{" on" if on else ""}"></span>'


SITES = {"DM1": ("Daan Mogot 1", "var(--dm1)"), "DM2": ("Daan Mogot 2", "var(--dm2)"), "SMG": ("Semarang", "var(--smg)")}


def site(code: str, short: bool = False) -> str:
    name, col = SITES[code]
    return f'<span class="site"><i style="background:{col}"></i>{code if short else name}</span>'


def prod(p: str) -> str:
    return bd("Minyakita", "mk") if p == "MK" else bd("Merah Putih", "mp")


RES = {"Sesuai": ("green", "check_circle"), "Selisih": ("red", "error"), "In Progress": ("blue", "progress_activity"),
       "Perlu Verifikasi": ("amber", "help"), "Menunggu SJ": ("slate", "description")}


def res(r: str) -> str:
    tone, icon = RES[r]
    return bd(r, tone, icon)


EXS = {"Open": "#dc2626", "In Review": "#d97706", "Resolved": "#079455"}


def exst(s: str) -> str:
    return st(s, EXS[s])


SEV = {"High": ("red", "error"), "Medium": ("amber", "warning"), "Low": ("blue", "info")}


def sev(s: str) -> str:
    return bd(s, *SEV[s])


def card(title: str, body: str, *, icon: str | None = None, sub: str = "", right: str = "", style: str = "",
         cb_style: str = "", cls: str = "") -> str:
    head = ""
    if title:
        head = (f'<div class="ch">{I(icon) if icon else ""}<h3>{title}</h3>'
                f'{f"<span class={chr(34)}sub{chr(34)}>{sub}</span>" if sub else ""}'
                f'{f"<div class={chr(34)}r{chr(34)}>{right}</div>" if right else ""}</div>')
    return f'<div class="card {cls}" style="{style}">{head}<div class="cb" style="{cb_style}">{body}</div></div>'


def kpi(icon: str, tone: str, label: str, value: str, sub: str = "", style: str = "") -> str:
    return (f'<div class="card kpi" style="{style}"><div class="kl"><span class="it {tone}">{I(icon, True)}</span>{label}</div>'
            f'<div class="v tn">{value}</div><div class="s">{sub}</div></div>')


def hbar(label: str, value: float, vmax: float, colour: str, text: str | None = None, lw: int = 160) -> str:
    w = max(1.0, 100 * value / vmax)
    return (f'<div class="hb" style="--lw:{lw}px"><span class="hl">{label}</span><span class="ht"><i style="width:{w:.1f}%;background:{colour}"></i></span>'
            f'<span class="hv tn">{text if text is not None else num(value)}</span></div>')


# ------------------------------------------------------------------ camera pictures with the AI overlay
def meta(name: str) -> dict:
    return json.loads((IMG / f"{name}.json").read_text())["objects"]


OK_C, BAD_C, AMB_C, BLUE_C, CYAN_C, LINE_C = "#16a34a", "#dc2626", "#d97706", "#2563eb", "#0891b2", "#e11d48"


def _k(tw: float) -> float:
    """Overlay text and strokes are drawn in 1280 x 720 picture units; this keeps them readable at a tile's width."""
    return 1280 / tw * 0.8


def tag(x: float, y: float, text: str, colour: str, k: float = 1.0, up: bool = True, size: float = 14.0, right: bool = False) -> str:
    f = size * k
    w = len(text) * f * 0.62 + f * 1.2
    h = f * 1.8
    if right:
        x -= w
    ty = y - h - 3 * k if up else y + 3 * k
    x = min(max(x, 3), 1277 - w)
    ty = min(max(ty, 3), 717 - h)
    return (f'<rect x="{x:.0f}" y="{ty:.0f}" width="{w:.0f}" height="{h:.0f}" rx="{4 * k:.0f}" fill="{colour}"/>'
            f'<text x="{x + f * 0.6:.0f}" y="{ty + h * 0.69:.0f}" font-size="{f:.1f}" font-weight="700" fill="#fff" '
            f'font-family="Inter">{html.escape(text)}</text>')


def rbox(b, colour: str, width: float = 3, dash: str = "") -> str:
    x1, y1, x2, y2 = b
    return (f'<rect x="{x1:.0f}" y="{y1:.0f}" width="{x2 - x1:.0f}" height="{y2 - y1:.0f}" fill="none" stroke="{colour}" '
            f'stroke-width="{width:.1f}" rx="3"{f" stroke-dasharray={chr(34)}{dash}{chr(34)}" if dash else ""}/>')


def poly(pts, colour: str, k: float, fill: str = "none", dash: str = "") -> str:
    d = " ".join(f"{x},{y}" for x, y in pts)
    return (f'<polygon points="{d}" fill="{fill}" stroke="{colour}" stroke-width="{2.5 * k:.1f}"'
            f'{f" stroke-dasharray={chr(34)}{dash}{chr(34)}" if dash else ""}/>')


def svg(parts: list[str]) -> str:
    return f'<svg viewBox="0 0 1280 720" preserveAspectRatio="none">{"".join(parts)}</svg>'


def ov_front(name: str, tw: float, plate_txt: str, conf: str = "98%") -> str:
    """CAM-01: the truck and the plate ANPR read."""
    o, k = meta(name), _k(tw)
    s = [rbox(o["truck"], BLUE_C, 2.5 * k, f"{9 * k:.0f} {6 * k:.0f}"),
         tag(o["truck"][0] + 4 * k, o["truck"][3] - 4 * k, "Truk box · 0,97", BLUE_C, k)]
    x1, y1, x2, y2 = o["plate"]
    pad = 5 * k
    s.append(rbox((x1 - pad, y1 - pad, x2 + pad, y2 + pad), OK_C, 3 * k))
    s.append(tag(x1 - pad, y1 - pad, f"ANPR {plate_txt} · {conf}", OK_C, k))
    return svg(s)


def ov_rear(name: str, tw: float, filled: int, show: tuple = (), carry: str = "", carry_no: int = 0, note: str = "", bad: bool = False) -> str:
    """CAM-02: the open rear doors, the last pallets that can be seen inside, the pallet going in."""
    o, k = meta(name), _k(tw)
    door = o["door"]
    s = [poly(door, CYAN_C, k, "rgba(8,145,178,.08)", f"{9 * k:.0f} {6 * k:.0f}"),
         tag(door[3][0], door[3][1] - 2 * k, note or f"Pintu belakang · {filled}/12 palet di dalam", BAD_C if bad else CYAN_C, k)]
    for b in o["bed"]:
        if b["n"] in show and b["box"]:
            s.append(rbox(b["box"], BAD_C if bad else OK_C, 2.2 * k))
            s.append(tag(b["box"][0], b["box"][3], f'P{b["n"]} · {b["brand"]}', BAD_C if bad else OK_C, k, up=False, size=11))
    if carry and o.get("load"):
        x1, y1, x2, y2 = o["load"]
        s.append(rbox((x1, y1, x2, y2), OK_C, 3 * k))
        s.append(tag(x1 - 6 * k, y1 + 10 * k, f'P{carry_no} · {"Minyakita" if carry == "MK" else "Merah Putih"} · masuk', OK_C, k, up=False, right=True))
    if o.get("rplate"):
        x1, y1, x2, y2 = o["rplate"]
        s.append(rbox((x1 - 3 * k, y1 - 3 * k, x2 + 3 * k, y2 + 3 * k), OK_C, 2 * k))
    return svg(s)


def ov_side(name: str, tw: float, pno: int, brand: str, count: str = "60/60", short: bool = False, line_label: bool = True) -> str:
    """CAM-03: the counting line at the rear door, the forklift, the pallet with its count and product."""
    o, k = meta(name), _k(tw)
    s = [poly(o["apron"], BLUE_C, k * 0.8, "rgba(37,99,235,.10)", f"{7 * k:.0f} {5 * k:.0f}")]
    (ax, ay), (bx, by) = o["count_line"]
    s.append(f'<line x1="{ax}" y1="{ay}" x2="{bx}" y2="{by}" stroke="{LINE_C}" stroke-width="{4 * k:.1f}" '
             f'stroke-dasharray="{12 * k:.0f} {7 * k:.0f}"/>')
    for x, y in ((ax, ay), (bx, by)):
        s.append(f'<circle cx="{x}" cy="{y}" r="{6 * k:.1f}" fill="{LINE_C}" stroke="#fff" stroke-width="{2 * k:.1f}"/>')
    if line_label:
        s.append(tag(min(ax, bx) - 150 * k, max(ay, by) - 4 * k, "GARIS HITUNG", LINE_C, k))
    if o.get("forklift"):
        fx = o["forklift"]
        s.append(rbox(fx, AMB_C, 2.4 * k))
        s.append(tag(fx[2] - 120 * k, fx[3], "Forklift · 0,96", AMB_C, k, up=False, size=12))
    if o.get("load"):
        col = BAD_C if short else OK_C
        lb = o["load"]
        s.append(rbox(lb, col, 3.4 * k))
        s.append(tag(lb[0], lb[1], f'P{pno} · {"Minyakita" if brand == "MK" else "Merah Putih"} · {count}', col, k))
        s.append(tag(lb[0], lb[3], f'{o.get("load_visible", 0)} box terlihat · 5 layer × 12', "#0f172a", k, up=False, size=12))
        for g in o.get("gaps") or []:
            if g:
                s.append(rbox(g, BAD_C, 2.4 * k, f"{5 * k:.0f} {3 * k:.0f}"))
    return svg(s)


def tile(name: str, w: int, label: str = "", right: str = "", bottom: str = "", ov: str = "", h: int | None = None) -> str:
    h = h or round(w * 9 / 16)
    return (f'<div class="tile" style="width:{w}px;height:{h}px;flex:none"><img src="../img/{name}.jpg">{ov}'
            f'{f"<div class={chr(34)}tl{chr(34)}>{label}{f"<span class={chr(34)}tsep{chr(34)}></span>{right}" if right else ""}</div>" if label else ""}'
            f'{f"<div class={chr(34)}tb{chr(34)}>{bottom}</div>" if bottom else ""}</div>')


def plate_crop(name: str, out: str, scale: int = 5) -> str:
    """The plate as ANPR cut it out of the picture, enlarged."""
    x1, y1, x2, y2 = meta(name)["plate"]
    pw, ph = x2 - x1, y2 - y1
    im = Image.open(IMG / f"{name}.jpg").crop((int(x1 - pw * .18), int(y1 - ph * .45), int(x2 + pw * .18), int(y2 + ph * .45)))
    im = im.resize((im.width * scale, im.height * scale), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 80, 2))
    im.save(IMG / f"{out}.png")
    return f"../img/{out}.png"


# ------------------------------------------------------------------ shell
NAV = [
    ("MONITORING", [("space_dashboard", "Overview", "overview"), ("videocam", "Live Monitoring", "live"),
                    ("local_shipping", "Loading Sessions", "sessions")]),
    ("VERIFIKASI", [("description", "Surat Jalan", "sj"), ("report", "Exceptions", "exc")]),
    ("DATA", [("history", "Riwayat Loading", "history"), ("bar_chart", "Reports", "reports")]),
    ("PENGATURAN", [("photo_camera", "Kamera & Zona", "cameras"), ("rule", "Loading Rules", "rules"),
                    ("send", "Notifikasi Telegram", "notif"), ("group", "Users & Roles", "users"),
                    ("monitor_heart", "System Health", "health")]),
]
OWNER_HIDE = {"sj"}            # the owner reads; uploading delivery notes is the dock's work
FIELD_HIDE = {"notif"}         # the owner's Telegram is set at HQ
OP_HIDE = {"notif", "users", "rules", "cameras", "health"}   # an operator works the dock, the admin sets it up
PEOPLE = {"owner": ("Hendra Wijaya", "Owner · HQ"), "admin": ("Rina Kusuma", "Admin · DM1"), "op": ("Budi Santoso", "Operator · DM1")}
FIELD_TOP = {"admin": "Shift 1 · 07:00–15:00", "op": "Shift 1 · 07:00–15:00"}


def side(on: str, who: str) -> str:
    owner = who == "owner"
    hide = OWNER_HIDE if owner else (OP_HIDE if who == "op" else FIELD_HIDE)
    groups = []
    for title, items in NAV:
        rows = []
        for icon, label, key in items:
            if key in hide:
                continue
            extra = ""
            if key == "exc":
                extra = f'<span class="nb">{3 if owner else 2}</span>'
            if key == "live":
                extra = '<span class="nt">9/12 CAM</span>' if owner else '<span class="nt">3/4 CAM</span>'
            if key == "sessions":
                extra = '<span class="nt">3 AKTIF</span>' if owner else '<span class="nt">1 AKTIF</span>'
            rows.append(f'<div class="ni{" on" if key == on else ""}">{I(icon, key == on)}{label}{extra}</div>')
        if rows:
            groups.append(f'<div class="ng"><div class="t">{title}</div>{"".join(rows)}</div>')
    if owner:
        sb = (f'<div class="sitebox">{I("hub", True, 20, "#a78bfa")}<div class="grow"><b>Semua Site · HQ</b>'
              f'<small>3 site · 12 slot kamera</small></div>{I("unfold_more", False, 18, "#5f6f86")}</div>')
    else:
        sb = (f'<div class="sitebox">{I("warehouse", True, 20, "#60a5fa")}<div class="grow"><b>Daan Mogot 1</b>'
              f'<small>Dock 01 · 4 kamera</small></div>{I("lock", False, 16, "#5f6f86")}</div>')
    name, role = PEOPLE[who]
    foot = f'<div class="sfoot">{avatar(name, 34)}<div><b>{name}</b><small>{role}</small></div></div>'
    return (f'<aside class="side"><div class="brand"><div class="logo">{I("inventory_2", True, 21)}</div>'
            f'<div><b>Loading Monitor</b><small>Minyakita · Merah Putih</small></div></div>{sb}{"".join(groups)}{foot}</aside>')


def top(who: str, search: str = "Cari plat, no. surat jalan, ID sesi…") -> str:
    owner = who == "owner"
    if owner:
        sel = (f'<div class="sel">{I("hub", False, 20, "#7c3aed")}<div><b>Semua Site</b><small>DM1 · DM2 · SMG</small></div>'
               f'{I("expand_more", False, 18, "#8391a5")}</div>')
        cams = '<span class="chip ok"><span class="dot"></span>9/9 kamera aktif · 3 slot belum diset</span>'
        sync = f'<span class="chip">{I("sync", False, 16)}Sync site · 2 dtk lalu</span>'
    else:
        sel = (f'<div class="sel">{I("warehouse", False, 20, "#2563eb")}<div><b>Daan Mogot 1</b><small>Dock 01</small></div>'
               f'{I("expand_more", False, 18, "#8391a5")}</div>')
        cams = '<span class="chip ok"><span class="dot"></span>3/3 kamera aktif · 27 fps</span>'
        sync = f'<span class="chip">{I("badge", False, 16)}Shift 1 · 07:00–15:00</span>'
    return (f'<header class="top">{sel}<div class="search">{I("search", False, 19)}{search}<span class="kbd">Ctrl K</span></div>'
            f'<div class="right">{cams}{sync}<span class="chip">{I("schedule", False, 16)}Jumat, 11 Des 2026 · 14:32</span>'
            f'<span class="iconbtn">{I("notifications")}<span class="nd">{3 if owner else 2}</span></span>'
            f'{avatar(PEOPLE[who][0], 34)}</div></header>')


def doc(body: str, extra_css: str = "", cls: str = "") -> str:
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}{extra_css}</style></head>'
            f'<body class="{cls}">{body}</body></html>')


def app(on: str, who: str, content: str, search: str | None = None, extra_css: str = "", wm: str = WM) -> str:
    return doc(f'<div class="app">{side(on, who)}<div class="main">{top(who, search or "Cari plat, no. surat jalan, ID sesi…")}'
               f'<div class="content">{content}</div></div></div><div class="wm">{wm}</div>', extra_css)


def ph(title: str, sub: str, acts: str = "", crumb: str = "") -> str:
    return (f'<div class="ph"><div>{f"<div class={chr(34)}crumb{chr(34)}>{crumb}</div>" if crumb else ""}<h1>{title}</h1><p>{sub}</p></div>'
            f'<div class="acts">{acts}</div></div>')


def btn(text: str, icon: str | None = None, kind: str = "", sm: bool = False) -> str:
    return f'<span class="btn{" " + kind if kind else ""}{" sm" if sm else ""}">{I(icon) if icon else ""}{text}</span>'


# ------------------------------------------------------------------ more parts for the pages
CSS += r"""
.thumbc{object-fit:cover;border-radius:6px;display:block;background:#0b1220;flex:none}
.ministat{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}
.ministat>div{background:var(--surface-2);border:1px solid var(--hair);border-radius:9px;padding:7px 10px}
.ministat small{display:block;color:var(--text-3);font-size:11.5px;font-weight:500;white-space:nowrap}
.ministat b{font-size:16px;font-weight:600;white-space:nowrap}
.pg{display:grid;grid-template-columns:repeat(4,1fr);gap:7px}
.pc{border:1px solid var(--border);border-radius:9px;padding:6px 9px 7px 12px;position:relative;background:var(--surface)}
.pc .pn{font-size:11.5px;font-weight:700;color:var(--text-2);display:flex;align-items:center;gap:5px}
.pc .pn .i{font-size:15px;margin-left:auto}
.pc .pv{font-size:14.5px;font-weight:600;margin-top:1px;white-space:nowrap}
.pc .pv small{font-size:11.5px;color:var(--text-3);font-weight:500}
.pc .pb{position:absolute;left:0;top:7px;bottom:7px;width:3px;border-radius:0 3px 3px 0}
.pc.bad{border-color:#fecaca;background:#fff8f7}
.pc.run{border-color:#93c5fd;background:#f5f9ff;box-shadow:0 0 0 3px rgba(37,99,235,.08)}
.pc.wait{background:var(--surface-2)}
.pc.wait .pv{color:var(--text-3)}
.tline{display:flex;flex-direction:column}
.tli{display:grid;grid-template-columns:58px 18px 1fr;column-gap:8px;padding:5px 0;font-size:13px;align-items:start;position:relative}
.tli .tt{color:var(--text-3);font-variant-numeric:tabular-nums;font-size:12.5px;padding-top:1px}
.tli .td{width:9px;height:9px;border-radius:50%;margin:5px auto 0;box-shadow:0 0 0 3px var(--surface)}
.tli:not(:last-child):after{content:"";position:absolute;left:66px;top:19px;bottom:-6px;width:1px;background:var(--border)}
.tli .tx b{font-weight:600}
.tli .tx small{display:block;color:var(--text-3);font-size:12px;margin-top:1px}
.ph4{background:repeating-linear-gradient(135deg,#0f172a,#0f172a 14px,#111c33 14px,#111c33 28px);display:flex;flex-direction:column;align-items:center;justify-content:center;color:#94a3b8;gap:6px;border-radius:8px;border:1.5px dashed #334155;text-align:center}
.ph4 b{color:#e2e8f0;font-size:15px}
.ph4 small{font-size:12.5px;max-width:330px}
.bar2{height:8px;border-radius:4px;background:#e9edf2;overflow:hidden;display:flex;gap:2px}
.bar2 i{display:block;height:100%}
.tbl .thumbc{width:72px;height:40px}
.sev-dot{width:8px;height:8px;border-radius:50%;display:inline-block}
.exrow{display:flex;gap:12px;align-items:center;padding:9px 0;border-bottom:1px solid var(--hair)}
.exrow:last-child{border-bottom:none}
.exrow .t1{font-weight:600;font-size:13.5px}
.exrow .t2{color:var(--text-3);font-size:12.5px;margin-top:2px;display:flex;gap:6px;align-items:center}
.paperwrap{background:#2b2f36;border-radius:10px;padding:26px 22px;position:relative;overflow:hidden}
.paper{background:#fbfaf6;box-shadow:0 10px 30px rgba(0,0,0,.45);transform:rotate(-1deg);padding:20px 22px 18px;font-family:'Liberation Serif',serif;color:#22262b;position:relative;font-size:12px;line-height:1.35}
.paper h4{font-family:'Liberation Sans',sans-serif;font-size:17px;letter-spacing:.12em;text-align:center;margin:4px 0 10px}
.paper table{width:100%;border-collapse:collapse;margin-top:8px}
.paper td,.paper th{border:1px solid #6b6f76;padding:3px 5px;font-size:11.5px}
.paper th{background:#eceae3;font-weight:700}
.ocr{position:absolute;border:2px solid #2563eb;background:rgba(37,99,235,.10);border-radius:3px}
.ocr i{position:absolute;top:-16px;left:-2px;background:#2563eb;color:#fff;font:600 10px/14px Inter;padding:0 5px;border-radius:3px;font-style:normal;white-space:nowrap}
.ocrf{display:grid;grid-template-columns:120px 1fr auto;column-gap:10px;align-items:center;padding:8px 0;border-bottom:1px solid var(--hair);font-size:13.5px}
.ocrf:last-child{border-bottom:none}
.ocrf>span:first-child{color:var(--text-3);font-size:12.5px}
.conf{font-size:11.5px;font-weight:600;color:#067647;background:#ecfdf3;border-radius:5px;padding:1px 6px;white-space:nowrap}
.conf.lo{color:#b54708;background:#fffaeb}
.banner{display:flex;gap:12px;align-items:center;border-radius:10px;padding:10px 14px;font-size:13.5px}
.banner.red{background:#fef2f2;border:1px solid #fecaca;color:#7a271a}
.banner.blue{background:#eff5ff;border:1px solid #c7dbff;color:#1e3a8a}
.banner.green{background:#ecfdf3;border:1px solid #c6f0d6;color:#05603a}
.banner.amber{background:#fffaeb;border:1px solid #fde7b0;color:#7a2e0e}
.rule{display:inline-flex;align-items:center;gap:6px;height:26px;padding:0 9px;border-radius:7px;background:var(--surface-2);border:1px solid var(--border);font-size:12px;color:var(--text-2);white-space:nowrap}
.rule .i{font-size:15px;color:var(--text-3)}
"""

TODAY = "Jumat, 11 Des 2026"
SITE_COL = {"DM1": "#2563eb", "DM2": "#7c3aed", "SMG": "#0891b2"}

# the truck at Daan Mogot 1 now: B 9418 UQT, SJ/DM1/2612/0153 = Minyakita 480 box (8 palet) + Merah Putih 240 box (4 palet)
P_NOW = [(1, "MK", 60, "13:46:05", "0,98"), (2, "MK", 60, "13:52:18", "0,97"), (3, "MK", 57, "13:58:41", "0,94"),
         (4, "MK", 60, "14:04:22", "0,98"), (5, "MK", 60, "14:10:09", "0,97"), (6, "MK", 60, "14:15:47", "0,98"),
         (7, "MK", 60, "14:22:30", "0,97"), (8, "MK", 60, "14:28:12", "0,98"), (9, "MP", 60, "14:32:07", "0,97")]

EXC = [
    dict(id="EX-1211-014", t="13:58", site="DM1", plate="B 9418 UQT", typ="Palet kurang box", det="P3 Minyakita 57/60 (−3)",
         sev="High", st="Open", pic="Rina Kusuma", age="34 mnt", img="ex_cam3"),
    dict(id="EX-1211-013", t="14:11", site="SMG", plate="H 1834 OP", typ="Confidence rendah", det="P3 klasifikasi 0,71 < 0,85",
         sev="Medium", st="Open", pic="Yusuf Hidayat", age="21 mnt", img="smg_cam3"),
    dict(id="EX-1211-009", t="11:38", site="DM1", plate="B 9045 SYK", typ="Produk tidak sesuai SJ", det="SJ MK 8 + MP 4 · AI MP 8 + MK 4",
         sev="High", st="In Review", pic="Rina Kusuma", age="2 j 54 mnt", img="dm1_cam2_b"),
    dict(id="EX-1211-006", t="13:04", site="DM2", plate="B 9310 PKD", typ="Palet kurang box", det="P5 Merah Putih 58/60 (−2)",
         sev="High", st="Resolved", pic="Dewi Lestari", age="selesai 13:40", img="dm2_cam3"),
    dict(id="EX-1211-003", t="09:52", site="DM1", plate="B 9123 KX", typ="Qty tidak sesuai SJ", det="SJ 11 palet/660 · AI 12/720",
         sev="Medium", st="Resolved", pic="Rina Kusuma", age="selesai 10:31", img="dm1_cam1_c"),
]


def thumb(name: str, w: int, h: int, pos: str = "center") -> str:
    return f'<img class="thumbc" src="../img/{name}.jpg" style="width:{w}px;height:{h}px;object-position:{pos}">'


def seg(items: list[str], on: int = 0) -> str:
    return '<div class="seg">' + "".join(f'<span class="{"on" if i == on else ""}">{t}</span>' for i, t in enumerate(items)) + "</div>"


def flt(label: str, value: str, icon: str = "expand_more") -> str:
    return f'<span class="flt">{label}<b>{value}</b>{I(icon)}</span>'


def inp(text: str, icon: str | None = None, ph_: bool = False, w: int | None = None, right: str = "") -> str:
    return (f'<div class="inp{" ph" if ph_ else ""}" style="{f"width:{w}px" if w else ""}">{I(icon, False, 18, "#8391a5") if icon else ""}'
            f'<span class="grow ell">{text}</span>{right}</div>')


def sitecode(code: str) -> str:
    return f'<span class="site"><i style="background:{SITE_COL[code]}"></i>{code}</span>'


def tl(items) -> str:
    """A vertical activity timeline: (time, colour, title, sub)."""
    rows = []
    for t, col, title, sub in items:
        rows.append(f'<div class="tli"><span class="tt">{t}</span><span class="td" style="background:{col}"></span>'
                    f'<span class="tx"><b>{title}</b>{f"<small>{sub}</small>" if sub else ""}</span></div>')
    return f'<div class="tline">{"".join(rows)}</div>'


def pchip(n: int, brand: str | None, box: int | None, state: str) -> str:
    """One pallet place on the truck: done (ok/bad), counting now, or waiting."""
    col = {"MK": "#16a34a", "MP": "#dc2626", None: "#cbd5e1"}[brand]
    if state == "wait":
        return (f'<div class="pc wait"><span class="pb" style="background:{col}"></span><div class="pn">P{n}{I("schedule", False, 15, "#94a3b8")}</div>'
                f'<div class="pv">— <small>{"Merah Putih" if brand == "MP" else "menunggu"}</small></div></div>')
    icon = {"ok": I("check_circle", True, 15, "#079455"), "bad": I("error", True, 15, "#dc2626"),
            "run": I("progress_activity", False, 15, "#2563eb")}[state]
    return (f'<div class="pc {state if state != "ok" else ""}"><span class="pb" style="background:{col}"></span><div class="pn">P{n} · {brand}{icon}</div>'
            f'<div class="pv tn">{box}<small>/60</small></div></div>')


def chart_hourly(w: int = 600, h: int = 232) -> str:
    """Trucks that started loading, per hour and site: stacked columns, 2 px gaps, totals on top, one hover tooltip."""
    hours = ["07", "08", "09", "10", "11", "12", "13", "14"]
    data = {"DM1": [1, 1, 2, 1, 2, 2, 1, 0], "DM2": [2, 1, 2, 2, 2, 2, 1, 0], "SMG": [0, 1, 1, 1, 1, 1, 2, 0]}
    pl, pb, pt = 30, 26, 18
    pw, ph_ = w - pl - 6, h - pb - pt
    ymax = 6
    out = []
    for v in range(0, ymax + 1, 2):
        y = pt + ph_ - ph_ * v / ymax
        out.append(f'<line class="gl" x1="{pl}" x2="{w - 4}" y1="{y:.1f}" y2="{y:.1f}"/>'
                   f'<text class="ax" x="{pl - 9}" y="{y + 4:.1f}" text-anchor="end">{v}</text>')
    step = pw / len(hours)
    bw = step * 0.5
    for i, hr in enumerate(hours):
        cx = pl + step * (i + 0.5)
        y0 = pt + ph_
        segs = [(k, data[k][i]) for k in ("DM1", "DM2", "SMG") if data[k][i]]
        tot = sum(v for _, v in segs)
        for j, (k, v) in enumerate(segs):
            hh = ph_ * v / ymax - (2 if j else 0)
            y = y0 - hh
            if j == len(segs) - 1:
                out.append(f'<rect x="{cx - bw / 2:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{hh:.1f}" rx="4" fill="{SITE_COL[k]}"/>')
                out.append(f'<rect x="{cx - bw / 2:.1f}" y="{y + 4:.1f}" width="{bw:.1f}" height="{max(0, hh - 4):.1f}" fill="{SITE_COL[k]}"/>')
            else:
                out.append(f'<rect x="{cx - bw / 2:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{hh:.1f}" fill="{SITE_COL[k]}"/>')
            y0 = y - 2
        lab = str(tot) if hr != "14" else "0 · berjalan"
        out.append(f'<text x="{cx:.1f}" y="{y0 - 5:.1f}" text-anchor="middle" font-size="12" font-weight="600" fill="#334155">{lab if tot else ""}</text>')
        out.append(f'<text class="ax" x="{cx:.1f}" y="{pt + ph_ + 17:.1f}" text-anchor="middle">{hr}:00</text>')
    out.append(f'<line class="bl" x1="{pl}" x2="{w - 4}" y1="{pt + ph_}" y2="{pt + ph_}"/>')
    # the hover state on 12:00
    cx = pl + step * 5.5
    out.append(f'<rect x="{cx - step / 2 + 3:.1f}" y="{pt}" width="{step - 6:.1f}" height="{ph_}" fill="#0f172a" fill-opacity=".04" rx="6"/>')
    tx, ty = cx + bw / 2 + 10, pt + 6
    out.append(f'<g transform="translate({tx:.0f},{ty:.0f})"><rect width="150" height="88" rx="8" fill="#0f172a" fill-opacity=".94"/>'
               f'<text x="12" y="20" font-size="12" font-weight="600" fill="#fff">12:00–13:00 · 5 truk</text>'
               + "".join(f'<rect x="12" y="{31 + 17 * j}" width="9" height="9" rx="2" fill="{SITE_COL[k]}"/>'
                         f'<text x="27" y="{39 + 17 * j}" font-size="12" fill="#cbd5e1">{k}</text>'
                         f'<text x="138" y="{39 + 17 * j}" font-size="12" font-weight="600" fill="#fff" text-anchor="end">{v}</text>'
                         for j, (k, v) in enumerate((("DM1", 2), ("DM2", 2), ("SMG", 1))))
               + '</g>')
    return f'<div class="chart"><svg width="{w}" height="{h}">{"".join(out)}</svg></div>'


def legend_sites() -> str:
    return '<div class="lg">' + "".join(f'<span><i class="sw" style="background:{c}"></i>{k} · {SITES[k][0]}</span>' for k, c in SITE_COL.items()) + "</div>"


# ------------------------------------------------------------------ 01 owner: all three sites
def p01_overview() -> str:
    kpis = "".join([
        kpi("local_shipping", "blue", "Truk hari ini", '29 <small>truk</small>', "26 selesai · 3 sedang loading"),
        kpi("pallet", "violet", "Palet dimuat", '208 <small>palet</small>', "3 site · termasuk 3 sesi berjalan"),
        kpi("inventory_2", "cyan", "Box terhitung (AI)", '12.475 <small>box</small>', '<span class="down">−5</span> vs 12.480 box di surat jalan'),
        kpi("task_alt", "green", "Match rate", '88,5<small>%</small>', "23 dari 26 sesi Sesuai · 7 hari 91,1%"),
        kpi("report", "red", "Exception open", "3", "2 High · 1 Medium · tertua 2 j 54 mnt"),
    ])
    cards = []
    S = {
        "DM1": dict(img="dm1_cam3", plate="B 9418 UQT", prog=9, tot=12, mix=[("MK", 8), ("MP", 1)], res="In Progress",
                    stats=[("Truk", "10", "9 selesai"), ("Sesuai", "7/9", ""), ("Exception", "2", "open"), ("Storage", "64 GB", "/ 1 TB")], fps="27 fps", note=""),
        "DM2": dict(img="dm2_cam3", plate="B 9682 UEU", prog=7, tot=10, mix=[("MP", 6), ("MK", 1)], res="In Progress",
                    stats=[("Truk", "12", "11 selesai"), ("Sesuai", "10/11", ""), ("Exception", "0", "open"), ("Storage", "58 GB", "/ 1 TB")], fps="28 fps", note=""),
        "SMG": dict(img="smg_cam3", plate="H 1834 OP", prog=4, tot=8, mix=[("MK", 4)], res="Perlu Verifikasi",
                    stats=[("Truk", "7", "6 selesai"), ("Sesuai", "6/6", ""), ("Exception", "1", "open"), ("Storage", "31 GB", "/ 1 TB")], fps="18 fps", note="warn"),
    }
    for code, d in S.items():
        name, col = SITES[code]
        hq = bd("HQ · lokasi owner", "violet", "hub") if code == "DM2" else ""
        fpschip = (f'<span class="chip warn" style="height:26px">{I("warning", True, 15)}CAM-03 {d["fps"]}</span>' if d["note"]
                   else f'<span class="chip ok" style="height:26px"><span class="dot"></span>Online · {d["fps"]}</span>')
        bar = "".join(f'<i style="width:{100 * v / d["tot"]:.1f}%;background:{"#16a34a" if p == "MK" else "#dc2626"}"></i>' for p, v in d["mix"])
        stats = "".join(f'<div><small>{a}</small><b class="tn">{b}</b> <small style="display:inline">{c}</small></div>' for a, b, c in d["stats"])
        body = (f'<div class="tile" style="height:206px"><img src="../img/{d["img"]}.jpg" style="object-fit:cover">'
                f'<div class="tl"><span class="rec"></span>CAM-03 · Samping kiri<span class="tsep"></span>{d["fps"]}</div></div>'
                f'<div class="row" style="gap:10px"><span class="mut" style="font-size:12.5px">Sesi aktif</span>{plate(d["plate"])}{res(d["res"])}'
                f'<span class="grow"></span><b class="tn">{d["prog"]}/{d["tot"]}</b><span class="mut" style="font-size:12.5px">palet</span></div>'
                f'<div class="bar2">{bar}</div><div class="ministat">{stats}</div>')
        cards.append(f'<div class="card sc"><div class="ch"><span class="sw" style="background:{col};width:12px;height:12px"></span>'
                     f'<h3 style="font-size:16px">{name}</h3><span class="sub">{code}</span>{hq}<div class="r">{fpschip}</div></div>'
                     f'<div class="cb" style="display:flex;flex-direction:column;gap:11px">{body}</div></div>')
    open_ex = "".join(
        f'<div class="exrow">{thumb(e["img"], 84, 48)}<div class="grow" style="min-width:0"><div class="t1">{e["typ"]}</div>'
        f'<div class="t2">{sitecode(e["site"])}<span class="tn">· {e["plate"]} · {e["t"]}</span></div><div class="t2 ell" style="display:block">{e["det"]}</div></div>'
        f'<div class="col" style="align-items:flex-end;gap:4px">{sev(e["sev"])}<span class="mut tn" style="font-size:12px">{e["age"]}</span></div></div>'
        for e in EXC if e["st"] != "Resolved")
    prod_rows = [("DM1", 2937, 1920), ("DM2", 3000, 2158), ("SMG", 1980, 480)]
    ptab = "".join(f'<tr><td>{sitecode(s)}</td><td class="r tn">{num(a)}</td><td class="r tn">{num(b)}</td><td class="r tn"><b>{num(a + b)}</b></td></tr>' for s, a, b in prod_rows)
    ptab += f'<tr><td><b>Total</b></td><td class="r tn"><b>{num(7917)}</b></td><td class="r tn"><b>{num(4558)}</b></td><td class="r tn"><b>{num(12475)}</b></td></tr>'
    mix = (f'{hbar("Minyakita", 7917, 12475, "#16a34a", "63%", 96)}{hbar("Merah Putih", 4558, 12475, "#dc2626", "37%", 96)}'
           f'<table class="tbl cp" style="margin-top:8px"><tr><th>Site</th><th class="r">Minyakita</th><th class="r">Merah Putih</th><th class="r">Total box</th></tr>{ptab}</table>')
    bottom = (f'<div style="display:grid;grid-template-columns:1.22fr 1fr .9fr;gap:16px;flex:1;min-height:0">'
              + card("Truk mulai loading per jam", f'{legend_sites()}<div style="margin-top:8px">{chart_hourly(560, 222)}</div>', icon="bar_chart", sub="hari ini")
              + card("Exception perlu tindakan", open_ex, icon="report", right='<span class="lnk">Lihat semua' + I("chevron_right", False, 18) + "</span>")
              + card("Produk hari ini", mix, icon="inventory_2", sub="box terhitung AI")
              + "</div>")
    content = (ph("Overview Multi-Site", f"Ringkasan loading hari ini dari 3 site · tersinkron ke HQ Daan Mogot 2 · {TODAY}",
                  seg(["Hari ini", "7 hari", "30 hari"]) + btn("Export", "download") + btn("Kirim ringkasan ke Telegram", "send", "pri"))
               + f'<div style="display:grid;grid-template-columns:repeat(5,1fr);gap:16px;flex:none">{kpis}</div>'
               + f'<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:16px;flex:none">{"".join(cards)}</div>'
               + bottom)
    return app("overview", "owner", content)


# ------------------------------------------------------------------ 02 dock: live monitoring
def p02_live() -> str:
    tw, th = 559, 314
    t1 = tile("dm1_cam1", tw, '<span class="rec"></span>CAM-01 · Depan · ANPR', "27 fps", f'{I("badge", True)}ANPR B 9418 UQT · 98% · 13:41:08',
              ov_front("dm1_cam1", tw, "B 9418 UQT"), th)
    t2 = tile("dm1_cam2", tw, '<span class="rec"></span>CAM-02 · Belakang · Counting', "27 fps", f'{I("pallet", True)}Cross-check susunan · 8/12 palet di dalam box',
              ov_rear("dm1_cam2", tw, 8, (), "MP", 9), th)
    t3 = tile("dm1_cam3", tw, '<span class="rec"></span>CAM-03 · Samping kiri · Counting + klasifikasi', "28 fps",
              f'{I("check_circle", True, color="#4ade80")}P9 terhitung · Merah Putih · 60/60 · 14:32:07', ov_side("dm1_cam3", tw, 9, "MP"), th)
    t4 = (f'<div class="ph4" style="width:{tw}px;height:{th}px;flex:none">{I("videocam_off", False, 40, "#64748b")}<b>CAM-04 · slot kamera ke-4</b>'
          f'<span>Belum dikonfigurasi</span><small>Posisi kamera ke-4 ditentukan saat site survey. Hubungi admin site untuk aktivasi.</small></div>')
    grid = f'<div style="display:grid;grid-template-columns:{tw}px {tw}px;gap:12px">{t1}{t2}{t3}{t4}</div>'
    ev = [("14:32:07", "#16a34a", "P9 lewat garis hitung · Merah Putih 60/60", "CAM-03", "conf 0,97"),
          ("14:28:12", "#16a34a", "P8 lewat garis hitung · Minyakita 60/60", "CAM-03", "conf 0,98"),
          ("13:58:41", "#dc2626", "P3 kurang 3 box (57/60) · EX-1211-014 · klip 10 dtk 3 kamera tersimpan", "CAM-03", "alert"),
          ("13:41:08", "#2563eb", "Sesi dibuka · ANPR B 9418 UQT cocok dengan SJ/DM1/2612/0153", "CAM-01", "98%")]
    rows = "".join(f'<tr><td class="tn mut" style="width:86px">{t}</td><td><span class="row ell" style="gap:8px"><span class="dot" style="color:{c}"></span>{x}</span></td>'
                   f'<td style="width:100px">{cam(cm)}</td><td class="r mut tn" style="width:90px;white-space:nowrap">{z}</td></tr>' for t, c, x, cm, z in ev)
    feed = card("Event feed", f'<table class="tbl cp">{rows}</table>', icon="bolt", sub="realtime · Dock 01",
                right=f'<span class="chip live" style="height:24px"><span class="dot"></span>LIVE</span>', cb_style="padding:4px 10px 6px", style="flex:1;min-height:0")
    crop = plate_crop("dm1_cam1", "plate_dm1_now")
    pch = []
    for n in range(1, 13):
        if n <= 9:
            b = P_NOW[n - 1]
            pch.append(pchip(n, b[1], b[2], "bad" if b[2] < 60 else ("run" if n == 9 else "ok")))
        else:
            pch.append(pchip(n, "MP", None, "wait"))
    sess = (f'<div class="row" style="gap:14px;align-items:stretch"><img src="{crop}" style="width:178px;height:92px;object-fit:cover;border-radius:8px;background:#000">'
            f'<div class="col" style="gap:5px;justify-content:center"><span class="plate" style="font-size:19px;height:34px;padding:0 12px">B 9418 UQT</span>'
            f'<span class="mut" style="font-size:12.5px">ANPR 98% · CAM-01 · 13:41:08</span>{bd("Cocok dengan surat jalan", "green", "check_circle")}</div></div>'
            f'<div class="kv" style="grid-template-columns:118px 1fr;row-gap:7px;font-size:13px"><span>Surat jalan</span><span class="tn"><b>SJ/DM1/2612/0153</b></span>'
            f'<span>Isi SJ</span><span>Minyakita 480 box · Merah Putih 240 box</span><span>Mulai</span><span class="tn">13:41 · berjalan 51 mnt</span>'
            f'<span>Operator</span><span>Budi Santoso · Shift 1</span></div>'
            f'<div><div class="row"><span class="sect" style="margin:0">Progres muat</span><span class="grow"></span><b class="tn" style="font-size:18px">9</b><span class="mut">/ 12 palet</span></div>'
            f'<div class="bar2" style="margin:8px 0 10px;height:10px"><i style="width:66.7%;background:#16a34a"></i><i style="width:8.3%;background:#dc2626"></i></div>'
            f'{hbar("Minyakita", 477, 480, "#16a34a", "477/480", 92)}{hbar("Merah Putih", 60, 240, "#dc2626", "60/240", 92)}'
            f'<div class="row" style="font-size:12.5px;color:#b42318;gap:6px;margin-top:4px">{I("error", True, 16)}Selisih sementara −3 box (P3) · exception open</div></div>'
            f'<div><div class="sect">Palet di truk · urutan muat</div><div class="pg">{"".join(pch)}</div></div>'
            f'<div><div class="sect">Snapshot palet terakhir · P9</div><div class="row" style="gap:8px">'
            f'{thumb("dm1_cam3", 140, 79, "70% 40%")}{thumb("dm1_cam2", 140, 79, "55% 45%")}{thumb("dm1_cam1", 140, 79, "50% 40%")}</div></div>'
            f'<div class="row" style="margin-top:auto;gap:8px">{btn("Upload ulang SJ", "upload_file", sm=True)}{btn("Lapor masalah", "flag", sm=True)}'
            f'<span class="grow"></span>{btn("Selesaikan", "task_alt", "pri", sm=True)}</div>'
            f'<div class="note" style="font-size:12px">{I("info")}Sesi ditutup otomatis saat 12/12 palet terhitung dan SJ cocok; selisih masuk Exceptions.</div>')
    right = card("Sesi aktif", sess, icon="local_shipping", right='<span class="tn">LS-DM1-1211-010</span>',
                 cb_style="display:flex;flex-direction:column;gap:14px;flex:1;padding-top:14px", style="height:100%")
    content = (ph("Live Monitoring", "Daan Mogot 1 · Dock 01 · deteksi, counting, dan klasifikasi AI realtime di atas video",
                  seg([I("grid_view") + "2 × 2", I("view_quilt") + "1 + 3"]) + f'<span class="chip ok">{I("smart_toy", True, 16)}AI overlay aktif</span>'
                  + btn("Snapshot", "photo_camera") + btn("Fullscreen", "fullscreen"))
               + f'<div style="display:grid;grid-template-columns:{2 * tw + 12}px 1fr;gap:16px;flex:1;min-height:0">'
               f'<div class="col" style="gap:16px;min-height:0">{grid}{feed}</div>{right}</div>')
    return app("live", "op", content)


# ------------------------------------------------------------------ 03 dock admin: one loading session, its delivery note, the matching
def oh(text: str, label: str = "", below: bool = False) -> str:
    """A field the OCR read, boxed on the photo of the delivery note."""
    lab = f'<i class="{"b" if below else ""}">{label}</i>' if label else ""
    return f'<span class="oh">{text}{lab}</span>'


def sj_paper(compact: bool = False) -> str:
    rows = ('<tr><th style="width:24px">No</th><th>Nama barang</th><th style="width:48px">Qty</th><th style="width:50px">Satuan</th><th style="width:40px">Palet</th></tr>'
            '<tr><td>1</td><td>Minyak Goreng Minyakita 1 L (12 x 1 L)</td><td>480</td><td>Karton</td><td>8</td></tr>'
            '<tr><td>2</td><td>Minyak Goreng Merah Putih 1 L (12 x 1 L)</td><td>240</td><td>Karton</td><td>4</td></tr>'
            '<tr><td></td><td style="text-align:right"><b>Total</b></td><td><b>720</b></td><td>Karton</td><td><b>12</b></td></tr>')
    return (f'<div class="paperwrap"><div class="paper">'
            f'<div style="display:flex;justify-content:space-between;font-family:Liberation Sans;font-size:11px"><b style="font-size:13px">PT [NAMA PERUSAHAAN]</b><span>Gudang Daan Mogot 1</span></div>'
            f'<h4>SURAT JALAN</h4>'
            f'<div style="display:grid;grid-template-columns:1.1fr 1fr;gap:5px 14px;margin-top:16px">'
            f'<span>No. : {oh("SJ/DM1/2612/0153", "No. SJ · 0,99")}</span><span>Tanggal : {oh("11 Desember 2026", "Tanggal · 0,98")}</span>'
            f'<span>Kepada : [Nama Distributor]</span><span>No. Polisi : {oh("B 9418 UQT", "Plat · 0,97", True)}</span>'
            f'<span>Alamat : [Alamat tujuan]</span><span>Pengemudi : [Nama sopir]</span></div>'
            f'<div class="ohb" style="margin-top:22px"><i>Item, qty, palet · 0,96</i><table style="margin:0">{rows}</table></div>'
            f'<div style="display:grid;grid-template-columns:repeat(3,1fr);text-align:center;margin-top:12px;font-size:11px"><span>Dibuat oleh</span><span>Pengemudi</span><span>Penerima</span></div>'
            f'<div style="display:grid;grid-template-columns:repeat(3,1fr);text-align:center;margin-top:{18 if compact else 26}px;font-size:11px;color:#6b6f76"><span>( ............ )</span><span>( ............ )</span><span>( ............ )</span></div>'
            f'</div></div>')


CSS += r"""
.oh{outline:2px solid #2563eb;background:rgba(37,99,235,.12);border-radius:2px;position:relative;padding:0 2px}
.oh i,.ohb i{position:absolute;left:-2px;bottom:100%;margin-bottom:3px;background:#2563eb;color:#fff;font:600 9.5px/14px Inter;padding:0 5px;border-radius:3px;font-style:normal;white-space:nowrap}
.oh i.b{bottom:auto;top:100%;margin:3px 0 0}
.ohb{outline:2px solid #2563eb;outline-offset:2px;background:rgba(37,99,235,.06);position:relative}
.ohb i{left:-4px;margin-bottom:5px}
.mv{display:flex;flex-direction:column;line-height:1.25}
.mv small{color:var(--text-3);font-size:12px}
"""


def mv(big: str, small: str = "") -> str:
    return f'<span class="mv"><span class="tn"><b>{big}</b></span>{f"<small>{small}</small>" if small else ""}</span>'


def p03_session() -> str:
    sj = card("Surat jalan", sj_paper() + f'<div class="row" style="margin-top:12px;font-size:12.5px;gap:8px">{I("image", False, 18, "#8391a5")}'
              f'<span class="grow ell">SJ_0153.jpg · foto HP · 13:42 · Budi Santoso</span>{btn("Buka", "open_in_new", sm=True)}</div>',
              icon="description", right=bd("OCR selesai", "green", "check_circle"))
    audit = card("Audit trail", tl([
        ("13:41:08", "#2563eb", "Sesi dibuka otomatis", "ANPR B 9418 UQT · 98% · CAM-01"),
        ("13:42:30", "#64748b", "Surat jalan diupload", "foto HP · Budi Santoso"),
        ("13:43:05", "#079455", "OCR diverifikasi operator", "6 field · conf rata-rata 0,97 · 0 koreksi"),
        ("13:58:41", "#dc2626", "P3 kurang 3 box → EX-1211-014", "klip 10 dtk CAM-01..03 + 3 snapshot"),
        ("14:02:10", "#d97706", "Rina Kusuma membuka exception", "status Open · PIC Rina"),
        ("14:32:07", "#079455", "P9 terhitung · Merah Putih 60/60", "CAM-03 · conf 0,97"),
    ]), icon="history", style="flex:1;min-height:0")
    ocr_rows = [("No. surat jalan", "SJ/DM1/2612/0153", "0,99"), ("Tanggal", "11-12-2026", "0,98"), ("No. plat", "B 9418 UQT", "0,97"),
                ("Produk 1", "Minyakita · 480 box · 8 palet", "0,96"), ("Produk 2", "Merah Putih · 240 box · 4 palet", "0,95"),
                ("Total", "720 box · 12 palet", "0,98")]
    ocr = "".join(f'<div class="ocrf"><span>{a}</span><b class="tn" style="font-weight:600">{b}</b><span class="conf">{c}</span></div>' for a, b, c in ocr_rows)
    ocr += f'<div class="note" style="margin-top:8px">{I("verified_user")}Diverifikasi operator 13:43 · data SJ terkunci untuk matching.</div>'
    ocrc = card("Hasil OCR surat jalan", ocr, icon="document_scanner", right='<span class="mut">PaddleOCR · lokal</span>', cb_style="padding-top:6px")
    dash = '<span class="mut">—</span>'
    mrows = [("No. plat", mv("B 9418 UQT"), mv("B 9418 UQT", "conf 98%"), dash, res("Sesuai"), False),
             ("Minyakita", mv("480 box", "8 palet"), dash, mv("477 box", "8 palet · P3 57/60"), bd("Selisih −3", "red", "error"), True),
             ("Merah Putih", mv("240 box", "4 palet"), dash, mv("60 box", "1 palet · berjalan"), res("In Progress"), False),
             ("Total", mv("720 box", "12 palet"), dash, mv("537 box", "9 palet"), res("In Progress"), False)]
    cells = ['<div class="h">Parameter</div><div class="h">Surat jalan</div><div class="h">ANPR</div><div class="h">Counting AI</div><div class="h">Status</div>']
    for i, (a, b, c, d, e, x) in enumerate(mrows):
        cl = (" last" if i == len(mrows) - 1 else "") + (" x" if x else "")
        cells.append(f'<div class="k{cl}">{a}</div><div class="{cl}">{b}</div><div class="{cl}">{c}</div><div class="{cl}">{d}</div><div class="{cl}">{e}</div>')
    match = (f'<div class="match" style="grid-template-columns:104px 1fr 1fr 1.25fr 124px">{"".join(cells)}</div>'
             f'<div class="banner red" style="margin-top:10px;padding:8px 12px">{I("error", True, 20)}<div><b>Sementara: Selisih −3 box</b> · P3 Minyakita 57/60 · final saat sesi ditutup</div></div>')
    matchc = card("Matching engine", match, icon="compare_arrows", sub="SJ vs ANPR vs counting", cb_style="padding-top:10px",
                  right=f'<span class="rule">{I("rule")}60 box/palet · fuzzy plat ≤ 1 · toleransi 0</span>')
    prow = []
    for n, b, x, t, c in P_NOW:
        bad = x < 60
        st_ = bd("Kurang 3", "red", "error") if bad else (bd("Counting", "blue", "progress_activity") if n == 9 else bd("OK", "green", "check_circle"))
        prow.append(f'<tr class="{"bad" if bad else ""}"><td><b>P{n}</b></td><td class="tn">{t}</td><td>{prod(b)}</td><td class="r tn"><b>{x}</b></td>'
                    f'<td class="r tn">{x - 60 if bad else "0"}</td><td class="r tn">{c}</td><td>{cam("CAM-03")}</td>'
                    f'<td>{thumb("ex_cam3" if bad else "dm1_cam3", 52, 28, "62% 40%")}</td><td>{st_}</td></tr>')
    prow.append('<tr><td><b>P10–P12</b></td><td class="mut">—</td><td>' + prod("MP") + '</td><td class="r mut">—</td><td class="r mut">—</td><td class="r mut">—</td><td></td><td></td><td>' + bd("Menunggu", "slate", "schedule") + '</td></tr>')
    ptab = (f'<table class="tbl cp ptab"><tr><th>Palet</th><th>Waktu</th><th>Produk</th><th class="r">Box</th><th class="r">Selisih</th><th class="r">Conf.</th>'
            f'<th>Kamera</th><th>Snapshot</th><th>Status</th></tr>{"".join(prow)}</table>')
    pcard = card("Rincian palet", ptab, icon="pallet", sub="hasil counting & klasifikasi per palet", cb_style="padding:6px 10px 4px",
                 right=btn("Export", "download", sm=True), style="flex:1;min-height:0")
    title = f'{plate("B 9418 UQT")}<span>Loading Session</span>{res("In Progress")}'
    content = (ph(title, "LS-DM1-1211-010 · Daan Mogot 1 · Dock 01 · mulai 13:41 · operator Budi Santoso",
                  btn("Lihat live", "videocam") + btn("Export PDF", "picture_as_pdf") + btn("Verifikasi & tutup sesi", "task_alt", "pri"),
                  crumb=f'Loading Sessions {I("chevron_right", False, 16)} LS-DM1-1211-010')
               + f'<div style="display:grid;grid-template-columns:450px 1fr;gap:16px;flex:1;min-height:0">'
               f'<div class="col" style="gap:16px;min-height:0">{sj}{audit}</div>'
               f'<div class="col" style="gap:16px;min-height:0"><div style="display:grid;grid-template-columns:430px 1fr;gap:16px">{ocrc}{matchc}</div>{pcard}</div></div>')
    return app("sessions", "admin", content, extra_css=".match>div{min-height:38px;padding:6px 12px}.match>div.h{min-height:32px}.ptab td{padding-top:4px;padding-bottom:4px}.ptab th{padding-top:6px;padding-bottom:6px}.ocrf{padding:6px 0}")


CSS += r"""
.player{display:flex;align-items:center;gap:12px;padding:10px 2px 0}
.pbtn{width:36px;height:36px;border-radius:50%;background:var(--brand);color:#fff;display:grid;place-items:center;flex:none}
.track{position:relative;height:30px;flex:1}
.track .rail{position:absolute;left:0;right:0;top:13px;height:5px;border-radius:3px;background:#e2e8f0}
.track .fill{position:absolute;left:0;top:13px;height:5px;border-radius:3px;background:var(--brand)}
.track .knob{position:absolute;top:8px;width:15px;height:15px;border-radius:50%;background:#fff;border:3px solid var(--brand);margin-left:-7px}
.track .trig{position:absolute;top:2px;width:2px;height:26px;background:#dc2626;margin-left:-1px}
.track .trig b{position:absolute;top:-16px;left:-30px;width:60px;text-align:center;font-size:10.5px;color:#b42318;font-weight:700}
.track .ticks{position:absolute;left:0;right:0;top:22px;display:flex;justify-content:space-between;font-size:10.5px;color:var(--text-3)}
.camsw{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}
.camsw .c{border-radius:9px;overflow:hidden;position:relative;border:2px solid transparent}
.camsw .c.on{border-color:var(--brand)}
.camsw .c span{position:absolute;left:6px;bottom:6px;background:rgba(10,14,19,.82);color:#e9eef4;font-size:11px;font-weight:600;padding:2px 7px;border-radius:5px}
.radio{display:flex;gap:10px;align-items:flex-start;padding:8px 10px;border:1px solid var(--border);border-radius:9px;font-size:13px}
.radio.on{border-color:#93c5fd;background:#f5f9ff}
.radio .i{font-size:19px;color:#94a3b8;margin-top:-1px}
.radio.on .i{color:var(--brand)}
.radio small{display:block;color:var(--text-3);font-size:12px;margin-top:1px}
.ta{border:1px solid var(--border-2);border-radius:9px;padding:9px 11px;font-size:13px;color:var(--text);min-height:58px;background:var(--surface)}
.strip{display:grid;grid-template-columns:repeat(12,1fr);gap:4px}
.strip span{height:30px;border-radius:5px;display:grid;place-items:center;font-size:11px;font-weight:700;color:#fff}
.strip.exp span{height:22px;font-size:10.5px;opacity:.55}
.xl{border:1px solid #c9d3cc;border-radius:8px;overflow:hidden;font-size:11.5px}
.xl table{border-collapse:collapse;width:100%}
.xl td,.xl th{border:1px solid #dfe6e1;padding:3px 6px;white-space:nowrap;text-align:left}
.xl th{background:#e8f3ec;color:#14532d;font-weight:600}
.xl .rn{background:#f3f6f4;color:#7b8a80;width:24px;text-align:center}
.xltabs{display:flex;gap:2px;background:#f3f6f4;padding:4px 6px 0;border-top:1px solid #c9d3cc}
.xltabs span{font-size:11px;padding:4px 9px;border-radius:5px 5px 0 0;color:#475569}
.xltabs span.on{background:#fff;color:#14532d;font-weight:600;box-shadow:0 -1px 0 #c9d3cc inset}
.file{display:flex;gap:10px;align-items:center;padding:8px 0;border-bottom:1px solid var(--hair);font-size:13px}
.file:last-child{border-bottom:none}
.fi{width:32px;height:32px;border-radius:8px;display:grid;place-items:center;color:#fff;font-size:10px;font-weight:700;flex:none}
"""


def exc_type_icon(t: str) -> str:
    return {"Palet kurang box": "pallet", "Confidence rendah": "help", "Produk tidak sesuai SJ": "swap_horiz",
            "Qty tidak sesuai SJ": "numbers", "Plat tidak cocok SJ": "badge"}[t]


# ------------------------------------------------------------------ 04 owner: every exception, every site
def p04_exceptions() -> str:
    kp = "".join([
        kpi("report", "red", "Perlu tindakan", "3", "2 Open · 1 In Review"),
        kpi("task_alt", "green", "Resolved hari ini", "2", "DM1 1 · DM2 1"),
        kpi("timer", "blue", "Rata-rata waktu resolusi", '38 <small>mnt</small>', "7 hari: 41 mnt"),
        kpi("inventory_2", "amber", "Selisih box hari ini", '−5 <small>box</small>', "P3 DM1 −3 (open) · P5 DM2 −2 (diterima)"),
    ])
    rows = []
    for e in EXC:
        rows.append(
            f'<tr class="{"on" if e["id"] == "EX-1211-014" else ""}"><td class="tn"><b>{e["id"]}</b></td><td class="tn">{e["t"]}</td><td>{sitecode(e["site"])}</td>'
            f'<td>{plate(e["plate"])}</td><td><span class="row" style="gap:7px">{I(exc_type_icon(e["typ"]), False, 18, "#64748b")}{e["typ"]}</span></td>'
            f'<td class="sec" style="max-width:250px"><div class="ell">{e["det"]}</div></td>'
            f'<td><span class="row" style="gap:8px">{thumb(e["img"], 64, 36)}<span class="mut" style="font-size:12px;line-height:1.3">klip 10 dtk<br>3 kam · 3 foto</span></span></td>'
            f'<td>{sev(e["sev"])}</td><td>{exst(e["st"])}</td><td><span class="row" style="gap:7px">{avatar(e["pic"], 24)}{e["pic"]}</span></td>'
            f'<td class="mut tn" style="white-space:nowrap">{e["age"]}</td><td>{I("chevron_right", False, 20, "#94a3b8")}</td></tr>')
    rows.append(f'<tr><td class="tn"><b>EX-1210-011</b></td><td class="tn mut">10 Des</td><td>{sitecode("SMG")}</td><td>{plate("H 1884 OP")}</td>'
                f'<td><span class="row" style="gap:7px">{I("badge", False, 18, "#64748b")}Plat tidak cocok SJ</span></td>'
                f'<td class="sec"><div class="ell">ANPR H 1884 OP vs SJ H 1834 OP · fuzzy 1 karakter</div></td>'
                f'<td><span class="row" style="gap:8px">{thumb("smg_cam1", 64, 36)}<span class="mut" style="font-size:12px;line-height:1.25">snapshot<br>ANPR + SJ</span></span></td>'
                f'<td>{sev("Low")}</td><td>{exst("Resolved")}</td><td><span class="row" style="gap:7px">{avatar("Yusuf Hidayat", 24)}Yusuf Hidayat</span></td>'
                f'<td class="mut">auto-match</td><td>{I("chevron_right", False, 20, "#94a3b8")}</td></tr>')
    table = (f'<table class="tbl exT"><tr><th>ID</th><th>Waktu</th><th>Site</th><th>Plat</th><th>Tipe</th><th>Detail</th><th>Bukti</th>'
             f'<th>Severity</th><th>Status</th><th>PIC</th><th>Umur</th><th></th></tr>{"".join(rows)}</table>')
    tabs = ('<div class="tabs"><span>Perlu tindakan <span class="n">3</span></span><span>Resolved <span class="n">2</span></span>'
            '<span class="on">Semua <span class="n">6</span></span></div>')
    fl = (f'<div class="row" style="padding:12px 18px;gap:8px">{inp("Cari ID, plat, no. SJ…", "search", True, 300)}{flt("Site ", "Semua")}{flt("Tipe ", "Semua")}'
          f'{flt("Severity ", "Semua")}{flt("Tanggal ", "10–11 Des 2026", "calendar_today")}<span class="grow"></span><span class="mut" style="font-size:12.5px">6 exception</span></div>')
    main = f'<div class="card" style="flex:none">{tabs}{fl}<div style="padding:0 6px 4px">{table}</div></div>'
    by_type = "".join(hbar(a, v, 9, "#64748b", str(v), 170) for a, v in
                      [("Palet kurang box", 9), ("Confidence rendah", 4), ("Produk tidak sesuai SJ", 3), ("Qty tidak sesuai SJ", 2), ("Plat tidak cocok SJ", 1)])
    by_site = "".join(hbar(SITES[k][0], v, 9, SITE_COL[k], str(v), 120) for k, v in [("DM1", 8), ("DM2", 6), ("SMG", 5)])
    by_site += f'<div class="note" style="margin-top:10px">{I("info")}Semua exception lengkap dengan klip 10 dtk dari kamera site + snapshot (RAB fitur 04 & 08).</div>'
    status = (hbar("Resolved", 16, 19, "#079455", "16", 110) + hbar("In Review", 1, 19, "#d97706", "1", 110) + hbar("Open", 2, 19, "#dc2626", "2", 110)
              + f'<div class="kv" style="grid-template-columns:150px 1fr;margin-top:12px;row-gap:6px;font-size:13px"><span>Median resolusi</span><b>34 mnt</b>'
              f'<span>Terlama</span><b>2 j 54 mnt · EX-1211-009</b></div>')
    bottom = (f'<div style="display:grid;grid-template-columns:1.1fr 1fr 1fr;gap:16px;flex:1;min-height:0">'
              + card("Exception per tipe", by_type, icon="category", sub="7 hari kerja · 19 kejadian")
              + card("Exception per site", by_site, icon="warehouse", sub="7 hari kerja")
              + card("Status & waktu resolusi", status, icon="timer", sub="7 hari kerja") + "</div>")
    content = (ph("Exceptions", "Selisih dan anomali dari matching engine di 3 site · tiap kejadian dengan klip 10 dtk + snapshot sebagai bukti",
                  btn("Atur notifikasi", "notifications_active") + btn("Export Excel", "download", "pri"))
               + f'<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:16px;flex:none">{kp}</div>' + main + bottom)
    return app("exc", "owner", content, extra_css=".exT td{white-space:nowrap}")


# ------------------------------------------------------------------ 05 dock admin: one exception, its clip, its resolution
def p05_exception() -> str:
    tw = 1000
    th = round(tw * 9 / 16)
    vid = tile("ex_cam3", tw, f'{I("movie", True)}CAM-03 · klip event 10 dtk', "trigger 13:58:41",
               f'{I("error", True, color="#f87171")}P3 lewat garis hitung · 57/60 · 3 box kosong di layer atas',
               ov_side("ex_cam3", tw, 3, "MK", "57/60 · kurang 3", short=True), th)
    player = (f'<div class="player"><span class="pbtn">{I("pause", True, 22)}</span>{I("replay_10", False, 24, "#475569")}{I("forward_10", False, 24, "#475569")}'
              f'<div class="track"><span class="rail"></span><span class="fill" style="width:50%"></span><span class="trig" style="left:50%"><b>trigger</b></span>'
              f'<span class="knob" style="left:50%"></span><div class="ticks" style="top:20px"><span>13:58:36</span><span>−5 dtk</span><span></span><span>+5 dtk</span><span>13:58:46</span></div></div>'
              f'<span class="chip" style="height:30px">1×</span>{btn("Snapshot frame", "photo_camera", sm=True)}{btn("Download klip", "download", sm=True)}</div>')
    sw = "".join(f'<div class="c{" on" if n == "ex_cam3" else ""}">{thumb(n, 236, 133)}<span>{lab}</span></div>' for n, lab in
                 [("ex_cam1", "CAM-01 · Depan"), ("ex_cam2", "CAM-02 · Belakang"), ("ex_cam3", "CAM-03 · Samping kiri")])
    sw += (f'<div class="c ph4" style="height:133px;border-width:1.5px">{I("videocam_off", False, 26, "#64748b")}<small style="font-size:11.5px">CAM-04 · belum dikonfigurasi</small></div>')
    left = card("Rekaman event", f'{vid}{player}<div class="sect" style="margin:14px 0 8px">Sudut kamera · klip tersimpan otomatis per event</div><div class="camsw">{sw}</div>',
                icon="movie", right=bd("3 klip · 3 snapshot · 64 MB", "slate", "folder"), style="height:100%")
    det = (f'<div class="kv" style="grid-template-columns:132px 1fr;row-gap:8px;font-size:13px">'
           f'<span>Sesi</span><span class="tn">LS-DM1-1211-010 · {plate("B 9418 UQT")}</span><span>Surat jalan</span><span class="tn">SJ/DM1/2612/0153</span>'
           f'<span>Palet</span><span>P3 · {prod("MK")}</span><span>Terhitung</span><span><b class="tn" style="color:#b42318">57 box</b> dari standar 60 · selisih <b style="color:#b42318">−3</b></span>'
           f'<span>Confidence</span><span class="tn">counting 0,94 · klasifikasi 0,99</span><span>PIC</span><span class="row" style="gap:7px">{avatar("Rina Kusuma", 22)}Rina Kusuma · Admin DM1</span>'
           f'<span>Bukti</span><span>3 klip 10 dtk · 3 snapshot · {"<span class=" + chr(34) + "lnk" + chr(34) + ">Download ZIP</span>"}</span></div>')
    detc = card("Detail exception", det, icon="info")
    opts = [("Top-up 3 box & hitung ulang", "checker menambah box, palet dihitung ulang di CAM-02", True),
            ("Terima selisih · SJ dikoreksi", "berita acara selisih, SJ revisi diupload", False),
            ("Salah deteksi (false alarm)", "klip dikirim ke dataset evaluasi & retraining bulanan", False)]
    radios = "".join(f'<div class="radio{" on" if on else ""}">{I("radio_button_checked" if on else "radio_button_unchecked")}<div><b>{a}</b><small>{b}</small></div></div>' for a, b, on in opts)
    resol = (f'<div class="col" style="gap:7px">{radios}</div><div class="ta" style="margin-top:10px">Checker cek fisik P3: 3 karton kurang di layer atas, ditambah dari stok gudang.'
             f'<span class="mut"> | </span></div><div class="row" style="margin-top:10px;gap:8px"><span class="mut" style="font-size:12px">Owner menerima notifikasi saat di-resolve</span>'
             f'<span class="grow"></span>{btn("Simpan draft", sm=True)}{btn("Resolve", "task_alt", "pri", sm=True)}</div>')
    resc = card("Resolusi", resol, icon="task_alt")
    act = card("Aktivitas", tl([
        ("13:58:41", "#dc2626", "Exception dibuat otomatis", "matching engine · P3 57/60"),
        ("13:58:43", "#2563eb", "Notifikasi terkirim", "dashboard DM1 & HQ · Telegram owner"),
        ("14:02:10", "#d97706", "Rina Kusuma membuka & assign diri", "status Open"),
        ("14:05:33", "#64748b", "Budi Santoso: “Checker cek fisik P3”", "komentar"),
    ]), icon="history", style="flex:1;min-height:0")
    title = f'Palet kurang box · P3 Minyakita 57/60 {sev("High")}{exst("Open")}'
    content = (ph(title, "EX-1211-014 · Daan Mogot 1 · B 9418 UQT · 11 Des 2026 13:58:41 · terdeteksi CAM-03",
                  btn("Assign", "assignment_ind") + btn("Kirim ke Telegram", "send") + btn("Resolve", "task_alt", "pri"),
                  crumb=f'Exceptions {I("chevron_right", False, 16)} EX-1211-014')
               + f'<div style="display:grid;grid-template-columns:1036px 1fr;gap:16px;flex:1;min-height:0">{left}'
               f'<div class="col" style="gap:16px;min-height:0">{detc}{resc}{act}</div></div>')
    return app("exc", "admin", content)


# ------------------------------------------------------------------ 06 owner: loading history, playback, downloads
HIST = [   # the 16 latest of the 29 sessions today; one dock per site, so a site's sessions never overlap
    ("13:52", "SMG", "H 1834 OP", "SJ/SMG/2612/0087", "MK 8", "240 / 480", "40 mnt*", "Perlu Verifikasi"),
    ("13:44", "DM2", "B 9682 UEU", "SJ/DM2/2612/0231", "MP 6 · MK 4", "420 / 600", "48 mnt*", "In Progress"),
    ("13:41", "DM1", "B 9418 UQT", "SJ/DM1/2612/0153", "MK 8 · MP 4", "537 / 720", "51 mnt*", "In Progress"),
    ("13:05", "SMG", "H 1621 TB", "SJ/SMG/2612/0086", "MK 8", "480 / 480", "42 mnt", "Sesuai"),
    ("12:58", "DM1", "B 9902 UKM", "SJ/DM1/2612/0152", "MK 8", "480 / 480", "40 mnt", "Sesuai"),
    ("12:40", "DM2", "B 9310 PKD", "SJ/DM2/2612/0230", "MP 8 · MK 4", "718 / 720", "62 mnt", "Selisih"),
    ("12:31", "SMG", "H 1592 KL", "SJ/SMG/2612/0085", "MK 6", "360 / 360", "30 mnt", "Sesuai"),
    ("12:10", "DM1", "B 9233 TFA", "SJ/DM1/2612/0151", "MK 8", "480 / 480", "44 mnt", "Sesuai"),
    ("12:05", "DM2", "B 9871 UJT", "SJ/DM2/2612/0229", "MK 6", "360 / 360", "32 mnt", "Sesuai"),
    ("11:55", "DM1", "B 9577 TCK", "SJ/DM1/2612/0150", "MP 2", "120 / 120", "12 mnt", "Sesuai"),
    ("11:50", "DM2", "B 9203 UKF", "SJ/DM2/2612/0228", "MP 2", "120 / 120", "12 mnt", "Sesuai"),
    ("11:47", "SMG", "H 1745 SA", "SJ/SMG/2612/0084", "MK 6 · MP 2", "480 / 480", "40 mnt", "Sesuai"),
    ("11:08", "DM2", "B 9655 TJA", "SJ/DM2/2612/0227", "MK 6 · MP 2", "480 / 480", "40 mnt", "Sesuai"),
    ("11:04", "DM1", "B 9045 SYK", "SJ/DM1/2612/0149", "MK 8 · MP 4", "720 / 720", "48 mnt", "Selisih"),
    ("10:37", "SMG", "H 1708 BA", "SJ/SMG/2612/0083", "MK 12", "720 / 720", "50 mnt", "Sesuai"),
    ("10:20", "DM1", "B 9764 PQR", "SJ/DM1/2612/0148", "MK 8", "480 / 480", "40 mnt", "Sesuai"),
]


def p06_history() -> str:
    search = (f'<div class="card" style="flex:none;padding:14px 18px"><div class="row" style="gap:12px;align-items:flex-end">'
              f'<div><div class="fl">Plat nomor</div>{inp("mis. B 9045 SYK", "badge", True, 200)}</div>'
              f'<div><div class="fl">No. surat jalan</div>{inp("SJ/…", "description", True, 220)}</div>'
              f'<div><div class="fl">Tanggal</div>{inp("11 Des 2026 – 11 Des 2026", "calendar_today", w=260)}</div>'
              f'<div><div class="fl">Site</div>{inp("Semua site", "warehouse", w=170, right=I("expand_more", False, 18, "#8391a5"))}</div>'
              f'<div><div class="fl">Hasil</div>{inp("Semua", "rule", w=150, right=I("expand_more", False, 18, "#8391a5"))}</div>'
              f'{btn("Cari", "search", "pri")}{btn("Reset", None, "ghost")}<span class="grow"></span>'
              f'<span class="mut" style="font-size:12.5px">{I("info", False, 16)} Pencarian plat toleran 1 karakter (B 9O45 → B 9045)</span></div></div>')
    rows = []
    for t, sc, pl, sj, isi, box, dur, r in HIST:
        on = pl == "B 9045 SYK"
        rows.append(f'<tr class="{"on" if on else ""}"><td class="tn">{t}</td><td>{sitecode(sc)}</td><td>{plate(pl)}</td><td class="tn">{sj}</td>'
                    f'<td class="sec">{isi}</td><td class="r tn">{box}</td><td class="tn mut">{dur}</td><td>{res(r)}</td>'
                    f'<td>{I("movie", False, 18, "#64748b") if r in ("Selisih", "Perlu Verifikasi") else ""}{I("photo_library", False, 18, "#64748b")}</td></tr>')
    table = (f'<table class="tbl cp"><tr><th>Mulai</th><th>Site</th><th>Plat</th><th>No. surat jalan</th><th>Isi SJ (palet)</th><th class="r">Box AI / SJ</th>'
             f'<th>Durasi</th><th>Hasil</th><th>Bukti</th></tr>{"".join(rows)}</table>'
             f'<div class="row" style="padding:10px 12px 0;font-size:12.5px"><span class="mut">1–16 dari 29 sesi · hari ini · * masih berjalan</span><span class="grow"></span>'
             f'{btn("", "chevron_left", sm=True)}<span class="chip" style="height:30px">1</span><span class="mut">2 3</span>{btn("", "chevron_right", sm=True)}</div>')
    tcard = card("Sesi loading", table, icon="history", sub="3 site", cb_style="padding:6px 8px 12px", right=btn("Kolom", "view_column", sm=True))
    tw = 556
    vid = tile("dm1_cam2_b", tw, f'{I("movie", True)}CAM-02 · klip event', "11:38:12 · 00:04 / 00:10",
               f'{I("error", True, color="#f87171")}P9 Merah Putih ke-5 · SJ hanya 4 palet MP',
               ov_rear("dm1_cam2_b", tw, 12, (11, 12), note="12/12 palet · MP 8 + MK 4 ≠ SJ", bad=True))
    player = (f'<div class="player" style="padding-top:8px"><span class="pbtn" style="width:32px;height:32px">{I("play_arrow", True, 20)}</span>'
              f'<div class="track"><span class="rail"></span><span class="fill" style="width:40%"></span><span class="trig" style="left:50%"></span><span class="knob" style="left:40%"></span></div>'
              f'<span class="chip" style="height:28px">CAM-02</span>{I("expand_more", False, 18, "#8391a5")}</div>')
    mix = ["MP", "MP", "MP", "MP", "MK", "MK", "MK", "MK", "MP", "MP", "MP", "MP"]
    sjm = ["MK"] * 8 + ["MP"] * 4
    strip = "".join(f'<span style="background:{"#16a34a" if m == "MK" else "#dc2626"}">P{i + 1}</span>' for i, m in enumerate(mix))
    strip2 = "".join(f'<span style="background:{"#16a34a" if m == "MK" else "#dc2626"}">{m}</span>' for m in sjm)
    det = (f'{vid}{player}'
           f'<div class="sect" style="margin:12px 0 6px">Urutan muat (AI) vs isi surat jalan</div><div class="strip">{strip}</div>'
           f'<div class="strip exp" style="margin-top:4px">{strip2}</div>'
           f'<div class="lg" style="margin-top:8px"><span><i class="sw" style="background:#16a34a"></i>Minyakita</span><span><i class="sw" style="background:#dc2626"></i>Merah Putih</span>'
           f'<span class="mut">baris atas: hasil AI · baris bawah: SJ</span></div>'
           f'<div class="kv" style="grid-template-columns:118px 1fr;row-gap:6px;font-size:13px;margin-top:10px"><span>Waktu</span><span class="tn">11:04 – 11:52 · 48 mnt</span>'
           f'<span>Exception</span><span>EX-1211-009 · {exst("In Review")} · Rina Kusuma</span></div>'
           f'<div class="sect" style="margin:12px 0 6px">Bukti tersimpan</div><div class="row" style="gap:8px">'
           f'{thumb("dm1_cam1_b", 132, 74)}{thumb("dm1_cam2_b", 132, 74)}{thumb("dm1_cam3", 132, 74, "70% 40%")}'
           f'<div class="ph4" style="width:132px;height:74px;border-style:solid;background:#2b2f36">{I("description", False, 22, "#cbd5e1")}<small style="font-size:11px">SJ_0149.jpg</small></div></div>'
           f'<div class="row" style="gap:8px;margin-top:auto">{btn("Snapshot (12)", "photo_library", sm=True)}{btn("Klip event (MP4)", "movie", sm=True)}'
           f'{btn("Laporan sesi", "picture_as_pdf", sm=True)}</div>')
    title = f'{plate("B 9045 SYK")} {res("Selisih")}'
    dcard = card(title, det, right='<span class="tn">SJ/DM1/2612/0149</span>', style="height:100%", cb_style="display:flex;flex-direction:column;flex:1")
    content = (ph("Riwayat Loading", "Cari per armada berdasarkan plat, tanggal, atau no. surat jalan · playback klip event · download snapshot dan rekaman",
                  btn("Export Excel", "download"))
               + search + f'<div style="display:grid;grid-template-columns:1fr 592px;gap:16px;flex:1;min-height:0">{tcard}{dcard}</div>')
    return app("history", "owner", content)


# ------------------------------------------------------------------ 07 owner: the daily report and its exports
def chart_line(w: int = 560, h: int = 170) -> str:
    pts = [("3 Des", 90.0), ("4 Des", 92.3), ("7 Des", 89.7), ("8 Des", 93.1), ("9 Des", 91.7), ("10 Des", 92.6), ("11 Des", 88.5)]
    pl, pb, pt = 34, 24, 14
    pw, ph_ = w - pl - 16, h - pb - pt
    lo, hi = 85, 95
    out = []
    for v in (85, 90, 95):
        y = pt + ph_ - ph_ * (v - lo) / (hi - lo)
        out.append(f'<line class="gl" x1="{pl}" x2="{w - 6}" y1="{y:.1f}" y2="{y:.1f}"/><text class="ax" x="{pl - 8}" y="{y + 4:.1f}" text-anchor="end">{v}%</text>')
    xy = []
    for i, (lab, v) in enumerate(pts):
        x = pl + pw * i / (len(pts) - 1)
        y = pt + ph_ - ph_ * (v - lo) / (hi - lo)
        xy.append((x, y, lab, v))
    out.append('<polyline fill="none" stroke="#2563eb" stroke-width="2" points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y, _, _ in xy) + '"/>')
    for i, (x, y, lab, v) in enumerate(xy):
        last = i == len(xy) - 1
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{5 if last else 4}" fill="{"#fff" if last else "#2563eb"}" stroke="#2563eb" stroke-width="2"/>')
        out.append(f'<text class="ax" x="{x:.1f}" y="{pt + ph_ + 17}" text-anchor="middle">{lab}</text>')
        if last or i == 3:
            out.append(f'<text x="{x - (10 if last else 0):.1f}" y="{y - 10:.1f}" text-anchor="{"end" if last else "middle"}" font-size="12" font-weight="600" fill="#0f172a">{num(v, 1)}%{" · berjalan" if last else ""}</text>')
    return f'<div class="chart"><svg width="{w}" height="{h}">{"".join(out)}</svg></div>'


def p07_reports() -> str:
    stats = [("Truk", "29", "26 selesai"), ("Palet", "208", "3 site"), ("Box SJ", "12.480", ""), ("Box AI", "12.475", "−5"),
             ("Match rate", "88,5%", "23/26"), ("Exception", "5", "3 open")]
    sm = "".join(f'<div><small>{a}</small><b class="tn">{b}</b> <small style="display:inline">{c}</small></div>' for a, b, c in stats)
    site_rows = [("DM1", 10, 9, 81, 4860, 4857, -3, "7/9", "77,8%", "2 / 3"), ("DM2", 12, 11, 86, 5160, 5158, -2, "10/11", "90,9%", "0 / 1"),
                 ("SMG", 7, 6, 41, 2460, 2460, 0, "6/6", "100%", "1 / 1")]
    tr = "".join(f'<tr><td>{sitecode(s)}</td><td class="r tn">{a}</td><td class="r tn">{b}</td><td class="r tn">{c}</td><td class="r tn">{num(d)}</td>'
                 f'<td class="r tn">{num(e)}</td><td class="r tn" style="color:{"#b42318" if f else "inherit"}">{f if f else 0}</td><td class="r tn">{g}</td>'
                 f'<td class="r tn"><b>{h_}</b></td><td class="r tn">{x}</td></tr>' for s, a, b, c, d, e, f, g, h_, x in site_rows)
    tr += ('<tr><td><b>Total</b></td><td class="r tn"><b>29</b></td><td class="r tn"><b>26</b></td><td class="r tn"><b>208</b></td><td class="r tn"><b>12.480</b></td>'
           '<td class="r tn"><b>12.475</b></td><td class="r tn" style="color:#b42318"><b>−5</b></td><td class="r tn"><b>23/26</b></td><td class="r tn"><b>88,5%</b></td><td class="r tn"><b>3 / 5</b></td></tr>')
    stab = (f'<table class="tbl cp"><tr><th>Site</th><th class="r">Truk</th><th class="r">Selesai</th><th class="r">Palet</th><th class="r">Box SJ</th>'
            f'<th class="r">Box AI</th><th class="r">Selisih</th><th class="r">Sesuai</th><th class="r">Match rate</th><th class="r">Exception open/total</th></tr>{tr}</table>')
    prow = [("Minyakita", 2937, 3000, 1980), ("Merah Putih", 1920, 2158, 480)]
    ptr = "".join(f'<tr><td>{prod("MK" if n == "Minyakita" else "MP")}</td><td class="r tn">{num(a)}</td><td class="r tn">{num(b)}</td><td class="r tn">{num(c)}</td>'
                  f'<td class="r tn"><b>{num(a + b + c)}</b></td></tr>' for n, a, b, c in prow)
    ptab = f'<table class="tbl cp"><tr><th>Produk (box AI)</th><th class="r">DM1</th><th class="r">DM2</th><th class="r">SMG</th><th class="r">Total</th></tr>{ptr}</table>'
    rep = (f'<div class="ministat" style="grid-template-columns:repeat(6,1fr)">{sm}</div>'
           f'<div class="sect" style="margin:16px 0 6px">Per site</div>{stab}'
           f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:20px;margin-top:16px"><div><div class="sect">Per produk</div>{ptab}</div>'
           f'<div><div class="sect">Match rate 7 hari kerja</div>{chart_line(470, 150)}</div></div>'
           f'<div class="sect" style="margin:16px 0 6px">Exception hari ini</div>'
           f'<table class="tbl cp exT"><tr><th>ID</th><th>Jam</th><th>Site</th><th>Plat</th><th>Tipe</th><th>Detail</th><th>Status</th></tr>'
           + "".join(f'<tr><td class="tn">{e["id"]}</td><td class="tn">{e["t"]}</td><td>{sitecode(e["site"])}</td><td class="tn">{e["plate"]}</td>'
                     f'<td>{e["typ"]}</td><td class="sec">{e["det"]}</td><td>{exst(e["st"])}</td></tr>' for e in EXC) + '</table>'
           f'<div class="note" style="margin-top:12px">{I("monitor_heart")}Sistem: 9/9 kamera aktif · SMG CAM-03 18 fps sejak 13:05 (tiket support dibuka) · '
           f'backup PostgreSQL 02:00 OK di 3 site.</div>')
    left = card("Laporan Harian Loading · Jumat, 11 Des 2026", rep, icon="summarize",
                right=bd("Sementara · s.d. 14:32", "amber", "schedule"), style="height:100%")
    sched = [("Laporan harian", "Tiap hari kerja · 18:00", "Excel + PDF · Telegram owner", True),
             ("Rekap mingguan", "Senin · 07:30", "PDF · Telegram owner", True),
             ("Rekap bulanan", "Tanggal 1 · 07:30", "Excel · download saja", False)]
    sc = "".join(f'<div class="exrow"><span class="it {"blue" if on else "slate"}">{I("event_repeat", True)}</span><div class="grow"><div class="t1">{a}</div>'
                 f'<div class="t2">{b} · {c}</div></div>{tg(on)}</div>' for a, b, c, on in sched)
    schedc = card("Jadwal kirim otomatis", sc, icon="schedule_send", right=btn("Tambah", "add", sm=True))
    xl_rows = [("LS-DM1-1211-010", "DM1", "B 9418 UQT", "0153", "720", "537", "In Progress"),
               ("LS-DM2-1211-012", "DM2", "B 9682 UEU", "0231", "600", "420", "In Progress"),
               ("LS-DM1-1211-009", "DM1", "B 9902 UKM", "0152", "480", "480", "Sesuai"),
               ("LS-DM2-1211-011", "DM2", "B 9310 PKD", "0230", "720", "718", "Selisih")]
    xr = "".join(f'<tr><td class="rn">{i + 2}</td>' + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for i, r in enumerate(xl_rows))
    xl = (f'<div class="xl"><table><tr><th class="rn"></th><th>A · ID sesi</th><th>B · Site</th><th>C · Plat</th><th>D · SJ</th><th>E · Box SJ</th><th>F · Box AI</th><th>G · Hasil</th></tr>{xr}</table>'
          f'<div class="xltabs"><span>Ringkasan</span><span class="on">Sesi Loading</span><span>Detail Palet</span><span>Exception</span><span>Sistem</span></div></div>'
          f'<div class="mut" style="font-size:12px;margin-top:8px">5 sheet · 29 sesi · 208 palet · 5 exception · tautan klip & snapshot per baris</div>')
    xlc = card("Isi file Excel", xl, icon="table_view")
    files = [("XLS", "#15803d", "Laporan_Harian_2026-12-10.xlsx", "Kam 10 Des · 18:00 · 64 KB · terkirim ke Telegram"),
             ("PDF", "#b42318", "Laporan_Harian_2026-12-10.pdf", "Kam 10 Des · 18:00 · 212 KB · terkirim ke Telegram"),
             ("XLS", "#15803d", "Laporan_Harian_2026-12-09.xlsx", "Rab 9 Des · 18:00 · 61 KB · terkirim ke Telegram"),
             ("PDF", "#b42318", "Rekap_Mingguan_2026-W49.pdf", "Sen 7 Des · 07:30 · 388 KB · terkirim ke Telegram")]
    fl = "".join(f'<div class="file"><span class="fi" style="background:{c}">{t}</span><div class="grow"><b style="font-weight:600">{n}</b>'
                 f'<div class="mut" style="font-size:12px">{d}</div></div>{I("download", False, 20, "#64748b")}</div>' for t, c, n, d in files)
    filec = card("Riwayat export", fl, icon="folder", style="flex:1;min-height:0")
    content = (ph("Reports", "Laporan harian loading 3 site · export Excel & PDF · kirim terjadwal ke Telegram owner",
                  seg(["Harian", "Mingguan", "Bulanan"]) + flt("Tanggal ", "11 Des 2026", "calendar_today") + btn("Export PDF", "picture_as_pdf")
                  + btn("Export Excel", "table_view", "pri"))
               + f'<div style="display:grid;grid-template-columns:1fr 560px;gap:16px;flex:1;min-height:0">{left}'
               f'<div class="col" style="gap:16px;min-height:0">{schedc}{xlc}{filec}</div></div>')
    return app("reports", "owner", content, extra_css=".exT td{white-space:nowrap}")


CSS += r"""
.mx{width:100%;border-collapse:collapse}
.mx th{font-size:12px;color:var(--text-3);font-weight:600;text-align:center;padding:8px 6px;border-bottom:1px solid var(--border);background:var(--surface-2)}
.mx th:first-child{text-align:left;padding-left:12px}
.mx td{padding:7px 6px;border-bottom:1px solid var(--hair);font-size:13px;text-align:center;vertical-align:middle}
.mx td:first-child{text-align:left;padding-left:12px}
.mx td small{display:block;font-size:11px;color:var(--text-3);line-height:1.2}
.lv{font-size:16px;line-height:1}
.code{display:inline-flex;font-size:10.5px;font-weight:700;color:#475569;background:#eef1f5;border-radius:4px;padding:1px 5px;margin-left:6px;vertical-align:1px;letter-spacing:.02em}
.code.add{color:#7c2d12;background:#ffedd5}
.camcard{border:1px solid var(--border);border-radius:12px;padding:11px 12px;display:flex;flex-direction:column;gap:6px;background:var(--surface)}
.camcard.on{border-color:#93c5fd;box-shadow:0 0 0 3px rgba(37,99,235,.10)}
.camcard.empty{border-style:dashed;background:var(--surface-2)}
.camcard .t1{font-weight:600;font-size:13.5px;display:flex;align-items:center;gap:8px}
.camcard .t2{font-size:12px;color:var(--text-3)}
.fr{display:grid;grid-template-columns:1fr auto;align-items:center;gap:10px;padding:7px 0;border-bottom:1px solid var(--hair);font-size:13px}
.fr:last-child{border-bottom:none}
.fr small{display:block;color:var(--text-3);font-size:11.5px}
.val{display:inline-flex;align-items:center;gap:6px;height:30px;padding:0 10px;border:1px solid var(--border-2);border-radius:7px;font-weight:600;font-size:13px;background:var(--surface);white-space:nowrap}
.gauge{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}
.gauge>div{border:1px solid var(--hair);background:var(--surface-2);border-radius:9px;padding:7px 9px}
.gauge small{display:block;font-size:11px;color:var(--text-3)}
.gauge b{font-size:15px;font-weight:600}
.fps{display:grid;grid-template-columns:62px 1fr 56px;align-items:center;gap:8px;font-size:12.5px;height:22px}
.fps i{display:block;height:8px;border-radius:0 4px 4px 0}
.dots{display:grid;grid-template-columns:60px repeat(7,1fr);gap:6px;align-items:center;font-size:12px}
.dots .d{height:22px;border-radius:6px;display:grid;place-items:center;color:#fff}
.dots .d .i{font-size:15px}
/* Telegram */
.tgh{height:58px;background:#fff;display:flex;align-items:center;gap:10px;padding:0 12px;border-bottom:1px solid #e6e6e6;flex:none}
.tgh .ava{width:38px;height:38px;border-radius:50%;background:linear-gradient(135deg,#60a5fa,#2563eb);display:grid;place-items:center;color:#fff;flex:none}
.tgh b{font-size:15px;display:block;line-height:1.2}
.tgh small{font-size:12px;color:#8a96a3}
.tgbg>*{flex:none}
.tgbg{flex:1;min-height:0;background:#cfdcc0;background-image:radial-gradient(rgba(255,255,255,.22) 2px,transparent 2.5px),radial-gradient(rgba(70,100,60,.10) 2px,transparent 2.5px);background-size:26px 26px,26px 26px;background-position:0 0,13px 13px;padding:10px 9px;display:flex;flex-direction:column;gap:7px;overflow:hidden;justify-content:flex-end}
.daysep{align-self:center;background:rgba(60,80,50,.35);color:#fff;font-size:11.5px;font-weight:600;border-radius:10px;padding:2px 9px}
.bub{background:#fff;border-radius:13px 13px 13px 4px;padding:7px 10px 5px;font-size:12.6px;line-height:1.38;color:#111;max-width:316px;box-shadow:0 1px 1px rgba(0,0,0,.12);white-space:pre-line;position:relative}
.bub .tm{float:right;font-size:10.5px;color:#8a96a3;margin:6px 0 -2px 8px}
.bub b{font-weight:700}
.bub.media{padding:3px;overflow:hidden}
.bub.media .cap{padding:5px 7px 3px}
.alb{display:grid;grid-template-columns:1fr 1fr;gap:2px;border-radius:11px;overflow:hidden}
.alb .big{grid-column:1/3;position:relative;height:160px;overflow:hidden}
.alb .sm{height:74px;position:relative;overflow:hidden}
.alb img{width:100%;height:100%;object-fit:cover;display:block}
.alb svg{position:absolute;inset:0;width:100%;height:100%}
.ik{display:grid;grid-template-columns:1fr 1fr;gap:3px;max-width:316px}
.ik span{background:rgba(60,85,50,.42);color:#fff;font-size:12px;font-weight:600;border-radius:9px;height:32px;display:grid;place-items:center;white-space:nowrap}
.ik span.w{grid-column:1/3}
.docb{display:flex;gap:9px;align-items:center;padding:4px 2px}
.docb .fi{width:40px;height:40px;border-radius:50%}
.docb b{font-size:12.6px;display:block}
.docb small{font-size:11px;color:#8a96a3}
.tgin{height:52px;background:#fff;display:flex;align-items:center;gap:10px;padding:0 12px;color:#8a96a3;font-size:14px;flex:none}
.tgin .menu{background:#3a8ee6;color:#fff;border-radius:16px;font-size:12px;font-weight:600;padding:5px 10px;display:flex;align-items:center;gap:4px}
"""


# ------------------------------------------------------------------ 08 owner: users and what each role may do
def p08_users() -> str:
    users = [("Hendra Wijaya", "hendra.w", "Owner", "Semua site · HQ DM2", "—", "Web + Telegram", "2 mnt lalu", True),
             ("Rina Kusuma", "rina.k", "Admin", "Daan Mogot 1", "Shift 1", "Web", "aktif sekarang", True),
             ("Dewi Lestari", "dewi.l", "Admin", "Daan Mogot 2", "Shift 1", "Web", "14 mnt lalu", True),
             ("Yusuf Hidayat", "yusuf.h", "Admin", "Semarang", "Shift 1", "Web", "6 mnt lalu", True),
             ("Budi Santoso", "budi.s", "Operator", "Daan Mogot 1", "Shift 1", "Web · tablet dock", "aktif sekarang", True),
             ("Agus Prasetyo", "agus.p", "Operator", "Daan Mogot 1", "Shift 2", "Web · tablet dock", "kemarin 22:10", True),
             ("Fajar Nugroho", "fajar.n", "Operator", "Daan Mogot 2", "Shift 1", "Web · tablet dock", "aktif sekarang", True),
             ("Siti Rahma", "siti.r", "Operator", "Semarang", "Shift 1", "Web · tablet dock", "aktif sekarang", True),
             ("Rudi Hartono", "rudi.h", "Operator", "Daan Mogot 2", "Shift 2", "Web", "1 Des 2026", False)]
    tone = {"Owner": "violet", "Admin": "blue", "Operator": "slate"}
    icon = {"Owner": "shield_person", "Admin": "admin_panel_settings", "Operator": "engineering"}
    rows = "".join(
        f'<tr style="{"" if on else "opacity:.55"}"><td><span class="row" style="gap:10px">{avatar(n, 30)}<span><b style="font-weight:600">{n}</b>'
        f'<span class="mut" style="display:block;font-size:12px">{u}</span></span></span></td><td>{bd(r, tone[r], icon[r])}</td><td>{s_}</td><td class="sec">{sh}</td>'
        f'<td class="sec">{ac}</td><td class="mut">{ll}</td><td>{st("Aktif", "#079455") if on else st("Nonaktif", "#94a3b8")}</td>'
        f'<td>{I("more_vert", False, 20, "#94a3b8")}</td></tr>'
        for n, u, r, s_, sh, ac, ll, on in users)
    table = (f'<table class="tbl exT"><tr><th>Nama</th><th>Role</th><th>Site</th><th>Shift</th><th>Akses</th><th>Login terakhir</th><th>Status</th><th></th></tr>{rows}</table>')
    tabs = ('<div class="tabs"><span class="on">Semua <span class="n">9</span></span><span>Owner <span class="n">1</span></span>'
            '<span>Admin <span class="n">3</span></span><span>Operator <span class="n">5</span></span></div>')
    left = (f'<div class="card" style="flex:none">{tabs}<div class="row" style="padding:12px 18px;gap:8px">{inp("Cari nama atau username…", "search", True, 280)}'
            f'{flt("Site ", "Semua")}{flt("Status ", "Semua")}</div><div style="padding:0 6px 6px">{table}</div></div>')
    pol = [("Password", "min. 10 karakter · wajib ganti tiap 180 hari"), ("Sesi login", "logout otomatis 12 jam · 1 perangkat per operator"),
           ("Gagal login", "akun terkunci 15 mnt setelah 5x gagal"), ("Akses jaringan", "hanya dari LAN site / VPN HQ")]
    polc = card("Keamanan akun", '<div class="kv" style="grid-template-columns:140px 1fr;row-gap:8px;font-size:13px">'
                + "".join(f"<span>{a}</span><span>{b}</span>" for a, b in pol) + "</div>", icon="lock", style="flex:1;min-height:0")
    actc = card("Aktivitas akun terbaru", tl([
        ("14:02", "#2563eb", "Rina Kusuma login", "Daan Mogot 1 · web"),
        ("09:15", "#d97706", "Dewi Lestari reset password Fajar Nugroho", "Daan Mogot 2"),
        ("1 Des", "#64748b", "Rudi Hartono dinonaktifkan", "oleh Dewi Lestari · pindah tugas"),
    ]), icon="manage_accounts", style="flex:1;min-height:0")
    polc = f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;flex:1;min-height:0">{polc}{actc}</div>'
    F, P, V, N = (I("check_circle", True, 18, "#079455"), I("radio_button_partial", True, 18, "#d97706"),
                  I("visibility", False, 18, "#64748b"), '<span class="mut">—</span>')
    mx = [("Overview multi-site", "F07 F10", (F, "semua site"), (P, "site sendiri"), (N, "")),
          ("Live monitoring", "F01–F03 F05", (F, "12 kamera"), (F, "site"), (F, "site")),
          ("Sesi loading & upload SJ", "F06", (V, ""), (F, ""), (F, "")),
          ("Verifikasi OCR & matching", "F07", (V, ""), (F, ""), (P, "OCR saja")),
          ("Exceptions", "F04 F08", (F, "approve"), (F, "resolve"), (P, "lihat + komentar")),
          ("Riwayat, playback, download", "F09", (F, ""), (F, "site"), (P, "lihat")),
          ("Reports & export Excel", "F10", (F, ""), (F, "site"), (N, "")),
          ("Kamera, zona, loading rules", "F02 F03", (V, ""), (F, "site"), (N, "")),
          ("Users & roles", "F11", (F, "semua"), (P, "operator site"), (N, "")),
          ("Notifikasi Telegram", "tambahan", (F, ""), (N, ""), (N, "")),
          ("System health & backup", "F12", (F, ""), (P, "site"), (N, ""))]
    mrows = "".join(
        f'<tr><td>{a}<span class="code{" add" if c == "tambahan" else ""}">{c}</span></td>'
        + "".join(f"<td>{x}{f'<small>{y}</small>' if y else ''}</td>" for x, y in cols) + "</tr>"
        for a, c, *cols in mx)
    matrix = (f'<table class="mx"><tr><th>Fitur</th><th>{bd("Owner", "violet", "shield_person")}</th><th>{bd("Admin", "blue", "admin_panel_settings")}</th>'
              f'<th>{bd("Operator", "slate", "engineering")}</th></tr>{mrows}</table>'
              f'<div class="lg" style="margin-top:12px"><span>{F} penuh</span><span>{P} terbatas</span><span>{V} lihat saja</span><span>{N} tidak ada</span></div>'
              f'<div class="banner amber" style="margin-top:12px;font-size:12.5px">{I("info", True, 18)}<div>RAB fitur 11: role <b>Admin</b> & <b>Operator</b>. '
              f'Role <b>Owner</b> (lihat semua site + Telegram) adalah tambahan untuk kebutuhan HQ.</div></div>')
    right = card("Hak akses per role", matrix, icon="admin_panel_settings", cb_style="padding:10px 12px 14px", style="height:100%")
    content = (ph("Users & Roles", "Akun per site · role Admin & Operator sesuai RAB, ditambah role Owner untuk HQ Daan Mogot 2",
                  btn("Audit log", "history") + btn("Tambah user", "person_add", "pri"))
               + f'<div style="display:grid;grid-template-columns:1fr 640px;gap:16px;flex:1;min-height:0">'
               f'<div class="col" style="gap:16px;min-height:0">{left}{polc}</div>{right}</div>')
    return app("users", "owner", content, extra_css=".exT td{white-space:nowrap}")


# ------------------------------------------------------------------ 09 dock admin: cameras, the counting line and zones, the rules
def plan_overlay(k: float = 1.0) -> str:
    """The plan with each camera's place and view drawn on it (plan picture units, 1280 x 720)."""
    import math
    o = meta("dm1_plan")
    cols = {"1": BLUE_C, "2": OK_C, "3": AMB_C}
    names = {"1": "CAM-01 · 3,5 m", "2": "CAM-02 · 3,9 m", "3": "CAM-03 · 3 m"}
    s = [f'<rect x="0" y="0" width="1280" height="{o["points"]["dinding"][1] - 4}" fill="#1e3a8a" fill-opacity=".10"/>',
         f'<text x="16" y="{o["points"]["dinding"][1] - 16}" font-size="{22 * k:.0f}" font-weight="700" fill="#1e3a8a" font-family="Inter">GUDANG</text>',
         f'<text x="16" y="{o["points"]["dinding"][1] + 26 * k:.0f}" font-size="{17 * k:.0f}" font-weight="700" fill="#334155" font-family="Inter">DINDING</text>',
         f'<text x="16" y="{o["points"]["wall"][1] + 30 * k:.0f}" font-size="{17 * k:.0f}" font-weight="700" fill="#334155" font-family="Inter">TEMBOK 4,5 m</text>']
    for key, c in o["cams"].items():
        (px, py), (ax, ay) = c["pos"], c["at"]
        ang = math.atan2(ay - py, ax - px)
        half = math.radians(c["fov"] * 0.8)
        L = 300
        pts = [(px, py), (px + L * math.cos(ang - half), py + L * math.sin(ang - half)), (px + L * math.cos(ang + half), py + L * math.sin(ang + half))]
        s.append(f'<polygon points="{" ".join(f"{x:.0f},{y:.0f}" for x, y in pts)}" fill="{cols[key]}" fill-opacity=".18" stroke="{cols[key]}" stroke-opacity=".7" stroke-width="{2 * k:.1f}"/>')
        s.append(f'<circle cx="{px}" cy="{py}" r="{12 * k:.0f}" fill="{cols[key]}" stroke="#fff" stroke-width="{3 * k:.0f}"/>')
        dy = 24 * k if key != "1" else -34 * k
        s.append(tag(px + (16 * k if key != "2" else -16 * k), py + dy if key != "3" else py - 20 * k, names[key], cols[key], k, up=key != "2", right=key == "2"))
    gx, gy = o["points"]["gate"]
    s.append(tag(gx, gy - 14 * k, "GERBANG · terbuka ke CAM-03", "#334155", k, right=False))
    (rx, ry), (cx_, cy_) = o["points"]["rear"], o["points"]["cab"]
    s.append(tag(cx_ - 20 * k, cy_ + 50 * k, "truk · kabin di utara", "#334155", k, up=False, size=12))
    return svg(s)


def p09_cameras() -> str:
    cams = [("CAM-01", "Depan · ANPR", "DINDING ujung depan · tinggi 3,5 m", "1080p · H.265 · 27 fps", "on_", False),
            ("CAM-02", "Belakang · counting", "DINDING, ±3 m lewat gerbang · 3,9 m", "1080p · H.265 · 27 fps", "on_", False),
            ("CAM-03", "Samping kiri · counting + klasifikasi", "Tembok 4,5 m · tinggi 3 m · 5 m dari truk", "1080p · H.265 · 28 fps", "on_", True)]
    cl = "".join(f'<div class="camcard{" on" if sel else ""}"><div class="t1">{I("videocam", True, 18, "#2563eb")}{c}'
                 f'<span class="grow"></span>{st("Online", "#079455")}</div><div style="font-size:13px;font-weight:500">{n}</div><div class="t2">{pos}</div><div class="t2">{spec} · RTSP</div></div>'
                 for c, n, pos, spec, _, sel in cams)
    cl += (f'<div class="camcard empty"><div class="t1">{I("videocam_off", False, 18, "#94a3b8")}CAM-04<span class="grow"></span><span class="mut" style="font-size:12px;font-weight:500">slot ke-4 (RAB)</span></div>'
           f'<div class="t2">Belum dikonfigurasi · posisi ditentukan saat site survey</div>{btn("Tambah kamera", "add", sm=True)}</div>')
    left = card("Kamera · Daan Mogot 1", f'<div class="col" style="gap:10px">{cl}</div>', icon="photo_camera", sub="3/4 aktif", style="height:100%")
    tw = 760
    o = meta("dm1_cam3")
    k = _k(tw)
    (ax, ay), (bx, by) = o["count_line"]
    gate = o["gate"]
    ed = [poly(o["apron"], BLUE_C, k, "rgba(37,99,235,.14)"),
          tag(o["apron"][3][0], o["apron"][3][1], "Zona muat", BLUE_C, k, up=False, size=12),
          poly([(x, min(max(y, 0), 720)) for x, y in gate], "#64748b", k, "rgba(100,116,139,.28)", f"{6 * k:.0f} {4 * k:.0f}"),
          tag(gate[3][0] + 10 * k, max(gate[3][1], 0) + 40 * k, "Area abaikan · dalam gudang", "#475569", k, up=False, size=12),
          f'<line x1="{ax}" y1="{ay}" x2="{bx}" y2="{by}" stroke="{LINE_C}" stroke-width="{4 * k:.1f}"/>',
          f'<path d="M{(ax + bx) / 2 + 6 * k:.0f},{(ay + by) / 2:.0f} l{-70 * k:.0f},0" stroke="{LINE_C}" stroke-width="{3 * k:.1f}" marker-end="url(#ar)"/>']
    for x, y in ((ax, ay), (bx, by)):
        ed.append(f'<rect x="{x - 8 * k:.0f}" y="{y - 8 * k:.0f}" width="{16 * k:.0f}" height="{16 * k:.0f}" fill="#fff" stroke="{LINE_C}" stroke-width="{3 * k:.1f}"/>')
    for x, y in o["apron"]:
        ed.append(f'<circle cx="{x}" cy="{y}" r="{6 * k:.0f}" fill="#fff" stroke="{BLUE_C}" stroke-width="{2.5 * k:.1f}"/>')
    ed.append(tag(min(ax, bx) - 10 * k, min(ay, by) + 30 * k, "Garis hitung · arah masuk truk", LINE_C, k, right=True, up=False))
    marker = (f'<defs><marker id="ar" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="4" markerHeight="4" orient="auto-start-reverse">'
              f'<path d="M0,0 L10,5 L0,10 z" fill="{LINE_C}"/></marker></defs>')
    ov = f'<svg viewBox="0 0 1280 720" preserveAspectRatio="none">{marker}{"".join(ed)}</svg>'
    editor = (f'<div class="row" style="gap:10px;margin-bottom:10px">{seg([I("timeline") + "Garis hitung", I("pentagon") + "Zona muat", I("block") + "Area abaikan"], 0)}'
              f'<span class="grow"></span>{btn("Undo", "undo", sm=True)}{btn("Reset", "restart_alt", sm=True)}</div>'
              + tile("dm1_cam3", tw, '<span class="rec"></span>CAM-03 · mode edit zona', "snapshot 14:30", "", ov)
              + f'<div class="row" style="gap:8px;margin-top:10px;flex-wrap:wrap"><span class="rule">{I("east")}Arah: masuk pintu belakang</span>'
              f'<span class="rule">{I("timer")}Min. 8 frame tracking</span><span class="rule">{I("filter_center_focus")}Hitung saat titik tengah palet melewati garis</span></div>')
    edc = card("Editor zona · CAM-03", editor, icon="draw", right=bd("Kalibrasi 9 Des · Rina K.", "slate", "history"))
    pw = 760
    plan_img = (f'<div style="height:252px;overflow:hidden;border-radius:8px;position:relative;background:#9aa0a6">'
                f'<div style="position:absolute;left:0;top:-92px;width:{pw}px;height:{round(pw * 9 / 16)}px">'
                f'<img src="../img/dm1_plan.jpg" style="width:100%;height:100%;display:block;filter:saturate(.7) brightness(1.06)">'
                f'<svg viewBox="0 0 1280 720" preserveAspectRatio="none" style="position:absolute;inset:0;width:100%;height:100%">{plan_overlay(_k(pw) * 0.85)[len("<svg viewBox=" + chr(34) + "0 0 1280 720" + chr(34) + " preserveAspectRatio=" + chr(34) + "none" + chr(34) + ">"):-6]}</svg></div></div>')
    planc = card("Denah titik loading · tampak atas", plan_img, icon="map", sub="ilustrasi dari scene 3D · utara = kiri", style="flex:1;min-height:0")
    center = f'<div class="col" style="gap:16px;min-height:0">{edc}{planc}</div>'
    def fr(a, b, val):
        return f'<div class="fr"><div>{a}{f"<small>{b}</small>" if b else ""}</div>{val}</div>'
    rules = (f'<div class="sect">Standar palet</div>'
             + fr(f'{prod("MK")} 1 L · 12 x 1 L', "strip hijau", '<span class="val">60 <span class="mut" style="font-weight:500">box/palet</span></span>')
             + fr(f'{prod("MP")} 1 L · 12 x 1 L', "strip merah", '<span class="val">60 <span class="mut" style="font-weight:500">box/palet</span></span>')
             + f'<div class="sect" style="margin-top:14px">Matching</div>'
             + fr("Toleransi selisih box", "di atas ini = Selisih", '<span class="val">0</span>')
             + fr("Fuzzy match plat", "O↔0 · B↔8 · I↔1", '<span class="val">≤ 1 karakter</span>')
             + fr("Confidence minimum", "di bawahnya → Perlu Verifikasi", '<span class="val">0,85</span>')
             + fr("Kapasitas truk", "", '<span class="val">12 palet</span>')
             + fr("Cross-check CAM-02", "susunan akhir di dalam box", tg(True))
             + f'<div class="sect" style="margin-top:14px">Event recording</div>'
             + fr("Trigger", "palet < 60 box & semua selisih", '<span class="val">otomatis</span>')
             + fr("Durasi klip", "5 dtk sebelum + 5 dtk sesudah", '<span class="val">10 dtk</span>')
             + fr("Kamera", "semua kamera aktif + snapshot", '<span class="val">3 kamera</span>')
             + f'<div class="sect" style="margin-top:14px">Retensi</div>'
             + fr("Klip event", "lalu dipindah ke arsip", '<span class="val">12 bulan</span>')
             + fr("Snapshot & scan SJ", "", '<span class="val">24 bulan</span>')
             + fr("Backup PostgreSQL", "disk terpisah", '<span class="val">harian 02:00</span>'))
    right = card("Loading rules", rules, icon="rule", sub="site DM1", style="height:100%", cb_style="padding-top:8px")
    content = (ph("Kamera & Zona", "Daan Mogot 1 · posisi kamera, garis hitung, zona, dan aturan loading",
                  btn("Tes koneksi", "lan") + btn("Simpan perubahan", "save", "pri"))
               + f'<div style="display:grid;grid-template-columns:340px 1fr 410px;gap:16px;flex:1;min-height:0">{left}{center}{right}</div>')
    return app("cameras", "admin", content)


# ------------------------------------------------------------------ 10 owner: servers, cameras, storage, backups, AI model
def p10_health() -> str:
    S = [("DM1", "Healthy", [("CAM-01", 27), ("CAM-02", 27), ("CAM-03", 28)], 64, "41 hari", (38, 64, "21/32", 67), "12 ms", "1,1 GB"),
         ("DM2", "Healthy", [("CAM-01", 28), ("CAM-02", 28), ("CAM-03", 28)], 58, "41 hari", (35, 61, "20/32", 65), "lokal · HQ", "1,2 GB"),
         ("SMG", "Degraded", [("CAM-01", 26), ("CAM-02", 25), ("CAM-03", 18)], 31, "18 hari", (44, 71, "22/32", 74), "38 ms", "0,6 GB")]
    cards = []
    for code, state, fps, gb, up, (cpu, gpu, ram, temp), sync, bk in S:
        name, col = SITES[code]
        chip = (f'<span class="chip ok" style="height:26px"><span class="dot"></span>{state}</span>' if state == "Healthy"
                else f'<span class="chip warn" style="height:26px">{I("warning", True, 15)}{state}</span>')
        g = (f'<div class="gauge"><div><small>CPU</small><b>{cpu}%</b></div><div><small>GPU</small><b>{gpu}%</b></div>'
             f'<div><small>RAM</small><b>{ram}</b> <small style="display:inline">GB</small></div><div><small>Suhu GPU</small><b>{temp}°C</b></div></div>')
        bars = "".join(f'<div class="fps"><span class="sec">{c}</span><span><i style="width:{100 * f / 30:.0f}%;background:{"#dc2626" if f < 20 else "#16a34a"}"></i></span>'
                       f'<b class="tn" style="text-align:right;color:{"#b42318" if f < 20 else "inherit"}">{f} fps</b></div>' for c, f in fps)
        bars += '<div class="fps"><span class="mut">CAM-04</span><span class="mut" style="font-size:12px">belum dikonfigurasi</span><span></span></div>'
        stor = (f'<div class="row" style="font-size:12.5px"><span class="sec">Storage</span><span class="grow"></span><b class="tn">{gb} GB</b><span class="mut">/ 1 TB</span></div>'
                f'<div class="prog" style="margin:5px 0 3px"><i style="width:{gb / 10:.1f}%;background:{col}"></i></div>'
                f'<div class="mut" style="font-size:11.5px">klip event H.265 + snapshot · proyeksi 12 bulan ±{round(gb / 38 * 365, -1):.0f} GB</div>')
        kv = (f'<div class="kv" style="grid-template-columns:110px 1fr;row-gap:5px;font-size:12.5px"><span>PC server</span><span>uptime {up} · TensorRT</span>'
              f'<span>Backup 02:00</span><span>{st("OK", "#079455")} · {bk}</span><span>Sync ke HQ</span><span>{sync}</span></div>')
        body = f'{g}<div class="sect" style="margin:12px 0 4px">Kecepatan analisa per kamera · target 20–30 fps</div>{bars}<div style="margin-top:10px">{stor}</div><div style="margin-top:10px">{kv}</div>'
        cards.append(f'<div class="card"><div class="ch"><span class="sw" style="background:{col};width:12px;height:12px"></span><h3>{name}</h3><span class="sub">{code}</span>'
                     f'<div class="r">{chip}</div></div><div class="cb">{body}</div></div>')
    days = ["5", "6", "7", "8", "9", "10", "11"]
    ok = f'<span class="d" style="background:#16a34a">{I("check", False, 15)}</span>'
    dots = '<div class="dots"><span></span>' + "".join(f'<span class="mut" style="text-align:center">{d} Des</span>' for d in days) + "</div>"
    for code in SITES:
        dots += f'<div class="dots" style="margin-top:6px"><span>{sitecode(code)}</span>{ok * 7}</div>'
    dots += (f'<div class="kv" style="grid-template-columns:150px 1fr;row-gap:6px;font-size:12.5px;margin-top:12px"><span>Lokasi backup</span><span>disk terpisah di tiap PC server</span>'
             f'<span>Uji restore terakhir</span><span>{st("Berhasil", "#079455")} · 1 Des 2026 · DM1</span><span>Database</span><span>PostgreSQL lokal · 3 site</span>'
             f'<span>Storage total</span><span>153 GB dari 3 TB · klip event hari ini 5</span><span>Retensi klip</span><span>12 bulan, lalu dipindah ke arsip</span></div>')
    bk = card("Backup PostgreSQL · 7 hari", dots, icon="backup")
    models = [("Deteksi & klasifikasi box", "RF-DETR fine-tuned v1.2", "TensorRT FP16"), ("Tracking forklift & palet", "ByteTrack", ""),
              ("ANPR", "plate detector + PaddleOCR v1.1", ""), ("OCR surat jalan", "PaddleOCR lokal", "")]
    ml = "".join(f'<div class="fr"><div>{a}<small>{b}{" · " + c if c else ""}</small></div></div>' for a, b, c in models)
    ev = [("Klasifikasi produk", "99,4%"), ("Counting box", "99,1%"), ("ANPR", "98,2%"), ("OCR surat jalan", "97,6%")]
    evt = "".join(f'<div class="fr"><span>{a}</span><b class="tn">{b}</b></div>' for a, b in ev)
    mod = card("Model AI & akurasi", f'{ml}<div class="sect" style="margin:12px 0 2px">Evaluasi bulanan · Nov 2026 · bersama checker client</div>{evt}'
               f'<div class="mut" style="font-size:12px;margin-top:6px">Retraining terakhir 28 Nov 2026 · evaluasi berikutnya minggu ke-4 Des</div>', icon="model_training")
    tk = [("SMG CAM-03 fps turun ke 18", "dibuat otomatis 13:05 · respon ≤ 2×24 jam kerja", "Open", "#dc2626"),
          ("Retraining model v1.2 (Nov)", "data event Okt–Nov · 3 site", "Selesai", "#079455"),
          ("Uji restore backup bulanan", "1 Des 2026 · DM1", "Selesai", "#079455"),
          ("Evaluasi akurasi Nov", "27 Nov 2026 · bersama checker", "Selesai", "#079455")]
    tks = "".join(f'<div class="exrow"><span class="it {"red" if s_ == "Open" else "green"}">{I("support_agent" if s_ == "Open" else "task_alt", True)}</span>'
                  f'<div class="grow"><div class="t1">{a}</div><div class="t2">{b}</div></div>{st(s_, c)}</div>' for a, b, s_, c in tk)
    cov = [("Monitoring sistem harian", "server, 4 kamera/site, fps, storage"), ("Retraining model", "maks. 1x per bulan"), ("Manage dashboard & database", "backup dicek, uji restore"),
           ("Fixing & debugging", "respon ≤ 2×24 jam hari kerja"), ("Visit on-site", "bila tidak bisa remote")]
    tks += '<div class="sect" style="margin:12px 0 4px">Cakupan layanan (RAB · Paket Hemat)</div>' + "".join(
        f'<div class="row" style="gap:8px;font-size:12.5px;padding:3px 0">{I("check", False, 16, "#079455")}<b style="font-weight:600">{a}</b><span class="mut">· {b}</span></div>' for a, b in cov)
    tkc = card("Managed AI Service", tks, icon="support_agent", sub="monitoring remote harian")
    content = (ph("System Health", "Server, kamera, storage, backup, dan model AI di 3 site · dipantau remote harian oleh Managed AI Service",
                  f'<span class="chip">{I("verified", True, 16, "#079455")}Managed AI Service aktif · 12 bulan</span>' + btn("Buka tiket support", "support_agent", "pri"))
               + f'<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:16px;flex:none">{"".join(cards)}</div>'
               + f'<div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:16px;flex:1;min-height:0">{bk}{mod}{tkc}</div>')
    return app("health", "owner", content)


# ------------------------------------------------------------------ Telegram
def tg_alert_media(w: int = 316) -> str:
    big = f'<div class="big"><img src="../img/ex_cam3.jpg">{ov_side("ex_cam3", w * 1.15, 3, "MK", "57/60", short=True, line_label=False)}</div>'
    sm = "".join(f'<div class="sm"><img src="../img/{n}.jpg"></div>' for n in ("ex_cam2", "ex_cam1"))
    return f'<div class="alb">{big}{sm}</div>'


def tg_exception_msg() -> str:
    cap = ("🚨 <b>EXCEPTION · Palet kurang box</b>\n"
           "📍 Daan Mogot 1 · Dock 01\n🚚 <b>B 9418 UQT</b> · SJ/DM1/2612/0153\n"
           "📦 P3 Minyakita · <b>57/60 (−3 box)</b>\n🕑 11 Des 2026 13:58:41\n👤 PIC: Rina Kusuma (Admin DM1)\n#EX_1211_014")
    return (f'<div class="bub media">{tg_alert_media()}<div class="cap">{cap}<span class="tm">13:58</span></div></div>'
            f'<div class="ik"><span>🔎 Buka di dashboard</span><span>🎬 Klip 10 dtk</span><span class="w">✅ Tandai sudah dilihat</span></div>')


def phone(title_sub: str, msgs: str) -> str:
    return (f'<div class="phone"><div class="screen"><div class="notch"></div><div class="sbar"><span>14:32</span><span>{I("signal_cellular_alt", True, 16)}{I("wifi", True, 16)}{I("battery_full", True, 16)}</span></div>'
            f'<div class="tgh">{I("arrow_back", False, 22, "#3a8ee6")}<span class="ava">{I("smart_toy", True, 22)}</span><div class="grow"><b>Loading Monitor Bot</b><small>{title_sub}</small></div>'
            f'{I("more_vert", False, 22, "#8a96a3")}</div><div class="tgbg">{msgs}</div>'
            f'<div class="tgin"><span class="menu">{I("menu", False, 15)}Menu</span><span class="grow">Pesan</span>{I("attach_file", False, 22)}{I("mic", False, 22)}</div></div></div>')


def p11_telegram_settings() -> str:
    bot = (f'<div class="row" style="gap:12px"><span class="it blue" style="width:44px;height:44px;border-radius:50%">{I("smart_toy", True, 24)}</span>'
           f'<div class="grow"><b style="font-size:15px">Loading Monitor Bot</b><div class="mut" style="font-size:12.5px">@nama_bot_client (contoh) · dijalankan dari server HQ DM2</div></div>'
           f'<span class="chip ok"><span class="dot"></span>Terhubung · uji kirim 14:20</span></div>')
    rec = [("Hendra Wijaya", "chat pribadi · Owner", "Semua notifikasi", True), ("Grup “Loading HQ”", "Owner + 3 admin site", "Laporan harian & system alert", True)]
    rr = "".join(f'<div class="fr"><div class="row" style="gap:10px">{avatar(n.replace("Grup “", "").replace("”", ""), 30)}<div><b style="font-weight:600">{n}</b><small>{d}</small></div></div>'
                 f'<div class="row" style="gap:12px"><span class="sec" style="font-size:12.5px">{w}</span>{tg(on)}</div></div>' for n, d, w, on in rec)
    botc = card("Bot & penerima", f'{bot}<div style="margin-top:10px">{rr}</div>', icon="smart_toy", right=btn("Tambah penerima", "person_add", sm=True))
    rules = [("Palet kurang box", "segera", "3 snapshot + link klip 10 dtk", "High", True),
             ("Produk tidak sesuai SJ", "segera", "snapshot + ringkasan matching", "High", True),
             ("Qty / plat tidak cocok SJ", "segera", "snapshot ANPR + foto SJ", "Medium", True),
             ("Confidence rendah · perlu verifikasi", "ringkas per jam", "snapshot", "Low", True),
             ("Exception di-resolve", "segera", "resolusi + catatan", "—", True),
             ("Laporan harian", "18:00 hari kerja", "Excel + PDF", "—", True),
             ("Rekap mingguan", "Senin 07:30", "PDF", "—", True),
             ("System alert", "segera", "kamera offline · fps < 20 · storage > 80% · backup gagal", "—", True),
             ("Sesi selesai & Sesuai", "—", "—", "—", False)]
    rt = "".join(f'<tr style="{"" if on else "opacity:.5"}"><td><b style="font-weight:600">{a}</b></td><td class="sec">{b}</td><td class="sec" style="max-width:330px"><div class="ell">{c}</div></td>'
                 f'<td>{sev(d) if d in SEV else "<span class=" + chr(34) + "mut" + chr(34) + ">—</span>"}</td><td>{tg(on)}</td></tr>' for a, b, c, d, on in rules)
    rtab = f'<table class="tbl cp"><tr><th>Event</th><th>Kirim</th><th>Lampiran</th><th>Severity</th><th>Aktif</th></tr>{rt}</table>'
    extra = (f'<div class="row" style="gap:10px;margin-top:12px;flex-wrap:wrap"><span class="rule">{I("bedtime")}Jam tenang 22:00–05:00 · kecuali High</span>'
             f'<span class="rule">{I("warehouse")}Site: semua</span><span class="rule">{I("link")}Link dashboard via VPN HQ</span></div>')
    rulc = card("Aturan notifikasi", rtab + extra, icon="tune", style="flex:1;min-height:0", cb_style="padding:6px 10px 14px")
    note = (f'<div class="banner amber" style="flex:none">{I("info", True, 20)}<div><b>Di luar RAB:</b> RAB mencakup notifikasi di dashboard. Telegram butuh akses internet '
            f'dari server HQ ke api.telegram.org. Video tetap di server lokal; yang dikirim hanya snapshot terkompres, ringkasan, dan file laporan.</div></div>')
    left = f'<div class="col" style="gap:16px;min-height:0">{botc}{rulc}{note}</div>'
    prev = (f'<div class="tgbg" style="border-radius:10px;justify-content:flex-start;padding:12px">'
            f'<span class="daysep">Hari ini</span>{tg_exception_msg()}</div>')
    right = card("Preview pesan", prev, icon="preview", sub="exception · High", style="height:100%", cb_style="display:flex;flex-direction:column;flex:1")
    content = (ph("Notifikasi Telegram", "Alert exception dengan snapshot, laporan harian, dan system alert langsung ke Telegram owner",
                  btn("Kirim pesan uji", "send") + btn("Simpan", "save", "pri"))
               + f'<div style="display:grid;grid-template-columns:1fr 420px;gap:16px;flex:1;min-height:0">{left}{right}</div>')
    return app("notif", "owner", content)


def p12_telegram() -> str:
    p1 = phone("bot · Owner HQ", '<span class="daysep">Jumat, 11 Des</span>'
               '<div class="bub">✅ <b>RESOLVED · EX-1211-006</b>\nDaan Mogot 2 · B 9310 PKD\nP5 Merah Putih 58/60 → selisih diterima\n“2 box rusak, retur ke gudang” · Dewi Lestari<span class="tm">13:40</span></div>'
               + tg_exception_msg())
    rep = ("📊 <b>LAPORAN HARIAN LOADING</b>\nKamis, 10 Des 2026 · 3 site\n\n🚚 Truk: <b>27</b> (selesai 27)\n📦 Palet: 196 · box AI 11.757 / SJ 11.760 (−3)\n"
           "✅ Match rate: <b>92,6%</b> (25/27)\n\n<b>Per site</b>\n• DM1 · 9 truk · 8 Sesuai\n• DM2 · 11 truk · 10 Sesuai\n• SMG · 7 truk · 7 Sesuai\n\n"
           "🟢 Minyakita 7.380 · 🔴 Merah Putih 4.377\n⚠️ Exception: 3 (semua resolved)\n🖥️ Sistem: 9/9 kamera aktif · backup OK")
    p2 = phone("bot · Owner HQ", '<span class="daysep">Kamis, 10 Des</span>'
               f'<div class="bub">{rep}<span class="tm">18:00</span></div>'
               f'<div class="bub"><div class="docb"><span class="fi" style="background:#15803d">XLS</span><div><b>Laporan_Harian_2026-12-10.xlsx</b><small>64 KB · 5 sheet</small></div></div><span class="tm">18:00</span></div>'
               f'<div class="bub"><div class="docb"><span class="fi" style="background:#b42318">PDF</span><div><b>Laporan_Harian_2026-12-10.pdf</b><small>212 KB · 4 halaman</small></div></div><span class="tm">18:00</span></div>'
               '<div class="ik"><span class="w">📈 Buka dashboard Reports</span></div>')
    sys_ = ("⚠️ <b>SYSTEM ALERT · Semarang</b>\nCAM-03 (samping kiri) <b>18 fps</b> · di bawah target 20 fps\nCounting tetap jalan, risiko frame terlewat\n"
            "🛠️ Tiket Managed AI Service dibuat otomatis\n(respon ≤ 2×24 jam kerja)")
    ver = ("🟠 <b>PERLU VERIFIKASI · Semarang</b>\n🚚 H 1834 OP · SJ/SMG/2612/0087\nP3 klasifikasi <b>0,71</b> (< 0,85) · strip produk tertutup wrap\nMohon cek visual oleh admin site")
    p3 = phone("bot · Owner HQ", '<span class="daysep">Jumat, 11 Des</span>'
               '<div class="bub">💾 <b>Backup harian OK</b>\nDM1 1,1 GB · DM2 1,2 GB · SMG 0,6 GB<span class="tm">02:04</span></div>'
               f'<div class="bub">{sys_}<span class="tm">13:05</span></div><div class="ik"><span class="w">🩺 Buka System Health</span></div>'
               f'<div class="bub media"><div class="alb"><div class="big" style="height:150px"><img src="../img/smg_cam3.jpg" style="object-position:70% 40%"></div></div>'
               f'<div class="cap">{ver}<span class="tm">14:11</span></div></div><div class="ik"><span>🔎 Buka di dashboard</span><span>👤 Ke Yusuf H.</span></div>')
    caps = [("1", "Alert exception + snapshot", "Begitu matching engine menemukan selisih: album 3 kamera dengan kotak deteksi, detail palet, dan tombol ke dashboard & klip 10 dtk."),
            ("2", "Laporan harian 18:00", "Ringkasan 3 site di badan pesan, file Excel & PDF terlampir. Sama dengan menu Reports → Export."),
            ("3", "System alert & verifikasi", "Kesehatan sistem (fps, kamera, storage, backup) dan kasus confidence rendah yang perlu dicek manusia.")]
    cols = "".join(f'<div class="col" style="align-items:center;gap:18px">{ph_}<div style="width:380px"><div class="row" style="gap:10px">'
                   f'<span class="it blue" style="width:28px;height:28px;font-weight:700;font-size:14px">{n}</span><b style="font-size:16px">{t}</b></div>'
                   f'<p class="sec" style="margin-top:6px;font-size:13.5px">{d}</p></div></div>' for ph_, (n, t, d) in zip((p1, p2, p3), caps))
    body = (f'<div class="slide" style="background:linear-gradient(180deg,#f3f6fb,#fff)"><div><div class="eyebrow">Mockup notifikasi Telegram · Owner HQ Daan Mogot 2</div>'
            f'<h1>Snapshot exception & laporan harian langsung ke HP owner</h1></div>'
            f'<div style="display:flex;justify-content:center;gap:70px;flex:1;min-height:0;align-items:flex-start">{cols}</div></div><div class="wm">{WM} · Telegram: tambahan di luar RAB</div>')
    return doc(body, ".slide{gap:22px;padding:34px 60px 26px}.phone{height:770px}")


# ------------------------------------------------------------------ 00 the feature map: who needs what, and where the RAB lands
def p00_feature_map() -> str:
    RAB = [("F01", "Live monitoring 4 kamera · 20–30 fps", "02"), ("F02", "Klasifikasi Minyakita / Merah Putih", "02 03"),
           ("F03", "Counting box per palet · standar 60", "02 03 09"), ("F04", "Alert & rekam event 10 dtk + snapshot", "04 05"),
           ("F05", "ANPR plat nomor", "02 03"), ("F06", "Input surat jalan + OCR", "03"), ("F07", "Matching engine SJ · ANPR · counting", "03 06"),
           ("F08", "Daftar exception", "04 05"), ("F09", "Riwayat · playback · download", "06"), ("F10", "Laporan harian · export Excel", "07"),
           ("F11", "User management · admin & operator", "08"), ("F12", "Database lokal PostgreSQL · backup harian", "10")]
    OWN = [("space_dashboard", "Multi-Site Overview", "KPI harian 3 site: truk, palet, box, match rate, exception", "F07 F10", True),
           ("videocam", "Live Monitoring semua site", "12 slot kamera dengan overlay AI, pilih site", "F01–F05", False),
           ("report", "Exceptions & approval", "selisih semua site, klip 10 dtk + snapshot, approve resolusi", "F04 F08", False),
           ("history", "Riwayat & playback", "cari plat / tanggal / no. SJ, putar klip, download bukti", "F09", False),
           ("bar_chart", "Reports & export", "laporan harian per site, Excel & PDF, jadwal otomatis", "F10", False),
           ("send", "Notifikasi Telegram", "alert + snapshot, laporan 18:00, system alert", "tambahan", True),
           ("group", "Users & roles", "akun admin & operator di 3 site", "F11", False),
           ("monitor_heart", "System health", "server, fps, storage, backup, akurasi model", "F12 · MS", False)]
    FLD = [("videocam", "Live monitoring dock", "4 kamera site, counter palet realtime, event feed", "F01–F05", "Operator · Admin"),
           ("local_shipping", "Loading session", "sesi terbuka otomatis dari ANPR, progres P1–P12", "F03 F05", "Operator · Admin"),
           ("upload_file", "Upload surat jalan + OCR", "foto/PDF dari HP, cek hasil OCR", "F06", "Operator · Admin"),
           ("compare_arrows", "Matching engine", "SJ vs ANPR vs counting → Sesuai / Selisih", "F07", "Admin"),
           ("task_alt", "Resolve exception", "review klip & snapshot, pilih resolusi, catatan", "F04 F08", "Admin"),
           ("tune", "Kamera, zona & loading rules", "garis hitung, zona, 60 box/palet, threshold", "F02 F03", "Admin"),
           ("history", "Riwayat & laporan site", "riwayat & laporan site sendiri, export Excel", "F09 F10", "Admin"),
           ("group", "Operator site", "tambah / nonaktifkan operator", "F11", "Admin")]
    def item(icon, t, d, codes, extra):
        add = codes == "tambahan"
        return (f'<div class="row" style="gap:12px;align-items:flex-start;padding:9px 0;border-bottom:1px solid var(--hair)">'
                f'<span class="it {"amber" if add else "blue"}">{I(icon, True)}</span><div class="grow"><div style="font-weight:600;font-size:14.5px">{t}'
                f'<span class="code{" add" if add else ""}">{codes}</span>{"<span class=" + chr(34) + "code add" + chr(34) + ">multi-site · tambahan</span>" if extra is True and not add else ""}</div>'
                f'<div class="sec" style="font-size:13px">{d}{" · <b>" + extra + "</b>" if isinstance(extra, str) else ""}</div></div></div>')
    own = "".join(item(*x) for x in OWN)
    fld = "".join(item(*x) for x in FLD)
    def box(t, s_, col, w, h=None):
        return (f'<div style="border:1.5px solid {col};border-radius:12px;background:#fff;padding:10px 12px;width:{w}px;{f"height:{h}px;" if h else ""}box-sizing:border-box">'
                f'<b style="font-size:14px;color:{col}">{t}</b><div class="sec" style="font-size:12px;margin-top:3px;line-height:1.4">{s_}</div></div>')
    sites = "".join(box(f"{SITES[c][0]}", f"{c} · 4 slot kamera<br>PC server AI · DB lokal<br>web: admin & operator", SITE_COL[c], 168, 104) for c in SITES)
    hq_sub = ('dashboard multi-site untuk owner · agregasi 3 site · bot Telegram<br>'
              '<span class="code add" style="margin:5px 0 0">tambahan: sinkron antar-site via VPN</span>')
    dia = (f'<div style="position:relative;height:430px;width:530px">'
           f'<div style="display:flex;gap:13px">{sites}</div>'
           f'<svg width="530" height="430" style="position:absolute;left:0;top:0;overflow:visible">'
           f'<defs><marker id="m" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0L10,5L0,10z" fill="#64748b"/></marker></defs>'
           f'<path d="M84,106 C84,140 180,150 222,176" stroke="#64748b" stroke-width="2" fill="none" marker-end="url(#m)"/>'
           f'<path d="M265,106 L265,174" stroke="#64748b" stroke-width="2" fill="none" marker-end="url(#m)"/>'
           f'<path d="M446,106 C446,140 350,150 308,176" stroke="#64748b" stroke-width="2" fill="none" marker-end="url(#m)"/>'
           f'<path d="M200,276 C170,300 140,312 126,326" stroke="#64748b" stroke-width="2" fill="none" marker-end="url(#m)"/>'
           f'<path d="M330,276 C360,300 390,312 404,326" stroke="#64748b" stroke-width="2" fill="none" marker-end="url(#m)"/></svg>'
           f'<div style="position:absolute;left:274px;top:128px;font-size:11px;color:#64748b">sesi · exception · laporan</div>'
           f'<div style="position:absolute;left:40px;top:180px">{box("HQ · Daan Mogot 2", hq_sub, "#7c3aed", 450, 94)}</div>'
           f'<div style="position:absolute;left:0;top:330px;display:flex;gap:30px">{box("Owner · web", "Overview, Exceptions, Riwayat,<br>Reports, Users, System Health", "#0f172a", 250, 80)}'
           f'{box("Owner · Telegram", "alert + snapshot · laporan 18:00<br>system alert", "#c2410c", 250, 80)}</div></div>')
    flow = [("badge", "ANPR baca plat", "CAM-01 · truk datang", "Sistem", "F05"),
            ("local_shipping", "Sesi loading dibuka", "otomatis per truk", "Sistem", "F03"),
            ("upload_file", "Upload SJ + OCR", "foto HP · verifikasi", "Operator", "F06"),
            ("pallet", "Hitung & kenali palet", "CAM-03 + cek CAM-02", "Sistem", "F02 F03"),
            ("compare_arrows", "Matching", "SJ · ANPR · counting", "Sistem", "F07"),
            ("report", "Selisih → exception", "klip 10 dtk + snapshot", "Sistem", "F04 F08"),
            ("task_alt", "Resolve", "review klip, pilih resolusi", "Admin", "F08"),
            ("summarize", "Laporan & Telegram", "harian 18:00 · export Excel", "Owner", "F10")]
    who = {"Sistem": "slate", "Operator": "cyan", "Admin": "blue", "Owner": "violet"}
    fl = []
    for i, (ic, t, d, w, c) in enumerate(flow):
        fl.append(f'<div style="flex:1;min-width:0;border:1px solid var(--border);border-radius:11px;background:#fff;padding:10px 11px">'
                  f'<div class="row" style="gap:8px"><span class="it blue" style="width:28px;height:28px">{I(ic, True, 17)}</span><span class="mut tn" style="font-size:12px;font-weight:700">{i + 1}</span>'
                  f'<span class="grow"></span>{bd(w, who[w])}</div><div style="font-weight:600;font-size:13.5px;margin-top:7px">{t}</div>'
                  f'<div class="mut" style="font-size:12px">{d}</div><span class="code" style="margin:6px 0 0">{c}</span></div>')
        if i < len(flow) - 1:
            fl.append(I("chevron_right", False, 20, "#94a3b8"))
    flow_html = f'<div><div class="row" style="margin-bottom:8px;gap:10px"><b style="font-size:14px">Alur kerja per truk</b><span class="sec" style="font-size:12.5px">dari truk datang sampai laporan owner</span></div><div class="row" style="gap:6px;align-items:center">{"".join(fl)}</div></div>'
    cov = "".join(f'<div style="border:1px solid var(--border);border-radius:9px;padding:7px 9px;background:#fff"><div class="row" style="gap:6px">'
                  f'<span class="code" style="margin:0">{c}</span><span class="mut" style="font-size:11px;margin-left:auto">hal. {pg}</span></div>'
                  f'<div style="font-size:12px;margin-top:4px;line-height:1.3">{t}</div></div>' for c, t, pg in RAB)
    body = (f'<div class="slide" style="gap:16px"><div><div class="eyebrow">Peta fitur · RAB Software CV Monitoring Loading Palet (Paket Hemat)</div>'
            f'<h1>Owner memantau 3 site dari HQ Daan Mogot 2, tim lapangan bekerja di tiap site</h1>'
            f'<p class="lead">3 titik loading (Daan Mogot 1, Daan Mogot 2, Semarang) masing-masing punya kamera, PC server AI, dan database lokal. Data sesi, exception, dan laporan '
            f'disinkron ke HQ di Daan Mogot 2: owner melihat semua lewat web dan Telegram, admin & operator bekerja di site masing-masing.</p></div>'
            f'<div style="display:grid;grid-template-columns:530px 1fr 1fr;gap:34px;flex:none">{dia}'
            f'<div><div class="row" style="gap:8px;margin-bottom:4px">{bd("OWNER · HQ", "violet", "shield_person")}<span class="sec" style="font-size:13px">yang dibutuhkan owner</span></div>{own}</div>'
            f'<div><div class="row" style="gap:8px;margin-bottom:4px">{bd("LAPANGAN · ADMIN & OPERATOR", "blue", "engineering")}<span class="sec" style="font-size:13px">yang dibutuhkan site</span></div>{fld}</div></div>'
            + flow_html +
            f'<div style="margin-top:auto"><div class="row" style="margin-bottom:8px;gap:10px"><b style="font-size:14px">Cakupan 12 fitur RAB di mockup</b><span class="code add" style="margin:0">tambahan</span>'
            f'<span class="sec" style="font-size:12.5px">= di luar RAB: role Owner & dashboard multi-site, sinkron antar-site, notifikasi Telegram · MS = Managed AI Service (hal. 10)</span></div>'
            f'<div style="display:grid;grid-template-columns:repeat(12,1fr);gap:8px">{cov}</div></div></div><div class="wm">{WM}</div>')
    return doc(body)


# ------------------------------------------------------------------ build
def fetch_icons() -> None:
    """Material Symbols Rounded, only the glyphs the pages use (Apache 2.0), from Google Fonts."""
    for fill, name in ((False, "Line"), (True, "Fill")):
        names = ",".join(sorted(USED[fill]))
        url = ("https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@24,400,"
               f"{int(fill)},0&icon_names={names}&display=block")
        req = urllib.request.Request(url, headers={"User-Agent": "Wget/1.21"})
        css = urllib.request.urlopen(req, timeout=60).read().decode()
        font_url = css.split("url(")[1].split(")")[0]
        data = urllib.request.urlopen(urllib.request.Request(font_url, headers={"User-Agent": "Wget/1.21"}), timeout=60).read()
        (FONTS / f"MaterialSymbolsRounded-{name}.ttf").write_bytes(data)
        print(f"icons {name}: {len(USED[fill])} glyphs, {len(data) // 1024} KB")


PAGES = [
    ("00_peta_fitur", p00_feature_map),
    ("01_owner_overview", p01_overview),
    ("02_live_monitoring", p02_live),
    ("03_loading_session", p03_session),
    ("04_exceptions", p04_exceptions),
    ("05_exception_detail", p05_exception),
    ("06_riwayat_loading", p06_history),
    ("07_reports", p07_reports),
    ("08_users_roles", p08_users),
    ("09_kamera_zona", p09_cameras),
    ("10_system_health", p10_health),
    ("11_notifikasi_telegram", p11_telegram_settings),
    ("12_telegram_owner", p12_telegram),
]


def main(argv: list[str]) -> int:
    HTML.mkdir(exist_ok=True)
    want = [a for a in argv if not a.startswith("--")]
    for slug, fn in PAGES:
        page = fn()                      # every page, so the icon subset covers all of them
        if want and not any(slug.startswith(w) for w in want):
            continue
        (HTML / f"{slug}.html").write_text(page)
        print("html", slug)
    if "--icons" in argv:
        fetch_icons()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
