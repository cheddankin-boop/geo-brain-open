"""Explicit GitHub update checks; no project data or credentials."""
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import tempfile
import time
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from gb_update_apply import version_key

REPO='cheddankin-boop/geo-brain-open'
API='https://api.github.com/repos/'+REPO+'/releases/latest'
MAX_SIZE=1024**3
MAX_METADATA=1024**2
CDN={'release-assets.githubusercontent.com','objects.githubusercontent.com'}

@dataclass(frozen=True)
class Release:
    version: str
    url: str
    size: int
    digest: str

def asset_url(version):
    version_key(version)
    return 'https://github.com/'+REPO+'/releases/download/v'+version+'/geo-brain-open-'+version+'-windows-x64.zip'

def allowed_download(url,initial):
    u=urlsplit(url)
    return (u.scheme=='https' and u.username is None and u.password is None
            and u.port in (None,443) and not u.fragment
            and (url==initial or u.hostname in CDN))

class RedirectPolicy(HTTPRedirectHandler):
    def __init__(self,initial=None):self.initial=initial
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if self.initial is None or not allowed_download(newurl,self.initial):
            raise ValueError('Untrusted update redirect')
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def select_release(data,current):
    version_key(current)
    if not isinstance(data,dict) or data.get('draft') is not False or data.get('prerelease') is not False:
        raise ValueError('Not a stable published release')
    tag=data.get('tag_name','')
    if not isinstance(tag,str) or not re.fullmatch(r'v[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}',tag):
        raise ValueError('Invalid release tag')
    version=tag[1:]
    if version_key(version)<=version_key(current):return None
    name='geo-brain-open-'+version+'-windows-x64.zip'
    assets=data.get('assets')
    if not isinstance(assets,list) or not all(isinstance(a,dict) for a in assets):
        raise ValueError('Invalid release assets')
    matches=[a for a in assets if a.get('name')==name]
    if len(matches)!=1:raise ValueError('Expected exactly one Windows update ZIP')
    a=matches[0];digest=a.get('digest');size=a.get('size');url=asset_url(version)
    if (a.get('state')!='uploaded' or a.get('browser_download_url')!=url
        or type(size) is not int or not 1<=size<=MAX_SIZE
        or not isinstance(digest,str) or not re.fullmatch(r'sha256:[a-f0-9]{64}',digest)):
        raise ValueError('Missing or invalid trusted release metadata')
    return Release(version,url,size,digest[7:])

def check(current,opener=None):
    opener=opener or build_opener(RedirectPolicy()).open
    req=Request(API,headers={'Accept':'application/vnd.github+json','User-Agent':'GEO-BRAIN-Open-Updater'})
    try:
        with opener(req,timeout=15) as response:
            if response.geturl()!=API:raise ValueError('Unexpected metadata URL')
            data=response.read(MAX_METADATA+1)
    except HTTPError as exc:
        if exc.code==404 and exc.geturl()==API:return None
        raise
    if len(data)>MAX_METADATA:raise ValueError('Release metadata too large')
    return select_release(json.loads(data),current)

def download(release,path,opener=None):
    if (release.url!=asset_url(release.version) or type(release.size) is not int
        or not 1<=release.size<=MAX_SIZE or not re.fullmatch(r'[a-f0-9]{64}',release.digest)):
        raise ValueError('Invalid release descriptor')
    opener=opener or build_opener(RedirectPolicy(release.url)).open
    req=Request(release.url,headers={'User-Agent':'GEO-BRAIN-Open-Updater'})
    path=Path(path);count=0;digest=hashlib.sha256();start=time.monotonic();created=False
    try:
        with opener(req,timeout=20) as response:
            if not allowed_download(response.geturl(),release.url):raise ValueError('Untrusted download URL')
            with path.open('xb') as f:
                created=True
                while chunk:=response.read(256*1024):
                    count+=len(chunk)
                    if count>release.size or time.monotonic()-start>900:raise ValueError('Update download limit exceeded')
                    digest.update(chunk);f.write(chunk)
        if count!=release.size or digest.hexdigest()!=release.digest:raise ValueError('Update checksum or size mismatch')
    except BaseException:
        if created:path.unlink(missing_ok=True)
        raise
    return path

