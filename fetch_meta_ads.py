#!/usr/bin/env python3
"""
fetch_meta_ads.py — Extractor mensual de Meta Ads para baslac Brasil.
Consulta insights filtrando estrictamente por nombre de campaña (ej. 'baslac')
para cuentas compartidas, en bloques de <=30 días con subdivisión automática y
reintentos con backoff exponencial (5s / 12s / 25s).

Guarda la sección `meta_ads` dentro de data/months/YYYY-MM.json y descarga
miniaturas de anuncios localmente en assets/thumbs/YYYY-MM/ad_*.jpg.

0 dependencias externas (solo librería estándar de Python).
Uso:
  python fetch_meta_ads.py --month 2026-11
"""

import argparse
import calendar
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.json"
ENV_PATH = BASE_DIR / ".env"

BACKOFF_DELAYS = [5, 12, 25]
TRANSIENT_CODES = {1, 2, 4, 17, 32, 613, 80004}


def load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        if k.strip() and k.strip() not in os.environ:
            os.environ[k.strip()] = v.strip().strip('"').strip("'")


def fetch_json_with_retry(url: str) -> dict:
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Freehub-BaslacBR-Ads/1.0"})
            with urllib.request.urlopen(req, timeout=35) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            try:
                err_json = json.loads(body)
            except Exception:
                err_json = {"error": {"message": body, "code": e.code}}
            err_obj = err_json.get("error", {})
            is_transient = err_obj.get("is_transient", False) or err_obj.get("code") in TRANSIENT_CODES
            if (e.code in (429, 500, 502, 503, 504) or (e.code == 400 and is_transient)) and attempt < 3:
                time.sleep(BACKOFF_DELAYS[attempt])
                continue
            return {"_http_error": e.code, "error": err_obj}
        except Exception as exc:
            if attempt < 3:
                time.sleep(BACKOFF_DELAYS[attempt])
                continue
            return {"_http_error": 0, "error": {"message": str(exc)}}
    return {"_http_error": 0, "error": {"message": "Max retries exceeded"}}


def graph_get_all(base_url: str, path: str, params: dict, token: str) -> list:
    q = dict(params)
    q["access_token"] = token
    url = f"{base_url}/{path.lstrip('/')}?{urllib.parse.urlencode(q)}"
    out = []
    pages = 0
    while url and pages < 20:
        pages += 1
        res = fetch_json_with_retry(url)
        if "_http_error" in res:
            print(f"    [WARN] {path}: HTTP {res['_http_error']} - {res['error'].get('message')}")
            break
        out.extend(res.get("data", []))
        url = (res.get("paging") or {}).get("next")
    return out


def download_thumb(url: str, dest: Path) -> str:
    if not url or not url.startswith("http"):
        return ""
    if dest.exists() and dest.stat().st_size > 200:
        return dest.relative_to(BASE_DIR).as_posix()
    dest.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(2):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Freehub-BaslacBR-Ads/1.0"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                ctype = (resp.headers.get("Content-Type") or "").lower()
                if not ctype.startswith("image/"):
                    return ""
                data = resp.read()
                if len(data) < 200:
                    return ""
                dest.write_bytes(data)
                return dest.relative_to(BASE_DIR).as_posix()
        except Exception:
            if attempt == 0:
                time.sleep(1.5)
    return ""


def parse_actions(actions_list) -> dict:
    out = {}
    for a in actions_list or []:
        t = a.get("action_type")
        if t:
            try:
                out[t] = float(a.get("value", 0))
            except ValueError:
                pass
    return out


def resolve_ad_account(meta_cfg: dict, month_str: str) -> dict:
    for rule in meta_cfg.get("ad_accounts", []):
        if rule.get("from_month", "0000-00") <= month_str <= rule.get("to_month", "9999-99"):
            return rule
    return {
        "ad_account_id": meta_cfg.get("ad_account_id", ""),
        "ad_account_name": meta_cfg.get("ad_account_name", ""),
        "campaign_filter": meta_cfg.get("ad_campaign_filter", ""),
        "currency": meta_cfg.get("ad_currency", "USD"),
    }


