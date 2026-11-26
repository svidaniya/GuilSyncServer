# GuilSync — API de sincronização do GuiL

API externa mínima em **FastAPI** que guarda o **último pacote criptografado** do JSON do
perfil do GuiL e o devolve a quem apresentar o token. É um "cofre burro": não
descriptografa, não interpreta o conteúdo e não mantém histórico. Usa **SQLite nos
testes** e **PostgreSQL em produção**, escolhidos por uma única URL de banco. Esta é a
Demanda 08 da versão 1.3.0 e vive fora do projeto Electron (`GuiL/GuiL`).

## Requisitos

- Python 3.12 ou superior (testado com 3.12.10).
- PostgreSQL em produção (o SQLite é usado apenas em testes/desenvolvimento local).
- Em produção, a API deve ficar atrás de **HTTPS**. O token viaja no header de cada
  requisição e é, ao mesmo tempo, a credencial e a chave de criptografia do pacote.

## Instalação

No PowerShell, a partir desta pasta:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

As dependências de produção são `fastapi`, `uvicorn`, `slowapi` e `psycopg[binary]`.
`pytest` e `httpx` são usados apenas nos testes. O `.env` é opcional e carregado por um
leitor simples da biblioteca padrão; variáveis já definidas no processo têm prioridade.
Não há `python-dotenv`.

## Rodar

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Por padrão a API usa `sqlite:///guilsync.sqlite3`, para desenvolvimento local e testes.
Em produção, defina `GUILSYNC_DATABASE_URL` com a URL do PostgreSQL antes de subir.

Rode sempre com **um único worker**: o limite de requisições fica em memória do processo.
Em produção, use um proxy reverso com HTTPS na frente da API e mantenha o processo em
`127.0.0.1`/rede privada. As documentações automáticas (`/docs`, `/redoc`,
`/openapi.json`) estão desativadas; só existem as rotas listadas abaixo.

## Testes

```powershell
python -m pytest
```

Os testes usam um SQLite temporário, limites baixos para exercitar `413`/`429` e um IP
único por teste. Não precisam de PostgreSQL; a conexão de produção deve ser validada no
ambiente de produção.

## Configuração

| Variável | Padrão | Descrição |
|---|---|---|
| `GUILSYNC_DATABASE_URL` | `sqlite:///guilsync.sqlite3` | URL do banco. `sqlite:///` apenas para testes/desenvolvimento; produção usa `postgresql://...`. |
| `GUILSYNC_MAX_DATA_BYTES` | `5242880` (5 MB) | Tamanho máximo do pacote criptografado. |
| `GUILSYNC_RATE_LIMIT_TOKENS` | `3/hour` | Limite de `POST /tokens` e de `DELETE /tokens` por IP. |
| `GUILSYNC_RATE_LIMIT_DATA` | `20/minute` | Limite de `POST /data` e `GET /data` por IP. |
| `GUILSYNC_RATE_LIMIT_LAST_COMMIT` | `60/minute` | Limite de `GET /last_commit` por IP. |
| `GUILSYNC_RATE_LIMIT_SYSTEM` | `60/minute` | Limite de `GET /health`, `GET /help` e `GET /about` por IP. |
| `GUILSYNC_TRUST_FORWARDED_FOR` | `false` | Usa o primeiro IP de `X-Forwarded-For`. Só ative atrás de um proxy que **sobrescreva** esse header. |

## Banco de dados

A mesma API funciona com SQLite e PostgreSQL, escolhidos por `GUILSYNC_DATABASE_URL`:

- **SQLite** (`sqlite:///guilsync.sqlite3`): testes automatizados e desenvolvimento
  local. O caminho relativo é resolvido a partir da raiz do projeto; caminhos absolutos
  também são aceitos. Banco em memória não é suportado.
- **PostgreSQL** (`postgresql://usuario:senha@host:5432/guilsync`): produção. Crie o
  banco antes de subir a API; a tabela única é criada no startup com
  `CREATE TABLE IF NOT EXISTS`. O esquema padrão é o `public`, e `?sslmode=require` pode
  ser usado na URL. `postgres://` também é aceito e normalizado para `postgresql://`.
  Se a senha tiver caracteres especiais, codifique-os na URL.

**Não use SQLite em produção.** Ele existe para testes e desenvolvimento local.

