from couple import simulate,wide_mode,sys,Path,np,tempfile,csv
import subprocess
with tempfile.TemporaryDirectory() as tmp,open('patterns_wide.csv' if wide_mode else 'patterns.csv','w',newline='') as f:
 folder=Path(tmp)
 w=csv.writer(f)
 w.writerow(['cable_m','direction','z','bit_period_ns','polarity_sequence','count','minimum_ns','max_inversion_ns','max_idle_V','pass'])
 for length in [2,10]:
  for direction in ['forward','reverse']:
   for z in [95,100,105]:
    for period in [1000,2000]:
     pattern=[1,-1,-1,1,-1,1,1,1] if direction=='forward' else [-1]*8
     case=simulate.model('burst',direction,40,'weak',length,z)
     lines=simulate.deck(case).splitlines()
     wave=['0n 0']
     for i,s in enumerate(pattern):
      t=40+i*period
      a=case['drive']*s
      wave.extend([f'{t}n 0',f'{t+6}n {a}',f'{t+40}n {a}',f'{t+46}n {-a}',f'{t+80}n {-a}',f'{t+86}n 0'])
     lines[1]=lines[1].split('PWL')[0]+'PWL('+' '.join(wave)+')'
     lines=[f'tran 0.1n {8*period}n 0 0.1n' if line.startswith('tran ') else line for line in lines]
     (folder/'pattern.cir').write_text('\n'.join(lines)+'\n')
     subprocess.run([sys.argv[1],'-b','pattern.cir'],cwd=folder,capture_output=True,check=True)
     times,rx=np.loadtxt(folder/'wave.txt',skiprows=1,usecols=[0,2]).T
     times*=1e9
     assert times[-1]>period*8-1
     widths=[]
     gaps=[]
     idle=[]
     for i,s in enumerate(pattern):
      mask=(times>=i*period)&(times<(i+1)*period)
      tx=times[mask]-i*period
      y=rx[mask]*s
      start,pos=simulate.longest(tx,y,case['threshold'])
      stop,neg=simulate.longest(tx,-y,case['threshold'])
      widths.extend([pos,neg])
      gaps.append(stop-start)
      idle.append(abs(y[tx>=200]).max())
     ok=min(widths)>=35 and min(gaps)>0 and max(gaps)<=70 and max(idle)<case['threshold']
     w.writerow([length,direction,z,period,''.join('P' if i>0 else 'N' for i in pattern),len(pattern),min(widths),max(gaps),max(idle),ok])
     print(length,direction,z,period,min(widths),ok,flush=True)
