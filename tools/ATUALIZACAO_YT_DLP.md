# Manutenção do yt-dlp no Windows x64

## Atualização escolhida pelo usuário

O professor consulta a versão on-line e decide se deseja aplicar a atualização. O aplicativo verifica a publicação estável do fornecedor, a chave previamente autenticada, a assinatura das somas, a identidade do executável e da fonte, os avisos e a compatibilidade. A confirmação exige que a oferta continue idêntica. O leitor é distribuído com o aplicativo.

Essa validação automática dispensa uma aprovação periódica do mantenedor para cada versão do yt-dlp. Ela depende da integridade do fornecedor. Não comprova que o mantenedor testou a versão. Os bloqueios conhecidos, o limite contra retrocesso e as provas locais continuam valendo depois de reiniciar. Uma falha de ativação preserva a versão anterior ainda autorizada. Sem conexão, o aplicativo só conhece as revogações que já recebeu. Uma mudança de chave, de formato ou de compatibilidade pode exigir nova revisão.

## Verificar a versão a incluir no aplicativo

Use o ambiente de compilação do mantenedor com PyInstaller, pefile e o GnuPG do Git para Windows em `C:\Program Files\Git\usr\bin`. A máquina do professor dispensa o GnuPG. Obtenha a [release estável](https://github.com/yt-dlp/yt-dlp/releases/latest), o [JSON completo da API](https://api.github.com/repos/yt-dlp/yt-dlp/releases/latest), os arquivos da mesma tag e a [chave indicada pelo fornecedor](https://github.com/yt-dlp/yt-dlp#release-files). Separe a pasta de entradas do checkout.

- Da release, reúna `yt-dlp.exe`, `yt-dlp.tar.gz`, `SHA2-256SUMS` e `SHA2-256SUMS.sig`.
- Da árvore da tag, obtenha `LICENSE`, `THIRD_PARTY_LICENSES.txt` e `public.key`.
- Confirme por canal independente a identidade da chave e consulte avisos de revogação antes de promover uma versão. A impressão digital fixada é `AC0CBBE6848D6A873464AF4E57CF65933B5A7581`. Nunca atualize a chave de confiança a partir da própria proposta. Uma cópia offline só conhece as revogações que já recebeu.

Execute em `Baixador Escolar` com caminhos absolutos nas variáveis do PowerShell.

```powershell
& $python -I -B -X utf8 ..\tools\verify_yt_release.py $pasta $jsonDaRelease
if ($LASTEXITCODE -ne 0) { throw 'Verificação recusada' }
```

O [verificador](verify_yt_release.py) valida a release imutável, a chave por SHA-256 e a assinatura OpenPGP da lista de somas. Confere executável e fonte com essa lista, versão, canal, origem, arquitetura, licença e avisos embutidos. Os documentos externos têm hashes aprovados próprios. A saída contém uma proposta com `approved: false`. O verificador não executa a candidata, não assina o catálogo e não substitui arquivos. Uma divergência de avisos, chave ou formato interrompe o processamento para revisão.

## Catálogo assinado opcional do projeto

As etapas de assinatura e renovação abaixo dizem respeito ao canal adicional do projeto. Esse canal está inativo. O fluxo direto do yt-dlp usa a política do fornecedor e dispensa essa renovação.

1. Em ambiente descartável, confira a versão real, XML válido e inválido, limites de qualidade, redirecionamentos, cancelamento e integração com os demais executáveis do lote. Valide a correspondência das fontes e a entrega dos avisos. Mantenha o resultado e os hashes dos arquivos testados. Rejeite uma versão revogada, anterior à versão ativa ou com bytes diferentes dos já publicados para a mesma versão.
2. Para o canal remoto, é preciso configurar uma vez a chave **pública** Ed25519 da edição Community em `component_catalog.REMOTE_CATALOGUE_KEYS` e o endereço HTTPS permitido em `component_updates.REMOTE_CATALOGUE_URL`. Ambos estão sem configuração de produção. A chave privada fica fora do aplicativo e da tarefa que executa código do fornecedor.
3. A etapa protegida de aprovação deve conferir os resultados e os hashes, preservar as outras aprovações e as revogações cumulativas e usar revisão crescente e datas UTC. Cada catálogo vale no máximo 90 dias. Preserve as aprovações anteriores do yt-dlp sem alterações ou revogue-as expressamente. Renove antes do vencimento mesmo sem versão nova.
4. Assine os bytes de `CATALOGUE_DOMAIN + canonical_catalogue(payload)` com a chave do projeto. O envelope contém `payload`, `key_id` e `signature` em Base64. Verifique com `verify_signed_catalogue` e ensaie em cache isolado antes de distribuir. A assinatura GPG atesta a lista do fornecedor. O catálogo do projeto registra a compatibilidade e as revogações após os testes.
5. Quando o canal estiver ativo, a consulta poderá receber o catálogo sem recompilar o aplicativo. A ativação verifica novamente as aprovações, os arquivos, os avisos e a versão. Uma falha de ativação restaura o ponteiro anterior. O uso offline revalida os arquivos locais e as revogações conhecidas. Sem catálogo válido, novas aquisições ficam bloqueadas.

Os [testes do catálogo](../Baixador%20Escolar/tests/test_yt_dlp_catalogue.py) usam uma autoridade efêmera e bytes inertes. Para novas versões, valide também o canal real e os pacotes finais em seu ambiente de destino. Mudança de chave, falha de compatibilidade ou novos termos exigem revisão específica.
