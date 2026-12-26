# Surface Offset · V0.3.1

Workbench independente para FreeCAD 26.3.0 no Windows. Os comandos criam cópias estáticas em transações e deixam os originais visíveis. Oculte o exterior com Espaço para ver o interior.

## Instalação local

1. No console Python do FreeCAD, execute `print(App.getUserAppDataDir())` para localizar a pasta de dados da versão em uso. Feche o FreeCAD.
2. Extraia `SurfaceOffset-0.3.1.zip` dentro de `Mod` nessa pasta. Alternativamente, crie `Mod/SurfaceOffset` e copie para lá `Init.py`, `InitGui.py`, `package.xml` e a pasta `surface_offset` completa.
3. Confira se existe `Mod/SurfaceOffset/InitGui.py` sem uma pasta intermediária extra. Reinicie o FreeCAD, escolha **Surface Offset** e abra um documento. Não é necessário instalar pacotes Python.

## Barra de ferramentas

Da esquerda para a direita, use **Smart Stitch**, **Make Solid**, **Native Offset**, **Offset Normals**, **Offset End Caps**, **Extend to Open** e **Surface Inspector**. A prévia abaixo mostra a bancada e os primeiros seis comandos. Os ícones pixel art opcionais ficam no tema Aurora Pixel Dark.

![Ícones da bancada e dos seis comandos em temas escuro e claro](icons-preview.png)

Com um documento aberto, mantenha o mouse por cerca de **0,8 s** sobre qualquer comando habilitado. A demonstração em quatro etapas se repete a cada 8 s. Sair ou clicar interrompe a animação. Os GIFs são locais e ilustrativos. Nenhum deles modifica o documento.

| Smart Stitch | Make Solid |
| --- | --- |
| ![Costura](surface_offset/resources/help/stitch.gif) | ![Solidificação](surface_offset/resources/help/solid.gif) |
| **Native Offset** | **Offset Normals** |
| ![Offset nativo](surface_offset/resources/help/offset.gif) | ![Plano preservado](surface_offset/resources/help/normals.gif) |
| **Offset End Caps** | **Extend to Open** |
| ![Reconstrução das tampas](surface_offset/resources/help/caps.gif) | ![Prolongamento do cortador](surface_offset/resources/help/extend.gif) |

## Surface Inspector · lupa

![Inspeção das conexões](surface_offset/resources/help/inspector.gif)

1. Selecione um objeto como **Fusion001** na árvore ou use Ctrl para selecionar faces vizinhas. Abra **Surface Inspector → Inspect**. Apenas as faces selecionadas entram na análise. Uma borda pode parecer livre se a face vizinha ficou fora da seleção.
2. Verde indica aresta compartilhada por duas faces. Vermelho indica borda livre sem par identificado. Âmbar marca possíveis pares entre bordas livres de faces diferentes. Rosa indica mais de duas faces na mesma aresta. Os pares em âmbar entram na contagem de bordas livres.
3. Clique numa linha para isolar seu destaque. **Show all edges** restaura os destaques. F e E são índices locais desta análise. O número de grupos conta conjuntos de faces conectadas por arestas, inclusive faces isoladas.
4. **Pair search** limita a busca por proximidade (inicialmente 0,01 mm). Para comparar, marque **Simulate sewing**, escolha a tolerância de costura e clique em **Inspect** novamente. A simulação exige duas ou mais faces e usa uma cópia em memória. **Close** remove os destaques. Para gerar geometria use **Smart Stitch**.

Uma borda livre pode ser uma abertura intencional. O desvio mostrado é a maior distância observada entre 17 pontos de cada aresta e a curva oposta. A busca considera até 128 bordas livres e 256 pares candidatos, compara arestas abertas com extremos próximos em qualquer sentido e curvas fechadas entre si. Pode omitir sobreposições parciais e bordas subdivididas. Nenhum par encontrado não garante ausência de folgas. O Inspector não mede tangência nem substitui o Check Geometry com BOP.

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

## Smart Stitch · primeiro botão

1. Selecione com Ctrl duas ou mais faces ou superfícies vizinhas. Também vale um objeto inteiro com várias faces, inclusive um Compound. Evite selecionar uma cópia junto com o original. No AirDots salvo, comece apenas com **Shell**.
2. Abra **Smart Stitch**. Marque **Create solid** se quiser o sólido diretamente. **Sewing** controla a tolerância de costura, inicialmente 0,000001 mm.
3. Clique em **Preview**. Vermelho indica bordas livres. A lista usa os índices do resultado temporário. A busca compara 17 amostras em cada uma das primeiras 64 bordas e mostra até cinco pares próximos (até 0,01 mm). O desvio é uma estimativa, não uma tolerância recomendada.
4. Se houver uma única abertura plana simples de até 64 arestas, o painel pode oferecer **Add one planar cap**. Também pode oferecer **Replace detached Face…** para substituir uma tampa plana solta de contorno semelhante. Confira se a abertura deve ser fechada. Marque a opção e repita **Preview**. Verde indica o contorno reconstruído ou as arestas do resultado fechado.
5. Se a verificação BOP detectar uma curva inconsistente com a superfície, a ferramenta pode sugerir um ajuste local em âmbar. Confira a aresta e os valores em mm antes de marcar. A busca considera a primeira face com esse erro, até 12 arestas e até 64 faces no modelo. Só oferece uma mudança se a cópia passar na verificação completa. O limite da nova tolerância é 0,0001 mm.
6. **Apply** grava o resultado aprovado em uma transação. **Cancel** remove a prévia. Oculte os originais manualmente para inspecionar o resultado. Uma casca aberta válida pode ser gravada com **Create solid** desmarcado. Um sólido exige fechamento e volume positivo.

Alterar a seleção ou as opções de construção exige nova prévia. O BOP pode demorar e não garante um Cut posterior. A ferramenta não preenche aberturas curvas nem resolve automaticamente autointerseções. A validação manual da V0.3 está pendente.

## Verificação curta do núcleo

Na raiz, com o Python do FreeCAD e o diretório bin disponível no PATH, execute `python -B -m tests.smoke`. O teste usa um documento temporário sem salvar arquivos.
