# HelpDesk Inteligente
Protótipo acadêmico — Projeto Integrador de Programação Web, UNISA.

## Como executar (Windows, macOS ou Linux)
1. Instale o Python 3.10 ou superior (https://www.python.org/downloads/). No Windows marque **Add Python to PATH**.
2. Extraia o ZIP, abra a pasta `helpdesk_inteligente` e um terminal dentro dela.
3. Execute `python app.py` (no Windows pode ser `py app.py`, no macOS/Linux `python3 app.py`).
4. Abra http://127.0.0.1:8000 no navegador.

O banco SQLite `helpdesk.db` é criado automaticamente. O servidor escuta apenas na máquina local. Não precisa de bibliotecas externas para a execução básica.

### Contas fictícias de demonstração
Todas têm a senha `Demo@2026`.

| Perfil | E-mail |
| --- | --- |
| Solicitante | ana@exemplo.test |
| Técnico | tecnico@exemplo.test |
| Administrador | admin@exemplo.test |

### Fluxo de apresentação
Entre como solicitante, crie um chamado e anote o ID. Use um título como “Sistema indisponível” para ver a sugestão automática de prioridade. Saia, entre como técnico, abra o chamado e atualize prioridade, responsável e status. Registre um comentário e acompanhe o histórico. Entre como administrador para cadastrar uma categoria ou ajustar o perfil de um usuário fictício.

## Implementação
- `app.py`: esquema de dados, regras de negócio, HTML/CSS, rotas WSGI, autenticação, autorização e servidor de demonstração.
- `test_app.py`: testes de integração diretos na interface WSGI, com banco temporário e sem dependências externas.
- `evidencias/`: páginas renderizadas a partir das respostas HTML reais dos testes e relatório JSON dos casos.
- `requirements-opcional.txt`: integração opcional com Flask. Se Flask estiver instalado (`python -m pip install -r requirements-opcional.txt`), `python app.py` inicia pelo servidor Flask. O núcleo continua sendo a aplicação WSGI. O caminho Flask não foi executado no ambiente de geração por indisponibilidade da biblioteca.

## Testar
Execute `python test_app.py` em um terminal novo. O teste cria seu próprio banco temporário e salva os resultados em `evidencias/resultados.json`. O comando não modifica o banco da demonstração. Os 15 casos de integração foram aprovados no ambiente de geração. O teste ponta a ponta em navegador não foi concluído, pois o acesso de navegação a localhost foi bloqueado nesse ambiente; as imagens foram obtidas renderizando as respostas HTML reais no Chromium.

## Repositório para a entrega
Crie um repositório no GitHub, por exemplo `helpdesk-inteligente-unisa`, envie o conteúdo desta pasta (não envie bancos de dados locais, senhas reais ou dados pessoais) e copie o URL para o campo correspondente no relatório. Confira se a professora consegue abrir o endereço. O repositório não foi publicado automaticamente.

## Limitações
Protótipo para dados fictícios e uso local. Sugestão de prioridade usa regras de palavras-chave, não IA generativa ou aprendizado de máquina. Sessões são mantidas na memória e não possuem expiração automática; a aplicação não inclui recuperação de senha, MFA, HTTPS, rate limiting, auditoria imutável, backups, implantação em produção ou teste de carga. Não use as credenciais de demonstração em um serviço real. O servidor de desenvolvimento não deve ser exposto à internet. A integração opcional Flask necessita de teste no ambiente do grupo.
