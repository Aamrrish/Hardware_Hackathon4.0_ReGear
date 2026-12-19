import unittest
import httpx
from server import make_app

class ConsoleTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.api=httpx.AsyncClient(transport=httpx.ASGITransport(app=make_app()),
             base_url="http://127.0.0.1:8767",headers={"origin":"http://127.0.0.1:8767",
             "x-r7":"1","x-r7-tab":"first"})
        self.addAsyncCleanup(self.api.aclose)

    async def issue(self,op,tab="first",**extra):
        state=(await self.api.get("/api/state")).json()
        return await self.api.post("/api/command",headers={"x-r7-tab":tab},json={
          "op":op,"seq":state["seq"]+1,"boot":state["boot"],**extra})

    async def test_owner_and_stop(self):
        self.assertTrue((await self.issue("arm")).json()["armed"])
        self.assertEqual((await self.issue("pulse","other")).status_code,409)
        self.assertEqual((await self.issue("jog","other",axis=0,delta=1)).status_code,409)
        self.assertTrue((await self.issue("stop","other")).json()["fault"])
        self.assertEqual((await self.issue("arm")).status_code,409)
        self.assertFalse((await self.issue("reset")).json()["armed"])

    async def test_limit_interlock(self):
        for bit in [0,1]:
            await self.issue("switch",bit=bit)
            self.assertEqual((await self.issue("arm")).status_code,409)
            await self.issue("switch",bit=bit)
            await self.issue("arm")
            await self.issue("jog",axis=0,delta=64)
            self.assertTrue((await self.issue("switch",bit=bit)).json()["fault"])
            await self.issue("reset")

    async def test_local_protection(self):
        for url in ("/server.py","/firmware/R7Controller/LocalKeys.h","/.tools/server.log"):
            self.assertEqual((await self.api.get(url)).status_code,404)
        response=await self.api.post("/api/command",headers={"origin":"https://example.com"},
                                     json={"op":"arm","seq":1,"boot":1})
        self.assertEqual(response.status_code,403)

    async def test_duplicate_and_bad_command(self):
        self.assertEqual((await self.issue("arm")).status_code,200)
        self.assertEqual((await self.issue("jog",axis=1,delta=1.2)).status_code,422)
        msg={"op":"jog","seq":2,"boot":1,"axis":1,"delta":15}
        self.assertEqual((await self.api.post("/api/command",json=msg)).status_code,200)
        self.assertEqual((await self.api.post("/api/command",json=msg)).status_code,409)
