# LivreMente

Projeto universitario da disciplina Topicos Avancados em Computacao do sexto semestre de TADS do IFSul.

O LivreMente sera um prototipo de acessibilidade computacional que utiliza movimentos da cabeca para navegar por uma interface grafica. Nesta etapa, o projeto contem somente a estrutura inicial e uma janela basica.

## Requisitos

- Python 3.11
- Windows

## Preparacao do ambiente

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

## Execucao

Com o ambiente virtual ativado, execute:

```powershell
python main.py
```

A janela inicial mostra o nome LivreMente e pode ser fechada normalmente.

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

O reconhecimento facial e o controle por movimentos da cabeca ainda nao foram implementados.
