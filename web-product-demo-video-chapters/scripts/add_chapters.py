#!/usr/bin/env python3
"""Render a functional chapter-header version of an already-edited landscape demo."""
import argparse
import json
import math
import pathlib
import re
import shutil
import subprocess
import unicodedata

def run(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)

def probe(ffprobe, path):
    return json.loads(subprocess.check_output([ffprobe, "-v", "error", "-show_format", "-show_streams", "-show_chapters", "-of", "json", str(path)]))

def timestamp(seconds):
    n = max(0, round(seconds * 100))
    h, n = divmod(n, 360000)
    m, n = divmod(n, 6000)
    s, n = divmod(n, 100)
    return f"{h}:{m:02}:{s:02}.{n:02}"

def color(hexstr):
    h = hexstr.lstrip("#")
    if not re.fullmatch(r"[0-9A-Fa-f]{6}", h):
        raise ValueError("invalid color")
    return "&H" + h[4:6] + h[2:4] + h[:2] + "&"

def safe_text(s):
    if not isinstance(s, str) or not s.strip() or any(x in s for x in "{}\\\r\n"):
        raise ValueError("chapter text must be nonempty plain text without ASS syntax/newlines")
    return s.strip()

def load_chapters(path, duration, tolerance):
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list) or not raw:
        raise ValueError("chapters must be a nonempty JSON array")
    result, last = [], 0.0
    for idx, item in enumerate(raw):
        a, b = float(item["start"]), float(item["end"])
        if not (math.isfinite(a) and math.isfinite(b)) or abs(a - last) > tolerance or b <= a:
            raise ValueError(f"invalid/noncontiguous chapter {idx+1}")
        result.append(dict(part=idx+1, start=last, end=b, short=safe_text(item["short"]), title=safe_text(item["title"])))
        last = b
    if abs(last - duration) > tolerance:
        raise ValueError(f"last chapter ends {last:.3f}s but source duration is {duration:.3f}s")
    result[-1]["end"] = duration
    return result

def text_width(s, size):
    return sum(1 if unicodedata.east_asian_width(c) in "FW" else .62 for c in s) * size

def rect(x,y,w,h,c):
    return r"{\an7\pos("+f"{x},{y}"+r")\bord0\shad0\1c"+color(c)+r"\p1}"+f"m 0 0 l {w} 0 {w} {h} 0 {h}"+r"{\p0}"

def label(x,y,text,c,size,bold=0,align=7):
    return r"{\an"+str(align)+r"\pos("+f"{x},{y}"+r")\bord0\shad0\fs"+str(size)+r"\b"+str(bold)+r"\1c"+color(c)+"}"+text

