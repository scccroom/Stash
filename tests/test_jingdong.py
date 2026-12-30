"""Offline contract for the Loon JD subscription. Run python3 tests/test_jingdong.py
with jq on PATH. Synthetic JSON only. Does not emulate Loon or a live JD client.
"""
import itertools
import json
from pathlib import Path
import re
import subprocess
import unittest


PLUGIN = Path(__file__).resolve().parents[1] / "Loon" / "JingDong-AdBlock.plugin"
URL = "https://api.m.jd.com/client.action"
START = "?functionId=startup"


class JingDong(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = PLUGIN.read_text(encoding="utf-8")
        cls.rules = []
        block = cls.text.split("[Rewrite]")[1].split("[Mitm]")[0]
        for line in block.splitlines():
            if not line or line.startswith("#"):
                continue
            rx, expr = line.split(" response-body-json-jq '")
            if not expr.endswith("'"):
                raise ValueError("unterminated jq filter")
            cls.rules.append((re.compile(rx, re.I), expr[:-1]))

    def matching(self, suffix):
        return [jq for rx, jq in self.rules if rx.search(URL + suffix)]

    def check(self, suffix, original, expected):
        """Require a single matching rule and the same result on a second pass."""
        matching = self.matching(suffix)
        self.assertEqual(len(matching), 1, suffix)
        for obj in (original, expected):
            result = subprocess.run(
                ["jq", "-c", matching[0]], input=json.dumps(obj), text=True,
                capture_output=True, check=True, timeout=5,
            )
            self.assertEqual(json.loads(result.stdout), expected, suffix)

    def test_scope(self):
        self.assertNotIn("[Script]", self.text)
        self.assertEqual(self.text.split("[Mitm]")[1].strip(),
                         "hostname = api.m.jd.com, beta-api.m.jd.com, squnit-api.m.jd.com")
        self.assertNotIn("360buyimg.com", self.text.split("[Rule]")[1].split("[Rewrite]")[0])
        for name in ("cart", "payFinish", "login", "receiveCoupon", "myOrderInfo",
                     "orderTrackBusiness", "uniformRecommend", "uniformRecommend6",
                     "startOrder", "startupX"):
            q = "functionId=" + name
            for url in ("?" + q, START + "&" + q, "?" + q + "&functionId=basicConfig"):
                self.assertFalse(self.matching(url), url)

    def test_config(self):
        def config(value):
            return {"data": {"JDAdsCore": {"adDegradationConfig": {"degraded": value}},
                             "JDCart": {"enabled": 1}}}
        q = "?functionId=basicConfig"
        for suffix in ("", "?", q, q + "&a=1&functionId=basicConfig"):
            for before, after in (("0", "1"), (0, 1), ("other", "other")):
                self.check(suffix, config(before), config(after))

    def test_start(self):
        data = {"requestStartMins": "10", "images": ["ad"], "showTimesDaily": 2,
                "fixedDisplayTime": "4", "other": {"images": ["keep"]}}
        clean = dict(data, images=[], showTimesDaily=0, fixedDisplayTime="0")
        for suffix in ("", "?", "?functionId=start", START,
                       START + "&functionId=startup", "?a=1&functionId=startup&v=2"):
            self.check(suffix, data, clean)
            self.check(suffix, {"data": data}, {"data": clean})
        self.check(START, {"images": [1]}, {"images": []})
        self.check("?", {"data": {"result": data}}, {"data": {"result": clean}})
        self.check("?", {"result": [data, {"images": [1]}]},
                   {"result": [clean, {"images": [1]}]})
        self.check("?", {"splashImages": [1], "images": [2]},
                   {"splashImages": [], "images": [2]})

    def test_splash_matrix(self):
        media = ("images", "imagesV2", "adList", "adImages", "splashImages",
                 "splashAd", "startImages", "controlMaterials")
        timers = ("showTimesDaily", "fixedDisplayTime", "countdown")
        intervals = ("requestStartMins", "showStartMins")
        samples, expected = [], []
        for key, timer, interval, cast in itertools.product(media, timers, intervals, (str, int)):
            obj = {key: ["ad"], timer: cast(3), interval: cast(30), "other": {"images": [1]}}
            samples.append(json.dumps(obj))
            new_interval = cast(30 if interval == "requestStartMins" else 999999)
            expected.append({**obj, key: [], timer: cast(0), interval: new_interval})
        for suffix in ("", "?", START, "?functionId=start", START + "&functionId=startup"):
            expr, = self.matching(suffix)
            result = subprocess.run(
                ["jq", "-c", expr], input="\n".join(samples), text=True,
                capture_output=True, check=True, timeout=5,
            )
            self.assertEqual([json.loads(row) for row in result.stdout.splitlines()], expected)

    def test_shared_endpoint(self):
        photos = {"images": ["sku.jpg"], "countdown": 30, "showTimesDaily": 1,
                  "isNewCarousel": 1, "fixedDisplayTime": 5}
        for suffix in ("", "?"):
            for obj in ({"images": [1], "countdown": 10}, {"data": {"images": ["sku"]}},
                        {"orderId": "1", "data": photos}, {"result": dict(photos, skuId="1")},
                        {"data": [dict(photos, couponId="1")]}, {"success": False, "data": photos}):
                self.check(suffix, obj, obj)

    def test_coupons_and_promotions(self):
        ad = {"adFlag": "1"}
        coupon = {"adFlag": "1", "data": {"couponId": "2"}}
        pop = "?functionId=queryPagePopWindow"
        obj = {"code": 0, "isShow": 1, "result": coupon}
        self.check(pop, obj, obj)
        self.check(pop, dict(obj, result=ad), dict(obj, isShow=0, result={}))
        self.check("?functionId=welcomeHome", {"floorList": [ad, coupon]},
                   {"floorList": [coupon]})
        item = {"skuId": "123", "title": "Product"}
        self.check("?functionId=uniformRecommend9", {"wareInfoList": [ad, item], "hasNext": True},
                   {"wareInfoList": [item], "hasNext": True})
        self.check("?functionId=searchBoxWord", {"code": 0, "data": ["ad"], "history": [1]},
                   {"code": 0, "data": [], "history": [1]})
        self.check("?functionId=wareBusiness", dict(item, liveInfo={"title": "直播讲解"}), item)


    def test_shared_business_beats_generic_timers(self):
        photos = {"images": ["sku.jpg"], "imagesV2": ["sku2.jpg"], "countdown": 30,
                  "requestStartMins": 10, "showTimesDaily": 2}
        for suffix in ("", "?"):
            for key in ("orderId", "skuId", "wareId", "cartInfo", "couponId", "couponList", "coupon"):
                obj = {key: "1", "data": photos}
                self.check(suffix, obj, obj)
            item = {"skuId": 1, "showStartMins": 1, "images": ["sku"]}
            self.check(suffix, item, item)
            mixed = dict(photos, orderId=1, splashAd={"url": "ad"}, adImages=["ad"])
            self.check(suffix, mixed, dict(mixed, splashAd={}, adImages=[]))
            obj = {"result": [item, photos]}
            self.check(suffix, obj, {"result": [item, dict(photos, images=[], imagesV2=[],
                                                         countdown=0, showTimesDaily=0)]})

    def test_shared_alternate_business_ids(self):
        fields = {"images": ["product"], "requestStartMins": 30, "countdown": 10}
        for key in ("productId", "orderNo", "sku"):
            item = {key: 123, **fields}
            for suffix in ("", "?"):
                self.check(suffix, {"data": item}, {"data": item})
                self.check(suffix, {key: 123, "result": fields}, {key: 123, "result": fields})
                mixed = dict(item, splashAd={"url": "ad"}, adImages=["ad"])
                self.check(suffix, {"data": [mixed]},
                           {"data": [dict(mixed, splashAd={}, adImages=[])]})
            self.check(START, item, dict(item, images=[], countdown=0))

    def test_explicit_start_stays_strong(self):
        obj = {"skuId": 1, "images": ["ad"], "showStartMins": "1", "requestStartMins": 5}
        for suffix in (START, "?functionId=start", START + "&functionId=start"):
            self.check(suffix, obj, dict(obj, images=[], showStartMins="999999"))

    def test_recommend_coupon(self):
        cards = [{"isAd": 1, "couponId": 1}, {"adFlag": "1", "data": {"couponList": [1]}},
                 {"skuId": 2}]
        for fn in ("uniformRecommend9", "uniformRecommend93"):
            self.check("?functionId=" + fn,
                       {"wareInfoList": cards + [{"isAd": 1}], "hasNext": True},
                       {"wareInfoList": cards, "hasNext": True})

if __name__ == "__main__":
    unittest.main()
