"""Los umbrales de cada referencia se muestran sin cambiar otras dinámicas."""
from pathlib import Path
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    browser=p.chromium.launch(channel='msedge',headless=True)
    page=browser.new_page()
    page.add_script_tag(path=str(root/'participantes.js'))
    page.add_script_tag(path=str(root/'puntos-tarjetas.js'))
    datos=dict(alcance=dict(tipo='productos',productos=[dict(codigo='A',nombre='AVARIN'),dict(codigo='B',nombre='ENAT CREAM'),dict(codigo='N',nombre='NNO')]),
               escalas_referencias={'A':dict(minimo_5=3,minimo_10=5),'B':dict(minimo_5=3,minimo_10=3),'N':dict(minimo_5=1,minimo_10=3)})
    html=page.evaluate('(d)=>ParticipantesDinamica.renderizar(d)',datos)
    assert '3–4 und: 5 %' in html and 'Desde 5 und: 10 %' in html
    assert 'Desde 3 und: 10 %' in html and '1–2 und: 5 %' in html
    assert '3–2' not in html
    tarjeta=page.evaluate('(d)=>PuntosDinamica.renderizar(d)',dict(escalonado=True,disponible=True,puntos_estimados=100,puntos_pendientes=0,facturado=1000,tarifas=[]))
    assert '5 % o 10 %' in tarjeta
    ingresos=page.evaluate('(d)=>ParticipantesDinamica.renderizarSinCuota(d,"BENET",true)',dict(
        unidad='$',actual=119000,actual_pdv=200000,alcance=dict(tipo='marca',nombre='BENET-HAKA')))
    assert 'en ventas' in ingresos and 'unidades' not in ingresos and '$' in ingresos
    browser.close()
print('Escalas: tramos por referencia y tarjeta de puntos verificados.')
