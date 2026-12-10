# Perene
![Capa](readme/capa.png)
<!-- <h3> Soluções ESG para pequenas e médias empresas no setor de varejo alimentar </h3> -->


## Sobre o Projeto Perene
O Perene é um projeto criado com o intuito de criar uma ponte entre pequenos e médios negócios do ramo de varejo supermercadista e as políticas ESG de mercado, usando de tecnologias virtuais para auxiliar e disponibilizar ferramentas de gestão para o desenvolvimento e longitude das empresas que utilizam nossa aplicação.

O projeto se efetivou a partir da criação de um site, que conta com funcionalidades pensadas a partir da filosofia dos três pilares da ESG (Ecoambientais, Sociais e de Governança) para a integração acessível e intuitiva de práticas como a gestão de estoque e administração da equipe no dia-a-dia de trabalho dos usuários.

## Nossa solução
O nosso site foi criado com a finalidade de disponibilizar nossos serviços para qualquer tipo de usuário, sendo ou não letrado na área técnica e tecnológica do modo de gestão ESG. Ele funciona de forma que o gestor do negócio tem seu mercado “nas mãos”, podendo administrar facilmente tanto o andamento de tarefas, a atividade dos funcionários e o status do estoque.

![Página inicial Perene](readme/perene-home.png)

Ao registrar sua empresa no Perene, o gestor distribuí um código para os seus funcionários, que também têm acesso a ferramentas organizacionais e de usabilidade interativa para atualizarem os dados do mercado e se manterem a par de tudo o que ocorre com o espaço de trabalho. Além disso, o projeto planeja integrar um sistema aprimorado de registro de doações, para auxiliar na colaboratividade dos negócios com suas comunidades locais.

### > Acesse a plataforma!
A url do nosso projeto já está disponível, acesse o link abaixo e veja nossa plataforma desenvolvida para a implementação de ESG no ramo de varejo alimentar! 
<p align="center">
  <a href="https://perene.onrender.com">
    <img src="readme/acesse-o-deploy.png" alt="Acesse o deploy" width="300">
  </a>
</p>
<h5 align="center" target="_blank">https://perene.onrender.com</h5>

## Valores
Como equipe, decidimos formatar e produzir um **site acessível**, com diagramação leve (para reduzir carga cognitiva) e coeso, usando de técnicas de distribuição de informação e uso de cores adaptadas ao propósito de cada funcionalidade na tela do usuário. Como queremos uma aplicação que pode ser utilizada por usuários letrados e novatos no âmbito da tecnologia para comércios, então decidimos aplicar um **design não-técnico, mas de alta digestibilidade visual**. Para isso, nossa identidade visual foi criada de forma que não fosse hostil e usasse cores serenas, tranquilas e que remetessem à temática do ‘rio perene’, representando a nossa intenção de tornar os negócios usuários da Perene em negócios sustentáveis, estáveis e que se adaptem às necessidades do mercado, a longo prazo, mas de forma clara e de simples atuação por parte dos usuários.


## Pepe & Interação com a Equipe

<p align="center">
  <img src="design/images/pepe-acenando.png" alt="Pepe" width="160">
</p>
<p align="center">Pepe acenando!</p>
O Pepe é o mascote oficial da marca Perene, que funciona como um guia simples de introdução do site para o usuário, tirando dúvidas gerais e criando uma ponte comunicativa entre a equipe desenvolvedora e os gestores e funcionários que utilizam a aplicação.

---
## ୭  🧷  Como Rodar o Projeto Localmente

### Pré-requisitos

- Python
- Git

### 1. Clonar o repositório

```bash
git clone https://github.com/hellosofi/perene.git
cd perene
```

### 2. Criar e ativar o ambiente virtual

No Windows (PowerShell):

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```
Mac/Linux (Terminal):

```
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Instalar as dependências

```bash
pip install -r requirements.txt
```

### 4. Configurar as variáveis de ambiente

Crie um arquivo `.env` na raiz do projeto, na mesma pasta do `manage.py`.

Gere uma chave secreta com o comando:

