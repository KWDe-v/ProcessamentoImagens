# API — Processamento de Imagens

Documentação interativa gerada automaticamente (OpenAPI):

- Swagger UI: `GET /docs`
- ReDoc: `GET /redoc`
- Esquema: `GET /openapi.json`

## Endpoints de sistema

| Método | Rota        | Descrição                | Resposta                              |
|--------|-------------|--------------------------|---------------------------------------|
| GET    | `/health`   | Liveness probe           | `{"status": "ok"}`                    |
| GET    | `/version`  | Nome e versão do serviço | `{"name": ..., "version": ...}`       |

## Endpoints de domínio (jobs de processamento)

Prefixo: `/api`.

| Método | Rota                     | Descrição                                          |
|--------|--------------------------|----------------------------------------------------|
| GET    | `/api/backends`          | Lista backends de imagem disponíveis               |
| POST   | `/api/jobs`              | Submete um job (imagem + operações)                |
| GET    | `/api/jobs/{id}`         | Estado e metadados do job                          |
| GET    | `/api/jobs/{id}/result`  | Imagem resultante (bytes) de um job concluído      |

### GET `/api/backends`

Informa o backend padrão e os disponíveis no ambiente (o `opencv` só aparece
quando o extra opcional está instalado).

```json
{ "default": "numpy", "available": ["numpy"] }
```

### POST `/api/jobs`

Envio **multipart/form-data**:

| Campo           | Tipo    | Obrigatório | Descrição                                              |
|-----------------|---------|-------------|--------------------------------------------------------|
| `file`          | arquivo | sim         | Imagem a processar                                     |
| `operations`    | texto   | sim         | Lista de operações em **JSON**                         |
| `backend`       | texto   | não         | `numpy` (padrão) ou `opencv`                           |
| `output_format` | texto   | não         | Formato de saída (`PNG` por padrão)                    |

Cada operação é um objeto com o campo discriminador `kind`:

| `kind`      | Parâmetros                                  |
|-------------|---------------------------------------------|
| `grayscale` | —                                           |
| `resize`    | `max_width` (>0), `max_height` (>0)         |
| `blur`      | `radius` (≥1, padrão 1)                     |
| `threshold` | `threshold` (0–255, padrão 128), `max_value`|
| `edge`      | —                                           |
| `thumbnail` | `max_width` (>0), `max_height` (>0)         |

Exemplo de `operations`:

```json
[
  {"kind": "grayscale"},
  {"kind": "blur", "radius": 2},
  {"kind": "resize", "max_width": 320, "max_height": 320}
]
```

Exemplo com `curl`:

```bash
curl -X POST http://localhost:8000/api/jobs \
  -F "file=@entrada.png" \
  -F 'operations=[{"kind":"grayscale"},{"kind":"edge"}]'
```

Resposta `202 Accepted`:

```json
{ "id": "b1c2...", "status": "pending" }
```

Erros: `400` (arquivo vazio ou JSON inválido) e `422` (operações inválidas).

### GET `/api/jobs/{id}`

Estado completo do job. Estados possíveis: `pending`, `running`, `succeeded`,
`failed`. Quando concluído, `detail` traz o backend, o formato e os metadados de
origem e de resultado (incluindo EXIF, quando presente).

```json
{
  "id": "b1c2...",
  "status": "succeeded",
  "backend": "numpy",
  "output_format": "PNG",
  "operations": [{"kind": "grayscale"}],
  "detail": {
    "backend": "numpy",
    "output_format": "PNG",
    "source": {"width": 640, "height": 480, "mode": "RGB", "format": "PNG", "exif": {}},
    "result": {"width": 640, "height": 480, "mode": "L", "format": "PNG", "exif": {}}
  },
  "error": null,
  "created_at": "2026-07-27T12:00:00+00:00",
  "updated_at": "2026-07-27T12:00:00+00:00"
}
```

Erro: `404` quando o job não existe.

### GET `/api/jobs/{id}/result`

Devolve os **bytes** da imagem resultante com o `Content-Type` correspondente ao
formato de saída (por exemplo, `image/png`).

Erros: `404` (job inexistente) e `409` (job ainda não concluído ou que falhou).
