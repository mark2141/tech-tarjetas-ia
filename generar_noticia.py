#!/usr/bin/env python3
"""MarkTech · Noticias de inteligencia artificial — generador de imagen por noticia.

Entrada: una noticia en JSON (archivo, '-' para stdin, o texto JSON) o argumentos CLI.
Salida : un PNG de 1600x900 en salida/AAAA-MM-DD/<empresa>.png y su URL pública raw.

  python3 generar_noticia.py noticia.json
  echo '{"titular":"...","resumen":"...","empresa":"Google","fuente":"https://..."}' | python3 generar_noticia.py -
  python3 generar_noticia.py --titular "..." --resumen "..." --empresa OpenAI --fuente https://...
  Opciones: --publicar (sube a GitHub con publicar.sh), --json (salida en JSON), --fecha AAAA-MM-DD, --sin-gemini

La clave se lee SOLO de la variable de entorno GEMINI_API_KEY.
"""
import argparse, base64, io, json, os, re, subprocess, sys, textwrap, unicodedata, urllib.error, urllib.request
from datetime import date
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parent
W, H = 1600, 900
MODELO = os.environ.get("GEMINI_MODEL", "gemini-nano-banana-2.1")  # "Nano Banana 2.1" en la API
REPO = os.environ.get("MARKTECH_REPO", "mark2141/tech-tarjetas-ia")
RAMA = os.environ.get("MARKTECH_RAMA", "main")
NEGRO, AZUL, BLANCO, GRIS = (11, 15, 20), (10, 92, 255), (255, 255, 255), (160, 170, 185)  # MarkTech por defecto
FUENTE = RAIZ / "assets/fonts/Inter-Variable.ttf"

# Paletas por empresa. Colores en hex; ver README para fuentes y contrastes WCAG.
# Cada una: fondo (degradado), acento (etiqueta y raya), texto_acento, titular, resumen, tema, guia (prompt).
PALETAS = {
    "anthropic": {
        "fondo": "#141413", "acento": "#D97757", "texto_acento": "#141413",
        "titular": "#FAF9F5", "resumen": "#B0AEA5",
        "tema": "warm-cool contrast of fine geometric line art and glowing clay-terracotta nodes, thoughtful and precise",
        "guia": "dark warm slate background (#141413) with terracotta clay accents (#D97757), soft ivory (#FAF9F5) highlights and muted olive (#788C5D) or sky (#6A9BCC) glows",
    },
    "openai": {
        "fondo": "#000000", "acento": "#FFFFFF", "texto_acento": "#000000",
        "titular": "#FFFFFF", "resumen": "#A1A1A1",
        "tema": "abstract luminous neural network lattice with soft white and silver glow, strictly monochrome",
        "guia": "pure black background (#000000) with only white and soft silver highlights, monochrome, no color accents at all",
    },
    "gemini": {
        "fondo": "#131314", "acento": "#3186FF", "texto_acento": "#000000",
        "titular": "#FFFFFF", "resumen": "#E3E3E3",
        "tema": "flowing ribbons of light and sound waves, prismatic but dominated by Gemini spark blue",
        "guia": "dark Gemini canvas (#131314) with spark blue (#3186FF) as the dominant accent and subtle sparks of red (#FC413D), gold (#FBBC04) and green (#00B95C)",
    },
    "abierto": {
        "fondo": "#000000", "acento": "#FF6452", "texto_acento": "#000000",
        "titular": "#FFFFFF", "resumen": "#E8E0DC",
        "tema": "abstract open-source energy: radiating coral-red waveforms and geometric growth on deep black",
        "guia": "deep black background (#000000) with vivid coral-red accents (#FF6452) and warm orange highlights (#FF7038)",
    },
    "marktech": {
        "fondo": "#0B0F14", "acento": "#0A5CFF", "texto_acento": "#FFFFFF",
        "titular": "#FFFFFF", "resumen": "#A0AAB9",
        "tema": "abstract futuristic technology scene with glowing data streams",
        "guia": "near-black navy background (#0B0F14) with bright electric blue (#0A5CFF) accents and white highlights",
    },
}
# alias de "empresa" -> clave de PALETAS
_ALIAS = {
    "anthropic": "anthropic", "claude": "anthropic", "cloud": "anthropic",
    "openai": "openai", "chatgpt": "openai", "gpt": "openai",
    "google": "gemini", "gemini": "gemini", "bard": "gemini",
    "deepseek": "abierto", "minimax": "abierto", "mini-max": "abierto",
    "zhipu": "abierto", "glm": "abierto", "zhipu-glm": "abierto",
    "qwen": "abierto", "alibaba": "abierto", "abierto": "abierto",
    "mistral": "abierto", "llama": "abierto", "meta": "abierto",
    "huggingface": "abierto", "hugging-face": "abierto",
    "open-source": "abierto", "opensource": "abierto",
}


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))


