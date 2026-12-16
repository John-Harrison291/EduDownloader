# Ensaios de compatibilidade no Windows

O roteiro abaixo documenta a comparação histórica entre revisões da versão 3.0.0. Os exemplos históricos não se aplicam diretamente aos pacotes atuais. O laboratório atual exige um recibo anterior de QA 3.0.0 na pasta old e outro de QA 3.1.0 na pasta new, com o nome do instalador correspondente a cada versão. Não use os binários publicados como se tivessem os recibos de uma compilação local. Um plano validado não demonstra instalação ou migração. Reserve a execução para uma máquina de teste descartável autorizada.

## Registro histórico

### Ensaios de instalação e assinatura do EduDownloader 3.0.0

Só para QA local. Não há autorização de publicação ou assinatura. Não executar o instalador no Windows do titular. O procedimento pressupõe uma máquina virtual Windows x64 descartável, restaurada sem dados, sem rede e com usuário padrão. Manter as proteções do sistema, o UAC e as marcas de origem. Registrar qualquer bloqueio de segurança. Não contorná-lo.

## Preparar em laboratório, sem executar o setup

Usar uma pasta nova. A partir de `Baixador Escolar`, com o Python de QA verificado conforme `docs/COMPILACAO.md`, indicar os dois diretórios do portátil sob `dist`, os dois arquivos de instalação e o destino. Cada revisão precisa do ZIP irmão de `dist`, de `evidence/composition.json` e de `instalador-qa.json` junto ao setup. Conferir a origem pelos hashes da execução aprovada antes de montar o kit.

```powershell
& $python -B ../tools/prepare_installation_lab.py --old-portable $anterior --old-setup $setupAnterior --new-portable $novo --new-setup $setupNovo --output $kit
if ($LASTEXITCODE) { throw 'Kit não aprovado' }
```

Guardar os três hashes impressos separadamente. O programa valida os dois ZIPs, árvores, instaladores e recibos sem rodar os executáveis. Transportar o kit privado em mídia somente leitura. Não mover perfis, logs, ambientes Python ou arquivos de alunos. O kit funciona no sistema convidado sem Python ou Git.

## Instalação por usuário em VM descartável autorizada

O plano deve ter os objetos `old` e `new`. Cada um contém `stage` igual ao nome da pasta, `id` com os 24 primeiros caracteres do SHA-256 do payload, `sha256` integral, `setup` com o SHA-256 do instalador, `receipt` com o hash do recibo e `files` com a lista de caminho, tamanho e SHA-256 da composição aprovada. Confirmar ambos os recibos e as duas listas de arquivos contra o build de origem. O hash do plano deve chegar ao operador separadamente dos binários.

Em uma cópia local no convidado, usar `installation-plan.json`, `old\EduDownloader-3.0.0-Setup-Windows-x64.exe` e `new\EduDownloader-3.0.0-Setup-Windows-x64.exe`. Não compartilhar pastas graváveis do host. A imagem precisa incluir o Visual C++ x64 compatível, pelo menos 14.51, para o ensaio positivo sem rede. O roteiro não habilita virtualização, altera políticas ou instala pré-requisitos. O parâmetro de convidado é uma declaração do operador. A conferência do modelo não demonstra por si só que a VM é descartável.

Usar PowerShell 7 x64 já disponível e autorizado no convidado. Conta local sintética fora dos administradores, pastas padrão, sem instalação ou perfis anteriores, rede desconectada no hipervisor e sem integração gravável com o host. Confirmar o snapshot limpo. Não instalar nada na estação. Copiar a pasta para `C:\EduQA` no convidado. Comparar o SHA-256 da lista, do plano e do roteiro com as referências externas do relatório. Interromper na primeira divergência, política impeditiva, detecção ou pedido inesperado de elevação.

