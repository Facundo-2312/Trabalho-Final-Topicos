# LivreMente

Projeto universitário da disciplina Tópicos Avançados em Computação do sexto semestre de TADS do IFSul.

O LivreMente é um protótipo acadêmico de tecnologia assistiva. Ele usa uma câmera, OpenCV e MediaPipe Face Mesh para oferecer navegação experimental pelo olhar ou por movimentos da cabeça. A seleção é confirmada por permanência. As ações são demonstrativas por padrão; a luz pode ser configurada com um webhook opcional.

## Requisitos

- Python 3.11 (recomendado)
- Windows
- Webcam integrada ou USB para navegação pelo olhar ou por movimentos da cabeça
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

A aplicação inicia no modo **olhar** e abre a câmera automaticamente. Mantenha a cabeça parada e siga com os olhos cada um dos nove círculos de calibração, até a tela principal reaparecer. Depois, olhe diretamente para um botão e mantenha o olhar nele durante o tempo de confirmação (1,8 segundo por padrão). O contorno verde indica o alvo e a barra indica o progresso. Após uma ativação, olhe para fora do botão antes de ativá-lo novamente.

Para mudar ao modo anterior, selecione **Modo: olhar**. No modo cabeça, calibre a posição neutra, mova a cabeça e retorne ao centro para avançar ou retroceder. O botão de modo também permite voltar ao controle pelo olhar. A calibração do olhar é refeita ao voltar ao modo ou alterar a posição ou o tamanho da janela.

As setas navegam por todos os controles; quando o foco estiver em um ajuste, elas alteram seu valor. `Enter` ou `Espaço` ativam o controle focado. `S` abre as configurações, `M` alterna entre olhar e cabeça, `C` inicia a calibração, `K` pausa o olhar para usar o teclado e `Esc` sai da calibração ou fecha a janela atual. Se a câmera ou o MediaPipe não estiver disponível, a janela permanece utilizável pelo teclado.

Para melhores resultados, posicione-se de frente para a câmera, mantenha a cabeça e a janela estáveis, use iluminação uniforme e mantenha os olhos visíveis. O rastreamento por webcam é experimental: reflexos, óculos, oclusão, iluminação, distância e movimento da cabeça podem reduzir a precisão. É necessário testar a calibração e as seleções com cada pessoa e equipamento; não use o protótipo como único meio de pedir ajuda.

As opções **Preciso de ajuda**, **Quero água** e **Acender luz** exibem respostas na tela. Por padrão, as ações são simuladas; a luz pode ser conectada a um webhook conforme descrito abaixo.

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

Os testes incluem cálculo das íris, calibração por pontos, seleção por permanência, movimentos da cabeça e ações textuais. Há um teste gráfico com câmera e olhar simulados, desativado por padrão porque abre uma janela. Para executá-lo quando houver ambiente gráfico:

```powershell
$env:LIVREMENTE_TESTAR_INTERFACE="1"
py -3.11 -m unittest discover -s tests -p test_interface_olhar.py -v
Remove-Item Env:\LIVREMENTE_TESTAR_INTERFACE
```

Uma simulação não comprova precisão em pessoas reais. Em demonstrações reais, registre a iluminação, a câmera, a distância aproximada, o tempo de seleção e eventuais seleções acidentais.

## Documentação técnica simplificada

- `main.py`: inicia a aplicação.
- `livremente/camera.py`: abre a webcam e fornece os fotogramas.
- `livremente/deteccao_facial.py`: executa o MediaPipe Face Mesh e normaliza a posição do nariz em relação ao rosto.
- `livremente/olhar.py`: calibra o mapeamento entre as íris e a janela e controla a permanência.
- `livremente/navegacao.py`: converte os deslocamentos normalizados em comandos de navegação.
- `livremente/interface.py`: integra câmera, calibração, seleção por permanência e interface gráfica.
- `livremente/acoes.py`: retorna as respostas demonstrativas das opções.
- `livremente/config.py`: concentra janela, limiares e tempo de ativação.

O modo olhar coleta amostras das duas íris para nove pontos e ajusta um mapeamento linear para a janela. A perda dos olhos ou do rosto interrompe a permanência. No modo cabeça, os movimentos são detectados por deslocamento relativo e uma direção só muda a seleção depois que o usuário retorna à zona neutra.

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
|   |-- navegacao.py
|   `-- olhar.py
|-- .gitignore
|-- main.py
|-- README.md
`-- requirements.txt
```

Este protótipo tem finalidade acadêmica e não substitui tecnologias assistivas profissionais.

## Recursos avançados

- Calibração do olhar em nove pontos e calibração da cabeça por média de 24 amostras.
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

