from qa import *
from playwright.sync_api import sync_playwright
e = Ev("CP-09_multiples"); e.w("CP-09 complemento: carga de múltiples archivos (ERS v2.0, sección 2.2)", time.strftime("%Y-%m-%d %H:%M"))
TM = login("qa_medico1"); EX = IDS["EX_A3"]
def cnt(): return int(sql(f"select count(*) from documentos_examen where examen_medico_id={EX}").split("\n")[2])
def up(files, label):
    c0=cnt(); fs=[("documentos",(n,open(DAT+"/"+src,"rb"),m)) for n,src,m in files]
    r=api("POST","/documentos",token=TM,data={"examen_medico_id":EX,"paciente_id":1},files=fs,timeout=180)
    e.w(f"{label}: {short(r,220)} | documentos del examen antes {c0} -> después {cnt()}"); return r
pdf=("application/pdf")
e.step(1,"2 PDF en una sola petición"); up([("multi_a.pdf","resultado_examen_v1.pdf",pdf),("multi_b.pdf","resultado_examen_v2.pdf",pdf)],"2 PDF")
e.step(2,"10 PDF (límite declarado)"); up([(f"lote10_{i:02d}.pdf","resultado_examen_v1.pdf",pdf) for i in range(10)],"10 PDF")
e.step(3,"11 PDF (sobre el límite)"); up([(f"lote11_{i:02d}.pdf","resultado_examen_v1.pdf",pdf) for i in range(11)],"11 PDF")
e.step(4,"mezcla: 1 PDF válido + 1 JPG"); up([("mezcla_ok.pdf","resultado_examen_v1.pdf",pdf),("mezcla.jpg","radiografia.jpg","image/jpeg")],"PDF + JPG")
e.step(5,"mezcla: 1 PDF válido + 1 PDF de 11 MB"); up([("mezcla_ok2.pdf","resultado_examen_v1.pdf",pdf),("grande.pdf","resultado_grande.pdf",pdf)],"PDF + PDF 11 MB")
e.step(6,"campo antiguo 'documento' (clientes de la versión anterior)")
r=api("POST","/documentos",token=TM,data={"examen_medico_id":EX,"paciente_id":1},files={"documento":("viejo.pdf",open(DAT+"/resultado_examen_v1.pdf","rb"),pdf)}); e.w("campo 'documento':",short(r,200))
e.step(7,"tiempos: subida de 2 PDF de 2 MB y descarga (RF-4.4, umbral 10 s)")
t0=time.time(); r=up([("t1.pdf","resultado_examen.pdf",pdf),("t2.pdf","resultado_examen.pdf",pdf)],"2 PDF de 2 MB"); e.w("tiempo de subida (s):",round(time.time()-t0,2))
ids=[d["id"] for d in r.json().get("documentos",[])]
for i in ids:
    x=api("GET",f"/documentos/{i}",token=TM); e.w(f"descarga doc {i}: HTTP {x.status_code} {x.elapsed_s}s SHA-256 igual al original: {sha_b(x.content)==sha(DAT+'/resultado_examen.pdf')}")
e.step(8,"UI: seleccionar 3 PDF a la vez en el detalle del examen (MED1)")
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(); pg.set_viewport_size({"width":1500,"height":1100})
    pg.on("response", lambda r: e.w("  respuesta UI:",r.status,r.request.method,r.url,r.text()[:200]) if r.request.method=="POST" and "/documentos" in r.url else None)
    pg.goto(WEB+"/login"); pg.get_by_label("Nombre de usuario").fill("qa_medico1"); pg.get_by_label("Contraseña").fill(PW["qa_medico1"]); pg.get_by_role("button",name="Entrar").click(); pg.wait_for_url("**/home",timeout=15000)
    pg.goto(WEB+f"/examenes/{EX}"); pg.wait_for_timeout(4000); c0=cnt()
    pg.get_by_role("button",name="Subir Documentos").click(); pg.wait_for_timeout(800)
    e.w("texto del diálogo:",pg.get_by_role("dialog").inner_text().replace("\n"," | "))
    pg.locator("input[type=file]").set_input_files([DAT+"/resultado_examen_v1.pdf",DAT+"/resultado_examen_v2.pdf",DAT+"/resultado_eliminar.pdf"]); pg.wait_for_timeout(6000)
    e.w("toasts:",pg.locator("[data-sonner-toast]").all_inner_texts()); e.w("documentos del examen:",c0,"->",cnt())
    pg.screenshot(path=os.path.join(EVD,"CP-09_multiples_ui.png")); b.close()
e.step(9,"auditoría"); e.w(sql("select id,usuario_id,accion from auditoria where accion ilike 'DOCUMENTOS_CREAR%' order by id desc limit 8"))
