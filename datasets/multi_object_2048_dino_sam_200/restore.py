#!/usr/bin/env python3
"""Restore the verified complete images + DINO/SAM masks archive."""
from pathlib import Path
import argparse,hashlib,json,os,urllib.request,zipfile
R=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument('--download',action='store_true',help='Download missing parts from the repository');ap.add_argument('--no-extract',action='store_true');ap.add_argument('--output',type=Path,default=R/'restored');args=ap.parse_args()
m=json.loads((R/'manifest.json').read_text());archive=R/m['archive_name']
def digest(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  while b:=f.read(4*1024*1024):h.update(b)
 return h.hexdigest()
for c in m['chunks']:
 p=R/c['file']
 if not p.exists()and args.download:
  p.parent.mkdir(exist_ok=True);url='https://raw.githubusercontent.com/'+m['repository']+'/'+m['download_ref']+'/'+m['directory']+'/'+c['file'];tmp=p.with_suffix(p.suffix+'.download')
  with urllib.request.urlopen(url,timeout=120)as src,tmp.open('wb')as dst:
   while b:=src.read(1024*1024):dst.write(b)
  if tmp.stat().st_size!=c['bytes']or digest(tmp)!=c['sha256']:tmp.unlink();raise SystemExit('Downloaded part failed verification: '+c['file'])
  tmp.replace(p)
 if not p.exists():raise SystemExit('Missing '+c['file']+'; download/clone all parts, or use --download')
 if p.stat().st_size!=c['bytes']or digest(p)!=c['sha256']:raise SystemExit('Part failed verification: '+c['file'])
if not archive.exists()or archive.stat().st_size!=m['archive_bytes']or digest(archive)!=m['archive_sha256']:
 tmp=archive.with_suffix('.zip.tmp');h=hashlib.sha256()
 with tmp.open('wb')as dst:
  for c in m['chunks']:
   with(R/c['file']).open('rb')as src:
    while b:=src.read(4*1024*1024):dst.write(b);h.update(b)
 if tmp.stat().st_size!=m['archive_bytes']or h.hexdigest()!=m['archive_sha256']:tmp.unlink();raise SystemExit('Archive checksum mismatch')
 tmp.replace(archive)
with zipfile.ZipFile(archive)as z:
 if z.testzip()is not None:raise SystemExit('ZIP integrity check failed')
 if not args.no_extract:
  root=args.output.resolve();root.mkdir(parents=True,exist_ok=True)
  for name in z.namelist():
   target=(root/name).resolve()
   if not target.is_relative_to(root):raise SystemExit('Unsafe ZIP path: '+name)
   if target.exists():
    if target.is_file()and hashlib.sha256(target.read_bytes()).digest()==hashlib.sha256(z.read(name)).digest():continue
    raise SystemExit('Refusing to overwrite changed file: '+str(target))
   target.parent.mkdir(parents=True,exist_ok=True)
   with z.open(name)as src,target.open('wb')as dst:
    while b:=src.read(1024*1024):dst.write(b)
  for line in(root/'SHA256SUMS').read_text().splitlines():
   expected,name=line.split('  ',1)
   if digest(root/name)!=expected:raise SystemExit('Extracted file checksum mismatch: '+name)
print('Verified archive:',archive)
if not args.no_extract:print('Restored 200 images and 734 target/region masks:',args.output.resolve())