def apply_release(store,release,verify,opener=None):
    with tempfile.TemporaryDirectory(prefix='gb-download-') as tmp:
        path=download(release,Path(tmp)/'update.zip',opener)
        return store.apply(path,release.version,release.digest,lambda p:bool(verify(p,release.version)))

def update_center(store,verify):
    import tkinter as tk
    from tkinter import ttk,messagebox
    from concurrent.futures import ThreadPoolExecutor
    current=store.read()['active']
    if current is None:raise ValueError('No active release')
    root=tk.Tk();root.title('GEO BRAIN Open | Update center');root.geometry('550x340')
    root.resizable(False,False)
    candidate=None;reopen=False;busy=False
    text=tk.StringVar(value='Проверка только по вашей команде / Check only on request.')
    version=tk.StringVar(value='Версия / Version: '+current)
    frame=ttk.Frame(root,padding=18);frame.pack(fill='both',expand=True)
    ttk.Label(frame,textvariable=version).pack(anchor='w',pady=8)
    ttk.Label(frame,textvariable=text,wraplength=500).pack(anchor='w',pady=12)
    ttk.Label(frame,text='GitHub HTTPS + SHA-256. Подпись издателя пока не проверяется.\nPublisher signature verification is not implemented.',wraplength=500).pack(anchor='w',pady=8)
    executor=ThreadPoolExecutor(max_workers=1)
    def controls():
        check_btn.config(state='disabled' if busy else 'normal')
        apply_btn.config(state='normal' if candidate is not None and not busy else 'disabled')
        back_btn.config(state='disabled' if busy else 'normal')
    def task(fn,done):
        nonlocal busy
        busy=True;controls();future=executor.submit(fn)
        def poll():
            nonlocal busy
            if not future.done():root.after(100,poll);return
            busy=False
            try:done(future.result())
            except Exception as exc:text.set('Ошибка / Error: '+str(exc)[:240])
            controls()
        root.after(100,poll)
    def on_check():
        nonlocal candidate
        candidate=None;text.set('Проверка GitHub / Checking GitHub...')
        def done(result):
            nonlocal candidate
            candidate=result
            text.set('Нет доступного релиза / No newer release found.' if result is None else f'Доступно / Available: {result.version} ({result.size/1024**2:.1f} MiB)')
        task(lambda:check(current),done)
    def on_apply():
        if candidate is None:return
        if not messagebox.askyesno('GEO BRAIN','Скачать и активировать новую версию?\nDownload and activate the new version?',parent=root):return
        selected=candidate;text.set('Загрузка и проверка / Download and verification...')
        def done(result):
            nonlocal current,candidate
            current=result['active'];candidate=None
            version.set('Версия / Version: '+current)
            text.set('Обновлено. Вернитесь в программу / Updated. Return to application.')
        task(lambda:apply_release(store,selected,verify),done)
    def close(back=False):
        nonlocal reopen
        if busy:return
        reopen=back;root.destroy()
    check_btn=ttk.Button(frame,text='Проверить обновления / Check for updates',command=on_check);check_btn.pack(fill='x',pady=4)
    apply_btn=ttk.Button(frame,text='Скачать и обновить / Download and update',command=on_apply);apply_btn.pack(fill='x',pady=4)
    back_btn=ttk.Button(frame,text='Вернуться в программу / Return to application',command=lambda:close(True));back_btn.pack(fill='x',pady=4)
    root.protocol('WM_DELETE_WINDOW',lambda:close())
    controls()
    try:root.mainloop()
    finally:executor.shutdown(wait=True)
    return reopen
