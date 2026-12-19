import csv
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import zipfile

base=Path(__file__).resolve().parent
cli=os.environ.get("KICAD_CLI","kicad-cli")
boards=("monitor","master")
layers="F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste,Edge.Cuts"

def check(name,stage):
    passed=True
    for kind,action,target,ext,flags in (
        ("sch","erc","sheets","kicad_sch",[]),
        ("pcb","drc","violations","kicad_pcb",["--refill-zones","--save-board","--schematic-parity","--all-track-errors"])
    ):
        path=stage/f"{name}-{action}.json"
        status=subprocess.run([cli,kind,action,*flags,"--format","json","--severity-all","--exit-code-violations","-o",str(path),f"{name}.{ext}"],cwd=base)
        if status.returncode or not path.exists():
            passed=False
            continue
        report=json.loads(path.read_text(encoding="utf8"))
        if action=="erc":
            if not report[target] or any(sheet["violations"] for sheet in report[target]):
                passed=False
        elif any(report[key] for key in (target,"unconnected_items","schematic_parity")):
            passed=False
    return passed

def export(name,stage):
    folder=stage/name
    folder.mkdir()
    prefix=[cli,"pcb","export"]
    source=f"{name}.kicad_pcb"
    output=str(folder)+os.sep
    for args in (["gerbers","--layers",layers,"--check-zones","--no-protel-ext","-o",output],
                 ["drill","--format","excellon","--excellon-separate-th","-o",output],
                 ["pos","--units","mm","--format","csv","--exclude-dnp","-o",str(folder/f"{name}-positions.csv")]):
        subprocess.run(prefix+args+[source],cwd=base,check=True)
    subprocess.run([cli,"sch","export","bom","--exclude-dnp","--fields","Reference,Value,MPN,Rating,Footprint","-o",str(folder/f"{name}_bom.csv"),f"{name}.kicad_sch"],cwd=base,check=True)
    pos=folder/f"{name}-positions.csv"
    with (folder/f"{name}_bom.csv").open(encoding="utf8") as f:
        fitted={row["Reference"] for row in csv.DictReader(f) if not row["Reference"].startswith("J")}
    with pos.open(encoding="utf8") as f:
        header,*records=csv.reader(f)
    picked=[row for row in records if row[0] in fitted]
    assert len(picked)==len(fitted) and {row[0] for row in picked}==fitted
    with pos.open("w",newline="",encoding="utf8") as f:
        csv.writer(f).writerows([header]+picked)
    artwork=sorted(folder.glob("*.gbr"))
    drills=sorted(folder.glob("*.drl"))
    if len(artwork)!=len(layers.split(",")) or not drills or any(p.stat().st_size==0 for p in folder.iterdir()):
        raise RuntimeError(f"Incomplete exports for {name}")
    with zipfile.ZipFile(stage/f"{name}-fabrication.zip","w",zipfile.ZIP_DEFLATED) as z:
        for file in artwork+drills:
            z.write(file,file.name)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--export",action="store_true")
    args=parser.parse_args()
    dest=base.parent/"fab"
    with tempfile.TemporaryDirectory(dir=base.parent) as temp:
        stage=Path(temp)/"fab"
        stage.mkdir()
        outcomes={name:check(name,stage) for name in boards}
        print(outcomes)
        if not all(outcomes.values()):
            raise SystemExit("Electrical checks failed. No new fabrication files generated.")
        if not args.export:
            return
        if dest.exists():
            raise FileExistsError(dest)
        for name in boards:
            export(name,stage)
        hashes={p.relative_to(stage).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(stage.rglob("*")) if p.is_file()}
        (stage/"sha256.json").write_text(json.dumps(hashes,indent=2))
        stage.rename(dest)

if __name__=="__main__":
    main()