def create_ass(chapters, font):
    # Use a virtual 1920x1080 coordinate system; libass scales to the real resolution.
    w, h = 1920, 1080
    x0, x1, gap = 34, 1886, 8
    count = len(chapters)
    sw = (x1-x0-(count-1)*gap)//count
    prefix = [f'{i+1:02d} {c["short"]}' for i,c in enumerate(chapters)]
    size = next((n for n in range(23,17,-1) if max(text_width(t,n) for t in prefix) <= sw-6), None)
    if not size:
        raise ValueError("too many/long chapter labels for the default header; use shorter functional names or a custom layout")
    if any(text_width(c["title"],35) > 1260 for c in chapters):
        raise ValueError("current chapter title too long for the header")
    if any(c in font for c in ",\n\r"):
        raise ValueError("invalid font family")
    out = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {w}", f"PlayResY: {h}", "ScaledBorderAndShadow: yes", "WrapStyle: 2", "[V4+ Styles]",
           "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
           f"Style: Chapter,{font},24,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1",
           "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    for i,ch in enumerate(chapters):
        s,e=ch["start"],ch["end"]
        def event(layer, text):
            out.append(f"Dialogue: {layer},{timestamp(s)},{timestamp(e)},Chapter,,0,0,0,,{text}")
        event(1,label(34,12,f"PART {i+1:02d} / {count:02d}","#64D7AF",29,1))
        event(1,label(224,8,ch["title"],"#F2FBF7",35,1))
        for j,c in enumerate(chapters):
            x=x0+j*(sw+gap)
            event(0,rect(x,58,sw,8,"#4D9C7F" if j<i else "#2F7660" if j==i else "#30463D"))
            event(1,label(x+sw//2,76,prefix[j],"#93CBB5" if j<i else "#FFFFFF" if j==i else "#84988F",size,int(j==i),8))
            if j==i:
                ms=max(1,round((e-s)*1000))
                event(2,r"{\an7\pos("+f"{x},58"+r")\bord0\shad0\1c"+color("#62E3B3")+r"\clip("+f"{x},58,{x+1},66"+r")\t(0,"+str(ms)+r",\clip("+f"{x},58,{x+sw},66"+r"))\p1}"+f"m 0 0 l {sw} 0 {sw} 8 0 8"+r"{\p0}")
    return "\n".join(out)+"\n"

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",required=True,type=pathlib.Path)
    p.add_argument("--chapters",required=True,type=pathlib.Path)
    p.add_argument("--output",required=True,type=pathlib.Path)
    p.add_argument("--font",default="sans-serif",help="font family installed with glyphs for the label language")
    p.add_argument("--ffmpeg",default="ffmpeg")
    p.add_argument("--ffprobe",default="ffprobe")
    args=p.parse_args()
    ffmpeg=shutil.which(args.ffmpeg); ffprobe=shutil.which(args.ffprobe)
    if not ffmpeg or not ffprobe:
        p.error("FFmpeg and FFprobe are required")
    src=args.input.resolve(); dst=args.output.resolve()
    if not src.is_file() or dst.exists() or dst==src or dst.suffix.lower()!=".mp4":
        p.error("input must exist; output must be a new MP4")
    assets=dst.parent/(dst.stem+"-chapter-assets")
    if assets.exists():
        p.error("chapter assets directory already exists: choose a new output name")
    src_info=probe(ffprobe,src)
    v=next((s for s in src_info["streams"] if s.get("codec_type")=="video"),None)
    if not v:
        p.error("input video stream missing")
    w,h=int(v["width"]),int(v["height"])
    if w<h or w%2 or h%2 or w<960 or h<540 or abs(w/h-16/9)>.08:
        p.error("default artwork expects a landscape near-16:9 video, at least 960x540 with even dimensions")
    duration=float(src_info["format"]["duration"])
    frame_rate=v.get("avg_frame_rate","0/0")
    n,d=map(int,frame_rate.split("/"))
    if not n or not d:
        p.error("cannot determine source frame rate")
    fps=n/d
    tolerance=max(.025,1/fps)
    chapters=load_chapters(args.chapters,duration,tolerance)
    ass=create_ass(chapters,args.font)
    dst.parent.mkdir(parents=True,exist_ok=True)
    assets.mkdir()
    (assets/"chapter-header.ass").write_text(ass,encoding="utf-8")
    (assets/"chapters.json").write_text(json.dumps(chapters,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    with (assets/"chapters.ffmetadata").open("w",encoding="utf-8") as f:
        f.write(";FFMETADATA1\n")
        for c in chapters:
            # Safe metadata text: escape FFmetadata special characters.
            name=re.sub(r"([=;#\\])",r"\\\1",c["short"])
            f.write(f'[CHAPTER]\nTIMEBASE=1/1000\nSTART={round(c["start"]*1000)}\nEND={round(c["end"]*1000)}\ntitle=Part {c["part"]:02d} {name}\n\n')
    # Reserve exactly 10% of height and preserve source aspect to within rounding.
    ih=int(h*.9)//2*2; iw=int(w*ih/h)//2*2
    ox=(w-iw)//2; oy=h-ih
    vf=f"scale={iw}:{ih}:flags=lanczos,pad={w}:{h}:{ox}:{oy}:color=0x102D23,ass=chapter-header.ass"
    cmd=[ffmpeg,"-hide_banner","-loglevel","warning","-n","-i",str(src),"-f","ffmetadata","-i","chapters.ffmetadata",
         "-map","0:v:0","-map","0:a?","-map_metadata","1","-map_chapters","1","-vf",vf,"-c:v","libx264","-preset","veryfast","-crf","19","-pix_fmt","yuv420p","-r",frame_rate,"-c:a","aac","-movflags","+faststart",str(dst)]
    (assets/"render-command.json").write_text(json.dumps(cmd,ensure_ascii=False,indent=2)+"\n")
    run(cmd,cwd=assets)
    run([ffmpeg,"-v","error","-xerror","-i",str(dst),"-f","null","-"])
    info=probe(ffprobe,dst)
    sv=next(s for s in info["streams"] if s.get("codec_type")=="video")
    ov=float(info["format"]["duration"])
    if (sv["width"],sv["height"])!=(w,h) or abs(ov-duration)>max(.1,2/fps) or len(info.get("chapters",[]))!=len(chapters):
        raise RuntimeError("output validation failed")
    (assets/"validation.json").write_text(json.dumps({"decode":"passed","chapters":len(chapters),"source_duration":duration,"output_duration":ov,"width":w,"height":h,"source_fps":frame_rate,"output_fps":sv.get("avg_frame_rate")},ensure_ascii=False,indent=2)+"\n")
    for c in chapters:
        run([ffmpeg,"-v","error","-ss",str((c["start"]+c["end"])/2),"-i",str(dst),"-frames:v","1","-update","1",str(assets/f"part-{c['part']:02d}.png")])
    print(dst)
    print("Complete decode passed; inspect mid-Part frames in",assets)

if __name__=="__main__":
    main()
