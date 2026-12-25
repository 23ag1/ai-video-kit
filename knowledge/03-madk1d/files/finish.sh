#!/bin/zsh
# render the draft frame range, encode with audio, deliver. usage: zsh finish.sh [t0] [t1] [ver]
set -e
cd ~/films/madk1d
T0=${1:-0}; T1=${2:-44.6}; VER=${3:-v1}
FR=render/draft_$VER
mkdir -p $FR
node render.mjs $FR $T0 $T1 60 1920 1080 1 0.93
# encode: frames + trimmed audio, pad to exact length
python3 - "$T0" "$T1" <<PY
import subprocess,sys,glob,os
t0,t1=float(sys.argv[1]),float(sys.argv[2]); fr="$FR"
f0=round(t0*60)
fs=sorted(glob.glob(fr+"/*.jpg")); 
# symlink to contiguous 0-based for ffmpeg
seq=fr+"_seq"; os.makedirs(seq,exist_ok=True)
for i,f in enumerate(fs):
    d=f"{seq}/{i:05d}.jpg"
    if not os.path.exists(d): os.symlink(os.path.abspath(f),d)
dur=len(fs)/60
tmp=fr+"/out.tmp.mp4"
subprocess.run(["/opt/homebrew/bin/ffmpeg","-y","-v","error","-framerate","60","-i",seq+"/%05d.jpg",
 "-ss",str(t0),"-i","music/kripipasty.mp3",
 "-c:v","libx264","-crf","17","-preset","slow","-pix_fmt","yuv420p",
 "-c:a","aac","-b:a","256k","-movflags","+faststart",
 "-af",f"afade=t=out:st={dur-0.3:.3f}:d=0.3,apad","-t",f"{dur:.3f}",tmp],check=True)
# verify decode
r=subprocess.run(["/opt/homebrew/bin/ffmpeg","-v","error","-i",tmp,"-f","null","-"],capture_output=True,text=True)
assert not r.stderr.strip(), r.stderr
name=f"madk1d-draft-$VER.mp4"
for d in [os.path.expanduser("~/Desktop/madk1d/04_renders/drafts"),os.path.expanduser("~/Movies/madk1d/04_renders/drafts")]:
    os.makedirs(d,exist_ok=True); dst=os.path.join(d,name)
    subprocess.run(["cp",tmp,dst],check=True); subprocess.run(["chflags","nohidden",d,dst])
print("OK",dur,"s ->",name)
PY
