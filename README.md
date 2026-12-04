# CANES — Catálogo e pedidos

Projeto didático de Django para estudo de models, formulários, views, rotas, cálculos em Python e templates. Apresenta um catálogo de produtos e um painel de pedidos com persistência em SQLite.

## Funcionalidades

- Página inicial com apresentação do projeto.
- Catálogo com preços, estoque, situação dos produtos e indicadores.
- Painel de pedidos com clientes, quantidades, situações e totais calculados com `Decimal`.
- Cadastro, edição e exclusão lógica de pedidos, com validação de preço e quantidade positivos.
- Mensagens alternativas para listas vazias.
- Saudação personalizada pelo nome informado na URL.
- Herança de templates com `base.html`, componentes reutilizáveis de navbar, rodapé e aviso, e estilos em `core/static/core/css/style.css`.

Produtos e pedidos são cadastrados por formulários e persistidos em SQLite. Para gerenciar pedidos, acesse `/pedidos/` e use as ações de cadastrar, editar e excluir.

A exclusão de um pedido preenche `Pedido.excluido_em`, mantendo o registro e seu número no banco. Pedidos excluídos saem da listagem e dos indicadores e não podem ser editados. Produtos com pedidos vinculados, inclusive excluídos, têm sua exclusão bloqueada para preservar o histórico. O preço unitário é informado no pedido e não muda automaticamente quando o preço do catálogo é alterado.

## Instalação e execução

É necessário ter Python instalado, com suporte à versão do Django declarada em `requirements.txt` (`Django==6.1.2`), e acesso ao `pip`. Execute os comandos na pasta que contém `manage.py`.

### Windows (PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver
```

### Linux e macOS

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py runserver
```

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
| `/ola/Maria/` | Exemplo de saudação personalizada |
| `/admin/` | Administração padrão do Django |

Para acessar a administração, crie um usuário após executar as migrações:

```powershell
.\.venv\Scripts\python.exe manage.py createsuperuser
```

## Estrutura

```text
canes_catalogo/
├── config/                     # Configurações e URLs principais
├── core/
│   ├── migrations/             # Migrações do aplicativo
│   ├── static/core/css/
│   │   └── style.css           # Estilos compartilhados
│   ├── templates/core/
│   │   ├── base.html           # Estrutura HTML compartilhada
│   │   ├── index.html
│   │   ├── catalogo.html
│   │   ├── pedidos.html
│   │   ├── saudacao.html
│   │   └── partials/           # Navbar, rodapé e aviso
│   ├── services.py             # Cálculos e resumo do catálogo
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
├── .gitignore
├── manage.py
├── README.md
└── requirements.txt
```

Para alterar os dados, use os formulários de produtos e pedidos. Os cálculos do catálogo e os indicadores de pedidos estão em `core/services.py`.

## Verificações

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test
```

No Linux e macOS, substitua `.\.venv\Scripts\python.exe` por `.venv/bin/python`.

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

Abra `htmlcov/index.html` para inspecionar o relatório global. O relatório JSON é salvo em `coverage-global.json`. Os testes usam um banco de testes separado, sem alterar o catálogo local.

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

`config/settings.py` lê a variável de ambiente `DJANGO_SECRET_KEY`. Quando ela não está definida, gera uma chave temporária. Para definir uma chave estável na sessão do PowerShell antes de iniciar o servidor:

```powershell
$env:DJANGO_SECRET_KEY = 'substitua-por-uma-chave-secreta-propria'
```

Arquivos `.env` não são carregados automaticamente pela configuração atual. As configurações presentes usam `DEBUG = True` e destinam-se ao desenvolvimento. Uma implantação exige configurar a chave, os hosts permitidos, os arquivos estáticos e desativar o modo de depuração.

O `.gitignore` exclui ambientes virtuais, caches, banco SQLite local, logs, variáveis de ambiente e diretórios de arquivos gerados. As migrações e os arquivos de código, templates e CSS devem ser versionados. Arquivos que já estejam rastreados pelo Git não deixam de ser rastreados apenas por serem adicionados ao `.gitignore`.

## Autoria

Projeto educacional desenvolvido com auxílio de IA. Se utilizado em uma atividade com regras específicas sobre autoria ou uso de IA, informe esse auxílio ao professor.
