        # Processamento de Imagens

        > Pipeline de visão computacional com jobs assíncronos.

        ![python](https://img.shields.io/badge/python-3.12+-3776AB?logo=python&logoColor=white)
        ![license](https://img.shields.io/badge/license-MIT-green)
        ![style](https://img.shields.io/badge/lint-ruff-000000)
        ![types](https://img.shields.io/badge/typing-mypy%20strict-blue)

        Projeto **15** de um portfólio de 20 sistemas Python independentes de nível
        avançado. Domínio: **Computer Vision**. Cada repositório é autossuficiente, tipado,
        testado e pronto para container.

        ## Funcionalidades

        - Upload e pipeline encadeado de transformações (grayscale, resize, blur,
          threshold, detecção de bordas por Sobel, thumbnail)
- Backend de imagem selecionável: **NumPy/Pillow** (padrão, puro) ou **OpenCV** (opcional)
- Processamento assíncrono via Celery
- Geração de thumbnails e extração de metadados EXIF (Pillow)
- API de submissão e status de jobs

        ## Stack

        FastAPI · NumPy · Pillow · Celery · Redis · structlog · OpenCV (opcional)

        > **OpenCV é opcional.** Todas as operações essenciais funcionam apenas com
        > NumPy/Pillow. Instale o backend acelerado com o extra `opencv` quando houver
        > *wheel* para a sua versão de Python: `pip install -e ".[opencv]"`.

        ## Arquitetura

        Arquitetura em camadas com separação estrita de responsabilidades (SOLID),
        configuração 12-factor via variáveis de ambiente e logging estruturado.
        Detalhes em [`docs/architecture.md`](docs/architecture.md).

        ```
        Projeto15_ProcessamentoImagens/
        ├── src/imgproc/          # código-fonte da aplicação
        ├── tests/                # testes automatizados (pytest)
        ├── docs/                 # arquitetura, instalação e API
        ├── .github/workflows/    # pipeline de CI (lint + mypy + testes)
        ├── Dockerfile            # imagem de produção multi-stage
        ├── docker-compose.yml    # orquestração de serviços
├── pyproject.toml        # dependências e ferramentas
        └── .env.example          # variáveis de ambiente
        ```

        ## Instalação

        Requisitos: Python 3.12+. Passo a passo detalhado em
        [`docs/installation.md`](docs/installation.md).

        ```bash
        python -m venv .venv
        source .venv/bin/activate            # Windows: .venv\Scripts\activate
        pip install -e ".[dev]"
        cp .env.example .env
        ```

        ## Execução

        ```bash
        uvicorn imgproc.main:app --reload
        ```

        ### Docker

        ```bash
        docker compose up --build
        ```

## API

Com o servidor no ar, a documentação interativa fica em:

- Swagger UI: `http://localhost:8000/docs`
- OpenAPI JSON: `http://localhost:8000/openapi.json`
- Health check: `GET /health` · Versão: `GET /version`

Consulte [`docs/api.md`](docs/api.md) para o contrato completo.

        ## Testes & Qualidade

        ```bash
        pytest              # suíte de testes
        ruff check src tests
        mypy src
        ```

        Toda mudança passa por CI (GitHub Actions): lint (ruff), tipagem estática
        (mypy strict) e testes com cobertura.

        ## Licença

        Distribuído sob a licença MIT. Veja [`LICENSE`](LICENSE).

        ---

        Autor: **Kleber Ferreira** · 2026
