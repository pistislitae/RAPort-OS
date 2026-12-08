"""Read four actual full-screen pixel sources; no window compositing or reference substitution."""
from pathlib import Path
import hashlib,json,os,re,signal,time
from PIL import Image,ImageChops,ImageStat
from x11_capture_diagnostics import read_compositor_overlay,read_direct_root
from x11_framebuffer_capture import read_framebuffer

def run_visual(probe):
    # Previous five native flag variants all froze root-window readback. Do not repeat them.
    # Diagnose the unchanged GLX config through independent actual output sources instead.
    base=(Path.home()/'picom-evaluation.conf').read_text()
    process=probe.spawn(['/usr/local/bin/desert-settings'],'visual-original-settings');time.sleep(5)
    trials=[];probe.result['glx_visual_trials']=trials
    identity=probe.test.get('original_helper_hashes_preserved',{}).get('passed') is True
    probe.result['capture_diagnostic_context']={'previous_run':47964599022,'previous_native_flag_variants_rejected':['unchanged','stencil','sync-fence','no-frame-pacing','combined'],'new_scope':'Compare GDK root/overlay, direct fresh XGetImage and shared framebuffer actual full-frame pixels for SAME unchanged original GLX configuration','no_effects_removed':True}
    row={'variant':'unchanged-independent-pixel-sources','configuration_sha256':hashlib.sha256(base.encode()).hexdigest(),'backend':'original-picom-glx','original_application_replaced':False,'blur_rounding_animation_removed':False,'pages':{},'checks':{},'capture_sources':{}}
    frames={}
    for name,heading in [('Home','Device Information'),('Panel','Panel Settings')]:
        activated=probe.activate_named(name);time.sleep(1)
        accessible=any(role=='label' and n==heading and len(b)==4 and b[0]>=800 for _,role,n,b in probe.widgets())
        filename='visual-independent-'+name.lower()
        shot=probe.shot(filename+'-root','Actual root readback of original Settings '+name+'; diagnostic, not accepted unless frame heading matches')
        candidates={'root':(Image.open(probe.out/(filename+'-root.png')).convert('RGB'),shot.get('acquisition',{}))}
        errors={}
        try:
            pixels,meta=read_compositor_overlay(1920,1080);target=probe.out/(filename+'-overlay.png');pixels.savev(str(target),'png',[],[])
            candidates['overlay']=(Image.open(target).convert('RGB'),meta)
        except Exception as e:errors['overlay']=type(e).__name__+': '+str(e)
        try:
            candidates['xgetimage']=read_direct_root(1920,1080)
        except Exception as e:errors['xgetimage']=type(e).__name__+': '+str(e)
        try:
            candidates['framebuffer']=read_framebuffer(Path.home()/'xvfb-framebuffer/Xvfb_screen0')
        except Exception as e:errors['framebuffer']=type(e).__name__+': '+str(e)
        row.setdefault('capture_errors',{})[name]=errors
        for source,(image,meta) in candidates.items():
            target=probe.out/(filename+'-'+source+'.png')
            if source!='root':
                image.save(target)
                probe.shots.append({'file':target.name,'description':'Actual '+source+' full-screen source of original Settings '+name+'; diagnostic until OCR gate passes','resolution':[1920,1080],'mode':probe.mode,'acquisition':meta})
            frames.setdefault(source,{})[name]=image
            crop=probe.out/(filename+'-'+source+'-content-crop.png');image.crop((810,280,1340,790)).save(crop)
            ocr=probe.run(['tesseract',str(crop),'stdout','--psm','11','-l','eng'],timeout=20)
            (probe.out/(filename+'-'+source+'-ocr.txt')).write_text(ocr.stdout+'\n'+ocr.stderr)
            normalized=re.sub('[^a-z]','',ocr.stdout.lower());expected=re.sub('[^a-z]','',heading.lower())
            r=row['capture_sources'].setdefault(source,{'pages':{},'checks':{},'acquisition':meta})
            r['pages'][name]={'activated':activated,'accessible_heading_visible':accessible,'actual_frame_ocr_contains_heading':expected in normalized,'ocr_exit_code':ocr.returncode,'image_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'content_crop_xyxy':[810,280,1340,790]}
    for source,r in row['capture_sources'].items():
        if set(r['pages'])!={'Home','Panel'}:continue
        diff=ImageChops.difference(frames[source]['Home'].crop((810,280,1340,790)),frames[source]['Panel'].crop((810,280,1340,790)))
        r['page_mean_absolute_RGB_difference']=ImageStat.Stat(diff).mean;home=r['pages']['Home'];panel=r['pages']['Panel']
        r['checks']={'home_frame_contains_actual_home_heading':home['activated'] and home['accessible_heading_visible'] and home['actual_frame_ocr_contains_heading'] and home['ocr_exit_code']==0,'panel_frame_contains_actual_panel_heading':panel['activated'] and panel['accessible_heading_visible'] and panel['actual_frame_ocr_contains_heading'] and panel['ocr_exit_code']==0,'page_pixels_actually_change':sum(r['page_mean_absolute_RGB_difference'])>2,'original_helper_identity_preserved':identity and process.poll() is None and probe.compositor.poll() is None}
    accepted=next((s for s in ['xgetimage','framebuffer','overlay','root'] if s in row['capture_sources'] and row['capture_sources'][s]['checks'] and all(row['capture_sources'][s]['checks'].values())),None)
    chosen=accepted or 'root';row['selected_consistent_capture_source']=chosen;row['accepted_consistent_capture_source']=accepted
    row['pages']=row['capture_sources'][chosen]['pages'];row['checks']=row['capture_sources'][chosen]['checks'];row['page_mean_absolute_RGB_difference']=row['capture_sources'][chosen].get('page_mean_absolute_RGB_difference')
    trials.append(row);(probe.out/'glx-dynamic-visual-trials.json').write_text(json.dumps(trials,indent=2))
    if process.poll() is None:os.killpg(process.pid,signal.SIGTERM)
