# Visão Computacional + Arduino (Gestos & Cofre Facial)

Projeto de integração entre **Visão Computacional (Python + OpenCV + MediaPipe)** e **Arduino** via comunicação serial, composto por dois módulos práticos:

1. **Controle de LED RGB por Gestos (`led` + `gestos.py`)**: identifica a quantidade de dedos levantados da **mão direita** na webcam e altera a cor do LED RGB em tempo real.
2. **Cofre com Reconhecimento Facial (`cofre` + `cofre.py`)**: cadastra o primeiro rosto detectado pela câmera e monitora os acessos seguintes, acionando o LED RGB e o buzzer conforme o resultado (sucesso, fraude ou processamento).

---

## Estrutura do Projeto

```text
arduino/
├── cofre/
│   └── cofre.ino                              # Sketch do Arduino para o cofre facial
├── led/
│   └── led.ino                                # Sketch do Arduino para controle de cores por gestos
├── models/
│   ├── face_detection_yunet_2023mar.onnx      # Modelo YuNet (detecção facial - OpenCV Zoo)
│   ├── face_recognition_sface_2021dec.onnx    # Modelo SFace (reconhecimento facial - OpenCV Zoo)
│   └── hand_landmarker.task                   # Modelo MediaPipe HandLandmarker
├── cofre.py                                   # Aplicação OpenCV do cofre com reconhecimento facial
├── gestos.py                                  # Aplicação OpenCV de reconhecimento de gestos
├── Makefile                                   # Atalhos para compilar, enviar e executar
└── requirements.txt                           # Dependências Python
```

---

## Hardware e Pinagem

Os dois sketches (`led/led.ino` e `cofre/cofre.ino`) utilizam a mesma montagem no Arduino (testado com `arduino:avr:uno` na porta `COM5`):

| Componente | Pino no Arduino | Observação |
| :--- | :---: | :--- |
| **LED RGB — Vermelho (R)** | `2` | Usar resistor limitador (ex.: 220 Ω) |
| **LED RGB — Verde (G)** | `3` | Usar resistor limitador (ex.: 220 Ω) |
| **LED RGB — Azul (B)** | `4` | Usar resistor limitador (ex.: 220 Ω) |
| **Buzzer** | `A0` | Usado no `cofre.ino` com `tone()` |

> **Nota sobre o LED RGB:** Os sketches assumem LED **cátodo comum** (`HIGH` acende, `LOW` apaga). Caso utilize um LED **ânodo comum**, inverta `HIGH` e `LOW` na função `setRGB()` dos arquivos `.ino`.

---

## Pré-requisitos

- **Python 3.x** (testado no Python `3.13.1`)
- **Arduino CLI** (`arduino-cli` com o core `arduino:avr` instalado)
- **GNU Make** (`make`)
- **Webcam** conectada ao computador
- **Arduino** conectado via USB (padrão configurado: `COM5`, `9600` baud)

### Instalação inicial

Crie o ambiente virtual `.venv` e instale as dependências Python (`opencv-python`, `mediapipe`, `pyserial`):

```powershell
make setup
```

Para verificar a porta do Arduino conectado:

```powershell
make boards
```

---

## Projeto 1: Controle de LED RGB por Gestos

O script `gestos.py` espelha a imagem da webcam, detecta os 21 pontos da mão usando o **MediaPipe HandLandmarker** (`models/hand_landmarker.task`) e conta os dedos levantados da **mão direita** (com estabilização de 4 quadros antes de enviar o comando serial para evitar oscilações).

### Mapeamento de Gestos (Mão Direita)

| Gesto (Mão Direita) | Comando Serial | Cor no LED RGB |
| :--- | :---: | :--- |
| **Mão fechada (0 dedos)** | `O` | Apagado |
| **1 dedo** | `R` | Vermelho |
| **2 dedos** | `G` | Verde |
| **3 dedos** | `B` | Azul |
| **4 dedos** | `Y` | Amarelo (`Vermelho + Verde`) |
| **5 dedos** | `C` | Ciano (`Verde + Azul`) |

### Como executar

```powershell
# Compilar e enviar led/led.ino + iniciar gestos.py
make all

# Ou executar separadamente:
make upload
make run

# Testar apenas a câmera (sem Arduino conectado):
make preview
```

---

## Projeto 2: Cofre com Reconhecimento Facial

O script `cofre.py` utiliza **YuNet** (`cv2.FaceDetectorYN`) para detectar rostos e **SFace** (`cv2.FaceRecognizerSF`) para extrair vetores de características faciais (128 dimensões) e compará-los por similaridade do cosseno (limiar padrão `0.363`).

### Funcionamento

1. **Cadastro inicial (`Y` — Amarelo):** ao abrir a câmera, o sistema entra no estado de processamento e salva o embedding do primeiro rosto identificado com estabilidade (5 quadros consecutivos).
2. **Monitoramento contínuo:**
   - **Rosto original reconhecido (`G` — Verde):** acende o LED verde e toca o bipe de sucesso (2 tons ascendentes).
   - **Outro rosto detectado (`R` — Vermelho):** acende o LED vermelho e toca o alarme de fraude (3 bipes curtos).
   - **Transição / Processamento (`Y` — Amarelo):** acende amarelo enquanto estabiliza a leitura (3 quadros).
   - **Sem rosto na câmera (`O` — Apagado):** após 10 quadros sem rosto, apaga o LED.

### Atalhos na janela da câmera

- **`r`**: apaga o rosto cadastrado em memória para cadastrar um novo rosto original.
- **`q`** ou **`ESC`**: encerra o programa e envia `'O'` para apagar o LED.

### Como executar

```powershell
# Compilar e enviar cofre/cofre.ino + iniciar cofre.py
make cofre-all

# Ou executar separadamente:
make cofre-upload
make cofre-run

# Testar apenas a câmera (sem Arduino conectado):
make cofre-preview
```

---

## Resumo dos Comandos do `Makefile`

| Comando | Descrição |
| :--- | :--- |
| `make` / `make help` | Lista todos os comandos disponíveis |
| `make setup` | Cria `.venv` e instala `requirements.txt` |
| `make boards` | Lista os Arduinos conectados (`arduino-cli board list`) |
| `make compile` | Compila `led/led.ino` |
| `make upload` | Compila e envia `led/led.ino` para `$(PORT)` |
| `make run` | Executa `gestos.py` conectado à `$(PORT)` |
| `make preview` | Executa `gestos.py --no-serial` |
| `make all` | Executa `upload` e `run` |
| `make cofre-compile` | Compila `cofre/cofre.ino` |
| `make cofre-upload` | Compila e envia `cofre/cofre.ino` para `$(PORT)` |
| `make cofre-run` | Executa `cofre.py` conectado à `$(PORT)` |
| `make cofre-preview` | Executa `cofre.py --no-serial` |
| `make cofre-all` | Executa `cofre-upload` e `cofre-run` |

### Variáveis configuráveis

Você pode sobrescrever porta, placa ou índice da câmera diretamente na linha de comando:

```powershell
make upload PORT=COM3 FQBN=arduino:avr:nano
make cofre-run PORT=COM3
.\.venv\Scripts\python.exe cofre.py --port COM5 --camera 1 --threshold 0.40
```
