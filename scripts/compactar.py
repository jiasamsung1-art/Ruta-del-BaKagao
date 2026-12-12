import json, sys
KEEP = {"name","description","wheelchair","toilets:wheelchair","changing_table","diaper","diaper:female","diaper:male",
        "changing_table:location","fee","charge","opening_hours","unisex","male","female","operator","location",
        "toilets:position","level","access","addr:street","addr:housenumber"}
src, out = sys.argv[1], sys.argv[2]
d = json.load(open(src))
rows = []
for e in d.get("elements", []):
    lat = e.get("lat", e.get("center", {}).get("lat")); lon = e.get("lon", e.get("center", {}).get("lon"))
    t = e.get("tags", {})
    if lat is None or t.get("access") in ("private", "no"): continue
    rows.append([e["type"][0] + str(e["id"]), round(lat, 5), round(lon, 5), {k: v for k, v in t.items() if k in KEEP}])
print("Elementos:", len(rows))
if len(rows) < 1000: sys.exit("Muy pocos datos, se descarta")
json.dump({"t": d.get("osm3s", {}).get("timestamp_osm_base", ""), "e": rows}, open(out, "w"), ensure_ascii=False, separators=(",", ":"))
print("OK:", len(rows), "baños guardados en", out)
