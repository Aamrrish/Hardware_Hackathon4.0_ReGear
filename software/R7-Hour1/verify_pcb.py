"""Cross-check firmware pins against a fresh KiCad netlist, PCB pads and GLYPH pin map."""
from pathlib import Path
import csv, re, os, shutil, subprocess, tempfile
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parent
PCB=ROOT.parents[1]/'pcb_design'

def check(a,b,where):
    if a!=b:
        raise ValueError(f'{where}: {a!r} != {b!r}')

def verify():
    cli=shutil.which('kicad-cli') or Path(os.environ['LOCALAPPDATA'])/'Programs/KiCad/10.0/bin/kicad-cli.exe'
    with tempfile.TemporaryDirectory() as folder:
        output=Path(folder)/'arm.xml'
        subprocess.run([cli,'sch','export','netlist','--format','kicadxml','-o',output,
                        PCB/'ReGearArm.kicad_sch'],check=True)
        root=ET.parse(output)
    check(root.findtext('design/sheet/title_block/rev'),'E','schematic revision')
    schematic={(p.get('ref'),int(p.get('pin'))):net.get('name').strip('/')
               for net in root.findall('nets/net') for p in net.findall('node')}
    layout=(PCB/'ReGearArm.kicad_pcb').read_text(encoding='utf8')
    check(re.search(r'\(rev "([^"]+)"',layout)[1],'E','PCB revision')
    pads={}
    for fp in re.split(r'^\t\(footprint ',layout,flags=re.M)[1:]:
        ref=re.search(r'\(property "Reference" "([^"]+)"',fp)[1]
        for pad in re.split(r'^\t\t\(pad ',fp,flags=re.M)[1:]:
            pin=re.match(r'"(\d+)"',pad)
            net=re.search(r'\(net "([^"]+)"',pad.split('\n\t\t)')[0])
            if pin and net:
                pads[ref,int(pin[1])]=net[1].strip('/')
    pins={}
    with (PCB/'reports/GD001-pin-map.csv').open(encoding='utf-8-sig') as f:
        for row in list(csv.reader(f))[1:]:
            if row[3].isdigit() and row[6]!='-':
                pins[row[6]]=(int(row[0]),int(row[3]))
    profile=(ROOT/'firmware/R7Controller/Profile.h').read_text()
    def trace(ref,pin,name):
        for source,table in [('layout',pads),('schematic',schematic)]:
            check(table.get((ref,pin)),name,f'{source} {ref}.{pin}')
    def signal(net):
        pin,gpio=pins[net]
        trace('U1',pin,net)
        return gpio
    for ref,pin,net in [('J2',1,'VM5'),('J2',2,'C3_5V'),('J3',1,'TX21'),('J3',2,'B4'),('R1',1,'SW_A'),('R1',2,'HOME_A'),
                       ('R3',1,'SW_Z'),('R3',2,'HOME_Z'),('J1',1,'VM5'),('J1',2,'GND')]:
        trace(ref,pin,net)
    for n,(field,nets) in enumerate([
        ('YAW','VM5 A1 A2 A3 A4 GND'),('SPIN','VM5 B1 B2 B3 B4 GND'),
        ('LIFT_SERVO','GND VM5 LIFT'),('AUX_UNUSED','GND VM5 AUX'),
        ('SPARE_UNUSED','GND VM5 SPARE'),('HOME_YAW','SW_A GND'),
        ('HOME_LIFT','SW_Z GND'),('SEAT','SEAT GND'),('ID','ID GND')]):
        ref='J'+str([4,5,8,9,10,11,12,13,14][n])
        io=[]
        for pin,net in enumerate(nets.split(),1):
            trace(ref,pin,net)
            if net not in ('VM5','GND'):
                io.append(signal({'SW_A':'HOME_A','SW_Z':'HOME_Z','B4':'TX21'}.get(net,net)))
        value=re.search(r'PIN_'+field+r'(?:\[4\])?\s*=\s*([^;]+);',profile)[1]
        check([int(x) for x in re.findall(r'\d+',value)],io,ref)
        print(ref,field,io)
    print('Rev E connector, module and firmware signals match.')

if __name__=='__main__':
    verify()
