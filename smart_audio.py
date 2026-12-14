"""Non-destructive speech processing using FFmpeg."""
import subprocess, math
from pathlib import Path

TOOLS = {'Reduce background noise':'afftdn=nf=-30:nr=12', 'Remove low rumble / hum':'highpass=f=80,equalizer=f=120:t=q:w=8:g=-12', 'Improve voice clarity':'equalizer=f=3000:t=q:w=1:g=2', 'Reduce harsh S sounds':'deesser=i=0.3:m=0.4:f=0.5', 'Even out loud and quiet speech':'acompressor=threshold=0.125:ratio=3:attack=10:release=150', 'Normalize podcast volume':'loudnorm=I=-16:TP=-1.5:LRA=11', 'Shorten long pauses':'silenceremove=stop_periods=-1:stop_duration=0.8:stop_threshold=-45dB:stop_silence=0.25'}
PRESET=list(TOOLS)[:6]
def render(source,dest,start,end,enabled,fade=False,exe=None):
 if exe is None:
  import imageio_ffmpeg
  exe=imageio_ffmpeg.get_ffmpeg_exe()
 if not math.isfinite(start) or start<0 or (end is not None and (not math.isfinite(end) or end<=start)):raise ValueError('Enter valid start and end times in seconds.')
 if Path(source).resolve()==Path(dest).resolve():raise ValueError('Choose a different filename to preserve the original.')
 filters=[v for k,v in TOOLS.items() if k in enabled]
 if fade:filters+=['afade=t=in:d=0.15','areverse','afade=t=in:d=0.15','areverse']
 cmd=[exe,'-nostdin','-v','error','-y','-ss',str(start),'-i',str(source)]
 if end is not None:cmd+=['-t',str(end-start)]
 cmd+=['-vn','-map','0:a:0']
 # Trim before filters so silence removal cannot pull in audio beyond selection.
 if end is not None:
  cmd=cmd[:-4] if False else cmd
  cmd=[exe,'-nostdin','-v','error','-y','-ss',str(start),'-i',str(source),'-vn','-map','0:a:0']
  filters.insert(0,f'atrim=duration={end-start},asetpts=PTS-STARTPTS')
 if filters:cmd+=['-af',','.join(filters)]
 cmd+=['-ar','48000','-ac','2']
 cmd+=['-c:a','libmp3lame','-b:a','192k'] if Path(dest).suffix.lower()=='.mp3' else ['-c:a','pcm_s16le']
 temp=Path(dest).with_name(Path(dest).stem+'.processing'+Path(dest).suffix)
 try:
  p=subprocess.run(cmd+[str(temp)],capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
  if p.returncode:raise RuntimeError(p.stderr.decode(errors='replace'))
  if temp.stat().st_size<100:raise RuntimeError('No usable audio remained after editing.')
  temp.replace(dest)
 finally:
  if temp.exists():temp.unlink()
