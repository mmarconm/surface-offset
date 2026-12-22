# Surface Offset — diretrizes permanentes

- Antes de editar, leia este arquivo, o BRAIN.md integral e os módulos envolvidos. Trabalhe somente na versão autorizada. Aguarde validação manual do autor entre etapas.
- Preserve OffsetNormals.FCMacro e a cópia em legacy/ byte a byte. Não execute a macro como parte da inicialização. Não invente casos reais, resultados ou garantias geométricas.
- Prefira APIs nativas do FreeCAD e OpenCASCADE. Confira versão, assinaturas e comportamento no ambiente alvo. Documente limitações, sem alterar tolerâncias ou trocar de estratégia silenciosamente.
- Mantenha core/ livre de Qt e FreeCADGui. Retorne diagnósticos estruturados. Separe comandos, seleção, transações e painéis. Carregue recursos por caminho relativo ao pacote. Crie apenas módulos necessários.
- Preserve posicionamento global e entradas. Valide antes de gravar. Use transações com rollback e cancelamento sem resíduos. Distinga cascas abertas, fechadas, incompletas e inválidas.
- Use interface compacta em inglês, textos fáceis de localizar e SVGs originais 24 × 24 com traço consistente e contraste em temas claros e escuros.
- Faça verificações pequenas dirigidas à alteração. Investigue antes de repetir. Registre no BRAIN.md ambiente, comandos, resultados e pendências. Mantenha README.md atualizado.
- Não instale dependências, publique, faça push ou altere preferências e arquivos externos sem autorização. Não atribua licença ao projeto sem decisão do autor.
