"""Descarga de OpenStreetMap, comunidad por comunidad, los baños públicos (data.json) y los pipicanes (dogs.json) de España."""
import json, os, sys, time, urllib.parse, urllib.request
DIR = "app/src/main/assets/www"
REGIONES = ["ES-AN","ES-AR","ES-AS","ES-IB","ES-CN","ES-CB","ES-CL","ES-CM","ES-CT","ES-EX",
            "ES-GA","ES-MD","ES-MC","ES-NC","ES-PV","ES-RI","ES-VC","ES-CE","ES-ML"]
SERVERS = ["https://overpass-api.de/api/interpreter","https://maps.mail.ru/osm/tools/overpass/api/interpreter",
           "https://overpass.private.coffee/api/interpreter"]
KEEP = {"name","description","wheelchair","toilets:wheelchair","changing_table","diaper","diaper:female","diaper:male",
        "changing_table:location","fee","charge","opening_hours","unisex","male","female","operator","location",
        "toilets:position","level","access","addr:street","addr:housenumber","brand","self_cleaning","toilets:self_cleaning",
        "leisure","amenity","barrier","fenced","drinking_water","lit","surface","dog","bench","waste_basket","vending"}
TIPOS = {
    "data.json": ('["amenity"="toilets"]',), 
    "dogs.json": ('["leisure"="dog_park"]', '["amenity"="dog_toilet"]'),
}
MINIMO = {"data.json": 1000, "dogs.json": 50}
UA = "RutaDelBaKagao/3.1 (github.com/jiasamsung1-art/Ruta-del-BaKagao)"

def query(code, filtros):
    partes = "".join(f'{t}{f}(area.a);' for f in filtros for t in ("node", "way", "relation"))
    q = f'[out:json][timeout:300];area["ISO3166-2"="{code}"]->.a;({partes});out center tags;'
    data = urllib.parse.urlencode({"data": q}).encode()
    for intento in range(4):
        url = SERVERS[intento % len(SERVERS)]
        try:
            req = urllib.request.Request(url, data=data, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=360) as r:
                return json.load(r)
        except Exception as e:
            print(f"  {code}: fallo en {url.split('/')[2]} ({e}); reintento", flush=True)
            time.sleep(20 + 10 * intento)
    return None

def descargar(fichero, filtros):
    out = os.path.join(DIR, fichero)
    rows, vistos, ts = [], set(), ""
    for code in REGIONES:
        d = query(code, filtros)
        if d is None:
            print(f"AVISO: no se pudo descargar {code} para {fichero}. Se mantienen los datos guardados.")
            return
        ts = d.get("osm3s", {}).get("timestamp_osm_base", ts)
        n = 0
        for e in d.get("elements", []):
            key = e["type"][0] + str(e["id"])
            lat = e.get("lat", e.get("center", {}).get("lat")); lon = e.get("lon", e.get("center", {}).get("lon"))
            t = e.get("tags", {})
            if key in vistos or lat is None or t.get("access") in ("private", "no"): continue
            vistos.add(key); n += 1
            rows.append([key, round(lat, 5), round(lon, 5), {k: v for k, v in t.items() if k in KEEP}])
        print(f"{fichero} {code}: {n}", flush=True)
        time.sleep(5)
    if len(rows) < MINIMO[fichero]:
        print(f"AVISO: muy pocos datos para {fichero} ({len(rows)}); se mantienen los guardados"); return
    json.dump({"t": ts, "e": rows}, open(out, "w"), ensure_ascii=False, separators=(",", ":"))
    print(f"OK: {len(rows)} elementos en {fichero}")

for fichero, filtros in TIPOS.items():
    descargar(fichero, filtros)
for fichero in TIPOS:
    p = os.path.join(DIR, fichero)
    if not os.path.exists(p):
        json.dump({"t": "", "e": []}, open(p, "w"))
        print(f"AVISO: {fichero} queda vacío")
