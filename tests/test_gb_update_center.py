import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from urllib.error import HTTPError
from gb_update_center import API, RedirectPolicy, allowed_download, asset_url, check, download, select_release, apply_release
from gb_launcher import ENTRY, verify_release
from gb_release_pack import pack
from gb_update_apply import ReleaseStore

class Response(io.BytesIO):
    def __init__(self,data,url):super().__init__(data);self.url=url
    def geturl(self):return self.url

class UpdateTests(unittest.TestCase):
    def meta(self,version='0.2.0',payload=b'abc'):
        return {'draft':False,'prerelease':False,'tag_name':'v'+version,'assets':[{'name':'geo-brain-open-'+version+'-windows-x64.zip','state':'uploaded','size':len(payload),'digest':'sha256:'+hashlib.sha256(payload).hexdigest(),'browser_download_url':asset_url(version)}]}
    def test_check_new(self):
        def opener(req,timeout):
            self.assertEqual(req.full_url,API)
            return Response(json.dumps(self.meta()).encode(),API)
        self.assertEqual(check('0.1.0',opener).version,'0.2.0')
    def test_not_new(self):
        self.assertIsNone(select_release(self.meta(),'0.2.0'))
    def test_no_release(self):
        def opener(req,timeout):raise HTTPError(API,404,'Not found',{},None)
        self.assertIsNone(check('0.1.0',opener))
    def test_prerelease(self):
        meta=self.meta();meta['prerelease']=True
        with self.assertRaises(ValueError):select_release(meta,'0.1.0')
    def test_no_digest(self):
        meta=self.meta();del meta['assets'][0]['digest']
        with self.assertRaises(ValueError):select_release(meta,'0.1.0')
    def test_fake_asset_url(self):
        meta=self.meta();meta['assets'][0]['browser_download_url']='https://example.com/update.zip'
        with self.assertRaises(ValueError):select_release(meta,'0.1.0')
    def test_redirect(self):
        initial=asset_url('0.2.0')
        self.assertTrue(allowed_download('https://release-assets.githubusercontent.com/path?token=x',initial))
        for url in ['http://release-assets.githubusercontent.com/x','https://release-assets.githubusercontent.com.evil.test/x','https://user@release-assets.githubusercontent.com/x','https://release-assets.githubusercontent.com:444/x']:
            self.assertFalse(allowed_download(url,initial))
        from urllib.request import Request
        with self.assertRaises(ValueError):RedirectPolicy().redirect_request(Request(API),None,302,'',{},initial)
    def test_download(self):
        release=select_release(self.meta(),'0.1.0')
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'a.zip'
            download(release,p,lambda req,timeout:Response(b'abc',release.url))
            self.assertEqual(p.read_bytes(),b'abc')
    def test_bad_digest_cleanup(self):
        release=select_release(self.meta(),'0.1.0')
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'a.zip'
            with self.assertRaises(ValueError):download(release,p,lambda req,timeout:Response(b'bad',release.url))
            self.assertFalse(p.exists())
    def test_existing_file_preserved(self):
        release=select_release(self.meta(),'0.1.0')
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'a.zip';p.write_bytes(b'old')
            with self.assertRaises(FileExistsError):download(release,p,lambda req,timeout:Response(b'abc',release.url))
            self.assertEqual(p.read_bytes(),b'old')
    def test_apply_verified_zip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);build=root/'build';build.mkdir()
            (build/ENTRY).write_bytes(b'synthetic executable')
            archive=root/'release.zip';pack(build,archive,'0.2.0',[ENTRY])
            release=select_release(self.meta(payload=archive.read_bytes()),'0.1.0')
            store=ReleaseStore(root/'install')
            state=apply_release(store,release,verify_release,lambda req,timeout:Response(archive.read_bytes(),release.url))
            self.assertEqual(state['active'],'0.2.0')
            self.assertTrue(verify_release(store.versions/'0.2.0').is_file())