def extract_leads(acts: dict) -> int:
    for k in ("lead", "onsite_conversion.lead_grouped", "onsite_web_lead", "offsite_conversion.fb_pixel_lead"):
        if acts.get(k):
            return int(acts[k])
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Extractor mensual Meta Ads para baslac Brasil")
    parser.add_argument("--month", required=True, help="Mes YYYY-MM (ej. 2026-11)")
    args = parser.parse_args()
    month_str = args.month.strip()

    y, m = map(int, month_str.split("-"))
    last_day = calendar.monthrange(y, m)[1]
    start_str = date(y, m, 1).isoformat()
    end_str = date(y, m, last_day).isoformat()

    load_dotenv(ENV_PATH)
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    token = os.environ.get("META_ACCESS_TOKEN", "").strip()
    if not token:
        print("[ERROR] Falta META_ACCESS_TOKEN en .env")
        return 1

    base_url = f"https://graph.facebook.com/{cfg['meta']['graph_version']}"
    acc_rule = resolve_ad_account(cfg["meta"], month_str)
    act_id = acc_rule["ad_account_id"]
    act_name = acc_rule.get("ad_account_name", "")
    camp_filter = (acc_rule.get("campaign_filter") or "").lower().strip()
    currency = acc_rule.get("currency", "USD")

    month_path = BASE_DIR / "data" / "months" / f"{month_str}.json"
    if not month_path.exists():
        print(f"[ERROR] Primero ejecutá fetch_meta_data.py --month {month_str}")
        return 1

    print("=" * 72)
    print(f"  BASLAC BRASIL — META ADS: {month_str} ({start_str} a {end_str})")
    print(f"  Cuenta: {act_name} ({act_id}) | Filtro: '{camp_filter or 'TODAS'}' | Moneda: {currency}")
    print("=" * 72)

    filtering = []
    if camp_filter:
        filtering.append({"field": "campaign.name", "operator": "CONTAIN", "value": camp_filter})

    base_params = {
        "time_range": json.dumps({"since": start_str, "until": end_str}),
        "limit": 100,
    }
    if filtering:
        base_params["filtering"] = json.dumps(filtering)

    # 1. Campañas
    camp_rows = graph_get_all(base_url, f"{act_id}/insights", {
        **base_params,
        "level": "campaign",
        "fields": "campaign_id,campaign_name,objective,spend,impressions,reach,frequency,clicks,inline_link_clicks,cpc,ctr,cpm,actions",
    }, token)

    campaigns = []
    for r in camp_rows:
        acts = parse_actions(r.get("actions"))
        spend = round(float(r.get("spend", 0) or 0), 2)
        impr = int(float(r.get("impressions", 0) or 0))
        reach = int(float(r.get("reach", 0) or 0))
        clicks = int(float(r.get("clicks", 0) or 0))
        link_clicks = int(float(r.get("inline_link_clicks", 0) or acts.get("link_click", 0) or 0))
        lpv = int(acts.get("landing_page_view", 0))
        post_eng = int(acts.get("post_engagement", 0))
        leads = extract_leads(acts)
        ig_visits = int(acts.get("instagram_profile_visit", 0) or acts.get("onsite_conversion.instagram_profile_visit", 0))
        campaigns.append({
            "id": r.get("campaign_id", ""),
            "name": r.get("campaign_name", ""),
            "objective": r.get("objective", ""),
            "spend": spend,
            "impressions": impr,
            "reach": reach,
            "frequency": round(float(r.get("frequency", 0) or 0), 2),
            "clicks": clicks,
            "link_clicks": link_clicks,
            "landing_page_views": lpv,
            "post_engagements": post_eng,
            "leads": leads,
            "cpl": round(spend / leads, 2) if leads > 0 else 0.0,
            "ig_profile_visits": ig_visits,
            "cpc": round(spend / clicks, 4) if clicks > 0 else 0.0,
            "cpc_link": round(spend / link_clicks, 4) if link_clicks > 0 else 0.0,
            "ctr": round((clicks / impr) * 100, 2) if impr > 0 else 0.0,
            "ctr_link": round((link_clicks / impr) * 100, 2) if impr > 0 else 0.0,
            "cpm": round((spend / impr) * 1000, 2) if impr > 0 else 0.0,
            "actions": acts,
        })
    campaigns.sort(key=lambda x: x["spend"], reverse=True)

    # 2. Serie diaria (en 1 bloque <=31d, con subdivisión si superara 30d)
    d1 = date(y, m, 1)
    d_end = date(y, m, last_day)
    chunks = []
    cur = d1
    while cur <= d_end:
        nxt = min(cur + timedelta(days=27), d_end)
        chunks.append((cur.isoformat(), nxt.isoformat()))
        cur = nxt + timedelta(days=1)

    daily_map = {}
    for cs, ce in chunks:
        dp = {
            "level": "campaign",
            "time_increment": 1,
            "time_range": json.dumps({"since": cs, "until": ce}),
            "fields": "date_start,spend,impressions,reach,clicks,inline_link_clicks,actions",
            "limit": 200,
        }
        if filtering:
            dp["filtering"] = json.dumps(filtering)
        rows = graph_get_all(base_url, f"{act_id}/insights", dp, token)
        for r in rows:
            ds = r.get("date_start", "")
            if not ds:
                continue
            acts = parse_actions(r.get("actions"))
            entry = daily_map.setdefault(ds, {
                "date": ds, "spend": 0.0, "impressions": 0, "reach": 0,
                "clicks": 0, "link_clicks": 0, "post_engagements": 0,
            })
            entry["spend"] = round(entry["spend"] + float(r.get("spend", 0) or 0), 2)
            entry["impressions"] += int(float(r.get("impressions", 0) or 0))
            entry["reach"] += int(float(r.get("reach", 0) or 0))
            entry["clicks"] += int(float(r.get("clicks", 0) or 0))
            entry["link_clicks"] += int(float(r.get("inline_link_clicks", 0) or acts.get("link_click", 0) or 0))
            entry["post_engagements"] += int(acts.get("post_engagement", 0))
    daily = [daily_map[k] for k in sorted(daily_map.keys())]

    # 3. Anuncios (nivel Ad) + miniaturas descargadas en local
    ad_rows = graph_get_all(base_url, f"{act_id}/insights", {
        **base_params,
        "level": "ad",
        "fields": "ad_id,ad_name,adset_name,campaign_name,spend,impressions,reach,clicks,inline_link_clicks,ctr,cpc,cpm,actions",
    }, token)
    thumbs_dir = BASE_DIR / "assets" / "thumbs" / month_str
    ads = []
    for r in ad_rows:
        ad_id = r.get("ad_id", "")
        acts = parse_actions(r.get("actions"))
        spend = round(float(r.get("spend", 0) or 0), 2)
        impr = int(float(r.get("impressions", 0) or 0))
        reach = int(float(r.get("reach", 0) or 0))
        clicks = int(float(r.get("clicks", 0) or 0))
        link_clicks = int(float(r.get("inline_link_clicks", 0) or acts.get("link_click", 0) or 0))

        # Traer miniatura del creativo
        local_thumb = ""
        if ad_id:
            ad_meta_url = f"{base_url}/{ad_id}?{urllib.parse.urlencode({'fields': 'creative{thumbnail_url,image_url}', 'access_token': token})}"
            ad_meta = fetch_json_with_retry(ad_meta_url)
            cr = ad_meta.get("creative") or {}
            t_url = cr.get("image_url") or cr.get("thumbnail_url") or ""
            if t_url:
                local_thumb = download_thumb(t_url, thumbs_dir / f"ad_{ad_id}.jpg")

        ads.append({
            "id": ad_id,
            "name": r.get("ad_name", ""),
            "adset_name": r.get("adset_name", ""),
            "campaign_name": r.get("campaign_name", ""),
            "thumb": local_thumb,
            "spend": spend,
            "impressions": impr,
            "reach": reach,
            "clicks": clicks,
            "link_clicks": link_clicks,
            "post_engagements": int(acts.get("post_engagement", 0)),
            "ctr": round((clicks / impr) * 100, 2) if impr > 0 else 0.0,
            "ctr_link": round((link_clicks / impr) * 100, 2) if impr > 0 else 0.0,
            "cpc": round(spend / clicks, 4) if clicks > 0 else 0.0,
            "cpc_link": round(spend / link_clicks, 4) if link_clicks > 0 else 0.0,
            "cpm": round((spend / impr) * 1000, 2) if impr > 0 else 0.0,
        })
    ads.sort(key=lambda x: x["spend"], reverse=True)

    # 4. Breakdown por Edad
    age_rows = graph_get_all(base_url, f"{act_id}/insights", {
        **base_params,
        "level": "campaign",
        "breakdowns": "age",
        "fields": "spend,impressions,reach,clicks,inline_link_clicks",
    }, token)
    age_map = {}
    for r in age_rows:
        k = r.get("age", "N/D")
        e = age_map.setdefault(k, {"label": k, "spend": 0.0, "impressions": 0, "clicks": 0, "link_clicks": 0})
        e["spend"] = round(e["spend"] + float(r.get("spend", 0) or 0), 2)
        e["impressions"] += int(float(r.get("impressions", 0) or 0))
        e["clicks"] += int(float(r.get("clicks", 0) or 0))
        e["link_clicks"] += int(float(r.get("inline_link_clicks", 0) or 0))
    by_age = sorted(age_map.values(), key=lambda x: x["label"])

    # 5. Breakdown por Región (Estados de Brasil)
    reg_rows = graph_get_all(base_url, f"{act_id}/insights", {
        **base_params,
        "level": "campaign",
        "breakdowns": "region",
        "fields": "spend,impressions,clicks,inline_link_clicks",
    }, token)
    reg_map = {}
    for r in reg_rows:
        k = r.get("region", "N/D")
        e = reg_map.setdefault(k, {"label": k, "spend": 0.0, "impressions": 0, "clicks": 0, "link_clicks": 0})
        e["spend"] = round(e["spend"] + float(r.get("spend", 0) or 0), 2)
        e["impressions"] += int(float(r.get("impressions", 0) or 0))
        e["clicks"] += int(float(r.get("clicks", 0) or 0))
        e["link_clicks"] += int(float(r.get("inline_link_clicks", 0) or 0))
    by_region = sorted(reg_map.values(), key=lambda x: x["spend"], reverse=True)[:10]

    # 6. Breakdown por Plataforma (Instagram vs Facebook)
    plat_rows = graph_get_all(base_url, f"{act_id}/insights", {
        **base_params,
        "level": "campaign",
        "breakdowns": "publisher_platform",
        "fields": "spend,impressions,clicks,inline_link_clicks",
    }, token)
    plat_map = {}
    for r in plat_rows:
        k = r.get("publisher_platform", "N/D")
        e = plat_map.setdefault(k, {"label": k, "spend": 0.0, "impressions": 0, "clicks": 0, "link_clicks": 0})
        e["spend"] = round(e["spend"] + float(r.get("spend", 0) or 0), 2)
        e["impressions"] += int(float(r.get("impressions", 0) or 0))
        e["clicks"] += int(float(r.get("clicks", 0) or 0))
        e["link_clicks"] += int(float(r.get("inline_link_clicks", 0) or 0))
    by_platform = sorted(plat_map.values(), key=lambda x: x["spend"], reverse=True)

    # Totales consolidados
    tot_spend = round(sum(c["spend"] for c in campaigns), 2)
    tot_impr = sum(c["impressions"] for c in campaigns)
    tot_reach = sum(c["reach"] for c in campaigns)
    tot_clicks = sum(c["clicks"] for c in campaigns)
    tot_link = sum(c["link_clicks"] for c in campaigns)
    tot_lpv = sum(c["landing_page_views"] for c in campaigns)
    tot_eng = sum(c["post_engagements"] for c in campaigns)
    tot_leads = sum(c.get("leads", 0) for c in campaigns)
    tot_ig_vis = sum(c["ig_profile_visits"] for c in campaigns)

    meta_ads_block = {
        "account_id": act_id,
        "account_name": act_name,
        "campaign_filter": camp_filter,
        "currency": currency,
        "summary": {
            "spend": tot_spend,
            "impressions": tot_impr,
            "reach": tot_reach,
            "frequency": round(tot_impr / tot_reach, 2) if tot_reach > 0 else 0.0,
            "clicks": tot_clicks,
            "link_clicks": tot_link,
            "landing_page_views": tot_lpv,
            "post_engagements": tot_eng,
            "leads": tot_leads,
            "cpl": round(tot_spend / tot_leads, 2) if tot_leads > 0 else 0.0,
            "ig_profile_visits": tot_ig_vis,
            "ctr": round((tot_clicks / tot_impr) * 100, 2) if tot_impr > 0 else 0.0,
            "ctr_link": round((tot_link / tot_impr) * 100, 2) if tot_impr > 0 else 0.0,
            "cpc": round(tot_spend / tot_clicks, 4) if tot_clicks > 0 else 0.0,
            "cpc_link": round(tot_spend / tot_link, 4) if tot_link > 0 else 0.0,
            "cpm": round((tot_spend / tot_impr) * 1000, 2) if tot_impr > 0 else 0.0,
            "campaigns_count": len(campaigns),
            "ads_count": len(ads),
        },
        "campaigns": campaigns,
        "daily": daily,
        "ads": ads,
        "by_age": by_age,
        "by_region": by_region,
        "by_platform": by_platform,
    }

    snap = json.loads(month_path.read_text(encoding="utf-8"))
    snap["meta_ads"] = meta_ads_block
    month_path.write_text(json.dumps(snap, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"  [OK] Meta Ads {month_str} guardado en {month_path.name}")
    print(f"       Inversión: {currency} {tot_spend:.2f} | Impr: {tot_impr:,} | Alcance: {tot_reach:,}")
    print(f"       Clics: {tot_clicks:,} (Link clicks: {tot_link:,} | CTR link: {meta_ads_block['summary']['ctr_link']}% | CPC link: {currency} {meta_ads_block['summary']['cpc_link']:.3f})")
    print(f"       Campañas: {len(campaigns)} | Anuncios: {len(ads)} | Regiones: {len(by_region)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
