import functools,json
from pathlib import Path
from threading import Thread
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from urllib.parse import urlparse,parse_qs
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass

def main():
    server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(ROOT)))
    Thread(target=server.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{server.server_port}'
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(channel='msedge',headless=True)
            for role in ['VENDEDOR','SUPERVISOR','COORDINADOR','ADMINISTRADOR PDV','CALL CENTER','SUPERNUMERARIO']:
                page=browser.new_page(viewport={'width':1400,'height':1000},locale='es-CO');errors=[];calls=[]
                page.on('pageerror',lambda e:errors.append(str(e)))
                page.add_init_script(f"localStorage.setItem('access_token','prueba');localStorage.setItem('cargo_usuario',{json.dumps(role)});localStorage.setItem('documento_usuario','10');")
                names=['ABRILAR DICIEMBRE','UMBRELLA DICIEMBRE']
                def responder(route):
                    u=route.request.url
                    if u.startswith(url):route.continue_();return
                    calls.append(u);data={};fecha=parse_qs(urlparse(u).query).get('fecha',[''])[0]
                    selected=[] if fecha=='2027-01' else names[:1] if fecha=='2026-11' else names
                    if '/personal/mi-perfil' in u:data={'sincronizado':False}
                    elif '/notificaciones' in u:data={'notificaciones':[]}
                    elif '/banners' in u:data={'banners':[]}
                    elif '/lideres/mis-equipos' in u:
                        data={'dinamicas_lider':[dict(nombre=n,unidad='Unds',sin_cuota=True,alcance={'tipo':'productos','productos':['A','B']},sucursales=[dict(nombre_pdv='Sucursal autorizada',actual=7,rotacion_personal=2)]) for n in selected]}
                    elif '/comisiones/mis-dinamicas' in u:
                        data={'dinamicas':[dict(nombre=n,producto=prod,actual=2,meta=0,sin_cuota=True,unidad='Unds',alcance={'tipo':'productos','productos':[prod]}) for n in selected for prod in ['A','B']]}
                    elif '/comisiones/mis-datos' in u:
                        data={'comisiones':[dict(laboratorio=n,monto=3000,unidad_label='puntos') for n in selected]}
                    route.fulfill(content_type='application/json',body=json.dumps(data),headers={'Access-Control-Allow-Origin':'*'})
                page.route('**/*',responder);page.goto(url+'/dashboard.html')
                view='lideres' if role in ['SUPERVISOR','COORDINADOR','ADMINISTRADOR PDV'] else 'dinamicas'
                container=page.locator('#containerLideres' if view=='lideres' else '#tableDinamicas')
                select=page.locator(f'#{view}SelectDinamica');clear=page.locator(f'#{view}LimpiarFiltros')
                expect(select).to_be_visible();expect(select.locator('option')).to_have_count(3)
                expect(container.locator('.accordion-item')).to_have_count(2)
                before=len([c for c in calls if '/mis-' in c])
                select.select_option(names[1])
                expect(container.locator('.accordion-item')).to_have_count(1)
                expect(container).to_contain_text(names[1]);expect(container).not_to_contain_text(names[0])
                expect(container.locator('.accordion-content')).to_be_visible()
                assert len([c for c in calls if '/mis-' in c])==before,'Filtrar no debe volver a consultar datos.'
                if view=='lideres':
                    expect(page.locator('#informeDinamica')).to_have_value(names[1])
                    page.locator('#informeTipo').select_option('actual')
                    with page.expect_request('**/informes/dinamicas.xlsx?*') as req:
                        page.locator('#descargarInforme').click()
                    assert parse_qs(urlparse(req.value.url).query)['dinamica']==[names[1]]
                else:expect(page.locator('#totalGeneral')).to_contain_text('4 unidades')
                for width in [390,320,1400]:
                    page.set_viewport_size({'width':width,'height':1000});expect(select).to_be_visible()
                    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(role,width)
                clear.click();expect(container.locator('.accordion-item')).to_have_count(2)
                expect(clear).to_be_disabled()
                select.select_option(names[0]);page.evaluate('verDinamicaNotificada({dinamica:"UMBRELLA DICIEMBRE"})')
                expect(select).to_have_value(names[1]);expect(container.locator('.accordion-item')).to_have_count(1)
                if role in ['VENDEDOR','ADMINISTRADOR PDV','CALL CENTER','SUPERNUMERARIO']:
                    page.locator('#tab-comisiones').click()
                    ps=page.locator('#comisionesSelectDinamica');expect(ps.locator('option')).to_have_count(3)
                    ps.select_option(names[0]);expect(page.locator('#tableBody tr')).to_have_count(1)
                    expect(page.locator('#totalGeneral')).to_contain_text('3.000')
                    page.locator('#comisionesLimpiarFiltros').click();expect(page.locator('#totalGeneral')).to_contain_text('6.000')
                    page.locator('#tab-'+view).click();expect(select).to_have_value(names[1])
                page.locator('#fechaFiltro').fill('2026-11');page.locator('#fechaFiltro').dispatch_event('change')
                expect(select.locator('option')).to_have_count(2);expect(select).to_have_value('')
                expect(container).not_to_contain_text(names[1])
                page.locator('#fechaFiltro').fill('2027-01');page.locator('#fechaFiltro').dispatch_event('change')
                expect(select).to_be_disabled();expect(container.locator('.accordion-item')).to_have_count(0)
                assert not errors,errors
                page.close();print(role,': filtro, limpieza, periodo, avisos y movil verificados.',flush=True)
            browser.close()
    finally:server.shutdown()
if __name__=='__main__':main()
