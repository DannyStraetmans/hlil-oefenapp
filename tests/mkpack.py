"""Test .hlmix packs: python3 tests/mkpack.py [aac|wav] OUTDIR (one normal pack, one with 3 "songs")."""
import json, subprocess, sys, zipfile, tempfile
from pathlib import Path
# Follows r13/app/recorder/export.py export_practice_pack: stored zip, manifest.json,
# mono AAC 44.1 kHz 64k per channel (channels/chNN.m4a) and per group (groups/<key>.m4a).
def tone(path, segs, codec):
    # segs: list of (seconds, freq) concatenated
    inputs, filt = [], []
    for i,(sec,f) in enumerate(segs):
        inputs += ['-f','lavfi','-i',f'sine=frequency={f}:sample_rate=44100:duration={sec}']
    n=len(segs)
    graph=''.join(f'[{i}:a]' for i in range(n))+f'concat=n={n}:v=0:a=1[o]'
    args=['ffmpeg','-hide_banner','-loglevel','error','-y',*inputs,'-filter_complex',graph,'-map','[o]','-ac','1','-ar','44100']
    args += (['-c:a','aac','-b:a','64k','-movflags','+faststart'] if codec=='aac' else ['-c:a','pcm_s16le','-f','wav'])
    subprocess.run(args+[str(path)],check=True)
def pack(out, title, segs_per_song, songs=None, codec='aac'):
    tmp=Path(tempfile.mkdtemp())
    (tmp/'channels').mkdir(); (tmp/'groups').mkdir()
    chans=[('ch01','Kick','drums',1),('ch02','Bass DI','bass',2),('ch03','Lead vox','vocals',3)]
    total=sum(s for s,_ in segs_per_song)
    channels=[]; groups=[]
    for cid,name,g,mul in chans:
        tone(tmp/'channels'/f'{cid}.m4a',[(s,f*mul) for s,f in segs_per_song],codec)
        channels.append({'id':cid,'track':mul,'name':name,'group':g,'file':f'channels/{cid}.m4a'})
        tone(tmp/'groups'/f'{g}.m4a',[(s,f*mul) for s,f in segs_per_song],codec)
        groups.append({'id':g,'name':{'drums':'Drums','bass':'Bas','vocals':'Zang'}[g],'file':f'groups/{g}.m4a','channels':[cid]})
    m={'format':'hlmix','version':1,'title':title,'source':'test','duration':round(total,3),'sample_rate':44100,
       'created':'2026-12-10T12:00:00+01:00','channels':channels,'groups':groups}
    if songs is not None: m['songs']=songs
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_STORED) as z:
        z.writestr('manifest.json',json.dumps(m,ensure_ascii=False,indent=1))
        for p in sorted(tmp.rglob('*.m4a')): z.write(p,arcname=p.relative_to(tmp).as_posix())
codec=sys.argv[1] if len(sys.argv)>1 else 'aac'
out=Path(sys.argv[2] if len(sys.argv)>2 else '.')
pack(out/f'normaal-{codec}.hlmix','Normale song',[(20,220)],codec=codec)
pack(out/f'set-{codec}.hlmix','Repetitie set',[(12,200),(12,300),(12,400)],
     songs=[{'title':'Song Een','start':0.0,'end':11.5},{'title':'Song Twee','start':12.0,'end':23.5},{'title':'Song Drie','start':24.0,'end':35.9}],codec=codec)
