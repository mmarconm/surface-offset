# Surface Offset · V0.2.5

Workbench independente para FreeCAD 26.3.0 no Windows. Os comandos criam cópias estáticas em transações e deixam os originais visíveis. Oculte o exterior com Espaço para ver o interior.

## Instalação local

1. No console Python do FreeCAD, execute `print(App.getUserAppDataDir())` para localizar a pasta de dados da versão em uso. Feche o FreeCAD.
2. Extraia `SurfaceOffset-0.2.5.zip` dentro de `Mod` nessa pasta. Alternativamente, crie `Mod/SurfaceOffset` e copie para lá `Init.py`, `InitGui.py`, `package.xml` e a pasta `surface_offset` completa.
3. Confira se existe `Mod/SurfaceOffset/InitGui.py` sem uma pasta intermediária extra. Reinicie o FreeCAD, escolha **Surface Offset** e abra um documento. Não é necessário instalar pacotes Python.

## Barra de ferramentas

Da esquerda para a direita, use **Stitch Surfaces**, **Make Solid**, **Native Offset**, **Offset Normals**, **Offset End Caps** e **Extend to Open**. O primeiro símbolo da prévia identifica a bancada. Passe o mouse sobre cada comando para ver o que selecionar e o que será criado.

![Ícones da bancada e dos seis comandos em temas escuro e claro](icons-preview.png)

Com um documento aberto, mantenha o mouse por cerca de **0,8 s** sobre qualquer um dos seis comandos habilitados. A demonstração em quatro etapas se repete a cada 8 s. Sair ou clicar interrompe a animação. Os GIFs são locais e ilustrativos. Nenhum deles modifica o documento.

| Stitch Surfaces | Make Solid |
| --- | --- |
| ![Costura](surface_offset/resources/help/stitch.gif) | ![Solidificação](surface_offset/resources/help/solid.gif) |
| **Native Offset** | **Offset Normals** |
| ![Offset nativo](surface_offset/resources/help/offset.gif) | ![Plano preservado](surface_offset/resources/help/normals.gif) |
| **Offset End Caps** | **Extend to Open** |
| ![Reconstrução das tampas](surface_offset/resources/help/caps.gif) | ![Prolongamento do cortador](surface_offset/resources/help/extend.gif) |

## Offset

Abra diretamente o comando desejado pela barra. O painel usa milímetros e o intervalo de 0,01 a 100 mm da V4.2. Nenhum erro aciona troca automática de método.

- **Native Offset** aceita uma face, faces conectadas, uma shell ou um sólido. Use Inward para recuar e Outward para expandir. Em superfícies abertas o sinal depende da normal. As seleções múltiplas são costuradas em memória com tolerância de 0,000001 mm. A precisão de aproximação do offset é 0,0001 mm. Escolha Arc ou Intersection nas junções.
- **Offset End Caps** desloca uma única face lateral com duas bordas fechadas de uma aresta cada. Reconstrói duas tampas aproximadas e gera um sólido. No ControleXboxOne, isole o Loft original, selecione a lateral curva (Face1), escolha Inward e 1,5 mm. Deixe Check geometry marcado. Ao recuar uma face de um sólido, a operação também verifica contenção com o critério V4.2 (volume excedente máximo de 0,001 mm³). Faces avulsas não têm exterior para comparar.
- **Offset Normals** aceita um sólido ou uma shell fechada. Selecione apenas as faces planas para preservar seus planos, ou apenas arestas para gerar curvas. Desmarque a reconstrução para trabalhar só com curvas. Exemplo no mouse MxVertical004 — Shell001, Face3 e Face6 com Ctrl, 2 mm. A reconstrução segue a macro, inclusive avisos e resultados parciais. Quando há pele, as curvas ficam ocultas. Confira o tipo efetivo antes de usar em Cut. NumPy é necessário apenas neste método e está presente no ambiente testado.

**Check geometry** executa BOPCheck nos resultados com faces antes da gravação e pode demorar em modelos complexos. Sem ele, a validade básica pode deixar passar autointerseções. Nenhum método certifica espessura uniforme. Raios pequenos, emendas periódicas e faces recortadas podem inviabilizar um método.

Desde a V0.2.1, Offset Normals ignora arestas degeneradas na amostragem. Ao reconstruir, verifica o contorno dos planos preservados e bloqueia cascas com volume igual ou superior ao exterior. A distância é medida na escala do documento. Redimensionar a peça depois também altera a espessura.

## Extend to Open

Cria um sólido de corte prolongado pela normal de uma face plana. Use quando o sólido interno estiver recuado inclusive no fundo e quiser abrir a carcaça. A ferramenta não executa o Cut nem altera os originais.

1. Oculte o exterior e selecione a face plana inferior do sólido interno. Abra **Extend to Open**. A primeira face já aparece no painel. Se abriu sem seleção, use **Set inner face**.
2. Mostre o exterior. Selecione só a face plana externa correspondente e clique em **Set outer face**. Outra opção é selecionar as duas faces com Ctrl na ordem interna e externa antes de abrir o comando.
3. Confira **Gap** e **Total extension**. **Overrun** é a sobra além do plano de referência. Por exemplo, um vão de 2 mm com sobra de 1 mm resulta em 3 mm de extrusão. A distância é medida perpendicularmente às faces, inclusive em peças inclinadas.
4. Clique em **Apply**. Oculte o sólido interno original. Na bancada Part selecione o sólido externo e, com Ctrl, **Extended Cutter**. Execute **Cut** e verifique a geometria.

Selecione duas faces planas paralelas de objetos diferentes. A primeira deve pertencer a um sólido válido de volume positivo. A projeção precisa sobrepor a face externa. A extensão é reta e mantém o perfil da face interna. Em regiões com arredondamentos ou variação de seção, confira a abertura e a espessura restante. **Check geometry** verifica o cortador, sem validar o Cut posterior.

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
