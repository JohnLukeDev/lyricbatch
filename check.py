from pathlib import Path
import tempfile, math, struct, wave
import pipeline as p
import imageio_ffmpeg
with tempfile.TemporaryDirectory() as tmp:
    folder=Path(tmp)
    wav=folder/'tone.wav'
    with wave.open(str(wav),'wb') as w:
        w.setparams((1,2,16000,0,'NONE','NONE'))
        w.writeframes(b''.join(struct.pack('<h',int(8000*math.sin(i*.173))) for i in range(48000)))
    mp3=folder/'tone.mp3'
    p.e.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-i',wav,mp3])
    print('Testing CPU HTDemucs...',flush=True)
    voice,_=p.e.Separator().prepare(mp3,folder,False,5)
    assert len(p.audio(voice))>0
    print('Testing Vulkan Whisper...',flush=True)
    model=p.e.model_file('large-v3-turbo-q5_0',print)
    p.decode(p.get_cli(),model,wav,3)
    print('PASS: audio conversion, CPU separation and Vulkan inference. No music files changed.')
