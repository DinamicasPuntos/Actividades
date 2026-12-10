globalThis.EquiposCoordinacion = (() => {
    const escapar = valor => String(valor ?? '').replace(/[&<>"']/g,
        c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
    const numero = valor => Number(valor || 0).toLocaleString('es-CO', {maximumFractionDigits: 2});

    function renderizar(dinamica, tarjeta, abrir = false) {
        return dinamica.sucursales.map(zona => {
            if (!Array.isArray(zona.pdvs)) return tarjeta(zona);
            const unidades = dinamica.unidad === '$' ? 'en ventas' : 'unidades rotadas';
            const avance = dinamica.sin_cuota
                ? `${numero(zona.actual)} ${unidades}`
                : `${numero(zona.actual)} / ${numero(zona.meta)} ${dinamica.unidad === '$' ? 'en ventas' : 'unidades'}`;
            const contexto = [zona.coordinacion, zona.origen].filter(Boolean).map(escapar).join(' · ');
            return `<details class="equipo-supervision" ${abrir ? 'open' : ''}>
                <summary class="equipo-supervision__cabecera">
                    <span class="equipo-supervision__titulo">
                        <small>${contexto}</small>
                        <strong>${escapar(zona.nombre_pdv)}</strong>
                        <span>${zona.pdvs.length} ${zona.pdvs.length === 1 ? 'PDV participante' : 'PDV participantes'}</span>
                    </span>
                    <span class="equipo-supervision__avance">${escapar(avance)}</span>
                    <span class="equipo-supervision__flecha" aria-hidden="true">⌄</span>
                </summary>
                <div class="equipo-supervision__pdvs">${zona.pdvs.map(pdv => `
                    <section class="equipo-pdv" aria-label="${escapar(pdv.nombre_pdv)}">
                        <p class="equipo-pdv__contexto">${escapar(zona.nombre_pdv)}${pdv.codigo_pdv ? ' · ' + escapar(pdv.codigo_pdv) : ''}</p>
                        ${tarjeta(pdv)}
                    </section>`).join('')}
                </div>
            </details>`;
        }).join('');
    }
    return {renderizar};
})();
