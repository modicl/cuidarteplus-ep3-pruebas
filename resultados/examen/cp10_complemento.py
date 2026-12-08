from qa import *
import re
from playwright.sync_api import sync_playwright
e = Ev("CP-10_complemento_descarga"); e.w("CP-10 complemento (ETB)", time.strftime("%Y-%m-%d %H:%M"))
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(accept_downloads=True); pg.set_viewport_size({"width":1500,"height":1100})
    resp=[]; pg.on("response", lambda r: resp.append((r.status,r.request.method,r.url)) if "/examenes" in r.url or "/documentos" in r.url else None)
    pg.goto(WEB+"/login"); pg.get_by_label("Nombre de usuario").fill("paciente"); pg.get_by_label("Contraseña").fill(PW["paciente"]); pg.get_by_role("button",name="Entrar").click(); pg.wait_for_url("**/home",timeout=15000)
    e.step(1,"abrir detalle /examenes/EX_A1 como paciente y registrar respuestas de la API")
    resp.clear(); pg.goto(WEB+f"/examenes/{IDS['EX_A1']}"); pg.wait_for_timeout(6000)
    e.w("URL final:",pg.url); e.w("respuestas:",resp); e.w("toasts:",pg.locator("[data-sonner-toast]").all_inner_texts())
    pg.screenshot(path=os.path.join(EVD,"CP-10_complemento_detalle_paciente.png"))
    e.step(2,"descarga desde Mis Resultados (acordeón)")
    pg.goto(WEB+"/mis-resultados"); pg.wait_for_timeout(6000)
    cards=pg.locator(".MuiAccordion-root"); e.w("tarjetas:",cards.count())
    ok=False
    for i in range(cards.count()):
        cards.nth(i).locator(".MuiAccordionSummary-root").click(); pg.wait_for_timeout(1200)
        btn=cards.nth(i).get_by_role("button",name=re.compile("resultado_examen\.pdf|Descargar",re.I)) if False else cards.nth(i).locator("button",has_text=re.compile("resultado_examen\.pdf|Descargar",re.I))
        if btn.count():
            pg.screenshot(path=os.path.join(EVD,"CP-10_complemento_mis_resultados.png"))
            with pg.expect_download(timeout=20000) as d: btn.first.click()
            f=os.path.join(EVD,"CP-10_descarga_ui_mis_resultados.pdf"); d.value.save_as(f)
            e.w(f"tarjeta {i}: descarga {d.value.suggested_filename} SHA-256 {sha(f)} | original {sha(DAT+'/resultado_examen.pdf')}"); ok=True; break
    e.w("¿descarga posible desde Mis Resultados?",ok)
    b.close()
