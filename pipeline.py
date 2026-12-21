import sys, csv, time, re, json, tempfile, wave, shutil, os, threading, random
from collections import Counter
from pathlib import Path
from datetime import datetime
import numpy as np
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE))
import engine as e
HOME=BASE
def words(s):return tuple(re.findall(r"[^\W_]+",s.casefold()))
def stamp(t):return f'{t//6000:02}:{t//100%60:02}.{t%100:02}'
def render(rows):return ''.join(f'[{stamp(t)}]{s}\n' for t,s in rows)
def decode(cli,model,wav,beam):
    out=wav.with_suffix('.json')
    out.unlink(missing_ok=True)
    log=e.run([cli,'-m',model,'-f',wav,'-of',wav.with_suffix(''),'-ojf','-l','en','-t','2','-ml','96','-sow','-mc','0','-nf','-bs',beam,'-bo',beam])
    if not re.search('using Vulkan[0-9]* backend',log,re.I) or 'failed to initialize vulkan' in log.lower():
        raise RuntimeError('Vulkan backend unconfirmed '+log[:350])
    return json.loads(out.read_text('utf-8-sig'))['transcription']
def lines(segments):
    # Preserve recognized words. Only break where the model provides timing.
    units=[]
    for seg in segments:
        s=' '.join(seg['text'].split())
        if not words(s) or re.fullmatch(r'[\[\(* ]*(music|silence|applause|instrumental)[\]\)* ]*',s,re.I):continue
        t=round(seg['offsets']['from']/10)
        end=round(seg['offsets']['to']/10)
        parts=[]
        for token in seg.get('tokens',[]):
            v=token.get('text','')
            if not v or v.startswith('[_'):continue
            off=token.get('offsets',{})
            u=round(off.get('from',-10)/10)
            z=round(off.get('to',-10)/10)
            if not parts or (v[0].isspace() and words(v) and parts[-1][0]<u<end):
                parts.append([t if not parts else u,v.strip(),z])
            else:
                parts[-1][1]+=v
                parts[-1][2]=max(parts[-1][2],z)
        if ' '.join(p[1] for p in parts)!=s:parts=[[t,s,end]]
        parts[-1][2]=end
        for j,(u,v,z) in enumerate(parts):
            if units and u<=units[-1][0]:
                units[-1][1]+=' '+v
                units[-1][2]=max(units[-1][2],z)
            else:units.append([u,v,max(u,z),j==0])
    if not units:return []
    n=len(units)
    weak=set('the a an my his her our your their this those in on at with from for to be and or but of as by into'.split())
    tail=set('baby babe yeah yo'.split())
    labels=[words(v) for _,v,_,_ in units]
    def key(i):return tuple(labels[i-3:i+3]) if 3<=i<=n-3 else None
    def solve(votes):
        best=[0]+[float('inf')]*n
        prev=[0]*(n+1)
        for j in range(1,n+1):
            _,last,z,_=units[j-1]
            nxt=labels[j] if j<n else ()
            gap=units[j][0]-z if j<n else 0
            boundary=0
            if j<n:
                boundary=4-(2 if units[j][3] else 0)-min(5,max(0,gap)/12)
                if last.endswith(('.','?','!',';')):boundary-=5
                elif last.endswith(','):boundary-=2.5
                if labels[j-1] and labels[j-1][-1] in weak:boundary+=9
                if nxt and nxt[0] in tail and gap<90:boundary+=7
                if labels[j-1] and labels[j-1][-1] in tail:boundary-=4
                boundary+=votes.get(key(j),0)
            chars=-1
            count=0
            for i in range(j-1,max(-1,j-30),-1):
                if i<j-1 and units[i+1][0]-units[i][2]>105:break
                chars+=1+len(units[i][1])
                count+=len(labels[i])
                dur=(z-units[i][0])/100
                if i<j-1 and (chars>84 or dur>7.8):break
                cost=best[i]+boundary+1.5+max(0,chars-56)**2/85+max(0,dur-4.8)**2
                if count<3:cost+=5 if count==1 else 2
                if j<n and units[j][0]-units[i][0]<70:cost+=6
                if cost<best[j]:best[j]=cost;prev[j]=i
        cuts=[]
        while n0:= (prev[cuts[-1]] if cuts else prev[n]):cuts.append(n0)
        return [0]+cuts[::-1]+[n]
    first=set(solve({}))
    history={}
    for i in range(3,n-2):history.setdefault(key(i),[]).append(i in first)
    cuts=solve({k:3*(1-2*sum(v)/len(v)) for k,v in history.items() if len(v)>1})
    return [(units[i][0],' '.join(u[1] for u in units[i:j])) for i,j in zip(cuts,cuts[1:])]
