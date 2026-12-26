# Surface Offset — Project Brain

> Documento vivo de contexto, arquitetura e decisões para desenvolvimento assistido pelo Codex. Projeto pessoal e independente. Nome definido: Surface Offset. Estado: V0.3.1 instalada com Surface Inspector, aguardando validação manual.

## 1. Visão

Criar uma Workbench independente para FreeCAD voltada à modelagem de superfícies orgânicas e à construção de carcaças. Complementar Part e Surface com ferramentas de costura, reconstrução, offset e diagnóstico. Não substituir o kernel OpenCASCADE nem prometer um Thickness universal.

O fluxo real que motivou o projeto é: curvas-guia B-spline → Fill Boundary Curves (Coons) → faces → shell fechada → sólido externo → curvas internas deslocadas → reconstrução de faces internas → shell → sólido interno → Cut.

As curvas-guia originais são a geometria mestre. Superfícies vizinhas podem compartilhar a mesma guia sem depender sequencialmente das edges geradas. Coincidência de contornos não implica continuidade G1/G2.

## 2. Evidências e ponto de partida

- Existe uma macro Python denominada Offset Normais V4.2, fornecida pelo autor. Preservar uma cópia original em `legacy/` quando disponibilizada na pasta; não reescrever antes de compreender seu comportamento.
- A macro usa faces adjacentes do sólido, normais amostradas, deslocamento por bissetriz, regularização de vértices compartilhados, interpolação B-spline, pontos interiores de referência, MakeFilling, costura e validação de contenção.
- Permite selecionar faces planas cujo plano deve ser preservado, útil para aberturas de carcaças.
- O autor obteve resultados em modelos de mouse vertical, inclusive um Cut com um sólido, uma shell e dez faces, sem erros reportados na verificação executada. Também relatou falha em outro projeto. A causa ainda não foi isolada.
- O resultado observado não prova espessura uniforme, continuidade ou robustez geral. Os arquivos FCStd dos casos precisam ser fornecidos pelo autor; não inventar fixtures reais nem resultados.
- A macro menciona FreeCAD 1.1.4; o ambiente mostrado pelo autor exibe FreeCAD 26.3.0. Confirmar versão efetiva, APIs e bindings Qt disponíveis antes de implementar compatibilidade.

## 3. Escopo funcional

| Ferramenta | Objetivo | Prioridade |
|---|---|---|
| Stitch Surfaces | Costurar faces/shells por bordas coincidentes dentro de tolerância; diagnosticar bordas livres e múltiplas shells | MVP |
| Make Solid | Converter shell fechada e válida em sólido; validar orientação e volume | Após MVP |
| Offset Boundary Curves | Migrar o motor V4.2, com seleção de sólido, edges ou planos preservados e recuo nominal | Após MVP |
| Rebuild Surfaces | Reconstruir faces por contornos e, opcionalmente, pontos internos | Posterior |
| Geometry Diagnostics | Inspecionar topologia, bordas livres, validade, componentes e falhas | Incremental |
| Thickness Analysis | Estimar espessuras por amostragem e apresentar regiões críticas | Posterior |
| Surface Continuity | Avaliar G0, G1 e G2 ao longo de bordas compartilhadas | Posterior |

### Stitch Surfaces — primeiro incremento

- Aceitar faces selecionadas na viewport e objetos contendo faces na árvore; deduplicar seleções e preservar posicionamento global.
- Task Panel simples: seleção, tolerância em mm (somente se suportada pela API confirmada), opção de converter em sólido (pode ficar para incremento seguinte), Apply/Cancel e resumo.
- Usar `Part.makeCompound(faces)` e `sewShape()` como ponto de partida; verificar assinatura e comportamento no runtime. Não confundir `Part.makeShell`, Compound ou Fuse com costura tolerante.
- Reportar quantidade de faces de entrada/saída, shells, bordas livres, validade e fechamento. Distinguir resultado parcial de sucesso completo; considerar seams e edges degeneradas ao diagnosticar.
- Não aumentar tolerância silenciosamente. Se o binding não permitir configurá-la, expor a limitação e usar somente a configuração padrão confirmada.
- Preservar originais; criar objeto de resultado em transação undo/redo; não ocultar ou modificar entradas antes de sucesso. Não transformar shell aberta em sólido.
- Preview é desejável, não requisito da primeira entrega. Cancelar não deve deixar objetos temporários.

