"""Descarga de OpenStreetMap, comunidad por comunidad, los baños públicos (data.json) y los pipicanes (dogs.json) de España."""
import json, os, re, sys, time, urllib.parse, urllib.request
FIN = time.time() + 22 * 60  # límite total de la descarga
DIR = "app/src/main/assets/www"
REGIONES = ["ES-AN","ES-AR","ES-AS","ES-IB","ES-CN","ES-CB","ES-CL","ES-CM","ES-CT","ES-EX",
            "ES-GA","ES-MD","ES-MC","ES-NC","ES-PV","ES-RI","ES-VC","ES-CE","ES-ML"]
SERVERS = ["https://overpass-api.de/api/interpreter","https://maps.mail.ru/osm/tools/overpass/api/interpreter",
           "https://overpass.private.coffee/api/interpreter"]
KEEP = {"name","description","wheelchair","toilets:wheelchair","changing_table","diaper","diaper:female","diaper:male",
        "changing_table:location","fee","charge","opening_hours","unisex","male","female","operator","location",
        "toilets:position","level","access","addr:street","addr:housenumber","brand","self_cleaning","toilets:self_cleaning",
        "leisure","amenity","barrier","fenced","drinking_water","lit","surface","dog","bench","waste_basket","vending",
        "addr:city","addr:postcode","toilets","toilets:access","toilets:disposal","toilets:handwashing","toilets:paper_supplied",
        "toilets:fee","toilets:opening_hours","changing_table:fee","wheelchair:description","shower","access:covid19",
        "check_date","website","phone","area","shade","agility","dog:leash"}
TIPOS = {
    "dogs.json": ('["leisure"="dog_park"]', '["amenity"="dog_toilet"]'),
    "data.json": ('["amenity"="toilets"]', '["toilets"="yes"]["toilets:access"~"^(yes|public|permissive)$"]'),
}
MINIMO = {"data.json": 1000, "dogs.json": 50}
UA = "RutaDelBaKagao/3.1 (github.com/jiasamsung1-art/Ruta-del-BaKagao)"

def query(code, filtros):
    partes = "".join(f'{t}{f}(area.a);' for f in filtros for t in ("node", "way", "relation"))
    partes += 'node["place"~"^(city|town|village)$"]["name"](area.a);'
    q = f'[out:json][timeout:120];area["ISO3166-2"="{code}"]->.a;({partes});out center tags;'
    data = urllib.parse.urlencode({"data": q}).encode()
    for intento in range(3):
        if time.time() > FIN: return None
        url = SERVERS[intento % len(SERVERS)]
        try:
            req = urllib.request.Request(url, data=data, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=150) as r:
                return json.load(r)
        except Exception as e:
            print(f"  {code}: fallo en {url.split('/')[2]} ({e}); reintento", flush=True)
            time.sleep(10 + 5 * intento)
    return None

PESO = {"city": 3.0, "town": 1.6, "village": 1.0}


COND = re.compile(r'\["([^"]+)"(=|~)"([^"]*)"\]')


def es_del_tipo(t, filtros):
    """True si las etiquetas cumplen alguno de los filtros de Overpass (todas sus condiciones)."""
    for f in filtros:
        if all((t.get(k) == v) if op == "=" else bool(re.search(v, t.get(k, ""))) for k, op, v in COND.findall(f)):
            return True
    return False


def localidad(lat, lon, lugares):
    """Localidad más cercana, dando más peso a ciudades y villas que a pueblos pequeños."""
    mejor, dmin = "", 1e9
    for nombre, la, lo, tipo in lugares:
        d = ((la - lat) ** 2 + ((lo - lon) * 0.75) ** 2) / (PESO.get(tipo, 1.0) ** 2)
        if d < dmin:
            mejor, dmin = nombre, d
    return mejor


def descargar(fichero, filtros):
    out = os.path.join(DIR, fichero)
    nuevos, ts, fallos = {}, "", []
    for code in REGIONES:
        if time.time() > FIN:
            fallos.append(code); continue
        d = query(code, filtros)
        if d is None:
            fallos.append(code); print(f"AVISO: no se pudo descargar {code} para {fichero}", flush=True); continue
        ts = d.get("osm3s", {}).get("timestamp_osm_base", ts)
        n = 0
        lugares = [(e["tags"]["name"], e["lat"], e["lon"], e["tags"].get("place")) for e in d.get("elements", [])
                   if e.get("type") == "node" and "place" in e.get("tags", {}) and "lat" in e]
        for e in d.get("elements", []):
            key = e["type"][0] + str(e["id"])
            lat = e.get("lat", e.get("center", {}).get("lat")); lon = e.get("lon", e.get("center", {}).get("lon"))
            t = e.get("tags", {})
            if key in nuevos or lat is None or t.get("access") in ("private", "no") or not es_del_tipo(t, filtros): continue
            et = {k: v for k, v in t.items() if k in KEEP}
            et["_r"] = code
            c = t.get("addr:city") or localidad(lat, lon, lugares)
            if c:
                et["_c"] = c
            nuevos[key] = [key, round(lat, 5), round(lon, 5), et]; n += 1
        print(f"{fichero} {code}: {n}", flush=True)
        time.sleep(5)
    viejos = {}
    if os.path.exists(out):
        try: viejos = {r[0]: r for r in json.load(open(out)).get("e", [])}
        except Exception: viejos = {}
    if fallos:
        filas = list({**viejos, **nuevos}.values())
        print(f"Faltan {len(fallos)} comunidades ({', '.join(fallos)}): se combinan {len(nuevos)} nuevos con {len(viejos)} guardados")
    else:
        filas = list(nuevos.values())
    if len(filas) < MINIMO[fichero] and len(viejos) >= len(filas):
        print(f"AVISO: muy pocos datos para {fichero} ({len(filas)}); se mantienen los guardados"); return
    json.dump({"t": ts or "", "e": filas}, open(out, "w"), ensure_ascii=False, separators=(",", ":"))
    print(f"OK: {len(filas)} elementos en {fichero}")

for fichero, filtros in TIPOS.items():
    descargar(fichero, filtros)
for fichero in TIPOS:
    p = os.path.join(DIR, fichero)
    if not os.path.exists(p):
        json.dump({"t": "", "e": []}, open(p, "w"))
        print(f"AVISO: {fichero} queda vacío")
