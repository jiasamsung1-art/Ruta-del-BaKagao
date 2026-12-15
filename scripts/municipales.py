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
    # --- Fuentes añadidas en la versión 4.6 ---
    {"id": "pam", "tipo": "wc", "ciudad": "Pamplona/Iruña", "r": "ES-NC", "fuente": "Ayuntamiento de Pamplona (datos abiertos)",
     "url": "https://sig.pamplona.es/descargas/GRAL_Pto_Aseos.zip"},
    {"id": "gij", "tipo": "wc", "ciudad": "Gijón/Xixón", "r": "ES-AS", "fuente": "Ayuntamiento de Gijón (datos abiertos)",
     "url": "https://opendata.gijon.es/descargar.php?id=750&tipo=kML"},
    {"id": "dss", "tipo": "wc", "ciudad": "Donostia/San Sebastián", "r": "ES-PV", "fuente": "Ayuntamiento de Donostia (datos abiertos)",
     "url": "https://www.donostia.eus/datosabiertos/recursos/wc-publicos/komunpublikoak.json"},
    {"id": "sal", "tipo": "wc", "ciudad": "Salamanca", "r": "ES-CL", "fuente": "Ayuntamiento de Salamanca (datos abiertos)",
     "url": "ckan:https://opendata.aytosalamanca.es/datosabiertos/catalogo|0de83cd1-b057-4ff4-99c3-f404d274b2e3"},
    {"id": "zgz", "tipo": "wc", "ciudad": "Zaragoza", "r": "ES-AR", "fuente": "Ayuntamiento de Zaragoza (datos abiertos)",
     "url": "https://www.zaragoza.es/sede/servicio/equipamiento.json?srsname=wgs84&rows=500&q=title==*aseo*,title==*Aseo*,title==*WC*,title==*Ba%C3%B1o*",
     "extra": {"free": True}},
    {"id": "zgzd", "tipo": "dog", "ciudad": "Zaragoza", "r": "ES-AR", "fuente": "Ayuntamiento de Zaragoza (datos abiertos)",
     "url": "https://www.zaragoza.es/sede/servicio/equipamiento.json?srsname=wgs84&rows=500&q=title==*PipiCan*,title==*Pipican*,title==*pipican*"},
    {"id": "vlcd", "tipo": "dog", "ciudad": "València", "r": "ES-VC", "fuente": "Ajuntament de València (CC BY 4.0)",
     "url": "https://geoportal.valencia.es/server/rest/services/OPENDATA/MedioAmbiente/MapServer/163/query?where=1=1&outFields=*&outSR=4326&f=geojson"},
    {"id": "bcnd", "tipo": "dog", "ciudad": "Barcelona", "r": "ES-CT", "fuente": "Ajuntament de Barcelona (CC BY 4.0)",
     "url": "https://opendata-ajuntament.barcelona.cat/data/dataset/40eae7c8-f058-451b-ba22-36d3d1f737b2/resource/66fb51fd-ccb6-4a3f-a8c6-fd6237106a56/download"},
    {"id": "pamd", "tipo": "dog", "ciudad": "Pamplona/Iruña", "r": "ES-NC", "fuente": "Ayuntamiento de Pamplona (datos abiertos)",
     "url": "https://sig.pamplona.es/descargas/MOBI_Pol_ZecVallado.zip", "extra": {"fenced": True}},
    {"id": "navd", "tipo": "dog", "ciudad": "", "r": "ES-NC", "fuente": "Gobierno de Navarra, IDENA (CC BY 4.0)",
     "url": "https://idena.navarra.es/descargas/IDEMUN_Pol_ZECAN.zip"},
    {"id": "pfd", "tipo": "dog", "ciudad": "", "r": "ES-NC", "fuente": "Parque Fluvial de la Comarca de Pamplona (CC BY 4.0)",
     "url": "https://idena.navarra.es/descargas/PARFLU_Pol_EspCanino.zip"},
    {"id": "alcd", "tipo": "dog", "ciudad": "Alcobendas", "r": "ES-MD", "fuente": "Ayuntamiento de Alcobendas (datos abiertos)",
     "url": "https://datos.alcobendas.org/dataset/b9193dd9-d051-4074-91aa-674e26272767/resource/8431f94b-3c46-47bf-a3de-0592db4b65f3/download/espacio-perros-en-libertad.csv"},
    {"id": "pozd", "tipo": "dog", "ciudad": "Pozuelo de Alarcón", "r": "ES-MD", "fuente": "Ayuntamiento de Pozuelo de Alarcón (datos abiertos)",
     "url": "https://www.pozuelodealarcon.org/tu-ayuntamiento/datos-abiertos/zonas-de-libertad-para-perros-csv"},
    {"id": "sled", "tipo": "dog", "ciudad": "San Lorenzo de El Escorial", "r": "ES-MD", "fuente": "Ayuntamiento de San Lorenzo de El Escorial (datos abiertos)",
     "url": "https://datosabiertos.aytosanlorenzo.es/dataset/1d98c2a8-9856-4cb8-8041-550a538559af/resource/5f1bda69-2825-42ea-9fa4-db01fd2fa081/download/78.zonas-de-libertad-para-perros.csv"},
    {"id": "vvsd", "tipo": "dog", "ciudad": "Villanueva de la Serena", "r": "ES-EX", "fuente": "Ayuntamiento de Villanueva de la Serena (datos abiertos)",
     "url": "http://geoserver.villanuevadelaserena.es/geoserver/wfs/ows?service=WFS&version=1.0.0&request=GetFeature&typeName=LG3_WS_MapPublish_public%3Avva_areas_caninas_105&srsName=EPSG%3A4326&outputFormat=application%2Fjson"},
]
EXPLORAR = "--explorar" in sys.argv


