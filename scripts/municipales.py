"""Descarga datos abiertos municipales de aseos públicos y zonas caninas y los guarda en muni.json.
Uso: python3 scripts/municipales.py [--explorar]"""
import csv, io, json, re, sys, urllib.request, zipfile

OUT = "app/src/main/assets/www/muni.json"
UA = {"User-Agent": "RutaDelBaKagao/3.3 (github.com/jiasamsung1-art/Ruta-del-BaKagao)"}
FUENTES = [
    {"id": "mad", "tipo": "wc", "ciudad": "Madrid", "r": "ES-MD", "fuente": "Ayuntamiento de Madrid (CC BY 4.0)",
     "url": "https://datos.madrid.es/dataset/300103-0-aseos-publicos-operativos/resource/300103-3-aseos-publicos-operativos-csv/download/aseos-sep.csv",
     "extra": {"free": True, "wc": True, "clean": True}},
    {"id": "bcn", "tipo": "wc", "ciudad": "Barcelona", "r": "ES-CT", "fuente": "Ajuntament de Barcelona (CC BY 4.0)",
     "url": "https://opendata-ajuntament.barcelona.cat/data/api/action/datastore_search?resource_id=d4333031-e42c-4d1a-9ad6-6254359b8f37&limit=5000"},
    {"id": "vit", "tipo": "wc", "ciudad": "Vitoria-Gasteiz", "r": "ES-PV", "fuente": "Ayuntamiento de Vitoria-Gasteiz (CC BY 4.0)",
     "url": "https://www.vitoria-gasteiz.org/docs/j34/catalogo/02/10/banos_publicos_ciudad.zip"},
    {"id": "madd", "tipo": "dog", "ciudad": "Madrid", "r": "ES-MD", "fuente": "Ayuntamiento de Madrid (CC BY 4.0)",
     "url": "https://datos.madrid.es/dataset/300094-0-areas-caninas/resource/300094-2-areas-caninas/download/300094-2-areas-caninas.csv"},
    {"id": "mlgd", "tipo": "dog", "ciudad": "Málaga", "r": "ES-AN", "fuente": "Ayuntamiento de Málaga (CC BY 4.0)",
     "url": "https://datosabiertos.malaga.eu/recursos/ambiente/parquesCaninos/da_parquesCaninos-4326.csv"},
]
EXPLORAR = "--explorar" in sys.argv


