# Enlace Digital

API para consulta de escolas e avaliação de acessibilidade. O projeto usa FastAPI, SQLAlchemy, SQLite e Alembic. A API permite pesquisar escolas e bairros, consultar avaliações, cadastrar e autenticar usuários e criar avaliações.

## Conteúdo

- [Requisitos](#requisitos)
- [Executar no macOS e Linux](#executar-no-macos-e-linux)
- [Executar no Windows](#executar-no-windows)
- [Banco de dados e dados iniciais](#banco-de-dados-e-dados-iniciais)
- [Usar a API](#usar-a-api)
- [Estrutura do projeto](#estrutura-do-projeto)
- [Importar escolas de outro CSV](#importar-escolas-de-outro-csv)
- [Notas de implementação](#notas-de-implementação)

## Requisitos

- Python 3.10 ou superior (o código usa anotações de tipos introduzidas no Python 3.10).
- `pip`, incluído nas instalações atuais do Python.
- Git, se o projeto ainda não estiver disponível localmente.

As dependências Python estão fixadas em `requirements.txt`. O banco SQLite é criado localmente; não é necessário instalar um servidor de banco de dados.

## Executar no macOS e Linux

Abra um terminal na pasta do projeto. Se ainda não tiver uma cópia, clone o repositório e entre na pasta:

```bash
git clone <URL_DO_REPOSITORIO>
cd enlace-digital
```

Crie e ative um ambiente virtual:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Instale as dependências, aplique as migrações e inicie o servidor:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
alembic upgrade head
uvicorn main:app --reload
```

Em algumas distribuições Linux, o Python e o módulo para ambientes virtuais são pacotes separados. Instale `python3` e `python3-venv` pelo gerenciador da distribuição se o comando `python3 -m venv .venv` não funcionar.

## Executar no Windows

Use PowerShell ou Prompt de Comando na pasta do projeto. Clone e acesse o repositório, se necessário:

```powershell
git clone <URL_DO_REPOSITORIO>
cd enlace-digital
```

Crie e ative o ambiente virtual no PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Se o PowerShell bloquear a ativação por política de execução, permita scripts locais apenas para o usuário atual e tente ativar novamente:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
.\.venv\Scripts\Activate.ps1
```

No Prompt de Comando, a ativação equivalente é:

```bat
py -3 -m venv .venv
.venv\Scripts\activate.bat
```

Com o ambiente ativado, instale as dependências, aplique as migrações e inicie a API:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
alembic upgrade head
uvicorn main:app --reload
```

## Banco de dados e dados iniciais

O banco padrão é `enlace.db`, na pasta de onde os comandos são executados. A URL está definida como `sqlite:///enlace.db` em `enlace_digital/settings/get_db.py`; rode os comandos a partir da raiz do projeto para manter o arquivo no local esperado.

As migrações em `alembic/versions` criam e atualizam as tabelas. Para conferir a versão aplicada:

```bash
alembic current
```

O arquivo `escolas.csv` contém escolas de exemplo. Depois de aplicar as migrações, para importar essas escolas:

```bash
python -m enlace_digital.helpers.import_schools escolas.csv
```

Para criar um conjunto reproduzível de escolas, usuários e avaliações fictícias:

```bash
python seed_mock.py
```

Esse comando cria 40 usuários e avaliações aleatórias (com semente fixa por padrão). O login gerado é `usuario001@mock.example.com` e a senha é `Enlace@2026`. Use essas credenciais somente em desenvolvimento.

Opções disponíveis para a carga fictícia:

```bash
python seed_mock.py --help
python seed_mock.py --usuarios 50 --anonimas 0.4 --seed 7
```

`--limpar` faz um backup do banco e remove escolas, bairros, avaliações e usuários mock antes de recriar os dados. Contas cujo e-mail não termine em `@mock.example.com` são preservadas. Confira o alvo antes de usar:

```bash
python seed_mock.py --limpar
```

## Usar a API

Com o servidor em execução, acesse:

- API: <http://127.0.0.1:8000>
- Documentação interativa Swagger: <http://127.0.0.1:8000/docs>
- Documentação ReDoc: <http://127.0.0.1:8000/redoc>

Todas as rotas de negócio usam o prefixo `/v1`. Exemplos:

| Método | Rota | Descrição |
| --- | --- | --- |
| `GET` | `/` | Verificação simples, retorna `{"Hello":"World"}` |
| `GET` | `/v1/schools` | Pesquisa escolas; aceita parâmetros de consulta definidos no Swagger |
| `GET` | `/v1/schools/{school_id}` | Detalhes e notas agregadas de uma escola |
| `GET` | `/v1/neighborhoods` | Lista bairros |
| `GET` | `/v1/schools/{school_id}/reviews` | Lista avaliações públicas de uma escola |
| `POST` | `/v1/schools/{school_id}/reviews` | Cria uma avaliação |
| `POST` | `/v1/auth/register` | Cadastra usuário |
| `POST` | `/v1/auth/login` | Autentica usuário e retorna token Bearer |
| `GET` | `/v1/auth/whoami` | Consulta usuário associado ao token |
| `GET` | `/v1/users` | Lista usuários |
| `GET` | `/v1/users/{user_id}` | Consulta usuário |

Os grupos aceitos nas notas são `visual`, `motora`, `intelectual`, `auditiva` e `psicossocial`; cada nota deve ser um inteiro de 1 a 5. A documentação `/docs` mostra os parâmetros, validações e formatos de payload atuais.

Exemplo de pesquisa:

```bash
curl 'http://127.0.0.1:8000/v1/schools?limit=10&offset=0'
```

Exemplo de cadastro de usuário:

```bash
curl -X POST http://127.0.0.1:8000/v1/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"name":"Pessoa Exemplo","email":"pessoa@example.com","password":"senha-segura"}'
```

No PowerShell, para evitar diferenças de interpretação de aspas e continuação de linha, use a interface Swagger em `/docs` ou envie o JSON em uma única linha.

## Estrutura do projeto

```text
.
├── main.py                         # Inicialização FastAPI e CORS
├── seed_mock.py                    # Carga de dados fictícios
├── escolas.csv                     # Dados de escolas para importação
├── alembic.ini                     # Configuração das migrações
├── alembic/versions/               # Histórico do esquema do banco
└── enlace_digital/
    ├── drivers/                    # Rotas HTTP, presenters e autenticação
    ├── interface/
    │   ├── controllers/            # Adaptação entre HTTP e serviços
    │   ├── models/                 # Entidades e mapeamento SQLAlchemy
    │   └── repositories/           # Consultas e persistência
    ├── settings/get_db.py          # Engine, sessões e configuração SQLite
    ├── use_cases/services/         # Regras de negócio e segurança
    └── helpers/                    # Importação de escolas
```

O código segue uma separação em camadas: rotas recebem requisições, presenters validam entradas, controllers encaminham operações aos serviços, e repositories acessam os modelos persistidos.

## Importar escolas de outro CSV

O importador requer um cabeçalho com estas colunas:

```text
nome,bairro,municipio,endereco,latitude,longitude
```

`nome`, `bairro` e `municipio` são obrigatórios. Endereço e coordenadas podem ficar vazios; latitude deve estar entre -90 e 90 e longitude entre -180 e 180. O importador atualiza escolas existentes pela combinação de nome normalizado e bairro, e informa linhas inválidas sem descartar as demais importações bem-sucedidas.

```bash
python -m enlace_digital.helpers.import_schools caminho/para/escolas.csv
```

## Notas de implementação

- O projeto não inclui interface web; ele entrega uma API JSON.
- SQLite usa chaves estrangeiras, espera de bloqueio e modo WAL. O arquivo `enlace.db` e os arquivos auxiliares podem aparecer no diretório de execução.
- `SECRET_KEY` pode ser definido no ambiente para assinar tokens JWT. O código usa `default_secret_key` quando a variável não está definida; configure uma chave aleatória antes de qualquer uso fora de desenvolvimento.
- O CORS está configurado para aceitar qualquer origem. Restrinja `allow_origins` ao publicar a API.
- As rotas `PUT` e `DELETE` de `/v1/schools/{school_id}/reviews/me` respondem `501` atualmente. Embora exista leitura do token Bearer e login, essas operações ainda não implementam a associação/autorização da avaliação.
- O endpoint de criação de avaliação aceita `user_id` derivado do token, mas a operação não exige autenticação; sem token, a avaliação é anônima.
- `GET /v1/users` e `GET /v1/users/{user_id}` estão disponíveis sem autenticação no código atual.
- Não há configuração de implantação ou testes automatizados incluídos nesta versão do repositório.

## Licença

Consulte [LICENSE](LICENSE).
