"""Python 3.10+ | Offline Loon compiler. Reviewed lists only."""
import ipaddress, json, re
from pathlib import Path
from datetime import datetime
ROOT=Path(__file__).resolve().parent
cfg=json.loads((ROOT/'sources.json').read_text(encoding='utf8'))
version=cfg['version']

def lines(file):
    for l in (ROOT/file).read_text(encoding='utf8').splitlines():
        l=l.partition('#')[0].strip().lower()
        if l: yield l

def matches(d,parent):
    return d==parent or d.endswith('.'+parent)

def compile_list(file):
    kept=set()
    protect=set(lines('exclude.list'))
    for line in lines(file):
        kind,host=line.split(',')
        kind=kind.upper()
        if kind in ('DOMAIN','DOMAIN-SUFFIX'):
            if not re.fullmatch(r'(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}',host):
                raise ValueError(line)
            if host in {'com.cn','net.cn','org.cn','co.uk','co.jp','com.hk','qq.com','google.com','taobao.com','apple.com','jd.com','baidu.com','alibaba.com','snssdk.com'}:
                raise ValueError(line)
            if any(matches(host,p) or (kind=='DOMAIN-SUFFIX' and matches(p,host)) for p in protect):
                continue
        elif kind in ('IP-CIDR','IP-CIDR6') and file=='httpdns.list':
            net=ipaddress.ip_network(host)
            if not net.is_global or net.num_addresses!=1 or (net.version==6)!=(kind=='IP-CIDR6'):
                raise ValueError(line)
            host=str(net)
            if host in protect or str(net.network_address) in protect: continue
        else: raise ValueError(line)
        kept.add((kind,host))
    parents={host for k,host in kept if k=='DOMAIN-SUFFIX'}
    result=[]
    for k,h in sorted(kept):
        if any(matches(h,p) and (k!='DOMAIN-SUFFIX' or p!=h) for p in parents): continue
        result.append(f'{k},{h},REJECT'+(',no-resolve' if k.startswith('IP-') else ''))
    if not result:raise ValueError(file)
    return result

def build():
    ads=compile_list('ads.list')
    dns=compile_list('httpdns.list')
    for a in ads:
        for d in dns:
            x,y=a.split(',')[1],d.split(',')[1]
            if x==y or (a.startswith('DOMAIN-SUFFIX,') and matches(y,x)) or (d.startswith('DOMAIN-SUFFIX,') and matches(x,y)):
                raise ValueError((a,d))
    counts=f"{len(ads)} 条广告平台规则，{len(dns)} 条 HTTPDNS 规则"
    products=[
        ('AdBlock','基础广告拦截器',counts,[('广告平台',ads),('HTTPDNS',dns)]),
        ('BlockAdvertisers','广告平台拦截器',f'{len(ads)} 条广告平台规则，不含 HTTPDNS',[('广告平台',ads)]),
        ('BlockHTTPDNS','HTTPDNS 拦截器',f'{len(dns)} 条 HTTPDNS 规则，不改 DNS 设置',[('HTTPDNS',dns)])]
    for name,title,desc,sections in products:
        if name == 'AdBlock':
            desc = f"{cfg['release']} · {desc}。无需脚本或 HTTPS 解密。"
            revision = version
        else:
            desc = f'{desc}。纯规则测试版，无脚本和解密。'
            revision = cfg['split_version']
        release_date = datetime.strptime(revision.rsplit('.',1)[0],'%Y.%m.%d').date().isoformat()
        header=[f'#!name = {title}',f'#!desc = {desc}',
                '#!author = scccroom[https://github.com/scccroom]',
                '#!homepage = https://github.com/scccroom/Stash',
                '#!category = 去广告',f'#!date = {release_date}',f'#!version = {revision}',
                '', '# Derived and modified by scccroom, '+release_date+'. GPL-3.0-only. No warranty.',
                '# https://www.gnu.org/licenses/gpl-3.0.txt',
                '# Sources and corresponding code in the accompanying source package.']
        if name == 'AdBlock':
            header.insert(4, '#!icon = https://raw.githubusercontent.com/scccroom/Stash/main/Loon/AdBlock/TencentAd.png')
            header.append('# Icon: TencentAd.png by luestr/IconResource (CC BY-NC-SA 4.0, unchanged) https://creativecommons.org/licenses/by-nc-sa/4.0/')
            header.append('# https://github.com/luestr/IconResource/blob/173d41fe13f74590ab9449ee1ae1feb7be2f2b5b/Website_icon/120px/TencentAd.png')
        for repo,sha in cfg['upstream']:
            if repo.startswith('Virgil') and name=='BlockAdvertisers':continue
            if repo.startswith('sccc') and name=='BlockHTTPDNS':continue
            header.append(f'# https://github.com/{repo}/tree/{sha}')
        header += ['# '+l for l in (ROOT/'MIT.txt').read_text(encoding='utf8').splitlines()]
        body=header+['','[Rule]']
        for label,rules in sections:body+=['','# '+label]+rules
        (ROOT/(name+'.plugin')).write_text('\n'.join(body)+'\n',encoding='utf8')
    print(counts)
if __name__=='__main__':build()
