#!/usr/bin/env python3
"""Download reusable historical photos and video clips from Wikimedia Commons.
The workflow installs requests before running this downloader.
"""
import json, re, time
from pathlib import Path
from urllib.parse import quote
try:
    import requests
except ImportError:
    import subprocess, sys
    subprocess.check_call([sys.executable, "-m", "pip", "install", "requests"])
    import requests

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "inputs/world_wars_documentary.json"
OUT = ROOT / "assets/world_wars"
API = "https://commons.wikimedia.org/w/api.php"
HEADERS = {"User-Agent": "WorldWarsDocumentaryBuilder/1.0 (educational video; contact: project maintainer)"}
SESSION = requests.Session()
SESSION.headers.update(HEADERS)

def clean_name(value):
    return re.sub(r"[^a-zA-Z0-9_-]+", "_", value).strip("_")[:48] or "chapter"

def search_files(query, want_video=False, limit=15):
    params = {
        "action":"query", "format":"json", "generator":"search",
        "gsrsearch":f'filetype:{"video" if want_video else "bitmap"} {query}',
        "gsrnamespace":6, "gsrlimit":limit,
        "prop":"imageinfo", "iiprop":"url|mime|extmetadata", "iiurlwidth":1800
    }
    try:
        data = SESSION.get(API, params=params, timeout=45).json()
    except Exception as exc:
        print(f"SEARCH WARNING: {query}: {exc}")
        return []
    pages = data.get("query",{}).get("pages",{})
    items=[]
    for page in pages.values():
        info=(page.get("imageinfo") or [{}])[0]
        meta=info.get("extmetadata",{})
        license_name=meta.get("LicenseShortName",{}).get("value","")
        license_url=meta.get("LicenseUrl",{}).get("value","")
        if not any(x in license_name.lower() for x in ("public domain","cc0","cc by","cc-by","cc by-sa","cc-by-sa")):
            continue
        url=info.get("url","")
        mime=info.get("mime","")
        if not url: continue
        if want_video and not mime.startswith("video/"): continue
        if not want_video and not mime.startswith("image/"): continue
        items.append({
            "title":page.get("title",""), "url":url, "mime":mime,
            "license":license_name, "license_url":license_url,
            "description":meta.get("ImageDescription",{}).get("value","")
        })
    return items

def download(item, dest, max_bytes):
    try:
        with SESSION.get(item["url"],stream=True,timeout=(30,120)) as response:
            response.raise_for_status()
            length=int(response.headers.get("Content-Length","0") or 0)
            if length and length>max_bytes: return False
            total=0
            with dest.open("wb") as f:
                for chunk in response.iter_content(1024*1024):
                    if not chunk: continue
                    total+=len(chunk)
                    if total>max_bytes:
                        f.close(); dest.unlink(missing_ok=True); return False
                    f.write(chunk)
        return dest.exists() and dest.stat().st_size>1024
    except Exception as exc:
        print(f"DOWNLOAD WARNING: {item['title']}: {exc}")
        dest.unlink(missing_ok=True)
        return False

def main():
    cfg=json.loads(INPUT.read_text(encoding="utf-8"))
    OUT.mkdir(parents=True,exist_ok=True)
    manifest={"source":"Wikimedia Commons","chapters":[]}
    for idx, chapter in enumerate(cfg.get("chapters",[]),1):
        folder=OUT/f"chapter_{idx:02d}_{clean_name(chapter['title'])}"
        folder.mkdir(parents=True,exist_ok=True)
        query=chapter["title"]
        entry={"chapter":idx,"title":chapter["title"],"images":[],"videos":[]}
        # Three licensed historical stills and one short archival clip per chapter where available.
        for item in search_files(query,False):
            ext={"image/jpeg":".jpg","image/png":".png","image/webp":".webp"}.get(item["mime"],".img")
            dest=folder/f"image_{len(entry['images'])+1:02d}{ext}"
            if download(item,dest,18*1024*1024):
                item["local_path"]=str(dest.relative_to(ROOT))
                entry["images"].append(item)
                if len(entry["images"])>=3: break
        for item in search_files(query,True):
            ext=".webm" if "webm" in item["mime"] or item["url"].lower().endswith(".webm") else ".mp4"
            dest=folder/f"archive_clip{ext}"
            if download(item,dest,45*1024*1024):
                item["local_path"]=str(dest.relative_to(ROOT))
                entry["videos"].append(item)
                break
        manifest["chapters"].append(entry)
        print(f"CHAPTER {idx}: {len(entry['images'])} images, {len(entry['videos'])} videos")
        time.sleep(0.15)
    (OUT/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    total_images=sum(len(c["images"]) for c in manifest["chapters"])
    total_videos=sum(len(c["videos"]) for c in manifest["chapters"])
    print(f"ASSETS_READY images={total_images} videos={total_videos}")
    if total_images==0 and total_videos==0:
        raise RuntimeError("No licensed media downloaded. Check network access or Wikimedia Commons search.")

if __name__=="__main__": main()
