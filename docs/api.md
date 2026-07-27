# API — Processamento de Imagens

Documentação interativa gerada automaticamente (OpenAPI):

- Swagger UI: `GET /docs`
- ReDoc: `GET /redoc`
- Esquema: `GET /openapi.json`

## Endpoints de sistema

| Método | Rota        | Descrição                | Resposta                              |
|--------|-------------|--------------------------|---------------------------------------|
| GET    | `/health`   | Liveness probe           | `{"status": "ok"}`                  |
| GET    | `/version`  | Nome e versão do serviço | `{"name": ..., "version": ...}`     |

Endpoints de domínio (Computer Vision) são adicionados na fase de aprofundamento,
sempre acompanhados de modelos Pydantic tipados e testes.
