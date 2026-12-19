"""Windows operator console for the separately compiled R7_REPAIR firmware.
No connection is made when imported. No automatic stepping or reconnect.
"""
import http.client
import json
from pathlib import Path
import re
import time
from urllib.parse import urlencode

def exchange(token=None,op=None,prev=None):
    c=http.client.HTTPConnection('192.168.4.1',80,timeout=.40)
    try:
        if op is None:
            c.request('GET','/v1/status')
        else:
            msg=dict(op=op)
            if op!='stop':
                msg.update(boot=prev['boot'],seq=prev['seq']+1)
                if op=='next':
                    msg['point']=prev['point']
            c.request('POST','/v1/command',urlencode(msg),
                      {'Content-Type':'application/x-www-form-urlencoded','X-R7-Key':token})
        r=c.getresponse()
        if r.status!=200:
            raise RuntimeError(f'Controller refused {op} ({r.status})')
        s=json.loads(r.read(1600))
        if s.get('board')!='R7-RevE' or s.get('firmware')!='R7-E-2' or s.get('repair')!=1:
            raise RuntimeError('Expected the supervised Rev E repair firmware.')
        if op and op!='stop':
            if s['boot']!=msg['boot'] or s['seq']!=msg['seq'] or s['fault'] or not s['armed']:
                raise RuntimeError('Control lost or fault: '+s['state'])
        return s
    finally:
        c.close()

def prompt(s):
    if s['busy']:return ''
    if not s['homed']:return 'HOME'
    if s['point']==s['total']:return 'DONE'
    return 'NEXT '+str(s['point']+1)

def main():
    import msvcrt
    s=exchange()
    print('Rev E service:',s['state'],'| points:',s['total'])
    if not s['routeReady'] or not s['ready'] or s['fault'] or s['armed'] or s['settled']!=15:
        raise RuntimeError('Requires a verified route, settled switches and a fresh disarmed controller.')
    keys=(Path(__file__).resolve().parent/'firmware/R7Controller/LocalKeys.h').read_text('ascii')
    token=re.search(r'#define R7_TOKEN "([a-f0-9]+)"',keys).group(1)
    print('Independent isolation required. Arm commands the start pulse. Stop with Esc.')
    print('Confirm mechanical support, clear path, empty tool, wrist index, jumpers and start position.')
    if input('Type ARM to enable the lift: ').strip()!='ARM':return
    last=None
    entry=''
    try:
        s=exchange(token,'arm',s)
        pulse=time.monotonic()
        while True:
            wanted=prompt(s)
            if wanted!=last:
                entry=''
                last=wanted
                if wanted=='DONE':
                    print('Last position reached. Inspect the assembly.')
                    break
                if wanted:
                    if wanted!='HOME':
                        print(f"Stage {s['stage']}, point {s['point']+1}/{s['total']}  {s['next']}")
                    print('Inspect tool, part and clearance. Type',wanted,'and Enter, or Esc to abort.')
                else:
                    print('Moving:',s['state'])
            if time.monotonic()-pulse>=.24:
                s=exchange(token,'pulse',s)
                pulse=time.monotonic()
                continue
            if msvcrt.kbhit():
                key=msvcrt.getwch()
                if key=='\x1b':break
                if not wanted:continue
                if key=='\r':
                    print()
                    if entry==wanted:
                        s=exchange(token,'home' if wanted=='HOME' else 'next',s)
                    else:
                        print('No movement. Expected',wanted)
                    entry=''
                elif key=='\b' and entry:
                    entry=entry[:-1]
                    print('\b \b',end='',flush=True)
                elif key.isprintable() and len(entry)<20:
                    entry+=key.upper()
                    print(key.upper(),end='',flush=True)
            else:
                time.sleep(.015)
    finally:
        try:
            stopped=exchange(token,'stop')
            if stopped['armed'] or not stopped['fault']:raise RuntimeError('Stop unconfirmed')
            print('Stop latched. Lift PWM may remain active.')
        except Exception:
            print('STOP UNCONFIRMED. Use independent isolation.')
            raise

if __name__=='__main__':
    try: main()
    except (OSError,ValueError,RuntimeError,KeyError,http.client.HTTPException) as e:
        raise SystemExit(str(e))
