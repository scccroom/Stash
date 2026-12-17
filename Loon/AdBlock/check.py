"""Compare candidate changes. No edits to the approved lists or plugins."""
import json, re, sys, difflib, concurrent.futures
from urllib.request import urlopen,Request
from build import ROOT,cfg,compile_list
def fetch(url):
    with urlopen(Request(url,headers={'User-Agent':'Loon-rule-review'}),timeout=25) as res:
        s=res.read(2_000_001)
    if not s or len(s)>2_000_000 or b'<html' in s.lower():raise ValueError(url)
    return s.decode('utf8')
def collect(get):
    jobs=[(0,'data/'+x) for x in cfg['v2files']]+[(1,'ruleset/HTTPDNS.Block.list'),(2,'Gamersky_AdBlock_Loon.plugin')]
    def parse(job):
        i,path=job
        text=get(i,path)
        results=[]
        for l in text.splitlines():
            l=l.partition('#')[0].strip()
            if not l:continue
            if i==0:
                if l.startswith('include:'):continue
                if '@ads' not in l.split() and path!='data/category-ads':continue
            elif i==1:
                if not l.startswith(('IP-','DOMAIN')):continue
            else:
                if not l.startswith('DOMAIN') or 'gamersky.com' in l:continue
            results.append(path+' '+l)
        if not results: raise ValueError(path)
        return results
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        return sorted(set(x for group in pool.map(parse,jobs) for x in group))
def review_ips(old, new):
    def addresses(records):
        return {line.split(' ', 1)[1].split(',', 2)[1] for line in records
                if line.startswith('ruleset/HTTPDNS.Block.list IP-CIDR')}
    active = {row.split(',')[1] for row in compile_list('httpdns.list')
              if row.startswith('IP-CIDR')}
    for addr in sorted((addresses(old) - addresses(new)) & active):
        print('Review active IP removed upstream:', addr)

def main():
    old=(ROOT/'upstream.txt').read_text(encoding='utf8').splitlines()
    if not old or old != sorted(set(old)):
        raise ValueError('Invalid baseline')
    if sys.argv[1:] == ['--offline']:
        print('Offline: upstream not checked. Validating local rules only.')
        from test import test
        test()
        return
    if sys.argv[1:]:
        raise SystemExit('Usage: check.py [--offline]')
    revisions=[]
    for (repo,_),branch in zip(cfg['upstream'],['master','main','main']):
        sha=json.loads(fetch(f'https://api.github.com/repos/{repo}/commits/{branch}'))['sha']
        if not re.fullmatch('[a-f0-9]{40}',sha):raise ValueError(sha)
        revisions.append((repo,sha))
    def get(i,path):
        repo,sha=revisions[i]
        return fetch(f'https://raw.githubusercontent.com/{repo}/{sha}/{path}')
    new=collect(get)
    print(json.dumps(revisions))
    review_ips(old, new)
    delta=list(difflib.unified_diff(old,new,'baseline','candidate',lineterm='',n=0))
    print('\n'.join(delta) if delta else 'No change in compared records.')
    if delta:
        (ROOT/'candidate.txt').write_text('\n'.join(new)+'\n',encoding='utf8')
if __name__=='__main__':main()
