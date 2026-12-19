from pathlib import Path
import sys,subprocess,struct
from elftools.elf.elffile import ELFFile
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_MODE_MCLASS,UC_HOOK_MEM_READ,UC_HOOK_MEM_WRITE,UC_MEM_READ
from unicorn.arm_const import UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_PC

build=Path(sys.argv[1]).resolve()
counter=0xe0001004
status=0x40013008
bsrr=0x48000018
stop=0x0800f000

def checksum(data):
 v=16
 for x in data:
  for i in range(7,-1,-1):
   feedback=(v>>14)^(x>>i)
   v=(v<<1)&32767
   if feedback&1:v^=0x4599
 return (2*v).to_bytes(2,'big')

assert checksum(bytes([0,1]))==bytes.fromhex('3d6e')

def test(section,address,write,busy,origin,divider,corrupt=False):
 cpu=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS)
 for base,size in [(0x08000000,65536),(0x20000000,98304),(counter-4,4096),(status-8,4096),(bsrr-24,4096)]:
  cpu.mem_map(base,size)
 cpu.mem_write(section['sh_addr'],section.data())
 cpu.reg_write(UC_ARM_REG_SP,0x20018000)
 cpu.reg_write(UC_ARM_REG_LR,stop+1)
 payload=bytes.fromhex('0123456789ab')
 command=bytes([0,1 if write else 2])
 response=bytearray(bytes(4)+payload+checksum(payload))
 if corrupt:response[-1]^=2
 if write:cpu.mem_write(0x20000000,payload)
 cpu.reg_write(UC_ARM_REG_R0,command[-1])
 cpu.reg_write(UC_ARM_REG_R1,0x20000000)
 cpu.reg_write(UC_ARM_REG_R2,int(write))
 tick=0
 edges=[]
 bytes_out=[]
 wire=bytearray()
 duration=divider*8
 def hook(machine,access,addr,size,value,data):
  nonlocal tick
  if addr==counter and access==UC_MEM_READ:
   machine.mem_write(addr,struct.pack('<I',(origin+tick)&0xffffffff))
   tick+=1
  if addr==status and access==UC_MEM_READ:
   complete=bytes_out[-1]+duration if bytes_out else 0
   flags=(128 if tick<complete+busy else 0)|(3 if tick>=complete else 0)
   machine.mem_write(addr,struct.pack('<I',flags))
  if addr==status+4:
   if access==UC_MEM_READ:
    assert tick>=bytes_out[-1]+duration
    machine.mem_write(addr,bytes([response[len(bytes_out)-1]]))
   else:
    bytes_out.append(tick)
    wire.append(value)
  if addr==bsrr and access!=UC_MEM_READ:
   edges.append((tick,value))
 cpu.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,hook)
 cpu.emu_start(address|1,stop,count=60000)
 assert cpu.reg_read(UC_ARM_REG_PC)==stop
 assert len(bytes_out)==12 and [e[1] for e in edges]==[16<<16,16],(edges,bytes_out)
 assert wire==command+checksum(command)+(payload+checksum(payload) if write else bytes([255])*8)
 if not write:assert cpu.mem_read(0x20000000,6)==payload
 assert cpu.reg_read(UC_ARM_REG_R0)==int(not corrupt)
 assert all(b-a>=duration for a,b in zip(bytes_out,bytes_out[1:]))
 assert edges[0][0]>=busy
 assert bytes_out[0]-edges[0][0]>=80
 assert edges[1][0]-bytes_out[-1]-duration-busy>=32
 assert tick-edges[1][0]>=80

def startup(section,entry):
 cpu=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS)
 for base,size in [(0x08000000,65536),(0x20000000,98304),(0xe0000000,65536),(0x40000000,0x22000),(0x48000000,0x3000)]:
  cpu.mem_map(base,size)
 cpu.mem_write(section['sh_addr'],section.data())
 cpu.reg_write(UC_ARM_REG_SP,0x20018000)
 ctrl=[]
 def observe(machine,access,addr,size,value,data):
  if addr==0x40013000:
   ctrl.append(value)
   machine.emu_stop()
 cpu.hook_add(UC_HOOK_MEM_WRITE,observe)
 cpu.emu_start(entry|1,stop,count=3000)
 assert len(ctrl)==1 and ctrl[0]&0x47==0x44
 return 2<<((ctrl[0]>>3)&7)

for name in ['target','hil','range']:
 debug=build/(name+'-symbols.elf')
 flags=['-DISOLATED_HIL'] if name=='hil' else ['-DRANGE_TEST'] if name=='range' else []
 subprocess.run([build/'packages/ziglang/zig.exe','cc','-target','thumb-freestanding-eabi','-mcpu=cortex_m4','-Os','-g','-Wall','-Wextra','-Werror','-I',build,'-nostdlib','-ffreestanding',*flags,'-T','flash.ld','target.c','-o',debug],check=True)
 with debug.open('rb') as f,(build/(name+'.elf')).open('rb') as g:
  symbols=ELFFile(f)
  code=ELFFile(g).get_section_by_name('.text')
  assert code.data()==symbols.get_section_by_name('.text').data()
  divider=startup(code,symbols.header.e_entry)
  assert divider==(16 if name=='range' else 32)
  address=symbols.get_section_by_name('.symtab').get_symbol_by_name('transfer')[0]['st_value']
  for write in [True,False]:
   for busy in [0,25,200]:
    for origin in [0,0xfffffff0]:
     test(code,address,write,busy,origin,divider)
     if not write:test(code,address,write,busy,origin,divider,True)
  print(name,16000//divider,'kHz nominal, 18 frame and chip select cases passed with matched machine code')
