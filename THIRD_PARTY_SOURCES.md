# Fontes e avisos de terceiros

Os arquivos de fontes da versão 3.0.0 permanecem disponíveis para as respectivas versões históricas. Os hashes da tabela histórica se aplicam somente à composição 3.0.0. Compare os hashes antes de usar as cópias. Os nomes dos arquivos preservam a identificação de origem. [Histórico da versão 3.0.0](https://github.com/John-Harrison291/EduDownloader/tree/v3.0.0).

| Arquivo de fontes | Bytes | SHA-256 |
| --- | ---: | --- |
| [EduDownloader-ThirdParty-Source-Deno-2.9.5-COMPLETE.zip](https://github.com/John-Harrison291/EduDownloader/releases/download/v3.0.0/EduDownloader-ThirdParty-Source-Deno-2.9.5-COMPLETE.zip) | 268052753 | `c0a2b121b96af8e52de6a01e31dbd5711948f19b3550e57db4c27a5f558a54c8` |
| [EduDownloader-ThirdParty-Source-FFmpeg-BtbN-autobuild-2026-08-25-13-06-COMPLETE-CANDIDATE.zip](https://github.com/John-Harrison291/EduDownloader/releases/download/v3.0.0/EduDownloader-ThirdParty-Source-FFmpeg-BtbN-autobuild-2026-08-25-13-06-COMPLETE-CANDIDATE.zip) | 646861654 | `dd7dbbe3baca3b164d73cc6c09c2200967c77e7fa25fcbaa88a1e67eaf58870e` |
| [EduDownloader-ThirdParty-Source-yt-dlp-2026.08.19.zip](https://github.com/John-Harrison291/EduDownloader/releases/download/v3.0.0/EduDownloader-ThirdParty-Source-yt-dlp-2026.08.19.zip) | 155871040 | `38898ad6003147ef3eec3bd4ea035f379549b17f2ff05262a9b983f2bfeac3fc` |

| Executável | Versão | SHA-256 |
| --- | --- | --- |
| deno.exe | 2.9.5 | `98f8c2a2d470e4ccb04c935c86ff8050817d877762aec5eaeeb9e409ccb3b9fd` |
| ffmpeg.exe | BtbN n8.1.2-44-g7c533d0f86-20260825 | `88f0453c46dbf83d3da583a3ececcba6f2b82169c89a9b4254c481267e7135f8` |
| ffprobe.exe | BtbN n8.1.2-44-g7c533d0f86-20260825 | `07a26215e0c482407412eeba88fd169caa97c8cbcd0c567cf9c6cfba6f2843c7` |
| yt-dlp.exe | 2026.08.19 | `66674953fe251b89f4d08c5f0e35e0728679bd67ab3d7d05c0562af101dd3e7a` |

## Composição 3.1.0 para Windows x64

A tabela abaixo identifica os arquivos de fontes pela versão e pelo conteúdo. Consulte os [anexos da versão 3.1.0](https://github.com/John-Harrison291/EduDownloader/releases/tag/v3.1.0) para obter os acervos dessa versão. Os links históricos referem-se apenas à versão 3.0.0. Confira os materiais do lançamento usado antes de reconstruir.

| Componente | Acervo | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| Qt, PySide6 e Shiboken | `EduDownloader-ThirdParty-Source-Qt-6.12.1-CVE-2026-124650.zip` | 86958130 | `f612396724cd126344f4d3639150aee7be00e116f3d2189a12ea27062ee763f4` |
| Deno | `EduDownloader-ThirdParty-Source-Deno-2.9.5-COMPLETE.zip` | 268052753 | `c0a2b121b96af8e52de6a01e31dbd5711948f19b3550e57db4c27a5f558a54c8` |
| FFmpeg/FFprobe BtbN | `EduDownloader-ThirdParty-Source-FFmpeg-BtbN-8.1.4-41-shared.zip` | 709838750 | `ef0f2da9ad3ee091f10f24e40f5dbba2c3386af8deaa4d27c209df7d2c9e7887` |
| GnuPG/MSYS | `EduDownloader-ThirdParty-Source-GnuPG-MSYS-2.4.9.zip` | 175022390 | `f4ff23e85dde5e8627f5a0bb332257dfa096d446ed8de647909acb5f9d4a07e9` |
| yt-dlp | `EduDownloader-ThirdParty-Source-yt-dlp-2026.12.12.zip` | 222801191 | `d7ecf4aeeaf59f3185b7f9e8c4d52a59005c559b803ef0048aa518498c86a3e8` |

O código do EduDownloader usa a [licença MIT](LICENSE). As dependências conservam seus termos, créditos e avisos.

- O [yt-dlp 2026.12.12](https://github.com/yt-dlp/yt-dlp/releases/tag/2026.12.12) combinado usa GPLv3 ou posterior. A [correspondência das fontes](Baixador%20Escolar/Licencas/yt-dlp/SOURCE_CORRESPONDENCE.md) identifica a compilação distribuída. Uma atualização escolhida pelo usuário pode ter outras versões e outros avisos.
- O [leitor de assinaturas](Baixador%20Escolar/Licencas/YT_VERIFIER_NOTICES.txt) inclui GnuPG 2.4.9 e as bibliotecas MSYS necessárias. O acervo inclui fontes e receitas dos pacotes.
- O Deno 2.9.5 inclui componentes MIT e de outras licenças. O acervo permanece o mesmo da tabela histórica.
- O [FFmpeg e o FFprobe 8.1.4](Baixador%20Escolar/Licencas/FFMPEG_BTBN_NOTICE.txt) usam a variante compartilhada LGPL do BtbN, revisão +41, com sete DLLs em `Midia`. Consulte `RECONSTRUCAO.md` no acervo para compilar, religar e testar uma cópia modificada. As dependências ligadas estaticamente têm receitas próprias. A troca de arquivos altera as identidades de segurança da distribuição.
- O [Qt, PySide6 e Shiboken](Baixador%20Escolar/Licencas/Qt/AVISOS.txt) são bibliotecas compartilhadas. A compilação do Qt 6.12.1 usa a [correção oficial CVE-2026-124650](https://download.qt.io/official_releases/qt/6.12/CVE-2026-124650-qtbase-6.12.diff). O acervo inclui fontes, correção, receita, opções e inventário da compilação. Os avisos de origem do wheel incluem também o renderizador opengl32sw.dll, excluído da composição de distribuição. Uma cópia de estudo pode substituir bibliotecas compatíveis e depurar as modificações.

Consulte também o [índice de avisos](Baixador%20Escolar/Licencas/THIRD_PARTY_NOTICES.txt), o [manifesto OCR](Baixador%20Escolar/ocr_community_sources.json), as licenças de `Componentes/OCR/Licenses` no pacote e as [instruções de compilação](Baixador%20Escolar/docs/COMPILACAO.md).
