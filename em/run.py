import sys,subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
scratch=Path(sys.argv[1]).resolve()
scratch.mkdir(exist_ok=True,parents=True)
def run(job):
 name,step,port,dk,margin,count=job
 args=[sys.executable,'launch3d.py',name,str(step),str(port),str(dk),str(margin),str(scratch),str(count)]
 log=scratch/('_'.join(map(str,job))+'.txt')
 with log.open('w') as f:
  subprocess.run(args,stdout=f,stderr=subprocess.STDOUT,check=True)
 print(name,step,port,dk,margin,count,flush=True)
if __name__=='__main__':
 jobs=[(n,*case) for case in [(.18,1,4.4,12,24000),(.18,2,4.4,12,24000),(.135,1,4.4,12,36000),(.18,1,4.4,22,36000),(.18,1,4.1,12,24000),(.18,1,4.7,12,24000),(.18,1,4.4,12,48000)] for n in ['master','monitor']]
 with ThreadPoolExecutor(4) as pool:list(pool.map(run,jobs))

