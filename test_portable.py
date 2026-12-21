import unittest, tempfile, wave, csv, json, threading, shutil
from pathlib import Path
from unittest.mock import patch
import pipeline as p
class Portable(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory(prefix='Lyric Batch ')
        self.addCleanup(d.cleanup)
        self.root=Path(d.name)
        self.song=self.root/'Musique é.mp3'
        self.song.touch()
        self.dst=self.song.with_suffix('.lrc')
    def test_modes(self):
        b=self.root/'b.mp3'
        self.dst.write_text('old')
        for mode,expected in zip(p.MODES,[[b],[self.song],[self.song]]):
            self.assertEqual([j[0] for j in p.plan([self.song,b],mode,{0})],expected)
        self.assertFalse(p.plan([self.song],p.MODES[1],set()))
    def test_backup(self):
        self.dst.write_text('old')
        p.save(self.song,'new',p.signature(self.dst),False)
        self.assertEqual(self.dst.read_text(),'new')
        self.assertEqual(next((self.root/'LyricBatch Backups').rglob('*.lrc')).read_text(),'old')
    def test_review(self):
        self.dst.write_text('old')
        self.assertEqual(p.save(self.song,'demo',None,True).read_text(),'demo')
        self.assertEqual(self.dst.read_text(),'old')
        with self.assertRaises(FileExistsError):p.save(self.song,'other',None,True)
    def test_changed(self):
        self.dst.write_text('old')
        sig=p.signature(self.dst)
        self.dst.write_text('manual edit')
        with self.assertRaises(RuntimeError):p.save(self.song,'other',sig,False)
        with self.assertRaises(FileExistsError):p.save(self.song,'other',None,False)
    def test_no_cpu_whisper(self):
        with patch.object(p.e,'run',return_value='using CPU backend'):
            with self.assertRaisesRegex(RuntimeError,'Vulkan backend unconfirmed'):p.decode('c','m',self.root/'a.wav',3)
    def test_paths(self):
        exe=self.root/'whisper-vulkan'/'cli'/'whisper-cli.exe'
        exe.parent.mkdir(parents=True)
        exe.touch()
        with patch.object(p,'BASE',self.root):self.assertEqual(p.get_cli(),exe)
    def batch(self,n,stop):
        songs=[self.root/f'track {i}.mp3' for i in range(n)]
        for s in songs:s.touch()
        def prepare(song,folder,reuse,threads):
            self.assertEqual((reuse,threads),(False,5))
            w=folder/'voice.wav'
            with wave.open(str(w),'wb') as f:
                f.setparams((1,2,16000,0,'NONE','NONE'))
                f.writeframes(b'AB'*32000)
            return w,False
        def whisper(args):
            self.assertIn('-ojf',args)
            Path(str(args[args.index('-of')+1])+'.json').write_text(json.dumps({'transcription':[dict(text='Test the timing',offsets={'from':250,'to':1450})]}))
            return 'using Vulkan0 backend'
        with patch.object(p,'HOME',self.root),patch.object(p,'get_cli',return_value=self.song),patch.object(p.e,'model_file',return_value='test'),patch.object(p.e.Separator,'prepare',side_effect=prepare),patch.object(p.e,'run',side_effect=whisper):
            p.run_batch(p.plan(songs,p.MODES[0],set()),False,lambda x:None,stop,lambda i,n:None)
        with next(self.root.rglob('*.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
    def test_177_simulated(self):
        rows=self.batch(177,threading.Event())
        self.assertEqual(len(rows),177)
        self.assertTrue(all(r['Result']=='Saved' for r in rows),rows[0])
        self.assertEqual(len(list(self.root.glob('*.lrc'))),177)
        self.assertEqual((self.root/'track 176.lrc').read_text().strip(),'[00:00.25]Test the timing')
    def test_stop(self):
        stop=threading.Event()
        stop.set()
        self.assertEqual(self.batch(3,stop),[])
    def test_mp3(self):
        ff=shutil.which('ffmpeg')
        if not ff:
            try:import imageio_ffmpeg
            except ImportError:self.skipTest('No FFmpeg')
            ff=imageio_ffmpeg.get_ffmpeg_exe()
        p.e.run([ff,'-v','error','-y','-f','lavfi','-i','sine=duration=1',self.song])
        w=self.root/'sample.wav'
        p.e.run([ff,'-v','error','-i',self.song,'-ar','16000','-ac','1',w])
        self.assertEqual(len(p.audio(w)),16000)
