"""Audit original validation receipts only. Do not open audio, Parquet, or evaluation sets."""
import argparse
import collections
import hashlib
import csv
import re
import subprocess

from scripts.v37.remote import check
from .common import D, ROOT, R, digest, read, save

BASELINE = 'bffa58874e887d649e992192a2d9537150a7adc9'
CLEAN = R.parents[1] / 'clean_retrain'
VAL = ROOT / 'artifacts/v36/val'
DEST = D / 'reference_inventory.json'


def inventory():
    check()
    pinned = {}
    def bind(path):
        name = str(path.relative_to(ROOT))
        original = subprocess.check_output(['git','-C',str(ROOT),'show',BASELINE+':'+name])
        assert not path.is_symlink() and path.read_bytes() == original, name
        pinned[name] = digest(path)
    def load(path):
        bind(path)
        return read(path)

    split = load(CLEAN/'clean_splits.json')
    targets = load(CLEAN/'clean_targets.json')
    meta = load(CLEAN/'clean_meta.json')
    receipt = load(CLEAN/'data_readiness.json')
    ref = load(R/'reference_receipt.json')
    a1 = load(R/'protocol_A1.json')
    locations = load(VAL/'locations.json')
    manifest = VAL/'val_manifest.csv'
    bind(manifest)
    assert targets['dataset_revision'] == split['inputs']['dataset_revision'] == locations['dataset_revision']
    assert targets['split_sha256'] == meta['split_sha256'] == ref['split_sha256'] == digest(CLEAN/'clean_splits.json')
    assert meta['targets_sha256'] == digest(CLEAN/'clean_targets.json') == receipt['local_readback']['targets_sha256']
    # C2 pins the CRLF file. The older lookup table pins the LF serialization.
    assert meta['val_manifest_sha256'] == targets['val_manifest_sha256'] == digest(manifest)
    assert digest(manifest) == split['inputs']['c1_manifests_sha256'][str(manifest.relative_to(ROOT))]
    raw = manifest.read_bytes()
    lf = raw.replace(b'\r\n',b'\n')
    assert b'\r' not in lf and lf.replace(b'\n',b'\r\n') == raw
    assert hashlib.sha256(lf).hexdigest() == locations['val_manifest_sha256']
    assert a1['release']['crop_manifest_sha256'] == digest(CLEAN/'clean_meta.json') == receipt['local_readback']['manifest_sha256']
    assert targets['column'] == 'gt_flac'
    tr, va = [set(map(str,split[key+'_sources'])) for key in ('train','val')]
    assert (len(tr),len(va),len(tr & va)) == (420,80,0)
    assert set(targets['sources']) == set(meta['sources']) == tr|va
    expected = {s+'_deg'+str(i):s for s in tr | va for i in range(1,8)}
    with manifest.open(newline='') as stream:
        rows = [(row['sample_id'],row['source_id'],row['split']) for row in csv.DictReader(stream)]
    assert len(rows) == len(expected) and all(split_id=='val' for _,_,split_id in rows)
    assert {row:s for row,s,_ in rows} == expected and set(locations['rows']) == set(expected)
    slots = set()
    forms = collections.Counter()
    for sid, r in targets['sources'].items():
        assert sid.isdecimal() and r['official_sample_id'] == sid+'_deg1'
        assert all(re.fullmatch('[0-9a-f]{64}',r[k]) for k in ('sha256','pcm_i32le_sha256','sidecar_sha256'))
        location = locations['rows'][r['official_sample_id']]
        assert all(r[k] == location[k] for k in ('parquet','ordinal','sidecar_sha256'))
        slots.add((r['parquet'],r['ordinal']))
        forms[r['retrieved']['kind']] += 1
    assert len(slots) == len(tr | va)
    assert forms == receipt['raw_sources'] == targets['archive_or_publisher_counts']
    clean = {k.removesuffix('_clean.flac'):h for k,h in ref['files'].items() if k.endswith('_clean.flac')}
    assert set(clean) == va and all(targets['sources'][s]['sha256'] == h for s,h in clean.items())
    counts = {}
    for field in ('sha256','pcm_i32le_sha256'):
        train, val = [{targets['sources'][s][field] for s in split_ids} for split_ids in (tr, va)]
        counts[field] = dict(unique_train=len(train),unique_val=len(val),shared=len(train & val),
                             unique_all=len(train | val))
    assert counts['pcm_i32le_sha256']['shared'] == receipt['clean_pcm_hashes_shared_by_train_and_validation']
    assert receipt['independent_raw_pcm_comparison']['verified_clean_crops_from_raw_pcm'] == len(tr | va)
    assert meta['sample_rate'] == targets['sample_rate']
    return dict(baseline=BASELINE, manifests=pinned, revision=targets['dataset_revision'],
                lookup_lf_sha256=locations['val_manifest_sha256'], manifest_crlf_sha256=digest(manifest),
                metadata_rows=len(rows), grouped_references=len(slots), stored_val_references=len(clean),
                retrieval_methods=dict(forms), sample_rate=targets['sample_rate'], channels=targets['channels'],
                full_frames=targets['frames'], training_crop_frames=meta['crop_frames'],
                pcm_format=targets['pcm_hash_format'], fingerprints=counts,
                scope='Exact stored excerpt digests only. No raw audio access, new audio hashes, candidate selection, score, or evidence of full-track independence.')


if __name__ == '__main__':
    args = argparse.ArgumentParser()
    args.add_argument('--create', action='store_true')
    options = args.parse_args()
    obj = inventory()
    if options.create:
        save(DEST,obj)
    assert read(DEST)==obj
    print('Verified',obj['metadata_rows'],obj['grouped_references'],obj['stored_val_references'],obj['fingerprints'])
