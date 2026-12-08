# CANES — Catálogo e pedidos

Projeto didático de Django para estudo de models, formulários, views, rotas, cálculos em Python e templates. Apresenta um catálogo de produtos e um painel de pedidos com persistência em PostgreSQL.

## Funcionalidades

- Página inicial com apresentação do projeto.
- Catálogo com preços, estoque, situação dos produtos e indicadores calculados sobre os produtos filtrados.
- Cadastro, edição e exclusão de produtos, com preço positivo, estoque não negativo e categoria opcional.
- Filtro por categoria no catálogo, com ação para limpar o filtro.
- Cadastro de categorias por modal nos formulários de produto, sem recarregar a página, com validação de nomes duplicados.
- Painel de pedidos com clientes, quantidades, situações e totais calculados com `Decimal`.
- Cadastro, edição e exclusão lógica de pedidos, com validação de preço e quantidade positivos.
- Mensagens alternativas para listas vazias.
- Herança de templates com `base.html`, componentes reutilizáveis de navbar, rodapé e aviso, e estilos em `core/static/core/css/style.css`.

Produtos e pedidos são cadastrados por formulários e persistidos em PostgreSQL. Para gerenciar pedidos, acesse `/pedidos/` e use as ações de cadastrar, editar e excluir.

A exclusão de um pedido preenche `Pedido.excluido_em`, mantendo o registro e seu número no banco. Pedidos excluídos saem da listagem e dos indicadores e não podem ser editados. Produtos com pedidos vinculados, inclusive excluídos, têm sua exclusão bloqueada para preservar o histórico. O preço unitário é informado no pedido e não muda automaticamente quando o preço do catálogo é alterado.

Categorias vinculadas a produtos são protegidas contra exclusão. Os nomes de categorias são validados sem distinção de maiúsculas e minúsculas, inclusive para caracteres acentuados. O cadastro de categoria pelo modal seleciona automaticamente a nova opção no formulário.

## Instalação e execução

É necessário ter Python instalado, com suporte à versão do Django declarada em `requirements.txt` (`Django==6.1.2`), acesso ao `pip` e um servidor PostgreSQL acessível. Execute os comandos na pasta que contém `manage.py`.

### Windows (PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
# Configure o .env conforme a seção abaixo antes de executar as migrações.
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver
```

### Linux e macOS

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
# Configure o .env conforme a seção abaixo antes de executar as migrações.
.venv/bin/python manage.py migrate
.venv/bin/python manage.py runserver
```

A instalação acima usa `requirements-dev.txt`, que inclui as dependências de `requirements.txt`, `coverage` e `python-dotenv`. Atualmente, `python-dotenv` é necessário também para iniciar a aplicação, mas está declarado apenas no arquivo de desenvolvimento. Instalar somente `requirements.txt` não instala essa dependência.

