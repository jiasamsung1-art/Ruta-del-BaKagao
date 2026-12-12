"""Descarga los baños públicos de España desde OpenStreetMap, comunidad por comunidad, y los compacta en data.json."""
import json, os, sys, time, urllib.parse, urllib.request
OUT = sys.argv[1] if len(sys.argv) > 1 else "app/src/main/assets/www/data.json"
REGIONES = ["ES-AN","ES-AR","ES-AS","ES-IB","ES-CN","ES-CB","ES-CL","ES-CM","ES-CT","ES-EX",
            "ES-GA","ES-MD","ES-MC","ES-NC","ES-PV","ES-RI","ES-VC","ES-CE","ES-ML"]
SERVERS = ["https://overpass-api.de/api/interpreter","https://maps.mail.ru/osm/tools/overpass/api/interpreter",
           "https://overpass.private.coffee/api/interpreter"]
KEEP = {"name","description","wheelchair","toilets:wheelchair","changing_table","diaper","diaper:female","diaper:male",
        "changing_table:location","fee","charge","opening_hours","unisex","male","female","operator","location",
        "toilets:position","level","access","addr:street","addr:housenumber","brand","self_cleaning","toilets:self_cleaning"}
UA = "BanosEspana/2.0 (github.com/jiasamsung1-art/Ruta-del-BaKagao)"

def query(code):
    q = (f'[out:json][timeout:300];area["ISO3166-2"="{code}"]->.a;'
         '(node["amenity"="toilets"](area.a);way["amenity"="toilets"](area.a);relation["amenity"="toilets"](area.a););out center tags;')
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

rows, vistos, ts = [], set(), ""
for code in REGIONES:
    d = query(code)
    if d is None:
        if os.path.exists(OUT):
            print(f"AVISO: no se pudo descargar {code}. Se mantienen los datos guardados en el repositorio."); sys.exit(0)
        raise SystemExit(f"ERROR: no se pudo descargar {code}")
    ts = d.get("osm3s", {}).get("timestamp_osm_base", ts)
    n = 0
    for e in d.get("elements", []):
        key = e["type"][0] + str(e["id"])
        lat = e.get("lat", e.get("center", {}).get("lat")); lon = e.get("lon", e.get("center", {}).get("lon"))
        t = e.get("tags", {})
        if key in vistos or lat is None or t.get("access") in ("private", "no"): continue
        vistos.add(key); n += 1
        rows.append([key, round(lat, 5), round(lon, 5), {k: v for k, v in t.items() if k in KEEP}])
    print(f"{code}: {n} baños", flush=True)
    time.sleep(5)
if len(rows) < 1000:
    if os.path.exists(OUT): print("AVISO: muy pocos datos; se mantienen los guardados"); sys.exit(0)
    raise SystemExit("ERROR: muy pocos datos")
json.dump({"t": ts, "e": rows}, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
print("OK:", len(rows), "baños en total")
