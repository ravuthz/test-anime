"""quick.py SAMPLES SCALE id:views:dev ... : rebuild the named characters together, then render only the named views (one GPU lane, one CPU lane)."""
import subprocess, sys, os, threading, time
S, K = sys.argv[1:3]; J = [a.split(':') for a in sys.argv[3:]]; T = time.time(); done = {j[0]: threading.Event() for j in J}; BASH = r'C:\Program Files\Git\bin\bash.exe'
def sh(*a): r = subprocess.run([BASH, 'run.sh', *a], capture_output=True, text=True); print(r.stdout.strip()) if r.stdout.strip() else None
def build(i): sh('58', '1', 'build.py', i) if '-nobuild' not in os.environ.get('Q', '') else None; done[i].set(); print('%.0f s built %s' % (time.time() - T, i), flush=True)
def lane(d):
    for i, v, dev in J:
        if dev == d: done[i].wait(); sh('55', '1', 'sheet.py', f'{i} {d} {S} {K} {v}'); print('%.0f s drawn %s %s' % (time.time() - T, i, v), flush=True)
ts = [threading.Thread(target=build, args=(j[0],)) for j in J] + [threading.Thread(target=lane, args=(d,)) for d in ('gpu', 'cpu')]
[t.start() for t in ts]; [t.join() for t in ts]
