"""Build a standalone portfolio using recorded output only. Python 3.10+."""
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
VERSION = "0.36.1"
PRODUCT = ROOT / ("output/original-flow-hotfix-product" + VERSION)
GALLERY = [
    ("native-laboratory-guidance-20261212b", "jupiter-2026-1", "0.33.3",
     "Júpiter em duas camadas",
     "A malha espacial e a referência magnética aparecem juntas em uma cópia de 2026. Com o experimento pausado, é possível ocultar cada camada sem alterar a trajetória."),
    ("native-laboratory-overview-20261212b", "dois-eventos-1", "0.34.1",
     "Uma mudança de cada vez",
     "A agenda reduz a massa da Terra à metade aos 15 segundos e altera a velocidade da Lua em 10 m/s aos 25 segundos. São intervenções hipotéticas em uma cópia do sistema."),
    ("native-laboratory-samples-20261212a", "precisao-1.5", "0.36.1",
     "A mesma órbita a outra distância",
     "O exemplo começa a 1 unidade astronômica. A cópia reaberta começa a 2. O parâmetro gravitacional do Sol foi registrado no instante da cópia e fica fixo nesse modelo."),
    ("native-stars-layer-text-20261203b", "1-visible-native-after", "0.32.6",
     "100 mil posições estelares",
     "O Atlas exibe uma amostra do Gaia DR3 em J2016.0. A posição é fixa nessa época. O tamanho dos pontos serve à leitura da cena. Dados de ESA/Gaia/DPAC, obtidos via ARI."),
]


def read(path):
    return json.loads(path.read_bytes())


def verified(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"SHA-256 divergente em {path}")
    return data


def datasets():
    checks = read(ROOT / "evidence/c214-orbits-numerics-20261114a.json")
    if not (checks["accepted"] and checks["completed"] and len(checks["cases"]) == 20):
        raise ValueError("Validação numérica incompleta")
    digest = checks["source_sha256"]["output/c214-orbits-staging/timelike_orbits.py"]
    verified(PRODUCT / "app/timelike_orbits.py", digest)
    cases = []
    for i in (0, 4, 8, 12):
        record = checks["cases"][i]
        file = ROOT / f"output/c214-orbits-numerics-20261114a/case-{i:02d}-base.json"
        model = json.loads(verified(file, record["base_sha256"]))
        c = model["configuration"]
        if (c != record["recipe"] or c["semi_latus_rectum_rs"] != 1000
                or c["radial_cycles"] != 1 or c["output_samples"] != 257):
            raise ValueError(f"Caso incompatível em {file}")
        sec = model["units"]["time_s"]
        case = dict(e=c["eccentricity"], scale=model["units"]["length_m"]/1000,
                    t=[t*sec for t in model["coordinate_time_scaled"]],
                    lag=[t*sec*1000 for t in model["clock_lag_scaled"]])
        for name in ("gr", "newton"):
            case[name] = [point[:2] for point in model[name]["positions_scaled"]]
        if any(len(case[key]) != 257 for key in ("gr", "newton", "t", "lag")):
            raise ValueError(f"Amostras incompletas em {file}")
        cases.append(case)
    gallery = []
    for proof, image, version, title, description in GALLERY:
        report = read(ROOT / f"evidence/{proof}.json")
        if not report["accepted"] or not report["completed"]:
            raise ValueError(f"Percurso incompleto em {proof}")
        rel = f"output/{proof}/{image}.png"
        digest = next(r["sha256"] for r in report["captures"] if r["path"] == rel)
        data = verified(ROOT / rel, digest)
        gallery.append(dict(version=version, title=title, text=description,
                            src="data:image/png;base64,"+b64encode(data).decode("ascii")))
    return dict(cases=cases, gallery=gallery)


if __name__ == "__main__":
    page = (HERE / "pagina.html.in").read_text(encoding="utf8")
    payload = json.dumps(datasets(), ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    if page.count("@@RESULTADOS@@") != 1 or "</" in payload:
        raise ValueError("Incorporação inválida")
    html = page.replace("@@RESULTADOS@@", payload).encode()
    (HERE / "Cosmos2.html").write_bytes(html)
    print("Cosmos2.html", len(html), sha256(html).hexdigest())
