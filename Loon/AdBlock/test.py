from pathlib import Path
from collections import Counter
from ipaddress import ip_network
from build import ROOT,build,matches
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
def test():
    ads,dns,allrules=map(parse,['BlockAdvertisers','BlockHTTPDNS','AdBlock'])
    assert ads+dns==allrules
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
