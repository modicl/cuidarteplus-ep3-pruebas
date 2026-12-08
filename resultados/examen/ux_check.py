from qa import *
import re
from playwright.sync_api import sync_playwright
e = Ev("UX_verificacion"); e.w("Verificación de hallazgos de usabilidad (entrevistas)", time.strftime("%Y-%m-%d %H:%M"))
AUDIT = """()=>{
 const vis=el=>{const r=el.getBoundingClientRect();const s=getComputedStyle(el);return r.width>0&&r.height>0&&s.visibility!=='hidden'&&s.display!=='none'};
 const name=el=>(el.getAttribute('aria-label')||el.getAttribute('aria-labelledby')&&document.getElementById(el.getAttribute('aria-labelledby'))?.innerText||el.innerText||el.getAttribute('title')||el.querySelector('img')?.alt||'').trim();
 const inter=[...document.querySelectorAll('a,button,[role=button],input,select,textarea,[role=tab],[role=menuitem]')].filter(vis);
 const small=inter.map(el=>{const r=el.getBoundingClientRect();return {tag:el.tagName,name:name(el).slice(0,40),w:Math.round(r.width),h:Math.round(r.height)}}).filter(x=>x.w<44||x.h<44);
 const noname=inter.filter(el=>!name(el)).map(el=>({tag:el.tagName,html:el.outerHTML.slice(0,120)}));
 const undef=inter.filter(el=>/undefined/.test(name(el))).map(el=>({tag:el.tagName,aria:el.getAttribute('aria-label'),href:el.getAttribute('href')}));
 let min=99,cnt12=0,tot=0; const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT); let n;
 const sizes={}; while(n=walker.nextNode()){ if(!n.textContent.trim()) continue; const p=n.parentElement; if(!p||!vis(p)) continue; const fs=parseFloat(getComputedStyle(p).fontSize); tot++; if(fs<12) cnt12++; if(fs<min) min=fs; sizes[fs]=(sizes[fs]||0)+1 }
 return {lang:document.documentElement.lang,minFont:min,textosMenorA12:cnt12,textosTotal:tot,sizes,small,noname,undef,scrollW:document.documentElement.scrollWidth,innerW:innerWidth}}"""
