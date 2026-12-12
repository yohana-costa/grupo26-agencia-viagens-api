![Agência de Viagens — API de Pacotes Turísticos](./docs/capa.jpg)

<p align="center">
  <a href="#início-rápido">Início Rápido</a> •
  <a href="#arquitetura-em-camadas">Arquitetura</a> •
  <a href="#rotas-e-parâmetros">Rotas</a> •
  <a href="#exemplos-de-requisições">Exemplos</a> •
  <a href="#regras-de-validação-e-erros">Validações</a> •
  <a href="#testes-e-coleções">Testes</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.12+-0284C7?style=flat-square" alt="Python 3.12+" />
  <img src="https://img.shields.io/badge/django-6.0-0F766E?style=flat-square" alt="Django 6.0" />
  <img src="https://img.shields.io/badge/mysql-8.0-0284C7?style=flat-square" alt="MySQL 8.0" />
  <img src="https://img.shields.io/badge/drf-3.18-EA580C?style=flat-square" alt="DRF 3.18" />
  <img src="https://img.shields.io/badge/suite-20%20testes%20ok-16A34A?style=flat-square" alt="Testes OK" />
</p>

---

## Sobre o Projeto

Backend REST construído para o **Grupo 26** (Programa Trilhas), voltado à operação de uma **agência de viagens**. O serviço centraliza o catálogo de pacotes turísticos, controla o saldo de vagas em tempo real e protege o fluxo de reservas contra *overbooking* usando bloqueio transacional no banco de dados.

**Equipe do Grupo 26:** Yohana Costa, André Frazão, Emanuelle Bruzaca e Ângela Assunção.

### Principais entregas

- CRUD completo de quatro entidades: pacotes (`/api/pacotes/`), destinos (`/api/destinos/`), clientes (`/api/clientes/`) e reservas (`/api/reservas/`), com `409 Conflict` ao apagar registros em uso
- Camada de serviços isolada (`pacotes/services.py`) para reserva atômica (`select_for_update`) e resumo operacional em 1 consulta SQL
- Paginação (`?page=`, `?page_size=`), filtros (`?destino=`, `?preco_max=`, `?ativo=`, `?apenas_disponiveis=`), busca (`?search=`) e ordenação (`?ordering=`)
- Validações de domínio em português no serializer (preço positivo, data futura e vagas disponíveis limitadas ao total)
- Suíte modular de testes (`pacotes/tests/`), coleção Postman (`colecao/`) e arquivo `.http` (`docs/requisicoes.http`)

---

## Início Rápido

### Pré-requisitos

- Python 3.12+ e Git
- Docker (Docker Desktop no Windows e macOS; Docker Engine com o plugin Compose no Linux)
- **Somente Linux:** bibliotecas para compilar o `mysqlclient`
  - Fedora: `sudo dnf install gcc python3-devel mysql-devel pkgconf-pkg-config`
  - Ubuntu/Debian: `sudo apt install build-essential python3-dev default-libmysqlclient-dev pkg-config`

### Passo a passo

**1. Clonar o repositório**
```bash
git clone https://github.com/yohana-costa/grupo26-agencia-viagens-api.git
cd grupo26-agencia-viagens-api
```

**2. Criar o `.env`** a partir do molde e definir as senhas. `MYSQL_PASSWORD` e `DB_PASSWORD` precisam ter o mesmo valor.
```bash
# Linux e macOS
cp .env.example .env
# Windows (PowerShell)
Copy-Item .env.example .env
```
> O `.env` fica só na sua máquina (está no `.gitignore`). Nunca suba esse arquivo para o repositório.

**3. Subir o banco MySQL com Docker** e esperar o status `healthy`:
```bash
docker compose up -d
docker compose ps
```

