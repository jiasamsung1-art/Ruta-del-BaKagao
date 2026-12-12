#!/usr/bin/env bash
# Descarga los baños públicos de Navarra desde OpenStreetMap (Overpass) a data.json
OUT="${1:-app/src/main/assets/www/data.json}"
Q='[out:json][timeout:120];area["ISO3166-2"="ES-NA"]->.a;(node["amenity"="toilets"](area.a);way["amenity"="toilets"](area.a);relation["amenity"="toilets"](area.a););out center tags;'
for url in https://overpass-api.de/api/interpreter https://overpass.private.coffee/api/interpreter https://maps.mail.ru/osm/tools/overpass/api/interpreter https://overpass.kumi.systems/api/interpreter; do
  for try in 1 2; do
    echo "Probando $url (intento $try)"
    if curl -sS -f --max-time 180 -A "BanosNavarra/1.1 (github.com/jiasamsung1-art/banos-navarra)" \
         --data-urlencode "data=$Q" "$url" -o /tmp/d.json; then
      n=$(python3 -c "import json;print(len(json.load(open('/tmp/d.json'))['elements']))" 2>/dev/null || echo 0)
      echo "Elementos: $n"
      if [ "$n" -gt 10 ]; then cp /tmp/d.json "$OUT"; echo "OK: $n baños guardados en $OUT"; exit 0; fi
    fi
    sleep 10
  done
done
echo "AVISO: no se pudieron descargar los datos"; echo '{"elements":[]}' > "$OUT"
