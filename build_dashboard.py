#!/usr/bin/env python3
"""
build_dashboard.py — Compilador del Dashboard Ejecutivo (Orgánico IG + FB + Meta Ads)
para baslac Brasil.
- Tema claro de alto contraste (fondo blanco)
- Bilingüe nativo: Português (BR) por defecto + botón instantáneo PT / ES
- Exportación a PDF en A4 horizontal en el idioma activo
- 0 dependencias externas (solo librería estándar de Python)
"""

import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.json"
MONTHS_DIR = BASE_DIR / "data" / "months"
NOTES_DIR = BASE_DIR / "data" / "notes"
ASSETS_DIR = BASE_DIR / "assets"
DIST_DIR = BASE_DIR / "dist"


def load_all_data():
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    months = {}
    for p in sorted(MONTHS_DIR.glob("*.json")):
        try:
            obj = json.loads(p.read_text(encoding="utf-8"))
            mkey = obj.get("month") or p.stem
            months[mkey] = obj
        except Exception as e:
            print(f"[WARN] No se pudo leer {p.name}: {e}")

    notes = {}
    if NOTES_DIR.exists():
        for p in sorted(NOTES_DIR.glob("*.json")):
            try:
                obj = json.loads(p.read_text(encoding="utf-8"))
                mkey = obj.get("month") or p.stem
                notes[mkey] = obj
            except Exception as e:
                print(f"[WARN] No se pudo leer nota {p.name}: {e}")

    return {
        "config": cfg,
        "built_at": datetime.now(timezone.utc).isoformat(),
        "month_keys": sorted(months.keys()),
        "months": months,
        "notes": notes,
    }