```powershell
Set-Location C:\EduQA
$ErrorActionPreference = 'Stop'
$HashDaLista = Read-Host 'SHA-256 da lista recebido separadamente'
$HashDoPlano = Read-Host 'SHA-256 do plano recebido separadamente'
$HashDoRoteiro = Read-Host 'SHA-256 do Test-Installation recebido separadamente'
if ((Get-FileHash .\SHA256SUMS.txt).Hash -ne $HashDaLista) { throw 'Lista divergente' }
if ((Get-FileHash .\installation-plan.json).Hash -ne $HashDoPlano) { throw 'Plano divergente' }
if ((Get-FileHash .\Test-Installation.ps1).Hash -ne $HashDoRoteiro) { throw 'Roteiro divergente' }
$lista = @(Get-Content .\SHA256SUMS.txt -Encoding UTF8)
if (@(Get-ChildItem -Recurse -Force -File).Count -ne ($lista.Count + 1)) { throw 'Composição divergente' }
foreach ($linha in $lista) {
    $hash, $nome = $linha -split '  ', 2
    if ((Get-FileHash -LiteralPath $nome).Hash -ne $hash) { throw "Divergência em $nome" }
}
.\Confirm-InstallationPlan.ps1 -Lab C:\EduQA -PlanSha256 $HashDoPlano
```

Só depois da conferência e com autorização para executar na VM, na mesma sessão do convidado, declarar o isolamento. Não usar essa declaração para testar o script no host.

```powershell
.\Test-Installation.ps1 -Lab C:\EduQA -PlanSha256 $HashDoPlano -DisposableGuest
```

1. Instalar o núcleo anterior no diretório exclusivo, verificar o escopo, o alvo do atalho, o marcador, todos os arquivos e os dados de teste.
2. Mover um aviso conferido para a área de teste, reinstalar e exigir a reposição dos bytes. Tentar trocar a pasta e exigir recusa com código 7 e ausência do destino novo.
3. Atualizar para conteúdo distinto da mesma versão 3.0.0, voltar à revisão antiga e atualizar novamente. Conferir HKCU, ausência em HKLM, atalhos do menu e da área de trabalho com diretório de trabalho, marcador, inventário, configurações, favoritos, log e materiais em cada transição. A criação do atalho da área de trabalho é solicitada só na antiga. Registrar os hashes dos desinstaladores gerados localmente, sem usá-los como prova de assinatura.
4. Desinstalar pelo único executável da execução que corresponda ao registro. Conferir remoção de registro, atalho, programa e componente sintético gerenciado, preservando materiais do usuário, preferências e o arquivo não gerenciado. Examinar os logs privados e descartar o convidado ao final, inclusive em caso de erro.

A execução silenciosa não comprova os fluxos interativos, o cenário de salto entre versões comerciais, a instalação para todos os usuários, o aceite do VC, a primeira experiência com arquivo da internet ou o SmartScreen. Ensaiar separadamente na imagem correspondente quando disponível. Na imagem sem VC e sem rede, exigir orientação ao usuário e saída segura. Com redirecionamento do alvo de reparo para pasta de teste dentro do convidado, exigir recusa antes da cópia e preservação da pasta. Nunca criar um redirecionamento para dados reais.

Guardar o resultado de cada etapa e o `result.json` no diretório de logs indicado pelo script. Um erro ou a ausência do resultado final impede o aceite. Remover identificadores da VM, caminhos pessoais e dados de rede antes de copiar qualquer evidência. O script não restaura snapshots. Descartar a imagem mesmo se o teste falhar.

### Reversão automática e sessão interativa

O retorno por reinstalação não prova reversão após falha. Em outro snapshot autorizado, instalar a antiga com atalhos e registrar hashes, preferências e HKCU. Iniciar a atualização interativa offline. Após o início da cópia, cancelar pelo assistente, confirmar e guardar o log. Se a cópia terminar antes do cancelamento, marcar o caso como não exercitado. Em nova restauração, testar falta de espaço numa unidade descartável limitada pelo hipervisor e recusa de uma pasta de revisão preexistente com arquivo sintético sem marcador. Distinguir falha antes da cópia de falha após escrita. Exigir que a antiga abra pelos atalhos, que o desinstalador corresponda ao registro e que o perfil, o material e a pasta alheia continuem íntegros. Inspecionar resíduos da revisão nova. Registrar o erro, restaurar o snapshot, repetir a atualização completa e testar a remoção. Não excluir a pasta do usuário como remediação.