## 4. Arquitetura proposta

```text
freecad-surface-offset/
  Init.py
  InitGui.py
  package.xml
  surface_offset/
    __init__.py
    core/
      topology.py
      sewing.py
      validation.py
      normals.py          # futuro
      vertices.py         # futuro
      offset.py           # futuro
      reconstruction.py   # futuro
    commands/
      stitch.py
    gui/
      stitch_panel.py
    resources/
      icons/
  legacy/
  tests/
    fixtures/
  docs/
  README.md
  AGENTS.md
  BRAIN.md
```

Criar apenas módulos necessários ao incremento atual. Core independente de FreeCADGui/Qt; comandos traduzem seleção e chamam serviços; GUI cuida de interação; diagnósticos retornam dados estruturados. Evitar dependências externas desnecessárias. NumPy já é usado pela macro, mas verificar disponibilidade antes da migração. Não exigir instalação via pip para o MVP. Usar caminhos de recursos relativos ao pacote. Não duplicar estado geométrico na GUI.

Objetos paramétricos FeaturePython são uma evolução desejada, não obrigação inicial; referências de subelementos precisam de estratégia contra mudanças topológicas. Para MVP, resultados estáticos explícitos são aceitáveis.

## 5. Identidade visual

Estilo proposto: SVG inspirado em Lucide, sem copiar ícones de operações CAD que não existam na biblioteca. Pixel art permanece alternativa a explorar, não decisão final.

- Grid lógico 24 × 24, traços consistentes de aproximadamente 1.5–2 unidades, silhuetas simples, legibilidade em 16/24/32 px.
- Fundo transparente; paleta neutra com um acento para a operação; verificar contraste em temas claro e escuro. Não assumir que `currentColor` é resolvido pelo carregador de SVG do Qt.
- Stitch: duas faces com uma costura central destacada; Offset: duas curvas paralelas e seta; Solid: cubo fechado; Rebuild: patch com isocurvas; Diagnostics: contorno e lupa; Thickness: duas paredes e seta de dimensão; Continuity: curvas conectadas.
- Não depender exclusivamente de cor para distinguir comandos. Nomes e tooltips claros em inglês inicialmente, arquitetura preparada para tradução.
- Se reutilizar SVGs Lucide, preservar licença e atribuição aplicáveis. Não criar branding definitivo sem aprovação do autor. No MVP, basta ícone provisório do Stitch e da Workbench.

## 6. Evolução do motor geométrico

Migrar V4.2 sem alterar comportamento primeiro. Separar cálculo de normais, tratamento de vértices, reconstrução de curvas, preenchimento, costura e contenção. Investigar normais quase opostas, seams periódicas, singularidades, faces recortadas/com furos, cantos agudos, orientações e autointerseções. A heurística de identificação de planos e a regularização de vértices merecem testes próprios.

Estratégias futuras: offset nativo do kernel quando aplicável, offset por normais, tratamento planar e reconstrução híbrida. Não fazer fallback silencioso: registrar estratégia e motivo. A macro atual gera aproximações, e o preenchimento apenas pelo contorno pode perder curvatura. Contenção não equivale a espessura uniforme.

Thickness Analysis deve declarar método (distância mínima ou interseção ao longo de normais), resolução e regiões sem solução; amostragem não certifica mínimo global. Continuidade deve distinguir posição, plano tangente e curvatura, com tolerâncias e orientação consistentes. Não prometer G2 apenas por compartilhar uma curva.

## 7. Testes e critérios

Testes sintéticos pequenos: duas faces adjacentes; faces com gap abaixo/acima da tolerância suportada; faces desconectadas; caixa aberta e fechada; seleção duplicada; faces curvas. Testes futuros: cilindro, esfera, Coons, cantos agudos, faces periódicas, mouse bem-sucedido e modelo que falhou.