def loops(rows):
    keys=[words(s) for t,s in rows]
    spans=[]
    for i,k in enumerate(keys):
        if k and Counter(k).most_common(1)[0][1]>=max(6,len(k)*.5):spans.append((i,i+1))
        for n in (1,2,3):
            j=i+n
            while j+n<=len(keys) and keys[j:j+n]==keys[i:i+n] and rows[j][0]-rows[j-1][0]<700:j+=n
            if j-i>=n*(4 if n==1 else 3):spans.append((i,j))
    out=[]
    for i,j in sorted(spans):
        if out and i<out[-1][1]:out[-1][1]=max(out[-1][1],j)
        else:out.append([i,j])
    return out
def audio(path):
    with wave.open(str(path),'rb') as w:
        assert (w.getframerate(),w.getnchannels(),w.getsampwidth())==(16000,1,2)
        return np.frombuffer(w.readframes(w.getnframes()),dtype='<i2')
def rms(x):
    return float(np.sqrt(np.mean(x.astype(float)**2))) if len(x) else 0
def retry(cli,model,x,a,b,d,width=1000):
    result=[]
    for start in range(a,b,width):
        left=max(0,start-100)
        clip=d/'part.wav'
        with wave.open(str(clip),'wb') as w:
            w.setparams((1,2,16000,0,'NONE','none'))
            w.writeframes(x[160*left:160*(min(start+width,b)+100)].tobytes())
        for t,s in lines(decode(cli,model,clip,5)):
            if start<=t+left<min(start+width,b):result.append((t+left,s))
    return result
def quality(rows,x,retry_fn,note):
    end=len(x)//160
    ref=max(1,rms(x))
    for i,j in reversed(loops(rows)):
        a=rows[i][0]
        b=rows[j][0] if j<len(rows) else end
        keys=[words(s) for t,s in rows[i:j]]
        if j-i>=4 and j==len(rows) and len(set(keys))==1 and len(keys[0])>=2 and len(set(keys[0]))>1 and rms(x[rows[i+2][0]*160:])<.7*max(1,rms(x[a*160:rows[i+2][0]*160])):
            note(a,'Fade-out shortened to two copies. Check by ear')
            rows[i+2:]=[]
            continue
        candidate=[]
        if 200<=b-a<=6000:
            try:candidate=retry_fn(a,b)
            except Exception as ex:note(a,'Retry error '+str(ex)[:120])
        points=[a]+[t for t,s in candidate]+[b]
        if (len(candidate)>=2 and not loops(candidate) and
            len(set(words(s) for _,s in candidate)-set(keys))>=2 and
            max(y-z for z,y in zip(points,points[1:]))<=700 and candidate[0][0]-a<=280):
            rows[i:j]=candidate
            note(a,'Loop retried. Verify replacement through '+stamp(b))
        else:note(a,'Repetition retained. Check through '+stamp(b))
    for i,(t,s) in enumerate(rows):
        u=rows[i+1][0] if i+1<len(rows) else end
        if rms(x[t*160:min(t+180,u)*160])<.05*ref:note(t,'Very quiet stem under text')
        if u-t>=900 and rms(x[(t+500)*160:u*160])>.24*ref:note(t,'First pass gap')
        if len(s)>70:note(t,'Long line')
    if rows and rows[0][0]>1200 and rms(x[:rows[0][0]*160])>.24*ref:note(0,'Check missing intro')
    return rows
def recover(rows,x,attempt,note):
    end=len(x)//160
    ref=max(1,rms(x))
    result=list(rows)
    # Include lead-in and tail, retaining both neighboring original lines.
    bounds=[(0,'')]+rows+[(end,'')]
    for (a,left),(b,right) in zip(bounds,bounds[1:]):
        if b-a<900:continue
        start=a+(250 if left else 0)
        if rms(x[start*160:b*160])<ref*.24:continue
        if b-a>6500:
            note(a,'Review very long gap through '+stamp(b));continue
        choices=[]
        for kind,width in [('vocals',1050),('mix',1400)]:
            try:
                raw=attempt(kind,a,b,width)
                new=[]
                for t,s in raw:
                    if not (a<=t<b) or (left and t-a<80) or (right and b-t<40):continue
                    if (t-a<450 and words(s)==words(left)) or (b-t<450 and words(s)==words(right)):continue
                    if rms(x[t*160:(t+120)*160])<ref*.07:continue
                    if new and (t-new[-1][0]<35 or (words(s)==words(new[-1][1]) and t-new[-1][0]<130)):continue
                    new.append((t,s))
                pts=[a]+[t for t,s in new]+[b]
                maxgap=max(v-u for u,v in zip(pts,pts[1:]))
                unique=len(set(words(s) for t,s in new))
                if unique<2 or loops(new) or maxgap>min(780,.62*(b-a)):continue
                density=sum(len(words(s)) for _,s in new)/((b-a)/100)
                if not .8<=density<=6.5:continue
                score=unique/len(new)-maxgap/800+(.1 if kind=='vocals' else 0)
                choices.append((score,kind,new))
            except Exception as ex:note(a,kind+' retry failed '+str(ex)[:90])
        if choices:
            _,kind,new=max(choices)
            result.extend(new)
            note(a,f'Check {len(new)} proposed lines from {kind} through '+stamp(b))
        else:note(a,'Unresolved gap through '+stamp(b))
    result.sort()
    if any(r[0]>=s[0] for r,s in zip(result,result[1:])):raise ValueError('Timestamp collision')
    return result