def bajar(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def texto(b):
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return b.decode(enc)
        except UnicodeDecodeError:
            pass


def filas_csv(t):
    muestra = t[:5000]
    sep = max([";", ",", "\t", "|"], key=muestra.count)
    return list(csv.DictReader(io.StringIO(t), delimiter=sep))


def utm_a_latlon(x, y, zona=30):
    from pyproj import Transformer
    tr = Transformer.from_crs(f"EPSG:258{zona}", "EPSG:4326", always_xy=True)
    lon, lat = tr.transform(x, y)
    return lat, lon


def num(v):
    if v is None:
        return None
    v = str(v).strip().replace(",", ".")
    try:
        return float(v)
    except ValueError:
        return None


def coords(row):
    k = {str(c).lower(): c for c in row}
    lat = lon = None
    for c in k:
        if lat is None and re.search(r"(^|_)lat", c):
            lat = num(row[k[c]])
        if lon is None and re.search(r"(^|_)(lon|lng)", c):
            lon = num(row[k[c]])
    if lat and lon and 27 < lat < 44.5 and -18.6 < lon < 4.6:
        return lat, lon
    for c in k:
        m = re.search(r"point\s*\(\s*(-?[\d.]+)\s+(-?[\d.]+)", str(row[k[c]]), re.I)
        if m:
            a, b = float(m[1]), float(m[2])
            if abs(a) < 20 and 27 < b < 44.5:
                return b, a
            if a > 1e5:
                return utm_a_latlon(a, b)
    x = y = None
    for c in k:
        if x is None and re.search(r"(coord.*x|(^|_)x($|_))", c):
            x = num(row[k[c]])
        if y is None and re.search(r"(coord.*y|(^|_)y($|_))", c):
            y = num(row[k[c]])
    if x and y and x > 1e5 and y > 3e6:
        return utm_a_latlon(x, y)
    return None


def nombre(row):
    for pat in (r"^nombre$", r"^name$", r"^nom$", r"ubicaci", r"direcci", r"adre", r"descrip", r"denomina", r"nom_via"):
        for c in row:
            if re.search(pat, str(c).lower()) and str(row[c]).strip():
                return str(row[c]).strip()[:80]
    return ""


def leer(data):
    if data[:2] == b"PK":
        z = zipfile.ZipFile(io.BytesIO(data))
        nombres = z.namelist()
        if EXPLORAR:
            print("  zip:", nombres)
        for n in nombres:
            if n.lower().endswith((".csv", ".txt")):
                return filas_csv(texto(z.read(n)))
        shp = [n for n in nombres if n.lower().endswith(".shp")]
        if shp:
            import shapefile
            base = shp[0][:-4]
            prj = next((z.read(n).decode("latin-1") for n in nombres if n.lower() == base.lower() + ".prj"), "")
            dbf = next(n for n in nombres if n.lower() == base.lower() + ".dbf")
            cpg = next((z.read(n).decode("latin-1").strip() for n in nombres if n.lower() == base.lower() + ".cpg"), "latin-1")
            r = shapefile.Reader(shp=io.BytesIO(z.read(shp[0])), dbf=io.BytesIO(z.read(dbf)), encoding=cpg or "latin-1")
            campos = [c[0] for c in r.fields[1:]]
            out = []
            for sr in r.shapeRecords():
                row = dict(zip(campos, sr.record))
                if sr.shape.points:
                    px, py = sr.shape.points[0]
                    if px > 1e5:
                        row["_lat"], row["_lon"] = utm_a_latlon(px, py, 31 if "31N" in prj else 30)
                    else:
                        row["_lat"], row["_lon"] = py, px
                out.append(row)
            if EXPLORAR:
                print("  prj:", prj[:120])
            return out
        return []
    t = texto(data)
    if t.lstrip().startswith(("{", "[")):
        j = json.loads(t)
        if isinstance(j, dict) and "features" in j:
            out = []
            for ft in j["features"]:
                row = dict(ft.get("properties") or {})
                g = ft.get("geometry") or {}
                if g.get("type") == "Point":
                    row["_lon"], row["_lat"] = g["coordinates"][:2]
                out.append(row)
            return out
        if isinstance(j, dict) and isinstance(j.get("result"), dict) and "records" in j["result"]:
            return j["result"]["records"]
        return j if isinstance(j, list) else []
    return filas_csv(t)


def detalles(f, r):
    """Datos extra según la ciudad: gratuito, de pago, fuente de agua, horario."""
    d = dict(f.get("extra", {}))
    h = ""
    if f["id"] == "vit":
        obs = str(r.get("OBSERVACIO", ""))
        if obs.upper().startswith("CERRADO"):
            return None, ""
        if "GRATUITO" in obs.upper():
            d["free"] = True
        if "MONEDA" in obs.upper():
            d["fee"] = True
            d["clean"] = True
        h = obs.capitalize()
    if f["id"] == "mlgd":
        if re.search(r'"Fuente"\s*:\s*"Si"', str(r.get("INFOESP", ""))):
            d["water"] = True
        d["fenced"] = True
        h = str(r.get("HORARIOS", "")).replace("\n", " · ")
    if f["id"] == "madd":
        d["fenced"] = True
    return d, h


def nombre_de(f, r):
    if f["id"] == "madd":
        aux = str(r.get("DIRECCION_AUX", "")).strip()
        return (aux or f"{r.get('TIPO_VIA', '')} {r.get('NOM_VIA', '')} {r.get('NUM_VIA', '')}".strip()).title()[:80]
    if f["id"] == "vit":
        return ("Calle " + str(r.get("CALLE", "")).title())[:80]
    if f["id"] == "mad":
        return str(r.get("NOMBRE", "")).title()[:80]
    return nombre(r)


def main():
    todos = []
    for f in FUENTES:
        try:
            filas = leer(bajar(f["url"]))
        except Exception as e:
            print(f"{f['id']}: ERROR {e}")
            continue
        if EXPLORAR:
            print(f"== {f['id']} ({f['ciudad']}) {len(filas)} filas")
            for r in filas[:2]:
                print("  ", json.dumps(r, ensure_ascii=False, default=str)[:900])
        n = 0
        for i, r in enumerate(filas):
            c = coords(r)
            if not c:
                continue
            d, h = detalles(f, r)
            if d is None:
                continue
            todos.append({"id": f"m{f['id']}{i}", "t": f["tipo"], "lat": round(c[0], 6), "lon": round(c[1], 6),
                          "n": nombre_de(f, r), "c": f["ciudad"], "r": f.get("r", ""), "s": f["fuente"], "d": d, "h": h[:160]})
            n += 1
        print(f"{f['id']}: {n} con coordenadas de {len(filas)}")
    if todos:
        json.dump({"e": todos}, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
        print("OK:", len(todos), "lugares municipales")


main()