Critérios MVP: Workbench carrega; comando visível; seleção válida processada; costura de faces adjacentes produz shell esperada; entradas preservadas; casos desconectados ou inválidos reportados sem falso sucesso; cancelamento limpo; undo funcional. Executar testes direcionados ao incremento, não uma matriz completa a cada edição. Registrar versão e comandos realmente executados. Sem FreeCAD disponível, limitar-se a verificações estáticas e informar testes pendentes.

## 8. Roadmap

1. V0.1: scaffold instalável localmente + Stitch Surfaces + diagnóstico básico.
2. V0.2: Make Solid e Offset priorizado pelo autor, incluindo migração modular da V4.2 e alternativas nativas.
3. V0.3: redefinir após retorno do autor sobre offsets e regressões.
4. V0.4: reconstrução e estratégias de offset, com diagnóstico de falhas.
5. V0.5: análise de espessura e continuidade, preview conforme necessidade.
6. V1.0: documentação, compatibilidade validada, empacotamento e avaliação de publicação no Addon Manager.

## 9. Regras de trabalho para Codex

- Ler este Brain, AGENTS.md (se existir), estrutura e arquivos relevantes antes de editar.
- Não alterar arquivos do usuário fora do escopo nem apagar a macro original.
- Trabalhar em incrementos pequenos; não implementar roadmap inteiro, não instalar dependências, publicar ou fazer push sem autorização.
- Verificar APIs no ambiente instalado; não inventar assinaturas. Evitar varreduras e testes repetitivos. Se um teste falhar, investigar a causa antes de repetir.
- Não afirmar que FreeCAD executou algo sem evidência. Registrar bloqueios e decisões pendentes.
- Atualizar README e Brain apenas com decisões reais e progresso confirmado; manter histórico sucinto.

## 10. Primeira tarefa autorizável

Criar somente V0.1: scaffold mínimo da Workbench, registro de um comando Stitch Surfaces, serviço de costura e validação, Task Panel básico, SVG provisório inspirado em Lucide, instruções de instalação local e testes pequenos. Se houver macro original na pasta, arquivá-la intacta ou referenciá-la sem refatorar. Não implementar Offset, Thickness Analysis, continuidade, nem publicar. Ao terminar, listar arquivos alterados, testes efetivamente executados, limitações e como o autor pode testar no FreeCAD. Parar e aguardar feedback.

## 11. Decisões pendentes

Estilo definitivo de ícones, versões suportadas além do ambiente de referência, licença do projeto e arquivos reais de regressão. As escolhas deste Brain são propostas iniciais, não decisões irrevogáveis.

## 12. Registro da V0.1 — Stitch Surfaces

- Lida a V4.2. Em `superficies()` a macro reconstrói faces, costura o conjunto completo e só aceita como casca uma saída única, fechada e válida com todas as faces. A V0.1 parte diretamente da seleção e aceita também casca aberta válida. Normais, ajustes de vértices, preenchimento, solidificação e contenção permanecem na macro. Original intacto na raiz e cópia idêntica em legacy/ confirmada por Get-FileHash.
- Ambiente local consultado com o python.exe de FreeCAD 26.3.0, Python 3.13.18, OCCT 8.0.2, Qt 6.11.3 via PySide. Confirmados em runtime `Part.getShape`, `makeCompound`, `sewShape(tolerance, /)` em memória com retorno None e padrão 1e-6 mm, `Degenerated`, `isSeam(face)` e `ancestorsOfType`. Convenções de registro, seleção e Task Panel consultadas nos módulos instalados.
- Comando SurfaceOffset_Stitch e toolbar própria. Seleção sem resolução antecipada, caminho a partir da raiz com transformações, cache por objeto/caminho e deduplicação topológica por isSame. A costura opera sobre cópia do compound, sem aumentar a tolerância. Bordas degeneradas e emendas periódicas são excluídas da contagem livre.
- Apply grava apenas uma casca válida que reúna todas as faces com contagem preservada. Part::Feature estático em transação, originais visíveis. Resumo de sucesso na barra de status e console. Resultados parciais ou inválidos ficam no painel sem gravar. Cancel não cria objetos. Sem preview ou sólido.
- Verificação executada com `bin/python.exe -B -` via PowerShell, usando compile nos .py, ElementTree.parse em package.xml e SVGs, import do comando e de tests.smoke. Passaram seleção repetida sob App::Part transladado, duas faces adjacentes (seis bordas livres), desconexão rejeitada e cilindro fechado sem bordas livres. Sem dependências instaladas.
- Correção V0.1 após relato de bancada ausente. Reproduzido NameError em icon_path no escopo da classe em InitGui.py. Atribuição do ícone movida para o escopo do script e import de Gui explicitado em Initialize. Atualizados projeto, instalação local e ZIP do projeto. FreeCAD 26.3.0 executado com -u, cópia temporária de user.cfg, --log-file e macro de diagnóstico. Confirmados registro em Gui.listWorkbenches(), nome no seletor Qt, ativação via Gui.activateWorkbench(), toolbar e comando em Gui.listCommands().
- Pendentes ícones e contraste, seleção real e atualização do painel, Apply/Cancel e undo/redo. Links complexos e arquivos FCStd reais não foram validados. Aguardar retorno antes da V0.2.

