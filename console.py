"""Loopback director console."""
import runtime_paths as env
if __name__=='__main__':env.enter()
import sys,argparse
sys.path.insert(0,str(env.SKILL/'scripts'))
import panel
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--no-browser',action='store_true')
    p.add_argument('--port',default=0,type=int)
    a=p.parse_args()
    panel.serve(env.ROOT/'projects',a.port,not a.no_browser)
