"""HY V2.8: Vercel Flask API + Supabase PostgREST/Storage. No local writes."""
import os, json, hmac, base64, re, io, hashlib, html, logging
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from urllib.parse import urlsplit
from flask import Flask, request, jsonify, Response, send_from_directory
from PIL import Image, ImageOps
ROOT = Path(__file__).resolve().parent
app = Flask(__name__, static_folder=None)
app.config['MAX_CONTENT_LENGTH'] = 3_900_000
Image.MAX_IMAGE_PIXELS = 25_000_000
SEED = json.loads((ROOT / 'seed.json').read_text(encoding='utf-8'))
STATIC_IMAGES = set(json.loads((ROOT / 'image_manifest.json').read_text()))
ORIGIN = os.getenv('HY_PUBLIC_ORIGIN','http://localhost:8080').rstrip('/')
SUPA = os.getenv('SUPABASE_URL','').rstrip('/')
KEY = os.getenv('SUPABASE_SECRET_KEY') or os.getenv('SUPABASE_SERVICE_ROLE_KEY','')
USER = os.getenv('HY_ADMIN_USER','admin')
PASSWORD = os.getenv('HY_ADMIN_PASSWORD','')
BUCKET = 'hy-images'
ALLOWED = {ORIGIN, *[x.strip().rstrip('/') for x in os.getenv('HY_ALLOWED_ORIGINS','').split(',') if x.strip()]}
REMOTE_PREFIX = SUPA + '/storage/v1/object/public/' + BUCKET + '/'
IMG_RE = r'[a-f0-9]{24}\.webp'

def configured():
    return bool(re.fullmatch(r'https://[a-zA-Z0-9-]+\.supabase\.co', SUPA) and KEY)

def supa(path, method='GET', data=None, content_type='application/json', extra=None):
    if not configured(): raise RuntimeError('Supabase chưa được cấu hình')
    headers = {'apikey':KEY, 'Content-Type':content_type}
    # Legacy JWT service_role key or new sb_secret key; never send to browser.
    if not KEY.startswith('sb_secret_'): headers['Authorization']='Bearer '+KEY
    headers.update(extra or {})
    req = Request(SUPA+path, data=data, headers=headers, method=method)
    with urlopen(req, timeout=20) as response:
        b=response.read()
        return json.loads(b) if b else None

def get_state():
    rows = supa('/rest/v1/hy_state?id=eq.1&select=revision,payload')
    if len(rows)!=1: raise RuntimeError('Run setup_supabase.sql first')
    row=rows[0]
    return dict(row['payload'] if row['payload'] is not None else SEED, revision=row['revision'])

def authorized():
    expected='Basic '+base64.b64encode(f'{USER}:{PASSWORD}'.encode()).decode()
    return len(PASSWORD)>=12 and hmac.compare_digest(request.headers.get('Authorization',''), expected)

def deny():
    return Response('Yêu cầu đăng nhập quản trị',401,{'WWW-Authenticate':'Basic realm="HY Admin", charset="UTF-8"'},mimetype='text/plain')

def write_guard():
    if not authorized(): return deny()
    if request.headers.get('Origin') not in ALLOWED or not request.is_json:
        return jsonify(error='Origin hoặc định dạng không hợp lệ'),403
    if not configured(): return jsonify(error='Chưa cấu hình Supabase'),503

@app.after_request
def headers(r):
    r.headers['Cache-Control']='no-store'
    r.headers['X-Content-Type-Options']='nosniff'
    r.headers['X-Frame-Options']='DENY'
    r.headers['Referrer-Policy']='strict-origin-when-cross-origin'
    image_host=SUPA if configured() else ''
    r.headers['Content-Security-Policy']=f"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob: {image_host}; connect-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'self'"
    return r

@app.get('/')
@app.get('/index.html')
@app.get('/admin')
def page():
    if request.path=='/admin' and not authorized(): return deny()
    return Response((ROOT/'index.html').read_text(encoding='utf-8').replace('__PUBLIC_ORIGIN__',html.escape(ORIGIN,quote=True)),mimetype='text/html')

# Local development fallback; Vercel serves public/ via CDN.
@app.get('/images/<name>')
def images(name):
    if not re.fullmatch(IMG_RE,name): return '',404
    return send_from_directory(ROOT/'public'/'images',name)

@app.get('/api/state')
def state():
    try: return jsonify(get_state())
    except Exception:
        app.logger.exception('Database read failed')
        return jsonify(error='Không kết nối được cơ sở dữ liệu'),503

def picture(v):
    if not isinstance(v,str): raise ValueError('Ảnh không hợp lệ')
    if re.fullmatch(r'/images/'+IMG_RE,v) and v in STATIC_IMAGES: return v
    if configured() and v.startswith(REMOTE_PREFIX) and re.fullmatch(IMG_RE,v[len(REMOTE_PREFIX):]): return v
    raise ValueError('Ảnh chưa được tải lên kho lưu trữ')

def text(v, length=4000, strict=True):
    if not isinstance(v,str) or len(v)>length or (strict and any(c in v for c in '<>\"\'&')): raise ValueError('Thông tin văn bản không hợp lệ')
    return v

def integer(v,lo=0,hi=1000000000):
    if type(v) is not int or not lo<=v<=hi: raise ValueError('Giá hoặc số lượng không hợp lệ')
    return v

