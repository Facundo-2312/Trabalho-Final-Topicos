# LivreMente

Projeto universitário da disciplina Tópicos Avançados em Computação do sexto semestre de TADS do IFSul.

O LivreMente é um protótipo acadêmico de tecnologia assistiva. Ele usa uma câmera, OpenCV e MediaPipe Face Mesh para detectar a posição do rosto e navegar por opções acessíveis com movimentos da cabeça. A seleção é confirmada por permanência; as ações são demonstrativas e não controlam dispositivos físicos.

## Requisitos

- Python 3.11 (recomendado)
- Windows
- Webcam integrada ou USB para navegação por movimentos da cabeça
- Câmera opcional: a interface continua disponível pelo teclado

## Preparação do ambiente

No terminal do Visual Studio Code, na pasta do projeto, crie e ative o ambiente virtual:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Instale as dependências:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Execução

Com o ambiente virtual ativado, execute:

```powershell
python main.py
```

A aplicação abre a câmera automaticamente. Centralize o rosto e use **Calibrar posição neutra** (ou `C`). Depois, incline/mova a cabeça para uma direção e retorne ao centro para avançar ou retroceder entre as opções. Mantenha o foco durante 1,8 segundo para confirmar. As setas navegam, `Enter` ou `Espaço` confirmam imediatamente e `Esc` fecha a aplicação. Se a câmera ou MediaPipe não estiver disponível, é possível demonstrar a interface pelo teclado.

As opções **Preciso de ajuda**, **Quero água** e **Acender luz** exibem respostas na tela. A opção de luz não está conectada a hardware; todas as ações são simuladas para a demonstração acadêmica.

## Testes

Execute os testes unitários de navegação com:

```powershell
py -3.11 -m unittest discover -s tests -v
```

### Registro dos testes

| Verificação | Resultado |
|---|---|
| Respostas dos três comandos demonstrativos | Aprovação |
| Resposta para comando desconhecido | Aprovação |
| Ignorar deslocamento dentro da zona neutra | Aprovação |
| Reconhecimento dos movimentos direita, esquerda, cima e baixo | Aprovação |
| Prioridade do eixo com maior deslocamento | Aprovação |
| Navegação circular para a direita e esquerda | Aprovação |
| Navegação segura quando não existem opções | Aprovação |

Os testes atuais cobrem a classificação dos movimentos e as ações textuais. Em demonstrações reais, registre também a iluminação, a câmera utilizada, a distância aproximada do usuário e eventuais seleções acidentais.

## Documentação técnica simplificada

- `main.py`: inicia a aplicação.
- `livremente/camera.py`: abre a webcam e fornece os fotogramas.
- `livremente/deteccao_facial.py`: executa o MediaPipe Face Mesh e normaliza a posição do nariz em relação ao rosto.
- `livremente/navegacao.py`: converte os deslocamentos normalizados em comandos de navegação.
- `livremente/interface.py`: integra câmera, calibração, seleção por permanência e interface gráfica.
- `livremente/acoes.py`: retorna as respostas demonstrativas das opções.
- `livremente/config.py`: concentra janela, limiares e tempo de ativação.

O usuário centraliza o rosto e calibra a posição neutra. Os movimentos são detectados por deslocamento relativo e uma direção só muda a seleção depois que o usuário retorna à zona neutra. Uma opção é executada após permanecer em foco pelo tempo configurado em `TEMPO_ATIVACAO_MS`.

## Estrutura do projeto

```text
.
|-- livremente/
|   |-- __init__.py
|   |-- acoes.py
|   |-- calibracao.py
|   |-- camera.py
|   |-- config.py
|   |-- deteccao_facial.py
|   |-- interface.py
|   `-- navegacao.py
|-- .gitignore
|-- main.py
|-- README.md
`-- requirements.txt
```

Este protótipo tem finalidade acadêmica e não substitui tecnologias assistivas profissionais.

## Recursos avançados

- Calibração por média de 24 amostras.
- Configurações persistentes em `%USERPROFILE%\.livremente\perfil.json`.
- Registro de ações em `%USERPROFILE%\.livremente\registro_testes.csv`.
- Indicadores de rosto detectado, estado do sistema e FPS.
- Integração opcional da luz por webhook HTTP local:

```powershell
$env:LIVEMENTE_LUZ_WEBHOOK="http://127.0.0.1:5000/luz"
python main.py
```

Nesse modo, o sistema envia `{"comando":"acender_luz"}` para o endereço configurado. Sem o webhook, continua no modo de demonstração.

## Gerar executável no Windows

Com as dependências instaladas:

```powershell
python -m pip install pyinstaller
pyinstaller livremente.spec --clean --noconfirm
```

O executável será gerado em `dist\LivreMente\LivreMente.exe`.

