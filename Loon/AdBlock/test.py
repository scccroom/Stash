from pathlib import Path
from collections import Counter
from ipaddress import ip_network
from build import ROOT,cfg,matches,compile_list,lines
import hashlib
import re

def release_checks(rows):
    text=(ROOT/'AdBlock.plugin').read_text(encoding='utf8')
    body=text[text.index('[Rule]'):]
    digest=hashlib.sha256(body.encode('utf8')).hexdigest()
    assert digest==cfg['rules_sha256'], f'Rule changes require review: {digest}'
    assert f"#!version = {cfg['version']}\n" in text
    assert f"#!desc = {cfg['release']} · " in text and '测试版' not in text
    assert text.count('#!icon = https://')==1
    bank=ROOT.parent.parent/'BankVPNGuard_Loon.plugin'
    if not bank.exists():
        print('Bank cross-check skipped: standalone copy')
        return
    data=bank.read_text(encoding='utf8')
    direct=re.findall(r'^(DOMAIN(?:-SUFFIX)?),([^,]+),DIRECT$',data,re.M)
    assert direct, 'No bank domains parsed'
    for kind,host in direct:
        assert not hit(rows,host),host
        if kind=='DOMAIN-SUFFIX':
            assert not any(matches(d,host) for k,d,*_ in rows if k.startswith('DOMAIN')),host
    ips=[ip_network(h) for k,h,*_ in rows if k.startswith('IP-')]
    for addr in re.findall(r'IP-CIDR6?,([0-9a-fA-F.:/]+),',data):
        target=ip_network(addr)
        assert not any(x.version==target.version and x.overlaps(target) for x in ips),addr
    print('Bank direct domains checked:',len(direct))

def parse(name):
    data=(ROOT/(name+'.plugin')).read_text(encoding='utf8').splitlines()
    assert [s for s in data if s.startswith('[')]==['[Rule]']
    rows=[s.split(',') for s in data if s and s[0] not in '[#']
    for row in rows:
        k,h,*action=row
        if k in ['IP-CIDR','IP-CIDR6']:
            assert action==['REJECT','no-resolve'] and ip_network(h).num_addresses==1
        else:
            assert k in ['DOMAIN','DOMAIN-SUFFIX'] and action==['REJECT']
    assert len(rows)==len(set(map(tuple,rows)))
    return rows
def hit(rows,x):
    return any((k=='DOMAIN' and x==h) or (k=='DOMAIN-SUFFIX' and matches(x,h)) for k,h,*_ in rows)
def check_protected(rows):
    domains = [h for k,h,*_ in rows if k.startswith('DOMAIN')]
    networks = [ip_network(h) for k,h,*_ in rows if k.startswith('IP-')]
    for entry in lines('exclude.list'):
        try:
            target = ip_network(entry)
        except ValueError:
            assert not hit(rows, entry), entry
            assert not any(matches(h, entry) for h in domains), entry
        else:
            assert not any(n.overlaps(target) for n in networks if n.version == target.version), entry

    for host in (
        'apps.apple.com music.apple.com buy.itunes.apple.com bag.itunes.apple.com '
        'api.music.apple.com chatgpt.com auth.openai.com gemini.google.com '
        'web.telegram.org api.telegram.org raw.githubusercontent.com api.github.com '
        'www.youtube.com www.gamersky.com'
    ).split():
        assert not hit(rows, host), host

def test():
    ads,dns,allrules=map(parse,['BlockAdvertisers','BlockHTTPDNS','AdBlock'])
    assert ads+dns==allrules
    check_protected(allrules)
    for name, rows in [('ads.list', ads), ('httpdns.list', dns)]:
        assert compile_list(name) == [','.join(row) for row in rows], name
    release_checks(allrules)
    for h in 'sdk.e.qq.com mi.gdt.qq.com mobads.baidu.com open.e.kuaishou.com api.pangolin-sdk-toutiao.com pagead2.googlesyndication.com ads.unity3d.com'.split():
        assert hit(ads,h),h
    for h in 'httpdns.alicdn.com dns.jd.com httpdns.baidu.com dns.weixin.qq.com httpdns.bilivideo.com a.httpdns.pro'.split():
        assert hit(dns,h),h
    for h in 'qq.com push.qq.com mpush.qq.com wx.qq.com wxpay.weixin.qq.com api.mch.weixin.qq.com www.alipay.com m.taobao.com g.click.taobao.com s.click.taobao.com h5api.m.taobao.com www.google.com www.googleadservices.com youtubei.googleapis.com rr1.googlevideo.com api.gamersky.com api.apple.com appleid.apple.com gateway.push.apple.com www.douyin.com i.snssdk.com www.xiaohongshu.com dns.alidns.com dns.google doh.pub cloudflare-dns.com notgdt.qq.com gdt.qq.com.example.com'.split():
        assert not hit(allrules,h),h
    for addr in '223.5.5.5 223.6.6.6 1.12.12.12 119.29.29.29 1.1.1.1 8.8.8.8 203.107.1.2'.split():
        assert not any(str(ip_network(h).network_address)==addr for k,h,*_ in dns if k.startswith('IP-'))
    print('OK',len(ads),len(dns),Counter(r[0] for r in dns))
if __name__=='__main__':test()
