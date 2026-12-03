"""Restore a minimized owned GLFW window before the ordinary-input geometry check."""
import ctypes
from ctypes import wintypes as w
from ordinary_native_input_v10 import NativeInput as PreviousInput, user
from ordinary_native_input_v9 import CALLBACK


class NativeInput(PreviousInput):
    def __init__(self, pid, page=None):
        restored=[]
        user.GetClassNameW.argtypes=[w.HWND,w.LPWSTR,ctypes.c_int]
        @CALLBACK
        def each(hwnd,_):
            owner=w.DWORD();user.GetWindowThreadProcessId(hwnd,ctypes.byref(owner))
            if owner.value==pid and user.IsWindowVisible(hwnd) and user.IsIconic(hwnd):
                name=ctypes.create_unicode_buffer(128);user.GetClassNameW(hwnd,name,128)
                if name.value=='GLFW30':
                    user.ShowWindow(hwnd,9);restored.append(int(hwnd))
            return True
        user.EnumWindows(each,0)
        assert len(restored)<=1,'Several minimized application windows need individual review.'
        super().__init__(pid,page)
        if restored:self.actions.insert(0,dict(input='Windows window management',action='Restore minimized owned GLFW application before ordinary input',hwnd=restored[0]))
