// Registrar lote: atualiza a prévia "Como este lote vai aparecer" enquanto a pessoa preenche.
// Quem calcula a situação é o servidor (previa_lote, em estoque/views.py).

const previa = document.querySelector('.previa-lote');

if (previa) {
    const campoQuantidade = document.querySelector('[name=quantidade]');
    const campoValidade = document.querySelector('[name=validade]');
    const campoAvariado = document.querySelector('[name=avariado]');
    const detalhe = previa.querySelector('[data-previa-detalhe]');
    const etiqueta = previa.querySelector('[data-previa-situacao]');
    let espera;
    let pedido = 0;

    const mostrarDetalhe = () => {
        const partes = [];
        if (campoQuantidade.value) partes.push(`${campoQuantidade.value} ${previa.dataset.unidade}`);
        if (campoValidade.value) {
            const [, mes, dia] = campoValidade.value.split('-');
            partes.push(`validade ${dia}/${mes}`);
        }
        detalhe.textContent = partes.join(' · ') || 'Preencha a quantidade e a validade.';
    };

    const buscarSituacao = async () => {
        const atual = ++pedido;
        const dados = new URLSearchParams({
            lote: previa.dataset.lote,
            quantidade: campoQuantidade.value,
            validade: campoValidade.value,
        });
        if (campoAvariado.checked) dados.set('avariado', 'on');

        let resposta = {};
        try {
            const retorno = await fetch(`${previa.dataset.url}?${dados}`);
            if (retorno.ok) resposta = await retorno.json();
        } catch {
            // sem internet ou sessão encerrada: fica sem etiqueta
        }
        if (atual !== pedido) return; // a pessoa já mudou outro campo

        etiqueta.hidden = !resposta.situacao;
        etiqueta.className = `etiqueta etiqueta--${resposta.situacao}`;
        etiqueta.textContent = resposta.texto;
    };

    const atualizar = () => {
        mostrarDetalhe();
        // espera a pessoa parar de digitar
        clearTimeout(espera);
        espera = setTimeout(buscarSituacao, 250);
    };

    [campoQuantidade, campoValidade, campoAvariado].forEach((campo) => {
        campo.addEventListener('input', atualizar);
    });
    atualizar();
}
