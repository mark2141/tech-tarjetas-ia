# MarkTech · Noticias de inteligencia artificial — tarjetas

Genera **una imagen 1600×900 por noticia** para la cuenta de X @holdcloudG21 (MarkTech).
Fondo creado con Gemini (modelo `gemini-nano-banana-2.1`, "Nano Banana 2.1") + marca MarkTech y titular superpuestos con Pillow. La paleta de la tarjeta (etiqueta, raya, textos y guía del fondo) cambia según la empresa de la noticia. El icono de MarkTech y el azul `#0A5CFF` de «Tech» no cambian.

## Uso
```bash
pip install -r requirements.txt
export GEMINI_API_KEY=...        # nunca se guarda en git
python3 generar_noticia.py noticia_ejemplo.json          # imprime PNG: <ruta> y URL: <raw>
python3 generar_noticia.py noticia.json --json           # salida JSON {png, url, modelo, ...}
echo '{"titular":"...","empresa":"OpenAI"}' | python3 generar_noticia.py -
python3 generar_noticia.py noticia.json --publicar       # además sube el PNG con publicar.sh
python3 generar_noticia.py noticia.json --salida /tmp/x.png
```
Noticia: `{"titular", "resumen", "empresa", "fuente"}`. Salida: `salida/AAAA-MM-DD/<empresa>.png` (o `--salida`).
URL pública: `https://raw.githubusercontent.com/mark2141/tech-tarjetas-ia/main/salida/AAAA-MM-DD/<empresa>.png`
(`publicar.sh` usa `GITHUB_TARJETAS_TOKEN` o `gh auth`). Nada publica en X ni en Buffer: eso lo hace Buffer aparte.

Variables opcionales: `GEMINI_MODEL`, `MARKTECH_REPO`, `MARKTECH_RAMA`.
La versión anterior (El Momio, fútbol) está en la rama/etiqueta `elmomio-legacy` / `elmomio-legacy-v1`.

## Paletas por empresa

