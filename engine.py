from pathlib import Path
import json, os, re, subprocess, tempfile, shutil, urllib.request, time
from concurrent.futures import ThreadPoolExecutor

HOME=Path(__file__).resolve().parent
os.environ['TORCH_HOME']=str(HOME/'torch-cache')

def model_file(name,log):
    filename=f'ggml-{name}.bin'
    for folder in [HOME/'models']:
        path=folder/filename
        if path.is_file() and path.stat().st_size>10000000:
            return path
    path.parent.mkdir(exist_ok=True)
    log('Downloading '+filename)
    url='https://huggingface.co/ggerganov/whisper.cpp/resolve/main/'+filename
    tmp=path.with_suffix('.part')
    with urllib.request.urlopen(url,timeout=120) as r,tmp.open('wb') as out:
        shutil.copyfileobj(r,out,1024**2)
        if tmp.stat().st_size<10000000 or int(r.headers.get('Content-Length',tmp.stat().st_size))!=tmp.stat().st_size:
            raise IOError('Incomplete model download')
    tmp.replace(path)
    return path

def run(args):
    proc=subprocess.run(list(map(str,args)),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
        creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),timeout=3600)
    output=proc.stdout.decode('utf8','replace')
    if proc.returncode:
        raise RuntimeError(f'Exit {proc.returncode} '+output[-800:])
    return output

def publish(song,body,review):
    dest=song.with_suffix('.lrc')
    if review:
        dest=song.with_suffix('.review.lrc')
    with tempfile.NamedTemporaryFile(dir=song.parent,delete=False) as f:
        tmp=Path(f.name)
        f.write(body.encode('utf8'))
    try:
        if os.name=='nt':
            tmp.rename(dest)
        else:
            os.link(tmp,dest)
    finally:
        tmp.unlink(missing_ok=True)
    return dest

class Separator:
    model=None
    def prepare(self,song,folder,reuse,threads):
        ff=shutil.which("ffmpeg")
        if not ff:
            import imageio_ffmpeg
            ff=imageio_ffmpeg.get_ffmpeg_exe()
        stem=song.parent/'stems'/'htdemucs'/song.stem/'vocals.wav'
        cached=reuse and stem.is_file() and stem.stat().st_mtime>=song.stat().st_mtime
        if not cached:
            import torch,numpy as np
            from demucs.pretrained import get_model
            from demucs.apply import apply_model
            torch.set_num_threads(threads)
            if self.model is None:
                self.model=get_model('htdemucs').cpu().eval()
            m=self.model
            raw=folder/'mix.raw'
            run([ff,'-v','error','-i',song,'-vn','-ac','2','-ar',m.samplerate,'-f','f32le',raw])
            mix=torch.from_numpy(np.fromfile(raw,dtype='<f4').reshape(-1,2).T.copy())
            ref=mix.mean(0)
            scale=ref.std()
            if not torch.isfinite(scale) or scale<1e-7:
                raise ValueError('Silent or invalid audio')
            with torch.inference_mode():
                result=apply_model(m,((mix-ref.mean())/scale)[None],device='cpu',shifts=1,overlap=.1,progress=False)
                vocal=result[0,m.sources.index('vocals')].mean(0)*scale+ref.mean()
                vocal/=max(1.,float(vocal.abs().max())*1.01)
            stem=folder/'vocals.raw'
            vocal.numpy().tofile(stem)
            source=['-f','f32le','-ar',m.samplerate,'-ac','1']
        else:
            source=[]
        wav=folder/'voice.wav'
        run([ff,'-v','error',*source,'-i',stem,'-vn','-ar','16000','-ac','1','-c:a','pcm_s16le',wav])
        return wav,cached

