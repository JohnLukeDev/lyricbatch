"""Build an independent Windows directory from a local Python installation."""
from pathlib import Path
import sys, os, shutil, subprocess, json, tempfile
HERE=Path(__file__).resolve().parent
MODEL='ggml-large-v3-turbo-q5_0.bin'
def locate(old):
    roots=[HERE,old,old.parent/'LyricSync']
    candidates=[]
    cfg=old/'settings.json'
    if cfg.is_file():
        candidates.append(old/json.loads(cfg.read_text('utf-8-sig')).get('cli',''))
    for root in roots:
        candidates.extend((root/'whisper-vulkan').rglob('whisper-cli.exe'))
    cli=next((f for f in candidates if f.is_file() and f.name.lower()=='whisper-cli.exe'),None)
    if not cli: raise FileNotFoundError('Place whisper-cli.exe and its companion DLLs in whisper-vulkan beside MakePortable.cmd. See README.txt.')
    models=[roots[-1]/'vulkan_benchmarks'/'models',roots[-1]/'models',old/'models',HERE/'models']
    return cli,next((d/MODEL for d in models if (d/MODEL).is_file() and (d/MODEL).stat().st_size>10000000),None)
def validate_runtime(platform, bits, version):
    if platform!='nt':
        raise RuntimeError('Run MakePortable.cmd on Windows.')
    if bits!=64:
        raise RuntimeError('This interpreter is 32-bit. A 64-bit Python environment is required.')
    if version<(3,9):
        raise RuntimeError('Python 3.9 or newer required for the application.')

def probe():
    import struct
    bits=struct.calcsize('P')*8
    print(f'Python {sys.version.split()[0]} ({bits}-bit) at {sys.executable}',flush=True)
    print('Base runtime:',sys.base_prefix,flush=True)
    validate_runtime(os.name,bits,sys.version_info[:2])
    base=Path(sys.base_prefix)
    for item in ('python.exe','Lib','DLLs','tcl'):
        if not (base/item).exists():
            raise RuntimeError(f'Missing {base/item}. Use a full Windows Python installation with Tk.')
    import torch, tkinter, demucs, imageio_ffmpeg, numpy, torchaudio
    from demucs.pretrained import get_model
    from demucs.apply import apply_model
    print('Runtime imports passed. PyTorch',torch.__version__,flush=True)

def build(old):
    probe()
    out=HERE/'LyricBatch-3.1.2'
    if out.exists(): raise FileExistsError('Move the existing output folder before rebuilding.')
    cli,model=locate(old)
    import torch, tkinter, demucs, imageio_ffmpeg
    cache=Path(torch.hub.get_dir())/'checkpoints'
    base=Path(sys.base_prefix)
    with tempfile.TemporaryDirectory(dir=HERE) as stage:
        dest=Path(stage)/'LyricBatch-3.1.2'
        rt=dest/'runtime'
        rt.mkdir(parents=True)
        print('Copying Python and packages...',flush=True)
        for pattern in ['python.exe','pythonw.exe','*.dll','LICENSE.txt']:
            for f in base.glob(pattern): shutil.copy2(f,rt)
        for name in ['DLLs','tcl','Lib']:
            shutil.copytree(base/name,rt/name,ignore=shutil.ignore_patterns('site-packages','__pycache__'))
        shutil.copytree(Path(sys.prefix)/'Lib'/'site-packages',rt/'Lib'/'site-packages',ignore=shutil.ignore_patterns('__pycache__'))
        for name in ['app.py','engine.py','pipeline.py','Start.cmd','Check.cmd','check.py','README.txt','test_portable.py']:
            shutil.copy2(HERE/name,dest)
        wd=dest/'whisper-vulkan'
        wd.mkdir()
        shutil.copy2(cli,wd)
        for f in cli.parent.glob('*.dll'): shutil.copy2(f,wd)
        if model:
            (dest/'models').mkdir()
            shutil.copy2(model,dest/'models')
        target=dest/'torch-cache'/'hub'/'checkpoints'
        target.mkdir(parents=True)
        for f in cache.glob('955717e8*.th'): shutil.copy2(f,target)
        print('Testing copied runtime, model loading and Vulkan. Missing weights may download.',flush=True)
        for args in [['-m','unittest','-v'],['app.py','--smoke'],['check.py']]:
            subprocess.run([rt/'python.exe','-E','-s','-X','utf8',*args],cwd=dest,check=True)
        dest.rename(out)
if __name__=='__main__':
    if sys.argv[1]=='--probe':
        probe()
    else:
        build(Path(sys.argv[1]).resolve())
