import functools
import json
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass


def main():
    server = ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Handler, directory=str(ROOT)))
    Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_port}'
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel='msedge', headless=True)
            page = browser.new_page(viewport={'width':1400,'height':1000})
            errors=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.add_init_script("localStorage.setItem('access_token','prueba');localStorage.setItem('cargo_usuario','COORDINADOR');")
            def responder(route):
                u=route.request.url
                if u.startswith(url):route.continue_();return
                data={}
                if '/personal/mi-perfil' in u:data={'sincronizado':False}
                elif '/notificaciones' in u:data={'notificaciones':[]}
                elif '/banners' in u:data={'banners':[]}
                elif '/lideres/mis-equipos' in u:
                    zonas=[]
                    for i in (1,2):
                        pdvs=[dict(nombre_pdv=f'PDV {i}{n}',codigo_pdv=f'A{i}{n}',actual=n,meta=3,
                                   progreso=n/3*100,faltante=3-n,rotacion_productos=[dict(nombre='Producto',actual=n)]) for n in (0,1)]
                        zonas.append(dict(nombre_pdv=f'Zona {i}',coordinacion='Coordinación Centro',origen='Uni',
                                          actual=1,meta=6,pdvs=pdvs))
                    data={'nivel':'coordinador','dinamicas_lider':[
                        dict(nombre=n,unidad='Unds',sin_cuota=solo,sucursales=zonas,
                             alcance={'tipo':'marca','nombre':'Marca','productos':[]})
                        for n,solo in [('CON CUOTA',False),('SOLO ROTACIÓN',True)]]}
                route.fulfill(content_type='application/json',body=json.dumps(data))
            page.route('**/*',responder)
            page.goto(url+'/dashboard.html')
            select=page.locator('#lideresSelectDinamica')
            expect(select).to_be_visible()
            select.select_option('CON CUOTA')
            expect(page.locator('.equipo-supervision')).to_have_count(2)
            expect(page.locator('.equipo-supervision[open]')).to_have_count(2)
            expect(page.locator('.equipo-pdv')).to_have_count(4)
            expect(page.locator('.equipo-pdv').first).to_contain_text('A10')
            expect(page.locator('.equipo-pdv').first).to_contain_text('0 / 3')
            expect(page.locator('#informeDinamica')).to_have_value('CON CUOTA')
            first=page.locator('.equipo-supervision').first
            first.locator('summary').focus();page.keyboard.press('Enter')
            expect(first).not_to_have_attribute('open','')
            page.keyboard.press('Enter');expect(first).to_have_attribute('open','')
            for width in (1400,390,320):
                page.set_viewport_size({'width':width,'height':1000})
                expect(page.locator('.equipo-pdv').first).to_be_visible()
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),width
            select.select_option('SOLO ROTACIÓN')
            expect(page.locator('.equipo-pdv').first).to_contain_text('Solo rotación')
            expect(page.locator('.equipo-pdv').first).not_to_contain_text('0 / 3')
            page.locator('#lideresLimpiarFiltros').click()
            expect(page.locator('.equipo-supervision[open]')).to_have_count(0)
            assert not errors,errors
            browser.close()
            print('Coordinación: PDV por zona, filtro, ceros, cuotas, teclado y móvil verificados.')
    finally: server.shutdown()


if __name__=='__main__':main()
