# Arquitetura — Processamento de Imagens

## Visão geral

Processamento de Imagens implementa o domínio **Computer Vision**. O código segue
princípios de Clean Architecture e SOLID, mantendo o núcleo de domínio
independente de frameworks e de infraestrutura. O sistema recebe uma imagem e uma
lista de operações, aplica-as em sequência (pipeline) e devolve a imagem
resultante junto de metadados.

## Camadas

| Camada                    | Pacote                | Responsabilidade                                              |
|---------------------------|-----------------------|---------------------------------------------------------------|
| Domínio                   | `imgproc.domain`      | Descrição pura de operações e pipeline; validação; erros      |
| Operações / Infra técnica | `imgproc.ops`         | Backends de imagem e codec (bytes ↔ array)                    |
| Aplicação / Serviços      | `imgproc.services`    | Executa o pipeline sobre uma imagem                           |
| Tarefas                   | `imgproc.tasks`       | Execução assíncrona via Celery                                |
| Armazenamento             | `imgproc.storage`     | Guarda/recupera bytes de imagem (em memória)                  |
| Interface                 | `imgproc.api`         | API HTTP (FastAPI): submissão e status de jobs                |

O núcleo (`domain`) não importa NumPy, Pillow, OpenCV, FastAPI nem Celery: apenas
descreve *o que* fazer. A execução vive nas camadas externas.

## Backends de imagem

As operações ficam atrás de uma interface (`imgproc.ops.backends.ImageBackend`),
com duas implementações intercambiáveis:

- **`numpy` (padrão, sempre disponível)** — usa exclusivamente **NumPy** e
  **Pillow**. É o backend padrão e o único exigido pela suíte de testes.
- **`opencv` (opcional)** — usa `opencv-python-headless` (`cv2`). Só é registrado
  quando `cv2` pode ser importado; é selecionado explicitamente por nome.

A seleção acontece em `get_backend(name)`: `None`/`"auto"`/`"numpy"` resolvem o
backend padrão; `"opencv"` exige o pacote opcional e, na ausência dele, levanta
`UnsupportedBackendError`. `available_backends()` lista o que há no ambiente.

> **Nota de compatibilidade (Python 3.14).** O OpenCV é tratado como dependência
> **opcional** (extra `opencv`) justamente porque nem sempre há *wheel* para a
> versão corrente do Python. Como todas as operações essenciais têm implementação
> pura em NumPy/Pillow, o pipeline e os testes funcionam sem OpenCV.

### Operações suportadas

| `kind`      | Descrição                                   | Implementação NumPy/Pillow                          |
|-------------|---------------------------------------------|-----------------------------------------------------|
| `grayscale` | Conversão para tons de cinza                | Média ponderada de luminância (BT.601)              |
| `resize`    | Redimensiona mantendo o aspecto             | `geometry.fit_within` + reamostragem Lanczos        |
| `blur`      | Suavização (box blur) por raio              | Média móvel separável via somas acumuladas          |
| `threshold` | Binarização por limiar                      | `numpy.where` sobre a luminância                    |
| `edge`      | Detecção de bordas                          | Magnitude do gradiente de **Sobel** (convolução 3×3)|
| `thumbnail` | Miniatura mantendo o aspecto                | `geometry.fit_within` + reamostragem Lanczos        |

O redimensionamento e a miniatura reutilizam `geometry.fit_within` para preservar
a proporção; o clamp de intensidades reutiliza `geometry.clamp_pixel`.

## Pipeline

`services.PipelineService` orquestra a execução:

1. Lê os metadados de origem (Pillow) e decodifica os bytes em um array NumPy.
2. Aplica cada operação na ordem informada, despachando para o backend escolhido.
3. Codifica o resultado no formato de saída e coleta os metadados finais.

O resultado (`PipelineResult`) carrega os bytes finais, o backend usado, o formato
de saída e os metadados de origem e de resultado.

## Jobs assíncronos

A submissão via API cria um **job** e dispara a tarefa Celery
`imgproc.process_image`, que lê a imagem do armazenamento, executa o pipeline e
persiste o resultado, atualizando o estado do job
(`pending → running → succeeded/failed`).

- **Store de jobs** (`imgproc.api.jobs`) e **armazenamento de bytes**
  (`imgproc.storage`) são singletons em memória, seguros para uso concorrente.
- Nos **testes**, o Celery roda em modo *eager* (`task_always_eager`): a tarefa
  executa no mesmo processo, de forma síncrona, compartilhando os singletons — o
  resultado já está disponível logo após a submissão.
- Em produção distribuída, store e armazenamento seriam substituídos por um
  backend compartilhado (por exemplo, Redis / object store) sem mudar a interface.

## Decisões

- **Configuração**: 12-factor, via variáveis de ambiente (`.env`), tipada.
- **Observabilidade**: logging estruturado (structlog) com eventos por etapa.
- **Erros**: exceções de domínio explícitas (`ImgprocError` e subclasses).
- **Tipagem**: `mypy --strict` em todo o `src`.
- **Testes**: imagens sintéticas geradas com Pillow/NumPy; nada exige OpenCV.

## Fluxo de dados

A camada de interface recebe a requisição (imagem + operações), valida com modelos
Pydantic tipados, cria o job e delega à tarefa Celery, que aciona o serviço de
pipeline sobre o backend selecionado, retornando uma resposta serializada e
observável.
