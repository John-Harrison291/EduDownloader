# Segurança do EduDownloader

## Escopo e contato

Recebemos relatos para a última publicação oficial, **3.0.0 Windows x64**, e para o código mantido em `main`. A entrega publicada usa a interface anterior. Não há promessa de correções retroativas ou de prazo fixo. Informe o SHA ao testar o código-fonte.

O canal escolhido é o [reporte privado de vulnerabilidades no GitHub](https://github.com/John-Harrison291/EduDownloader/security/advisories/new), quando habilitado. Em 14 de dezembro de 2026, o repositório ainda indicava o recurso desativado. Se o botão de relato privado não aparecer, abra uma [issue](https://github.com/John-Harrison291/EduDownloader/issues/new) apenas pedindo um canal privado ao mantenedor. Aguarde esse canal antes de compartilhar detalhes. **Não publique dados de alunos, documentos, credenciais, links privados nem instruções exploráveis.**

No canal privado, inclua a versão do Windows, origem e hash do pacote, função afetada, impacto, resultado esperado e um exemplo sintético mínimo. O mantenedor deve confirmar a reprodução em ambiente isolado, classificar o impacto, verificar versões e dependências, preservar arquivos originais, preparar correção e teste de regressão e coordenar um aviso com quem relatou. Suspeita de adulteração, perda de dados ou comprometimento de chave exige interromper a distribuição afetada, preservar evidências e acionar o provedor. Evite divulgar detalhes antes da correção coordenada.

## Antes de executar

Baixe da [página oficial de releases](https://github.com/John-Harrison291/EduDownloader/releases). Compare o nome exato e o SHA-256 com o arquivo de somas da **mesma** versão. No PowerShell, ajuste o caminho para o arquivo baixado.

```powershell
$arquivo = '.\EduDownloader-3.0.0-Setup-Windows-x64.exe'
Get-FileHash -Algorithm SHA256 -LiteralPath $arquivo
Get-AuthenticodeSignature -LiteralPath $arquivo | Format-List Status,StatusMessage,SignerCertificate,TimeStamperCertificate
```

Para o portátil, compare o hash do ZIP e examine a assinatura do executável após extrair. Uma soma no mesmo servidor ajuda a detectar divergências e não comprova sozinha a autoria. Na conferência de 14/12/2026, o Windows indicou `NotSigned` para o aplicativo do ZIP e o instalador da versão 3.0.0. Para versões anunciadas como assinadas, confira o status válido, o publicador e o carimbo segundo a [Code signing policy](CODE_SIGNING.md). Em caso de divergência ou bloqueio, pare e consulte o mantenedor ou a equipe de TI. Preserve as proteções do Windows e a identificação de origem.

## Avisos e possível falso positivo

Registre data, versão, canal, hash, texto do aviso e etapa em que ocorreu. Diferencie um aviso do navegador ou de reputação, o pedido de elevação do UAC, um bloqueio por política e uma detecção com nome de ameaça. Não execute o arquivo para investigar uma detecção e não restaure um item da quarentena por conta própria.

O mantenedor confere origem, integridade, assinatura, metadados, componentes e comportamento em laboratório. Se houver indícios de erro de classificação, pode solicitar análise pelo [portal oficial da Microsoft](https://www.microsoft.com/en-us/wdsi/filesubmission) na categoria correta, com autorização para divulgar o material. Inclua identificador da detecção, versão das definições, hash e comportamento esperado. Remova informações pessoais da descrição e das capturas. Registre protocolo e reteste o mesmo hash após a resposta. Essa análise não compra reputação nem assegura ausência futura de avisos.
