"""Self-contained viewer of actual Actions captures; never invent pixels or parity.
Only the encrypted evidence bundle may contain rendered original screenshots.
"""
import base64,hashlib,html,io,json,os
from pathlib import Path
from PIL import Image

LIMITS=['Runtime Python masih memerlukan paket historis; belum seluruh closure dari repositori Fedora45 saat ini.','JPEG8 resmi Fedora45 dan kesetaraan overview belum diterima lengkap.','Transaksi UI/PolicyKit dan dukungan seluruh jenis paket/dialog belum selesai; label kartu RPM harus dibuktikan pada run terkait.','Otomatisasi tema, hardware/login/SELinux, serta seluruh perilaku asli belum lulus.']
def render(rows):
    if not rows:raise ValueError('No actual Actions evidence: refusing stale placeholder gallery')
    cards=[];manifest=[]
    for row in rows:
        run=str(row['run_id']);sha=row['source_commit']
        if not run.isdigit() or len(sha)!=40 or any(c not in '0123456789abcdef' for c in sha):raise ValueError('Actual run and commit required')
        e=lambda x:html.escape(str(x),quote=True)
        image='';record={k:v for k,v in row.items() if k!='image_path'}
        if row.get('image_path'):
            path=Path(row['image_path']);data=path.read_bytes();im=Image.open(io.BytesIO(data)).convert('RGB');rgb=hashlib.sha256(im.tobytes()).hexdigest()
            if rgb!=row['authenticated_RGB_SHA256']:raise ValueError('Authenticated capture RGB mismatch')
            if path.suffix.lower()=='.webp':encoded=data
            else:
                buffer=io.BytesIO();im.save(buffer,format='WEBP',lossless=True);encoded=buffer.getvalue()
            if Image.open(io.BytesIO(encoded)).convert('RGB').tobytes()!=im.tobytes():raise ValueError('Image pixels changed')
            record.update(source_file_SHA256=hashlib.sha256(data).hexdigest(),RGB_SHA256=rgb,resolution=list(im.size),pixel_identical=True)
            image='<img loading="lazy" src="data:image/webp;base64,'+base64.b64encode(encoded).decode()+'" alt="'+e(row['title'])+'">'
        else:image='<p class="missing">'+e(row.get('image_omission_reason','Tidak ada tangkapan terautentikasi untuk run ini. Tidak memakai gambar run lama sebagai penggantinya.'))+'</p>'
        checks=''.join('<li>'+e(k)+' — <b>'+('LULUS' if v is True else 'GAGAL / BELUM TERBUKTI')+'</b></li>' for k,v in row['checks'].items())
        cards.append('<section><div class="head"><span class="tag">'+e(row['scope_status'])+'</span><h2>'+e(row['title'])+'</h2><p>'+e(row['description'])+'</p><p><a href="https://github.com/pistislitae/RAPort-OS/actions/runs/'+run+'">GitHub Actions #'+run+'</a> · commit <code>'+e(sha)+'</code></p></div>'+image+'<details open><summary>Hasil aktual dan provenance</summary><ul>'+checks+'</ul><p>Evidence report SHA256: <code>'+e(row['evidence_report_SHA256'])+'</code></p><p>Autentikasi: '+e(row.get('authentication','sealed evidence authenticated'))+'</p></details></section>')
        manifest.append(record)
    newest=max(int(x['run_id']) for x in rows)
    text='''<!doctype html><html lang="id"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Hasil terbaru — bukti aktual GitHub Actions</title><style>*{box-sizing:border-box}body{margin:0;background:#101719;color:#e6edeb;font:16px/1.65 system-ui,sans-serif}main{max-width:1300px;margin:auto;padding:32px 22px}header{padding:28px 0}h1{font-size:clamp(30px,5vw,54px);line-height:1.15;max-width:900px;margin:15px 0}h2{font-size:25px;margin:10px 0}p{max-width:1000px;color:#baccc6}a{color:#9de3c4}code{word-break:break-all;font-size:12px}section{border:1px solid #38514a;border-radius:16px;overflow:hidden;margin:25px 0;background:#182320}.head,details{padding:24px}img{width:100%;height:auto;display:block;background:#050706}.tag{display:inline-block;background:#253c34;border:1px solid #578674;border-radius:20px;padding:5px 12px;color:#b1e8d2;font-size:12px;letter-spacing:.06em}.notice{padding:22px;border:1px solid #a07a3f;border-radius:12px;background:#322a1c;color:#ffe2ab}.missing{padding:24px;color:#ffd49b}footer{padding:25px 0;color:#a2b2ac}li{margin:7px 0}summary{cursor:pointer;font-weight:700}</style><main><header><span class="tag">BUKTI AKTUAL · BUKAN RENDER REKAAN</span><h1>Hasil terbaru dari GitHub Actions</h1><p>Run terbaru dalam halaman ini: <strong>#NEWEST</strong>. Setiap bagian memakai run terbaru untuk lingkupnya sendiri; nomor run dan commit ditampilkan. Gambar lama tidak dinyatakan sebagai hasil run baru.</p><div class="notice"><strong>Belum 100% setara Desert OS.</strong> Main/release tetap dibekukan; rename RAPort OS ditahan. Lulus terbatas tidak sama dengan seluruh fungsi lulus.</div></header>CARDS<section><div class="head"><h2>Penghambat yang masih terbuka</h2><ul>LIMITS</ul><p>Lingkungan pengujian Xvfb/container, bukan boot fisik Fedora Spin. Peringatan inner sandbox Glycin tidak dianggap lolos keamanan produksi. Laporan kegagalan tetap disimpan.</p></div></section><footer>Tangkapan asli, piksel diverifikasi terhadap bukti terautentikasi. Tidak ada stylesheet, font, skrip, atau gambar eksternal yang diperlukan untuk pratinjau. full_parity = false.</footer></main></html>'''
    text=text.replace('NEWEST',str(newest)).replace('CARDS',''.join(cards)).replace('LIMITS',''.join('<li>'+html.escape(x)+'</li>' for x in LIMITS))
    return text,{'latest_run_id':newest,'full_parity':False,'main_release_modified':False,'captures':manifest,'embedded_capture_count':sum(bool(x.get('image_path')) for x in rows),'HTML_SHA256':hashlib.sha256(text.encode()).hexdigest()}

