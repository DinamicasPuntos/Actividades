import functools,json,sys
from pathlib import Path
from threading import Thread
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT.parent),str(ROOT.parent/'Backend_api_copia')]
from test_demo_vendedor import DemoVendedorTests

class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass

def main():
    fixture=DemoVendedorTests();fixture.setUp()
    server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(ROOT)))
    Thread(target=server.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{server.server_port}'
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(channel='msedge',headless=True)
            for width in [1400,390,320]:
                page=browser.new_page(viewport={'width':width,'height':1000},locale='es-CO');errors=[]
                page.on('pageerror',lambda e:errors.append(str(e)))
                page.add_init_script("""const OriginalDate=Date;window.Date=class extends OriginalDate {
                    constructor(...a){super(...(a.length?a:['2026-12-01T15:00:00Z']));}
                    static now(){return new OriginalDate('2026-12-01T15:00:00Z').getTime();}};""")
                def responder(route):
                    request=route.request;dest=request.url
                    if dest.startswith(url):route.continue_();return
                    if dest.startswith('https://dinamicas-back.duckdns.org'):
                        path=dest.removeprefix('https://dinamicas-back.duckdns.org')
                        response=fixture.client.request(request.method,path,headers={k:v for k,v in request.headers.items() if k.lower() in {'authorization','content-type','origin'}},content=request.post_data)
                        route.fulfill(status=response.status_code,body=response.content,content_type='application/json',headers={'Access-Control-Allow-Origin':'*'});return
                    if '/Actividades/demo/' in dest:
                        route.fulfill(content_type='image/svg+xml',body=(ROOT/'demo'/dest.split('/')[-1]).read_bytes());return
                    route.fulfill(body='',content_type='text/css')
                page.route('**/*',responder);page.goto(url+'/index.html')
                page.locator('#codigo').fill('990001');page.locator('#documento').fill('incorrecto');page.locator('#btnLogin').click()
                expect(page.locator('#mensaje')).to_contain_text('Verifica')
                page.locator('#documento').fill('9900010001');page.locator('#btnLogin').click()
                page.wait_for_url('**/dashboard.html')
                expect(page.locator('#userName')).to_have_text('Vendedor de demostración')
                expect(page.locator('#avisoDemostracion')).to_be_visible()
                expect(page.locator('#fechaFiltro')).to_have_value('2026-11')
                expect(page.locator('#tab-admin')).to_be_hidden();expect(page.locator('#tab-lideres')).to_be_hidden()
                expect(page.locator('#tab-comisiones')).to_be_visible()
                expect(page.locator('#tableDinamicas .accordion-item')).to_have_count(4)
                expect(page.locator('#tableDinamicas')).to_contain_text('ENTEROGERMINA NOVIEMBRE')
                page.locator('#tableDinamicas .accordion-header').filter(has_text='FARMACOL NOVIEMBRE').click()
                expect(page.get_by_text('ANARA PICOSULFATO SODICO 5 MG X 20 TABL',exact=True).first).to_be_visible()
                expect(page.get_by_text('API-FOLT SOLUCION BEBIBLE X 10 FRASCOS',exact=True).first).to_be_visible()
                page.locator('#notificacionesDesplegar').click()
                expect(page.locator('#notificacionesLista .notificacion')).to_have_count(2)
                page.locator('#notificacionesLeerTodas').click()
                expect(page.locator('#notificacionesContador')).to_have_text('0 sin leer')
                page.keyboard.press('Escape')
                page.locator('#tab-comisiones').click()
                expect(page.locator('#tableBody')).to_contain_text('No hay puntos liquidados')
                page.locator('button[data-periodo="2026-10"]').click()
                expect(page.locator('#totalGeneral')).to_contain_text('48.000')
                expect(page.locator('#tableBody tr')).to_have_count(2)
                page.locator('#tab-dinamicas').click()
                page.wait_for_function("!document.getElementById('loader').classList.contains('active')")
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
                imgs=page.locator('.banner-img').evaluate_all('els=>els.map(e=>({ok:e.complete&&e.naturalWidth>0}))')
                assert imgs and all(x['ok'] for x in imgs)
                banner=page.locator('.banner-img:visible').first
                info=banner.evaluate('e=>({fit:getComputedStyle(e).objectFit,ratio:e.clientWidth/e.clientHeight,natural:e.naturalWidth/e.naturalHeight})')
                assert info['fit']=='contain' and abs(info['ratio']-info['natural'])<0.02,info
                out=ROOT.parent/'respaldos/demo_dinamicas_reales_20261127';out.mkdir(exist_ok=True)
                page.evaluate('window.scrollTo(0,0)')
                page.screenshot(path=str(out/f'vista-{width}.png'),full_page=True)
                assert not errors,errors
                page.evaluate('logout()');page.wait_for_url('**/index.html')
                assert page.evaluate("localStorage.getItem('access_token')") is None
                page.close();print('Recorrido completo y datos aislados:',width,flush=True)
            browser.close()
        assert not fixture.reales,'Una peticion demo llego al router de datos reales.'
    finally:server.shutdown();fixture.doCleanups()
if __name__=='__main__':main()
