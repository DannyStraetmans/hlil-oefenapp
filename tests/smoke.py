"""Smoke test: python3 tests/smoke.py aac 'iPhone 12' PACKDIR (packs from mkpack.py; needs Playwright Chromium)."""
import sys, time, subprocess, json
from pathlib import Path
from playwright.sync_api import sync_playwright
APP=str(Path(__file__).resolve().parent.parent/'app')
srv=subprocess.Popen([sys.executable,'-m','http.server','8813','--bind','127.0.0.1','-d',APP],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
time.sleep(1)
codec=sys.argv[1]; devname=sys.argv[2]; PACKS=sys.argv[3] if len(sys.argv)>3 else '.'
ok=[]; 
def check(c,msg):
    print(('PASS ' if c else 'FAIL ')+msg); ok.append(c)
HOOK="""
window.__starts=[]; window.__decodes=0;
const S=AudioBufferSourceNode.prototype.start;
AudioBufferSourceNode.prototype.start=function(){ window.__starts.push({args:[].slice.call(arguments), loop:this.loop, ls:this.loopStart, le:this.loopEnd}); return S.apply(this,arguments); };
for (const C of [BaseAudioContext]) { const D=C.prototype.decodeAudioData; C.prototype.decodeAudioData=function(){ window.__decodes++; return D.apply(this,arguments); }; }
"""
try:
  with sync_playwright() as p:
    b=p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    ctx=b.new_context(**p.devices[devname])
    ctx.add_init_script(HOOK)
    pg=ctx.new_page(); errs=[]
    pg.on('pageerror',lambda e: errs.append(str(e)))
    pg.on('dialog',lambda d: d.accept())
    pg.goto('http://127.0.0.1:8813/'); pg.wait_for_selector('#file',state='attached')
    check('Versie 1.3.0' in pg.inner_text('#view'),'version 1.3.0 visible')
    pg.set_input_files('#file',[f'{PACKS}/normaal-{codec}.hlmix',f'{PACKS}/set-{codec}.hlmix'])
    pg.wait_for_selector('text=Repetitie set (3 songs)')
    files=lambda: pg.evaluate("DB.all('files').then(a=>a.length)")
    nsongs=lambda: pg.evaluate("DB.all('songs').then(a=>a.length)")
    check(nsongs()==4 and files()==2,f'4 songs, 2 stored blobs (got {nsongs()}, {files()})')
    pg.click('button[data-folder="Repetitie set"]'); pg.wait_for_timeout(300)
    titles=pg.eval_on_selector_all('.song .t b','e=>e.map(x=>x.textContent)')
    check(titles==['Song Een','Song Twee','Song Drie'],f'folder shows 3 songs in set order {titles}')
    def open_song(t):
        pg.click(f'.song:has-text("{t}") button[data-open]'); pg.wait_for_selector('#seek',timeout=20000); pg.wait_for_timeout(200)
    def st(): return pg.evaluate("({pos:player.position(),dur:player.duration,base:player.base,playing:player.playing,len:player.tracks[0].buffer.duration,time:document.querySelector('#time').textContent,title:document.querySelector('#title').textContent})")
    def freq(): # zero crossings of track 0 over the song's range in the buffer
        return pg.evaluate("""(()=>{const t=player.tracks[0].buffer,d=t.getChannelData(0),r=t.sampleRate,a=Math.round((player.base+1)*r),n=Math.round(5*r);let z=0;for(let i=a+1;i<a+n;i++) if((d[i-1]<0)!==(d[i]<0)) z++;return z/2/5;})()""")
    for i,(t,f0,start,end) in enumerate([('Song Een',200,0,11.5),('Song Twee',300,12,23.5),('Song Drie',400,24,35.9)]):
        if i==0: open_song(t)
        else:
            pg.evaluate("window.__decodes=0"); pg.click('button[aria-label="Volgende song"]'); pg.wait_for_function(f"document.querySelector('#title').textContent==={json.dumps(t)} && document.querySelector('#seek')"); pg.wait_for_timeout(300)
            check(pg.evaluate("window.__decodes")==0,f'{t}: decoded buffers reused (same pack, no decode)')
        s=st()
        check(abs(s['dur']-(end-start))<0.05 and s['base']==start and s['time'].startswith('0:00 / 0:1'),f'{t}: range {s}')
        check(abs(freq()-f0)<5,f'{t}: audio content matches range ({freq():.0f} Hz, want {f0})')
        pg.evaluate("window.__starts=[]"); pg.click('#play'); pg.wait_for_timeout(1200)
        s=st(); st0=pg.evaluate("window.__starts[0]")
        check(s['playing'] and 0.8<s['pos']<1.6 and abs(st0['args'][1]-start)<0.01 and abs(st0['args'][2]-(end-start))<0.05,f'{t}: plays from range start, limited to range {st0["args"]} pos={s["pos"]:.2f}')
        # seek near end: must stop at end of range and rewind to 0
        pg.evaluate("(()=>{const e=document.querySelector('#seek');e.value=player.duration-0.6;e.dispatchEvent(new Event('change',{bubbles:true}));})()")
        pg.wait_for_timeout(1500); s=st()
        check((not s['playing']) and s['pos']==0,f'{t}: stops at end of range, back to 0:00 ({s["pos"]})')
    # A-B loop within range (Song Drie, base 24)
    pg.evaluate("player.seek(2)"); pg.click('#setA'); pg.evaluate("player.seek(4)"); pg.click('#setB')
    pg.evaluate("window.__starts=[]"); pg.click('#play'); pg.wait_for_timeout(2600)
    s=st(); a=pg.evaluate("window.__starts[0]")
    check(a['loop'] and abs(a['ls']-26)<0.01 and abs(a['le']-28)<0.01 and 2<=s['pos']<=4.01,f'A-B loop maps into range (loop {a["ls"]}-{a["le"]}, pos {s["pos"]:.2f})')
    pg.click('#loopclear'); pg.click('#play')
    # position memory + per-song mix
    pg.evaluate("player.seek(7)"); pg.evaluate("player.tracks[1].value=50; saveMix(true)"); pg.wait_for_timeout(300)
    pg.click('#back'); pg.wait_for_selector('#file',state='attached'); open_song('Song Drie')
    s=st(); check(s['time'].startswith('0:07') and pg.evaluate("player.tracks[1].value")==50,f'position + mix remembered per song ({s["time"]})')
    pg.click('#back'); pg.wait_for_selector('#file',state='attached'); open_song('Song Een')
    check(pg.evaluate("player.tracks[1].value")==100,'other song of pack has its own mix')
    # Crop path (memory budget too small for the full pack)
    pg.click('#back'); pg.wait_for_selector('#file',state='attached')
    pg.evaluate("window.memoryBudgetMB=()=>1; player.dropCache()")
    open_song('Song Twee'); s=st()
    check(s['base']==0 and abs(s['len']-11.5)<0.05 and abs(freq()-300)<5 and pg.evaluate("player.cache")is None,f'low memory: only the range is kept per track (len {s["len"]:.2f}, {freq():.0f} Hz)')
    pg.evaluate("window.__starts=[]"); pg.click('#play'); pg.wait_for_timeout(800); s=st()
    check(s['playing'] and s['pos']>0.5,'low memory: plays')
    pg.click('#play'); pg.evaluate("window.memoryBudgetMB=()=>170")
    # delete Song Twee: blob must stay
    pg.click('#back'); pg.wait_for_selector('#file',state='attached')
    pg.click('.song:has-text("Song Twee") button[data-more]'); pg.click('#m-del'); pg.wait_for_timeout(500)
    titles=pg.eval_on_selector_all('.song .t b','e=>e.map(x=>x.textContent)')
    check(titles==['Song Een','Song Drie'] and files()==2,f'delete one: {titles}, blobs {files()}')
    for t in ['Song Een','Song Drie']:
        open_song(t); pg.click('#play'); pg.wait_for_timeout(700); s=st()
        check(s['playing'] and s['pos']>0.3,f'{t} still plays after delete'); pg.click('#back'); pg.wait_for_selector('#file',state='attached')
    for t in ['Song Een','Song Drie']:
        pg.click(f'.song:has-text("{t}") button[data-more]'); pg.click('#m-del'); pg.wait_for_timeout(400)
    check(nsongs()==1 and files()==1,f'delete all of pack frees the shared audio (songs {nsongs()}, blobs {files()})')
    # normal song unchanged
    pg.click('button[data-folder="Alle songs"]'); pg.wait_for_timeout(200)
    open_song('Normale song'); pg.evaluate("window.__starts=[]"); pg.click('#play'); pg.wait_for_timeout(800); s=st(); a=pg.evaluate("window.__starts[0]")
    check(s['playing'] and abs(s['dur']-20)<0.1 and len(a['args'])==2 and s['base']==0,f'normal song plays as before (args {a["args"]}, dur {s["dur"]:.2f})')
    pg.click('#play'); pg.click('#back'); pg.wait_for_selector('#file',state='attached')
    pg.click('.song:has-text("Normale song") button[data-more]'); pg.click('#m-del'); pg.wait_for_timeout(400)
    check(nsongs()==0 and files()==0,'all deleted, storage empty')
    check(not errs,f'no page errors {errs}')
    b.close()
finally:
    srv.terminate()
print('RESULT', 'ALL PASS' if all(ok) else f'{ok.count(False)} FAIL')
