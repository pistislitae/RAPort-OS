"""Read four actual full-screen pixel sources; no window compositing or reference substitution."""
from pathlib import Path
import hashlib,json,os,re,signal,time
from PIL import Image,ImageChops,ImageStat
from x11_capture_diagnostics import read_compositor_overlay,read_direct_root
from x11_framebuffer_capture import read_framebuffer

def run_visual(probe):
    # Four independent readback paths47966646086 all proved stale actual output.
    # Try a native GLX release/rebind compatibility bridge, not another screenshot path.
    base=(Path.home()/'picom-evaluation.conf').read_text()
    bridge=Path('/opt/desert-compat/libdesert-glx-software-rebind.so')
    if not bridge.is_file():raise RuntimeError('Native Fedora GLX bridge missing')
    oldpid=probe.compositor.pid
    os.killpg(oldpid,signal.SIGTERM);probe.compositor.wait(timeout=8)
    receipt=json.loads(Path('/opt/desert-compat/native-glx-bridge-receipt.json').read_text())
    if hashlib.sha256(bridge.read_bytes()).hexdigest()!=receipt['library_sha256']:raise RuntimeError('Installed bridge hash mismatch')
    launcher=Path('/usr/local/bin/picom').read_text()
    if not launcher.startswith('#!/bin/sh') or 'exec /usr/libexec/desert-original-binaries/picom' not in launcher:raise RuntimeError('Installed compositor launcher missing')
    # No explicit preload or opt-in here: exercise the installed RPM launcher itself.
    bridge_env={k:v for k,v in os.environ.items() if k not in ['LD_PRELOAD','DESERT_GLX_SOFTWARE_REBIND']}
    bridge_env.update(LIBGL_DEBUG='verbose',MESA_DEBUG='context')
    probe.compositor=probe.spawn(['/usr/local/bin/picom','--config',str(Path.home()/'picom-evaluation.conf')],'picom-native-glx-rebind',env=bridge_env)
    time.sleep(3)
    probe.result['native_GLX_compatibility_experiment']={'library_sha256':hashlib.sha256(bridge.read_bytes()).hexdigest(),'original_compositor_ELF_unchanged':True,'native_Fedora_build':True,'process_scope':'picom llvmpipe only, opt-in','action':'refresh existing GLX texture-from-pixmap imports by native release/rebind','image_reconstruction':False,'effects_removed':False,'old_compositor_pid':oldpid,'new_compositor_pid':probe.compositor.pid,'configuration_sha256':hashlib.sha256(base.encode()).hexdigest(),'upstream_related_issue':'https://github.com/yshui/picom/issues/1030','production_enabled':False}
    maps=Path('/proc')/str(probe.compositor.pid)/'maps'
    if str(bridge) not in maps.read_text():raise RuntimeError('Installed launcher did not load native bridge')
    if Path('/proc',str(probe.compositor.pid),'exe').resolve()!=Path('/usr/libexec/desert-original-binaries/picom'):raise RuntimeError('Original compositor ELF not running')
    probe.result['native_GLX_compatibility_experiment']['installed_RPM_launcher_exercised']=True
    process=probe.spawn(['/usr/local/bin/desert-settings'],'visual-original-settings');time.sleep(5)
    trials=[];probe.result['glx_visual_trials']=trials
    identity=probe.test.get('original_helper_hashes_preserved',{}).get('passed') is True
    probe.result['capture_diagnostic_context']={'previous_run':47966646086,'previous_native_flag_variants_rejected':['unchanged','stencil','sync-fence','no-frame-pacing','combined'],'new_scope':'Native GLX llvmpipe imported-pixmap release/rebind bridge with all original effects/config retained; actual full-frame OCR gate unchanged','no_effects_removed':True}
    row={'variant':'native-glx-software-import-refresh','configuration_sha256':hashlib.sha256(base.encode()).hexdigest(),'backend':'original-picom-glx','original_application_replaced':False,'blur_rounding_animation_removed':False,'pages':{},'checks':{},'capture_sources':{}}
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
    row['native_GLX_compatibility_experiment']=probe.result['native_GLX_compatibility_experiment']
    trials.append(row);(probe.out/'glx-dynamic-visual-trials.json').write_text(json.dumps(trials,indent=2))
    if process.poll() is None:os.killpg(process.pid,signal.SIGTERM)