def paleta_de(empresa):
    s = slug(empresa)
    if s in _ALIAS:
        return PALETAS[_ALIAS[s]]
    for k, v in _ALIAS.items():
        if s.startswith(k + "-") or s.endswith("-" + k):
            return PALETAS[v]
    return PALETAS["marktech"]


def fuente(peso, tam):
    f = ImageFont.truetype(str(FUENTE), tam)
    f.set_variation_by_name(peso)
    return f


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "noticia"


def prompt_imagen(n):
    p = paleta_de(n["empresa"])
    return (
        "Create a cinematic, high-end editorial illustration for an AI news post, 16:9. "
        f"Topic: {n['titular']}. Context: {n.get('resumen', '')}. "
        f"Visual motif: {p['tema']}. Style: {p['guia']}, clean modern tech aesthetic, depth, soft glow. "
        "Keep the left 55% of the frame darker and calmer (a headline will be overlaid there); put the main subject on the right. "
        "ABSOLUTELY NO text, letters, numbers, captions, watermarks or logos anywhere in the image."
    )


def generar_fondo(n):
    clave = os.environ.get("GEMINI_API_KEY")
    if not clave:
        sys.exit("Falta la variable de entorno GEMINI_API_KEY")
    cuerpo = {
        "contents": [{"parts": [{"text": prompt_imagen(n)}]}],
        "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": "16:9"}},
    }
    req = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{MODELO}:generateContent",
        json.dumps(cuerpo).encode(), {"x-goog-api-key": clave, "Content-Type": "application/json"})
    try:
        r = json.load(urllib.request.urlopen(req, timeout=180))
    except urllib.error.HTTPError as e:
        sys.exit(f"Gemini devolvió HTTP {e.code}: {e.read()[:300].decode(errors='replace')}")
    for p in r["candidates"][0]["content"]["parts"]:
        d = p.get("inlineData") or p.get("inline_data")
        if d:
            return Image.open(io.BytesIO(base64.b64decode(d["data"]))).convert("RGB")
    sys.exit("Gemini no devolvió imagen: " + json.dumps(r)[:300])


def fondo_local(paleta):
    fondo = hex_rgb(paleta["fondo"])
    acento = hex_rgb(paleta["acento"])
    img = Image.new("RGB", (W, H), fondo)
    d = ImageDraw.Draw(img)
    linea = tuple(int(fondo[i] + (acento[i] - fondo[i]) * 0.18) for i in range(3))
    for i in range(0, W, 80):
        d.line([(i, 0), (i - 300, H)], fill=linea, width=2)
    return img


def icono(tam):
    """Icono M con esquinas redondeadas y fondo transparente."""
    im = Image.open(RAIZ / "assets/marktech-icono.jpg").convert("RGB")
    caja = Image.eval(im.convert("L"), lambda v: 255 if v < 120 else 0).getbbox()
    im = im.crop(caja).resize((tam, tam), Image.LANCZOS).convert("RGBA")
    m = Image.new("L", (tam * 4, tam * 4), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, tam * 4 - 1, tam * 4 - 1], tam * 4 * 0.2, fill=255)
    im.putalpha(m.resize((tam, tam), Image.LANCZOS))
    return im


def ajustar(d, texto, tam_max, ancho, max_lineas=4):
    for tam in range(tam_max, 40, -4):
        f = fuente("ExtraBold", tam)
        n = max(8, int(ancho / (tam * 0.55)))
        lineas = textwrap.wrap(texto, n)
        while lineas and max(d.textlength(l, font=f) for l in lineas) > ancho:
            n -= 1
            lineas = textwrap.wrap(texto, n)
        if len(lineas) <= max_lineas:
            return f, lineas
    return f, lineas[:max_lineas]