**4. Criar o ambiente virtual e instalar as dependências**
```bash
# Linux e macOS
python3 -m venv .venv && source .venv/bin/activate
# Windows (PowerShell)
python -m venv .venv; .\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

**5. Criar as tabelas, carregar os dados de exemplo, criar o superusuário e rodar**
```bash
python manage.py migrate
python manage.py loaddata pacotes/fixtures/pacotes.json
python manage.py createsuperuser
python manage.py runserver
```

> **Dica para testar o `409 Conflict`:** a fixture carrega **Lençóis Maranhenses** (20 vagas), **Fernando de Noronha** (apenas **2 vagas**) e **Gramado** (30 vagas). Reservar 3 ou mais vagas no pacote `2` (Fernando de Noronha) dispara imediatamente o erro `409`.

Endereços locais:
- API: `http://127.0.0.1:8000/api/pacotes/`
- Resumo: `http://127.0.0.1:8000/api/pacotes/resumo/`
- Admin: `http://127.0.0.1:8000/admin/` (use o superusuário criado no passo 5)

### Por que o Django está na versão 6.0?

O Django 6.1 deixou de oferecer suporte ao MySQL anterior à versão 8.4. Como este projeto usa o **MySQL 8.0** em Docker, o `requirements.txt` fixa o **Django 6.0** (`Django==6.0.11`), que funciona com o MySQL 8.0. Por isso, não atualize o Django para a 6.1 sem antes trocar a imagem do banco no `docker-compose.yml` para `mysql:8.4`.

## Backup e Restauração do Banco

O MySQL roda no container `db`, então o `mysqldump` é executado dentro dele. As credenciais vêm das variáveis do próprio container (as mesmas do `.env`), sem precisar digitá-las.

**Gerar o backup** (cria o arquivo `backups/backup.sql`):
```bash
mkdir -p backups
docker compose exec db sh -c 'mysqldump --no-tablespaces -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"' > backups/backup.sql
```

**Restaurar o backup** (sobrescreve as tabelas atuais com o conteúdo do arquivo):
```bash
docker compose exec -T db sh -c 'mysql -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"' < backups/backup.sql
```

> - A opção `--no-tablespaces` é necessária porque o usuário da aplicação não é administrador do MySQL.
> - O aviso `Using a password on the command line interface can be insecure` é esperado e inofensivo neste uso local.
> - A pasta `backups/` está no `.gitignore`, porque o arquivo pode conter dados reais.
> - No Windows, rode esses comandos no **Git Bash** ou no **CMD**. O PowerShell altera a codificação do arquivo gerado e não aceita o operador `<`.

---

## Arquitetura em Camadas

O projeto separa responsabilidades de HTTP, validação de entrada, regras de negócio e persistência:

```mermaid
graph TD
    HTTP["Requisição HTTP"] --> URLS["config/urls.py → pacotes/urls.py"]
    URLS -->|"GET /api/pacotes/resumo/"| RESUMO_VIEW["views.resumo"]
    URLS -->|"DefaultRouter /api/pacotes/"| VIEWSET["views.PacoteViewSet"]
    VIEWSET --> SERIALIZER["serializers.py\n(PacoteSerializer / ReservaInputSerializer)"]
    VIEWSET -->|"POST /{id}/reservar/"| SERVICE["services.py\n(reservar_vagas com select_for_update)"]
    RESUMO_VIEW --> SERVICE_R["services.py\n(obter_resumo_operacional em 1 query)"]
    SERIALIZER --> MODEL["models.Pacote"]
    SERVICE --> MODEL
    SERVICE_R --> MODEL
    MODEL --> MYSQL[("MySQL 8.0 (Docker)")]
```

| Camada / Pasta | Responsabilidade |
|---|---|
| `pacotes/models.py` | Entidades `Destino`, `Cliente`, `Pacote` e `Reserva`, com chaves estrangeiras `PROTECT` |
| `pacotes/serializers.py` | Um serializer por entidade, validações em PT-BR e contrato JSON explícito (relações enviadas como ID) |
| `pacotes/services.py` | Lógica transacional de reservas (`ReservaConflitoError`) e agregação do resumo |
| `pacotes/views.py` | `ViewSet` de Destino, Cliente, Pacote e Reserva, filtros de queryset, ação `reservar`, view `resumo` e erro `409` ao apagar registro em uso |
| `pacotes/pagination.py` | Paginação configurável (`page_size = 10`, limite `50`) |
| `pacotes/admin.py` | Admin customizado com preço formatado em `R$` e coluna de ocupação |
| `pacotes/tests/` | Testes automatizados divididos por domínio (`crud`, `validacoes`, `reservas`, `filtros_resumo`) |

