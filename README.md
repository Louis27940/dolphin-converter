# Dolphin Converter

Convertisseur de fichiers universel, 100 % local et natif pour KDE Plasma (Dolphin) utilisant l'API KIO Service Menus.

## Fonctionnalites

- Selection multiple de fichiers (%F) avec parallelisme borne.
- Menus contextuels adaptes par famille de fichiers (Images, Audio/Video, Documents).
- Remplacement propre de l'extension d'origine et gestion des doublons (`nom_1.ext`).
- Notifications natives KDE Plasma au demarrage et a l'achevement.
- Moteur d'orchestration Python 3 sans aucune dependance pip.

## Formats pris en charge

- **Images** :
  - Entrees : `jpg`, `jpeg`, `png`, `webp`, `avif`, `jxl`, `heic`, `heif`, `bmp`, `tiff`, `tif`, `svg`, `gif`, `ico`, `psd`, `tga`, `qoi`, `jp2`
  - Sorties : `webp`, `png`, `jpg`, `jpeg`, `avif`, `jxl`, `heic`, `bmp`, `tiff`, `gif`, `ico`, `qoi`
- **Audio / Video** :
  - Video : `mp4`, `mkv`, `webm`, `mov`, `gif` (entrees : `mp4`, `mkv`, `webm`, `avi`, `mov`, `flv`, `wmv`, `m4v`, `ts`, `ogv`, `3gp`, `mpg`, `mpeg`, `m2ts`)
  - Audio : `mp3`, `aac`, `m4a`, `opus`, `flac`, `wav`, `ogg` (entrees : video ci-dessus + `mp3`, `aac`, `flac`, `wav`, `ogg`, `m4a`, `opus`, `wma`, `aiff`, `aif`, `alac`, `amr`)
- **Documents** :
  - PDF vers images : `png`, `jpg`, `jpeg`, `tiff`
  - Bureautique vers PDF : `docx`, `doc`, `odt`, `rtf`, `txt`, `md`, `html`, `htm`, `xlsx`, `xls`, `ods`, `pptx`, `ppt`, `odp`, `csv`, `epub`, `rst`, `org`, `tex`
  - Conversions texte/markup (Pandoc) : `md`, `docx`, `html`, `odt`, `epub`, `rtf`, `txt`

## Prerequis

- `python` (>= 3.10)
- `ffmpeg`
- `imagemagick`
- `poppler` (`pdftoppm`)
- `libnotify` (`notify-send`)

Optionnel (installez uniquement selon les formats souhaites) :
- `libjxl` (pour la conversion depuis/vers JPEG XL `.jxl`)
- `libheif` (pour la conversion depuis/vers AVIF et HEIC/HEIF)
- `libreoffice-fresh` ou `openoffice-bin` (pour documents Word/Excel/PowerPoint/LibreOffice vers PDF)
- `pandoc-cli` (pour conversions Markdown, DOCX, ODT, HTML, EPUB, RTF, TXT)
- `typst` (moteur PDF rapide pour Pandoc)

## Installation rapide (Espace utilisateur)

```bash
./install.fish
```
ou
```bash
make user-install
```

## Utilisation CLI directe

```bash
dolphin-convert --format webp photo1.jpg photo2.png
dolphin-convert --format mp3 video.mp4
dolphin-convert --format png document.pdf
```

## Tests

```bash
make test
```

## Workflow de Contribution

Le projet suit un flux Git structure :

1. Creer une branche de fonctionnalite (`feat/...`) ou de correction (`fix/...`) depuis `develop`.
2. Ouvrir une Pull Request vers la branche `develop`.
3. Apres revue, tests et validation sur `develop`, ouvrir une Pull Request de `develop` vers `main`.
4. La branche `main` est protegee : tout changement passe obligatoirement par une PR validee.

## Licence

Ce projet est distribue sous licence MIT. Consultez le fichier [LICENSE](LICENSE) pour plus de details.
