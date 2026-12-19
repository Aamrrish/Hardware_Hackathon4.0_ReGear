from unittest import TestCase
from unittest.mock import patch
import json
from urllib.parse import parse_qs
from service_console import prompt, exchange

class ServiceProtocol(TestCase):
    def setUp(self):
        self.state=dict(board='R7-RevE',firmware='R7-E-2',repair=1,seq=4,boot=1,
            homed=1,armed=1,busy=0,fault=0,state='ok',point=7,total=85)
        p=patch('http.client.HTTPConnection')
        self.link=p.start().return_value
        self.addCleanup(p.stop)
        self.reply=self.link.getresponse.return_value
        self.reply.status=200

    def test_prompt_and_exact_waypoint(self):
        self.assertEqual(prompt(self.state),'NEXT 8')
        self.assertEqual(prompt(dict(self.state,busy=1)),'')
        self.assertEqual(prompt(dict(self.state,homed=0)),'HOME')
        self.assertEqual(prompt(dict(self.state,point=85)),'DONE')
        self.reply.read.return_value=json.dumps(dict(self.state,seq=5,busy=1))
        exchange('mock','next',self.state)
        fields=parse_qs(self.link.request.call_args.args[2])
        self.assertEqual(fields,dict(point=['7'],op=['next'],seq=['5'],boot=['1']))

    def test_reject_stale_reboot_fault_wrong_variant(self):
        for override in [dict(boot=9),dict(fault=1),dict(seq=4),dict(repair=0),dict(armed=0)]:
            self.reply.read.return_value=json.dumps((self.state|dict(seq=5))|override)
            with self.assertRaises(RuntimeError):
                exchange('mock','pulse',self.state)

    def test_stop_without_cached_state(self):
        self.reply.read.return_value=json.dumps(dict(self.state,armed=0,fault=1))
        self.assertTrue(exchange('mock','stop')['fault'])
        self.assertEqual(self.link.request.call_args.args[2],'op=stop')
