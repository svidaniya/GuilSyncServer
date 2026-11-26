<img src="img/icon.png" alt="Ícone do GuiL Sync Server" width="128">

# GuiL Sync Server
Código-fonte do servidor de sincronização do **GuiL**. É a base da API oficial e foi
feito para ser usado, adaptado e republicado pela comunidade.

> **Oficial GuiL Sync API:** sinta-se à vontade para usar esta API gratuita para
> sincronizar seus dados no GuiL entre dispositivos.
>
> O servidor oficial do Guil Sync roda em plataformas de hospedagem gratuitas, o que significa
> que pode haver instabilidades, lentidão ou falhas ocasionais na sincronização entre os
> aplicativos.

Se quiser mais estabilidade ou controle total dos seus dados, você pode hospedar o seu próprio
servidor de sincronização usando este código e, se quiser, disponibilizá-lo como
alternativa para a comunidade.

## Sumário

- [GuiL Sync Server](#guil-sync-server)
  - [Sumário](#sumário)
  - [O que é](#o-que-é)
  - [Para quem é](#para-quem-é)
  - [Como funciona](#como-funciona)
  - [Estrutura do projeto](#estrutura-do-projeto)
  - [Rodando localmente](#rodando-localmente)
  - [Colocando em produção](#colocando-em-produção)
  - [Configuração](#configuração)
  - [Contrato de compatibilidade com o GuiL](#contrato-de-compatibilidade-com-o-guil)
    - [1. Autenticação](#1-autenticação)
    - [2. Rotas obrigatórias](#2-rotas-obrigatórias)
    - [3. Corpo e erros](#3-corpo-e-erros)
    - [4. Comportamento obrigatório](#4-comportamento-obrigatório)
    - [5. Recomendações](#5-recomendações)
    - [6. Checklist de compatibilidade](#6-checklist-de-compatibilidade)
  - [Roteiro de teste rápido](#roteiro-de-teste-rápido)
  - [Publicando sua alternativa para a comunidade](#publicando-sua-alternativa-para-a-comunidade)
  - [Segurança](#segurança)
  - [Fora do escopo](#fora-do-escopo)

## O que é

Uma API mínima em **FastAPI** que guarda o **último pacote criptografado** do perfil do
GuiL e o devolve a quem apresentar o token correto.

Ela é um "cofre burro": não descriptografa, não interpreta o conteúdo e não mantém
histórico. O que o servidor enxerga é uma string opaca e um carimbo de data.

## Para quem é

- **Quem quer hospedar o próprio servidor**, com mais estabilidade e controle sobre onde
  os dados ficam.
- **Quem quer oferecer uma alternativa à API oficial** para a comunidade do GuiL.
- **Quem prefere implementar em outra linguagem ou framework.** Qualquer servidor que
  cumpra o [contrato de compatibilidade](#contrato-de-compatibilidade-com-o-guil) abaixo
  funciona no GuiL, não precisa usar este código.

## Como funciona

1. O app cria um token (`POST /tokens`). O token é, ao mesmo tempo, a **credencial** e a
   **chave de criptografia** do pacote, e só é exibido nessa resposta.
2. O app criptografa o JSON do perfil localmente e envia o pacote (`POST /data`). O
   servidor substitui o pacote anterior: **o último sempre vence**.
3. Os outros dispositivos que usam o mesmo token consultam `GET /last_commit`
   periodicamente, no intervalo informado por `GET /about` (`auto_refresh`), e baixam o
   pacote com `GET /data` quando existe uma versão mais nova.
4. Apagar o token (`DELETE /tokens`) remove o token e o pacote ligado a ele.

## Estrutura do projeto

| Componente | Responsabilidade |
|---|---|
| Aplicação FastAPI (`app.main:app`) | Rotas, validação do corpo, autenticação por `Bearer` e respostas de erro. |
| Armazenamento | Uma única tabela (`token_hash`, `created_at`, `data`, `updated_at`). SQLite em testes e desenvolvimento, PostgreSQL em produção, escolhidos por uma URL de banco. Sem ORM e sem ferramenta de migration: a tabela é criada no startup. |
| Limitação de requisições | `slowapi`, por IP e em memória do processo. Por isso, rode com **um único worker**. |
| Configuração | Variáveis de ambiente, com `.env` opcional lido por um leitor simples da biblioteca padrão (sem `python-dotenv`). Variáveis já definidas no processo têm prioridade. |
| Testes | `pytest` com `httpx`, usando um SQLite temporário. Não precisam de PostgreSQL. |

Dependências de produção: `fastapi`, `uvicorn`, `slowapi` e `psycopg[binary]`.
Requisitos: Python 3.12 ou superior.

## Rodando localmente

No PowerShell, a partir da pasta do projeto:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Por padrão a API usa `sqlite:///guilsync.sqlite3`. Para rodar os testes:

```powershell
python -m pytest
```

Depois é só informar `http://127.0.0.1:8000` como rota da API nas configurações de
sincronização do GuiL.

## Colocando em produção

- Use **PostgreSQL**. Crie o banco antes de subir a API:

  ```powershell
  $env:GUILSYNC_DATABASE_URL = 'postgresql://guilsync:senha@127.0.0.1:5432/guilsync?sslmode=require'
  python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
  ```

  `postgres://` também é aceito. Se a senha tiver caracteres especiais, codifique-os
  na URL.
- **Não use SQLite em produção.** Ele existe para testes e desenvolvimento.
- Coloque um **proxy reverso com HTTPS** na frente e mantenha o processo em
  `127.0.0.1` ou em rede privada.
- Rode com **um único worker**, porque o limite de requisições fica em memória.
- Atrás de um proxy, ative `GUILSYNC_TRUST_FORWARDED_FOR=true` somente se ele
  **sobrescrever** o header `X-Forwarded-For`.
- As documentações automáticas (`/docs`, `/redoc`, `/openapi.json`) ficam desativadas.
  Só existem as rotas listadas neste README.
- Backups e retenção do banco são responsabilidade de quem opera o servidor. No
  PostgreSQL, versões antigas do pacote podem permanecer em WAL, bloat e backups até o
  `VACUUM`.

## Configuração

| Variável | Padrão | Descrição |
|---|---|---|
| `GUILSYNC_DATABASE_URL` | `sqlite:///guilsync.sqlite3` | URL do banco. `sqlite:///` só para testes e desenvolvimento; produção usa `postgresql://...`. |
| `GUILSYNC_MAX_DATA_BYTES` | `5242880` (5 MB) | Tamanho máximo do pacote criptografado. |
| `GUILSYNC_RATE_LIMIT_TOKENS` | `3/hour` | Limite de `POST /tokens` e `DELETE /tokens` por IP. |
| `GUILSYNC_RATE_LIMIT_DATA` | `20/minute` | Limite de `POST /data` e `GET /data` por IP. |
| `GUILSYNC_RATE_LIMIT_LAST_COMMIT` | `60/minute` | Limite de `GET /last_commit` por IP. |
| `GUILSYNC_RATE_LIMIT_SYSTEM` | `60/minute` | Limite de `GET /health`, `GET /help` e `GET /about` por IP. |
| `GUILSYNC_TRUST_FORWARDED_FOR` | `false` | Usa o primeiro IP de `X-Forwarded-For`. Só ative atrás de um proxy que sobrescreva esse header. |

---

## Contrato de compatibilidade com o GuiL

Esta seção descreve o que uma API precisa ter para ser considerada **funcional e
compatível com o GuiL**. Este código já cumpre tudo abaixo. Se você for criar o seu
servidor em outra linguagem, use esta seção como especificação.

### 1. Autenticação

O token vai **sempre** no header, nunca na URL, na query string ou no path:

```text
Authorization: Bearer <token>
```

Token ausente, malformado ou inexistente deve devolver **a mesma resposta** nos três
casos, para não revelar se um token existe:

```text
401 {"detail": "Token ausente ou inválido."}
```

### 2. Rotas obrigatórias

| Método | Rota | Token | Resposta de sucesso |
|---|---|:---:|---|
| `POST` | `/tokens` | Não | `201 {"token": "<token>"}`. O token só aparece nesta resposta. |
| `DELETE` | `/tokens` | Sim | `204` sem corpo. Apaga o token **e** o pacote ligado a ele. |
| `POST` | `/data` | Sim | `200 {"updated_at": "<ISO 8601 UTC>"}` |
| `GET` | `/data` | Sim | `200 {"data": "<pacote>", "updated_at": "<ISO 8601 UTC>"}`, ou `{"data": null, "updated_at": null}` se ainda não houver pacote. |
| `GET` | `/last_commit` | Sim | `200 {"last_commit": "<ISO 8601 UTC>"}`, ou `{"last_commit": null}` se ainda não houver envio. |
| `GET` | `/health` | Não | `200 {"status": "ok"}` |
| `GET` | `/about` | Não | `200 {"name": "<nome do servidor>", "auto_refresh": <segundos>}` |
| `GET` | `/help` | Não | `200 {"detail": "<resumo das regras da API>"}` |

Sobre `/about`:

- `name` identifica o servidor. Use um nome próprio (veja
  [Publicando sua alternativa](#publicando-sua-alternativa-para-a-comunidade)).
- `auto_refresh` é o intervalo recomendado, em **segundos**, entre consultas a
  `/last_commit`. O padrão do servidor oficial é `5`.

### 3. Corpo e erros

O corpo aceito em `POST /data` é exatamente:

```json
{ "data": "<string criptografada, opaca para a API>" }
```

- `data` deve ser uma **string não vazia**, com no máximo o tamanho configurado em UTF-8.
- Campos extras são **recusados**.

| Situação | Resposta |
|---|---|
| Token ausente, malformado ou inexistente | `401 {"detail": "Token ausente ou inválido."}` |
| Corpo inválido em `POST /data` | `422` |
| Pacote ou corpo acima do limite | `413` |
| Limite de requisições excedido | `429` com o header `Retry-After` |

### 4. Comportamento obrigatório

- **O último pacote sempre vence.** `POST /data` substitui o anterior.
- **Sem histórico, sem merge.** O servidor guarda apenas o último pacote de cada token.
- **Conteúdo opaco.** O servidor não descriptografa nem interpreta `data`.
- **Datas em ISO 8601, em UTC.**
- **Apagar o token apaga o pacote.** Depois de `DELETE /tokens`, o mesmo token deve passar
  a receber `401`.
- **Sem token ou pacote em logs.** Nenhum dos dois deve ser escrito em log, em nenhuma
  circunstância.

### 5. Recomendações

- **HTTPS em produção.** O token é a credencial e a chave do pacote. Sem TLS, ele pode
  ser lido no caminho.
- **Token forte.** Gere com uma fonte criptograficamente segura e com bastante entropia
  (este código usa `secrets.token_urlsafe(64)`).
- **Guarde só o hash do token.** Este código registra apenas o SHA-256; o valor em claro
  só existe na resposta de `POST /tokens`.
- **Limite por IP**, com limites mais restritos em `POST /tokens` e `DELETE /tokens`.
- **Aceite pacotes de pelo menos 5 MB**, como no servidor oficial.

### 6. Checklist de compatibilidade

- [ ] `POST /tokens` devolve `201` com `{"token": ...}` e não exige autenticação.
- [ ] `DELETE /tokens` devolve `204` e apaga o token e o pacote.
- [ ] `POST /data` salva o pacote, substitui o anterior e devolve `updated_at`.
- [ ] `GET /data` devolve o pacote, ou `data` e `updated_at` nulos se não houver.
- [ ] `GET /last_commit` devolve o carimbo do último envio, ou `null`.
- [ ] `GET /health`, `GET /about` e `GET /help` respondem sem token e no formato acima.
- [ ] O token só é aceito no header `Authorization: Bearer`.
- [ ] Os três casos de token inválido devolvem a mesma resposta `401`.
- [ ] Corpo inválido devolve `422`, corpo grande devolve `413`, excesso de requisições
      devolve `429` com `Retry-After`.
- [ ] Datas em ISO 8601 UTC.
- [ ] Nenhum token ou pacote aparece em log.
- [ ] O servidor roda atrás de HTTPS.

## Roteiro de teste rápido

Rode os comandos abaixo contra o seu servidor. Se todos se comportarem como descrito, ele
está compatível.

**PowerShell**

```powershell
$base = 'https://seu-servidor.exemplo'

Invoke-RestMethod -Uri "$base/health"                                   # {"status":"ok"}
Invoke-RestMethod -Uri "$base/about"                                    # name e auto_refresh

$token = (Invoke-RestMethod -Method Post -Uri "$base/tokens").token
$headers = @{ Authorization = "Bearer $token" }

Invoke-RestMethod -Uri "$base/data" -Headers $headers                   # data e updated_at nulos
Invoke-RestMethod -Method Post -Uri "$base/data" -Headers $headers `
  -ContentType 'application/json' -Body (@{ data = 'pacote-opaco' } | ConvertTo-Json)
Invoke-RestMethod -Uri "$base/data" -Headers $headers                   # devolve 'pacote-opaco'
Invoke-RestMethod -Uri "$base/last_commit" -Headers $headers            # carimbo ISO 8601 UTC

Invoke-RestMethod -Method Delete -Uri "$base/tokens" -Headers $headers  # 204
Invoke-RestMethod -Uri "$base/data" -Headers $headers                   # deve falhar com 401
```

**curl**

```bash
BASE=https://seu-servidor.exemplo

curl -s $BASE/health
curl -s $BASE/about

TOKEN=$(curl -s -X POST $BASE/tokens | python -c "import sys,json;print(json.load(sys.stdin)['token'])")

curl -s -H "Authorization: Bearer $TOKEN" $BASE/data
curl -s -X POST -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"data":"pacote-opaco"}' $BASE/data
curl -s -H "Authorization: Bearer $TOKEN" $BASE/data
curl -s -H "Authorization: Bearer $TOKEN" $BASE/last_commit

curl -s -o /dev/null -w "%{http_code}\n" -X DELETE -H "Authorization: Bearer $TOKEN" $BASE/tokens   # 204
curl -s -o /dev/null -w "%{http_code}\n" -H "Authorization: Bearer $TOKEN" $BASE/data               # 401
```

Teste também sem o header `Authorization` e com um token inventado: as duas respostas
precisam ser idênticas.

## Publicando sua alternativa para a comunidade

Se você vai disponibilizar o seu servidor para outras pessoas:

- **Dê um nome próprio em `/about`.** O nome "Oficial GuiL Sync API" é do servidor oficial.
- **Use HTTPS**, sem exceção.
- **Seja transparente sobre os limites:** tamanho máximo do pacote, limite de requisições
  e quanto tempo os dados ficam guardados.
- **Diga quem opera o servidor.** Como o token trafega no header e também é a chave do
  pacote, quem controla o servidor ou o proxy tecnicamente consegue lê-lo. Quem usa o seu
  servidor precisa saber que está confiando em você.
- **Informe a política de backup e de disponibilidade**, principalmente se rodar em
  hospedagem gratuita.
- **Rode o [roteiro de teste](#roteiro-de-teste-rápido)** antes de divulgar.
- **Mantenha `/help` atualizado** com um resumo das regras e dos limites do seu servidor.

## Segurança

- O token é gerado com `secrets.token_urlsafe(64)` e registrado apenas como **SHA-256**.
  O valor em claro só é devolvido na resposta de `POST /tokens`.
- Nenhum token ou pacote é escrito em log. O access log do uvicorn registra apenas
  método, caminho e status. Para eliminar também o caminho dos logs, use
  `--no-access-log`.
- No SQLite de testes, `PRAGMA secure_delete = ON` e `journal_mode = DELETE` fazem com
  que apagar o token também zere o pacote no arquivo.
- O modelo assume que o **operador da API é confiável**. O modelo zero-knowledge não faz
  parte deste projeto.
- Backups do banco feitos fora da API ficam fora do escopo e são responsabilidade de
  quem opera o servidor.

## Fora do escopo

Contas e login, painel administrativo, histórico, merge, push/WebSocket, Redis, Celery,
ORM, Docker e CI/CD. A API só responde ao que lhe pedem e guarda somente o último pacote
de cada token. A não ser que você queira dar uma de Jensen Huang, ai você pode ficar a vontade.