```powershell
$env:GUILSYNC_DATABASE_URL = 'postgresql://guilsync:senha@127.0.0.1:5432/guilsync?sslmode=require'
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

- O driver é `psycopg`, sem ORM. Não há ferramenta de migration: a API tem uma única
  tabela, criada/verificada no startup. Mudanças de schema futuras exigem migração manual.
- Cada requisição abre e fecha uma conexão. O volume é limitado pelo `slowapi`; se o
  serviço crescer, um pool pode ser adicionado depois.
- No PostgreSQL, apagar o token remove a linha logicamente, mas versões antigas podem
  permanecer no WAL/bloat até o `VACUUM` e em backups do banco. O operador deve cuidar da
  retenção/backup. No SQLite de testes, `secure_delete` zera o conteúdo.

## Rotas

Token sempre no header, nunca na URL, query string ou path:

```text
Authorization: Bearer <token>
```

| Método | Rota | Token | Resposta |
|---|---|:---:|---|
| `POST` | `/tokens` | Não | `201 {"token": "<token>"}` — exibido só nesta resposta |
| `DELETE` | `/tokens` | Sim | `204` sem corpo; apaga o token e o pacote |
| `POST` | `/data` | Sim | `200 {"updated_at": "<ISO 8601 UTC>"}` |
| `GET` | `/data` | Sim | `200 {"data": "<pacote>" , "updated_at": "..."}` ou `{"data": null, "updated_at": null}` |
| `GET` | `/last_commit` | Sim | `200 {"last_commit": "<ISO 8601 UTC>"}` ou `{"last_commit": null}` |
| `GET` | `/health` | Não | `200 {"status": "ok"}` |
| `GET` | `/about` | Não | `200 {"name": "Oficial GuiL Sync API", "auto_refresh": 5}` |
| `GET` | `/help` | Não | `200 {"detail": "<regras>"}` |

Em `/about`, `name` identifica o servidor e `auto_refresh` informa o intervalo
recomendado entre consultas a `/last_commit`, em segundos (padrão: `5`).

- Token ausente, malformado ou inexistente: `401 {"detail": "Token ausente ou inválido."}`
  (a mesma resposta para os três casos).
- Corpo inválido em `POST /data`: `422`.
- Pacote ou corpo acima do limite: `413`.
- Limite excedido: `429` com `Retry-After`.
- `POST /data` substitui o pacote anterior: **o último sempre vence**.

O corpo aceito é exatamente:

```json
{ "data": "<string criptografada, opaca para a API>" }
```

`data` deve ser uma string não vazia e ter no máximo `GUILSYNC_MAX_DATA_BYTES` em UTF-8.
Campos extras são recusados.

### Exemplo em PowerShell

```powershell
$created = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/tokens
$token = $created.token
$headers = @{ Authorization = "Bearer $token" }

Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/data `
  -Headers $headers -ContentType 'application/json' `
  -Body (@{ data = 'pacote-opaco' } | ConvertTo-Json)

Invoke-RestMethod -Uri http://127.0.0.1:8000/data -Headers $headers
Invoke-RestMethod -Uri http://127.0.0.1:8000/last_commit -Headers $headers
Invoke-RestMethod -Method Delete -Uri http://127.0.0.1:8000/tokens -Headers $headers
```

## Segurança e armazenamento

- O token é gerado com `secrets.token_urlsafe(64)` e registrado apenas como **SHA-256**.
  O valor em claro só é devolvido na resposta de `POST /tokens`.
- A tabela única (`token_hash`, `created_at`, `data`, `updated_at`) existe nos dois bancos.
  No SQLite de testes, `PRAGMA secure_delete = ON` e `journal_mode = DELETE` garantem que
  apagar o token também zere o pacote no arquivo. No PostgreSQL, a linha é removida
  logicamente; versões antigas podem permanecer em WAL/bloat/backups. Não há backup,
  cache ou histórico criado pela API.
- Nenhum token ou pacote é escrito em log. O access log do uvicorn registra apenas
  método, caminho e status. Se quiser eliminar também o caminho/query dos logs, rode com
  `--no-access-log`.
- O limite é por IP e por processo, por isso um único worker. Sem proxy, usa-se o IP da
  conexão. Com proxy, `X-Forwarded-For` só deve ser confiado com
  `GUILSYNC_TRUST_FORWARDED_FOR=true` e um proxy que substitua o header.
- O modelo assume que o operador da API é confiável. Como o token também é a chave de
  criptografia e trafega no header, quem controla o servidor/proxy tecnicamente consegue
  lê-lo. O modelo zero-knowledge não faz parte desta demanda.
- **HTTPS é obrigatório em produção**. Sem TLS, o token e o pacote podem ser lidos no
  caminho. Backups do banco (SQLite ou PostgreSQL) feitos fora da API ficam fora do
  escopo e são responsabilidade de quem opera o servidor.

## Fora do escopo

Contas/login, painel administrativo, histórico, merge, push/WebSocket, Redis, Celery,
ORM, Docker e CI/CD. A API só responde ao que lhe pedem e guarda somente o último
pacote de cada token.
