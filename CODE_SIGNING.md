# Code signing policy

**Estado em 14 de dezembro de 2026.** A assinatura pública de produção do EduDownloader ainda não foi obtida. Não há vínculo aprovado com a SignPath Foundation. Não confie em um nome de publicador sugerido por terceiros. Este documento será atualizado com a identidade efetivamente autorizada antes de anunciar qualquer pacote assinado.

## Responsabilidades

O proprietário [John-Harrison291](https://github.com/John-Harrison291) mantém o [repositório oficial](https://github.com/John-Harrison291/EduDownloader), revisa contribuições externas e é o responsável proposto pela aprovação humana de cada solicitação e de cada publicação. Não há segundo aprovador designado. Nenhuma automação ou revisão por IA substitui essa decisão. Antes de habilitar o serviço, confirmar MFA de todos os participantes no repositório e no provedor e a admissibilidade do acúmulo de papéis.

## Origem e aprovação

1. Revisar as mudanças, especialmente scripts de compilação, workflows, catálogo, pins, permissões e avisos. Usar um SHA explícito de uma referência protegida do repositório oficial. Rejeitar artefatos locais, de forks, de PRs ou de execuções sem origem verificada.
2. No runner Windows padrão hospedado pelo GitHub, validar o ambiente e as fontes, executar os testes e gerar [composição, SBOM e hashes](Baixador%20Escolar/docs/COMPILACAO.md). Não prometer igualdade byte a byte entre execuções. Exigir revisão de redistribuição, inclusive das fontes correspondentes.
3. Vincular o pedido ao artefato imutável da execução revisada. Restringir o serviço ao projeto, workflow, referência e metadados aprovados. Assinar primeiro o próprio `EduDownloader.exe`. Preservar DLLs, codecs e executáveis de terceiros como recebidos. Revalidar o conteúdo, recompor inventário e ZIP e só então preparar o instalador. Confirmar separadamente a autorização para o desinstalador produzido pelo Inno, incorporá-lo assinado e assinar o setup por último.
4. Exigir aprovação humana para cada pedido. Conferir a integridade do PE antes e depois, o SHA-256, a cadeia de confiança Windows, a identidade e impressão digital previamente confirmadas com o provedor, uso para assinatura de código, produto, versão e carimbo de tempo. Guardar recibos e hashes finais. O [verificador do retorno](tools/check_signed.py) exige o PE original e a identidade previamente aprovada. A integração com o provedor aguarda aceitação.
5. Publicar apenas após autorização específica, homologação do canal real e conferência de todos os avisos, fontes, hashes e assinaturas. O CI não cria releases. A assinatura do aplicativo não aprova arquivos de mídia, futuras atualizações ou o catálogo remoto.

## Credenciais e incidentes

A chave privada fica sob a custódia do serviço. Limitar o token ao envio de pedidos, guardá-lo em segredo de ambiente protegido e nunca disponibilizá-lo a código não confiável. Não aceitar aprovação pelo próprio token. Revisar acessos e revogá-los ao sair do projeto.

Em caso de suspeita, suspender os pedidos e a publicação, preservar logs e IDs de execução, avisar o provedor, revogar acessos comprometidos, avaliar revogação do certificado e delimitar os hashes afetados. Alertar usuários pelo canal oficial, reconstruir a partir de fonte revisada e fazer nova aprovação. O catálogo de componentes tem autoridade independente. Consultar [segurança](SECURITY.md) e [privacidade](PRIVACY.md).

## English summary

The owner of the official repository is the proposed maintainer, reviewer of external contributions and human approver. No signing service has accepted this project yet. Only reviewed, provenance-verified builds of our own software may be submitted, with per-request human approval, MFA and protected credentials. Vendor binaries keep their original signatures. Each returned artifact must pass Windows trust, identity, timestamp, metadata and payload verification before a separately authorized release. See our [privacy policy](PRIVACY.md#privacy-in-english).
