// Descubra: a chegada do lote de teste.
// Na tela "O que chegou hoje?", o cartão vira a ficha e os dados se escrevem sozinhos.
// No estoque, o lote desliza até a coluna e o número dela sobe.

const semMovimento = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const chegada = document.querySelector('[data-chegada]');
const loteNovo = document.querySelector('[data-chegou]');

if (chegada) {
    const PAUSA_LETRA = 45;
    const PAUSA_CAMPO = 250;

    const escolha = chegada.querySelector('[data-escolha]');
    const pergunta = chegada.querySelector('[data-pergunta]');
    const balao = chegada.querySelector('[data-balao]'); // a fala do Pepe ao lado da ficha
    let completar = null; // existe só enquanto a ficha está sendo escrita

    // o navegador transforma um elemento no outro; sem suporte, a troca é direta
    const trocar = (mudanca) => {
        if (semMovimento || !document.startViewTransition) {
            mudanca();
            return Promise.resolve();
        }
        return document.startViewTransition(mudanca).finished;
    };

    const escrever = (ficha, pronta) => {
        const campos = [...ficha.querySelectorAll('[data-escrever]')];
        const textos = campos.map((campo) => campo.textContent);
        let espera;

        completar = () => {
            clearTimeout(espera);
            completar = null;
            campos.forEach((campo, i) => { campo.textContent = textos[i]; });
            ficha.classList.add('esta-pronta');
            balao.textContent = ficha.querySelector('[data-comentario]').textContent;
        };

        campos.forEach((campo) => { campo.textContent = ''; });

        const proximaLetra = (i, letras) => {
            if (i === campos.length) {
                completar();
                return;
            }
            campos[i].textContent = textos[i].slice(0, letras);
            const acabou = letras >= textos[i].length;
            espera = setTimeout(
                () => (acabou ? proximaLetra(i + 1, 1) : proximaLetra(i, letras + 1)),
                acabou ? PAUSA_CAMPO : PAUSA_LETRA,
            );
        };

        // só começa depois que o cartão terminou de abrir
        pronta.finally(() => { if (completar) proximaLetra(0, 1); });
        if (semMovimento) completar();
    };

    escolha.addEventListener('submit', (evento) => {
        const cartao = evento.submitter;
        const ficha = chegada.querySelector(`[data-ficha="${cartao.value}"]`);
        evento.preventDefault();

        cartao.classList.add('esta-escolhido');
        ficha.classList.remove('esta-pronta');
        const aberta = trocar(() => {
            balao.textContent = '';
            chegada.classList.add('esta-registrando');
            escolha.hidden = true;
            ficha.hidden = false;
            ficha.querySelector('h2').focus();
        });
        escrever(ficha, aberta);
    });

    chegada.querySelectorAll('[data-voltar]').forEach((botao) => {
        botao.addEventListener('click', () => {
            if (completar) completar();
            trocar(() => {
                botao.closest('[data-ficha]').hidden = true;
                escolha.hidden = false;
                chegada.classList.remove('esta-registrando');
                pergunta.focus();
            }).finally(() => {
                // se a pessoa já escolheu outro cartão, ele continua marcado
                if (!escolha.hidden) {
                    escolha.querySelectorAll('.esta-escolhido').forEach((c) => c.classList.remove('esta-escolhido'));
                }
            });
        });
    });

    // um toque durante a escrita completa tudo, sem registrar ainda
    chegada.addEventListener('click', (evento) => {
        if (completar && !escolha.contains(evento.target)) {
            evento.preventDefault();
            completar();
        }
    });
}

if (loteNovo) {
    const contagem = loteNovo.closest('section').querySelector('[data-contagem]');
    const total = Number(contagem.textContent);

    contagem.textContent = total - 1;
    // abre a tela já na coluna. Usa a explicação, logo abaixo, porque o cartão ainda está deslocado
    loteNovo.nextElementSibling.scrollIntoView({ block: 'center' });
    loteNovo.addEventListener('animationend', () => {
        contagem.textContent = total;
        contagem.classList.add('esta-subindo');
    }, { once: true });
}
