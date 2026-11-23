# LivreMente

Projeto universitário da disciplina Tópicos Avançados em Computação do sexto semestre de TADS do IFSul.

O LivreMente será um protótipo de acessibilidade computacional que utiliza movimentos da cabeça para navegar por uma interface gráfica. Nesta etapa, a interface permite testar a navegação pelo teclado, sem uso da câmera.

## Requisitos

- Python 3.11
- Windows

## Preparação do ambiente

No terminal do Visual Studio Code, na pasta do projeto, crie e ative o ambiente virtual:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Instale as dependencias:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Execução

Com o ambiente virtual ativado, execute:

```powershell
python main.py
```

A janela mostra botões grandes para testar a interface. Use as setas para mover o foco entre eles; mantenha o foco por 1,5 segundo para ativar a opção. Enter ou espaço também ativam o botão focado imediatamente. Pressione Esc para fechar a janela.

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

O reconhecimento facial e o controle por movimentos da cabeça ainda não foram implementados.