### Validação manual — MxVertical004

- Captura do autor mostra Stitched Shell inválida em Part → Check Geometry. Reprodução em memória com Python do FreeCAD, lendo as formas BRep salvas no FCStd via zipfile e importBrepFromString. O objeto Stitched Shell da captura não estava salvo. Com Surface a Surface005 e tolerância padrão, stitch retornou área 24380,009 mm², 6 faces, 15 arestas, 6 livres e uma casca aberta. A Shell preexistente tem a mesma área, 15 arestas e também está aberta.
- Na reprodução, três bordas de Surface005 têm extremos coincidentes dentro da precisão observada, mas comprimentos diferentes das bordas de Surface, Surface001 e Surface003. Revisar guias e recortes comuns. Não inferir a tolerância necessária a partir da diferença de comprimentos.
- Limitação confirmada da V0.1: isValid() retornou True, mas check(True) lançou ValueError com BOPAlgo SelfIntersect e BOPAlgo_InvalidCurveOnSurface. Não considerar a validade básica uma garantia para booleanas. A verificação BOP pode ser demorada. Pendente decidir como incorporá-la à interface.

## 13. V0.2 — prioridade para offset em diferentes geometrias

- Validação posterior da V0.1 pelo autor em outra shell do mouse com seis faces, doze arestas, zero erros no Check Geometry e volume negativo. Autor pediu avanço priorizando offsets e indicou ControleXboxOne.FCStd como outro caso. O objeto e a direção da falha anterior não foram especificados. Usamos Loft por ser a origem do Offset salvo de +1,5 mm.
- Toolbar com Offset, Stitch Surfaces e Make Solid. Métodos explícitos sem troca automática. Native usa makeOffsetShape com precisão de 0,0001 mm, Arc ou Intersection e fill=False. Aceita face, faces conectadas, shell ou sólido. Normaliza orientação de cascas fechadas e sólidos antes do offset. Não há garantia universal de espessura ou ausência de autointerseções.
- Normals V4.2 migrou para core/normals.py, filling.py, solid.py e offset.py. NumPy 2.5.3 local, importado só neste método. Aceita sólido ou shell fechada convertida em memória, planos fixos ou arestas. Arestas selecionadas geram apenas curvas. Reconstrução interna opcional. Originais permanecem visíveis. Não há atalho implícito para a ferramenta de um Cut. Macro e cópia legacy intactas, SHA-256 conferido.
- ControleXboxOne, Loft salvo com 3 faces. V4.2 omitiu Edge2 por ser emenda periódica de uma única face. Offset nativo +1,5 mm passou na validade básica, −1,5 mm no sólido falhou nos dois tipos de junção, com contornos autointersectantes nas tampas. A lateral Face1 isolada aceitou −1,5 mm. Native · Rebuild end caps requer uma face lateral com dois aros fechados de aresta única, usa makeFilledFace em cada aro, costura e solidifica. BOPCheck ligado inicialmente nessa estratégia. Contenção verificada para recuo em face de sólido. Tampas são aproximações, sem garantia de recuo uniforme.
- Verificações em FreeCAD 26.3.0 com bin/python.exe -B via entrada padrão e BReps lidos em memória dos arquivos salvos. No controle, sólido com volume de 277953,196 mm³ passou em check(True) e na contenção da macro. Verificados offset nativo em plano, cilindro e caixa e reconstrução V4.2 em caixa. Não validada a reconstrução completa V4.2 no mouse nesta etapa.
- Conferidos compile, XML, SVG e integridade do ZIP SurfaceOffset-0.2.0.zip. Instalada em Mod/SurfaceOffset. FreeCAD gráfico com -u temporário e macro de diagnóstico verificou comandos e Apply em documento descartável. Na primeira execução houve aviso de câmera 3D no encerramento. Com inicialização da interface aguardada, sem erro registrado. Controle gerou CappedOffset, Shell001 de MxVertical004 passou de volume −220112,610 para +220112,610 mm³ com Make Solid. Normals com Face3 e Face6 a 2 mm produziu 12 curvas. Nenhum FCStd alterado.
- BOPCheck opcional nos novos comandos para saídas com faces. Stitch segue como na V0.1. Aguardar validação do autor antes de avançar.

