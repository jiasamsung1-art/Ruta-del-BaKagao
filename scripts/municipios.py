"""Asigna a cada baño y pipicán su municipio, provincia y comunidad oficiales (códigos INE),
según los límites municipales del IGN (scripts/municipios-es.json, del paquete es-atlas).
Uso: python3 scripts/municipios.py   (modifica data.json, dogs.json y muni.json)"""
import json, os
from shapely.geometry import Point, Polygon, MultiPolygon
from shapely.strtree import STRtree

DIR = "app/src/main/assets/www"
ATLAS = os.path.join(os.path.dirname(__file__), "municipios-es.json")
# Código INE de provincia -> código ISO 3166-2 de la comunidad autónoma
CCAA = {"01": "PV", "02": "CM", "03": "VC", "04": "AN", "05": "CL", "06": "EX", "07": "IB", "08": "CT", "09": "CL",
        "10": "EX", "11": "AN", "12": "VC", "13": "CM", "14": "AN", "15": "GA", "16": "CM", "17": "CT", "18": "AN",
        "19": "CM", "20": "PV", "21": "AN", "22": "AR", "23": "AN", "24": "CL", "25": "CT", "26": "RI", "27": "GA",
        "28": "MD", "29": "AN", "30": "MC", "31": "NC", "32": "GA", "33": "AS", "34": "CL", "35": "CN", "36": "GA",
        "37": "CL", "38": "CN", "39": "CB", "40": "CL", "41": "AN", "42": "CL", "43": "CT", "44": "AR", "45": "CM",
        "46": "VC", "47": "CL", "48": "PV", "49": "CL", "50": "AR", "51": "CE", "52": "ML"}


def cargar_atlas():
    t = json.load(open(ATLAS, encoding="utf-8"))
    sx, sy = t["transform"]["scale"]; tx, ty = t["transform"]["translate"]
    arcos = []
    for arco in t["arcs"]:
        x = y = 0; pts = []
        for dx, dy in arco:
            x += dx; y += dy
            pts.append((x * sx + tx, y * sy + ty))
        arcos.append(pts)

    def anillo(ids):
        pts = []
        for i in ids:
            a = arcos[i] if i >= 0 else arcos[~i][::-1]
            pts.extend(a if not pts else a[1:])
        return pts

    def poligono(partes):
        ext = anillo(partes[0])
        if len(ext) < 4:
            return None
        huecos = [h for h in (anillo(r) for r in partes[1:]) if len(h) >= 4]
        return Polygon(ext, huecos)

    def geom(g):
        if g["type"] == "Polygon":
            return poligono(g["arcs"])
        if g["type"] == "MultiPolygon":
            ps = [q for q in (poligono(p) for p in g["arcs"]) if q is not None]
            return MultiPolygon(ps) if ps else None
        return None

    provincias = {g["id"]: g["properties"]["name"] for g in t["objects"]["provinces"]["geometries"]}
    munis, geos = [], []
    for g in t["objects"]["municipalities"]["geometries"]:
        s = geom(g)
        if s is None or s.is_empty:
            continue
        if not s.is_valid:
            s = s.buffer(0)
        cod = g["id"]
        munis.append({"m": cod, "c": g["properties"]["name"], "p": provincias.get(cod[:2], ""), "r": "ES-" + CCAA.get(cod[:2], "")})
        geos.append(s)
    return munis, geos, STRtree(geos)


def localizar(lat, lon, munis, geos, arbol):
    p = Point(lon, lat)
    for i in arbol.query(p, predicate="intersects"):
        return munis[i]
    i = arbol.nearest(p)  # en la costa los límites simplificados pueden quedarse cortos
    if i is not None and geos[i].distance(p) < 0.03:
        return munis[i]
    return None


def main():
    munis, geos, arbol = cargar_atlas()
    print(f"Atlas: {len(munis)} municipios")
    for fichero in ("data.json", "dogs.json"):
        ruta = os.path.join(DIR, fichero)
        if not os.path.exists(ruta):
            continue
        d = json.load(open(ruta, encoding="utf-8"))
        ok = 0
        for fila in d.get("e", []):
            t = fila[3]
            m = localizar(fila[1], fila[2], munis, geos, arbol)
            if not m:
                continue
            if t.get("addr:city") and t["addr:city"].strip().lower() != m["c"].lower():
                t["_l"] = t["addr:city"].strip()  # localidad o barrio dentro del municipio
            t["_c"], t["_p"], t["_m"], t["_r"] = m["c"], m["p"], m["m"], m["r"]
            ok += 1
        json.dump(d, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        print(f"{fichero}: {ok} de {len(d.get('e', []))} con municipio y provincia")
    ruta = os.path.join(DIR, "muni.json")
    if os.path.exists(ruta):
        d = json.load(open(ruta, encoding="utf-8"))
        ok = 0
        for u in d.get("e", []):
            m = localizar(u["lat"], u["lon"], munis, geos, arbol)
            if m:
                u["c"], u["p"], u["m"], u["r"] = m["c"], m["p"], m["m"], m["r"]
                ok += 1
        json.dump(d, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        print(f"muni.json: {ok} de {len(d.get('e', []))} con municipio y provincia")


if __name__ == "__main__":
    main()