## Modelo de Dados

### Diagrama ER

```mermaid
erDiagram
    DESTINO ||--o{ PACOTE : possui
    PACOTE ||--o{ RESERVA : recebe
    CLIENTE ||--o{ RESERVA : faz

    DESTINO {
        bigint id PK
        varchar cidade
        varchar pais
        text descricao
        text atracoes
    }
    CLIENTE {
        bigint id PK
        varchar nome
        varchar cpf UK
        varchar passaporte
        varchar telefone
    }
    PACOTE {
        bigint id PK
        bigint destino_id FK
        text descricao
        decimal preco
        date data_saida
        int duracao_dias
        int vagas_total
        int vagas_disponiveis
        boolean ativo
        datetime criado_em
    }
    RESERVA {
        bigint id PK
        bigint pacote_id FK
        bigint cliente_id FK
        int quantidade_pessoas
        decimal valor_total
        datetime data_reserva
        varchar status
    }
```

### Entidades

| Entidade | Campos | Restrições e ordenação |
|---|---|---|
| `Destino` | `cidade` (Char 80), `pais` (Char 60), `descricao` (Text), `atracoes` (Text, opcional) | Único: (`cidade`, `pais`). Ordenação: `cidade`, `pais` |
| `Cliente` | `nome` (Char 120), `cpf` (Char 11), `passaporte` (Char 20, opcional), `telefone` (Char 15) | `cpf` único. Ordenação: `nome` |
| `Pacote` | `destino` (FK), `descricao` (Text, opcional), `preco` (Decimal 10,2), `data_saida` (Date), `duracao_dias`, `vagas_total`, `vagas_disponiveis` (inteiros positivos), `ativo` (Boolean), `criado_em` (automático) | Ordenação: `data_saida`, `id` |
| `Reserva` | `pacote` (FK), `cliente` (FK), `quantidade_pessoas` (inteiro positivo), `valor_total` (Decimal 10,2), `data_reserva` (automático), `status` (confirmada, cancelada ou concluida) | `status` padrão: `confirmada`. Ordenação: `-data_reserva` |

### Relacionamentos e `on_delete`

| Chave estrangeira | Tipo | `on_delete` | `related_name` | Motivo |
|---|---|---|---|---|
| `Pacote.destino` → `Destino` | N:1 | `PROTECT` | `pacotes` | Um destino que ainda tem pacotes não pode ser apagado, evitando pacotes sem destino. |
| `Reserva.pacote` → `Pacote` | N:1 | `PROTECT` | `reservas` | Um pacote com reservas não pode ser apagado, preservando o histórico de vendas. |
| `Reserva.cliente` → `Cliente` | N:1 | `PROTECT` | `reservas` | Um cliente com reservas não pode ser apagado, preservando os registros financeiros. |

Foi usado `PROTECT` em todas as relações, e não `CASCADE`, porque apagar um registro "pai" removeria em cascata reservas e valores já registrados, o que causaria perda de dados sem aviso.

### Prints do DBeaver

Conexão feita no DBeaver (host `127.0.0.1`, porta `3306`, banco `agencia_db`, usuário `agencia_user`) e as tabelas criadas pelas migrations:

![Tabelas criadas no MySQL, vistas no DBeaver](./docs/dbeaver-tabelas.png)

Diagrama (*View Diagram*) das 4 tabelas do projeto, com as chaves estrangeiras:

![Diagrama das tabelas no DBeaver](./docs/dbeaver-diagrama.png)

---

## Rotas e Parâmetros

O roteador DRF expõe 4 recursos sob `/api/`. Todas as listas são paginadas.

### Destinos — `/api/destinos/`

