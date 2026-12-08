"""Verify actual changing GLX frame contents, not only AT-SPI state or nonblack pixels."""
from pathlib import Path
import hashlib,json,os,re,signal,time
from PIL import Image,ImageChops,ImageStat

def run_visual(probe):
    base=(Path.home()/'picom-evaluation.conf').read_text()
    variants=[('unchanged',base),('stencil',base.replace('glx-no-stencil = true;','glx-no-stencil = false;')),
      ('sync-fence',base+'\nxrender-sync-fence = true;\n'),('no-frame-pacing',base+'\nno-frame-pacing = true;\n'),
      ('combined',base.replace('glx-no-stencil = true;','glx-no-stencil = false;')+'\nxrender-sync-fence = true;\nno-frame-pacing = true;\n')]
    process=probe.spawn(['/usr/local/bin/desert-settings'],'visual-original-settings');time.sleep(5)
    trials=[];probe.result['glx_visual_trials']=trials
    identity=probe.test.get('original_helper_hashes_preserved',{}).get('passed') is True
    for index,(variant,text) in enumerate(variants):
        probe.activate_named('Home');time.sleep(.5)
        if probe.compositor is not None and probe.compositor.poll() is None:
            os.killpg(probe.compositor.pid,signal.SIGTERM);probe.compositor.wait(timeout=8)
        time.sleep(1)
        conf=Path.home()/('glx-visual-'+variant+'.conf');conf.write_text(text)
        (probe.out/conf.name).write_text(text)
        probe.compositor=probe.spawn(['/usr/local/bin/picom','--config',str(conf)],'visual-picom-'+variant);time.sleep(3)
        row={'variant':variant,'configuration_sha256':hashlib.sha256(text.encode()).hexdigest(),'backend':'original-picom-glx','original_application_replaced':False,'blur_rounding_animation_removed':False,'pages':{},'checks':{}}
        frames={}
        for name,heading in [('Home','Device Information'),('Panel','Panel Settings')]:
            activated=probe.activate_named(name);time.sleep(1)
            accessible=any(role=='label' and n==heading and len(b)==4 and b[0]>=800 for _,role,n,b in probe.widgets())
            filename='visual-'+str(index)+'-'+variant+'-'+name.lower()
            probe.shot(filename,'Actual original Settings '+name+' on GLX; variant '+variant+'; accept only if frame heading matches')
            image=Image.open(probe.out/(filename+'.png')).convert('RGB');frames[name]=image
            roi=image.crop((810,280,1340,790));path=probe.out/(filename+'-content-crop.png');roi.save(path)
            ocr=probe.run(['tesseract',str(path),'stdout','--psm','11','-l','eng'],timeout=20)
            (probe.out/(filename+'-ocr.txt')).write_text(ocr.stdout+'\n'+ocr.stderr)
            normalized=re.sub('[^a-z]','',ocr.stdout.lower());expected=re.sub('[^a-z]','',heading.lower())
            row['pages'][name]={'activated':activated,'accessible_heading_visible':accessible,'actual_frame_ocr_contains_heading':expected in normalized,'ocr_exit_code':ocr.returncode,'image_sha256':hashlib.sha256((probe.out/(filename+'.png')).read_bytes()).hexdigest(),'content_crop_xyxy':[810,280,1340,790]}
        difference=ImageChops.difference(frames['Home'].crop((810,280,1340,790)),frames['Panel'].crop((810,280,1340,790)))
        row['page_mean_absolute_RGB_difference']=ImageStat.Stat(difference).mean
        home=row['pages']['Home'];panel=row['pages']['Panel']
        row['checks']={'home_frame_contains_actual_home_heading':home['activated'] and home['accessible_heading_visible'] and home['actual_frame_ocr_contains_heading'] and home['ocr_exit_code']==0,
          'panel_frame_contains_actual_panel_heading':panel['activated'] and panel['accessible_heading_visible'] and panel['actual_frame_ocr_contains_heading'] and panel['ocr_exit_code']==0,
          'page_pixels_actually_change':sum(row['page_mean_absolute_RGB_difference'])>2,
          'original_helper_identity_preserved':identity and process.poll() is None and probe.compositor.poll() is None}
        trials.append(row);(probe.out/'glx-dynamic-visual-trials.json').write_text(json.dumps(trials,indent=2))
        if all(row['checks'].values()):break
    if process.poll() is None:os.killpg(process.pid,signal.SIGTERM)
