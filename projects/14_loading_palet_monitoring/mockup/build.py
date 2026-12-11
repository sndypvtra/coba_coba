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


def tag(x: float, y: float, text: str, colour: str, k: float = 1.0, up: bool = True, size: float = 14.0) -> str:
    f = size * k
    w = len(text) * f * 0.62 + f * 1.2
    h = f * 1.8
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
         tag(o["truck"][0], o["truck"][1] + 4 * k, "Truk box · 0,97", BLUE_C, k, up=False)]
    x1, y1, x2, y2 = o["plate"]
    pad = 5 * k
    s.append(rbox((x1 - pad, y1 - pad, x2 + pad, y2 + pad), OK_C, 3 * k))
    s.append(tag(x1 - pad, y1 - pad, f"ANPR {plate_txt} · {conf}", OK_C, k))
    return svg(s)


def ov_rear(name: str, tw: float, filled: int, show: tuple = (), carry: str = "", carry_no: int = 0) -> str:
    """CAM-02: the open rear doors, the pallets that can be seen inside, the pallet going in."""
    o, k = meta(name), _k(tw)
    door = o["door"]
    s = [poly(door, CYAN_C, k, "rgba(8,145,178,.07)", f"{9 * k:.0f} {6 * k:.0f}"),
         tag(door[3][0] + 6 * k, door[3][1] + 4 * k, "Zona muat · pintu belakang", CYAN_C, k, up=False),
         tag(door[3][0] + 6 * k, door[3][1] + 34 * k, f"Terisi {filled}/12 palet", "#0f172a", k, up=False)]
    for b in o["bed"]:
        if b["n"] in show and b["box"]:
            col = OK_C
            s.append(rbox(b["box"], col, 2.2 * k))
            s.append(tag(b["box"][0], b["box"][1], f'P{b["n"]} · {"MK" if b["brand"] == "MK" else "MP"}', col, k, size=12))
    if carry and o.get("load"):
        x1, y1, x2, y2 = o["load"]
        s.append(rbox((x1 + 4, y1, x2, min(y2, 716)), OK_C, 3 * k))
        s.append(tag(x1 + 4, y1, f'P{carry_no} · {"Minyakita" if carry == "MK" else "Merah Putih"} · masuk', OK_C, k))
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
            f'{f"<div class={chr(34)}tl{chr(34)}>{label}</div>" if label else ""}{f"<div class={chr(34)}tr{chr(34)}>{right}</div>" if right else ""}'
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
              f'<small>Daan Mogot 2 · 3 site · 12 slot kamera</small></div>{I("unfold_more", False, 18, "#5f6f86")}</div>')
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
            f'<div class="right">{cams}{sync}<span class="chip">{I("schedule", False, 16)}Kamis, 11 Des 2026 · 14:32</span>'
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