def copy_assets():
    dst_assets = DIST_DIR / "assets"
    if dst_assets.exists():
        shutil.rmtree(dst_assets)
    if ASSETS_DIR.exists():
        shutil.copytree(ASSETS_DIR, dst_assets)


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>baslac Brasil — Relatório Social Media &amp; Meta Ads | Freehub</title>
  <link rel="icon" type="image/svg+xml" href="assets/favicon.svg" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet" />
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.3/dist/chart.umd.min.js"></script>
  <style>
    :root {
      --bg: #ffffff;
      --bg-elev: #f8fafc;
      --card: #ffffff;
      --border: #e2e8f0;
      --border-strong: #cbd5e1;
      --text: #0f172a;
      --text-body: #1e293b;
      --muted: #475569;
      --dim: #64748b;
      --brand: #0089cf;
      --brand-dark: #00669e;
      --brand-soft: #e0f2fe;
      --ig: #d62976;
      --ig-soft: #fce7f3;
      --fb: #1877f2;
      --fb-soft: #dbeafe;
      --ads: #7c3aed;
      --ads-soft: #ede9fe;
      --pos: #047857;
      --pos-bg: #d1fae5;
      --neg: #be123c;
      --neg-bg: #ffe4e6;
      --warn: #b45309;
      --warn-bg: #fef3c7;
      --radius: 14px;
      --radius-sm: 10px;
      --shadow: 0 1px 3px rgba(15, 23, 42, 0.06), 0 1px 2px rgba(15, 23, 42, 0.04);
      --shadow-md: 0 6px 18px rgba(15, 23, 42, 0.07);
    }

    * { box-sizing: border-box; margin: 0; padding: 0; }
    html { scroll-behavior: smooth; }
    body {
      font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
      -webkit-font-smoothing: antialiased;
    }
    a { color: var(--brand-dark); text-decoration: none; }
    a:hover { text-decoration: underline; }

    /* Header */
    .topbar {
      background: #ffffff;
      border-bottom: 1px solid var(--border);
      padding: 16px 24px;
    }
    .topbar-inner {
      max-width: 1380px;
      margin: 0 auto;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
    }
    .brand-group { display: flex; align-items: center; gap: 14px; }
    .brand-logo-wrap img { height: 40px; width: auto; display: block; }
    .brand-title h1 { font-size: 1.18rem; font-weight: 800; letter-spacing: -0.02em; color: var(--text); }
    .brand-title p { font-size: 0.8rem; color: var(--muted); }
    .header-right {
      display: flex;
      flex-direction: column;
      align-items: flex-end;
      gap: 8px;
    }
    .agency-corner-logo {
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }
    .agency-corner-logo img {
      height: 19px;
      width: auto;
      display: block;
    }
    .status-pills { display: flex; flex-wrap: wrap; gap: 8px; }
    .pill {
      display: inline-flex; align-items: center; gap: 6px;
      padding: 5px 11px; border-radius: 999px;
      font-size: 0.74rem; font-weight: 600;
      border: 1px solid var(--border); background: var(--bg-elev); color: var(--muted);
    }
    .pill .dot { width: 7px; height: 7px; border-radius: 50%; background: var(--dim); }
    .pill.ok { border-color: #a7f3d0; background: #ecfdf5; color: #065f46; }
    .pill.ok .dot { background: #10b981; }
    .pill.partial { border-color: #fde68a; background: #fffbeb; color: #92400e; }
    .pill.partial .dot { background: #f59e0b; }

    .print-meta {
      display: none;
      max-width: 1380px; margin: 10px auto 0; padding: 8px 14px;
      border-radius: 8px; background: #f1f5f9; border: 1px solid #cbd5e1;
      font-size: 0.82rem; font-weight: 600; color: #0f172a;
    }

    /* Sticky Bar */
    .sticky-bar {
      position: sticky; top: 0; z-index: 50;
      background: rgba(255, 255, 255, 0.96); backdrop-filter: blur(10px);
      border-bottom: 1px solid var(--border);
      box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
      padding: 10px 24px;
    }
    .sticky-inner {
      max-width: 1380px; margin: 0 auto;
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px;
    }
    .controls { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
    .ctrl-group {
      display: inline-flex; align-items: center; gap: 7px;
      background: var(--bg-elev); border: 1px solid var(--border-strong);
      border-radius: 10px; padding: 5px 11px; font-size: 0.82rem;
    }
    .ctrl-group label {
      color: var(--muted); font-weight: 700; font-size: 0.72rem;
      text-transform: uppercase; letter-spacing: 0.04em;
    }
    select {
      background: transparent; color: var(--text); border: none;
      font-family: inherit; font-size: 0.84rem; font-weight: 700; outline: none; cursor: pointer;
    }
    select option { background: #ffffff; color: #0f172a; }
    .toggle-btn {
      display: inline-flex; align-items: center; gap: 6px;
      cursor: pointer; user-select: none; font-size: 0.8rem; font-weight: 600; color: var(--text);
    }
    .toggle-btn input { accent-color: var(--brand); width: 15px; height: 15px; cursor: pointer; }
    .period-badge {
      font-size: 0.74rem; color: var(--brand-dark); background: var(--brand-soft);
      border: 1px solid #bae6fd; padding: 5px 10px; border-radius: 8px; font-weight: 700;
    }
    .right-actions { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
    .nav-links { display: flex; flex-wrap: wrap; gap: 3px; }
    .nav-links a {
      font-size: 0.77rem; font-weight: 600; color: var(--muted);
      padding: 6px 9px; border-radius: 8px; border: 1px solid transparent; transition: all 0.15s;
    }
    .nav-links a:hover { color: var(--text); background: #f1f5f9; border-color: var(--border); text-decoration: none; }

    /* Language Switcher */
    .lang-switch {
      display: inline-flex; align-items: center;
      background: #f1f5f9; border: 1px solid var(--border-strong);
      border-radius: 9px; padding: 2px; gap: 2px;
    }
    .lang-btn {
      border: none; background: transparent; color: var(--muted);
      font-family: inherit; font-size: 0.75rem; font-weight: 700;
      padding: 5px 9px; border-radius: 7px; cursor: pointer; transition: all 0.15s;
    }
    .lang-btn.active {
      background: #ffffff; color: var(--text);
      box-shadow: 0 1px 3px rgba(15, 23, 42, 0.12);
    }

    .btn-pdf {
      display: inline-flex; align-items: center; gap: 6px;
      background: var(--brand); color: #ffffff; border: 1px solid var(--brand-dark);
      border-radius: 9px; padding: 7px 13px;
      font-family: inherit; font-size: 0.79rem; font-weight: 700; cursor: pointer;
      box-shadow: 0 2px 6px rgba(0, 137, 207, 0.22); transition: background 0.15s, transform 0.1s;
    }
    .btn-pdf:hover { background: var(--brand-dark); transform: translateY(-1px); }
    .btn-pdf svg { width: 14px; height: 14px; stroke: currentColor; fill: none; stroke-width: 2.2; stroke-linecap: round; stroke-linejoin: round; }

    /* Main */
    .container { max-width: 1380px; margin: 0 auto; padding: 26px 24px 60px; }
    section { margin-bottom: 42px; scroll-margin-top: 78px; }
    .section-head {
      display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between;
      gap: 12px; margin-bottom: 18px; padding-bottom: 12px; border-bottom: 2px solid var(--border);
    }
    .section-title { display: flex; align-items: center; gap: 10px; }
    .section-badge { width: 8px; height: 26px; border-radius: 4px; background: var(--brand); }
    .section-badge.ads { background: linear-gradient(180deg, #7c3aed, #2563eb); }
    .section-badge.ig { background: linear-gradient(180deg, #f58529, #dd2a7b, #8134af); }
    .section-badge.fb { background: var(--fb); }
    .section-badge.geo { background: #059669; }
    .section-badge.strat { background: #d97706; }
    .section-title h2 { font-size: 1.26rem; font-weight: 800; letter-spacing: -0.02em; color: var(--text); }
    .section-sub { font-size: 0.82rem; color: var(--muted); }

    /* Grids & Cards */
    .kpi-grid-4 { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; }
    .kpi-grid-3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
    .grid-2 { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; }
    .grid-3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; }
    .grid-12 { display: grid; grid-template-columns: 7fr 5fr; gap: 16px; }

    .card {
      background: var(--card); border: 1px solid var(--border);
      border-radius: var(--radius); padding: 18px 20px; box-shadow: var(--shadow);
    }
    .card-title {
      font-size: 0.88rem; font-weight: 700; color: var(--text); margin-bottom: 14px;
      display: flex; align-items: center; justify-content: space-between; gap: 8px;
    }
    .card-title span.tag {
      font-size: 0.7rem; font-weight: 700; padding: 3px 8px; border-radius: 6px;
      background: #f1f5f9; border: 1px solid var(--border); color: var(--muted);
    }

    .kpi-card {
      background: var(--card); border: 1px solid var(--border); border-radius: var(--radius);
      padding: 16px 18px; display: flex; flex-direction: column; justify-content: space-between;
      gap: 8px; position: relative; overflow: hidden; box-shadow: var(--shadow);
    }
    .kpi-card::before { content: ''; position: absolute; top: 0; left: 0; right: 0; height: 3.5px; background: var(--brand); }
    .kpi-card.ads::before { background: linear-gradient(90deg, #7c3aed, #2563eb); }
    .kpi-card.ig::before { background: linear-gradient(90deg, #f58529, #dd2a7b, #8134af); }
    .kpi-card.fb::before { background: var(--fb); }
    .kpi-label { font-size: 0.74rem; font-weight: 700; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }
    .kpi-val-row { display: flex; align-items: baseline; justify-content: space-between; gap: 8px; flex-wrap: wrap; }
    .kpi-value { font-size: 1.68rem; font-weight: 800; letter-spacing: -0.03em; color: var(--text); font-variant-numeric: tabular-nums; }
    .kpi-meta { font-size: 0.76rem; color: var(--muted); line-height: 1.38; }
    .delta {
      display: inline-flex; align-items: center; gap: 3px;
      font-size: 0.73rem; font-weight: 700; padding: 2px 8px; border-radius: 999px; font-variant-numeric: tabular-nums;
    }
    .delta.up { color: var(--pos); background: var(--pos-bg); }
    .delta.down { color: var(--neg); background: var(--neg-bg); }
    .delta.flat { color: var(--muted); background: #f1f5f9; }

    /* Breakdown Bars */
    .bar-list { display: flex; flex-direction: column; gap: 11px; }
    .bar-row { display: flex; flex-direction: column; gap: 5px; }
    .bar-meta { display: flex; justify-content: space-between; font-size: 0.81rem; gap: 8px; }
    .bar-name { font-weight: 600; color: var(--text); }
    .bar-num { color: var(--text-body); font-variant-numeric: tabular-nums; font-weight: 700; }
    .bar-track { height: 8px; border-radius: 999px; background: #e2e8f0; overflow: hidden; }
    .bar-fill { height: 100%; border-radius: 999px; background: linear-gradient(90deg, var(--brand), #38bdf8); }
    .bar-fill.ads { background: linear-gradient(90deg, #7c3aed, #6366f1); }
    .bar-fill.ig { background: linear-gradient(90deg, #dd2a7b, #f58529); }
    .bar-fill.fb { background: linear-gradient(90deg, #1877f2, #3b82f6); }
    .bar-fill.em { background: linear-gradient(90deg, #059669, #10b981); }

    .chart-box { position: relative; height: 255px; width: 100%; }
    .chart-box.sm { height: 215px; }

    /* Top Posts Visual Grid */
    .top-posts-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; margin-top: 14px; }
    .post-card {
      background: var(--card); border: 1px solid var(--border); border-radius: var(--radius);
      overflow: hidden; display: flex; flex-direction: column; box-shadow: var(--shadow);
      transition: transform 0.15s, border-color 0.15s, box-shadow 0.15s;
    }
    .post-card:hover { transform: translateY(-2px); border-color: var(--brand); box-shadow: var(--shadow-md); }
    .post-card.low { border-color: #fecdd3; }
    .post-thumb-lg { position: relative; aspect-ratio: 4/3; background: #f1f5f9; overflow: hidden; display: flex; align-items: center; justify-content: center; }
    .post-thumb-lg img { width: 100%; height: 100%; object-fit: cover; display: block; }
    .rank-badge {
      position: absolute; top: 10px; left: 10px; padding: 4px 9px; border-radius: 999px;
      font-size: 0.72rem; font-weight: 800; background: #0f172a; color: #ffffff;
    }
    .rank-badge.gold { background: var(--brand); }
    .rank-badge.low { background: #e11d48; }
    .post-body { padding: 13px 14px; display: flex; flex-direction: column; gap: 8px; flex: 1; }
    .post-date { font-size: 0.73rem; color: var(--muted); font-weight: 600; display: flex; justify-content: space-between; align-items: center; }
    .post-caption { font-size: 0.8rem; color: var(--text-body); display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; min-height: 3.6em; }
    .post-stats { margin-top: auto; padding-top: 8px; border-top: 1px solid var(--border); display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; text-align: center; }
    .post-stats div strong { display: block; font-size: 0.9rem; color: var(--text); font-variant-numeric: tabular-nums; }
    .post-stats div span { font-size: 0.68rem; color: var(--dim); font-weight: 600; text-transform: uppercase; }
    .post-cta {
      margin-top: 8px; display: inline-flex; align-items: center; justify-content: center; gap: 6px;
      width: 100%; padding: 7px 10px; border-radius: 8px;
      background: var(--brand-soft); border: 1px solid #bae6fd; color: var(--brand-dark);
      font-size: 0.76rem; font-weight: 700; transition: background 0.15s, color 0.15s;
    }
    .post-card:hover .post-cta { background: var(--brand); border-color: var(--brand-dark); color: #ffffff; }
    .link-chip {
      display: inline-flex; align-items: center; gap: 4px; padding: 4px 9px; border-radius: 7px;
      background: var(--brand-soft); border: 1px solid #bae6fd; color: var(--brand-dark) !important;
      font-size: 0.73rem; font-weight: 700; white-space: nowrap; text-decoration: none !important;
    }
    .link-chip:hover { background: var(--brand); color: #ffffff !important; }

    /* Tables */
    .table-wrap { overflow-x: auto; margin-top: 10px; }
    table { width: 100%; border-collapse: collapse; font-size: 0.81rem; }
    th {
      text-align: left; padding: 10px 10px; font-size: 0.71rem; font-weight: 700;
      text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted);
      background: #f8fafc; border-bottom: 1.5px solid var(--border); white-space: nowrap;
    }
    td { padding: 10px 10px; border-bottom: 1px solid var(--border); vertical-align: middle; color: var(--text-body); font-variant-numeric: tabular-nums; }
    tr:hover td { background: #f8fafc; }
    th.num, td.num { text-align: right; }
    .cell-post { display: flex; align-items: center; gap: 11px; min-width: 220px; max-width: 380px; }
    .thumb-sm { width: 44px; height: 44px; border-radius: 8px; object-fit: cover; flex-shrink: 0; border: 1px solid var(--border); background: #f1f5f9; }
    .thumb-fallback {
      width: 44px; height: 44px; border-radius: 8px; flex-shrink: 0;
      display: inline-flex; align-items: center; justify-content: center;
      font-size: 0.65rem; font-weight: 800; color: var(--brand-dark);
      background: var(--brand-soft); border: 1px solid #bae6fd; text-transform: uppercase;
    }
    .thumb-fallback.lg { width: 100%; height: 100%; border-radius: 0; font-size: 0.85rem; }
    .cap-text { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; color: var(--text); font-weight: 500; font-size: 0.8rem; }
    .type-chip {
      display: inline-block; padding: 2px 7px; border-radius: 6px; font-size: 0.69rem; font-weight: 700;
      background: #f1f5f9; color: #334155; border: 1px solid var(--border); text-transform: uppercase;
    }
    .type-chip.reel { background: var(--ig-soft); color: #be185d; border-color: #fbcfe8; }
    .type-chip.album { background: var(--brand-soft); color: var(--brand-dark); border-color: #bae6fd; }
    .type-chip.video { background: #ede9fe; color: #6d28d9; border-color: #ddd6fe; }

    /* Collab & Story Hero */
    .story-hero {
      display: grid; grid-template-columns: 150px 1fr; gap: 18px; align-items: center;
      background: linear-gradient(135deg, #fdf2f8, #f0f9ff);
      border: 1px solid #fbcfe8; border-radius: var(--radius);
      padding: 16px; margin-bottom: 16px; box-shadow: var(--shadow);
    }
    .collab-hero {
      display: grid; grid-template-columns: 140px 1fr; gap: 18px; align-items: center;
      background: linear-gradient(135deg, #f0f9ff, #ecfdf5);
      border: 1px solid #bae6fd; border-radius: var(--radius);
      padding: 16px; margin-top: 16px; box-shadow: var(--shadow);
    }
    .story-hero-img { width: 150px; height: 210px; border-radius: 12px; overflow: hidden; border: 1px solid var(--border-strong); background: #f1f5f9; }
    .collab-hero-img { width: 140px; height: 175px; border-radius: 12px; overflow: hidden; border: 1px solid var(--border-strong); background: #f1f5f9; }
    .story-hero-img img, .collab-hero-img img { width: 100%; height: 100%; object-fit: cover; display: block; }
    .story-strip { display: grid; grid-template-columns: repeat(auto-fill, minmax(92px, 1fr)); gap: 10px; margin-top: 12px; }
    .story-tile { background: var(--bg-elev); border: 1px solid var(--border); border-radius: 10px; overflow: hidden; text-align: center; }
    .story-tile-media { aspect-ratio: 9/14; background: #f1f5f9; overflow: hidden; }
    .story-tile-media img { width: 100%; height: 100%; object-fit: cover; display: block; }
    .story-tile-foot { padding: 5px 4px; font-size: 0.68rem; color: var(--muted); }

    /* Conclusions */
    .headline-banner {
      background: linear-gradient(135deg, #f0f9ff, #ecfdf5);
      border: 1px solid #bae6fd; border-left: 5px solid var(--brand);
      border-radius: var(--radius); padding: 18px 22px; margin-bottom: 18px;
    }
    .headline-banner .eyebrow { font-size: 0.72rem; font-weight: 800; text-transform: uppercase; letter-spacing: 0.08em; color: var(--brand-dark); margin-bottom: 4px; }
    .headline-banner h3 { font-size: 1.1rem; font-weight: 800; color: var(--text); line-height: 1.35; }
    .summary-card h4 { font-size: 0.93rem; font-weight: 700; color: var(--text); margin-bottom: 8px; }
    .summary-card p { font-size: 0.83rem; color: var(--text-body); line-height: 1.55; }
    .bullet-list { list-style: none; display: flex; flex-direction: column; gap: 10px; }
    .bullet-list li { font-size: 0.83rem; color: var(--text-body); padding-left: 16px; position: relative; line-height: 1.5; }
    .bullet-list li::before { content: '▸'; position: absolute; left: 0; color: var(--brand); font-weight: 700; }
    .action-card { background: var(--bg-elev); border: 1px solid var(--border); border-radius: var(--radius-sm); padding: 15px 16px; display: flex; flex-direction: column; gap: 7px; }
    .prio { display: inline-block; width: fit-content; font-size: 0.68rem; font-weight: 800; text-transform: uppercase; letter-spacing: 0.05em; padding: 2px 8px; border-radius: 999px; }
    .prio.alta { background: #ffe4e6; color: #be123c; border: 1px solid #fecdd3; }
    .prio.media { background: #e0f2fe; color: #0369a1; border: 1px solid #bae6fd; }
    .action-card h4 { font-size: 0.9rem; font-weight: 700; color: var(--text); }
    .action-card p { font-size: 0.82rem; color: var(--muted); line-height: 1.5; }

    .empty-box { padding: 22px; text-align: center; color: var(--muted); font-size: 0.84rem; border: 1px dashed var(--border-strong); border-radius: var(--radius-sm); background: var(--bg-elev); }

    footer { border-top: 1px solid var(--border); background: var(--bg-elev); padding: 24px 24px; }
    .footer-inner { max-width: 1380px; margin: 0 auto; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 16px; }
    .footer-agency { display: flex; align-items: center; gap: 12px; font-size: 0.82rem; font-weight: 600; color: var(--muted); }
    .footer-agency img { height: 24px; width: auto; display: block; }
    .footer-note { font-size: 0.77rem; color: var(--dim); }

    @media (max-width: 1120px) {
      .kpi-grid-4, .top-posts-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .grid-12, .grid-2, .grid-3, .kpi-grid-3 { grid-template-columns: 1fr; }
    }
    @media (max-width: 640px) {
      .kpi-grid-4, .top-posts-grid { grid-template-columns: 1fr; }
      .story-hero, .collab-hero { grid-template-columns: 1fr; }
      .story-hero-img, .collab-hero-img { width: 100%; height: 220px; }
      .topbar, .sticky-bar, .container { padding-left: 14px; padding-right: 14px; }
    }

    @page { size: A4 landscape; margin: 10mm; }
    @media print {
      * { -webkit-print-color-adjust: exact !important; print-color-adjust: exact !important; }
      body { background: #ffffff !important; color: #0f172a !important; font-size: 11px; }
      .sticky-bar, .no-print { display: none !important; }
      .print-meta { display: block !important; }
      .topbar { padding: 8px 0 12px !important; border-bottom: 2px solid #cbd5e1 !important; }
      .container { max-width: 100% !important; padding: 14px 0 10px !important; }
      section { margin-bottom: 20px !important; }
      #meta-ads, #instagram, #historias, #facebook, #audiencia, #conclusiones { page-break-before: always; break-before: page; }
      .card, .kpi-card, .post-card, .story-hero, .collab-hero, .action-card, .headline-banner, tr {
        break-inside: avoid !important; page-break-inside: avoid !important; box-shadow: none !important;
      }
      .kpi-grid-4 { grid-template-columns: repeat(4, minmax(0, 1fr)) !important; gap: 10px !important; }
      .kpi-grid-3 { grid-template-columns: repeat(3, minmax(0, 1fr)) !important; gap: 10px !important; }
      .top-posts-grid { grid-template-columns: repeat(4, minmax(0, 1fr)) !important; gap: 10px !important; }
      .grid-3 { grid-template-columns: repeat(3, minmax(0, 1fr)) !important; gap: 10px !important; }
      .grid-2 { grid-template-columns: repeat(2, minmax(0, 1fr)) !important; gap: 12px !important; }
      .grid-12 { grid-template-columns: 7fr 5fr !important; gap: 12px !important; }
      .chart-box { height: 200px !important; }
      .chart-box.sm { height: 175px !important; }
      footer { margin-top: 14px; padding: 12px 0 !important; background: #ffffff !important; }
      a { color: #00669e !important; text-decoration: none !important; }
      .post-cta, .link-chip { color: #00669e !important; background: #e0f2fe !important; border-color: #bae6fd !important; }
    }
  </style>
</head>
<body>

  <header class="topbar">
    <div class="topbar-inner">
      <div class="brand-group">
        <div class="brand-logo-wrap">
          <img src="assets/baslac-logo.png" alt="baslac" />
        </div>
        <div class="brand-title">
          <h1 id="hdrTitle">baslac Brasil · Relatório Social Media &amp; Meta Ads</h1>
          <p id="hdrSub">Instagram (@baslac.brasil) · Facebook (@baslacbrasil) · Meta Ads · Cortes Mensais Comparativos</p>
        </div>
      </div>
      <div class="header-right">
        <div class="agency-corner-logo" title="Freehub">
          <img src="assets/freehub-logo-color.png" alt="Freehub" />
        </div>
        <div class="status-pills" id="statusPills"></div>
      </div>
    </div>
    <div class="print-meta" id="printMeta">—</div>
  </header>

  <div class="sticky-bar">
    <div class="sticky-inner">
      <div class="controls">
        <div class="ctrl-group">
          <label for="monthSelect" id="lblMonth">Mês</label>
          <select id="monthSelect"></select>
        </div>
        <div class="ctrl-group">
          <label class="toggle-btn">
            <input type="checkbox" id="compareToggle" checked />
            <span id="lblCompare">Comparar vs.</span>
          </label>
          <select id="compareSelect"></select>
        </div>
        <span class="period-badge" id="periodBadge">—</span>
      </div>
      <div class="right-actions">
        <nav class="nav-links" id="navLinks"></nav>
        <div class="lang-switch no-print" role="group" aria-label="Idioma">
          <button type="button" class="lang-btn active" id="btnLangPt" data-lang="pt">🇧🇷 PT</button>
          <button type="button" class="lang-btn" id="btnLangEs" data-lang="es">🇪🇸 ES</button>
        </div>
        <button type="button" class="btn-pdf no-print" id="btnDownloadPdf">
          <svg viewBox="0 0 24 24"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
          <span id="lblPdfBtn">Baixar PDF</span>
        </button>
      </div>
    </div>
  </div>

  <main class="container">

    <!-- 1. RESUMO GLOBAL -->
    <section id="resumen">
      <div class="section-head">
        <div class="section-title">
          <div class="section-badge"></div>
          <div>
            <h2 id="tResumen">Panorama Geral (Orgânico + Meta Ads)</h2>
            <p class="section-sub" id="resumenSub">—</p>
          </div>
        </div>
      </div>
      <div class="kpi-grid-4" id="blendedKpis"></div>
      <div class="card" style="margin-top:16px;">
        <div class="card-title">
          <span id="tMonthlyTrend">Evolução Mensal — Visualizações Orgânicas, Impressões Ads e Interações</span>
          <span class="tag" id="monthsCountTag">—</span>
        </div>
        <div class="chart-box sm"><canvas id="chartMonthlyTrend"></canvas></div>
      </div>
    </section>

    <!-- 2. META ADS -->
    <section id="meta-ads">
      <div class="section-head">
        <div class="section-title">
          <div class="section-badge ads"></div>
          <div>
            <h2 id="tMetaAds">Meta Ads · Mídia Paga baslac Brasil</h2>
            <p class="section-sub" id="metaAdsSub">—</p>
          </div>
        </div>
      </div>
      <div class="kpi-grid-4" id="adsKpis"></div>

      <div class="grid-12" style="margin-top:16px;">
        <div class="card">
          <div class="card-title"><span id="tAdsDaily">Evolução Diária — Investimento vs. Cliques no Link</span><span class="tag">Meta Ads API</span></div>
          <div class="chart-box"><canvas id="chartAdsDaily"></canvas></div>
        </div>
        <div class="card">
          <div class="card-title"><span id="tAdsPlat">Distribuição por Plataforma &amp; Estado</span><span class="tag" id="adsGeoTag">Brasil</span></div>
          <div id="adsPlatList" class="bar-list" style="margin-bottom:16px;"></div>
          <div style="font-size:0.74rem;font-weight:700;color:var(--muted);text-transform:uppercase;margin-bottom:8px;" id="tAdsRegions">Investimento e Cliques por Estado</div>
          <div id="adsRegionList" class="bar-list"></div>
        </div>
      </div>

      <div class="grid-2" style="margin-top:16px;">
        <div class="card">
          <div class="card-title"><span id="tAdsAge">Desempenho por Faixa Etária (Impressões e Cliques)</span><span class="tag">Meta Ads</span></div>
          <div class="chart-box sm"><canvas id="chartAdsAge"></canvas></div>
        </div>
        <div class="card">
          <div class="card-title"><span id="tAdsCamps">Campanhas Ativas no Período</span><span class="tag" id="adsCampCountTag">—</span></div>
          <div class="table-wrap" id="adsCampaignsTable"></div>
        </div>
      </div>

      <div class="card" style="margin-top:16px;">
        <div class="card-title"><span id="tAdsCreatives">Anúncios e Criativos do Período</span><span class="tag" id="adsCountTag">—</span></div>
        <div class="table-wrap" id="adsTable"></div>
      </div>
    </section>

    <!-- 3. INSTAGRAM ORGÂNICO -->
    <section id="instagram">
      <div class="section-head">
        <div class="section-title">
          <div class="section-badge ig"></div>
          <div>
            <h2 id="tIg">Instagram Orgânico · @baslac.brasil</h2>
            <p class="section-sub" id="tIgSub">Métricas oficiais Meta Graph API do 1º ao último dia do mês</p>
          </div>
        </div>
      </div>

      <div class="kpi-grid-4" id="igKpis"></div>

      <div class="grid-3" style="margin-top:16px;">
        <div class="card">
          <div class="card-title"><span id="tIgViewsType">Visualizações por Tipo de Conteúdo</span><span class="tag">IG API</span></div>
          <div id="igViewsByType" class="bar-list"></div>
        </div>
        <div class="card">
          <div class="card-title"><span id="tIgFollowType">Seguidores vs. Não Seguidores (Views)</span><span class="tag" id="tDiscovery">Descoberta</span></div>
          <div class="chart-box sm"><canvas id="chartIgFollowType"></canvas></div>
        </div>
        <div class="card">
          <div class="card-title"><span id="tIgInter">Detalhamento de Interações</span><span class="tag" id="tActions">Ações</span></div>
          <div id="igInteractionsBreakdown" class="bar-list"></div>
        </div>
      </div>

      <div class="card" style="margin-top:16px;">
        <div class="card-title">
          <span id="tIgDaily">Evolução Diária de Alcance no Instagram</span>
          <span class="tag" id="tDayByDay">Dia a dia</span>
        </div>
        <div class="chart-box sm"><canvas id="chartIgDaily"></canvas></div>
      </div>

      <div id="igCollabsBox"></div>

      <div style="margin-top:22px;">
        <div class="card-title" style="margin-bottom:4px;">
          <span id="tIgTop">Top 3 Melhores Publicações Próprias &amp; Menor Alcance</span>
          <span class="tag" id="tClickIg">Clique para abrir no Instagram</span>
        </div>
        <div class="top-posts-grid" id="igTopPosts"></div>
      </div>

      <div class="card" style="margin-top:16px;">
        <div class="card-title">
          <span id="tIgTable">Ranking Completo de Publicações e Reels Próprios</span>
          <span class="tag" id="igPostsCountTag">—</span>
        </div>
        <div class="table-wrap" id="igPostsTable"></div>
      </div>
    </section>

    <!-- 3B. STORIES IG -->
    <section id="historias">
      <div class="section-head">
        <div class="section-title">
          <div class="section-badge ig"></div>
          <div>
            <h2 id="tStories">Stories do Instagram</h2>
            <p class="section-sub" id="tStoriesSub">Ranking individual, retenção e destaque do mês (Metricool CSV + totais API)</p>
          </div>
        </div>
      </div>
      <div id="igStoriesContainer"></div>
    </section>

    <!-- 4. FACEBOOK ORGÂNICO -->
    <section id="facebook">
      <div class="section-head">
        <div class="section-title">
          <div class="section-badge fb"></div>
          <div>
            <h2 id="tFb">Facebook Orgânico · baslac Brasil (@baslacbrasil)</h2>
            <p class="section-sub" id="tFbSub">Insights oficiais da Página Brasil + ranking de posts e Reels</p>
          </div>
        </div>
      </div>

      <div class="kpi-grid-3" id="fbKpis"></div>

      <div class="grid-12" style="margin-top:16px;">
        <div class="card">
          <div class="card-title"><span id="tFbDaily">Evolução Diária — Visualizações e Alcance FB</span><span class="tag">Meta API</span></div>
          <div class="chart-box"><canvas id="chartFbDaily"></canvas></div>
        </div>
        <div class="card">
          <div class="card-title"><span id="tFbFol">Curva Diária de Seguidores FB Brasil</span><span class="tag" id="tExactDay">Exato por dia</span></div>
          <div class="chart-box"><canvas id="chartFbFollowers"></canvas></div>
        </div>
      </div>

      <div class="card" style="margin-top:16px;" id="fbReelsCard">
        <div class="card-title"><span id="tFbReels">Reels no Facebook</span><span class="tag" id="fbReelsTag">—</span></div>
        <div class="table-wrap" id="fbReelsTable"></div>
      </div>

      <div class="card" style="margin-top:16px;" id="fbPostsCard">
        <div class="card-title"><span id="tFbPosts">Ranking de Publicações no Facebook</span><span class="tag" id="fbPostsTag">—</span></div>
        <div class="table-wrap" id="fbPostsTable"></div>
      </div>

      <div class="card" style="margin-top:16px;" id="fbStoriesCard">
        <div class="card-title"><span id="tFbStories">Stories Publicados no Facebook</span><span class="tag" id="fbStoriesTag">—</span></div>
        <div id="fbStoriesStrip"></div>
      </div>
    </section>

    <!-- 5. AUDIÊNCIA BRASIL -->
    <section id="audiencia">
      <div class="section-head">
        <div class="section-title">
          <div class="section-badge geo"></div>
          <div>
            <h2 id="tGeo">Audiência &amp; Presença Brasil</h2>
            <p class="section-sub" id="tGeoSub">Distribuição demográfica e geográfica oficial no Instagram e Facebook</p>
          </div>
        </div>
      </div>

      <div class="grid-2">
        <div class="card">
          <div class="card-title"><span id="tIgGender">Instagram · Gênero dos Seguidores</span><span class="tag">IG API</span></div>
          <div class="chart-box sm"><canvas id="chartIgGender"></canvas></div>
        </div>
        <div class="card">
          <div class="card-title"><span id="tIgAge">Instagram · Faixa Etária</span><span class="tag">IG API</span></div>
          <div class="chart-box sm"><canvas id="chartIgAge"></canvas></div>
        </div>
      </div>

      <div class="grid-2" style="margin-top:16px;">
        <div class="card">
          <div class="card-title"><span id="tIgGeo">Instagram · Top Países e Cidades</span><span class="tag">Brasil</span></div>
          <div class="grid-2" id="igGeoLists"></div>
        </div>
        <div class="card">
          <div class="card-title"><span id="tFbGeo">Facebook · Top Países e Cidades</span><span class="tag">Brasil</span></div>
          <div class="grid-2" id="fbGeoLists"></div>
        </div>
      </div>
    </section>

    <!-- 6. CONCLUSÕES E PASSOS ESTRATÉGICOS -->
    <section id="conclusiones">
      <div class="section-head">
        <div class="section-title">
          <div class="section-badge strat"></div>
          <div>
            <h2 id="tConc">Conclusões Executivas &amp; Próximos Passos</h2>
            <p class="section-sub" id="tConcSub">Leitura qualitativa e plano de ação do mês selecionado</p>
          </div>
        </div>
      </div>
      <div id="notesContainer"></div>
    </section>

  </main>

  <footer>
    <div class="footer-inner">
      <div class="footer-agency">
        <span id="lblDevBy">Desenvolvido por</span>
        <img src="assets/freehub-logo-color.png" alt="Freehub" />
      </div>
      <div class="footer-note" id="footerNote">—</div>
    </div>
  </footer>

  <script>
    const DATA = __DASHBOARD_JSON__;
    let LANG = 'pt';
    const charts = {};

    const AXIS_TEXT = '#475569';
    const GRID_COLOR = 'rgba(15, 23, 42, 0.08)';
    const LEGEND_COLOR = '#1e293b';

    const I18N = {
      pt: {
        locale: 'pt-BR',
        docTitle: 'baslac Brasil — Relatório Social Media & Meta Ads | Freehub',
        pdfPrefix: 'Relatório baslac Brasil',
        hdrTitle: 'baslac Brasil · Relatório Social Media & Meta Ads',
        hdrSub: 'Instagram (@baslac.brasil) · Facebook (@baslacbrasil) · Meta Ads · Cortes Mensais Comparativos',
        lblMonth: 'Mês',
        lblCompare: 'Comparar vs.',
        lblPdfBtn: 'Baixar PDF',
        nav: [
          ['#resumen', 'Resumo'], ['#meta-ads', 'Meta Ads'], ['#instagram', 'Instagram'],
          ['#historias', 'Stories'], ['#facebook', 'Facebook'], ['#audiencia', 'Audiência'], ['#conclusiones', 'Conclusões']
        ],
        months: {'01':'Janeiro','02':'Fevereiro','03':'Março','04':'Abril','05':'Maio','06':'Junho','07':'Julho','08':'Agosto','09':'Setembro','10':'Outubro','11':'Novembro','12':'Dezembro'},
        countries: {BR:'Brasil',AR:'Argentina',CO:'Colômbia',PE:'Peru',MX:'México',VE:'Venezuela',CL:'Chile',US:'Estados Unidos',PT:'Portugal',ES:'Espanha',UY:'Uruguai',PY:'Paraguai',BO:'Bolívia',EC:'Equador',DE:'Alemanha',IT:'Itália',FR:'França',GB:'Reino Unido',CA:'Canadá',AO:'Angola',MZ:'Moçambique'},
        products: {REEL:'Reels', STORY:'Stories', POST:'Posts estáticos', CAROUSEL_CONTAINER:'Carrosséis', AD:'Anúncios (Ads)', IGTV:'Vídeos'},
        genders: {M:'Homens', F:'Mulheres', U:'Não especificado'},
        tResumen: 'Panorama Geral (Orgânico + Meta Ads)',
        tMonthlyTrend: 'Evolução Mensal — Visualizações Orgânicas, Impressões Ads e Interações',
        tMetaAds: 'Meta Ads · Mídia Paga baslac Brasil',
        tAdsDaily: 'Evolução Diária — Investimento vs. Cliques no Link',
        tAdsPlat: 'Distribuição por Plataforma & Estado',
        tAdsRegions: 'Investimento e Cliques por Estado',
        tAdsAge: 'Desempenho por Faixa Etária (Impressões e Cliques)',
        tAdsCamps: 'Campanhas Ativas no Período',
        tAdsCreatives: 'Anúncios e Criativos do Período',
        tIg: 'Instagram Orgânico · @baslac.brasil',
        tIgSub: 'Métricas oficiais Meta Graph API do 1º ao último dia do mês',
        tIgViewsType: 'Visualizações por Tipo de Conteúdo',
        tIgFollowType: 'Seguidores vs. Não Seguidores (Views)',
        tDiscovery: 'Descoberta',
        tIgInter: 'Detalhamento de Interações',
        tActions: 'Ações',
        tIgDaily: 'Evolução Diária de Alcance no Instagram',
        tDayByDay: 'Dia a dia',
        tIgTop: 'Top 3 Melhores Publicações Próprias & Menor Alcance',
        tClickIg: 'Clique para abrir no Instagram',
        openIgCta: 'Abrir publicação no Instagram ↗',
        openLink: 'Abrir ↗',
        linkCol: 'Link',
        tIgTable: 'Ranking Completo de Publicações e Reels Próprios',
        tStories: 'Stories do Instagram',
        tStoriesSub: 'Ranking individual, retenção e destaque do mês (Metricool CSV + totais API)',
        tFb: 'Facebook Orgânico · baslac Brasil (@baslacbrasil)',
        tFbSub: 'Insights oficiais da Página Brasil + ranking de posts e Reels',
        tFbDaily: 'Evolução Diária — Visualizações e Alcance FB',
        tFbFol: 'Curva Diária de Seguidores FB Brasil',
        tExactDay: 'Exato por dia',
        tFbReels: 'Reels no Facebook',
        tFbPosts: 'Ranking de Publicações no Facebook',
        tFbStories: 'Stories Publicados no Facebook',
        tGeo: 'Audiência & Presença Brasil',
        tGeoSub: 'Distribuição demográfica e geográfica oficial no Instagram e Facebook',
        tIgGender: 'Instagram · Gênero dos Seguidores',
        tIgAge: 'Instagram · Faixa Etária',
        tIgGeo: 'Instagram · Top Países e Cidades',
        tFbGeo: 'Facebook · Top Países e Cidades',
        tConc: 'Conclusões Executivas & Próximos Passos',
        tConcSub: 'Leitura qualitativa e plano de ação do mês selecionado',
        lblDevBy: 'Desenvolvido por',
        periodOf: 'Período do relatório',
        comparedTo: 'Comparado contra',
        to: 'a',
        monthsLoaded: (n) => `${n} ${n === 1 ? 'mês carregado' : 'meses carregados'}`,
        noData: 'Sem dados disponíveis para este período.',
        topCountries: 'Top Países',
        topCities: 'Top Cidades',
        views: 'Visualizações',
        impressions: 'Impressões',
        reach: 'Alcance',
        interactions: 'Interações',
        followers: 'Seguidores',
        nonFollowers: 'Não Seguidores',
        clicks: 'Cliques',
        linkClicks: 'Cliques no Link',
        spend: 'Investimento',
        lowestBadge: 'MENOR ALCANCE',
        storyBest: '★ Story com Maior Alcance do Mês',
        collabBadge: '★ Destaque em Colaboração (Collab)',
        retention: 'Retenção',
        replies: 'Respostas',
        tapsBack: 'Toques atrás',
        tapsFwd: 'Avanços',
        exits: 'Saídas',
        publishedOn: 'Publicado em',
        format: 'Formato',
        date: 'Data',
        post: 'Publicação',
        likes: 'Curtidas',
        comments: 'Com.',
        saves: 'Salvos',
        shares: 'Comp.',
        avgWatch: 'Tempo méd.',
        campaign: 'Campanha',
        objective: 'Objetivo',
        ad: 'Anúncio',
        adset: 'Conjunto',
        execEyebrow: 'Síntese Executiva',
        readIg: 'Leitura Instagram',
        readFb: 'Leitura Facebook',
        readAds: 'Leitura Meta Ads',
        planTitle: 'Próximos Passos Estratégicos Recomendados',
        planTag: 'Plano de Ação',
        prioLabel: 'Prioridade',
        prioAlta: 'Alta',
        prioMedia: 'Média',
        builtAt: 'Compilado em',
        footerSrc: 'Fonte: Meta Graph API + Meta Marketing API + Metricool CSV',
        noCsvStories: (m) => `Resumo consolidado de Stories de ${m} (Meta Graph API):`,
        noCsvFbPosts: (m) => `Em ${m} são exibidos os indicadores globais oficiais da página de Facebook (Meta API).`,
        noCsvFbReels: (m) => `Resumo consolidado de página disponível nos indicadores acima para ${m}.`,
        noCsvFbStories: (m) => `Arquivo visual de Stories disponível nos períodos com captura individual.`,
        noOwnPosts: (m) => `Em ${m}, a atividade orgânica do Instagram concentrou-se em Stories e campanhas ativas.`,
        noAds: (m) => `Período sem campanhas ativas nesta conta (${m}).`,
        pillIg: 'IG Orgânico (API)',
        pillFb: 'FB Orgânico (API)',
        pillAds: 'Meta Ads (API)',
        pillCsv: (n) => `Cobertura estendida (${n} fontes)`,
        organicLbl: 'Orgânico',
        totalsLbl: 'totais',
        perDay: '/ dia',
        postEngLbl: 'Engajamento em anúncios',
        pageViewsLbl: 'Visitas diretas à página',
        profileTrafficLbl: 'Visitas ao perfil @baslac.brasil',
        bioClicksLbl: 'Cliques na bio',
        piecesLbl: 'peças',
        activeMonthLbl: 'Stories & Ads',
        activeMonthSub: 'Presença ativa em Stories e mídia paga',
        adsSubClean: (cur) => `Campanhas ativas baslac Brasil · Moeda: ${cur}`,
        blended: ['Alcance & Impressões Combinadas', 'Investimento Meta Ads', 'Interações Orgânicas (IG + FB)', 'Comunidade Brasil Ativa'],
        adsKpis: ['Investimento Total', 'Impressões', 'Pessoas Alcançadas', 'Frequência Média', 'Cliques no Link', 'CTR de Link', 'CPC de Link', 'CPM (Custo por Mil)'],
        igKpis: ['Visualizações IG', 'Alcance Total IG', 'Interações Totais', 'Crescimento Líquido', 'Contas com Interação', 'Visitas ao Perfil', 'Engajamento Posts', 'Volume Publicado'],
        fbKpis: ['Seguidores FB Brasil', 'Visualizações FB', 'Alcance Médio Diário', 'Interações Totais FB', 'Reações Totais', 'Visitas à Página'],
        storyKpis: ['Stories Publicados', 'Impressões em Stories', 'Retenção Média', 'Respostas Recebidas'],
      },
      es: {
        locale: 'es-AR',
        docTitle: 'baslac Brasil — Reporte Social Media & Meta Ads | Freehub',
        pdfPrefix: 'Reporte baslac Brasil',
        hdrTitle: 'baslac Brasil · Reporte Social Media & Meta Ads',
        hdrSub: 'Instagram (@baslac.brasil) · Facebook (@baslacbrasil) · Meta Ads · Cortes Mensuales Comparativos',
        lblMonth: 'Mes',
        lblCompare: 'Comparar vs.',
        lblPdfBtn: 'Descargar PDF',
        nav: [
          ['#resumen', 'Resumen'], ['#meta-ads', 'Meta Ads'], ['#instagram', 'Instagram'],
          ['#historias', 'Historias'], ['#facebook', 'Facebook'], ['#audiencia', 'Audiencia'], ['#conclusiones', 'Conclusiones']
        ],
        months: {'01':'Enero','02':'Febrero','03':'Marzo','04':'Abril','05':'Mayo','06':'Junio','07':'Julio','08':'Agosto','09':'Septiembre','10':'Octubre','11':'Noviembre','12':'Diciembre'},
        countries: {BR:'Brasil',AR:'Argentina',CO:'Colombia',PE:'Perú',MX:'México',VE:'Venezuela',CL:'Chile',US:'Estados Unidos',PT:'Portugal',ES:'España',UY:'Uruguay',PY:'Paraguay',BO:'Bolivia',EC:'Ecuador',DE:'Alemania',IT:'Italia',FR:'Francia',GB:'Reino Unido',CA:'Canadá',AO:'Angola',MZ:'Mozambique'},
        products: {REEL:'Reels', STORY:'Historias', POST:'Posts estáticos', CAROUSEL_CONTAINER:'Carruseles', AD:'Anuncios (Ads)', IGTV:'Videos'},
        genders: {M:'Hombres', F:'Mujeres', U:'No especificado'},
        tResumen: 'Panorama General (Orgánico + Meta Ads)',
        tMonthlyTrend: 'Evolución Mensual — Visualizaciones Orgánicas, Impresiones Ads e Interacciones',
        tMetaAds: 'Meta Ads · Pauta Paga baslac Brasil',
        tAdsDaily: 'Evolución Diaria — Inversión vs. Clics en el Enlace',
        tAdsPlat: 'Distribución por Plataforma & Estado',
        tAdsRegions: 'Inversión y Clics por Estado',
        tAdsAge: 'Rendimiento por Rango Etario (Impresiones y Clics)',
        tAdsCamps: 'Campañas Activas en el Período',
        tAdsCreatives: 'Anuncios y Creativos del Período',
        tIg: 'Instagram Orgánico · @baslac.brasil',
        tIgSub: 'Métricas oficiales Meta Graph API del 1° al último día del mes',
        tIgViewsType: 'Visualizaciones por Tipo de Contenido',
        tIgFollowType: 'Seguidores vs. No Seguidores (Vistas)',
        tDiscovery: 'Descubrimiento',
        tIgInter: 'Desglose de Interacciones',
        tActions: 'Acciones',
        tIgDaily: 'Evolución Diaria de Alcance en Instagram',
        tDayByDay: 'Día a día',
        tIgTop: 'Top 3 Mejores Publicaciones Propias & Menor Alcance',
        tClickIg: 'Clic para abrir en Instagram',
        openIgCta: 'Ver publicación en Instagram ↗',
        openLink: 'Ver ↗',
        linkCol: 'Enlace',
        tIgTable: 'Ranking Completo de Publicaciones y Reels Propios',
        tStories: 'Historias de Instagram',
        tStoriesSub: 'Ranking individual, retención y pieza destacada del mes (Metricool CSV + totales API)',
        tFb: 'Facebook Orgánico · baslac Brasil (@baslacbrasil)',
        tFbSub: 'Insights oficiales de Página Brasil + ranking de posts y Reels',
        tFbDaily: 'Evolución Diaria — Visualizaciones y Alcance FB',
        tFbFol: 'Curva Diaria de Seguidores FB Brasil',
        tExactDay: 'Exacto por día',
        tFbReels: 'Reels en Facebook',
        tFbPosts: 'Ranking de Publicaciones en Facebook',
        tFbStories: 'Historias Publicadas en Facebook',
        tGeo: 'Audiencia & Presencia Brasil',
        tGeoSub: 'Distribución demográfica y geográfica oficial en Instagram y Facebook',
        tIgGender: 'Instagram · Género de Seguidores',
        tIgAge: 'Instagram · Rango Etario',
        tIgGeo: 'Instagram · Top Países y Ciudades',
        tFbGeo: 'Facebook · Top Países y Ciudades',
        tConc: 'Conclusiones Ejecutivas & Pasos Estratégicos',
        tConcSub: 'Lectura cualitativa y plan de acción del mes seleccionado',
        lblDevBy: 'Desarrollado por',
        periodOf: 'Período del reporte',
        comparedTo: 'Comparado contra',
        to: 'al',
        monthsLoaded: (n) => `${n} ${n === 1 ? 'mes cargado' : 'meses cargados'}`,
        noData: 'Sin datos disponibles para este período.',
        topCountries: 'Top Países',
        topCities: 'Top Ciudades',
        views: 'Visualizaciones',
        impressions: 'Impresiones',
        reach: 'Alcance',
        interactions: 'Interacciones',
        followers: 'Seguidores',
        nonFollowers: 'No Seguidores',
        clicks: 'Clics',
        linkClicks: 'Clics en Enlace',
        spend: 'Inversión',
        lowestBadge: 'MENOR ALCANCE',
        storyBest: '★ Historia con Mayor Alcance del Mes',
        collabBadge: '★ Destacado en Colaboración (Collab)',
        retention: 'Retención',
        replies: 'Respuestas',
        tapsBack: 'Toques atrás',
        tapsFwd: 'Adelante',
        exits: 'Salidas',
        publishedOn: 'Publicado el',
        format: 'Formato',
        date: 'Fecha',
        post: 'Publicación',
        likes: 'Likes',
        comments: 'Com.',
        saves: 'Guard.',
        shares: 'Comp.',
        avgWatch: 'Tiempo prom.',
        campaign: 'Campaña',
        objective: 'Objetivo',
        ad: 'Anuncio',
        adset: 'Conjunto',
        execEyebrow: 'Síntesis Ejecutiva',
        readIg: 'Lectura Instagram',
        readFb: 'Lectura Facebook',
        readAds: 'Lectura Meta Ads',
        planTitle: 'Pasos Estratégicos Recomendados',
        planTag: 'Plan de Acción',
        prioLabel: 'Prioridad',
        prioAlta: 'Alta',
        prioMedia: 'Media',
        builtAt: 'Compilado',
        footerSrc: 'Fuente: Meta Graph API + Meta Marketing API + Metricool CSV',
        noCsvStories: (m) => `Resumen consolidado de Historias de ${m} (Meta Graph API):`,
        noCsvFbPosts: (m) => `En ${m} se muestran los indicadores globales oficiales de la página de Facebook (Meta API).`,
        noCsvFbReels: (m) => `Resumen consolidado de página disponible en los indicadores superiores para ${m}.`,
        noCsvFbStories: (m) => `Archivo visual de Historias disponible en los períodos con captura individual.`,
        noOwnPosts: (m) => `En ${m}, la actividad orgánica de Instagram se concentró en Historias y campañas activas.`,
        noAds: (m) => `Período sin campañas activas en esta cuenta (${m}).`,
        pillIg: 'IG Orgánico (API)',
        pillFb: 'FB Orgánico (API)',
        pillAds: 'Meta Ads (API)',
        pillCsv: (n) => `Cobertura extendida (${n} fuentes)`,
        organicLbl: 'Orgánico',
        totalsLbl: 'totales',
        perDay: '/ día',
        postEngLbl: 'Interacciones en anuncios',
        pageViewsLbl: 'Visitas directas a la página',
        profileTrafficLbl: 'Visitas al perfil @baslac.brasil',
        bioClicksLbl: 'Clics en bio',
        piecesLbl: 'piezas',
        activeMonthLbl: 'Historias & Ads',
        activeMonthSub: 'Presencia activa en Historias y pauta paga',
        adsSubClean: (cur) => `Campañas activas baslac Brasil · Moneda: ${cur}`,
        blended: ['Vistas Orgánicas + Impr. Ads', 'Inversión Meta Ads', 'Interacciones Orgánicas (IG + FB)', 'Comunidad Brasil Activa'],
        adsKpis: ['Inversión Total', 'Impresiones', 'Personas Alcanzadas', 'Frecuencia Promedio', 'Clics en el Enlace', 'CTR de Enlace', 'CPC de Enlace', 'CPM (Costo por Mil)'],
        igKpis: ['Visualizaciones IG', 'Alcance Total IG', 'Interacciones Totales', 'Crecimiento Neto', 'Cuentas con Interacción', 'Visitas al Perfil', 'Engagement Posts', 'Volumen Publicado'],
        fbKpis: ['Seguidores FB Brasil', 'Visualizaciones FB', 'Alcance Diario Promedio', 'Interacciones Totales FB', 'Reacciones Totales', 'Visitas a la Página'],
        storyKpis: ['Historias Publicadas', 'Impresiones en Historias', 'Retención Promedio', 'Respuestas Recibidas'],
      }
    };

    const t = () => I18N[LANG];

    function fmtMonth(m) {
      if (!m) return '—';
      const [y, mm] = m.split('-');
      return `${t().months[mm] || mm} ${y}`;
    }

    function fmtNum(v, decimals = 0) {
      if (v === null || v === undefined || Number.isNaN(Number(v))) return 'N/D';
      return Number(v).toLocaleString(t().locale, { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
    }

    function fmtCur(v, currency = 'USD', decimals = 2) {
      if (v === null || v === undefined || Number.isNaN(Number(v))) return 'N/D';
      const prefix = currency === 'BRL' ? 'R$ ' : 'US$ ';
      return prefix + fmtNum(v, decimals);
    }

    function fmtPct(v, decimals = 2) {
      if (v === null || v === undefined || Number.isNaN(Number(v))) return 'N/D';
      return `${fmtNum(v, decimals)}%`;
    }

    function fmtSigned(v) {
      if (v === null || v === undefined) return 'N/D';
      const n = Number(v);
      return (n > 0 ? '+' : '') + fmtNum(n);
    }

    function esc(s) {
      return String(s || '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    }

    function fmtRich(s) {
      return esc(s).replace(/\*\*(.+?)\*\*/g, '<strong style="color:var(--text);font-weight:700;">$1</strong>');
    }

    function deltaBadge(curr, prev, invertGood = false) {
      if (curr === null || curr === undefined || prev === null || prev === undefined) return '';
      const c = Number(curr), p = Number(prev);
      if (!Number.isFinite(c) || !Number.isFinite(p) || p === 0) return '';
      const pct = ((c - p) / Math.abs(p)) * 100;
      const isUp = pct > 0.4;
      const isDown = pct < -0.4;
      let cls = 'flat';
      if (isUp) cls = invertGood ? 'down' : 'up';
      if (isDown) cls = invertGood ? 'up' : 'down';
      const arrow = isUp ? '▲' : (isDown ? '▼' : '•');
      return `<span class="delta ${cls}" title="vs. ${fmtNum(p, 2)}">${arrow} ${pct > 0 ? '+' : ''}${pct.toLocaleString(t().locale, { maximumFractionDigits: 1 })}%</span>`;
    }

    function thumbHtml(src, fallbackLabel, cls = 'thumb-sm') {
      const fbCls = cls === 'lg' ? 'thumb-fallback lg' : 'thumb-fallback';
      const safeLabel = esc((fallbackLabel || 'IMG').slice(0, 5));
      if (!src) return `<div class="${fbCls}">${safeLabel}</div>`;
      const imgCls = cls === 'lg' ? '' : cls;
      return `<img src="${esc(src)}" class="${imgCls}" alt="" loading="lazy" onerror="this.outerHTML='<div class=\\'${fbCls}\\'>${safeLabel}</div>'" />`;
    }

    function destroyChart(id) {
      if (charts[id]) { charts[id].destroy(); delete charts[id]; }
    }

    function renderBarList(elId, items, fillClass = '', valueFormatter = null) {
      const el = document.getElementById(elId);
      if (!items || !items.length) {
        el.innerHTML = `<div class="empty-box">${t().noData}</div>`;
        return;
      }
      const total = items.reduce((a, b) => a + (Number(b.value) || 0), 0) || 1;
      const maxVal = Math.max(...items.map(i => Number(i.value) || 0), 1);
      el.innerHTML = items.map(it => {
        const pctShare = ((it.value / total) * 100).toLocaleString(t().locale, { maximumFractionDigits: 1 });
        const width = Math.max(2, (it.value / maxVal) * 100);
        const valText = valueFormatter ? valueFormatter(it) : `${fmtNum(it.value)} <span style="color:var(--dim);font-weight:500;">(${pctShare}%)</span>`;
        return `
          <div class="bar-row">
            <div class="bar-meta">
              <span class="bar-name">${esc(it.label)}</span>
              <span class="bar-num">${valText}</span>
            </div>
            <div class="bar-track"><div class="bar-fill ${fillClass}" style="width:${width.toFixed(1)}%"></div></div>
          </div>`;
      }).join('');
    }

    function kpiCard(label, valueStr, metaStr, deltaHtml = '', accent = '') {
      return `
        <div class="kpi-card ${accent}">
          <div class="kpi-label">${label}</div>
          <div class="kpi-val-row">
            <div class="kpi-value">${valueStr}</div>
            ${deltaHtml}
          </div>
          <div class="kpi-meta">${metaStr}</div>
        </div>`;
    }

    function applyStaticTranslations() {
      const tr = t();
      document.documentElement.lang = LANG === 'pt' ? 'pt-BR' : 'es';
      document.title = tr.docTitle;
      const ids = [
        'hdrTitle','hdrSub','lblMonth','lblCompare','lblPdfBtn','tResumen','tMonthlyTrend',
        'tMetaAds','tAdsDaily','tAdsPlat','tAdsRegions','tAdsAge','tAdsCamps','tAdsCreatives',
        'tIg','tIgSub','tIgViewsType','tIgFollowType','tDiscovery','tIgInter','tActions','tIgDaily',
        'tDayByDay','tIgTop','tClickIg','tIgTable','tStories','tStoriesSub','tFb','tFbSub',
        'tFbDaily','tFbFol','tExactDay','tFbReels','tFbPosts','tFbStories','tGeo','tGeoSub',
        'tIgGender','tIgAge','tIgGeo','tFbGeo','tConc','tConcSub','lblDevBy'
      ];
      ids.forEach(id => {
        const el = document.getElementById(id);
        if (el && tr[id] !== undefined) el.textContent = tr[id];
      });
      document.getElementById('navLinks').innerHTML = tr.nav.map(([href, label]) => `<a href="${href}">${label}</a>`).join('');

      // Refresh month dropdown labels keeping selection
      ['monthSelect', 'compareSelect'].forEach(selId => {
        const sel = document.getElementById(selId);
        Array.from(sel.options).forEach(opt => { opt.textContent = fmtMonth(opt.value); });
      });

      document.getElementById('btnLangPt').classList.toggle('active', LANG === 'pt');
      document.getElementById('btnLangEs').classList.toggle('active', LANG === 'es');
    }

    function renderMonthlyTrend() {
      const tr = t();
      const keys = DATA.month_keys;
      document.getElementById('monthsCountTag').textContent = tr.monthsLoaded(keys.length);
      destroyChart('trend');
      const labels = keys.map(fmtMonth);
      const igViews = keys.map(k => DATA.months[k].instagram.summary.views || 0);
      const fbViews = keys.map(k => DATA.months[k].facebook.summary.views || 0);
      const adsImpr = keys.map(k => ((DATA.months[k].meta_ads || {}).summary || {}).impressions || 0);
      const totInter = keys.map(k => (DATA.months[k].instagram.summary.total_interactions || 0) + (DATA.months[k].facebook.summary.engagements || 0));

      charts.trend = new Chart(document.getElementById('chartMonthlyTrend'), {
        type: 'bar',
        data: {
          labels,
          datasets: [
            { label: `Meta Ads (${tr.impressions})`, data: adsImpr, backgroundColor: 'rgba(124, 58, 237, 0.8)', borderRadius: 6, yAxisID: 'y' },
            { label: `Instagram (${tr.views})`, data: igViews, backgroundColor: 'rgba(214, 41, 118, 0.82)', borderRadius: 6, yAxisID: 'y' },
            { label: `Facebook (${tr.views})`, data: fbViews, backgroundColor: 'rgba(24, 119, 242, 0.82)', borderRadius: 6, yAxisID: 'y' },
            { label: tr.interactions + ' (Org.)', data: totInter, type: 'line', borderColor: '#0089cf', backgroundColor: '#0089cf', tension: 0.3, borderWidth: 3, pointRadius: 5, yAxisID: 'y1' }
          ]
        },
        options: {
          responsive: true, maintainAspectRatio: false,
          interaction: { mode: 'index', intersect: false },
          plugins: { legend: { labels: { color: LEGEND_COLOR, font: { size: 11, weight: '600' } } } },
          scales: {
            x: { ticks: { color: AXIS_TEXT }, grid: { color: 'rgba(15,23,42,0.04)' } },
            y: { position: 'left', ticks: { color: AXIS_TEXT }, grid: { color: GRID_COLOR } },
            y1: { position: 'right', ticks: { color: '#00669e' }, grid: { drawOnChartArea: false } }
          }
        }
      });
    }

    function renderDashboard() {
      const tr = t();
      const mKey = document.getElementById('monthSelect').value;
      const cmpEnabled = document.getElementById('compareToggle').checked;
      const cKey = cmpEnabled ? document.getElementById('compareSelect').value : null;

      const cur = DATA.months[mKey];
      const prev = (cKey && cKey !== mKey) ? DATA.months[cKey] : null;
      const ig = cur.instagram;
      const fb = cur.facebook;
      const ads = cur.meta_ads || { summary: {}, campaigns: [], daily: [], ads: [], by_age: [], by_region: [], by_platform: [] };
      const mc = cur.metricool || {};
      const pIg = prev ? prev.instagram : null;
      const pFb = prev ? prev.facebook : null;
      const pAds = prev ? (prev.meta_ads || { summary: {} }) : null;
      const curCurrency = ads.currency || 'USD';

      const periodTxt = `${fmtMonth(mKey)} (${cur.start_date} ${tr.to} ${cur.end_date})` + (prev ? `  ·  ${tr.comparedTo} ${fmtMonth(cKey)}` : '');
      document.getElementById('periodBadge').textContent = `${cur.start_date} ${tr.to} ${cur.end_date}` + (prev ? `  vs.  ${fmtMonth(cKey)}` : '');
      document.getElementById('printMeta').textContent = `${tr.periodOf}: ${periodTxt}`;

      const hasCsv = (mc.imported_files || []).length > 0;
      const hasAds = (ads.summary && ads.summary.spend > 0);
      document.getElementById('statusPills').innerHTML = `
        <span class="pill ok"><span class="dot"></span>${tr.pillIg}</span>
        <span class="pill ok"><span class="dot"></span>${tr.pillFb}</span>
        <span class="pill ${hasAds ? 'ok' : 'partial'}"><span class="dot"></span>${tr.pillAds}</span>
        ${hasCsv ? `<span class="pill ok"><span class="dot"></span>${tr.pillCsv((mc.imported_files || []).length)}</span>` : ''}
      `;

      // 1. BLENDED KPIs
      const orgViews = (ig.summary.views || 0) + (fb.summary.views || 0);
      const adsImpr = (ads.summary && ads.summary.impressions) || 0;
      const totalExp = orgViews + adsImpr;
      const prevExp = prev ? ((pIg.summary.views || 0) + (pFb.summary.views || 0) + ((pAds.summary && pAds.summary.impressions) || 0)) : null;

      const curInter = (ig.summary.total_interactions || 0) + (fb.summary.engagements || 0);
      const prevInter = prev ? ((pIg.summary.total_interactions || 0) + (pFb.summary.engagements || 0)) : null;

      const igFolDisplay = (mc.ig_followers_override && mc.ig_followers_override.followers_end) || ig.account.followers_snapshot_live || 0;
      const fbFolDisplay = fb.summary.followers_end || 0;
      const commTotal = igFolDisplay + fbFolDisplay;

      document.getElementById('resumenSub').textContent = `${tr.periodOf}: ${periodTxt}`;
      const prevCurrencyTop = (pAds && pAds.currency) || curCurrency;
      const blendedSpendDelta = (!prev || curCurrency === prevCurrencyTop)
        ? deltaBadge(ads.summary && ads.summary.spend, pAds && pAds.summary && pAds.summary.spend)
        : `<span class="delta flat">${curCurrency} vs ${prevCurrencyTop}</span>`;
      document.getElementById('blendedKpis').innerHTML = [
        kpiCard(tr.blended[0], fmtNum(totalExp), `${tr.organicLbl} (IG+FB): ${fmtNum(orgViews)} · Meta Ads: ${fmtNum(adsImpr)}`, deltaBadge(totalExp, prevExp)),
        kpiCard(tr.blended[1], fmtCur((ads.summary && ads.summary.spend) || 0, curCurrency), `${fmtNum((ads.summary && ads.summary.link_clicks) || 0)} ${tr.linkClicks} · CPC: ${fmtCur((ads.summary && ads.summary.cpc_link) || 0, curCurrency, 3)}`, blendedSpendDelta, 'ads'),
        kpiCard(tr.blended[2], fmtNum(curInter), `IG: ${fmtNum(ig.summary.total_interactions)} · FB: ${fmtNum(fb.summary.engagements)}`, deltaBadge(curInter, prevInter)),
        kpiCard(tr.blended[3], fmtNum(commTotal), `IG: ${fmtNum(igFolDisplay)} (${fmtSigned(ig.summary.net_followers)}) · FB: ${fmtNum(fbFolDisplay)} (${fmtSigned(fb.summary.followers_net)})`, '')
      ].join('');

      // 2. META ADS
      const as = ads.summary || {};
      const pas = (pAds && pAds.summary) || {};
      const prevCurrency = (pAds && pAds.currency) || curCurrency;
      const sameCurrency = !prev || (curCurrency === prevCurrency);
      const curDelta = (cVal, pVal, invertGood = false) =>
        sameCurrency ? deltaBadge(cVal, pVal, invertGood)
                     : `<span class="delta flat">${curCurrency} vs ${prevCurrency}</span>`;
      document.getElementById('metaAdsSub').textContent = tr.adsSubClean(curCurrency);

      const hasLeads = (as.leads || 0) > 0;
      document.getElementById('adsKpis').innerHTML = [
        kpiCard(tr.adsKpis[0], fmtCur(as.spend || 0, curCurrency), `${as.campaigns_count || 0} ${tr.campaign.toLowerCase()}(s) · ${as.ads_count || 0} ${tr.ad.toLowerCase()}(s)`, curDelta(as.spend, pas.spend), 'ads'),
        kpiCard(tr.adsKpis[1], fmtNum(as.impressions || 0), `${tr.clicks} ${tr.totalsLbl}: ${fmtNum(as.clicks || 0)}`, deltaBadge(as.impressions, pas.impressions), 'ads'),
        kpiCard(tr.adsKpis[2], fmtNum(as.reach || 0), hasLeads ? `Leads: ${fmtNum(as.leads)} · CPL: ${fmtCur(as.cpl || 0, curCurrency)}` : `${tr.postEngLbl}: ${fmtNum(as.post_engagements || 0)}`, deltaBadge(as.reach, pas.reach), 'ads'),
        kpiCard(tr.adsKpis[3], fmtNum(as.frequency || 0, 2), `${tr.impressions} / ${tr.reach}`, deltaBadge(as.frequency, pas.frequency, true), 'ads'),
        kpiCard(tr.adsKpis[4], fmtNum(as.link_clicks || 0), `CTR total: ${fmtPct(as.ctr || 0)}`, deltaBadge(as.link_clicks, pas.link_clicks), 'ads'),
        kpiCard(tr.adsKpis[5], fmtPct(as.ctr_link || 0), `${tr.linkClicks} / ${tr.impressions}`, deltaBadge(as.ctr_link, pas.ctr_link), 'ads'),
        kpiCard(tr.adsKpis[6], fmtCur(as.cpc_link || 0, curCurrency, 3), `CPC total: ${fmtCur(as.cpc || 0, curCurrency, 3)}`, curDelta(as.cpc_link, pas.cpc_link, true), 'ads'),
        kpiCard(tr.adsKpis[7], fmtCur(as.cpm || 0, curCurrency, 2), `${tr.spend} / 1.000 ${tr.impressions.toLowerCase()}`, curDelta(as.cpm, pas.cpm, true), 'ads')
      ].join('');

      // Ads Daily Chart
      const adsDaily = ads.daily || [];
      destroyChart('adsDaily');
      charts.adsDaily = new Chart(document.getElementById('chartAdsDaily'), {
        type: 'bar',
        data: {
          labels: adsDaily.map(d => d.date.slice(5)),
          datasets: [
            { label: `${tr.spend} (${curCurrency})`, data: adsDaily.map(d => d.spend || 0), backgroundColor: 'rgba(124, 58, 237, 0.78)', borderRadius: 4, yAxisID: 'y' },
            { label: tr.linkClicks, data: adsDaily.map(d => d.link_clicks || 0), type: 'line', borderColor: '#0089cf', backgroundColor: '#0089cf', tension: 0.3, borderWidth: 2.5, pointRadius: 2.5, yAxisID: 'y1' }
          ]
        },
        options: {
          responsive: true, maintainAspectRatio: false,
          interaction: { mode: 'index', intersect: false },
          plugins: { legend: { labels: { color: LEGEND_COLOR, font: { size: 11, weight: '600' } } } },
          scales: {
            x: { ticks: { color: AXIS_TEXT }, grid: { color: 'rgba(15,23,42,0.04)' } },
            y: { position: 'left', ticks: { color: AXIS_TEXT }, grid: { color: GRID_COLOR } },
            y1: { position: 'right', ticks: { color: '#00669e' }, grid: { drawOnChartArea: false } }
          }
        }
      });

      // Platform & Region breakdown (note: spend + clicks per region, zero invented purchases)
      renderBarList('adsPlatList', (ads.by_platform || []).map(p => ({
        label: p.label.charAt(0).toUpperCase() + p.label.slice(1),
        value: p.spend,
        clicks: p.link_clicks
      })), 'ads', it => `${fmtCur(it.value, curCurrency)} · ${fmtNum(it.clicks)} ${tr.linkClicks.toLowerCase()}`);

      renderBarList('adsRegionList', (ads.by_region || []).map(r => ({
        label: r.label.replace(' (state)', ''),
        value: r.spend,
        clicks: r.link_clicks
      })), '', it => `${fmtCur(it.value, curCurrency)} · ${fmtNum(it.clicks)} ${tr.linkClicks.toLowerCase()}`);

      // Ads Age chart
      const adsAge = ads.by_age || [];
      destroyChart('adsAge');
      charts.adsAge = new Chart(document.getElementById('chartAdsAge'), {
        type: 'bar',
        data: {
          labels: adsAge.map(a => a.label),
          datasets: [
            { label: tr.impressions, data: adsAge.map(a => a.impressions || 0), backgroundColor: 'rgba(124, 58, 237, 0.8)', borderRadius: 5, yAxisID: 'y' },
            { label: tr.linkClicks, data: adsAge.map(a => a.link_clicks || 0), type: 'line', borderColor: '#0089cf', backgroundColor: '#0089cf', borderWidth: 2.5, pointRadius: 4, yAxisID: 'y1' }
          ]
        },
        options: {
          responsive: true, maintainAspectRatio: false,
          plugins: { legend: { labels: { color: LEGEND_COLOR, font: { size: 11, weight: '600' } } } },
          scales: {
            x: { ticks: { color: AXIS_TEXT }, grid: { display: false } },
            y: { position: 'left', ticks: { color: AXIS_TEXT }, grid: { color: GRID_COLOR } },
            y1: { position: 'right', ticks: { color: '#00669e' }, grid: { drawOnChartArea: false } }
          }
        }
      });

      // Campaigns table
      const camps = ads.campaigns || [];
      document.getElementById('adsCampCountTag').textContent = `${camps.length}`;
      document.getElementById('adsCampaignsTable').innerHTML = camps.length ? `
        <table>
          <thead><tr><th>${tr.campaign}</th><th class="num">${tr.spend}</th><th class="num">${tr.impressions}</th><th class="num">${tr.linkClicks}</th><th class="num">CTR</th><th class="num">CPC</th></tr></thead>
          <tbody>
            ${camps.map(c => `
              <tr>
                <td><strong>${esc(c.name)}</strong><div style="font-size:0.72rem;color:var(--dim);">${esc(c.objective)}</div></td>
                <td class="num"><strong>${fmtCur(c.spend, curCurrency)}</strong></td>
                <td class="num">${fmtNum(c.impressions)}</td>
                <td class="num">${fmtNum(c.link_clicks)}</td>
                <td class="num">${fmtPct(c.ctr_link)}</td>
                <td class="num">${fmtCur(c.cpc_link, curCurrency, 3)}</td>
              </tr>`).join('')}
          </tbody>
        </table>` : `<div class="empty-box">${tr.noAds(fmtMonth(mKey))}</div>`;

      // Ads creative table
      const adList = ads.ads || [];
      document.getElementById('adsCountTag').textContent = `${adList.length}`;
      document.getElementById('adsTable').innerHTML = adList.length ? `
        <table>
          <thead><tr><th>${tr.ad}</th><th>${tr.adset}</th><th class="num">${tr.spend}</th><th class="num">${tr.impressions}</th><th class="num">${tr.reach}</th><th class="num">${tr.linkClicks}</th><th class="num">CTR</th><th class="num">CPC</th><th class="num">CPM</th></tr></thead>
          <tbody>
            ${adList.map(a => `
              <tr>
                <td><div class="cell-post">${thumbHtml(a.thumb, 'AD')}<div class="cap-text"><strong>${esc(a.name)}</strong><div style="font-size:0.72rem;color:var(--dim);">${esc(a.campaign_name)}</div></div></div></td>
                <td style="color:var(--muted);">${esc(a.adset_name)}</td>
                <td class="num"><strong>${fmtCur(a.spend, curCurrency)}</strong></td>
                <td class="num">${fmtNum(a.impressions)}</td>
                <td class="num">${fmtNum(a.reach)}</td>
                <td class="num"><strong>${fmtNum(a.link_clicks)}</strong></td>
                <td class="num" style="color:var(--brand-dark);font-weight:700;">${fmtPct(a.ctr_link)}</td>
                <td class="num">${fmtCur(a.cpc_link, curCurrency, 3)}</td>
                <td class="num">${fmtCur(a.cpm, curCurrency, 2)}</td>
              </tr>`).join('')}
          </tbody>
        </table>` : `<div class="empty-box">${tr.noAds(fmtMonth(mKey))}</div>`;

      // 3. INSTAGRAM ORGANIC
      const igStoriesCount = (mc.ig_stories || []).length;
      const igCollabsCount = (mc.ig_collabs || []).length;
      const feedOnlyCount = Math.max(0, (ig.summary.posts_count || 0) - (ig.summary.reels_count || 0));
      const totalPiecesIg = (ig.summary.posts_count || 0) + igCollabsCount;
      const volParts = [];
      if (feedOnlyCount > 0) volParts.push(`${feedOnlyCount} Feed`);
      if ((ig.summary.reels_count || 0) > 0) volParts.push(`${ig.summary.reels_count} Reels`);
      if (igCollabsCount > 0) volParts.push(`${igCollabsCount} Collab`);
      if (igStoriesCount > 0) volParts.push(`${igStoriesCount} Stories`);
      const volMain = totalPiecesIg > 0 ? `${totalPiecesIg} ${tr.piecesLbl}` : tr.activeMonthLbl;
      const volSub = volParts.length ? volParts.join(' · ') : tr.activeMonthSub;
      const bioMeta = (ig.summary.profile_links_taps || 0) > 0 ? `${tr.bioClicksLbl}: ${fmtNum(ig.summary.profile_links_taps)}` : tr.profileTrafficLbl;

      document.getElementById('igKpis').innerHTML = [
        kpiCard(tr.igKpis[0], fmtNum(ig.summary.views), `${tr.nonFollowers}: ${fmtNum((ig.breakdowns.views_by_follow || {}).NON_FOLLOWER || 0)}`, deltaBadge(ig.summary.views, pIg && pIg.summary.views), 'ig'),
        kpiCard(tr.igKpis[1], fmtNum(ig.summary.reach), `${fmtNum(ig.summary.avg_daily_reach, 1)} ${tr.perDay}`, deltaBadge(ig.summary.reach, pIg && pIg.summary.reach), 'ig'),
        kpiCard(tr.igKpis[2], fmtNum(ig.summary.total_interactions), `${tr.likes} ${fmtNum(ig.summary.likes)} · ${tr.saves} ${fmtNum(ig.summary.saves)} · ${tr.shares} ${fmtNum(ig.summary.shares)}`, deltaBadge(ig.summary.total_interactions, pIg && pIg.summary.total_interactions), 'ig'),
        kpiCard(tr.igKpis[3], fmtSigned(ig.summary.net_followers), `+${fmtNum(ig.summary.new_followers)} / -${fmtNum(ig.summary.unfollows)} · ${tr.followers}: ${fmtNum(igFolDisplay)}`, deltaBadge(ig.summary.net_followers, pIg && pIg.summary.net_followers), 'ig'),
        kpiCard(tr.igKpis[4], fmtNum(ig.summary.accounts_engaged), `${tr.followers} / ${tr.nonFollowers}`, deltaBadge(ig.summary.accounts_engaged, pIg && pIg.summary.accounts_engaged), 'ig'),
        kpiCard(tr.igKpis[5], fmtNum(ig.summary.profile_views), bioMeta, deltaBadge(ig.summary.profile_views, pIg && pIg.summary.profile_views), 'ig'),
        kpiCard(tr.igKpis[6], fmtPct(ig.summary.engagement_rate_posts), ig.summary.engagement_rate_reels !== null ? `Reels: ${fmtPct(ig.summary.engagement_rate_reels)}` : tr.activeMonthSub, deltaBadge(ig.summary.engagement_rate_posts, pIg && pIg.summary.engagement_rate_posts), 'ig'),
        kpiCard(tr.igKpis[7], volMain, volSub, '', 'ig')
      ].join('');

      const vbt = ig.breakdowns.views_by_type || {};
      const typeItems = Object.entries(vbt)
        .filter(([k, v]) => v > 0)
        .map(([k, v]) => ({ label: tr.products[k] || k, value: v }))
        .sort((a, b) => b.value - a.value);
      renderBarList('igViewsByType', typeItems, 'ig');

      const vbf = ig.breakdowns.views_by_follow || {};
      destroyChart('igFollowType');
      charts.igFollowType = new Chart(document.getElementById('chartIgFollowType'), {
        type: 'doughnut',
        data: {
          labels: [tr.nonFollowers, tr.followers],
          datasets: [{ data: [vbf.NON_FOLLOWER || 0, vbf.FOLLOWER || 0], backgroundColor: ['#0089cf', '#d62976'], borderColor: '#ffffff', borderWidth: 3 }]
        },
        options: { responsive: true, maintainAspectRatio: false, cutout: '64%', plugins: { legend: { position: 'bottom', labels: { color: LEGEND_COLOR, font: { size: 12, weight: '600' }, padding: 14 } } } }
      });

      renderBarList('igInteractionsBreakdown', [
        { label: tr.likes, value: ig.summary.likes || 0 },
        { label: tr.shares, value: ig.summary.shares || 0 },
        { label: tr.comments, value: ig.summary.comments || 0 },
        { label: tr.saves, value: ig.summary.saves || 0 }
      ].sort((a, b) => b.value - a.value), 'em');

      destroyChart('igDaily');
      charts.igDaily = new Chart(document.getElementById('chartIgDaily'), {
        type: 'line',
        data: {
          labels: (ig.daily_reach || []).map(d => d.date.slice(5)),
          datasets: [{ label: tr.reach, data: (ig.daily_reach || []).map(d => d.value), borderColor: '#d62976', backgroundColor: 'rgba(214, 41, 118, 0.12)', fill: true, tension: 0.32, borderWidth: 2.5, pointRadius: 3 }]
        },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { x: { ticks: { color: AXIS_TEXT }, grid: { color: 'rgba(15,23,42,0.04)' } }, y: { ticks: { color: AXIS_TEXT }, grid: { color: GRID_COLOR } } } }
      });

      // IG Collabs Highlight
      const collabs = mc.ig_collabs || [];
      document.getElementById('igCollabsBox').innerHTML = collabs.length ? collabs.map(c => `
        <div class="collab-hero">
          <div class="collab-hero-img">${thumbHtml(c.thumb, c.type, 'lg')}</div>
          <div>
            <span class="type-chip album" style="margin-bottom:8px;">${tr.collabBadge} · @${esc(c.username)}</span>
            <p style="font-size:0.84rem;color:var(--text-body);margin-bottom:10px;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden;">${esc(c.caption)}</p>
            <div style="font-size:0.75rem;color:var(--muted);margin-bottom:12px;display:flex;align-items:center;gap:10px;flex-wrap:wrap;"><span>${tr.publishedOn} ${esc(c.date)}</span>${c.permalink ? `<a href="${esc(c.permalink)}" target="_blank" rel="noopener" class="link-chip">${tr.openIgCta}</a>` : ''}</div>
            <div class="kpi-grid-4">
              <div class="card" style="padding:9px 12px;"><div class="kpi-label">${tr.views}</div><div style="font-size:1.2rem;font-weight:800;">${fmtNum(c.views)}</div></div>
              <div class="card" style="padding:9px 12px;"><div class="kpi-label">${tr.likes}</div><div style="font-size:1.2rem;font-weight:800;">${fmtNum(c.likes)}</div></div>
              <div class="card" style="padding:9px 12px;"><div class="kpi-label">${tr.shares}</div><div style="font-size:1.2rem;font-weight:800;color:var(--brand-dark);">${fmtNum(c.shares)}</div></div>
              <div class="card" style="padding:9px 12px;"><div class="kpi-label">${tr.interactions}</div><div style="font-size:1.2rem;font-weight:800;">${fmtNum(c.interactions)}</div></div>
            </div>
          </div>
        </div>`).join('') : '';

      // IG Top 3 + Lowest
      const posts = ig.posts || [];
      const top3 = posts.slice(0, 3);
      const lowest = posts.length >= 4 ? posts[posts.length - 1] : null;
      const showcase = top3.map((p, i) => ({ post: p, badge: `TOP #${i + 1}`, cls: i === 0 ? 'gold' : '', low: false }));
      if (lowest) showcase.push({ post: lowest, badge: tr.lowestBadge, cls: 'low', low: true });

      document.getElementById('igTopPosts').innerHTML = showcase.length ? showcase.map(s => {
        const p = s.post;
        return `
          <a href="${esc(p.permalink)}" target="_blank" rel="noopener" class="post-card ${s.low ? 'low' : ''}" style="text-decoration:none;">
            <div class="post-thumb-lg">
              ${thumbHtml(p.thumb, p.media_type, 'lg')}
              <span class="rank-badge ${s.cls}">${s.badge}</span>
            </div>
            <div class="post-body">
              <div class="post-date">
                <span>${esc(p.date)}</span>
                <span class="type-chip ${p.product_type === 'REELS' ? 'reel' : (p.media_type === 'CAROUSEL_ALBUM' ? 'album' : '')}">${esc(p.product_type === 'REELS' ? 'REEL' : p.media_type.replace('_ALBUM',''))}</span>
              </div>
              <div class="post-caption">${esc(p.caption || 'Instagram')}</div>
              <div class="post-stats">
                <div><strong>${fmtNum(p.views)}</strong><span>Views</span></div>
                <div><strong>${fmtNum(p.reach)}</strong><span>${tr.reach}</span></div>
                <div><strong>${fmtPct(p.engagement_rate, 1)}</strong><span>Eng.</span></div>
              </div>
              <div class="post-cta">${tr.openIgCta}</div>
            </div>
          </a>`;
      }).join('') : `<div class="empty-box" style="grid-column:1/-1;">${tr.noOwnPosts(fmtMonth(mKey))}</div>`;

      document.getElementById('igPostsCountTag').textContent = `${posts.length}`;
      document.getElementById('igPostsTable').innerHTML = posts.length ? `
        <table>
          <thead><tr><th>${tr.post}</th><th>${tr.format}</th><th>${tr.date}</th><th class="num">Views</th><th class="num">${tr.reach}</th><th class="num">${tr.likes}</th><th class="num">${tr.comments}</th><th class="num">${tr.saves}</th><th class="num">${tr.shares}</th><th class="num">${tr.interactions}</th><th class="num">Eng. %</th><th>${tr.linkCol}</th></tr></thead>
          <tbody>
            ${posts.map(p => `
              <tr>
                <td><a href="${esc(p.permalink)}" target="_blank" rel="noopener" class="cell-post" style="text-decoration:none;">${thumbHtml(p.thumb, p.media_type)}<div class="cap-text">${esc(p.caption || '—')}${p.view_rate_3s ? `<div style="font-size:0.7rem;color:var(--brand-dark);">View +3s: ${p.view_rate_3s}% · ${tr.avgWatch}: ${p.avg_watch_sec}s</div>` : ''}</div></a></td>
                <td><span class="type-chip ${p.product_type === 'REELS' ? 'reel' : (p.media_type === 'CAROUSEL_ALBUM' ? 'album' : '')}">${esc(p.product_type === 'REELS' ? 'Reel' : p.media_type.replace('_ALBUM',''))}</span></td>
                <td style="white-space:nowrap;color:var(--muted);">${esc(p.date)}</td>
                <td class="num"><strong>${fmtNum(p.views)}</strong></td>
                <td class="num">${fmtNum(p.reach)}</td>
                <td class="num">${fmtNum(p.likes)}</td>
                <td class="num">${fmtNum(p.comments)}</td>
                <td class="num">${fmtNum(p.saves)}</td>
                <td class="num">${fmtNum(p.shares)}</td>
                <td class="num"><strong>${fmtNum(p.interactions)}</strong></td>
                <td class="num" style="color:var(--brand-dark);font-weight:700;">${fmtPct(p.engagement_rate)}</td>
                <td>${p.permalink ? `<a href="${esc(p.permalink)}" target="_blank" rel="noopener" class="link-chip">${tr.openLink}</a>` : '—'}</td>
              </tr>`).join('')}
          </tbody>
        </table>` : `<div class="empty-box">${tr.noOwnPosts(fmtMonth(mKey))}</div>`;

      // 3B. IG STORIES
      const stories = mc.ig_stories || [];
      const stContainer = document.getElementById('igStoriesContainer');
      if (stories.length) {
        const stReach = stories.reduce((a, b) => a + (b.reach || 0), 0);
        const stImpr = stories.reduce((a, b) => a + (b.impressions || 0), 0);
        const stReplies = stories.reduce((a, b) => a + (b.replies || 0), 0);
        const avgRet = stories.reduce((a, b) => a + (b.retention_pct || 0), 0) / stories.length;
        const bestSt = stories[0];

        stContainer.innerHTML = `
          <div class="kpi-grid-4" style="margin-bottom:16px;">
            ${kpiCard(tr.storyKpis[0], fmtNum(stories.length), 'Metricool CSV', '', 'ig')}
            ${kpiCard(tr.storyKpis[1], fmtNum(stImpr), `API Stories: ${fmtNum((ig.breakdowns.views_by_type || {}).STORY || 0)}`, '', 'ig')}
            ${kpiCard(tr.storyKpis[2], fmtPct(avgRet, 1), tr.retention, '', 'ig')}
            ${kpiCard(tr.storyKpis[3], fmtNum(stReplies), `${tr.reach} CSV: ${fmtNum(stReach)}`, '', 'ig')}
          </div>
          <div class="story-hero">
            <div class="story-hero-img">${thumbHtml(bestSt.thumb, bestSt.type, 'lg')}</div>
            <div>
              <span class="type-chip reel" style="margin-bottom:8px;">${tr.storyBest}</span>
              <h3 style="font-size:1.08rem;margin-bottom:6px;color:var(--text);">${esc(bestSt.caption)}</h3>
              <p style="font-size:0.82rem;color:var(--muted);margin-bottom:14px;">${tr.publishedOn} ${esc(bestSt.date)} · ${tr.format} ${esc(bestSt.type)}</p>
              <div class="kpi-grid-4">
                <div class="card" style="padding:10px 12px;"><div class="kpi-label">${tr.reach}</div><div style="font-size:1.2rem;font-weight:800;">${fmtNum(bestSt.reach)}</div></div>
                <div class="card" style="padding:10px 12px;"><div class="kpi-label">${tr.impressions}</div><div style="font-size:1.2rem;font-weight:800;">${fmtNum(bestSt.impressions)}</div></div>
                <div class="card" style="padding:10px 12px;"><div class="kpi-label">${tr.retention}</div><div style="font-size:1.2rem;font-weight:800;color:var(--pos);">${fmtPct(bestSt.retention_pct, 1)}</div></div>
                <div class="card" style="padding:10px 12px;"><div class="kpi-label">${tr.replies}</div><div style="font-size:1.2rem;font-weight:800;">${fmtNum(bestSt.replies)}</div></div>
              </div>
            </div>
          </div>
          <div class="card">
            <div class="card-title"><span>${tr.tStories}</span><span class="tag">${stories.length}</span></div>
            <div class="table-wrap">
              <table>
                <thead><tr><th>#</th><th>Story</th><th>${tr.format}</th><th>${tr.date}</th><th class="num">${tr.reach}</th><th class="num">${tr.impressions}</th><th class="num">${tr.retention}</th><th class="num">${tr.replies}</th><th class="num">${tr.tapsBack}</th><th class="num">${tr.tapsFwd}</th><th class="num">${tr.exits}</th></tr></thead>
                <tbody>
                  ${stories.map((st, idx) => `
                    <tr>
                      <td style="color:var(--dim);font-weight:700;">${idx + 1}</td>
                      <td><div class="cell-post" style="min-width:180px;">${thumbHtml(st.thumb, st.type)}<div class="cap-text">${esc(st.caption)}</div></div></td>
                      <td><span class="type-chip ${st.type === 'VIDEO' ? 'video' : ''}">${esc(st.type)}</span></td>
                      <td style="white-space:nowrap;color:var(--muted);">${esc(st.date)}</td>
                      <td class="num"><strong>${fmtNum(st.reach)}</strong></td>
                      <td class="num">${fmtNum(st.impressions)}</td>
                      <td class="num" style="color:${(st.retention_pct || 0) >= 80 ? 'var(--pos)' : 'var(--warn)'};font-weight:700;">${fmtPct(st.retention_pct, 1)}</td>
                      <td class="num">${fmtNum(st.replies)}</td>
                      <td class="num">${fmtNum(st.taps_back)}</td>
                      <td class="num">${fmtNum(st.taps_forward)}</td>
                      <td class="num">${fmtNum(st.exits)}</td>
                    </tr>`).join('')}
                </tbody>
              </table>
            </div>
          </div>`;
      } else {
        stContainer.innerHTML = `<div class="card"><div class="empty-box"><strong>${tr.noCsvStories(fmtMonth(mKey))}</strong><br/>Meta API Stories: <strong>${fmtNum((ig.breakdowns.views_by_type || {}).STORY || 0)}</strong> ${tr.views.toLowerCase()} · <strong>${fmtNum((ig.breakdowns.reach_by_type || {}).STORY || 0)}</strong> ${tr.reach.toLowerCase()}.</div></div>`;
      }

      // 4. FACEBOOK ORGANIC
      document.getElementById('fbKpis').innerHTML = [
        kpiCard(tr.fbKpis[0], fmtNum(fb.summary.followers_end), `${fmtNum(fb.summary.followers_start)} → ${fmtNum(fb.summary.followers_end)} (${fmtSigned(fb.summary.followers_net)})`, deltaBadge(fb.summary.followers_end, pFb && pFb.summary.followers_end), 'fb'),
        kpiCard(tr.fbKpis[1], fmtNum(fb.summary.views), `Meta Page Insights`, deltaBadge(fb.summary.views, pFb && pFb.summary.views), 'fb'),
        kpiCard(tr.fbKpis[2], fmtNum(fb.summary.avg_daily_reach, 1), `${tr.reach}: ${fmtNum(fb.summary.daily_reach_sum)}`, deltaBadge(fb.summary.avg_daily_reach, pFb && pFb.summary.avg_daily_reach), 'fb'),
        kpiCard(tr.fbKpis[3], fmtNum(fb.summary.engagements), tr.interactions, deltaBadge(fb.summary.engagements, pFb && pFb.summary.engagements), 'fb'),
        kpiCard(tr.fbKpis[4], fmtNum(fb.summary.reactions), Object.entries(fb.summary.reactions_by_type || {}).map(([k, v]) => `${k}: ${v}`).join(' · ') || '—', deltaBadge(fb.summary.reactions, pFb && pFb.summary.reactions), 'fb'),
        kpiCard(tr.fbKpis[5], fmtNum(fb.summary.page_views), tr.pageViewsLbl, deltaBadge(fb.summary.page_views, pFb && pFb.summary.page_views), 'fb')
      ].join('');

      const fbDaily = fb.daily || [];
      destroyChart('fbDaily');
      charts.fbDaily = new Chart(document.getElementById('chartFbDaily'), {
        type: 'bar',
        data: {
          labels: fbDaily.map(d => d.date.slice(5)),
          datasets: [
            { label: tr.views, data: fbDaily.map(d => d.views || 0), backgroundColor: 'rgba(24, 119, 242, 0.78)', borderRadius: 4 },
            { label: tr.reach, data: fbDaily.map(d => d.reach || 0), type: 'line', borderColor: '#0089cf', backgroundColor: '#0089cf', tension: 0.3, borderWidth: 2.5, pointRadius: 2.5 }
          ]
        },
        options: { responsive: true, maintainAspectRatio: false, interaction: { mode: 'index', intersect: false }, plugins: { legend: { labels: { color: LEGEND_COLOR, font: { size: 11, weight: '600' } } } }, scales: { x: { ticks: { color: AXIS_TEXT }, grid: { color: 'rgba(15,23,42,0.04)' } }, y: { ticks: { color: AXIS_TEXT }, grid: { color: GRID_COLOR } } } }
      });

      destroyChart('fbFollowers');
      charts.fbFollowers = new Chart(document.getElementById('chartFbFollowers'), {
        type: 'line',
        data: {
          labels: fbDaily.map(d => d.date.slice(5)),
          datasets: [{ label: tr.followers, data: fbDaily.map(d => d.followers || null), borderColor: '#059669', backgroundColor: 'rgba(5, 150, 105, 0.12)', fill: true, tension: 0.25, borderWidth: 2.5, pointRadius: 2 }]
        },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { x: { ticks: { color: AXIS_TEXT }, grid: { color: 'rgba(15,23,42,0.04)' } }, y: { ticks: { color: AXIS_TEXT }, grid: { color: GRID_COLOR } } } }
      });

      // FB Reels (ocultar si vacío en ese mes)
      const fbReels = mc.fb_reels || [];
      const fbReelsCard = document.getElementById('fbReelsCard');
      if (fbReels.length) {
        fbReelsCard.style.display = 'block';
        document.getElementById('fbReelsTag').textContent = `${fbReels.length}`;
        document.getElementById('fbReelsTable').innerHTML = `
          <table>
            <thead><tr><th>Reel</th><th>${tr.date}</th><th class="num">${tr.views}</th><th class="num">${tr.likes}</th><th class="num">${tr.comments}</th><th class="num">${tr.avgWatch}</th><th>${tr.linkCol}</th></tr></thead>
            <tbody>
              ${fbReels.map(r => `
                <tr>
                  <td><a href="${esc(r.permalink)}" target="_blank" rel="noopener" class="cell-post" style="text-decoration:none;">${thumbHtml(r.thumb, 'REEL')}<div class="cap-text">${esc(r.caption || 'Facebook Reel')}</div></a></td>
                  <td style="white-space:nowrap;color:var(--muted);">${esc((r.date || '').slice(0, 10))}</td>
                  <td class="num"><strong>${fmtNum(r.views)}</strong></td>
                  <td class="num">${fmtNum(r.likes)}</td>
                  <td class="num">${fmtNum(r.comments)}</td>
                  <td class="num" style="color:var(--brand-dark);font-weight:700;">${r.avg_watch_sec !== null ? fmtNum(r.avg_watch_sec, 1) + 's' : '—'}</td>
                  <td>${r.permalink ? `<a href="${esc(r.permalink)}" target="_blank" rel="noopener" class="link-chip">${tr.openLink}</a>` : '—'}</td>
                </tr>`).join('')}
            </tbody>
          </table>`;
      } else {
        fbReelsCard.style.display = 'none';
      }

      // FB Posts
      const fbPosts = (mc.fb_posts && mc.fb_posts.length) ? mc.fb_posts : (fb.posts_api || []);
      document.getElementById('fbPostsTag').textContent = fbPosts.length ? `${fbPosts.length}` : 'Meta API';
      document.getElementById('fbPostsTable').innerHTML = fbPosts.length ? `
        <table>
          <thead><tr><th>${tr.post}</th><th>${tr.format}</th><th>${tr.date}</th><th class="num">Views</th><th class="num">${tr.reach}</th><th class="num">${tr.likes}</th><th class="num">${tr.comments}</th><th class="num">${tr.shares}</th><th class="num">${tr.clicks}</th><th class="num">${tr.interactions}</th><th class="num">Eng. %</th><th>${tr.linkCol}</th></tr></thead>
          <tbody>
            ${fbPosts.map(p => `
              <tr>
                <td><a href="${esc(p.permalink)}" target="_blank" rel="noopener" class="cell-post" style="text-decoration:none;">${thumbHtml(p.thumb, p.type)}<div class="cap-text">${esc(p.caption || 'Facebook')}</div></a></td>
                <td><span class="type-chip ${p.type === 'album' ? 'album' : ''}">${esc(p.type || 'POST')}</span></td>
                <td style="white-space:nowrap;color:var(--muted);">${esc((p.date || '').slice(0, 10))}</td>
                <td class="num"><strong>${fmtNum(p.views)}</strong></td>
                <td class="num">${fmtNum(p.reach)}</td>
                <td class="num">${fmtNum(p.reactions)}</td>
                <td class="num">${fmtNum(p.comments)}</td>
                <td class="num">${fmtNum(p.shares)}</td>
                <td class="num">${fmtNum(p.clicks)}</td>
                <td class="num"><strong>${fmtNum(p.interactions)}</strong></td>
                <td class="num" style="color:var(--brand-dark);font-weight:700;">${fmtPct(p.engagement_rate)}</td>
                <td>${p.permalink ? `<a href="${esc(p.permalink)}" target="_blank" rel="noopener" class="link-chip">${tr.openLink}</a>` : '—'}</td>
              </tr>`).join('')}
          </tbody>
        </table>` : `<div class="empty-box">${tr.noCsvFbPosts(fmtMonth(mKey))}</div>`;

      const fbStories = mc.fb_stories || [];
      const fbStoriesCard = document.getElementById('fbStoriesCard');
      if (fbStories.length) {
        fbStoriesCard.style.display = 'block';
        document.getElementById('fbStoriesTag').textContent = `${fbStories.length}`;
        document.getElementById('fbStoriesStrip').innerHTML = `
          <div class="story-strip">
            ${fbStories.map(s => `<div class="story-tile"><div class="story-tile-media">${thumbHtml(s.thumb, s.type, 'lg')}</div><div class="story-tile-foot"><strong>${esc(s.date.slice(5, 10))}</strong> · ${esc(s.type)}</div></div>`).join('')}
          </div>`;
      } else {
        fbStoriesCard.style.display = 'none';
      }

      // 5. DEMOGRAPHICS
      const igGender = (ig.demographics && ig.demographics.gender) || [];
      destroyChart('igGender');
      charts.igGender = new Chart(document.getElementById('chartIgGender'), {
        type: 'doughnut',
        data: { labels: igGender.map(x => tr.genders[x.label] || x.label), datasets: [{ data: igGender.map(x => x.value), backgroundColor: ['#0089cf', '#94a3b8', '#d62976'], borderColor: '#ffffff', borderWidth: 3 }] },
        options: { responsive: true, maintainAspectRatio: false, cutout: '62%', plugins: { legend: { position: 'bottom', labels: { color: LEGEND_COLOR, font: { size: 12, weight: '600' } } } } }
      });

      const ageOrder = ['13-17', '18-24', '25-34', '35-44', '45-54', '55-64', '65+'];
      const igAgeMap = Object.fromEntries(((ig.demographics && ig.demographics.age) || []).map(x => [x.label, x.value]));
      destroyChart('igAge');
      charts.igAge = new Chart(document.getElementById('chartIgAge'), {
        type: 'bar',
        data: { labels: ageOrder, datasets: [{ label: tr.followers, data: ageOrder.map(k => igAgeMap[k] || 0), backgroundColor: '#0089cf', borderRadius: 6 }] },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { x: { ticks: { color: AXIS_TEXT }, grid: { display: false } }, y: { ticks: { color: AXIS_TEXT }, grid: { color: GRID_COLOR } } } }
      });

      function renderGeoPair(targetId, demo, fillCls) {
        const countries = (demo && demo.country || []).slice(0, 7).map(x => ({ label: tr.countries[x.label] || x.label, value: x.value }));
        const cities = (demo && demo.city || []).slice(0, 7).map(x => ({ label: x.label.split(',').slice(0, 2).join(','), value: x.value }));
        document.getElementById(targetId).innerHTML = `
          <div><div style="font-size:0.75rem;color:var(--muted);font-weight:700;margin-bottom:10px;text-transform:uppercase;">${tr.topCountries}</div><div id="${targetId}_c" class="bar-list"></div></div>
          <div><div style="font-size:0.75rem;color:var(--muted);font-weight:700;margin-bottom:10px;text-transform:uppercase;">${tr.topCities}</div><div id="${targetId}_ct" class="bar-list"></div></div>`;
        renderBarList(`${targetId}_c`, countries, fillCls);
        renderBarList(`${targetId}_ct`, cities, fillCls);
      }
      renderGeoPair('igGeoLists', ig.demographics, 'ig');
      renderGeoPair('fbGeoLists', fb.demographics, 'fb');

      // 6. CONCLUSIONS (BILINGUAL PT / ES)
      const noteRaw = DATA.notes[mKey];
      const note = noteRaw ? (noteRaw[LANG] || noteRaw.pt || noteRaw.es || noteRaw) : null;
      const notesEl = document.getElementById('notesContainer');
      if (note && note.headline) {
        const ph = note.platform_highlights || {};
        notesEl.innerHTML = `
          <div class="headline-banner">
            <div class="eyebrow">${tr.execEyebrow} · ${fmtMonth(mKey)}</div>
            <h3>${esc(note.headline)}</h3>
          </div>
          <div class="grid-3" style="margin-bottom:16px;">
            ${(note.executive_summary || []).map(s => `<div class="card summary-card"><h4>${esc(s.title)}</h4><p>${fmtRich(s.text)}</p></div>`).join('')}
          </div>
          <div class="grid-3" style="margin-bottom:16px;">
            <div class="card"><div class="card-title"><span>${tr.readIg}</span><span class="tag">@baslac.brasil</span></div><ul class="bullet-list">${(ph.instagram || []).map(li => `<li>${fmtRich(li)}</li>`).join('')}</ul></div>
            <div class="card"><div class="card-title"><span>${tr.readAds}</span><span class="tag">Meta Ads</span></div><ul class="bullet-list">${(ph.meta_ads || []).map(li => `<li>${fmtRich(li)}</li>`).join('')}</ul></div>
            <div class="card"><div class="card-title"><span>${tr.readFb}</span><span class="tag">@baslacbrasil</span></div><ul class="bullet-list">${(ph.facebook || []).map(li => `<li>${fmtRich(li)}</li>`).join('')}</ul></div>
          </div>
          <div class="card">
            <div class="card-title"><span>${tr.planTitle}</span><span class="tag">${tr.planTag}</span></div>
            <div class="grid-2">
              ${(note.strategic_steps || []).map(st => {
                const isAlta = (st.priority || '').toLowerCase() === 'alta';
                return `<div class="action-card"><span class="prio ${isAlta ? 'alta' : 'media'}">${tr.prioLabel} ${isAlta ? tr.prioAlta : tr.prioMedia}</span><h4>${esc(st.title)}</h4><p>${fmtRich(st.action)}</p></div>`;
              }).join('')}
            </div>
          </div>`;
      } else {
        notesEl.innerHTML = `<div class="card"><div class="empty-box">${tr.noData}</div></div>`;
      }

      const builtDate = new Date(DATA.built_at).toLocaleString(tr.locale, { dateStyle: 'medium', timeStyle: 'short' });
      document.getElementById('footerNote').textContent = `${tr.builtAt}: ${builtDate} · ${tr.footerSrc}`;
    }

    function setLanguage(lang) {
      LANG = lang === 'es' ? 'es' : 'pt';
      applyStaticTranslations();
      renderMonthlyTrend();
      renderDashboard();
    }

    function exportToPdf() {
      const mKey = document.getElementById('monthSelect').value;
      const origTitle = document.title;
      document.title = `${t().pdfPrefix} - ${fmtMonth(mKey)}`;
      Object.values(charts).forEach(ch => { try { ch.resize(); } catch (e) {} });
      setTimeout(() => {
        window.print();
        setTimeout(() => {
          document.title = origTitle;
          Object.values(charts).forEach(ch => { try { ch.resize(); } catch (e) {} });
        }, 500);
      }, 150);
    }

    function init() {
      const mSel = document.getElementById('monthSelect');
      const cSel = document.getElementById('compareSelect');
      const keys = [...DATA.month_keys].reverse();

      keys.forEach(k => {
        mSel.add(new Option(fmtMonth(k), k));
        cSel.add(new Option(fmtMonth(k), k));
      });

      if (keys.length >= 1) mSel.value = keys[0];
      if (keys.length >= 2) {
        cSel.value = keys[1];
      } else {
        document.getElementById('compareToggle').checked = false;
        cSel.disabled = true;
      }

      mSel.addEventListener('change', () => {
        const idx = keys.indexOf(mSel.value);
        if (idx >= 0 && idx + 1 < keys.length) cSel.value = keys[idx + 1];
        renderDashboard();
      });
      cSel.addEventListener('change', renderDashboard);
      document.getElementById('compareToggle').addEventListener('change', (e) => {
        cSel.disabled = !e.target.checked;
        renderDashboard();
      });
      document.getElementById('btnLangPt').addEventListener('click', () => setLanguage('pt'));
      document.getElementById('btnLangEs').addEventListener('click', () => setLanguage('es'));
      document.getElementById('btnDownloadPdf').addEventListener('click', exportToPdf);

      applyStaticTranslations();
      renderMonthlyTrend();
      renderDashboard();
    }

    init();
  </script>
</body>
</html>
"""


def main() -> int:
    data = load_all_data()
    if not data["month_keys"]:
        print("[ERROR] No hay snapshots mensuales en data/months/*.json")
        return 1

    DIST_DIR.mkdir(parents=True, exist_ok=True)
    copy_assets()

    payload = json.dumps(data, ensure_ascii=False)
    payload = payload.replace("</script>", "<\\/script>")
    html = HTML_TEMPLATE.replace("__DASHBOARD_JSON__", payload)

    out_file = DIST_DIR / "index.html"
    out_file.write_text(html, encoding="utf-8")
    print(f"[OK] Dashboard baslac Brasil generado: {out_file} ({out_file.stat().st_size:,} bytes)")
    print(f"     Meses incluidos: {', '.join(data['month_keys'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
