
from __future__ import annotations
import ast
import base64
import json
import zlib
from scripts.extension.v5_c3d_collect_kaggle import RUN, RECOVERY, client, read, write

def main():
    api=client()
    RECOVERY.mkdir(exist_ok=True)
    template=RECOVERY/"template"
    if not (template/"kernel-metadata.json").is_file():
        api.kernels_pull("maitvng/sc203-v5-c3d-r04-local100-v1/1",str(template),metadata=True)
    meta=read(template/"kernel-metadata.json")
    source=(template/meta["code_file"]).read_text(encoding="utf-8-sig")
    tree=ast.parse(source)
    encoded,=[node.args[0].value for node in ast.walk(tree)
                  if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute)
                  and node.func.attr=="b64decode" and isinstance(node.args[0],ast.Constant)]
    files=json.loads(zlib.decompress(base64.b64decode(encoded)))
    existing={p.stem for p in (RUN/"c3d/clips").glob("*.json")}
    all_ids=read(RUN/"c3d/protocol.json")["ids"]
    ids=[sid for sid in all_ids[:180] if sid not in existing]
    if not ids:
        print("The first 180 clips are already complete.",flush=True)
        return
    registry=read(RUN/"c3c/registry.json")
    expected=set(ids)
    for key in ("val_manifest.csv","gt_a0_manifest.csv"):
        registry[key]["rows"]=[r for r in registry[key]["rows"] if r["sample_id"] in expected]
    files["c3d_registry.json"]=base64.b64encode(json.dumps(registry).encode()).decode()
    packed=base64.b64encode(zlib.compress(json.dumps(files).encode(),9)).decode()
    candidate=source.replace(encoded,packed,1)
    compile(candidate,"kernel.py","exec")
    slug="sc203-v5-c3d-r04-recover-local-v1"
    dest=RECOVERY/slug
    dest.mkdir(exist_ok=True)
    (dest/"kernel.py").write_text(candidate,encoding="utf8")
    # Reuse the exact existing mount contract on the same owner.
    new={key:meta[key] for key in ("dataset_sources","kernel_sources","competition_sources")}
    new.update(id=f"maitvng/{slug}",title=slug,code_file="kernel.py",language="python",kernel_type="script",
               is_private=True,enable_gpu=True,enable_tpu=False,enable_internet=False)
    assert all(ref.startswith("maitvng/") for ref in new["dataset_sources"]+new["kernel_sources"])
    write(dest/"kernel-metadata.json",new)
    ack=api.kernels_push(str(dest),acc="NvidiaTeslaT4",timeout=43200)
    if ack.error or ack.invalid_kernel_sources or ack.invalid_dataset_sources:
        raise RuntimeError(f"Kaggle rejected the recovery notebook: {ack.error}")
    write(RECOVERY/"remaining_contract.json",dict(slug=slug,ids=ids,version=ack.version_number))
    print(f"Submitted maitvng/{slug} v{ack.version_number} for {len(ids)} missing clips",flush=True)

if __name__=="__main__":
    main()