with sync_playwright() as p:
    b = p.chromium.launch()
    # 1) Guía inicial
    pg = b.new_page(viewport={"width":1400,"height":900}); pg.goto(WEB+"/login"); pg.wait_for_timeout(1500)
    pg.get_by_role("button", name=re.compile("Guía inicial")).click(); pg.wait_for_timeout(800)
    t = pg.get_by_role("dialog").inner_text(); e.w("1) Guía inicial (visible sin iniciar sesión). Menciona credenciales:", all(k in t for k in ["admin","medico","paciente"])); e.w("   Texto:", t[:420].replace("\n"," | ")); pg.screenshot(path=os.path.join(EVD,"UX_guia_inicial.png"))
    for u,pw in [("admin","admin"),("medico","medico"),("paciente","paciente")]:
        r = api("POST","/autenticacion/login",body={"nombre_usuario":u,"password":pw}); e.w(f"   login {u}/{pw} en este ambiente: HTTP {r.status_code}")
    pg.close()
    # 2) toast
    pg = b.new_page(viewport={"width":1400,"height":900}); pg.goto(WEB+"/login"); pg.get_by_label("Nombre de usuario").fill("qa_medico1"); pg.get_by_label("Contraseña").fill("mala-clave")
    pg.get_by_role("button", name="Entrar").click(); t0=time.time(); seen=None; gone=None; txt=None
    for _ in range(120):
        n = pg.locator("[data-sonner-toast]").count()
        if n and seen is None: seen=time.time()-t0; txt=pg.locator("[data-sonner-toast]").all_inner_texts()
        if seen is not None and n==0: gone=time.time()-t0; break
        time.sleep(0.1)
    e.w(f"2) Toast de error: aparece a los {round(seen,2) if seen else None} s, desaparece a los {round(gone,2) if gone else None} s (duración visible ≈ {round(gone-seen,1) if gone and seen else None} s); textos: {txt}")
    pg.close()
    # 3) móvil
    ctx = b.new_context(viewport={"width":375,"height":812}, device_scale_factor=2, is_mobile=True, has_touch=True); pg = ctx.new_page(); pg.goto(WEB+"/login"); pg.wait_for_timeout(1500)
    box = pg.evaluate("()=>{const f=document.querySelector('form');const r=f.getBoundingClientRect();return {formTop:Math.round(r.top),formBottom:Math.round(r.bottom),vh:innerHeight, bodyH:document.body.scrollHeight}}")
    e.w("3a) Login móvil 375x812:", box); pg.screenshot(path=os.path.join(EVD,"UX_movil_login.png"))
    e.w("   Auditoría de accesibilidad del login (móvil):", json.dumps(pg.evaluate(AUDIT),ensure_ascii=False)[:900])
    pg.get_by_label("Nombre de usuario").fill("paciente"); pg.get_by_label("Contraseña").fill(PW["paciente"]); pg.get_by_role("button",name="Entrar").click(); pg.wait_for_url("**/home",timeout=20000)
    pg.goto(WEB+"/examenes"); pg.wait_for_timeout(9000)
    e.w("3b) /examenes en móvil:", pg.evaluate("()=>({scrollW:document.documentElement.scrollWidth,innerW:innerWidth})"))
    btns = pg.evaluate("()=>[...document.querySelectorAll('button[aria-label*=\"Ver detalles\"]')].map(b=>{const r=b.getBoundingClientRect();return {x:Math.round(r.left),w:Math.round(r.width),visibleEnPantalla:r.left>=0&&r.right<=innerWidth}})")
    e.w("   Botones 'Ver detalles' (ojo):", btns[:3], "| total", len(btns)); pg.screenshot(path=os.path.join(EVD,"UX_movil_examenes.png"))
    url0 = pg.url; pg.locator("tbody tr").first.click(); pg.wait_for_timeout(1500); e.w("   Tocar la fila: URL antes/después:", url0, pg.url, "-> abre el examen:", pg.url!=url0)
    e.w("   Auditoría de accesibilidad de /examenes (móvil):", json.dumps(pg.evaluate(AUDIT),ensure_ascii=False)[:1400])
    ctx.close()
    # 4) escritorio
    pg = b.new_page(viewport={"width":1400,"height":900}); pg.goto(WEB+"/login"); pg.get_by_label("Nombre de usuario").fill("paciente"); pg.get_by_label("Contraseña").fill(PW["paciente"]); pg.get_by_role("button",name="Entrar").click(); pg.wait_for_url("**/home",timeout=20000); pg.wait_for_timeout(4000)
    a = pg.evaluate(AUDIT); e.w("4a) /home escritorio:", json.dumps(a,ensure_ascii=False)[:1600])
    pg.goto(WEB+"/examenes"); t0=time.time(); pg.wait_for_selector("text=Cargando", timeout=3000) if False else None
    cargando = pg.locator("text=Cargando").count()>0; pg.wait_for_timeout(1000); e.w("4b) /examenes: ¿se ve 'Cargando…' a 1 s?", pg.locator("text=/Cargando/").count()>0)
    for _ in range(80):
        if pg.locator("tbody tr").count()>0: break
        time.sleep(0.2)
    e.w(f"   La lista aparece a los {round(time.time()-t0,1)} s"); a = pg.evaluate(AUDIT); e.w("   Auditoría /examenes escritorio:", json.dumps(a,ensure_ascii=False)[:1500])
    filas = pg.locator("tbody tr").all_inner_texts(); e.w("   Filas visibles (texto):", [f.replace("\n"," | ")[:70] for f in filas[:7]]); pg.screenshot(path=os.path.join(EVD,"UX_examenes_escritorio.png"))
    b.close()
print(restore())
