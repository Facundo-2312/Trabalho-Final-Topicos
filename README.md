# LivreMente

Projeto universitário da disciplina Tópicos Avançados em Computação do sexto semestre de TADS do IFSul.

O LivreMente é um protótipo acadêmico de tecnologia assistiva. Ele usa uma câmera, OpenCV e MediaPipe Face Mesh para oferecer navegação experimental pelo olhar ou por movimentos da cabeça. No modo olhar, a seleção exige permanência e uma piscada; no modo cabeça, a confirmação é por permanência. As ações são demonstrativas por padrão; a luz pode ser configurada com um webhook opcional.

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

A aplicação inicia no modo **olhar** e abre a câmera automaticamente. Mantenha a cabeça parada e siga com os olhos cada um dos nove círculos de calibração; cada ponto exige pelo menos oito amostras válidas e tem prazo máximo de **3 segundos**. Se o prazo de um ponto se esgotar ou o mapeamento final falhar, a calibração volta à tela principal sem reiniciar automaticamente: use as setas e `Enter`, ou selecione **Calibrar** ou pressione `C` para tentar novamente. Para interromper uma calibração em andamento, selecione **Usar teclado** ou pressione `K` ou `Esc`. Após a calibração, com a janela ativa, o cursor acompanha o olhar dentro do LivreMente. Olhe para um botão durante **3 segundos**; quando aparecer **pisque para confirmar**, feche e reabra os dois olhos para ativá-lo. A barra mostra o progresso. Piscadas antes do aviso não confirmam; após uma ativação, olhe para fora do botão antes de ativá-lo novamente.

O cursor não controla outras aplicações. A perda de rastreamento, a mudança de alvo ou a saída da janela ativa cancelam a confirmação pendente. A calibração do olhar é refeita ao voltar ao modo ou alterar a posição ou o tamanho da janela. A configuração de tempo de confirmação afeta apenas o modo cabeça; o olhar usa sempre três segundos.

Para usar o modo **cabeça**, selecione **Modo: olhar** ou pressione `M`. Olhe para a câmera e mantenha a cabeça parada enquanto o sistema calibra a posição neutra. Depois da mensagem **Posição neutra calibrada**, mova a cabeça para avançar ou retroceder entre os controles e volte ao centro antes do próximo movimento. A seleção é confirmada por permanência (1,8 segundo por padrão); a barra mostra o progresso. A permanência só começa após um movimento de navegação e é cancelada se o rosto ou o sinal da câmera se perder.

No modo cabeça, o indicador **Movimento** mostra os deslocamentos X e Y e o limiar configurado. Ao menos um dos valores absolutos precisa alcançar o limiar para navegar; em **Configurações**, um limiar menor aumenta a sensibilidade. Girar ou deslocar a cabeça pode produzir um comando. Mantenha a câmera fixa, pois o movimento da própria câmera também pode ser interpretado como movimento da cabeça.

As setas navegam por todos os controles; quando o foco estiver em um ajuste, elas alteram seu valor. `Enter` ou `Espaço` ativam o controle focado. `S` abre as configurações, `M` alterna entre olhar e cabeça, `C` inicia a calibração, `K` pausa o olhar para usar o teclado e `Esc` sai da calibração ou fecha a janela atual. Se a câmera ou o MediaPipe não estiver disponível, a janela permanece utilizável pelo teclado.

Para melhores resultados, posicione-se de frente para a câmera, mantenha a cabeça e a janela estáveis, use iluminação uniforme e mantenha os olhos visíveis. O rastreamento por webcam é experimental: reflexos, óculos, oclusão, iluminação, distância e movimento da cabeça podem reduzir a precisão. É necessário testar a calibração e as seleções com cada pessoa e equipamento; não use o protótipo como único meio de pedir ajuda.

As opções **Preciso de ajuda**, **Quero água** e **Acender luz** exibem respostas no painel de ações, separadas dos avisos de acompanhamento da câmera. A resposta permanece visível até a próxima ação. Por padrão, as ações são simuladas; a luz pode ser conectada a um webhook conforme descrito abaixo.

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

Os testes incluem cálculo das íris, calibração por pontos, seleção por permanência, movimentos da cabeça e ações textuais. Os testes gráficos com câmera, cabeça e olhar simulados são desativados por padrão porque abrem janelas. Para executá-los quando houver ambiente gráfico:

```powershell
$env:LIVREMENTE_TESTAR_INTERFACE="1"
py -3.11 -m unittest discover -s tests -p test_interface_olhar.py -v
Remove-Item Env:\LIVREMENTE_TESTAR_INTERFACE
```

### Protocolo de teste prático

Uma simulação não comprova precisão em pessoas reais. Antes da apresentação:

1. Com consentimento, posicione a pessoa em frente à câmera, registre o equipamento, a iluminação, a distância aproximada e o tempo de confirmação configurado.
2. Selecione o modo cabeça e aguarde a calibração neutra. Sem usar as mãos, peça que a pessoa selecione cada uma das três opções cinco vezes, em ordem variada. Para avaliar o olhar, calibre-o e repita o procedimento com a confirmação por piscada.
3. Em cada tentativa, registre a opção solicitada, o tempo decorrido entre o pedido e a confirmação, se houve sucesso e quantas seleções não intencionais ocorreram. Anote também as falhas de detecção ou a necessidade de recalibrar.
4. Calcule a taxa de sucesso (tentativas corretas divididas pelo total), a média de tempo das tentativas bem-sucedidas e o total de seleções acidentais. Registre as condições e limitações; não invente resultados.

O arquivo local de ações registra horário, comando, origem e configurações, mas não mede a intenção, o tempo total da tarefa nem identifica seleções acidentais. Essas informações devem ser anotadas pelo avaliador. O protocolo deve ser adaptado às condições da pessoa, sem forçar movimentos desconfortáveis.

A apresentação está em [apresentacao.html](apresentacao.html): abra-a em um navegador e navegue pelos slides com os botões ou as setas do teclado. Atualize os resultados práticos após as medições, antes da defesa.

## Documentação técnica simplificada

- `main.py`: inicia a aplicação.
- `livremente/camera.py`: abre a webcam e fornece os fotogramas.
- `livremente/deteccao_facial.py`: executa o MediaPipe Face Mesh e normaliza a posição do nariz em relação ao rosto.
- `livremente/olhar.py`: calibra o mapeamento entre as íris e a janela e controla a permanência.
- `livremente/navegacao.py`: converte os deslocamentos normalizados em comandos de navegação.
- `livremente/interface.py`: integra câmera, calibração, seleção por permanência e interface gráfica.
- `livremente/acoes.py`: retorna as respostas demonstrativas das opções.
- `livremente/config.py`: concentra janela, limiares e tempo de ativação.

O modo olhar coleta amostras das duas íris para nove pontos e ajusta um mapeamento linear para a janela. A abertura dos dois olhos é estimada por pontos das pálpebras; uma piscada só confirma após três segundos sobre o alvo. A perda do rastreamento interrompe a permanência. No modo cabeça, são consideradas a posição relativa do nariz e a translação do rosto normalizada pelo tamanho calibrado; uma direção só muda a seleção depois que o usuário retorna à zona neutra.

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