def bajar(url):
    if url.startswith("ckan:"):  # portal CKAN: se pide la URL real del recurso
        base, rid = url[5:].split("|")
        j = json.loads(bajar(f"{base}/api/3/action/resource_show?id={rid}"))
        url = j["result"]["url"]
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


def centro(g):
    """Punto representativo de una geometría GeoJSON (Point, Polygon, MultiPolygon, LineString...)."""
    t, c = g.get("type"), g.get("coordinates")
    if t == "Point":
        return c[:2]
    pts = []
    def recoger(v):
        if v and isinstance(v[0], (int, float)):
            pts.append(v[:2])
        else:
            for w in v or []:
                recoger(w)
    recoger(c)
    if t == "GeometryCollection":
        for gg in g.get("geometries", []):
            p = centro(gg)
            if p:
                pts.append(p)
    if not pts:
        return None
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return [(min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2]


def leer_kml(t):
    out = []
    for pm in re.findall(r"<Placemark\b.*?</Placemark>", t, re.S):
        row = {}
        m = re.search(r"<name>(.*?)</name>", pm, re.S)
        if m:
            row["nombre"] = re.sub(r"<!\[CDATA\[|\]\]>", "", m[1]).strip()
        for k, v in re.findall(r'<(?:Data|SimpleData) name="([^"]+)"[^>]*>(?:\s*<value>)?(.*?)(?:</value>\s*)?</(?:Data|SimpleData)>', pm, re.S):
            row[k] = re.sub(r"<!\[CDATA\[|\]\]>", "", v).strip()
        m = re.search(r"<coordinates>\s*([-\d.]+),([-\d.]+)", pm)
        if m:
            row["_lon"], row["_lat"] = float(m[1]), float(m[2])
        out.append(row)
    return out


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
                    xs = [q[0] for q in sr.shape.points]; ys = [q[1] for q in sr.shape.points]
                    px, py = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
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
                c = centro(ft.get("geometry") or {})
                if c:
                    if abs(c[0]) > 1e5:
                        row["_lat"], row["_lon"] = utm_a_latlon(c[0], c[1])
                    else:
                        row["_lon"], row["_lat"] = c
                out.append(row)
            return out
        if isinstance(j, dict) and isinstance(j.get("result"), dict) and "records" in j["result"]:
            return j["result"]["records"]
        if isinstance(j, dict) and isinstance(j.get("result"), list):  # API de Zaragoza
            out = []
            for e in j["result"]:
                row = {k: v for k, v in e.items() if not isinstance(v, (dict, list))}
                g = e.get("geometry") or {}
                if g.get("coordinates"):
                    row["_lon"], row["_lat"] = g["coordinates"][:2]
                out.append(row)
            return out
        return j if isinstance(j, list) else []
    if "<kml" in t[:2000].lower() or "<placemark" in t.lower():
        return leer_kml(t)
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
    # Quita duplicados entre fuentes (mismo tipo a menos de 30 m)
    unicos = []
    for u in todos:
        if any(v["t"] == u["t"] and abs(v["lat"] - u["lat"]) < 0.00027 and abs(v["lon"] - u["lon"]) < 0.00037 for v in unicos[-400:]):
            continue
        unicos.append(u)
    if len(unicos) < len(todos):
        print(f"Duplicados descartados: {len(todos) - len(unicos)}")
    todos = unicos
    if todos:
        json.dump({"e": todos}, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
        print("OK:", len(todos), "lugares municipales")


main()