def rule(r):
    integer(r['flat']); tiers=r['tiers']; last=99
    if not isinstance(tiers,list) or not tiers or len(tiers)>100 or tiers[0][0]!=100: raise ValueError('Mốc giá đầu phải là 100')
    for n,p in tiers:
        integer(n,last+1); integer(p,1); last=n
    for k in ('paper','print','note'): text(r.get(k,''))
    for key,label,fee in r.get('extras',[]):
        if not re.fullmatch(r'\w+',key): raise ValueError('Phụ phí không hợp lệ')
        text(label);integer(fee)

def validate(v):
    for k,t in [('items',list),('rules',dict),('pins',dict),('lineInfo',dict),('siteSettings',dict),('bannerSettings',dict)]:
        if not isinstance(v[k],t): raise ValueError('Dữ liệu không hợp lệ')
    if not v['rules'] or len(v['items'])>5000: raise ValueError('Kho mẫu không hợp lệ')
    for k,r in v['rules'].items():
        text(k,150)
        if k in ('__proto__','constructor','prototype'): raise ValueError('Tên dòng không hợp lệ')
        rule(r)
        info=v['lineInfo'][k];integer(info[0]);text(info[1]);text(info[2])
    codes=set()
    for x in v['items']:
        code=text(x['code'],100)
        if not code or code.casefold() in codes or code in ('__proto__','constructor','prototype'): raise ValueError('Mã mẫu bị trùng hoặc không hợp lệ')
        codes.add(code.casefold())
        if x['line'] not in v['rules']: raise ValueError('Dòng thiệp không tồn tại')
        for k in ('name','color','kind','days','paper','print','note'): text(x.get(k,''))
        picture(x['src'])
        for p in x.get('gallery',[]): picture(p)
        if x.get('customRule'):rule(x['customRule'])
        if x.get('kind')!='Thiệp cưới':x['hidden']=True
        integer(x.get('price',0))
    for code,p in v['pins'].items():
        text(code,100);integer(p.get('rank',999),0);integer(p.get('discount',0))
        for k in ('featured','sale','best'):
            if type(p.get(k,False)) is not bool: raise ValueError('Ghim không hợp lệ')
    s=v['siteSettings'];picture(s['logo'])
    for k,val in s.items():
        if k=='logo':continue
        text(val,4000,strict=False)
        if k in ('map','zalo','facebook','tiktok') and val and (urlsplit(val).scheme not in ('http','https') or not urlsplit(val).netloc):raise ValueError('Link không hợp lệ')
    b=v['bannerSettings'];integer(b['seconds'],2,60)
    if not isinstance(b['entries'],list) or len(b['entries'])>12:raise ValueError('Tối đa 12 banner')
    for x in b['entries']:
        picture(x['desktop'])
        if x.get('mobile'):picture(x['mobile'])
        text(x.get('alt',''),4000,False)
        if type(x.get('enabled')) is not bool:raise ValueError('Banner không hợp lệ')
        if x.get('line') and x['line'] not in v['rules']:x['line']=''
    return v

@app.post('/api/upload')
def upload():
    guard=write_guard()
    if guard is not None:return guard
    try:
        data=request.get_json()['image'];m=re.fullmatch(r'data:image/(?:png|jpeg|webp);base64,([A-Za-z0-9+/=]+)',data)
        if not m: raise ValueError('Ảnh không hợp lệ')
        raw=base64.b64decode(m[1],validate=True)
        im=Image.open(io.BytesIO(raw));im=ImageOps.exif_transpose(im);im.thumbnail((1920,1920))
        buf=io.BytesIO();im.convert('RGBA' if 'A' in im.getbands() else 'RGB').save(buf,'WEBP',quality=85);b=buf.getvalue()
        if len(b)>2_500_000:raise ValueError('Ảnh quá lớn')
        name=hashlib.sha256(b).hexdigest()[:24]+'.webp'
        supa('/storage/v1/object/'+BUCKET+'/'+name,'POST',b,'image/webp',{'x-upsert':'true','cache-control':'31536000'})
        return jsonify(url=REMOTE_PREFIX+name)
    except (ValueError,KeyError,TypeError,OSError,Image.DecompressionBombError):return jsonify(error='Không đọc được ảnh hoặc ảnh quá lớn'),400
    except Exception:
        app.logger.exception('Upload failed');return jsonify(error='Không lưu được ảnh trên Supabase'),503

@app.post('/api/state')
def save():
    guard=write_guard()
    if guard is not None:return guard
    try:
        v=request.get_json();rev=integer(v.pop('revision'),0,10**15);validate(v)
        payload=json.dumps({'payload':v,'revision':rev+1},ensure_ascii=False).encode()
        rows=supa(f'/rest/v1/hy_state?id=eq.1&revision=eq.{rev}','PATCH',payload,extra={'Prefer':'return=representation'})
        if not rows:return jsonify(error='Dữ liệu đã thay đổi trên thiết bị khác. Tải lại trang trước khi sửa.'),409
        return jsonify(dict(rows[0]['payload'],revision=rows[0]['revision']))
    except (ValueError,KeyError,TypeError,IndexError):return jsonify(error='Dữ liệu không hợp lệ; kiểm tra các trường và giá.'),400
    except Exception:
        app.logger.exception('Database write failed');return jsonify(error='Không lưu được dữ liệu trên Supabase'),503

if __name__=='__main__':
    app.run(host='127.0.0.1',port=8080,debug=False)
