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

## Estrutura do projeto

```text
.
|-- livremente/
|   |-- __init__.py
|   |-- acoes.py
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

