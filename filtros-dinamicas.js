/* Filtros sobre los resultados que la API ya autorizó para cada perfil. */
globalThis.FiltrosDinamicas = (() => {
    const estados = new Map();
    function preparar(vista, nombres, periodo, renderizar) {
        let estado = estados.get(vista);
        if (!estado) {
            const panel = document.getElementById(`${vista}Filtros`);
            const label = document.createElement('label');
            label.htmlFor = `${vista}SelectDinamica`;
            label.textContent = 'Filtrar por dinámica';
            const select = document.createElement('select');
            select.id = label.htmlFor;
            const limpiar = document.createElement('button');
            limpiar.id = `${vista}LimpiarFiltros`;
            limpiar.type = 'button';
            limpiar.innerHTML = '<i class="fas fa-eraser" aria-hidden="true"></i> Limpiar filtros';
            label.append(select); panel.append(label, limpiar);
            estado = {select, limpiar, panel}; estados.set(vista, estado);
            select.addEventListener('change', () => aplicar(vista));
            limpiar.addEventListener('click', () => {
                select.value = ''; aplicar(vista);
            });
        }
        const anterior = estado.periodo === periodo ? estado.select.value : '';
        estado.periodo = periodo; estado.renderizar = renderizar;
        estado.select.replaceChildren(new Option('Todas las dinámicas', ''));
        [...new Set(nombres)].filter(Boolean).sort((a,b)=>a.localeCompare(b,'es'))
            .forEach(nombre => estado.select.add(new Option(nombre, nombre)));
        estado.select.value = [...estado.select.options].some(o=>o.value===anterior) ? anterior : '';
        estado.select.disabled = estado.select.options.length === 1;
        estado.panel.hidden = false;
        aplicar(vista);
    }
    function aplicar(vista) {
        const estado = estados.get(vista);
        estado.limpiar.disabled = !estado.select.value;
        if (vista === 'lideres') {
            const informe = document.getElementById('informeDinamica');
            if (informe) informe.value = estado.select.value;
        }
        estado.renderizar(estado.select.value);
    }
    function seleccionar(vista, nombre) {
        const estado = estados.get(vista);
        if (!estado) return;
        estado.select.value = [...estado.select.options].some(o=>o.value===nombre) ? nombre : '';
        aplicar(vista);
    }
    function ocultar(vista) {
        const panel = document.getElementById(`${vista}Filtros`);
        if (panel) panel.hidden = true;
    }
    return {preparar, seleccionar, ocultar, valor: vista => estados.get(vista)?.select.value || ''};
})();