| Verbo | Caminho | Finalidade | Status |
|---|---|---|---|
| `GET` | `/api/destinos/` | Lista paginada de destinos | `200` |
| `POST` | `/api/destinos/` | Cria um destino | `201` / `400` |
| `GET` | `/api/destinos/{id}/` | Detalha um destino | `200` / `404` |
| `PUT` | `/api/destinos/{id}/` | Substitui todos os campos | `200` / `400` |
| `PATCH` | `/api/destinos/{id}/` | Atualiza campos específicos | `200` / `400` |
| `DELETE` | `/api/destinos/{id}/` | Remove o destino | `204` / `404` / `409` (tem pacotes) |

### Clientes — `/api/clientes/`

| Verbo | Caminho | Finalidade | Status |
|---|---|---|---|
| `GET` | `/api/clientes/` | Lista paginada de clientes | `200` |
| `POST` | `/api/clientes/` | Cria um cliente | `201` / `400` |
| `GET` | `/api/clientes/{id}/` | Detalha um cliente | `200` / `404` |
| `PUT` | `/api/clientes/{id}/` | Substitui todos os campos | `200` / `400` |
| `PATCH` | `/api/clientes/{id}/` | Atualiza campos específicos | `200` / `400` |
| `DELETE` | `/api/clientes/{id}/` | Remove o cliente | `204` / `404` / `409` (tem reservas) |

### Pacotes — `/api/pacotes/`

| Verbo | Caminho | Finalidade | Status |
|---|---|---|---|
| `GET` | `/api/pacotes/` | Lista paginada de pacotes | `200` |
| `POST` | `/api/pacotes/` | Cria um pacote (`destino` = ID) | `201` / `400` |
| `GET` | `/api/pacotes/{id}/` | Detalha um pacote | `200` / `404` |
| `PUT` | `/api/pacotes/{id}/` | Substitui todos os campos | `200` / `400` |
| `PATCH` | `/api/pacotes/{id}/` | Atualiza campos específicos | `200` / `400` |
| `DELETE` | `/api/pacotes/{id}/` | Remove o pacote | `204` / `404` / `409` (tem reservas) |
| `GET` | `/api/pacotes/resumo/` | Métricas de pacotes, vagas, preços e pacotes por destino | `200` |
| `POST` | `/api/pacotes/{id}/reservar/` | Reserva `quantidade` vagas (padrão `1`) | `200` / `409` |

### Reservas — `/api/reservas/`

| Verbo | Caminho | Finalidade | Status |
|---|---|---|---|
| `GET` | `/api/reservas/` | Lista paginada de reservas | `200` |
| `POST` | `/api/reservas/` | Cria uma reserva (`pacote` e `cliente` = IDs) | `201` / `400` |
| `GET` | `/api/reservas/{id}/` | Detalha uma reserva | `200` / `404` |
| `PUT` | `/api/reservas/{id}/` | Substitui todos os campos | `200` / `400` |
| `PATCH` | `/api/reservas/{id}/` | Atualiza campos específicos | `200` / `400` |
| `DELETE` | `/api/reservas/{id}/` | Remove a reserva | `204` / `404` |

### Query strings disponíveis

**`GET /api/pacotes/`**

- `?destino=1` — filtra pelo **ID** do destino (`400` se não for número)
- `?preco_max=3200.00` — filtra pacotes até o valor informado (`400` se inválido ou negativo)
- `?ativo=true` — filtra por status ativo/inativo (`true` ou `false`)
- `?apenas_disponiveis=true` — exibe somente pacotes com `vagas_disponiveis > 0`
- `?search=Gramado` — busca textual na cidade do destino e na descrição
- `?ordering=-preco` — ordena por `data_saida`, `preco`, `duracao_dias`, `vagas_disponiveis` ou `criado_em`
- `?page=1&page_size=2` — paginação customizável

**`GET /api/destinos/`**: `?search=Gramado` (cidade ou país) e `?ordering=pais`

**`GET /api/clientes/`**: `?search=Maria` (nome ou CPF) e `?ordering=nome`

**`GET /api/reservas/`**: `?status=confirmada`, `?pacote=1`, `?cliente=1` e `?ordering=-valor_total`

---

## Exemplos de Requisições

<details open>
<summary><strong>POST /api/pacotes/2/reservar/ — Reserva com 200 OK e conflito 409</strong></summary>

