import urllib.request
import io
import pyarrow.parquet as pq

url = "https://huggingface.co/datasets/amaai-lab/SonicMasterDataset/resolve/04cc0dd51ff748b41373308d9ee152796c840233/data/00001.parquet"

class HttpFile(io.RawIOBase):
    def __init__(self, url):
        self.url = url
        req = urllib.request.Request(url, method='HEAD')
        with urllib.request.urlopen(req) as res:
            self.size = int(res.headers['Content-Length'])
        self.pos = 0

    def readable(self):
        return True

    def seekable(self):
        return True

    def seek(self, offset, whence=io.SEEK_SET):
        if whence == io.SEEK_SET:
            self.pos = offset
        elif whence == io.SEEK_CUR:
            self.pos += offset
        elif whence == io.SEEK_END:
            self.pos = self.size + offset
        return self.pos

    def tell(self):
        return self.pos

    def readinto(self, b):
        size = len(b)
        if self.pos >= self.size:
            return 0
        end = min(self.pos + size - 1, self.size - 1)
        req = urllib.request.Request(self.url, headers={"Range": f"bytes={self.pos}-{end}"})
        with urllib.request.urlopen(req) as res:
            data = res.read()
        b[:len(data)] = data
        self.pos += len(data)
        return len(data)

    def read(self, size=-1):
        if size == -1 or self.pos + size > self.size:
            size = self.size - self.pos
        if size <= 0:
            return b""
        end = self.pos + size - 1
        req = urllib.request.Request(self.url, headers={"Range": f"bytes={self.pos}-{end}"})
        with urllib.request.urlopen(req) as res:
            data = res.read()
        self.pos += len(data)
        return data

print("Opening HTTP Parquet file via Range requests...")
f = HttpFile(url)
pf = pq.ParquetFile(f)
print("=== PARQUET SCHEMA ===")
print(pf.schema)
print(f"Num rows: {pf.metadata.num_rows}")
print(f"Num columns: {pf.metadata.num_columns}")
print(f"Row groups: {pf.metadata.num_row_groups}")
for i in range(pf.metadata.num_columns):
    col = pf.schema.column(i)
    print(f"  Col {i}: {col.name} ({col.physical_type})")
