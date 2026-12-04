#!/bin/bash
# Uso: ./publicar.sh salida/AAAA-MM-DD/empresa.png
# Hace commit + push del PNG al repo y muestra su URL raw pública (la que usa Buffer).
# Requiere GITHUB_TARJETAS_TOKEN (o `gh auth login`). NO publica nada en X ni en Buffer.
set -e
cd "$(dirname "$(realpath "$0")")"
SRC="$(realpath "$1")"; REL="${SRC#$PWD/}"
[[ "$REL" == salida/* ]] || { echo "La imagen debe estar dentro de salida/" >&2; exit 1; }
TOKEN="${GITHUB_TARJETAS_TOKEN:-$(gh auth token 2>/dev/null || true)}"
[ -n "$TOKEN" ] || { echo "Falta GITHUB_TARJETAS_TOKEN (o gh auth login)" >&2; exit 1; }
REPO="${MARKTECH_REPO:-mark2141/tech-tarjetas-ia}"; RAMA="${MARKTECH_RAMA:-main}"
AUTH="Authorization: Basic $(printf 'x-access-token:%s' "$TOKEN" | base64 -w0)"
git add -f "$REL"
git diff --cached --quiet -- "$REL" || git commit -q -m "Imagen $REL" -- "$REL"
git -c http.extraHeader="$AUTH" push -q "https://github.com/$REPO.git" "HEAD:$RAMA"
URL="https://raw.githubusercontent.com/$REPO/$RAMA/$REL"
for i in $(seq 1 12); do
  CT=$(curl -s -o /dev/null -w '%{http_code} %{content_type}' "$URL")
  [[ "$CT" == 200* ]] && break; sleep 5
done
echo "$URL ($CT)"