**Sucesso (`200 OK`):**
```bash
curl -X POST http://127.0.0.1:8000/api/pacotes/2/reservar/ \
  -H "Content-Type: application/json" \
  -d '{"quantidade": 1}'
```
```json
{
  "id": 2,
  "destino": 2,
  "descricao": "",
  "preco": "4800.00",
  "data_saida": "2027-05-10",
  "duracao_dias": 7,
  "vagas_total": 15,
  "vagas_disponiveis": 1,
  "ativo": true,
  "criado_em": "2026-12-01T00:13:07.227000-03:00"
}
```

**Sem vagas suficientes (`409 Conflict`):**
```bash
curl -X POST http://127.0.0.1:8000/api/pacotes/2/reservar/ \
  -H "Content-Type: application/json" \
  -d '{"quantidade": 5}'
```
```json
{
  "erro": "Não há vagas suficientes disponíveis para realizar a reserva.",
  "vagas_disponiveis": 1,
  "quantidade_solicitada": 5
}
```
</details>

<details>
<summary><strong>GET /api/pacotes/ — Listagem paginada (200 OK)</strong></summary>

```json
{
  "count": 3,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "destino": 1,
      "descricao": "",
      "preco": "2500.00",
      "data_saida": "2027-03-15",
      "duracao_dias": 5,
      "vagas_total": 20,
      "vagas_disponiveis": 20,
      "ativo": true,
      "criado_em": "2026-12-01T00:09:46.419000-03:00"
    },
    {
      "id": 2,
      "destino": 2,
      "descricao": "",
      "preco": "4800.00",
      "data_saida": "2027-05-10",
      "duracao_dias": 7,
      "vagas_total": 15,
      "vagas_disponiveis": 2,
      "ativo": true,
      "criado_em": "2026-12-01T00:13:07.227000-03:00"
    },
    {
      "id": 3,
      "destino": 3,
      "descricao": "",
      "preco": "3200.00",
      "data_saida": "2027-07-20",
      "duracao_dias": 4,
      "vagas_total": 30,
      "vagas_disponiveis": 30,
      "ativo": true,
      "criado_em": "2026-12-01T00:14:06.566000-03:00"
    }
  ]
}
```
</details>

<details>
<summary><strong>GET /api/pacotes/{id}/ — Detalhe (200 OK) e id inexistente (404 Not Found)</strong></summary>

**Sucesso (`200 OK`) — `GET /api/pacotes/1/`:**
```json
{
  "id": 1,
  "destino": 1,
  "descricao": "",
  "preco": "2500.00",
  "data_saida": "2027-03-15",
  "duracao_dias": 5,
  "vagas_total": 20,
  "vagas_disponiveis": 20,
  "ativo": true,
  "criado_em": "2026-12-01T00:09:46.419000-03:00"
}
```

**Id inexistente (`404 Not Found`) — `GET /api/pacotes/999/`:**
```json
{
  "detail": "No Pacote matches the given query."
}
```
</details>

<details>
<summary><strong>POST /api/pacotes/ — Cadastro (201 Created) e dados inválidos (400 Bad Request)</strong></summary>

**Requisição:**
```json
{
  "destino": 4,
  "descricao": "Flutuação em águas cristalinas e passeio nas grutas.",
  "preco": "2890.00",
  "data_saida": "2027-09-15",
  "duracao_dias": 5,
  "vagas_total": 18,
  "vagas_disponiveis": 18,
  "ativo": true
}
```

**Resposta (`201 Created`):**
```json
{
  "id": 4,
  "destino": 4,
  "descricao": "Flutuação em águas cristalinas e passeio nas grutas.",
  "preco": "2890.00",
  "data_saida": "2027-09-15",
  "duracao_dias": 5,
  "vagas_total": 18,
  "vagas_disponiveis": 18,
  "ativo": true,
  "criado_em": "2026-12-04T17:51:46.906193-03:00"
}
```