## 14. V0.2.1 — Mouse003, plano preservado

- Reproduzido em memória no SurfaceSolid salvo, diferente do Solid antigo. A base Face6 possui duas arestas degeneradas. Normals ignora essas arestas na amostragem e na reconstrução, mantendo índices da seleção original. Macro intacta.
- Python do FreeCAD 26.3 via bin/python.exe -B, BRep lido do ZIP. As 10 curvas são geradas. Com 1,5 mm, a abertura da Face6 tem autointerseção confirmada por check(). Nova validação interrompe antes do preenchimento. Com 0,15 mm, as laterais reconstruídas excederam o exterior. Bloqueio adicional por volume. Não há sólido interno aprovado para o Mouse003. O autor busca paredes de impressão e o offset deve considerar a escala final.
- Teste dirigido com caixa 50 × 90 × 40 mm, Face5 preservada e recuo de 1,5 mm gerou sólido válido. Verificados Python, XML, SVG e ZIP. V0.2.1 aplicada em Mod com conferência de hashes. Sem mudanças no FCStd.

## 15. V0.2.2 — interface e usabilidade

- Cinco comandos independentes na toolbar em ordem de trabalho. Stitch Surfaces e Make Solid precedem Native Offset, Offset Normals e Offset End Caps. O antigo identificador SurfaceOffset_Offset abre Native Offset. Os painéis compartilham código e exibem somente controles pertinentes. Removida a versão da macro dos textos de interface e dos novos rótulos de curvas.
- Ícones SVG próprios em grade 24 × 24 e dicas em inglês sobre seleção e resultado. Prévia via QSvgRenderer do Qt em fundos claro e escuro a 16, 24 e 48 px. Animação de ajuda adiada pelo autor.
- Verificados compile, XML, SVG e integridade do ZIP com o Python do FreeCAD. Instalação em Mod conferida por hashes. FreeCAD 26.3 com -u temporário, --log-file e macro de verificação registrou cinco ações com ícone e ToolTip. Gui.runCommand e Gui.Control.closeDialog abriram e fecharam os cinco painéis sem objetos residuais. Não foi executado Apply nesta verificação de interface.
- Nenhuma alteração no núcleo ou na macro. O caso Mouse003 segue pendente. Aguardar validação do autor.

### Mouse003 — diagnóstico após V0.2.2

- Autor escolheu teste em memória de SurfaceSolid ampliado 10×, Face6 preservada, recuo de 1,5 mm. Python do FreeCAD 26.3 com -B -u, BRep salvo lido por zipfile. O caminho Normals gerou 10 curvas e uma casca que passou em isValid(), porém as laterais extrapolaram a peça, a contenção falhou e o Cut foi inválido.
- Experimento em memória, sem integração. Quatro faces laterais reconstruídas por interpolação de Coons das curvas deslocadas com nós compatibilizados. A contenção passou no critério da macro. Cut com um sólido, uma shell e 11 faces passou em isValid(), mas check(True) apontou BOPAlgo_InvalidCurveOnSurface em arestas e faces. Resultado reprovado.
- Distâncias mínimas de 25 pontos exteriores ao sólido interno via distToShape entre 1,157 e 1,665 mm, sem garantia global. Investigar curvas sobre as faces antes de integrar. Nenhum FCStd gravado.

