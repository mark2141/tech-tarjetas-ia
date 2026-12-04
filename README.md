# MarkTech · Noticias de inteligencia artificial — tarjetas

Genera **una imagen 1600×900 por noticia** para la cuenta de X @holdcloudG21 (MarkTech).
Fondo creado con Gemini (modelo `gemini-nano-banana-2.1`, "Nano Banana 2.1") + marca MarkTech y titular superpuestos con Pillow.

## Uso
```bash
pip install -r requirements.txt
export GEMINI_API_KEY=...        # nunca se guarda en git
python3 generar_noticia.py noticia_ejemplo.json          # imprime PNG: <ruta> y URL: <raw>
python3 generar_noticia.py noticia.json --json           # salida JSON {png, url, modelo, ...}
echo '{"titular":"...","empresa":"OpenAI"}' | python3 generar_noticia.py -
python3 generar_noticia.py noticia.json --publicar       # además sube el PNG con publicar.sh
```
Noticia: `{"titular", "resumen", "empresa", "fuente"}`. Salida: `salida/AAAA-MM-DD/<empresa>.png`.
URL pública: `https://raw.githubusercontent.com/mark2141/tech-tarjetas-ia/main/salida/AAAA-MM-DD/<empresa>.png`
(`publicar.sh` usa `GITHUB_TARJETAS_TOKEN` o `gh auth`). Nada publica en X ni en Buffer: eso lo hace Buffer aparte.

Variables opcionales: `GEMINI_MODEL`, `MARKTECH_REPO`, `MARKTECH_RAMA`.
La versión anterior (El Momio, fútbol) está en la rama/etiqueta `elmomio-legacy` / `elmomio-legacy-v1`.
