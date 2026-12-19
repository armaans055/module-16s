from pathlib import Path
import zipfile
import sys
from convergence import examine

folder=Path(sys.argv[1])
examine(folder)
with zipfile.ZipFile("solver_evidence.zip","w",zipfile.ZIP_DEFLATED) as output:
    for file in sorted(folder.glob("*.txt")):
        output.write(file,file.name)
    for file in sorted(folder.glob("*/port_*")):
        output.write(file,file.relative_to(folder))
