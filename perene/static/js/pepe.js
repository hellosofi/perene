// Pepe, o assistente do Perene: seção da página inicial e janela do chat.
// As falas vêm de perene/pepe/falas.py; aqui não tem texto nenhum.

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

    // o que está sendo respondido: { texto, url, corpo, resposta, linkTexto, linkUrl }
    let atual = null;

    const mostrarLink = (texto, url) => {
        link.hidden = !url;
        link.textContent = texto || '';
        link.href = url || '';
    };

    // cada parte da fala (separada por uma linha vazia) vira um balão
    const falar = (texto) => {
        parte('texto').replaceChildren(...texto.split('\n\n').map((trecho) => {
            const balao = document.createElement('p');
            balao.textContent = trecho;
            return balao;
        }));
    };

    const buscarDados = async (pedido) => {
        falar(resposta.dataset.carregando);
        parte('tentar').hidden = true;
        try {
            const opcoes = pedido.corpo ? { method: 'POST', body: pedido.corpo } : {};
            const retorno = await fetch(pedido.url, opcoes);
            if (!retorno.ok) throw new Error(retorno.status);
            const dados = await retorno.json();
            if (atual !== pedido) return; // a pessoa já foi para outra pergunta
            falar(dados.resposta);
            parte('itens').replaceChildren(...dados.itens.map(criarItem));
            // só a frase digitada manda "arte" e link; nos botões, o link já está na página
            parte('arte').hidden = !(dados.arte ?? dados.itens.length === 0);
            if (pedido.corpo) mostrarLink(dados.link_texto, dados.link_url);
        } catch {
            if (atual !== pedido) return;
            falar(resposta.dataset.erro);
            parte('tentar').hidden = false;
        }
    };

    const responder = (pedido) => {
        atual = pedido;
        mostrarResposta(true);
        parte('escolhida').textContent = pedido.texto;
        parte('itens').replaceChildren();
        parte('arte').hidden = true;
        parte('tentar').hidden = true;
        mostrarLink(pedido.linkTexto, pedido.linkUrl);

        if (pedido.url) buscarDados(pedido);
        else falar(pedido.resposta);
    };

    pepeChat.querySelectorAll('[data-pepe-pergunta]').forEach((pergunta) => {
        pergunta.addEventListener('click', () => {
            responder({ texto: pergunta.textContent.trim(), ...pergunta.dataset });
            parte('voltar').focus();
        });
    });

    // campo para digitar: só existe para quem trabalha num mercado
    const campo = parte('campo');
    if (campo) {
        campo.addEventListener('submit', (evento) => {
            evento.preventDefault();
            const texto = campo.elements.frase.value.trim();
            if (!texto) return;
            responder({ texto, url: campo.action, corpo: new FormData(campo) });
            campo.reset();
        });

        // no celular, a janela encolhe para o teclado não esconder o campo
        const tela = window.visualViewport;
        const ajustarAoTeclado = () => {
            if (tela.scale !== 1) return; // a pessoa deu zoom
            janela.style.setProperty('--pepe-altura', `${tela.height}px`);
            janela.style.setProperty('--pepe-topo', `${tela.offsetTop}px`);
        };
        tela?.addEventListener('resize', ajustarAoTeclado);
        tela?.addEventListener('scroll', ajustarAoTeclado);
    }

    parte('tentar').addEventListener('click', () => buscarDados(atual));

    parte('voltar').addEventListener('click', () => {
        atual = null;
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
