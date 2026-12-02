"""Upload africanstandards.org files to R2 (bucket in ~/.r2/africanstandards.env, prefix site/). Optional args: path prefixes."""
import os,boto3,mimetypes,concurrent.futures,sys
env=dict(l.strip().split('=',1) for l in open(os.path.expanduser('~/.r2/africanstandards.env')) if '=' in l)
s3=boto3.client('s3',endpoint_url=f"https://{env['R2_ACCOUNT']}.r2.cloudflarestorage.com",aws_access_key_id=env['R2_ACCESS_KEY_ID'],aws_secret_access_key=env['R2_SECRET'],region_name='auto')
CT={'.webmanifest':'application/manifest+json','.txt':'text/plain; charset=utf-8','.html':'text/html; charset=utf-8','.xml':'application/xml','.svg':'image/svg+xml','.ico':'image/x-icon','.csv':'text/csv; charset=utf-8','.css':'text/css; charset=utf-8','.js':'text/javascript; charset=utf-8','.json':'application/json','.md':'text/plain; charset=utf-8','.cff':'text/plain; charset=utf-8'}
root='/home/claude/africanstandards'; only=sys.argv[1:]
files=[]
for d,ds,fs in os.walk(root):
    ds[:]=[x for x in ds if x!='.git']
    for f in fs:
        rel=os.path.relpath(os.path.join(d,f),root)
        if only and not any(rel.startswith(o) for o in only): continue
        files.append(rel)
def up(rel):
    s3.upload_file(os.path.join(root,rel),env['R2_BUCKET'],'site/'+rel,ExtraArgs={'ContentType':CT.get(os.path.splitext(rel)[1]) or mimetypes.guess_type(rel)[0] or 'application/octet-stream'}); return 1
with concurrent.futures.ThreadPoolExecutor(16) as ex: print('uploaded',sum(ex.map(up,files)),'to',env['R2_BUCKET'])
