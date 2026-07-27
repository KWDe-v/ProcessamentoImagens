        # Arquitetura — Processamento de Imagens

        ## Visão geral

        Processamento de Imagens implementa o domínio **Computer Vision**. O código segue princípios de
        Clean Architecture e SOLID, mantendo o núcleo de domínio independente de
        frameworks e infraestrutura.

        ## Camadas

        | Camada            | Responsabilidade                                            |
        |-------------------|-------------------------------------------------------------|
        | Domínio           | Entidades e regras de negócio puras (sem I/O)               |
        | Aplicação/Serviços| Casos de uso, orquestração e transações                    |
        | Interface         | API / CLI / UI — adapta entrada e saída                    |
        | Infraestrutura    | Persistência, mensageria e integrações externas            |

        ## Decisões

        - **Configuração**: 12-factor, via variáveis de ambiente (`.env`), tipada.
        - **Observabilidade**: logging estruturado (structlog) com contexto por requisição.
        - **Erros**: exceções de domínio explícitas, sem vazar detalhes de infra.
        - **Tipagem**: `mypy --strict` em todo o código-fonte.
        - **Testes**: unidades puras sempre executáveis; integrações isoladas por dependência.

        ## Stack e justificativa

        - **FastAPI**
- **OpenCV**
- **NumPy**
- **Pillow**
- **Celery**
- **Redis**
- **structlog**

        ## Fluxo de dados

        A camada de interface recebe a requisição, valida com modelos tipados,
        delega ao serviço de aplicação, que coordena o domínio e a infraestrutura,
        retornando uma resposta serializada e observável.
