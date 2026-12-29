from pathlib import Path
root=Path(__file__).resolve().parents[1]
(root/'firmware/webpage.py').write_bytes(('CONTENT='+repr((root.parent/'web/index.html').read_bytes())+'\n').encode())
