"""Ordinary Windows input for CEF elements with nested CSS zoom; observations only."""
import json
import time
from ordinary_native_input_v9 import NativeInput as PreviousInput, user


class NativeInput(PreviousInput):
    def click(self, selector):
        assert self.page is not None
        expression='''(()=>{const e=document.querySelector(SELECTOR);if(!e)return null;
          const b=document.body.getBoundingClientRect(),layout=parseFloat(getComputedStyle(document.body).width);
          const legacy=Math.abs(b.width/layout-1)<.02;
          function factor(n){if(!legacy)return 1;let z=1;for(let p=n;p;p=p.parentElement)z*=parseFloat(getComputedStyle(p).zoom)||1;return z;}
          function physical(n){const r=n.getBoundingClientRect(),z=factor(n);return {left:r.left*z,top:r.top*z,right:r.right*z,bottom:r.bottom*z,width:r.width*z,height:r.height*z};}
          const r=physical(e),x=(r.left+r.right)/2,y=(r.top+r.bottom)/2;
          let clip={left:0,top:0,right:innerWidth,bottom:innerHeight};
          for(let p=e.parentElement;p;p=p.parentElement){const s=getComputedStyle(p);
            if(/auto|scroll|hidden/.test(s.overflowY)&&p.scrollHeight>p.clientHeight){const q=physical(p);clip={left:Math.max(clip.left,q.left),top:Math.max(clip.top,q.top),right:Math.min(clip.right,q.right),bottom:Math.min(clip.bottom,q.bottom)};}}
          const hit=document.elementFromPoint(x,y);
          return {x,y,width:r.width,height:r.height,clip,vw:innerWidth,vh:innerHeight,disabled:e.matches(':disabled'),hitTarget:hit===e||e.contains(hit),hit:hit?.id||hit?.tagName,effectiveZoom:factor(e)};})()'''.replace('SELECTOR',json.dumps(selector))
        for _ in range(24):
            row=self.page.evaluate(expression)
            assert row and row['width']>0 and row['height']>0 and not row['disabled'],(selector,row)
            clip=row['clip']
            if clip['top']+5<=row['y']<=clip['bottom']-5 and clip['left']<=row['x']<=clip['right'] and row['hitTarget']:
                _,_,width,height=self.bounds()
                return self.click_at(row['x']*width/row['vw'],row['y']*height/row['vh'],selector)
            assert clip['top']<clip['bottom'],'Control is inside a collapsed or clipped panel: '+selector
            self.assert_foreground();left,top,width,height=self.bounds()
            user.SetCursorPos(round(left+(clip['right']-min(8,(clip['right']-clip['left'])/4))*width/row['vw']),
                round(top+(clip['top']+clip['bottom'])/2*height/row['vh']))
            time.sleep(.2)
            visible=clip['top']+5<=row['y']<=clip['bottom']-5
            if visible and not row['hitTarget']:delta=120 if row['y']<(clip['top']+clip['bottom'])/2 else -120
            else:delta=360 if row['y']<clip['top'] else -360
            user.mouse_event(0x0800,0,0,delta&0xffffffff,0)
            self.actions.append(dict(input='Windows mouse',action='wheel',delta=delta,target=selector))
            time.sleep(.08)
        raise RuntimeError('Control could not be reached with ordinary scrolling: '+selector)
