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
from PIL import Image, ImageDraw, ImageFilter, ImageFont

RAIZ = Path(__file__).resolve().parent
W, H = 1600, 900
MODELO = os.environ.get("GEMINI_MODEL", "gemini-nano-banana-2.1")  # "Nano Banana 2.1" en la API
REPO = os.environ.get("MARKTECH_REPO", "mark2141/tech-tarjetas-ia")
RAMA = os.environ.get("MARKTECH_RAMA", "main")
NEGRO, AZUL, BLANCO, GRIS = (11, 15, 20), (10, 92, 255), (255, 255, 255), (160, 170, 185)
FUENTE = RAIZ / "assets/fonts/Inter-Variable.ttf"

TEMAS = {  # motivo visual por empresa (sin texto ni logos de terceros)
    "openai": "abstract luminous neural network lattice with soft white-blue glow",
    "google": "flowing ribbons of light and sound waves, prismatic but dominated by electric blue",
    "anthropic": "warm-cool contrast of fine geometric line art and glowing nodes, thoughtful and precise",
}


def fuente(peso, tam):
    f = ImageFont.truetype(str(FUENTE), tam)
    f.set_variation_by_name(peso)
    return f


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "noticia"


def prompt_imagen(n):
    tema = TEMAS.get(slug(n["empresa"]), "abstract futuristic technology scene with glowing data streams")
    return (
        "Create a cinematic, high-end editorial illustration for an AI news post, 16:9. "
        f"Topic: {n['titular']}. Context: {n.get('resumen', '')}. "
        f"Visual motif: {tema}. Style: dark, near-black navy background (#0B0F14) with bright electric blue (#0A5CFF) "
        "accents and white highlights, clean modern tech aesthetic, depth, soft glow. "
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


def fondo_local():
    img = Image.new("RGB", (W, H), NEGRO)
    d = ImageDraw.Draw(img)
    for i in range(0, W, 80):
        d.line([(i, 0), (i - 300, H)], fill=(16, 24, 38), width=2)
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
    # recorte centrado a 16:9 y escala a 1600x900
    fw, fh = fondo.size
    r = W / H
    if fw / fh > r:
        nw = int(fh * r); fondo = fondo.crop(((fw - nw) // 2, 0, (fw - nw) // 2 + nw, fh))
    else:
        nh = int(fw / r); fondo = fondo.crop((0, (fh - nh) // 2, fw, (fh - nh) // 2 + nh))
    img = fondo.resize((W, H), Image.LANCZOS).convert("RGBA")
    # degradado oscuro a la izquierda y abajo para legibilidad
    g = Image.new("L", (W, 1), 0)
    for x in range(W):
        g.putpixel((x, 0), int(235 * max(0, 1 - x / (W * 0.85)) ** 0.8))
    capa = Image.new("RGBA", (W, H), NEGRO + (0,)); capa.putalpha(g.resize((W, H)))
    img = Image.alpha_composite(img, capa)
    v = Image.new("L", (1, H), 0)
    for y in range(H):
        v.putpixel((0, y), int(200 * max(0, (y - H * 0.6) / (H * 0.4)) ** 1.3))
    capa = Image.new("RGBA", (W, H), NEGRO + (0,)); capa.putalpha(v.resize((W, H)))
    img = Image.alpha_composite(img, capa)
    d = ImageDraw.Draw(img)
    x0, ancho = 90, 960
    # etiqueta de empresa
    et = n["empresa"].upper()
    fe = fuente("Bold", 34)
    tw = d.textlength(et, font=fe)
    d.rounded_rectangle([x0, 110, x0 + tw + 48, 110 + 60], 30, fill=AZUL)
    d.text((x0 + 24, 140), et, font=fe, fill=BLANCO, anchor="lm")
    # titular
    f, lineas = ajustar(d, n["titular"], 76, ancho)
    y = 205
    for l in lineas:
        d.text((x0, y), l, font=f, fill=BLANCO)
        y += int(f.size * 1.15)
    d.rectangle([x0, y + 14, x0 + 120, y + 20], fill=AZUL)
    # resumen
    if n.get("resumen"):
        fr = fuente("Medium", 34)
        yy = y + 46
        for l in textwrap.wrap(n["resumen"], 50)[:2]:
            d.text((x0, yy), l, font=fr, fill=(205, 212, 224))
            yy += 46
    # marca: icono pequeño + MarkTech en la esquina inferior izquierda; sitio/fuente a la derecha
    ic = icono(84)
    img.alpha_composite(ic, (x0, H - 84 - 56))
    d = ImageDraw.Draw(img)
    fm = fuente("ExtraBold", 40)
    d.text((x0 + 84 + 22, H - 56 - 84 + 8), "Mark", font=fm, fill=BLANCO)
    wm = d.textlength("Mark", font=fm)
    d.text((x0 + 84 + 22 + wm, H - 56 - 84 + 8), "Tech", font=fm, fill=AZUL)
    d.text((x0 + 84 + 22, H - 56 - 84 + 58), "Noticias de inteligencia artificial", font=fuente("Medium", 24), fill=GRIS)
    return img.convert("RGB")


def url_publica(ruta):
    rel = ruta.relative_to(RAIZ).as_posix()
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
    a = ap.parse_args()
    n = cargar_noticia(a)
    fondo = fondo_local() if a.sin_gemini else generar_fondo(n)
    img = componer(fondo, n)
    ruta = RAIZ / "salida" / a.fecha / f"{slug(n['empresa'])}.png"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    img.save(ruta, optimize=True)
    url = url_publica(ruta)
    if a.publicar:
        subprocess.run([str(RAIZ / "publicar.sh"), str(ruta)], check=True, stdout=sys.stderr)
    if a.json:
        print(json.dumps({"png": str(ruta), "url": url, "modelo": MODELO if not a.sin_gemini else None, "publicada": a.publicar, "fuente": n.get("fuente", "")}, ensure_ascii=False))
    else:
        print(f"PNG: {ruta}\nURL: {url}" + ("" if a.publicar else "  (activa tras publicar.sh / --publicar)"))


if __name__ == "__main__":
    main()
