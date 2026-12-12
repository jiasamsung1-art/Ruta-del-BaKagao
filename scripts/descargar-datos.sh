#!/usr/bin/env bash
# Descarga los baños públicos de España desde OpenStreetMap (Overpass) y los guarda compactados en data.json
set -u
OUT="${1:-app/src/main/assets/www/data.json}"
Q='[out:json][timeout:600][maxsize:1073741824];area["ISO3166-1"="ES"][admin_level=2]->.a;(node["amenity"="toilets"](area.a);way["amenity"="toilets"](area.a);relation["amenity"="toilets"](area.a););out center tags;'
for url in https://overpass-api.de/api/interpreter https://overpass.private.coffee/api/interpreter https://maps.mail.ru/osm/tools/overpass/api/interpreter; do
  for try in 1 2 3; do
    echo "Probando $url (intento $try)"
    if curl -sS -f --max-time 900 -A "BanosEspana/2.0 (github.com/jiasamsung1-art/banos-navarra)" \
         --data-urlencode "data=$Q" "$url" -o /tmp/d.json; then
      if python3 scripts/compactar.py /tmp/d.json "$OUT"; then exit 0; fi
    fi
    sleep 30
  done
done
echo "ERROR: no se pudieron descargar los datos"; exit 1
