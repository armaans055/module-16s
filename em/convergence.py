import csv
import re
import sys
import hashlib
from pathlib import Path

def examine(folder):
    folder=Path(folder)
    rows=[]
    for file in sorted(folder.glob("*.txt")):
        fields=file.stem.split("_")
        if len(fields)!=6 or fields[0] not in ("master","monitor"):
            continue
        board,mesh,port,dk,air,count=fields
        text=file.read_text()
        assert "Warning:" not in text and "Unused primitive" not in text and "Error:" not in text,file
        samples=re.findall(r"Timestep:\s+(\d+).*Energy: ~([0-9.e+-]+) \(-\s*([\d.]+)dB\)",text)
        assert samples,file
        limit=55 if int(count)==48000 else 50
        last=int(re.search(r"Time for (\d+) iterations",text)[1])
        step=float(re.search(r"FDTD timestep is: (\S+) s",text)[1])
        cells=int(re.search(r"(\d+) FDTD cells",text)[1])
        peak=max(float(x[1]) for x in samples)
        energy=float(samples[-1][1])
        db=float(samples[-1][2])
        assert last<int(count) and db>=limit and energy/peak < 1.01*10**(-limit/10),(file,samples[-1],peak)
        tail=max(float(s.split()[-1]) for s in text.splitlines() if s.startswith("tail "))
        assert tail<.001,(file,tail)
        kind="long" if limit==55 else "launch"
        csvfile=Path(f"{kind}_{board}_{mesh}_{port}_{dk}_{float(air)}.csv")
        rows.append([*fields,cells,last,step,round(last*step*1e9,5),peak,energy,db,limit,tail,hashlib.sha256(csvfile.read_text().encode()).hexdigest()])
    assert len(rows)==14
    with Path("convergence.csv").open("w",newline="") as out:
        writer=csv.writer(out)
        writer.writerow("board mesh_mm drive Dk air_mm step_cap cells actual_steps dt_s duration_ns logged_peak_J logged_end_J decay_dB target_decay_dB max_port_tail csv_lf_sha256".split())
        writer.writerows(rows)
    return rows

if __name__=="__main__":
    examine(sys.argv[1])