def build_action_gallery(private,chosen,mode):
    """Called only inside sealing step; output remains inside encrypted evidence."""
    run=os.environ['GITHUB_RUN_ID'];sha=os.environ['GITHUB_SHA'];rows=[]
    frames=[x for x in chosen.get('screenshots',[]) if (private/mode/Path(x['file']).name).is_file()]
    for frame in frames[-2:]:
        path=private/mode/Path(frame['file']).name;rgb=hashlib.sha256(Image.open(path).convert('RGB').tobytes()).hexdigest()
        checks={k:v.get('passed') is True for group in ['tests','repository_python_original_action_checks','repository_exporter_visual_checks','native_theme_action_checks','repository_settings_original_checks'] for k,v in chosen.get(group,{}).items()}
        rows.append({'run_id':run,'source_commit':sha,'title':frame['description'],'description':'Tangkapan run ini, mode '+mode+'. Status: '+chosen['status'],'scope_status':'Pemeriksaan run ini; bukan full parity','checks':checks,'evidence_report_SHA256':hashlib.sha256(json.dumps(chosen,sort_keys=True).encode()).hexdigest(),'image_path':str(path),'authenticated_RGB_SHA256':rgb,'authentication':'Captured inside this Actions run; whole gallery subsequently sealed with recipient public key'})
    if not rows:return None
    page,manifest=render(rows);dest=private/'latest-gallery';dest.mkdir(exist_ok=True);(dest/'index.html').write_text(page);(dest/'screenshot-manifest.json').write_text(json.dumps(manifest,indent=2));return manifest
