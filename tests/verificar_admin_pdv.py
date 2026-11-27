import functools,json
from pathlib import Path
from threading import Thread
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass

def main():
    server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(ROOT)))
    Thread(target=server.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{server.server_port}'
    with sync_playwright() as p:
        browser=p.chromium.launch(channel='msedge',headless=True)
        for role in ['ADMINISTRADOR PDV','SUPERVISOR','VENDEDOR']:
            page=browser.new_page(viewport={'width':1400,'height':1000});errors=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.add_init_script(f"localStorage.setItem('access_token','prueba');localStorage.setItem('cargo_usuario','{role}');localStorage.setItem('documento_usuario','10');")
            def responder(route):
                u=route.request.url
                if u.startswith(url):route.continue_();return
                data={}
                if '/lideres/mis-equipos' in u:
                    ds=[]
                    for name,solo,personal in [('Con cuota',False,3),('Solo rotacion',True,0)]:
                        suc=dict(nombre_pdv='PDV A',actual=9,meta=10,faltante=1,progreso=90)
                        if role=='ADMINISTRADOR PDV':suc['rotacion_personal']=personal
                        ds.append(dict(nombre=name,sin_cuota=solo,unidad='Unds',alcance={'tipo':'producto','productos':['Producto A']},sucursales=[suc]))
                    data={'dinamicas_lider':ds}
                elif '/comisiones/mis-datos' in u:data={'comisiones':[{'laboratorio':'Laboratorio A','unidad_label':'puntos','monto':18000}]}
                elif '/comisiones/mis-dinamicas' in u:data={'dinamicas':[]}
                elif '/notificaciones' in u:data={'notificaciones':[]}
                elif '/banners' in u:data={'banners':[]}
                elif '/personal/mi-perfil' in u:data={'sincronizado':False}
                route.fulfill(content_type='application/json',body=json.dumps(data),headers={'Access-Control-Allow-Origin':'*'})
            page.route('**/*',responder);page.goto(url+'/dashboard.html')
            if role=='ADMINISTRADOR PDV':
                expect(page.locator('#tab-lideres')).to_contain_text('Gestión del PDV')
                expect(page.locator('#tab-comisiones')).to_be_visible()
                expect(page.locator('#tab-dinamicas')).to_be_hidden()
                badges=page.locator('#containerLideres .rotacion-personal-pdv')
                expect(badges).to_have_count(2)
                expect(badges.nth(0)).to_contain_text('Mis unidades rotadas')
                expect(badges.nth(0).locator('strong')).to_have_text('3')
                expect(badges.nth(1).locator('strong')).to_have_text('0')
                # Expand cards if the product fixture requires an accordion.
                page.locator('#containerLideres .accordion-item').evaluate_all("els=>els.forEach(e=>e.classList.add('active'))")
                for width in [1400,390,320]:
                    page.set_viewport_size({'width':width,'height':1000});expect(badges.first).to_be_visible()
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),width
                page.locator('#tab-comisiones').click()
                expect(page.locator('#tableBody')).to_contain_text('18.000')
                expect(page.locator('#view-lideres')).to_be_hidden()
                expect(page.locator('#view-comisiones .rotacion-personal-pdv')).to_have_count(0)
                page.locator('#tab-lideres').click();expect(badges).to_have_count(2)
            elif role=='SUPERVISOR':
                expect(page.locator('#tab-comisiones')).to_be_hidden()
                expect(page.locator('.rotacion-personal-pdv')).to_have_count(0)
            else:
                expect(page.locator('#tab-comisiones')).to_be_visible()
                expect(page.locator('#tab-lideres')).to_be_hidden()
            assert not errors,errors
            page.close();print(role,'verificado',flush=True)
        browser.close()
    server.shutdown()
if __name__=='__main__':main()