def transcribe(song,cli,model,wav,log,notes):
    def note(t,msg):
        notes.append((stamp(t),msg))
        log(stamp(t)+' '+msg)
    x=audio(wav)
    rows=lines(decode(cli,model,wav,3))
    if not rows:raise ValueError('No lyrics detected')
    final=quality(rows,x,lambda a,b:retry(cli,model,x,a,b,wav.parent),note)
    mix=None
    def attempt(kind,a,b,width):
        nonlocal mix
        if kind=='mix' and mix is None:
            import imageio_ffmpeg
            path=wav.parent/'mix16.wav'
            e.run([imageio_ffmpeg.get_ffmpeg_exe(),'-nostdin','-n','-v','error','-i',song,'-vn','-ac','1','-ar','16000',path])
            mix=audio(path)
        log('Gap retry '+stamp(a)+' '+kind)
        return retry(cli,model,x if kind=='vocals' else mix,a,b,wav.parent,width)
    final=recover(final,x,attempt,note)
    return render(final)

def get_cli():
    return next((BASE/'whisper-vulkan').rglob('whisper-cli.exe'),BASE/'whisper-vulkan/whisper-cli.exe')


MODES=('Missing only','Replace selected','Replace all')
def signature(path):
    try: st=path.lstat()
    except FileNotFoundError:return None
    if path.is_symlink() or not path.is_file():raise ValueError('Unsafe destination '+str(path))
    return st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns
def plan(paths,mode,selected):
    jobs=[]
    for i,song in enumerate(paths):
        if mode==MODES[1] and i not in selected:continue
        sig=signature(song.with_suffix('.lrc'))
        if (sig is None)==(mode==MODES[0]):jobs.append((song,sig))
    return jobs
def save(song,body,sig,review):
    dst=song.with_suffix('.review.lrc' if review else '.lrc')
    if not body.strip():raise ValueError('Empty output')
    if review or sig is None:return e.publish(song,body,review)
    if signature(dst)!=sig:raise RuntimeError('Lyrics changed since confirmation')
    backup=dst.parent/'LyricBatch Backups'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')/dst.name
    backup.parent.mkdir(parents=True)
    shutil.copy2(dst,backup)
    with tempfile.NamedTemporaryFile(dir=dst.parent,delete=False) as f:
        tmp=Path(f.name)
    try:
        tmp.write_bytes(body.encode('utf8'))
        if signature(dst)!=sig or backup.read_bytes()!=dst.read_bytes():raise RuntimeError('Backup check failed')
        os.replace(tmp,dst)
    finally:tmp.unlink(missing_ok=True)
    return dst
def run_batch(jobs,review,log,stop,progress):
    cli=get_cli()
    if not cli.is_file():raise FileNotFoundError('Missing whisper-cli.exe. Check whisper-vulkan folder')
    model=e.model_file('large-v3-turbo-q5_0',log)
    cpu=e.Separator()
    reports=HOME/'Reports'
    reports.mkdir(exist_ok=True)
    report=reports/(datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.csv')
    log('Report • '+str(report))
    start=time.monotonic()
    saved=0
    with report.open('x',encoding='utf-8-sig',newline='') as f:
        out=csv.writer(f)
        out.writerow(['MP3','Result','Separator','GPU','Separation seconds','Whisper + retries seconds','Lines','Review'])
        for i,(song,sig) in enumerate(jobs,1):
            if stop.is_set():break
            notes=[]

            backend='CPU'
            device=''
            sep=asr=''
            total=0
            status='Stopped'
            try:
                with tempfile.TemporaryDirectory() as td:
                    t=time.monotonic()
                    log(f'{i}/{len(jobs)} • CPU Demucs • {song.name}')
                    wav,_=cpu.prepare(song,Path(td),False,5)
                    sep=round(time.monotonic()-t,1)
                    if stop.is_set():break
                    log(f'{backend} {sep}s • Whisper Vulkan')
                    t=time.monotonic()
                    body=transcribe(song,cli,model,wav,log,notes)
                    asr=round(time.monotonic()-t,1)
                    if stop.is_set():break
                    if not body.strip():raise ValueError('No lyric lines')
                    dest=save(song,body,sig,review)
                    saved+=1
                    total=len(body.splitlines())
                    status='Saved'
                    log(f'{dest.name} • {total} lines • Whisper {asr}s')
            except Exception as ex:
                status='Failed'
                notes.append(('',str(ex)))
                log('Failed • '+str(ex))
                if 'Vulkan backend unconfirmed' in str(ex):break
            finally:
                out.writerow([str(song),status,backend,device,sep,asr,total,' | '.join(t+' '+msg for t,msg in notes)])
                f.flush()
                progress(i,len(jobs))
    log(f'Saved {saved}/{len(jobs)} • {time.monotonic()-start:.1f}s elapsed')