def componer(fondo, n):
    pal = paleta_de(n["empresa"])
    fondo_c, acento = hex_rgb(pal["fondo"]), hex_rgb(pal["acento"])
    t_acento, t_tit, t_res = hex_rgb(pal["texto_acento"]), hex_rgb(pal["titular"]), hex_rgb(pal["resumen"])
    # recorte centrado a 16:9 y escala a 1600x900
    fw, fh = fondo.size
    r = W / H
    if fw / fh > r:
        nw = int(fh * r); fondo = fondo.crop(((fw - nw) // 2, 0, (fw - nw) // 2 + nw, fh))
    else:
        nh = int(fw / r); fondo = fondo.crop((0, (fh - nh) // 2, fw, (fh - nh) // 2 + nh))
    img = fondo.resize((W, H), Image.LANCZOS).convert("RGBA")
    # degradado oscuro (color de paleta) a la izquierda y abajo para legibilidad
    g = Image.new("L", (W, 1), 0)
    for x in range(W):
        g.putpixel((x, 0), int(235 * max(0, 1 - x / (W * 0.85)) ** 0.8))
    capa = Image.new("RGBA", (W, H), fondo_c + (0,)); capa.putalpha(g.resize((W, H)))
    img = Image.alpha_composite(img, capa)
    v = Image.new("L", (1, H), 0)
    for y in range(H):
        v.putpixel((0, y), int(200 * max(0, (y - H * 0.6) / (H * 0.4)) ** 1.3))
    capa = Image.new("RGBA", (W, H), fondo_c + (0,)); capa.putalpha(v.resize((W, H)))
    img = Image.alpha_composite(img, capa)
    d = ImageDraw.Draw(img)
    x0, ancho = 90, 960
    et = n["empresa"].upper()
    fe = fuente("Bold", 34)
    tw = d.textlength(et, font=fe)
    d.rounded_rectangle([x0, 110, x0 + tw + 48, 110 + 60], 30, fill=acento)
    d.text((x0 + 24, 140), et, font=fe, fill=t_acento, anchor="lm")
    f, lineas = ajustar(d, n["titular"], 76, ancho)
    y = 205
    for l in lineas:
        d.text((x0, y), l, font=f, fill=t_tit)
        y += int(f.size * 1.15)
    d.rectangle([x0, y + 14, x0 + 120, y + 20], fill=acento)
    if n.get("resumen"):
        fr = fuente("Medium", 34)
        yy = y + 46
        for l in textwrap.wrap(n["resumen"], 50)[:2]:
            d.text((x0, yy), l, font=fr, fill=t_res)
            yy += 46
    # marca MarkTech: el icono y el azul de "Tech" no cambian con la paleta de la noticia
    ic = icono(84)
    img.alpha_composite(ic, (x0, H - 84 - 56))
    d = ImageDraw.Draw(img)
    fm = fuente("ExtraBold", 40)
    d.text((x0 + 84 + 22, H - 56 - 84 + 8), "Mark", font=fm, fill=t_tit)
    wm = d.textlength("Mark", font=fm)
    d.text((x0 + 84 + 22 + wm, H - 56 - 84 + 8), "Tech", font=fm, fill=AZUL)
    d.text((x0 + 84 + 22, H - 56 - 84 + 58), "Noticias de inteligencia artificial", font=fuente("Medium", 24), fill=t_res)
    return img.convert("RGB")


def url_publica(ruta):
    try:
        rel = ruta.resolve().relative_to(RAIZ).as_posix()
    except ValueError:
        return None  # el PNG está fuera del repo; no hay URL raw
    return f"https://raw.githubusercontent.com/{REPO}/{RAMA}/{rel}"


def cargar_noticia(a):
    if a.noticia:
        txt = sys.stdin.read() if a.noticia == "-" else (Path(a.noticia).read_text() if Path(a.noticia).is_file() else a.noticia)
        n = json.loads(txt)
    else:
        n = {"titular": a.titular, "resumen": a.resumen, "empresa": a.empresa, "fuente": a.fuente}
    for k in ("titular", "empresa"):
        if not n.get(k):
            sys.exit(f"Falta el campo obligatorio '{k}'")
    return n


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("noticia", nargs="?", help="archivo JSON, '-' (stdin) o texto JSON")
    ap.add_argument("--titular"); ap.add_argument("--resumen", default=""); ap.add_argument("--empresa"); ap.add_argument("--fuente", default="")
    ap.add_argument("--fecha", default=date.today().isoformat())
    ap.add_argument("--publicar", action="store_true", help="sube el PNG a GitHub (publicar.sh)")
    ap.add_argument("--json", action="store_true", help="imprime el resultado como JSON")
    ap.add_argument("--sin-gemini", action="store_true", help="fondo local, sin llamar a la API")
    ap.add_argument("--salida", help="ruta del PNG (si se omite: salida/AAAA-MM-DD/<empresa>.png)")
    a = ap.parse_args()
    n = cargar_noticia(a)
    fondo = fondo_local(paleta_de(n['empresa'])) if a.sin_gemini else generar_fondo(n)
    img = componer(fondo, n)
    ruta = Path(a.salida).resolve() if a.salida else RAIZ / "salida" / a.fecha / f"{slug(n['empresa'])}.png"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    img.save(ruta, optimize=True)
    url = url_publica(ruta)
    if a.publicar:
        subprocess.run([str(RAIZ / "publicar.sh"), str(ruta)], check=True, stdout=sys.stderr)
    if a.json:
        print(json.dumps({"png": str(ruta), "url": url, "modelo": MODELO if not a.sin_gemini else None, "publicada": a.publicar, "fuente": n.get("fuente", "")}, ensure_ascii=False))
    else:
        print(f"PNG: {ruta}")
        if url:
            print(f"URL: {url}" + ("" if a.publicar else "  (activa tras publicar.sh / --publicar)"))


if __name__ == "__main__":
    main()
