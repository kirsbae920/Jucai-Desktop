from pathlib import Path
from hashlib import sha256
import sys

root = Path(__file__).resolve().parents[1]
logo = root / 'assets/branding/聚财_logo.png'
seal = root / 'config/brand.sha256'

def verify(path=logo, record=seal):
    data = path.read_bytes()
    if not data.startswith(bytes.fromhex('89504e470d0a1a0a')) or sha256(data).hexdigest()!=record.read_text().strip():
        raise ValueError("聚财Bot 品牌校验失败")
    return path.as_uri()

if __name__ == '__main__':
    if len(sys.argv)==2:
        original=Path(sys.argv[1]).read_bytes()
        if original != logo.read_bytes() or not original.startswith(bytes.fromhex('89504e470d0a1a0a')):
            sys.exit('原始文件不一致')
        with seal.open('x') as f:
            f.write(sha256(original).hexdigest())
    print(verify())
