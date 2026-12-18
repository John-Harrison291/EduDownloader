# Triagem do yt-dlp pelo GitHub Actions

O [modelo](yt-catalogue.yml.in) fica inativo em `tools`. Não contém segredo, chave de assinatura, permissão de publicação ou comando de instalação. O resultado é um rascunho sem autoridade de atualização. Veja também o [procedimento de manutenção](ATUALIZACAO_YT_DLP.md).

## Operação futura

Após autorização, o caminho do workflow na branch principal será `.github/workflows/yt-catalogue.yml`. O modelo se restringe ao repositório público de origem, branch main e runners GitHub padrão Windows x64. Usa somente leitura, checkout com commit fixado, sem persistir credenciais. Dispara às quartas às 14h23 UTC ou por execução manual. Uma mudança do horário de execução pelo serviço é possível.

O [GitHub inclui a computação de runners padrão em repositórios públicos](https://docs.github.com/en/billing/concepts/product-billing/github-actions). Este modelo não contrata runners maiores nem envia artefatos para armazenamento. O GitHub [desativa os agendamentos após 60 dias de inatividade](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule). Confira o estado em Actions antes de completar esse período e reative se necessário. Não dependa de um novo lançamento do fornecedor para acordar o agendamento.

1. O job `inspect` consulta a última release estável do fornecedor e exige imutabilidade, origem, chave pública fixada, assinatura GPG, somas, fontes, arquitetura e avisos compatíveis. O pin é o SHA-256 da proposta canônica, incluindo a identidade do histórico quando configurado.
2. O job `probe` roda numa máquina distinta, recupera os arquivos de novo, repete a verificação e confere o pin antes de executar. Testa a versão e um servidor de loopback com DASH válido e XML inválido. O executável recebe um ambiente mínimo. O programa limita a saída, o tempo de espera e tenta encerrar a árvore em caso de falha. O runner tem acesso à rede. Não use um computador pessoal como runner, nem coloque segredos nesse ambiente.
3. Somente após as sondagens o resumo da proposta é exibido. O recibo exige os dois jobs bem-sucedidos na mesma tentativa, commit e versão da proposta. O hash integra o nome do segundo job. Em caso de falha, repita a execução completa. Nenhum dado de um job pode aprovar automaticamente um pacote para os professores.
4. A revisão local consulta a [API de jobs da tentativa](https://docs.github.com/en/rest/actions/workflow-jobs#list-jobs-for-a-workflow-run-attempt) sem credencial. Use o ID numérico da execução e o SHA completo do commit do EduDownloader conferido de forma independente. A idade aceita é de até oito dias. Os arquivos e metadados da release devem ser os mesmos do ensaio.

## Preparar uma proposta local

Use o Python do mantenedor conforme o procedimento de manutenção. Execute em `Baixador Escolar`. Para avaliação inicial sem canal configurado, use o comando abaixo.

```powershell
& $python -I -B -X utf8 ..\tools\yt_catalogue_draft.py $pasta $jsonDaRelease $execucao $commit
if ($LASTEXITCODE -ne 0) { throw 'Rascunho recusado' }
```

O rascunho é deliberadamente distinto do envelope assinado. O campo `approved` continua falso e a proposta só abrange o yt-dlp. Nenhum outro componente tem uma nova aprovação emitida por esta rotina.

## Canal assinado e manutenção mínima

Para o primeiro uso, a decisão sobre custódia e ativação cabe ao titular. A chave privada fica sob controle separado do checkout e do runner. A primeira proposta parte da base incorporada. Revise-a e confira as evidências antes da assinatura externa. A produção precisa conter a chave pública Ed25519 em `REMOTE_CATALOGUE_KEYS` e o endereço `https://raw.githubusercontent.com/John-Harrison291/EduDownloader/main/tools/yt-catalogue.signed.json` em `REMOTE_CATALOGUE_URL`. O modelo usa esse mesmo arquivo no checkout de main. É necessário publicar o envelope assinado, proteger a branch e revisar o primeiro lote com a raiz pública correta antes de entregar o aplicativo. O histórico assinado é um arquivo público de dados.

Para as próximas versões, confirme a última revisão aceita e o SHA-256 do envelope anterior por um registro independente. A consulta do runner exige igualdade entre o histórico no checkout e o canal publicado. A revisão local exige a assinatura válida e o digest correspondente. O mecanismo rejeita catálogo misto, perda de revogações, downgrade e substituição de versões já aprovadas. O histórico vencido pode servir de referência para a renovação. O aplicativo exige vigência para autorizar uma aquisição.

```powershell
& $python -I -B -X utf8 ..\tools\yt_catalogue_draft.py $pasta $jsonDaRelease $execucao $commit --previous $envelope --previous-sha256 $hashAnterior
if ($LASTEXITCODE -ne 0) { throw 'Histórico ou ensaio recusado' }
```

Confira a cadeia de confiança e os avisos do fornecedor, o conjunto de fontes e a integração real de áudio e vídeo antes de promover uma versão. Revise alterações de chave, licença ou receita e qualquer aviso de segurança. A assinatura do projeto cobre somente os bytes definidos no procedimento de manutenção. Verifique o envelope com a chave pública e registre o hash antes de disponibilizar os dados. Nenhum script desta proposta assina nem publica.

A validade sugerida é de 89 dias. Agende a revisão com margem, por exemplo a cada 45 dias, mesmo sem lançamento. Uma decisão de revogação pode exigir ação imediata. Se o último lançamento não passar, renove apenas o conjunto anterior ainda seguro em processo separado. A expiração impede novas aprovações e conserva a execução offline dos arquivos validados. A máquina precisa voltar a receber o catálogo para conhecer novas revogações.

Esta automação não substitui as provas de produção ou a homologação de instalação e recuperação. O recibo da API é evidência operacional. A autoridade continua sendo o catálogo assinado. A confiança no fornecedor não autoriza o próprio executável testado a emitir essa assinatura.
