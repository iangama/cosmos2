"""Read-only observation connection allowing CEF to resume after minimization."""
import json
import urllib.request
from websockets.sync.client import connect
from cef_page_v2 import Page as PreviousPage


class Page(PreviousPage):
    def __init__(self):
        targets=json.load(urllib.request.urlopen('http://127.0.0.1:8088/json/list',timeout=15))
        target=next(t for t in targets if t['url'].startswith('http://127.0.0.1:4700'))
        self.ws=connect(target['webSocketDebuggerUrl'],open_timeout=15,close_timeout=.2,ping_interval=None,max_size=64*1024*1024)
        self.serial,self.events,self.handlers=0,[],{}
        self.call('Runtime.enable');self.call('Network.enable')
