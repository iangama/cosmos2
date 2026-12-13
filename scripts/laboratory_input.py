"""Observe the visible part of a control before sending ordinary Windows input."""
import ctypes
from ctypes import wintypes
import json
import time
import urllib.request

from ordinary_native_input_v10 import user
from ordinary_option_input_v4 import OptionInput


def atlas_clock():
    with urllib.request.urlopen('http://127.0.0.1:4700/api/atlas/state', timeout=12) as response:
        state = json.load(response)
    return {'utc': state['epoch']['utc'], 'et': state['renderer']['et'], 'paused': state['renderer']['paused']}


def visible_control(page, selector):
    return page.evaluate("""(() => {
        const element = document.querySelector(SELECTOR);
        if (!element) return null;
        const body = document.body;
        const legacy = Math.abs(body.getBoundingClientRect().width / parseFloat(getComputedStyle(body).width) - 1) < .02;
        function rect(node) {
            const r = node.getBoundingClientRect();
            let zoom = 1;
            if (legacy) {
                for (let p = node; p; p = p.parentElement) zoom *= parseFloat(getComputedStyle(p).zoom) || 1;
            }
            return {left:r.left*zoom, right:r.right*zoom, top:r.top*zoom, bottom:r.bottom*zoom};
        }
        const box = rect(element);
        const clip = {left:0, top:0, right:innerWidth, bottom:innerHeight};
        for (let p = element.parentElement; p; p = p.parentElement) {
            const style = getComputedStyle(p);
            const bounds = rect(p);
            if (style.overflowY !== 'visible') {
                clip.top = Math.max(clip.top, bounds.top);
                clip.bottom = Math.min(clip.bottom, bounds.bottom);
            }
            if (style.overflowX !== 'visible') {
                clip.left = Math.max(clip.left, bounds.left);
                clip.right = Math.min(clip.right, bounds.right);
            }
        }
        const top = Math.max(clip.top, box.top), bottom = Math.min(clip.bottom, box.bottom);
        const left = Math.max(clip.left, box.left), right = Math.min(clip.right, box.right);
        const x = (left+right)/2;
        let point = null;
        if (bottom-top >= 8 && right-left >= 8) {
            for (const y of [(top+bottom)/2, bottom-5, top+5]) {
                const hit = document.elementFromPoint(x,y);
                if (hit && element.contains(hit)) {
                    point = {x,y};
                    break;
                }
            }
        }
        return {point, box, clip, width:innerWidth, height:innerHeight, disabled:element.matches(':disabled')};
    })()""".replace('SELECTOR', json.dumps(selector)))


def check_comparison(page):
    page.wait_for_function("document.activeElement===document.getElementById('branch-results')", timeout=5000)
    title = visible_control(page, '#branch-results-title')
    first = visible_control(page, '#branch-body-differences li:first-child')
    assert title['point'] and first['point'], (title, first)
    return {'title': title, 'first_row': first}


class LaboratoryInput(OptionInput):
    def click_at(self, x, y, label):
        left, top, width, height = self.bounds()
        assert 0 <= x < width and 0 <= y < height
        position = (round(left+x), round(top+y))
        cursor = wintypes.POINT()
        self.assert_foreground()
        assert user.SetCursorPos(*position)
        hover = 'document.querySelector(' + json.dumps(label) + ')?.matches(":hover")'
        self.page.wait_for_function(hover, timeout=3500)
        self.assert_foreground()
        assert user.GetCursorPos(ctypes.byref(cursor)) and (cursor.x, cursor.y) == position
        user.mouse_event(2, 0, 0, 0, 0)
        try:
            time.sleep(.05)
        finally:
            user.mouse_event(4, 0, 0, 0, 0)
        self.actions.append(dict(input='Windows mouse', action='click', target=label, x=round(x), y=round(y)))
        time.sleep(.12)

    def click(self, selector):
        for _ in range(36):
            row = visible_control(self.page, selector)
            assert row and not row['disabled'], (selector, row)
            clip, box = row['clip'], row['box']
            assert clip['bottom'] > clip['top'] and box['bottom'] > box['top'], (selector, row)
            left, top, width, height = self.bounds()
            sx, sy = width / row['width'], height / row['height']
            if row['point']:
                point = row['point']
                self.click_at(point['x'] * sx, point['y'] * sy, selector)
                if selector == '#workspace-collapse':
                    self.actions[-1]['geometry'] = row
                return
            middle = (clip['top'] + clip['bottom']) / 2
            distance = (box['top'] + box['bottom']) / 2 - middle
            step = 360 if abs(distance) > clip['bottom'] - clip['top'] else 120
            delta = step if distance < 0 else -step
            self.assert_foreground()
            assert user.SetCursorPos(round(left + (clip['right'] - 10) * sx), round(top + middle * sy))
            time.sleep(.16)
            self.assert_foreground()
            user.mouse_event(0x0800, 0, 0, delta & 0xffffffff, 0)
            self.actions.append(dict(input='Windows mouse', action='wheel', delta=delta, target=selector))
            time.sleep(.12)
        raise RuntimeError(f'Controle fora de alcance após rolagem: {selector} {row}')