```bash
py -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

No arquivo `.env`, adicione:

```env
SECRET_KEY=cole-sua-chave-gerada-aqui
ENVIRONMENT=development
```

Substitua `cole-sua-chave-gerada-aqui` pela chave gerada no comando anterior.

Para liberar o cadastro de gestor pela página, defina também um código de acesso (quem não souber o código não consegue criar conta de gestor):

```env
GESTOR_CODIGO_CONVITE=escolha-um-codigo-aqui
```

No deploy (Render), adicione essa mesma variável em *Environment*.

### 5. Executar as migrações

```bash
python manage.py migrate
```

### 6. Verificar o projeto

```bash
python manage.py check
```

### 7. Iniciar o servidor

```bash
python manage.py runserver
```

A aplicação ficará disponível em:

http://127.0.0.1:8000/

---
## Tecnologias usadas

<div align="center">

<img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white"/>
<img src="https://img.shields.io/badge/Django-092E20?style=for-the-badge&logo=django&logoColor=white"/>
<img src="https://img.shields.io/badge/HTML5-E34F26?style=for-the-badge&logo=html5&logoColor=white"/>
<img src="https://img.shields.io/badge/CSS3-1572B6?style=for-the-badge&logo=css3&logoColor=white"/>
<img src="https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white"/>
<img src="https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white"/>
<img src="https://img.shields.io/badge/Gunicorn-499848?style=for-the-badge&logo=gunicorn&logoColor=white"/>
<img src="https://img.shields.io/badge/Render-46E3B7?style=for-the-badge&logo=render&logoColor=black"/>
<img src="https://img.shields.io/badge/Git-F05032?style=for-the-badge&logo=git&logoColor=white"/>
<img src="https://img.shields.io/badge/GitHub-181717?style=for-the-badge&logo=github&logoColor=white"/>
<img src="https://img.shields.io/badge/Jira-0052CC?style=for-the-badge&logo=jira&logoColor=white"/>
<img src="https://img.shields.io/badge/Figma-F24E1E?style=for-the-badge&logo=figma&logoColor=white"/>
<img src="https://img.shields.io/badge/Claude-D97757?style=for-the-badge&logo=claude&logoColor=white"/>
<img src="https://img.shields.io/badge/GitHub%20Actions-2088FF?style=for-the-badge&logo=github-actions&logoColor=white"/>
<img src="https://img.shields.io/badge/GitHub%20Issues-181717?style=for-the-badge&logo=github&logoColor=white"/>

</div>

| Tecnologia | Para que usamos |
|---|---|
| Python e Django | Back-end, rotas, autenticação (login de funcionário e gestor) e painel admin |
| HTML e CSS | Páginas e estilo do site |
| SQLite | Banco de dados no desenvolvimento local |
| PostgreSQL | Banco de dados no site publicado |
| Gunicorn e WhiteNoise | Servidor da aplicação e entrega dos arquivos estáticos (CSS, imagens) |
| python-dotenv e dj-database-url | Leitura das variáveis de ambiente (`.env`) e da conexão com o banco |
| Render | Hospedagem e deploy do site |
| Git e GitHub | Controle de versão e repositório |
| Jira | Organização do backlog e das sprints |
| Figma | Protótipo das telas |
| Claude AI| Assistente de IA usado para revisão de código |

---
## Entregas

### ⭐┆ Entrega 01

<h4 align="center">𖥸</h4>

<div align="center"><a href="https://grupo-perene.atlassian.net"><img src="https://img.shields.io/badge/Jira-0052CC?style=for-the-badge&logo=Jira&logoColor=white"/></a>

<a href="https://github.com/hellosofi/perene/blob/main/entregas/entrega-01/documento-analise.md"><img src="https://img.shields.io/badge/DOCUMENTO-A?style=for-the-badge&logo=readme&logoColor=darkseagreen&labelColor=33473B&color=darkseagreen"></a>

</div>

![Quadro da Sprint 01 - Jira](./entregas/entrega-01/media/backlog.png)


<br/>

---

### ⭐┆ Entrega 02

![Quadro da Sprint 02 - Jira](entregas/entrega-01/media/Sprint02.png)

<br/>

![Print Bug Tracker](entregas/entrega-01/media/Print_BugTracker.png)

<br/>

Veja o projeto funcionando: [Acesse o vídeo no Youtube](https://youtu.be/EpsZ5v47rjs)
<br/>
Explicação do código inicial (W.I.P): [Youtube](https://youtu.be/7_4VonwUPlg?si=UQOuGa8QSrvDRjkZ)

---

### ⭐┆ Entrega 03

<div align="center">

<a href="https://github.com/hellosofi/perene/blob/main/entregas/entrega-03/historias.md"><img src="https://img.shields.io/badge/HIST%C3%93RIAS-A?style=for-the-badge&logo=readme&logoColor=darkseagreen&labelColor=33473B&color=darkseagreen"></a>

</div>

![Quadro da Sprint 03 - Jira](entregas/entrega-03/media/Sprint03.png)

<br/>

![Backlog da Sprint 03](entregas/entrega-03/media/Backlog03.png)

<br/>

![Histórias BDD](entregas/entrega-03/media/HistóriasBDD.png)

<br/>

Explicação do código Django: [Youtube](https://www.youtube.com/watch?v=sAK3rgWsdeo)
<br/>
Demonstração das Histórias de Usuário: [Youtube](https://www.youtube.com/watch?v=W3mO9d5cqSs)

Bug Tracker:
<br/>

![Print Bug Tracker](https://github.com/user-attachments/assets/7f3b7095-48b7-45ff-8a01-e6ac43ac44a7)

<br/> 

---
### ⭐┆ Entrega 04

<div align="center">

<a href="entregas/entrega-04/TESTES.md"><img src="https://img.shields.io/badge/TESTES-A?style=for-the-badge&logo=readme&logoColor=darkseagreen&labelColor=33473B&color=darkseagreen"></a>

</div>

![Quadro da Sprint 04 - Jira](entregas/entrega-04/media/Sprint04.png)


Explicação do código de testes: [Youtube](https://youtu.be/_dZU2IAFj5c) (com demonstração atualizada)
<br/>
Explicação das novas Histórias de Usuário no Django: [Youtube](https://www.youtube.com/watch?v=PFTf4dLnlbo)
<br/>
Demonstração das novas Histórias de Usuário no site: [Youtube](https://www.youtube.com/watch?v=H2Ux8ta9yok)

## ୭ 🧾 ​Como contribuir

<div align="center">

Quer ajudar o Perene? Leia o guia de contribuição:

<a href="entregas/entrega-04/CONTRIBUTING.md"><img src="https://img.shields.io/badge/CONTRIBUTING-A?style=for-the-badge&logo=readme&logoColor=darkseagreen&labelColor=33473B&color=darkseagreen"></a>

</div>


<br/>

--- 

<div align="center">
<h3>Nossa equipe</h3>

| Nome completo | E-mail da School | Curso |
| ----- | :---: | :---: |
| João Gustavo Vieira Fernandes Pedrosa | jgvfp@cesar.school | CC |
| Lunna de Aguiar Mendonça Morelato Moreno | lammm@cesar.school | CC |
| Kauã Cardoso de Melo | kcm2@cesar.school | CC |
| Matheus Pinheiro Laurentino | mpl2@cesar.school | CC |
| Nara de Melo Santos | nms2@cesar.school | CC |
| Sofia Carolina Santos Bezerra | scsb@cesar.school | CC |
| Beatriz Acioli Mendes | bam4@cesar.school | DSG |
| Guilherme Lôbo Brandão de Matos | glbm@cesar.school | DSG |
| Maria Clara da Mota Teixeira | mcmt@cesar.school | DSG |
| Nadla Gabriele Moraes Alves | ngma@cesar.school | DSG |
| Sabrina Rayanne Silva de Oliveira | srso@cesar.school | DSG |


</div>

<!-- <h4><em>Fundamentos de Desenvolvimento de Software & Projetos II</em></h4> -->
