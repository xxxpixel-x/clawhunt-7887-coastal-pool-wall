"""Verify later frames from the fully assembled A scene."""
from run import V,bl
import time,sys,subprocess
run=sys.argv[1]
assert run.isidentifier()
R=V/'runs'/run
start=time.monotonic()
while not (R/'01_project/A.blend').exists() or not (R/'03_cache/analysis/display_A.csv').exists():
    if time.monotonic()-start>2400:raise TimeoutError(run)
    time.sleep(4)
def render(args):
    bl(run,'A','render',R/'01_project/A.blend',args,threads=6)
def review(action):
    subprocess.run([sys.executable,'-B',V/'tools/review.py',run,action],check=True)
if sys.argv[2]=='tail':
    render(['drawdown',384,312,336,288,258,234,360])
    review('tail')
    for mode in ('mist_on','mist_off'):
        render([mode,384])
    review('spray')
else:
    lo,hi=map(int,sys.argv[2:])
    render(['screen',*range(lo,hi+1)])
