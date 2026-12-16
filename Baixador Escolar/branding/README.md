# Logotipo do EduDownloader

O original aprovado é `edudownloader-logo-original.png`. Preserve o PNG, seus metadados de origem e as verificações de tamanho e SHA-256. A interface usa o arquivo de `_internal/branding/` e recorta o símbolo em memória na área `(300, 185, 950, 835)`. O gerador do instalador também usa esse recorte nas imagens do assistente.

O arquivo `edudownloader-symbol.ico` deriva do mesmo recorte e contém as resoluções de 16, 24, 32, 48, 64, 128 e 256 px. O [PyInstaller](../EduDownloader.spec) usa o ICO como ícone do executável do aplicativo. O [Inno Setup](../installer/community.iss) usa o mesmo arquivo em `SetupIconFile` para o ícone do instalador.