Los contrastes siguen [WCAG 2](https://www.w3.org/TR/WCAG21/#contrast-minimum): 4,5:1 para texto normal (AA) y 3:1 para texto grande (la etiqueta de empresa es texto grande). El titular y el resumen van sobre el fondo oscuro; el texto de la etiqueta, sobre el acento.

### Anthropic / Claude
Fuente: la skill oficial de marca de Anthropic, [skills/brand-guidelines](https://github.com/anthropics/skills/blob/main/skills/brand-guidelines/SKILL.md).

| Rol | Color | Hex |
|---|---|---|
| Fondo | Slate | `#141413` |
| Acento (etiqueta y raya) | Clay | `#D97757` |
| Texto sobre el acento | Slate | `#141413` |
| Titular | Ivory | `#FAF9F5` |
| Resumen | Mid gray | `#B0AEA5` |

Contraste: ivory sobre slate 17,50:1 (AAA); mid gray sobre slate 8,29:1 (AAA); slate sobre clay 5,90:1 (AA). El blanco sobre clay solo llega a 3,12:1 (AA en texto grande), por eso la etiqueta usa slate.

### OpenAI
Fuente: las [Design Guidelines](https://openai.com/brand/) de OpenAI. La marca oficial del logo es solo negro `#000000` y blanco `#FFFFFF` (el wordmark y el Blossom no llevan color). El verde `#10A37F` se asocia a la interfaz de ChatGPT, no a la guía oficial, y no se usa aquí.

| Rol | Color | Hex |
|---|---|---|
| Fondo | Negro | `#000000` |
| Acento (etiqueta y raya) | Blanco | `#FFFFFF` |
| Texto sobre el acento | Negro | `#000000` |
| Titular | Blanco | `#FFFFFF` |
| Resumen | Gris | `#A1A1A1` |

Contraste: blanco sobre negro 21:1 (AAA); `#A1A1A1` sobre negro 8,13:1 (AAA); negro sobre la etiqueta blanca 21:1 (AAA).

### Google / Gemini
Google no publica un PDF de paleta de Gemini. Los valores salen del spark de 2025 y de los tokens CSS de la app (`--gem-sys-color--*`), documentados en [brands.md (lectura del CSS y del SVG, 16 nov 2026)](https://brands.nickharty.com/gemini) y [BrandPalettes (SVG del logo)](https://brandpalettes.com/google-gemini-logo-colors/). El lenguaje visual está descrito en [Gemini AI Visual Design](https://design.google/library/gemini-ai-visual-design) de Google Design.

| Rol | Color | Hex |
|---|---|---|
| Fondo | Surface oscura de Gemini | `#131314` |
| Acento (etiqueta y raya) | Spark blue | `#3186FF` |
| Texto sobre el acento | Negro | `#000000` |
| Titular | Blanco | `#FFFFFF` |
| Resumen | On-surface | `#E3E3E3` |

Acentos del spark que solo guían el fondo (no el texto): rojo `#FC413D`, oro `#FBBC04`, verde `#00B95C`. Contraste: blanco sobre `#131314` 18,57:1 (AAA); `#E3E3E3` sobre `#131314` 14,47:1 (AAA); negro sobre spark blue 5,98:1 (AA). El blanco sobre `#3186FF` solo llega a 3,51:1, por eso la etiqueta va en negro.

### Modelos abiertos (DeepSeek, MiniMax, GLM, Qwen, etc.)
Una sola paleta compartida, activada por `empresa` igual a DeepSeek, MiniMax, Zhipu/GLM, Qwen, Alibaba, Mistral, Llama, Meta, Hugging Face, «abierto» y similares.

Se comparó el azul oficial de DeepSeek `#4D6BFE` (logo, [Wikidata / sRGB del SVG](https://www.wikidata.org/wiki/Q131983933); también [Brandfetch](https://brandfetch.com/deepseek.com)) con los colores oficiales de MiniMax: el sólido `#FF6452` y el degradado `#FF3763`–`#FF7038`, según el [Brand Book de MiniMax](https://www.minimax.io/brand-vi) ([PDF](https://file.cdn.minimax.io/public/brand-vi/20260914/MiniMax_Brand_Book.pdf)).

Contrastes calculados (WCAG 2) para el uso real en la tarjeta:

| Combinación | Ratio | Nivel |
|---|---|---|
| DeepSeek: blanco sobre fondo `#212327` (titular) | 15,74:1 | AAA |
| DeepSeek: blanco sobre acento `#4D6BFE` (etiqueta) | 4,33:1 | solo AA en texto grande; no llega a 4,5:1 |
| DeepSeek: negro sobre acento `#4D6BFE` (etiqueta) | 4,85:1 | AA |
| MiniMax: blanco sobre fondo `#000000` (titular) | 21,00:1 | AAA |
| MiniMax: blanco sobre acento `#FF6452` (etiqueta) | 2,92:1 | no cumple |
| MiniMax: negro sobre acento `#FF6452` (etiqueta) | 7,20:1 | AAA |
| MiniMax: negro sobre `#FF3763` (etiqueta) | 5,98:1 | AA |

**Decisión: paleta de MiniMax** (`#000000` / `#FF6452` / `#FFFFFF`, etiqueta en negro). El titular queda más contrastado (21:1 frente a 15,74:1) y la etiqueta pasa de AA (4,85:1) a AAA (7,20:1). El blanco sobre el azul de DeepSeek no llega al umbral de 4,5:1.

| Rol | Color | Hex |
|---|---|---|
| Fondo | Negro | `#000000` |
| Acento (etiqueta y raya) | Sólido MiniMax | `#FF6452` |
| Texto sobre el acento | Negro | `#000000` |
| Titular | Blanco | `#FFFFFF` |
| Resumen | Cálido claro | `#E8E0DC` |

### Otras empresas
Si `empresa` no coincide con ningún alias, se usa la paleta de MarkTech: fondo `#0B0F14`, acento `#0A5CFF`, textos en blanco y gris `#A0AAB9`.
