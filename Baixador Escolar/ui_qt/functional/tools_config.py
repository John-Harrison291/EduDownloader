"""Contratos de apresentação compartilhados pelo catálogo e pelos formulários."""

from dataclasses import dataclass

from mp3_quality import DEFAULT_MP3_QUALITY, MP3_QUALITY_OPTIONS
from settings import PDF_PREFERENCE_CHOICES


@dataclass(frozen=True)
class Tool:
    title: str
    description: str
    symbol: str
    source: str
    suffixes: tuple[str, ...]
    output_suffix: str
    command: str
    help_title: str
    help: str


PDF = (".pdf",)
IMAGE = (".jpg", ".jpeg", ".png")
TOOLS = {
    "pdf_word": Tool(
        "PDF para Word",
        "Converta um PDF em arquivo do Word.",
        "document",
        "Selecionar PDF",
        PDF,
        ".docx",
        "Converter para Word",
        "Antes de converter",
        "O texto é extraído ou reconhecido neste computador. Algumas partes podem ficar como imagem para preservar os detalhes. Revise o resultado no Word.",
    ),
    "merge": Tool(
        "Juntar PDFs",
        "Reúna vários PDFs em um único arquivo.",
        "copies",
        "Adicionar PDFs",
        PDF,
        ".pdf",
        "Juntar PDFs",
        "Ordem dos documentos",
        "O novo PDF seguirá a ordem da lista. Selecione um documento para conferir sua primeira página.",
    ),
    "extract": Tool(
        "Extrair páginas",
        "Salve somente as páginas desejadas.",
        "document",
        "Selecionar PDF",
        PDF,
        ".pdf",
        "Extrair páginas",
        "Seleção de páginas",
        "Use vírgulas e intervalos. Por exemplo, 2,2,1 repete a segunda página e coloca a primeira no final.",
    ),
    "documents_pdf": Tool(
        "Documentos para PDF",
        "Converta textos, apresentações e planilhas.",
        "document",
        "Selecionar documento",
        (".docx", ".odt", ".txt", ".rtf", ".odp", ".pptx", ".ods", ".xlsx"),
        ".pdf",
        "Converter para PDF",
        "Conversor de documentos",
        "TXT gera texto selecionável. DOCX, ODT, RTF simples, PPTX, ODP, XLSX e ODS usam o LibreOffice local. Confira a área de impressão das planilhas.",
    ),
    "organize": Tool(
        "Organizar PDF",
        "Reordene, gire, duplique ou exclua páginas.",
        "copies",
        "Adicionar PDFs",
        PDF,
        ".pdf",
        "Salvar novo PDF",
        "Sobre o novo arquivo",
        "A ordem das miniaturas será a ordem do PDF. Marcadores, estrutura de leitura e metadados globais não são transferidos. As páginas podem manter informações privadas. Documentos com links, anotações, formulários ou assinaturas não são aceitos.",
    ),
    "compress": Tool(
        "Comprimir PDF",
        "Reduza o tamanho sem perder nitidez.",
        "document",
        "Selecionar PDF",
        PDF,
        ".pdf",
        "Comprimir PDF",
        "Compressão sem perdas",
        "O texto e as imagens mantêm a qualidade original. Se a economia for pequena, nenhum arquivo será criado.",
    ),
    "images_pdf": Tool(
        "Imagens para PDF",
        "Organize imagens em folhas prontas para imprimir.",
        "image",
        "Adicionar imagens",
        IMAGE,
        ".pdf",
        "Gerar PDF",
        "Prévia da folha",
        "A prévia acompanha a ordem, a rotação e o tamanho do papel escolhido.",
    ),
    "pdf_images": Tool(
        "PDF para imagens",
        "Salve páginas como JPG ou PNG.",
        "tools",
        "Selecionar PDF",
        PDF,
        "",
        "Exportar imagens",
        "Páginas exportadas",
        "Cada página produz uma imagem. A qualidade padrão usa 150 DPI e a alta usa 300 DPI.",
    ),
    "poster": Tool(
        "Criar pôster ou painel",
        "Divida uma imagem ou página PDF em folhas para montar.",
        "poster",
        "Selecionar imagem ou PDF",
        IMAGE + PDF,
        ".pdf",
        "Criar pôster",
        "Prévia do painel",
        "Arraste a arte ou use as setas. Use + e − para ajustar o tamanho. Amarelo indica sobreposição. Imprima em tamanho real (100%). Confira as margens da impressora. O recorte é visual. A arte completa pode ser recuperada do PDF.",
    ),
    "audio": Tool(
        "Extrair áudio de vídeo",
        "Transforme um vídeo completo ou um trecho em MP3.",
        "audio",
        "Selecionar vídeo",
        (".mp4", ".m4v", ".mov", ".mkv", ".webm", ".avi"),
        ".mp3",
        "Extrair áudio",
        "Sobre a extração",
        "Escolha o vídeo inteiro ou informe o início e o fim do trecho em MM:SS ou HH:MM:SS.",
    ),
}
GROUPS = (
    (
        "PDF e documentos",
        ("pdf_word", "merge", "extract", "documents_pdf", "organize", "compress"),
    ),
    ("Imagens e impressão", ("images_pdf", "pdf_images", "poster")),
    ("Áudio e vídeo", ("audio",)),
)
OPTION_LABELS = {
    "images_paper": "Papel",
    "images_orientation": "Orientação",
    "images_margin": "Margem",
    "images_per_page": "Imagens por folha",
    "pdf_images_format": "Formato",
    "pdf_images_quality": "Qualidade",
    "poster_paper": "Papel",
    "poster_orientation": "Orientação",
    "poster_grid": "Grade de folhas",
    "poster_overlap": "Sobreposição",
}
OPTIONS = PDF_PREFERENCE_CHOICES
QUALITIES = tuple(item.display_label for item in MP3_QUALITY_OPTIONS)
DEFAULT_QUALITY = DEFAULT_MP3_QUALITY.display_label