**Dados inválidos (`400 Bad Request`)** — preço negativo e data no passado:
```json
{
  "destino": 4,
  "preco": "-10.00",
  "data_saida": "2020-01-01",
  "duracao_dias": 5,
  "vagas_total": 10,
  "vagas_disponiveis": 10,
  "ativo": true
}
```
```json
{
  "preco": [
    "O preço do pacote deve ser maior que zero."
  ],
  "data_saida": [
    "A data de saída deve estar no futuro."
  ]
}
```
</details>

<details>
<summary><strong>PUT e PATCH /api/pacotes/{id}/ — Edição (200 OK) e DELETE (204 No Content)</strong></summary>

**PUT `/api/pacotes/1/`** — substitui todos os campos. Requisição:
```json
{
  "destino": 1,
  "descricao": "Roteiro completo com Lagoa Azul e Rio Preguiças.",
  "preco": "2750.00",
  "data_saida": "2027-03-15",
  "duracao_dias": 5,
  "vagas_total": 20,
  "vagas_disponiveis": 18,
  "ativo": true
}
```
Resposta (`200 OK`):
```json
{
  "id": 1,
  "destino": 1,
  "descricao": "Roteiro completo com Lagoa Azul e Rio Preguiças.",
  "preco": "2750.00",
  "data_saida": "2027-03-15",
  "duracao_dias": 5,
  "vagas_total": 20,
  "vagas_disponiveis": 18,
  "ativo": true,
  "criado_em": "2026-12-01T00:09:46.419000-03:00"
}
```

**PATCH `/api/pacotes/3/`** — altera apenas os campos enviados. Requisição:
```json
{
  "preco": "3100.00"
}
```
Resposta (`200 OK`):
```json
{
  "id": 3,
  "destino": 3,
  "descricao": "",
  "preco": "3100.00",
  "data_saida": "2027-07-20",
  "duracao_dias": 4,
  "vagas_total": 30,
  "vagas_disponiveis": 30,
  "ativo": true,
  "criado_em": "2026-12-01T00:14:06.566000-03:00"
}
```

**DELETE `/api/pacotes/3/`:** retorna `204 No Content` sem corpo.
</details>

<details>
<summary><strong>GET /api/pacotes/resumo/ — Resumo operacional (200 OK)</strong></summary>

```json
{
  "total_pacotes": 3,
  "pacotes_ativos": 3,
  "pacotes_inativos": 0,
  "pacotes_esgotados": 0,
  "total_vagas": 65,
  "vagas_disponiveis": 52,
  "vagas_ocupadas": 13,
  "preco_medio": "3500.00",
  "menor_preco": "2500.00",
  "maior_preco": "4800.00",
  "pacotes_por_destino": [
    {
      "id": 2,
      "cidade": "Fernando de Noronha",
      "pais": "Brasil",
      "total_pacotes": 1
    },
    {
      "id": 3,
      "cidade": "Gramado",
      "pais": "Brasil",
      "total_pacotes": 1
    },
    {
      "id": 1,
      "cidade": "Lençóis Maranhenses",
      "pais": "Brasil",
      "total_pacotes": 1
    }
  ]
}
```
</details>

<details>
<summary><strong>Destinos — POST /api/destinos/ (201 Created), duplicado (400) e DELETE em uso (409)</strong></summary>

**Requisição:**
```json
{
  "cidade": "Bonito",
  "pais": "Brasil",
  "descricao": "Rios de águas cristalinas e grutas no Mato Grosso do Sul.",
  "atracoes": "Gruta do Lago Azul, Rio Sucuri"
}
```

**Resposta (`201 Created`):**
```json
{
  "id": 4,
  "cidade": "Bonito",
  "pais": "Brasil",
  "descricao": "Rios de águas cristalinas e grutas no Mato Grosso do Sul.",
  "atracoes": "Gruta do Lago Azul, Rio Sucuri"
}
```

**Cidade e país já cadastrados (`400 Bad Request`)** — ao repetir `Gramado` / `Brasil`:
```json
{
  "non_field_errors": [
    "Os campos cidade, pais devem criar um set único."
  ]
}
```

**`DELETE /api/destinos/1/` com pacotes vinculados (`409 Conflict`):**
```json
{
  "erro": "Não é possível apagar este destino pois existem pacotes vinculados a ele."
}
```
</details>