## 16. V0.2.3 — Extend to Open

- Sexto comando da toolbar. Captura independente de duas faces planas paralelas, ou pré-seleção na ordem interna e externa. Guarda referências e resolve as formas em coordenadas globais ao aplicar. O painel mostra vão e extensão total. Sobra inicial de 1 mm, editável.
- FreeCAD 26.3.0, OCCT 8.0.2. findPlane e normalAt definem o prolongamento perpendicular. Rejeita alvo atrás da face ou sem sobreposição de área. Extrusão e união em cópias, removeSplitter, verificação do sólido e BOPCheck opcional. Grava Extended Cutter em uma transação. O Cut permanece na bancada Part. A seção é constante e pode deixar uma aba em regiões arredondadas.
- Executado bin/python.exe -B tests/extend_smoke.py em caixa inclinada. Vão 2 mm, sobra 1 mm, Cut válido com uma shell e BOPCheck aprovado. Ordem invertida e faces não paralelas rejeitadas. Conferidos sintaxe, XML, SVG e ZIP. Instalação em Mod verificada por hashes. FreeCAD gráfico com -u temporário e macro de diagnóstico em cilindros confirmou seis botões, captura independente, Apply, cortador até Z = −1 mm, Cut válido com uma shell e Undo. Pendente teste do autor no novo mouse. Nenhuma alteração na macro ou nos FCStd.

## 17. V0.2.4 — ajuda animada no Extend to Open

- Piloto na homolog apenas no QToolButton de SurfaceOffset_ExtendToOpen. O filtro local usa QTimer de 800 ms, QMovie carregado sob demanda e janela Qt.ToolTip. Sair, clicar ou desativar a bancada interrompe a reprodução. Sem GIF disponível, permanece a dica textual do FreeCAD.
- GIF local de 360 × 230, ciclo de 8 s em quatro etapas. O exemplo abre para cima e identifica o Cut separado. Gerado com bin/python.exe -B tools/render_extend.py e Pillow já disponível. O gerador não faz parte da instalação e a reprodução usa somente Qt.
- Teste no FreeCAD 26.3.0, Qt 6.11.3, com -u temporário e macro enviando eventos Qt ao botão. Passagem curta cancelada, cartão visível e quadros avançando na permanência, reprodução parada na saída, comando abriu o painel via Gui.runCommand e filtro reinstalado ao reativar a bancada. Conferida captura do cartão no tema escuro. Validar manualmente com o mouse antes de estender aos demais comandos.

## 18. V0.2.5 — ajuda animada nos seis comandos

- Piloto aprovado pelo autor. Acrescentadas demonstrações locais ao Stitch Surfaces, Make Solid, Native Offset, Offset Normals e Offset End Caps. Preservado o GIF do Extend to Open. Cada botão carrega seu próprio cartão após 800 ms e o libera ao sair.
- Gerados com bin/python.exe -B tools/render_commands.py e conferidos os quatro passos de cada novo GIF. Todos os seis têm 360 × 230, duração de 8 s e repetição contínua. Pillow só é usado na geração. Atualizados README e ZIP.
- Instalada em Mod. Teste no FreeCAD 26.3.0 com preferências temporárias e eventos Qt simulados confirmou seis associações, avanço dos quadros, cancelamento rápido, um cartão por vez e remoção/reativação dos seis filtros ao trocar de bancada. Zero objetos no documento de teste. Verificados compile, XML, integridade do ZIP e git diff --check. Sem alterações geométricas.

### Diagnóstico AirDots — sem alteração da bancada

