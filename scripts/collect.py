"""Collect documented public GitHub Actions API data; no secrets persisted."""
import argparse, csv, json, subprocess, os, datetime, concurrent.futures, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPOS=['pallets/flask','pytest-dev/pytest','pandas-dev/pandas','numpy/numpy','scikit-learn/scikit-learn','django/django','fastapi/fastapi','psf/requests','python/cpython','pallets/jinja','pydantic/pydantic','encode/httpx']
def fetch(pair):
    repo,p=pair
    url=f'https://api.github.com/repos/{repo}/actions/runs?per_page=100&page={p}'
    cmd=['curl','-fsSL','--retry','1','--max-time','30','-H','Accept: application/vnd.github+json']
    if os.getenv('GITHUB_TOKEN'): cmd+=['-H','Authorization: Bearer '+os.environ['GITHUB_TOKEN']]
    try:
        d=json.loads(subprocess.check_output(cmd+[url],stderr=subprocess.PIPE))
        runs=d['workflow_runs']; rows=[]
        for r in runs:
            c=r.get('head_commit') or {}
            message=c.get('message') or ''
            title=r.get('display_title') or ''
            # Store only derived message features, not author details or raw messages.
            rows.append(dict(repository=repo,run_id=r['id'],workflow_id=r.get('workflow_id'),workflow_name=r.get('name'),workflow_path=r.get('path'),run_number=r.get('run_number'),attempt=r.get('run_attempt'),head_sha=r.get('head_sha'),head_branch=r.get('head_branch'),event=r.get('event'),created_at=r.get('created_at'),updated_at=r.get('updated_at'),run_started_at=r.get('run_started_at'),status=r.get('status'),conclusion=r.get('conclusion'),commit_timestamp=c.get('timestamp'),message_length=len(message),message_words=len(message.split()),title_length=len(title),is_fork=int((r.get('head_repository') or {}).get('full_name')!=repo) if r.get('head_repository') else None))
        return rows,dict(url=url,records=len(rows),ok=True)
    except Exception as exc: return [],dict(url=url,records=0,ok=False,error=str(exc)[:160])
def main():
    p=argparse.ArgumentParser();p.add_argument('--pages',type=int,default=5);p.add_argument('--output',type=Path,default=ROOT/'data/raw/github_runs.csv');a=p.parse_args()
    pairs=[(r,i) for r in REPOS for i in range(1,a.pages+1)]
    rows=[]; log=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        for rs,entry in ex.map(fetch,pairs):
            rows.extend(rs);log.append(entry);print(entry,flush=True)
    if not rows: raise SystemExit('No API records received; use the bundled snapshot.')
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    manifest={'source':'GitHub REST API list workflow runs for a repository','retrieved_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'requests':log,'raw_rows':len(rows),'sha256':hashlib.sha256(a.output.read_bytes()).hexdigest(),'note':'A moving latest-page snapshot; bundled CSV is the fixed reproducibility input. Public records; no tokens or author data saved.'}
    a.output.with_suffix('.manifest.json').write_text(json.dumps(manifest,indent=2))
if __name__=='__main__':main()