<details>
<summary><strong>Clientes — POST /api/clientes/ (201 Created), CPF inválido (400) e DELETE em uso (409)</strong></summary>

**Requisição:**
```json
{
  "nome": "Maria Souza",
  "cpf": "12345678901",
  "passaporte": "AB123456",
  "telefone": "98991234567"
}
```

**Resposta (`201 Created`):**
```json
{
  "id": 1,
  "nome": "Maria Souza",
  "cpf": "12345678901",
  "passaporte": "AB123456",
  "telefone": "98991234567"
}
```

**CPF com menos de 11 dígitos (`400 Bad Request`):**
```json
{
  "cpf": [
    "O CPF deve conter exatamente 11 dígitos numéricos."
  ]
}
```

**CPF já cadastrado (`400 Bad Request`):**
```json
{
  "cpf": [
    "cliente com este cpf já existe."
  ]
}
```

**`DELETE /api/clientes/1/` com reservas vinculadas (`409 Conflict`):**
```json
{
  "erro": "Não é possível apagar este cliente pois existem reservas vinculadas a ele."
}
```
</details>

<details>
<summary><strong>Reservas — POST /api/reservas/ (201 Created) e pacote inexistente (400)</strong></summary>

**Requisição:**
```json
{
  "pacote": 1,
  "cliente": 1,
  "quantidade_pessoas": 2,
  "valor_total": "5000.00",
  "status": "confirmada"
}
```

**Resposta (`201 Created`):**
```json
{
  "id": 1,
  "pacote": 1,
  "cliente": 1,
  "quantidade_pessoas": 2,
  "valor_total": "5000.00",
  "data_reserva": "2026-12-12T18:19:45.306990-03:00",
  "status": "confirmada"
}
```

**Pacote inexistente (`400 Bad Request`)** — ao enviar `"pacote": 999`:
```json
{
  "pacote": [
    "Pacote não encontrado. Informe um ID válido."
  ]
}
```
</details>

---

## Regras de Validação e Erros

- **`preco > 0`**: `"O preço do pacote deve ser maior que zero."`
- **`data_saida` futura**: `"A data de saída deve estar no futuro."`
- **`vagas_disponiveis <= vagas_total`**: `"O número de vagas disponíveis não pode ser maior que o total de vagas."`
- **`cpf` do cliente**: `"O CPF deve conter exatamente 11 dígitos numéricos."` (e não pode se repetir)
- **Destino único**: não é possível cadastrar a mesma combinação de `cidade` e `pais` duas vezes
- **Referências válidas**: `destino` (no pacote) e `pacote`/`cliente` (na reserva) devem ser IDs existentes, senão `400`
- **Apagar registro em uso**: destino com pacotes, pacote com reservas e cliente com reservas retornam `409` (`on_delete=PROTECT`)
- **Status HTTP cobertos**: `200`, `201`, `204`, `400` (validação/filtro inválido), `404` (ID inexistente), `405` (verbo não permitido na coleção) e `409` (falta de vagas ou pacote inativo na reserva).

---

## Testes e Coleções

Execute a suíte automatizada modular:

```bash
python manage.py test -v 2
```

Os testes estão organizados em [`pacotes/tests/`](./pacotes/tests/):
- `test_crud.py` — Model, Admin, CRUD completo, `404` e `405`
- `test_validacoes.py` — Preço, data futura, limite de vagas em `POST`/`PATCH`, destino e duração
- `test_reservas.py` — Fluxo transacional de reserva (`200`, `400`, `404`, `409` por falta de vagas e pacote inativo)
- `test_filtros_resumo.py` — Filtros, busca, ordenação, paginação e garantia de 1 query SQL no `/resumo/`

Para testes manuais rápidos:
- **Postman / Insomnia / Thunder Client**: importe [`colecao/agencia_viagens_api.postman_collection.json`](./colecao/agencia_viagens_api.postman_collection.json)
- **VS Code REST Client / IntelliJ**: abra e execute [`docs/requisicoes.http`](./docs/requisicoes.http)
