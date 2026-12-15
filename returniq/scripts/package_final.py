"""Build a source-only distribution with a verified SHA-256 manifest."""
import hashlib, json, re, zipfile
from datetime import datetime, timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
DOCS=['README.md','ARCHITECTURE.md','DATABASE_SCHEMA.md','DEMONSTRATION_GUIDE.md','WINDOWS_SETUP.md','KNOWN_LIMITATIONS.md','VIVA_AND_INTERVIEW.md','FINAL_VALIDATION_REPORT.md','POWERBI_VALIDATION_REPORT.md','NATIVE_QUERY_FIX.md','requirements.txt','ReturnIQ-360.pbip','start.ps1','stop.ps1','setup.ps1','run_demo.ps1','DEMO_QUERIES.sql']
EXT={'.py','.sql','.md','.json','.tmdl','.dax','.pbids','.pbir','.pbism'}
def main():
    files=[ROOT/p for p in DOCS]
    for folder in ['returniq','ReturnIQ-360.Report','ReturnIQ-360.SemanticModel']:
        for p in (ROOT/folder).rglob('*'):
            rel=p.relative_to(ROOT)
            if p.is_file() and p.suffix in EXT and not any(x.startswith('.') or x=='__pycache__' for x in rel.parts):
                files.append(p)
    files=sorted(set(files))
    out=ROOT/'dist';out.mkdir(exist_ok=True)
    archive=out/'ReturnIQ-360-Final-20261212.zip'
    manifest={}
    secret=re.compile(r'(?:postgres(?:ql)?://[^:\s/]+:[^@\s]+@|password\s*=\s*[\x22\x27][^\x22\x27]+[\x22\x27])',re.I)
    for p in files:
        content=p.read_bytes()
        if p.suffix in EXT and secret.search(content.decode('utf-8-sig')):raise RuntimeError('Potential embedded credential: '+str(p))
        manifest[p.relative_to(ROOT).as_posix()]=hashlib.sha256(content).hexdigest()
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for p in files:z.write(p,p.relative_to(ROOT).as_posix())
        z.writestr('PACKAGE_MANIFEST.json',json.dumps({'created_at':datetime.now(timezone.utc).isoformat(),'sha256':manifest},indent=2))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for name,digest in manifest.items():assert hashlib.sha256(z.read(name)).hexdigest()==digest
        assert all(not n.startswith(('data/','backups/','presentation/','.venv/')) for n in z.namelist())
    digest=hashlib.sha256(archive.read_bytes()).hexdigest()
    (out/(archive.name+'.sha256')).write_text(digest+'  '+archive.name+'\n')
    print(json.dumps({'archive':str(archive),'files':len(manifest),'bytes':archive.stat().st_size,'sha256':digest},indent=2))
if __name__=='__main__':main()

