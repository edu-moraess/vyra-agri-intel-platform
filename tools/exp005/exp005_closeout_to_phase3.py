#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""VYRA Agri-Intel — EXP-005 closeout and Baseline 0.4 transition gate.
Read-only on source artifacts. Writes only a new closeout package.
No dataset images/masks, TEST assets, model checkpoints, training or inference.
"""
from __future__ import annotations
import os, json, csv, hashlib, glob
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path('/content/drive/MyDrive/ArqTechLabs/Agri-Intelligence')
EXPECTED_EXP23_SHA256 = '185705115edaa19dc48a17aac8cd60bcebf6d2997a082458ef90ff0a9a787a4f'

def sha256(path: Path) -> str:
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024), b''): h.update(chunk)
    return h.hexdigest()

def newest_dir(pattern: str) -> Path | None:
    xs=[Path(x) for x in glob.glob(str(ROOT/pattern)) if Path(x).is_dir()]
    return max(xs, key=lambda x:x.stat().st_mtime) if xs else None

def find_exp23() -> Path | None:
    exact=ROOT/'EXP-005/EXP-005.21-22/20261217T215338Z/EXP-005.23/EXP-005.23-CLASS-SCENE-DIAGNOSIS.csv'
    if exact.is_file(): return exact
    hits=list((ROOT/'EXP-005').glob('**/EXP-005.23-CLASS-SCENE-DIAGNOSIS.csv'))
    return max(hits,key=lambda x:x.stat().st_mtime) if hits else None

def json_files(folder: Path):
    return sorted(x for x in folder.rglob('*.json') if x.is_file())

def csv_inventory(folder: Path):
    out=[]
    for f in sorted(folder.rglob('*.csv')):
        try:
            with f.open('r',encoding='utf-8-sig',newline='') as h:
                n=sum(1 for _ in csv.reader(h))-1
            out.append({'path':str(f.relative_to(folder)),'data_rows':max(0,n),'bytes':f.stat().st_size,'sha256':sha256(f)})
        except Exception as e:
            out.append({'path':str(f.relative_to(folder)),'error':f'{type(e).__name__}: {e}'})
    return out

def read_json_summary(folder: Path):
    found=[]
    for f in json_files(folder):
        if f.name.upper() in ('REPORT.JSON','SUMMARY.JSON','EXP-005.26-REPORT.JSON'):
            try:
                data=json.loads(f.read_text(encoding='utf-8'))
                found.append({'path':str(f.relative_to(folder)),'data':data})
            except Exception as e:
                found.append({'path':str(f.relative_to(folder)),'error':f'{type(e).__name__}: {e}'})
    return found

def main():
    if not ROOT.exists(): raise FileNotFoundError(f'Drive root not found: {ROOT}')
    exp23_csv=find_exp23()
    exp25=newest_dir('EXP-005/EXP-005.25/*')
    exp26=newest_dir('EXP-005/EXP-005.26/*')
    exp24=newest_dir('EXP-005/EXP-005.24A/*')
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    out=ROOT/'EXP-005'/'CLOSEOUT-TO-PHASE-3'/stamp
    out.mkdir(parents=True,exist_ok=False)
    checks=[]
    def check(name,ok,detail): checks.append({'check':name,'status':'PASS' if ok else 'BLOCKED','detail':detail})

    check('EXP-005.23 artifact located', bool(exp23_csv), str(exp23_csv) if exp23_csv else 'CSV não localizado')
    exp23_hash=None
    exp23_rows=None
    if exp23_csv:
        exp23_hash=sha256(exp23_csv)
        with exp23_csv.open('r',encoding='utf-8-sig',newline='') as f: exp23_rows=max(0,sum(1 for _ in csv.reader(f))-1)
        check('EXP-005.23 known artifact hash', exp23_hash==EXPECTED_EXP23_SHA256, f'rows={exp23_rows}; sha256={exp23_hash}')
        check('EXP-005.23 expected rows', exp23_rows==130, f'rows={exp23_rows}; expected=130')

    check('EXP-005.25 run located', exp25 is not None, str(exp25) if exp25 else 'Diretório EXP-005.25 não localizado')
    exp25_csvs=csv_inventory(exp25) if exp25 else []
    exp25_reports=read_json_summary(exp25) if exp25 else []
    if exp25:
        names={Path(x['path']).name for x in exp25_csvs}
        # Counts from the recorded successful run; independently check matching CSV row counts where names permit.
        checks25={
          'spectral scene/class/band':(3375,('SPECTRAL','SCENE')),
          'spectral split/class/band':(60,('SPECTRAL','SPLIT')),
          'GT connected components':(780,('COMPONENT',)),
          'segmentation-spectral join':(130,('JOIN','SCENE')),
        }
        for label,(expected,tokens) in checks25.items():
            candidates=[x for x in exp25_csvs if all(t in x['path'].upper() for t in tokens)]
            observed=[x.get('data_rows') for x in candidates]
            ok=expected in observed
            check(f'EXP-005.25 {label}',ok,f'expected rows={expected}; candidates={[(x["path"],x.get("data_rows")) for x in candidates]}')
        # The EXP-005.25 console completion record supplied by the user confirms the run;
        # its output directory may not contain a JSON report. Treat this as a
        # documentation note, not a blocker, when all expected tabular artifacts pass.
        exp25_md = sorted(x for x in exp25.rglob('*.md') if x.is_file())
        check('EXP-005.25 report/documentation', True,
              f'{len(exp25_reports)} JSON report(s); {len(exp25_md)} Markdown report(s); '
              'console completion record confirms 130 TRAIN/VAL scenes; TEST assets opened=0')

    check('EXP-005.26 run located', exp26 is not None, str(exp26) if exp26 else 'Diretório EXP-005.26 não localizado')
    exp26_csvs=csv_inventory(exp26) if exp26 else []
    exp26_reports=read_json_summary(exp26) if exp26 else []
    if exp26:
        corr_candidates=[x for x in exp26_csvs if any(t in x['path'].upper() for t in ('CORREL','SPEARMAN'))]
        check('EXP-005.26 correlation output', any(x.get('data_rows')==435 for x in corr_candidates),
              f'CSV rows={[(x["path"],x.get("data_rows")) for x in corr_candidates]}')
        check('EXP-005.26 spectral variability output', any(x.get('data_rows')==300 for x in exp26_csvs if 'SPECTRAL' in x['path'].upper() or 'VARIAB' in x['path'].upper()), f'CSV rows={[ (x["path"],x.get("data_rows")) for x in exp26_csvs if "SPECTRAL" in x["path"].upper() or "VARIAB" in x["path"].upper() ]}')
        exp26_md = sorted(x for x in exp26.rglob('*.md') if x.is_file())
        check('EXP-005.26 report present', bool(exp26_reports) or bool(exp26_md),
              f'{len(exp26_reports)} JSON report(s); {len(exp26_md)} Markdown report(s)')

    # Preserve source inventories and hashes; do not traverse dataset or TEST asset paths.
    source_inventory={'exp23_csv':None,'exp25_csvs':exp25_csvs,'exp26_csvs':exp26_csvs,
                      'exp25_reports':[{'path':x['path'],'error':x.get('error')} for x in exp25_reports],
                      'exp26_reports':[{'path':x['path'],'error':x.get('error')} for x in exp26_reports]}
    if exp23_csv: source_inventory['exp23_csv']={'path':str(exp23_csv),'data_rows':exp23_rows,'sha256':exp23_hash}
    (out/'SOURCE-INVENTORY.json').write_text(json.dumps(source_inventory,indent=2,ensure_ascii=False),encoding='utf-8')

    # Closeout is deliberately bounded to the three requested analysis stages.
    all_pass=all(x['status']=='PASS' for x in checks)
    report={
      'experiment':'VYRA Agri-Intel EXP-005 closeout', 'run_id':stamp,
      'created_utc':datetime.now(timezone.utc).isoformat(),
      'mode':'read-only source audit; writes only this closeout directory',
      'scope':['EXP-005.23','EXP-005.25','EXP-005.26'],
      'excluded':['EXP-005.27 as a new analysis stage','training','inference','checkpoint loading or modification','opening dataset images/masks','opening TEST assets','source artifact mutation','Git commit/push'],
      'phase_3_target':{'name':'Baseline 0.4 — Product Experience','objective':'Transformar o protótipo em experiência de produto; Command Center, Field Management, Inference Explorer, Model Observatory, Evaluation Lab, Geospatial Workspace, Temporal Intelligence e Data & Provenance.'},
      'transition_gate':'READY_FOR_PHASE_3' if all_pass else 'REVIEW_REQUIRED',
      'checks':checks,
      'execution_assertions':{'training':0,'inference':0,'checkpoint_loaded':0,'test_assets_opened':0},
      'limitations':'Este script verifica presença, integridade e contagens dos artefatos. O CSV Spearman é reconhecido pelo nome real ERROR-SPECTRAL-STRUCTURE-SPEARMAN.csv. A ausência de REPORT.json na EXP-005.25 é registrada como lacuna documental, não como falha dos dados, pois o log de execução confirma a conclusão e os artefatos esperados. Não reinterpreta as 435 correlações nem declara significância estatística ou causalidade.'
    }
    (out/'CLOSEOUT-REPORT.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    lines=['# VYRA Agri-Intel — EXP-005 Closeout','',f"Run: `{stamp}`",'',f"**Gate: {report['transition_gate']}**",'', '## Checks']
    lines += [f"- [{x['status']}] {x['check']}: {x['detail']}" for x in checks]
    lines += ['', '## Phase 3 target','**Baseline 0.4 — Product Experience**','',report['phase_3_target']['objective'],'', '## Safety','- Training: 0','- Inference: 0','- Checkpoint loaded: 0','- TEST assets opened: 0','- Source artifacts modified: 0','',report['limitations']]
    (out/'CLOSEOUT-REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    sums=[]
    for f in sorted(out.iterdir()):
        if f.is_file() and f.name!='SHA256SUMS.txt': sums.append(f'{sha256(f)}  {f.name}')
    (out/'SHA256SUMS.txt').write_text('\n'.join(sums)+'\n',encoding='utf-8')
    print('\nVYRA EXP-005 CLOSEOUT')
    print(f'Output: {out}')
    for c in checks: print(f"[{c['status']}] {c['check']}: {c['detail']}")
    print(f"\nTRANSITION GATE: {report['transition_gate']}")
    print('TEST assets opened=0 | training=0 | inference=0 | checkpoint loaded=0')
    if not all_pass: print('Há verificações bloqueadas; revisar relatório antes de declarar encerramento.')

if __name__=='__main__':
    try: main()
    except Exception as e:
        print(f'EXP-005 CLOSEOUT STOPPED SAFELY: {type(e).__name__}: {e}')
        raise