Acesse [a página inicial](http://127.0.0.1:8000/). Para encerrar o servidor, pressione `Ctrl+C`.

Se um ambiente virtual existente apontar para um Python removido ou inacessível, recrie-o com uma instalação válida do Python antes de instalar as dependências.

## Rotas

| Endereço | Página |
| --- | --- |
| `/` | Início |
| `/catalogo/` | Catálogo de produtos |
| `/pedidos/` | Painel de pedidos |
| `/pedidos/novo/` | Cadastro de pedido |
| `/pedidos/<id>/editar/` | Edição de pedido |
| `/pedidos/<id>/excluir/` | Confirmação de exclusão lógica de pedido |
| `/produtos/novo/` | Cadastro de produto |
| `/produtos/<id>/editar/` | Edição de produto |
| `/produtos/<id>/excluir/` | Confirmação de exclusão de produto |
| `/categorias/nova/` | Endpoint POST usado pelo modal de categorias |
| `/admin/` | Administração padrão do Django |

O endpoint de categorias retorna JSON: `201` no cadastro e `400` em erros de validação. Requisições GET recebem `405`; o envio exige proteção CSRF.

Para acessar a administração padrão do Django, crie um usuário após executar as migrações. Os modelos de negócio ainda não estão registrados em `core/admin.py`:

```powershell
.\.venv\Scripts\python.exe manage.py createsuperuser
```

## Estrutura

```text
canes_catalogo/
├── config/                     # Configurações e URLs principais
├── core/
│   ├── migrations/             # Migrações do aplicativo
│   ├── static/core/js/         # Menu e modal de cadastro de categorias
│   ├── static/core/css/
│   │   └── style.css           # Estilos compartilhados
│   ├── templates/core/
│   │   ├── base.html           # Estrutura HTML compartilhada
│   │   ├── index.html
│   │   ├── catalogo.html
│   │   ├── pedidos.html
│   │   ├── formulario_produto.html
│   │   ├── formulario_pedido.html
│   │   ├── confirmar_exclusao.html
│   │   ├── confirmar_exclusao_pedido.html
│   │   └── partials/           # Navbar, rodapé e aviso
│   ├── models.py               # Categoria, Produto e Pedido
│   ├── forms.py                # Formulários e validações
│   ├── services.py             # Cálculos do catálogo e dos pedidos
│   ├── views.py                # Dados e contexto das páginas
│   ├── urls.py                 # Rotas do aplicativo
│   └── tests/                  # Testes por responsabilidade
│       ├── __init__.py
│       ├── test_produtos.py
│       ├── test_pedidos.py
│       ├── test_forms.py
│       ├── test_views.py
│       ├── test_categorias.py
│       ├── test_services.py
│       └── test_inicializacao.py
├── scripts/                    # Verificador de cobertura de categorias
├── .coveragerc                 # Configuração da cobertura Python
├── .gitignore
├── manage.py
├── README.md
├── requirements.txt
└── requirements-dev.txt
```

Para alterar os dados, use os formulários de produtos e pedidos. Os cálculos do catálogo e os indicadores de pedidos estão em `core/services.py`.

## Verificações

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test
```

No Linux e macOS, substitua `.\.venv\Scripts\python.exe` por `.venv/bin/python`.

Configure `DATABASE_URL` antes de executar os testes. A suíte usa um banco de testes separado; o usuário PostgreSQL precisa ter permissão para criá-lo. Os comandos documentados não foram executados nesta atualização, e a meta configurada de cobertura não representa uma medição atual.

Os testes cobrem cadastro, edição, validação dos formulários, confirmação e exclusão lógica, preservação do histórico, proteção CSRF, indicadores, lista vazia e links de navegação.

### Cobertura global do backend Python

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m coverage run manage.py test core --noinput
.\.venv\Scripts\python.exe -m coverage report
.\.venv\Scripts\python.exe -m coverage html
.\.venv\Scripts\python.exe -m coverage json
```

A configuração em `.coveragerc` exige 100% de linhas e ramificações. Os relatórios retornam código de saída diferente de zero se a cobertura cair abaixo dessa meta. A coleta usa o arquivo `.coverage.sistema` e inclui todos os arquivos Python de execução de `core` (inclusive migrações), `config` e `manage.py`. Apenas os próprios testes são omitidos da coleta. Ferramentas de desenvolvimento em `scripts/`, dependências, JavaScript, CSS e templates não integram essa medição Python. As aplicações WSGI e ASGI são verificadas com requisições reais em memória; a inicialização por linha de comando também é testada com e sem o Django disponível.

Abra `htmlcov/index.html` para inspecionar o relatório global. O relatório JSON é salvo em `coverage-global.json`. Os testes padrão do Django usam um banco de testes separado do banco configurado para a aplicação.

### Cobertura de categorias

Os testes de categorias estão em `core/tests/test_categorias.py`. Para medir linhas e ramificações e exigir 100% no escopo Python de categorias:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m coverage run --data-file=.coverage.categorias manage.py test core.tests.test_categorias --noinput
.\.venv\Scripts\python.exe -m coverage json --data-file=.coverage.categorias --fail-under=0 -o coverage-categorias.json
.\.venv\Scripts\python.exe scripts/verificar_cobertura_categorias.py
```

O escopo verificado inclui `Categoria`, o relacionamento `Produto.categoria`, `CategoriaForm`, `ProdutoForm`, as views `catalogo`, `cadastrar_categoria`, `cadastrar_produto` e `editar_produto`, além dos cálculos do resumo do catálogo. A verificação falha se houver linhas ou ramificações sem cobertura, código excluído da medição ou símbolos removidos desse escopo. O JSON desse recorte é gerado com `--fail-under=0` porque a execução isolada de categorias não exercita todos os módulos do backend; a exigência de 100% para categorias é aplicada pelo verificador. A execução global acima mantém a exigência de 100% para o backend inteiro. Os testes também conferem a renderização do modal e a exibição das categorias, mas a interação dinâmica do navegador precisa de testes próprios.

Para inspecionar o relatório completo em HTML, execute:

```powershell
.\.venv\Scripts\python.exe -m coverage html --data-file=.coverage.categorias --fail-under=0 --directory=htmlcov/categorias
```

Abra `htmlcov/categorias/index.html`. Para executar a suíte inteira, use `.\.venv\Scripts\python.exe manage.py test core --noinput`.

## Configuração local

`config/settings.py` chama `load_dotenv()` e exige `DATABASE_URL`. Crie um arquivo `.env` na raiz do projeto, junto de `manage.py`, com seus próprios valores:

```dotenv
DATABASE_URL=postgresql://usuario:senha@localhost:5432/canes_catalogo
DJANGO_SECRET_KEY=substitua-por-uma-chave-secreta-propria
```

Crie previamente o banco e o usuário no PostgreSQL e conceda acesso ao banco. As migrações criam as tabelas, mas não criam o banco da aplicação. Sem `DATABASE_URL`, a inicialização falha; não há fallback para SQLite. O driver usado é `psycopg`, declarado em `requirements.txt`.

A URL fornece nome do banco, usuário, senha, host e porta (5432 por padrão). Caracteres especiais no usuário e na senha devem ser codificados para URL. Parâmetros de conexão são repassados ao driver; quando o servidor exigir SSL, por exemplo, acrescente `?sslmode=require`.

Também é possível definir as variáveis diretamente na sessão do PowerShell:

```powershell
$env:DATABASE_URL = 'postgresql://usuario:senha@localhost:5432/canes_catalogo'
$env:DJANGO_SECRET_KEY = 'substitua-por-uma-chave-secreta-propria'
```

Variáveis já definidas no ambiente têm precedência sobre os valores carregados do `.env`. Se `DJANGO_SECRET_KEY` não estiver definida, a configuração gera uma chave temporária.

As configurações atuais usam `DEBUG = True`, `ALLOWED_HOSTS = []` e `TIME_ZONE = 'UTC'`. Definir variáveis com esses nomes no `.env` não altera esses valores, pois eles estão fixos em `settings.py`. Uma implantação exige ajustar essas configurações, manter uma chave estável e configurar o serviço de arquivos estáticos.

O `.gitignore` exclui ambientes virtuais, caches, bancos SQLite locais antigos, logs, variáveis de ambiente e relatórios de cobertura. As migrações, código, templates, CSS e JavaScript devem ser versionados. Arquivos que já estejam rastreados pelo Git não deixam de ser rastreados apenas por serem adicionados ao `.gitignore`.

## Licença

Projeto distribuído sob a licença MIT. Consulte [LICENSE](LICENSE).

## Autoria

Projeto educacional desenvolvido com auxílio de IA. Se utilizado em uma atividade com regras específicas sobre autoria ou uso de IA, informe esse auxílio ao professor.
