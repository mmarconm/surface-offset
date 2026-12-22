# Surface Offset · V0.2.1

Workbench independente para FreeCAD 26.3.0 no Windows. Os comandos criam cópias estáticas em transações e deixam os originais visíveis. Oculte o exterior com Espaço para ver o interior.

## Instalação local

1. No console Python do FreeCAD, execute `print(App.getUserAppDataDir())` para localizar a pasta de dados da versão em uso. Feche o FreeCAD.
2. Extraia `SurfaceOffset-0.2.1.zip` dentro de `Mod` nessa pasta. Alternativamente, crie `Mod/SurfaceOffset` e copie para lá `Init.py`, `InitGui.py`, `package.xml` e a pasta `surface_offset` completa.
3. Confira se existe `Mod/SurfaceOffset/InitGui.py` sem uma pasta intermediária extra. Reinicie o FreeCAD, escolha **Surface Offset** e abra um documento. Não é necessário instalar pacotes Python.

## Offset

Abra **Offset** e escolha um método. O painel usa milímetros e o intervalo de 0,01 a 100 mm da V4.2. Nenhum erro aciona troca automática de método.

- **Native · OpenCASCADE** aceita uma face, faces conectadas, uma shell ou um sólido. Use Inward para recuar e Outward para expandir. Em superfícies abertas o sinal depende da normal. As seleções múltiplas são costuradas em memória com tolerância de 0,000001 mm. A precisão de aproximação do offset é 0,0001 mm. Escolha Arc ou Intersection nas junções.
- **Native · Rebuild end caps** desloca uma única face lateral com duas bordas fechadas de uma aresta cada. Reconstrói duas tampas aproximadas e gera um sólido. No ControleXboxOne, isole o Loft original, selecione a lateral curva (Face1), escolha Inward e 1,5 mm. Deixe Check geometry marcado. Ao recuar uma face de um sólido, a operação também verifica contenção com o critério V4.2 (volume excedente máximo de 0,001 mm³). Faces avulsas não têm exterior para comparar.
- **Normals · V4.2** aceita um sólido ou uma shell fechada. Selecione apenas as faces planas para preservar seus planos, ou apenas arestas para gerar curvas. Desmarque a reconstrução para trabalhar só com curvas. Exemplo no mouse MxVertical004 — Shell001, Face3 e Face6 com Ctrl, 2 mm. A reconstrução segue a macro, inclusive avisos e resultados parciais. Quando há pele, as curvas ficam ocultas. Confira o tipo efetivo antes de usar em Cut. NumPy é necessário apenas neste método e está presente no ambiente testado.

**Check geometry** executa BOPCheck nos resultados com faces antes da gravação e pode demorar em modelos complexos. Sem ele, a validade básica pode deixar passar autointerseções. Nenhum método certifica espessura uniforme. Raios pequenos, emendas periódicas e faces recortadas podem inviabilizar um método.

Na V0.2.1, Normals ignora arestas degeneradas na amostragem. Ao reconstruir, verifica o contorno dos planos preservados e bloqueia cascas com volume igual ou superior ao exterior. A distância é medida na escala do documento. Redimensionar a peça depois também altera a espessura.

## Make Solid

Selecione uma shell fechada na árvore e use **Make Solid → Apply**. O comando inverte a orientação se o volume for negativo e rejeita saídas inválidas ou sem volume positivo. Para um teste mais rigoroso, marque Check geometry.

## Stitch Surfaces · validação manual

- Selecione com Ctrl duas faces vizinhas de uma caixa na vista 3D. Abra **Stitch Surfaces** na barra **Surface Offset**. Confira a contagem e clique em **Apply**. Espere uma casca aberta com duas faces e seis bordas livres.
- Confira o resumo na barra de status e no console. Os originais continuam visíveis e podem coincidir com o resultado. Oculte-os manualmente para inspecionar a casca. Confira desfazer e refazer.
- Selecione a caixa inteira na árvore. Espere uma casca fechada de seis faces, sem bordas livres. O resultado não acompanha edições posteriores.
- Selecione duas faces opostas. O painel deve informar a desconexão sem criar objeto. Confira também que **Cancel** fecha o painel sem modificar o documento.

A tolerância inicial é 0,000001 mm. A operação usa o valor informado uma vez. Resultados inválidos, com contagem alterada ou sem uma única casca contendo todas as faces são descartados. A validade é a reportada por `isValid()`. Não há prévia nem conversão em sólido.

## Verificação curta do núcleo

Na raiz, com o Python do FreeCAD e o diretório bin disponível no PATH, execute `python -B -m tests.smoke`. O teste usa um documento temporário sem salvar arquivos.
