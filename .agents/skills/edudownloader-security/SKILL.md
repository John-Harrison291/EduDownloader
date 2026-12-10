---
name: edudownloader-security
description: "Revisar segurança, privacidade e redistribuição do EduDownloader em arquivos, subprocessos, componentes, dependências e pacotes."
---

# Segurança e conformidade do EduDownloader

Leia o [AGENTS.md](../../../AGENTS.md). Trace origem, validação e efeito real de cada entrada. Examine o código e os testes da fronteira afetada, especialmente caminhos, [publicação de arquivos](../../../Baixador%20Escolar/file_publication.py), componentes e política de execução. Use amostras sintéticas inofensivas e evite dados pessoais mesmo nos relatórios.

- Confira caminhos na origem e no momento de abrir, mover ou publicar. Considere links, junções, aliases, travessia, concorrência e substituição no intervalo entre verificação e uso. Preserve originais, confirmação de sobrescrita, publicação atômica e limpeza restrita aos temporários próprios.
- Em arquivos potencialmente maliciosos, confira tipo efetivo, limites de tamanho e expansão, tempo de processamento e rejeição segura de conteúdo ativo conforme o formato. Para DOCX e prévias, revise validação do contêiner, relações externas, conteúdo ativo e validação estrutural do resultado.
- Em subprocessos, confira executável resolvido, lista de argumentos, `shell=False`, diretório controlado, ambiente, timeout, cancelamento e saída da árvore de processos. Preserve a fronteira de rede e a validação do destino nos downloads.
- Em componentes e atualizações, preserve as autoridades, hashes, assinaturas, allowlists, locks, staging, publicação e rollback. Cubra falhas parciais, interrupção e tentativa de usar um componente durante sua troca. Sanitize logs e mensagens para excluir credenciais, URLs sensíveis, nomes e caminhos pessoais.
- Para novos pacotes e dependências, verifique necessidade, versão, procedência, integridade, composição, avisos, licenças e materiais de fonte exigidos. Inspecione allowlists e exclusões do pacote, exposição de arquivos privados e scripts coletados. Trate condições de redistribuição de Qt, fontes e gráficos com base na composição efetiva e na origem comprovada.

Consulte a [compilação](../../../Baixador%20Escolar/docs/COMPILACAO.md), a [documentação de conformidade](../../../Baixador%20Escolar/docs/compliance/) e o [LICENSE](../../../LICENSE). Diferencie evidência estática, resultado de teste e pendência de distribuição. Em revisão, relate achados com evidência sanitizada e ações propostas ao agente principal.
