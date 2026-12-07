// Pepe, o assistente do Perene: seção da página inicial e janela do chat.
// As falas vêm de perene/pepe.py; aqui não tem texto nenhum.

const pepeHome = document.querySelector('[data-pepe-home]');

if (pepeHome) {
    const boneco = pepeHome.querySelector('[data-pepe-boneco]');
    const oi = pepeHome.querySelector('[data-pepe-oi]');
    const fala = pepeHome.querySelector('[data-pepe-fala]');
    const perguntas = pepeHome.querySelectorAll('[data-resposta]');
    const brincadeiras = JSON.parse(document.getElementById('pepe-brincadeiras').textContent);
    let vez = 0;

    // tocar no Pepe: ele balança e diz a próxima brincadeira
    boneco.addEventListener('click', () => {
        oi.textContent = brincadeiras[vez];
        vez = (vez + 1) % brincadeiras.length;
        pepeHome.classList.remove('home-pepe--respondendo');
        boneco.classList.add('home-pepe__boneco--balanca');
    });

    boneco.addEventListener('animationend', () => {
        boneco.classList.remove('home-pepe__boneco--balanca');
    });

    // tocar numa pergunta: ela fica marcada e a resposta aparece no balão
    perguntas.forEach((pergunta) => {
        pergunta.addEventListener('click', () => {
            perguntas.forEach((p) => p.setAttribute('aria-pressed', p === pergunta));
            fala.textContent = pergunta.dataset.resposta;
            oi.textContent = oi.dataset.aoResponder;
            pepeHome.classList.add('home-pepe--respondendo');
        });
    });
}

// ---------------------------------------------------------------------------
// Chat do Pepe (templates/pepe.html)
// ---------------------------------------------------------------------------

const pepeChat = document.querySelector('[data-pepe-chat]');

if (pepeChat) {
    const parte = (nome) => pepeChat.querySelector(`[data-pepe-${nome}]`);

    const janela = parte('janela');
    const inicio = parte('inicio');
    const resposta = parte('resposta');
    const link = parte('link');
    const convite = parte('convite');

    // troca entre a lista de perguntas e a resposta
    const mostrarResposta = (respondendo) => {
        inicio.hidden = respondendo;
        resposta.hidden = !respondendo;
        parte('agora-nao').hidden = respondendo;
        parte('voltar').hidden = !respondendo;
    };

    // o balão mostra a dica da tela até a pessoa fechar ou abrir o chat naquela tela.
    // Guarda pelo texto: cada tela tem o seu, e uma dica nova volta a aparecer.
    const conviteVisto = convite
        && `pepe-visto-${convite.dataset.pessoa}-${parte('convite-texto').textContent}`;

    const dispensarConvite = () => {
        if (!convite) return;
        convite.hidden = true;
        localStorage.setItem(conviteVisto, 'sim');
    };

    if (convite) {
        convite.hidden = localStorage.getItem(conviteVisto) === 'sim';
        parte('dispensar').addEventListener('click', dispensarConvite);
    }

    // o botão de abrir pode estar em qualquer lugar da página
    document.querySelectorAll('[data-pepe-abrir]').forEach((botao) => {
        botao.addEventListener('click', () => {
            dispensarConvite();
            mostrarResposta(false);
            janela.showModal();
        });
    });

    // uma linha da resposta com dados: vira link quando tem endereço
    const criarItem = (dados) => {
        const item = document.createElement(dados.url ? 'a' : 'div');
        if (dados.url) item.href = dados.url;
        item.className = 'pepe__item';

        const icone = document.createElement('span');
        icone.className = `pepe__item-icone pepe__item-icone--${dados.tom || 'neutro'}`;
        icone.innerHTML = '<svg width="18" height="18" aria-hidden="true"><use/></svg>';
        icone.querySelector('use').setAttribute('href', `#${dados.icone}`);

        const texto = document.createElement('span');
        const titulo = document.createElement('strong');
        const detalhe = document.createElement('small');
        titulo.textContent = dados.titulo;
        detalhe.textContent = dados.texto;
        texto.append(titulo, detalhe);

        item.append(icone, texto);
        return item;
    };

    let perguntaAtual = null;

    const buscarDados = async (pergunta) => {
        parte('texto').textContent = resposta.dataset.carregando;
        parte('tentar').hidden = true;
        try {
            const retorno = await fetch(pergunta.dataset.url);
            if (!retorno.ok) throw new Error(retorno.status);
            const dados = await retorno.json();
            if (perguntaAtual !== pergunta) return; // a pessoa já foi para outra pergunta
            parte('texto').textContent = dados.resposta;
            parte('itens').replaceChildren(...dados.itens.map(criarItem));
            parte('arte').hidden = dados.itens.length > 0;
        } catch {
            if (perguntaAtual !== pergunta) return;
            parte('texto').textContent = resposta.dataset.erro;
            parte('tentar').hidden = false;
        }
    };

    pepeChat.querySelectorAll('[data-pepe-pergunta]').forEach((pergunta) => {
        pergunta.addEventListener('click', () => {
            perguntaAtual = pergunta;
            mostrarResposta(true);
            parte('escolhida').textContent = pergunta.textContent.trim();
            parte('itens').replaceChildren();
            parte('arte').hidden = true;
            parte('tentar').hidden = true;
            link.hidden = !pergunta.dataset.linkUrl;
            link.textContent = pergunta.dataset.linkTexto || '';
            link.href = pergunta.dataset.linkUrl || '';
            parte('voltar').focus();

            if (pergunta.dataset.url) buscarDados(pergunta);
            else parte('texto').textContent = pergunta.dataset.resposta;
        });
    });

    parte('tentar').addEventListener('click', () => buscarDados(perguntaAtual));

    parte('voltar').addEventListener('click', () => {
        perguntaAtual = null;
        mostrarResposta(false);
        inicio.querySelector('button').focus();
    });

    parte('fechar').addEventListener('click', () => janela.close());
    link.addEventListener('click', () => janela.close());

    // clicar fora da janela também fecha
    janela.addEventListener('click', (evento) => {
        if (evento.target === janela) janela.close();
    });

    parte('agora-nao').addEventListener('click', () => {
        janela.close();
        if (!convite) return;
        parte('convite-texto').textContent = convite.dataset.despedida;
        convite.hidden = false;
        setTimeout(() => { convite.hidden = true; }, 4000);
    });
}
