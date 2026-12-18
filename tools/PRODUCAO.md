# Produção local do EduDownloader 3.1.0 para Windows x64

A rotina `build_production.py` prepara um único lote local. Não publica, assina, cria tags ou instala o aplicativo. Os comandos antigos de montagem continuam produzindo material de avaliação. O resultado de produção permanece pendente de homologação mesmo quando a compilação termina com sucesso.

## Quando usar

Use só depois de fechar a composição, corrigir os riscos aplicáveis, documentar a redistribuição e obter a autorização correspondente. A oferta de fontes em aberto bloqueia a preparação. Não altere um indicador de completude sem substituir o registro de origem e validar os materiais reais. Não reutilize o ZIP ou a pasta de avaliação como produção.

1. Use uma cópia Git exclusiva da revisão aceita, com arquivos iguais aos blobs da árvore, sem conversão de fim de linha, alterações ou arquivos locais ignorados. Confirme o commit, a árvore e a proveniência por canal independente. Reserve pastas locais comuns, sem links ou junções, fora desse checkout. Use caminhos curtos.
2. Confira os 80 arquivos de entrada. Há 17 wheels, 13 itens do OCR, os quatro executáveis, sete DLLs de mídia, 12 itens do leitor OpenPGP e 27 arquivos de Qt corrigido em `qt-windows`. O [manifesto do Qt](../Baixador%20Escolar/docs/compliance/python/QT_WINDOWS_RUNTIME.json) traz a lista de hashes, origens, plugins e bibliotecas. Consulte RECONSTRUCAO.md no acervo de Qt. Os caminhos de runtime dentro de `qt-windows` são relativos a essa pasta. A validade do catálogo, hashes aprovados, fontes, avisos, perfis e verificações de runtime continuam obrigatórios. A verificação local não certifica ausência de vulnerabilidades.
3. Prepare uma pasta somente com as ofertas finais de fontes. Atualize os registros de correspondência, a tabela `SOURCE_ASSETS`, os validadores, inventários e avisos para a composição efetiva. O contrato espera ofertas de yt-dlp, Deno, FFmpeg/FFprobe BtbN, GnuPG/MSYS e Qt com a correção CVE-2026-124650 e os materiais de substituição ou religação. O renderizador Mesa não faz parte do produto. Confira o conteúdo e os canais de acesso antes do aceite. Arquivos parciais, nomes idênticos ou simples links para outra versão não suprem essa análise.
4. Use Windows x64, CPython 3.14.11 x64 e o ambiente de ferramentas verificado. Para compilar o instalador, o Inno Setup 7.1.1 precisa ter a versão, assinatura do fornecedor e SHA-256 previstos pelo validador. Verifique o espaço necessário para o ambiente temporário, a pasta montada, o ZIP, o instalador e a homologação. O piso automático de espaço é só um controle inicial.

## Fluxo no PowerShell

Execute a partir de `Baixador Escolar`. As variáveis representam caminhos absolutos previamente verificados. `$python` identifica o interpretador, `$insumos` e `$fontes` as duas pastas externas. O plano é uma consulta local. Se falhar, corrija a causa antes de solicitar aprovação.

```powershell
& $python -I -B -X utf8 ..\tools\build_production.py plan --inputs $insumos --supply $fontes
```

O plano em JSON identifica versão, plataforma, edição, commit, árvore, arquivos de trabalho, insumos, ofertas de fontes, inventário dos avisos, compilador e produtos. Confira os valores contra a revisão aprovada. Não inclua nomes privados, credenciais ou documentos de decisão no checkout ou na distribuição.

### Registro privado de construção

O formato abaixo é um procedimento local para vincular evidências aos bytes. Não constitui prova de identidade, parecer jurídico ou autorização para publicar. Não gere autorizações a partir do próprio plano.

A pasta `$decisao` deve conter `decisao.json` em UTF-8 com apenas os campos seguintes.

| Campo | Conteúdo |
| --- | --- |
| `operation` | `build-only` |
| `binding` | Objeto devolvido por `plan`, sem alteração |
| `reviewer` | Responsável real pela decisão |
| `documents` | Mapa do nome de cada evidência, sem extensão, para o SHA-256 dos bytes do respectivo arquivo em hexadecimal minúsculo |

Mantenha os documentos UTF-8 na mesma pasta. Use `titular.md` para a autorização de montagem, `direitos.md` para as permissões de redistribuição, `seguranca.md` para o tratamento dos riscos aplicáveis, `fontes.md` para a correspondência e a disponibilidade, `religacao.md` para a validação das opções de substituição e religação e `avisos.md` para a conferência das licenças e créditos. Revise o conteúdo humano em separado. A ferramenta verifica presença, integridade e vínculo dos documentos. O titular deve confirmar por canal independente o SHA-256 de `decisao.json` usado em `$hashDecisao`. Não derive a confiança da pasta recebida.

### Montagem após autorização

Apenas nesta etapa é criado um ambiente virtual novo e são instalados nele os wheels locais com hashes obrigatórios, sem consulta a índices. `$saida` deve ser um diretório ainda inexistente, fora das entradas. `$iscc` identifica o compilador já disponível.

```powershell
& $python -I -B -X utf8 ..\tools\build_production.py build --inputs $insumos --supply $fontes --decisions $decisao --approval-sha256 $hashDecisao --output $saida --iscc $iscc
```

A rotina exige as 20 etapas do processo de compilação, inclusive a suíte de produção, inspeções de segurança e comparação de cada membro do ZIP. Usa o mesmo conteúdo para o instalador. Confere os recibos e grava os inventários de fontes, da pasta portátil e dos módulos congelados. Um diretório interrompido não serve como resultado.

### Homologação do lote efetivo

Confira o lote de `producao-pendente.json` e preserve os recibos internos. Extraia uma cópia do ZIP e valide abertura, funções e dados do usuário. Homologue o instalador com autorização específica, cubra instalação limpa, atualização, reparo, cancelamento e remoção segura, incluindo a preservação de dados e os fluxos de dependências opcionais. Registre os resultados para os hashes finais. Não altere a pasta de montagem durante os ensaios.

A pasta independente `$aceite` segue o mesmo formato de decisão, com `operation` igual a `accept-local-artifacts` e `binding` igual ao objeto integral de `producao-pendente.json`. Inclua `titular.md`, `portatil.md`, `instalador.md`, `validacao.md` e `fontes-publicas.md`. Confira por canal independente o SHA-256 desta segunda decisão em `$hashAceite`.

```powershell
& $python -I -B -X utf8 ..\tools\build_production.py verify --inputs $insumos --supply $fontes --decisions $decisao --approval-sha256 $hashDecisao --output $saida --acceptance $aceite --acceptance-sha256 $hashAceite
```

O verificador recalcula a composição, recibos, inventários e hashes e compara as duas decisões. O resultado continua local. Uma mudança nos insumos ou nas saídas invalida a correspondência. Publicação, assinatura e alterações de repositório ficam fora deste processo.
