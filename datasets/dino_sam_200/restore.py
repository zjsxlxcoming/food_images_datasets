#!/usr/bin/env python3
"""Restore new DINO+SAM annotations and optionally reuse existing original images."""
from pathlib import Path
import argparse,hashlib,json,zipfile,urllib.request,shutil,concurrent.futures
ROOT=Path(__file__).resolve().parent

def digest(path):
 h=hashlib.sha256()
 with path.open('rb')as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()

def extract_safe(z,dest):
 for info in z.infolist():
  target=dest/info.filename
  if not target.resolve().is_relative_to(dest.resolve()):raise ValueError('Unsafe ZIP path')
 z.extractall(dest)

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,default=ROOT/'restored');ap.add_argument('--annotations-only',action='store_true');args=ap.parse_args();args.output.mkdir(parents=True,exist_ok=True)
 archives=json.loads((ROOT/'archives.json').read_text())
 for archive in archives:
  folder=args.output/archive['batch'];folder.mkdir(parents=True,exist_ok=True);assembled=args.output/archive['archive']
  with assembled.open('wb')as out:
   for part in archive['parts']:
    f=ROOT/'parts'/part['path']
    if f.stat().st_size!=part['size']or digest(f)!=part['sha256']:raise ValueError('Corrupt part: '+str(f))
    with f.open('rb')as inp:shutil.copyfileobj(inp,out)
  if digest(assembled)!=archive['sha256']:raise ValueError('Archive checksum mismatch')
  with zipfile.ZipFile(assembled)as z:
   bad=z.testzip()
   if bad:raise ValueError('Corrupt archive entry: '+bad)
   extract_safe(z,folder)
  print('Restored new annotations:',archive['batch'],flush=True)
 if args.annotations_only:return
 try:from PIL import Image
 except ImportError:raise SystemExit('Original-image verification needs Pillow. Install with: python -m pip install pillow')
 source=json.loads((ROOT/'original_release.json').read_text());pixels=json.loads((ROOT/'image_pixels_sha256.json').read_text());cache=args.output/'original_downloads';cache.mkdir(exist_ok=True)
 def download(asset):
  file=cache/asset['name']
  if not file.exists()or digest(file)!=asset['sha256']:
   tmp=file.with_suffix('.download')
   with urllib.request.urlopen(urllib.request.Request(asset['url'],headers={'User-Agent':'dino-sam-dataset-restorer'}),timeout=180)as response,tmp.open('wb')as out:shutil.copyfileobj(response,out)
   if tmp.stat().st_size!=asset['size']or digest(tmp)!=asset['sha256']:raise ValueError('Original asset checksum mismatch: '+asset['name'])
   tmp.replace(file)
  return asset,file
 with concurrent.futures.ThreadPoolExecutor(max_workers=3)as pool:
  for asset,file in pool.map(download,source['assets']):
   batch='central'if asset['name'].startswith('central_')else'multiple';target=args.output/batch
   with zipfile.ZipFile(file)as z:
    for entry in z.infolist():
     if not entry.filename.startswith('images/')or entry.is_dir():continue
     if '..'in Path(entry.filename).parts:raise ValueError('Unsafe image path')
     dest=target/entry.filename;dest.parent.mkdir(parents=True,exist_ok=True)
     with z.open(entry)as inp,dest.open('wb')as out:shutil.copyfileobj(inp,out)
     with Image.open(dest)as im:
      if hashlib.sha256(im.convert('RGB').tobytes()).hexdigest()!=pixels[batch+'/'+entry.filename]:raise ValueError('Original pixels differ: '+entry.filename)
   print('Restored original images:',asset['name'],flush=True)
 for archive in archives:
  folder=args.output/archive['batch'];manifest=json.loads((folder/'manifest.json').read_text())
  assert len(manifest['images'])==100
  for item in manifest['images']:
   with Image.open(folder/'images'/item['image'])as im,Image.open(folder/'masks'/(Path(item['image']).stem+'.png'))as mask:assert im.size==mask.size==(item['width'],item['height'])
 print('Verified: 200 original images and 200 new DINO+SAM mask sets. Old release masks were not extracted.',flush=True)
if __name__=='__main__':main()
