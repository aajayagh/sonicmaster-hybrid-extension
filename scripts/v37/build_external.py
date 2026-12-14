from pathlib import Path
from .remote import CACHE
from .package import pack
if __name__=='__main__':
    ext={'protocol_external.json':Path('artifacts/10_extension/v5/post_c3b/r05/protocol_external.json').read_bytes()}
    pack('sc203-v37-ir-r1','scripts.v37.ir_inventory',['scripts/v37/external.py','scripts/v37/ir_inventory.py'],ext,internet=True)
    pack('sc203-v37-maestro-r1','scripts.v37.external',['scripts/v37/external.py'],dict(ext,**{'maestro.csv':(CACHE/'read/maestro.csv').read_bytes()}),internet=True)
