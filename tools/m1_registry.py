"""M1: ask the repositories themselves what each candidate dataset holds. Metadata only, nothing is downloaded.

    PYTHONPATH=. python tools/m1_registry.py      needs the network; writes docs/v5/evidence/M1/registry.json
"""
import json
import re
import urllib.request
from pathlib import Path

OUT = Path(__file__).parent.parent / "docs" / "v5" / "evidence" / "M1" / "registry.json"
ZENODO = {
    "14642378": "GOFER, hourly GOES fire progression, 28 California fires",
    "18309021": "Hourly progression of large US wildfires from GOES-16",
    "20434804": "PyroStack, 12-hourly US fire progression with covariates",
    "18200075": "FireSpread_MedEU, Mediterranean and Europe",
    "11453966": "Controlled burn at Torre do Pinhao, 15-minute UAV video, burned-region polygons",
    "7944963": "BurnedAreaUAV, frames and masks of the same burn",
    "13732947": "FireMan-UAV-RGBT, UAV RGB and thermal segmentation",
    "7019770": "North-west Europe VIIRS fire progression polygons",
    "15261836": "FEDS western US archive",
    "7824080": "Fire perimeter rate-of-spread code for overhead video",
    "8006177": "WildfireSpreadTS, daily US sequences",
}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "fireline-m1/1"}), timeout=40).read()


def main():
    result = {"zenodo": {}, "goes_fdc_open_bucket": None}
    for record, role in ZENODO.items():
        try:
            d = json.loads(get(f"https://zenodo.org/api/records/{record}"))
            m = d["metadata"]
            result["zenodo"][record] = {"role": role, "title": m["title"], "license": (m.get("license") or {}).get("id"),
                                        "published": m.get("publication_date"),
                                        "files": [{"name": f["key"], "mb": round(f["size"] / 1e6, 2)} for f in d.get("files", [])]}
        except Exception as e:
            result["zenodo"][record] = {"role": role, "error": str(e)[:100]}
    try:
        xml = get("https://noaa-goes16.s3.amazonaws.com/?list-type=2&prefix=ABI-L2-FDCC/2020/245/00/&max-keys=12").decode()
        stamps = re.findall(r"_s(\d{14})_", xml)
        result["goes_fdc_open_bucket"] = {"bucket": "noaa-goes16 (anonymous)", "product": "ABI-L2-FDCC fire detection, CONUS",
                                          "scans_in_one_hour": len(stamps), "scan_starts_utc": stamps[:12]}
    except Exception as e:
        result["goes_fdc_open_bucket"] = {"error": str(e)[:100]}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=1))
    for k, v in result["zenodo"].items():
        print(k, v.get("license"), v.get("title", v.get("error"))[:60], round(sum(f["mb"] for f in v.get("files", [])), 1), "MB")
    print(result["goes_fdc_open_bucket"])


if __name__ == "__main__":
    main()