- FreeCAD 26.3.0, OCCT 8.0.2, bin/python.exe -B -u - via PowerShell. BReps lidos do AirDots.FCStd salvo. Shell e Solid eram Compounds, 9 faces e 6 arestas livres no fundo da haste. Stitch em Shell com 1e-6 e 0,001 mm deixou a Face9 isolada.
- Em cópia, Face9 substituída por Part.Face de um wire ordenado das Edge19, Edge21 e Edge22 da Shell. Stitch padrão e solidificar fecharam a casca. check(True) acusou InvalidCurveOnSurface na Face3. Somente na cópia de teste, a tolerância da Edge10 do sólido passou de 5,000001e-6 para 1e-5 mm com fixTolerance(1e-5, Part.Edge). Não generalizar nem automatizar o ajuste.
- AirDots-Fechado.FCStd separado, Part::Feature estático. Após reabrir, 1 sólido, 9 faces, 0 bordas livres, volume 2343,7356 mm³ e check(True) aprovado. Sem Cut ou offset testado. Original preservado. Pendente avaliação manual.

## 19. V0.3.0 — Smart Stitch

- Evolução do primeiro botão, preservando SurfaceOffset_Stitch e o contrato de stitch usado pelos offsets. sew_copy permite analisar também resultados desconectados. Preview desenha linhas Coin temporárias sem seleção nem objetos no documento. Mudanças de seleção e opções invalidam a prévia.
- Pares próximos por 17 amostras, até 64 bordas livres e desvio amostrado até 0,01 mm. Sugestão opcional de tampa para uma abertura plana simples ou substituição de uma única face plana solta com contorno compatível. Não estima tolerância a partir de comprimentos.
- BOP obrigatório. Para InvalidCurveOnSurface, busca limitada a 64 faces, primeira face problemática com até 12 arestas. Propõe somente um ajuste em cópia, limitado a 0,0001 mm, condicionado a BOP aprovado e aceite explícito. Create solid usa solidificar. Apply revalida seleção e saída antes da transação.
- Windows, FreeCAD 26.3.0, OCCT 8.0.2. bin/python.exe -B para assinaturas de Part e Pivy, import de StitchCommand, compile, XML e ZipFile.testzip. GIF regenerado com tools/render_commands.py stitch. SurfaceOffset-0.3.0.zip com 41 arquivos. Dez arquivos instalados em Mod conferidos por Get-FileHash. Macro e legacy com hashes iguais. Sete ícones opcionais no projeto Aurora Pixel Dark.
- O autor fará os testes. Não houve execução do novo fluxo geométrico nem da interface no AirDots. A correção isolada anterior não comprova a nova detecção. Conferir a prévia, a tampa sugerida, o ajuste local, Cancel e Undo antes de avançar.

## 20. V0.3.1 — Surface Inspector

- Capturas do autor na V0.3 mostram tampa proposta e prévia fechada com ajuste da Edge10. Em nova seleção com 11 faces, a tampa voltou a aparecer desconectada. Apply final sem confirmação. A troca de seleção invalida a prévia e as aprovações. Não confundir a validade das faces individuais com fechamento.
- SurfaceOffset_Inspector é o sétimo comando. Inspeção de incidência por hashCode e isSame na seleção, grupos conectados, emendas e arestas degeneradas excluídas. Simulação opcional com sew_copy. Destaque Coin compartilhado com Smart Stitch e lista para isolar itens. Sem gravação no documento.
- Busca entre bordas livres de faces diferentes, até 128 bordas e 256 comparações, 17 pontos por sentido via distToShape. Limite inicial de busca 0,01 mm independente de Sewing. Não garante distância máxima global nem detecta toda subdivisão ou sobreposição parcial.
- Windows FreeCAD 26.3.0 / OCCT 8.0.2. bin/python.exe -B para APIs e import, compile, XML, ZipFile.testzip e tools/render_commands.py inspector. Antes da instalação o import padrão encontrou a cópia antiga em Mod. Confirmados depois import da cópia instalada, sete entradas de ajuda e hashes dos dez arquivos instalados. ZIP SurfaceOffset-0.3.1.zip com 46 arquivos. Ícone adicional e acesso via paleta e Smart Pie no Aurora Pixel. Testes funcionais e visuais a cargo do autor.
