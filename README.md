# baslac Brasil — Dashboard Social Media Orgánico

Dashboard ejecutivo interactivo de **Instagram (`@baslac.brasil`)** y **Facebook (`@baslacbrasil`)** basado en cortes mensuales congelados (del 1° al último día de cada mes), con tema claro, comparador intermensual, exportación a PDF, archivo local de miniaturas, importación opcional de CSVs de Metricool y conclusiones estratégicas por mes.

Desarrollado por **Freehub**.

---

## Cómo sumar un mes nuevo (ej. Diciembre 2026)

1. **Token temporal:** Generá un token temporal en Meta Graph API Explorer (con `pages_show_list`, `pages_read_engagement`, `read_insights`, `instagram_basic`, `instagram_manage_insights`) y pegalo en `.env` (`META_ACCESS_TOKEN=...`).
2. **CSVs opcionales de Metricool:** Creá `imports/2026-12/` y dejá ahí los CSV exportados de Metricool (ej. `instagram-stories_*.csv`, `facebook-posts_*.csv`, `facebook-stories_*.csv`).
3. **Ejecutar el corte mensual:**
   ```powershell
   python update_all.py --month 2026-12
   ```
4. **Notas estratégicas:** Creá `data/notes/2026-12.json` y recompilá con:
   ```powershell
   python update_all.py --build-only
   ```
5. **Publicar en GitHub Pages:**
   ```powershell
   git add .
   git commit -m "Agregar cierre 2026-12"
   git push
   ```
