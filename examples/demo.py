"""Reproduce the synthetic workshop example from the repository root."""
from pathlib import Path
import json, subprocess, sys, tempfile, math

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    output = Path(tmp) / 'result.json'
    subprocess.run([sys.executable, str(root/'scripts/run_python.py'),
                    str(root/'examples/paired.csv'), str(output), 'paired',
                    '--approved', '--y','post','--x','pre','--id','id','--n','8'],check=True)
    result=json.loads(output.read_text(encoding='utf8'))
    expected = {'N_input':9, 'N':8, 'excluded':1, 'mean_difference':2, 'df':7, 't':math.sqrt(56/3)}
    for k,v in expected.items():
        if not math.isclose(result[k],v,rel_tol=1e-8):
            raise SystemExit('Unexpected '+k)
    if not (0.0034 < result['p'] < 0.0036 and round(result['CI95'][0],2)==.91 and round(result['CI95'][1],2)==3.09):
        raise SystemExit('Unexpected p or interval')
    print(json.dumps(result,ensure_ascii=False,indent=2))
    print('PASS — 9 records / 8 pairs / +2.00 points')
