"""Verifica recuperacion de lecturas sin repetir acciones ni ocultar 401."""
from pathlib import Path
import unittest
from playwright.sync_api import sync_playwright

class ConexionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw=sync_playwright().start();cls.browser=cls.pw.chromium.launch(channel='msedge',headless=True)
        cls.codigo=(Path(__file__).resolve().parents[1]/'dashboard.js').read_text(encoding='utf-8').split('window.onload =')[0]
    @classmethod
    def tearDownClass(cls):
        cls.browser.close();cls.pw.stop()
    def comprobar(self,secuencia,metodo='GET',agotar=False):
        page=self.browser.new_page()
        try:
            page.add_script_tag(content=self.codigo)
            return page.evaluate('''async ({secuencia,metodo,agotar}) => {
                const original = window.setTimeout;
                window.setTimeout = (fn,ms) => original(fn, ms === 1500 ? 0 : ms);
                let llamadas = 0, ahora = 1000;
                if (agotar) Date.now = () => ahora;
                window.fetch = async () => {
                    const paso = secuencia[llamadas++];
                    if (agotar) ahora += 151000;
                    if (paso === 'red') throw new TypeError('Failed to fetch');
                    if (paso === 'tiempo') throw new DOMException('abortado','AbortError');
                    return new Response(JSON.stringify({ok:paso===200}), {status:paso,headers:{'Content-Type':'application/json'}});
                };
                try { const r=await fetchConTiempo('/prueba',{method:metodo}); return {llamadas,status:r.status,body:await r.json()}; }
                catch(e) { return {llamadas,error:e.message}; }
            }''',dict(secuencia=secuencia,metodo=metodo,agotar=agotar))
        finally:page.close()
    def test_reintenta_lectura_tras_corte_de_red(self):
        r=self.comprobar(['red',200]);self.assertEqual(r['llamadas'],2);self.assertEqual(r['status'],200)
    def test_reintenta_solo_errores_temporales(self):
        for codigo in (502,503,504):
            r=self.comprobar([codigo,200]);self.assertEqual(r['status'],200);self.assertEqual(r['llamadas'],2)
        for codigo in (401,403,400):
            r=self.comprobar([codigo]);self.assertEqual(r['status'],codigo);self.assertEqual(r['llamadas'],1)
    def test_no_repite_acciones(self):
        r=self.comprobar(['red'],'POST');self.assertEqual(r['llamadas'],1);self.assertIn('conexión',r['error'])
        r=self.comprobar([503],'POST');self.assertEqual(r['llamadas'],1);self.assertEqual(r['status'],503)
    def test_error_comprensible_y_reintentos_limitados(self):
        r=self.comprobar(['red','red']);self.assertEqual(r['llamadas'],2);self.assertNotIn('Failed to fetch',r['error'])
        r=self.comprobar([503,503]);self.assertEqual(r['llamadas'],2);self.assertEqual(r['status'],503)
    def test_limite_total_y_lectura_abortada(self):
        r=self.comprobar([504],agotar=True);self.assertEqual(r['llamadas'],1);self.assertIn('tardó',r['error'])
        r=self.comprobar(['tiempo']);self.assertEqual(r['llamadas'],1);self.assertIn('tardó',r['error'])

if __name__=='__main__':unittest.main()
