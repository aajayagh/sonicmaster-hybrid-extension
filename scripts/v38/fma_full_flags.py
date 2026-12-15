"""Check metadata collisions across lengths, credits, and license fields. No media access."""
import argparse
import csv
import io
import zipfile
from . import fma_full_checksums as full, fma_joint_fields as joint
from .common import D, digest, read, save
from .fma_directory import ARCHIVE, CACHE, require
from scripts.v37.remote import check

OUT = D / 'fma_full_flags.json'


def provenance(ids, all_meta, others):
    """Count one record once per field even when several other IDs match."""
    tests = {key: 0 for key in ('other_artist_id', 'other_credit', 'other_title',
                                 'other_license_field', 'other_id_outside_scope', 'missing_metadata')}
    for k in ids:
        seen = set()
        require(k in all_meta and k not in others[k])
        for x in others[k]:
            if x not in ids:
                seen.add('other_id_outside_scope')
            if x not in all_meta:
                seen.add('missing_metadata')
                continue
            for field, a, b in zip(('other_artist_id','other_credit','other_title','other_license_field'),
                                   all_meta[k], all_meta[x], strict=True):
                if a and b and a != b:
                    seen.add(field)
                elif not a or not b:
                    seen.add('missing_metadata')
        for field in seen:
            tests[field] += 1
    return tests


def audit():
    check()
    summary = read(full.OUT)
    require(summary == full.verify())
    _, item, end = full.checksum_metadata()
    long = full.short.parse(full.short.decode((CACHE / 'full.checksums-header-data').read_bytes(), item, end))
    short, _ = full.short.load('large', 2, False)
    records, names, titles, credits, voice = joint.metadata_fields()
    keys = set(records)
    require(len(keys) == summary['summary']['license_fields']['ids'])
    whole = full.group_index(long)
    clips = full.group_index(short)
    # Join only on publisher checksums, never on file length alone.
    same_full = {i: whole[long[i]] - {i} for i in keys}
    same_short = {i: clips[short[i]] - {i} for i in keys}
    cross = {i: (clips.get(long[i], set()) | whole.get(short[i], set())) - {i} for i in keys}
    affected = {i for i in keys if same_full[i] or cross[i]}
    needed = keys | {x for i in affected for x in same_full[i] | cross[i]}
    key = joint.credits.old.base.key
    all_meta = {}
    with zipfile.ZipFile(ARCHIVE) as z, z.open('fma_metadata/raw_tracks.csv') as csvfile:
        for row in csv.DictReader(io.TextIOWrapper(csvfile, encoding='utf-8')):
            i = int(row['track_id'])
            if i not in needed:
                continue
            require(i not in all_meta)
            all_meta[i] = (row['artist_id'].strip(), key(row['artist_name']), key(row['track_title']),
                           row['license_url'].strip().replace('http://','https://'))
    old, updated = [], []
    for i in keys:
        artist, credit, title, url, fields = records[i]
        require(all_meta[i] == (str(artist), credit, title, url))
        flag = bool(credit in names or title in titles or same_short[i])
        old.append((artist,credit,url,fields,flag))
        updated.append((artist,credit,url,fields,flag or i in affected))
    baseline = joint.summarize(old)
    require(baseline == read(joint.OUT)['subsets']['large'])
    require(sum(x[-1] for x in old) == credits['subsets']['large']['any_flagged_ids'])
    require(joint.voice.describe([x[-2] for x in old]) == voice['subsets']['large'])
    field = 'both_unique_artist_key_without_text_or_flags'
    return dict(stage='catalog_cross_check', full_list=digest(full.OUT), short_list=digest(full.short.OUT),
                original_credits=digest(joint.credits.OUT), joint_fields=digest(joint.OUT),
                metadata=digest(ARCHIVE), scope_ids=len(keys),
                previous_flags=sum(x[-1] for x in old), combined_flags=sum(x[-1] for x in updated),
                full_conflicts=provenance(keys,all_meta,same_full), cross_length_conflicts=provenance(keys,all_meta,cross),
                full_flagged_ids=len({i for i in keys if same_full[i]}), cross_length_ids=len({i for i in keys if cross[i]}),
                largest_full_group_in_scope=max(len(same_full[i])+1 for i in keys),
                same_full_unique_crop=sum(bool(same_full[i]) and not same_short[i] for i in keys),
                metadata_case_before=baseline[field], metadata_case_after=joint.summarize(updated)[field],
                cohort_selected=False, media_read=False, adjudicated=False)


if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--record', action='store_true')
    args=p.parse_args()
    result=audit()
    if args.record and not OUT.exists():
        save(OUT,result)
    require(read(OUT)==result)
    print(digest(OUT))
    print({k:v for k,v in result.items() if isinstance(v, (dict,int))})
