"""Summarize exported listening annotations against their exact review deck."""
import argparse
import json
from collections import Counter
from pathlib import Path

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('review_data', type=Path)
    parser.add_argument('annotations', type=Path)
    args = parser.parse_args()
    review = json.loads(args.review_data.read_text(encoding='utf-8'))
    exported = json.loads(args.annotations.read_text(encoding='utf-8'))
    if exported['scanned'] != review['selection']['scanned']:
        raise ValueError('Annotations came from a different review deck')
    counts = {}
    for cohort in ('priority', 'random_unflagged', 'calibration_known'):
        rows = [c for c in review['cards'] if c['cohort'] == cohort]
        verdicts = Counter()
        seconds = 0.0
        for card in rows:
            note = exported['annotations'].get(card['sample_id'], {})
            verdict = note.get('verdict')
            if verdict and (note['start'], note['end']) != (card['start'], card['end']):
                raise ValueError(f"Timestamp mismatch for {card['sample_id']}")
            verdicts[verdict or 'unreviewed'] += 1
            seconds += note.get('listen_seconds', 0)
            if verdict == 'yes' and note.get('attribution') == 'new_or_worse':
                verdicts['new_or_worse'] += 1
        confirmed = verdicts['yes']
        counts[cohort] = {'cards':len(rows), 'verdicts':dict(verdicts),
                          'minutes_played':round(seconds/60,3),
                          'confirmed_per_minute_played':round(60*confirmed/seconds,3) if seconds else None}
    print(json.dumps(counts, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
