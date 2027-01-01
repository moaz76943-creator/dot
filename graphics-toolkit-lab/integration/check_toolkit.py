"""Run local integrity + deterministic source tests. No network or installations."""
import pathlib,subprocess,json,time,os
ROOT=pathlib.Path(__file__).resolve().parents[1]
checks=[
 ('vendor-integrity',['python3','verify_vendor.py'],ROOT/'vendor'),
 ('vendor-negative-tests',['python3','-m','unittest','-v','test_verify_vendor'],ROOT/'vendor'),
 ('core-unit-tests',['node','--test','tests/timing.test.mjs'],ROOT/'core'),
 ('upstream-integrity',['python3','verify_upstream.py'],ROOT/'upstream-audit'),
 ('upstream-negative-tests',['python3','-m','unittest','-v','test_verify_upstream'],ROOT/'upstream-audit'),
 ('performance-fixtures',['nice','-n','15','python3','-m','unittest','-v','test_performance'],ROOT/'performance')
]
results=[]
for name,argv,cwd in checks:
 start=time.monotonic();p=subprocess.run(argv,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
 result={'name':name,'exit_code':p.returncode,'elapsed_s':round(time.monotonic()-start,3),'output_tail':p.stdout[-2500:]}
 results.append(result);print(name,p.returncode,flush=True)
contract=json.loads((ROOT/'integration/scene-contract.json').read_text())
assert contract['fps']==30 and contract['output']['crf']==18 and contract['quality']['music'] is False
out={'all_pass':all(x['exit_code']==0 for x in results),'checks':results,'scope':'local source integrity, unit tests and measured performance fixtures only; no production approval'}
(ROOT/'integration/verification.json').write_text(json.dumps(out,indent=2))
raise SystemExit(0 if out['all_pass'] else 1)
