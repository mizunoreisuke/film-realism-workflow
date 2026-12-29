"""Offline tests for the public story path and the visual feedback loop."""
import base64
import copy
import json
import os
import struct
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest.mock import patch

S = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(S/"scripts"), str(S/"tools")]
import storyboard as sb
import director, direct, assets, match, motion, bridge, health, panel


class Direct(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.d = sb.parse_local("窗台上，一台相机的光圈缓缓打开。")

    def test_every_factory_is_reachable(self):
        for kind, row in sb.MODELS.items():
            with self.subTest(kind=kind):
                self.assertEqual(sb.parse_local(row[0].split('|')[0])['cast'][0]['kind'],kind)

    def test_unknown_is_not_replaced(self):
        with self.assertRaises(ValueError):
            sb.parse_local('一条白鲸潜入深渊。')

    def test_english_boundary(self):
        self.assertEqual(sb.parse_local("A balloon behind a camera.")["cast"][0]["kind"],"camera")
        self.assertEqual(self.d["cast"][0]["motion"],"open")

    def test_pass_in_one_cut(self):
        for story, sign in [('湖上小船经过灯塔',1),('A boat sails left past a lighthouse',-1)]:
            d=sb.parse_local(story)
            a,b=d['cast']
            self.assertEqual(len(d['shots']),1)
            self.assertLess((a['at'][0]-b['at'][0])*sign,0)
            self.assertGreater((a['to'][0]-b['to'][0])*sign,0)
            self.assertLess(a['at'][1],b['at'][1])

    def test_plan_does_not_run_story(self):
        p=self.tmp/'take'
        text='相机 "$()"\nprint(123) && echo $$'
        direct.run([text,'--out',str(p),'--plan-only'])
        spec=bridge.read(p/'original/project.json')
        self.assertEqual(spec['story'],text)
        self.assertEqual((spec['frames'],spec['size']),(900,'3840x2160'))
        self.assertEqual((p/'original/scene.py').read_text().strip(),'from cinema import compose')
        self.assertEqual(bridge.read(p/'status.json')['stage'],'planned')
        with self.assertRaises(FileExistsError):
            direct.run(['茶杯','--out',str(p),'--plan-only'])

    def test_duration_rounding(self):
        for n in (1,2,3,11,19,900):
            p=sb.spec('相机',self.d,str(n),1,'960x540','silent')
            self.assertEqual([i for s in p['shots'] for i in range(s['in'],s['out'])],list(range(1,n+1)))
        with self.assertRaises(ValueError):sb.spec('相机',self.d,1,5,'383x240','silent')

    def test_custom_joint_must_precede_child(self):
        a=self.d['cast'][0]
        a.update(kind='custom',parts=[dict(shape='joint',at=[0,0,.5]),dict(shape='box',at=[0,0,0],size=[.2,.2,.3],parent=0)])
        sb.check(self.d)
        a['parts'][1]['parent']=1
        with self.assertRaises(ValueError):sb.check(self.d)

    def test_no_script_or_unbounded_changes(self):
        for field,value in [('script',1),('angle',float('nan')),('angle',True),('arc',100),('framing',.01)]:
            with self.assertRaises(ValueError):
                director.apply(self.d,dict(reason='test',changes=[dict(target='S01',field=field,value=value)]),{})

    def test_actor_change_shifts_track(self):
        a=self.d['cast'][0]
        new=director.apply(self.d,dict(reason='test',changes=[dict(target=a['id'],field='dy',value=.01)]),{})
        for name in ['at','to']:self.assertAlmostEqual(new['cast'][0][name][1]-a[name][1],.01)

    def test_ball_roll(self):
        a,b=sb.parse_local('白球撞红球')['cast']
        r=a['height']/2
        for i in range(101):
            t=i/100
            (p,rot),(q,_)=motion.pose(a,t,1),motion.pose(b,t,1)
            self.assertAlmostEqual(p[2],r)
            self.assertAlmostEqual(rot[1]*r,p[0]-a['at'][0])
            self.assertGreaterEqual(q[0]-p[0]+1e-8,2*r)
            if i==38:self.assertAlmostEqual(q[0]-p[0],2*r)

    def test_gravity(self):
        self.assertAlmostEqual(motion.drop(1,.1),1-4.905*.01)
        self.assertGreater(motion.drop(1,.5),0)
        self.assertEqual(motion.drop(1,10),0)

    def test_child_only_change(self):
        old={'glass':dict(matrix=[0,0,0],parent='rig',hidden=False)}
        new=copy.deepcopy(old)
        new['glass']['matrix'][0]+=.1
        self.assertTrue(match.part_issues('hero',old,new,.001))
        self.assertFalse(match.part_issues('hero',old,new,.001,{'glass'}))
        self.assertTrue(match.part_issues('hero',old,{},.001))

    def test_equal_length_damage(self):
        f=self.tmp/'frame'
        f.write_bytes(b'abc')
        rec=dict(bytes=3,digest=bridge.sha(f))
        self.assertTrue(bridge.verified(f,rec))
        f.write_bytes(b'abx')
        self.assertFalse(bridge.verified(f,rec))

    def test_missing_codex(self):
        with patch.object(health.studio,'preflight',return_value={}),patch.object(director,'codex_status',return_value='missing'):
            self.assertEqual(health.inspect(probe=False)['local'],'ready')
            with self.assertRaisesRegex(ValueError,'missing'):health.inspect('codex',probe=False)

    def test_catalog_checks_integrity(self):
        p=self.tmp/'a.glb'
        raw=b'{"meshes":[{}]} '
        p.write_bytes(struct.pack('<4sIII4s',b'glTF',2,20+len(raw),len(raw),b'JSON')+raw)
        lib=self.tmp/'lib'
        assets.add(lib,'seahorse',p,1,'fixture','test',['海马'])
        self.assertEqual(sb.parse_local('海马',sb.load_registry(lib))['cast'][0]['kind'],'seahorse')
        (lib/'seahorse.glb').write_bytes(b'bad')
        with self.assertRaises(ValueError):sb.load_registry(lib)

    def visual(self,key,flags):
        folder=self.tmp/key
        folder.mkdir()
        (folder/'frame.jpg').write_bytes(key.encode())
        bridge.atomic(folder/'visual.json',dict(shots=dict(S01=dict(flags=flags,frames=3,penalty=0)),flags=flags,sheets=['frame.jpg']))
        return folder

    def test_veto_regression(self):
        a,b=self.visual('left',[]),self.visual('right',['over'])
        vote=self.tmp/'vote.json'
        bridge.atomic(vote,dict(better=True,reason='more light'))
        self.assertFalse(director.decide('agent',a,b,'相机','test',vote)[0])

    def start(self,srv):
        self.addCleanup(srv.server_close)
        threading.Thread(target=srv.serve_forever,args=(.03,),daemon=True).start()
        self.addCleanup(srv.shutdown)
        return 'http://127.0.0.1:'+str(srv.server_port)

    def test_panel_requires_token(self):
        url=self.start(panel.server(self.tmp/'jobs'))
        with self.assertRaises(urllib.error.HTTPError) as failure:
            urllib.request.build_opener(urllib.request.ProxyHandler({})).open(url+'/status',timeout=4)
        self.assertEqual(failure.exception.code,403)

    def test_vision_api_image_order_with_stub(self):
        packets=[]
        answers=[dict(reason='focus',changes=[]),dict(reason='clearer',better=True)]
        class Stub(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_POST(self):
                data=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                packets.append([base64.b64decode(item['image_url']['url'].split(',')[1]) for item in data['messages'][0]['content'][1:]])
                result=dict(choices=[dict(message=dict(content=json.dumps(answers.pop(0))))])
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps(result).encode())
        url=self.start(HTTPServer(('127.0.0.1',0),Stub))
        a,b=self.visual('left',[]),self.visual('right',[])
        with patch.dict(os.environ,{'FILM_API_URL':url,'FILM_MODEL':'stub','FILM_API_KEY':'','NO_PROXY':'127.0.0.1','no_proxy':'127.0.0.1'}):
            director.review('api','相机',self.d,a)
            self.assertTrue(director.decide('api',a,b,'相机','test')[0])
        self.assertEqual(packets,[[b'left'],[b'left',b'right']])