Em sessão interativa separada, percorrer com Tab, Shift+Tab, setas, Espaço, Enter, Esc e os atalhos indicados. Verificar foco visível, texto a 100% e 150%, DPI, contraste, Narrador, tela pequena e retorno após Voltar. Conferir conta atual, destino, TXT independente, opcional para documentos, apresentações e planilhas, atualizações desmarcadas, resumo, avanço real da cópia, cancelamento e mensagem de recuperação. Verificar no reparo que as opções de rede não retornam marcadas. Na remoção, confirmar a opção padrão de manter os dados. Repetir com consentimento de limpeza e exigir que somente os arquivos gerenciados sejam retirados. Guardar telas reais sem dados pessoais.

**Exigem autorização e imagens próprias** a migração da pública, o teste sem VC, a sessão com internet e a atualização entre números de versão diferentes. Sem VC e offline, verificar saída segura e orientação antes da cópia. Com rede, verificar separadamente recusa e aceite do VC, LibreOffice e atualizações, origem, assinatura e hash, interrupção, espaço e repetição. O modo silencioso requer o VC pré-instalado. Em versão distinta, usar somente o par real de versões aprovado, sem editar metadados. Para a migração da pública, seguir o roteiro no kit separado.

## Derivação de um build após resposta autêntica

O workflow atual só prepara o fluxo do EXE próprio. Nenhum utilitário deste roteiro solicita uma assinatura. Se a Fundação aprovar o projeto, ainda serão necessárias política e autorização do titular para o fluxo de produção.

- Preservar o diretório integral e `evidence/composition.json` da execução validada, incluindo a identidade das fontes. A execução em runner distinto que só recupera o EXE e relatórios não tem essa pasta. Resolver com execução retida aprovada ou transferência autorizada, nunca por reconstrução presumidamente idêntica. Não ampliar uploads de CI sem autorização.
- O utilitário `prepare_signed_payload.py` exige, em caminhos absolutos, `--portable`, `--output`, `--signed` e `--signtool`. Os valores de `--receipt-hash`, `--expected-hash`, `--publisher` e `--thumbprint` devem vir das aprovações independentes do recibo original, do EXE original e do certificado. Rodar a partir de `Baixador Escolar` com o ambiente de QA verificado. Nunca obter esses controles a partir do arquivo retornado.
- Conferir derivação, assinatura SHA-256, cadeia, carimbo, EKU e identidade, exigir que apenas EduDownloader.exe mude e que o ZIP corresponda à nova pasta. O recibo derivado não substitui os originais. Gerar os inventários finais com `trust_inventory.py`. O instalador comum de QA aceita um recibo de composição. Ele não é um validador de autorização de assinatura.
- Para o ensaio local, usar `probe_uninstaller.py` com `--portable`, `--iscc` e `--receipt-hash`. O programa espera a pausa do compilador, confere o arquivo temporário, registra o resultado no console e descarta a pasta. O modo de preparação de desinstalador assinado do Inno interrompe a compilação e produz um PE de extensão .e64. A lista local de executáveis próprios continua excluindo esse intermediário. Depende da aceitação expressa do fornecedor, dos metadados permitidos e de uma política separada. Não renomear nem reutilizar uma assinatura. Após aprovação futura, validar o retorno exato antes de recompilar com o mesmo script, compilador e material autorizado.
- Só então preparar a revisão do setup final, conferir o resultado com `check_signed.py`, comparar os hashes novamente e exercer o ciclo completo na VM. Preservar as assinaturas de terceiros. Qualquer divergência suspende a distribuição.
