"""Verify the bundled ISS cabin CO2 excerpts or reconstruct them from pinned CSVs."""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
from statistics import median
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / 'data' / 'pilot'
REPOSITORY = 'SamhitaVasu/NASAGenelabEnvironmentalDataApp'
REVISION = 'cec613aeae217a516214a052e2fe9a11a16053d1'
PERIODS = {
    'RR-1': ('RR1_CSV.csv', '2014-10-05', '2014-10-12',
             '3b70faac737990c1cbd099f4a44e43188b7684feaa6434150a617cfdd157bf19'),
    'RR-3': ('RR3_CSV.csv', '2016-04-20', '2016-04-27',
             '2b4ab977be823c0413e42f0b77c2ab2545c5f3d8ddbc9b33d07074ecb484b1d5'),
}
def sha(data):
    return hashlib.sha256(data).hexdigest()

def utc(d):
    return d.isoformat(timespec='seconds').replace('+00:00','Z')

def project(mission, raw):
    name, start, end, wanted = PERIODS[mission]
    if sha(raw) != wanted:
        raise ValueError(f'{name}: source SHA-256 mismatch')
    begin, finish = (datetime.fromisoformat(x).replace(tzinfo=timezone.utc) for x in (start, end))
    rows, missing = [], 0
    table = csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline=''))
    for row in table:
        stamp = datetime.strptime(row['Controller_Time_GMT'].strip(), '%m/%d/%Y %H:%M').replace(tzinfo=timezone.utc)
        if begin <= stamp < finish:
            value = row['CO2_ppm_ISS'].strip()
            if not value:
                missing += 1
                continue
            if not (0 < float(value) < float('inf')):
                raise ValueError(f'{name}: unexpected CO2 value')
            rows.append((stamp, value))
    rows.sort()
    if len(rows) < 2 or len({r[0] for r in rows}) != len(rows):
        raise ValueError(f'{name}: insufficient or duplicate timestamps')
    deltas = [(b[0]-a[0]).total_seconds() for a,b in zip(rows, rows[1:])]
    out = io.StringIO(newline='')
    w = csv.writer(out,lineterminator='\n')
    w.writerow(['timestamp_utc','cabin_co2_ppm'])
    w.writerows((utc(t), v) for t,v in rows)
    result = out.getvalue().encode('utf-8')
    filename = f'{mission}_cabin_co2.csv'
    entry = dict(mission=mission,file=filename,rows=len(rows),sha256=sha(result),
                 source_url=f'https://raw.githubusercontent.com/{REPOSITORY}/{REVISION}/{name}',
                 source_sha256=wanted, source_column='CO2_ppm_ISS', source_time='Controller_Time_GMT',
                 unit='ppm',start_utc_inclusive=utc(begin),end_utc_exclusive=utc(finish),
                 first_sample_utc=utc(rows[0][0]),last_sample_utc=utc(rows[-1][0]),
                 missing_co2_rows_omitted=missing,median_interval_s=median(deltas),
                 max_interval_s=max(deltas))
    step = entry['median_interval_s']
    entry['gaps_above_median'] = sum(d > step for d in deltas)
    return entry, result

def reconstruct(source_dir=None):
    data = {}
    for mission,(name,_,_,_) in PERIODS.items():
        if source_dir is not None:
            raw = (source_dir / name).read_bytes()
        else:
            address = f'https://raw.githubusercontent.com/{REPOSITORY}/{REVISION}/{name}'
            with urlopen(address, timeout=60) as response:
                raw = response.read()
        entry, rendered = project(mission,raw)
        data[mission] = (entry,rendered)
    return data

def manifest(data):
    return dict(origin='Public 2020 GeneLab visualization prototype maintained by Samhita Vasu',
                repository='https://github.com/'+REPOSITORY,revision=REVISION,
                official_comparison='https://visualization.osdr.nasa.gov/eda/',
                extraction='Select time in UTC [start,end) and project the original ISS CO2 column. Preserve measured values. No interpolation.',
                windows=[entry for entry,_ in data.values()])

def verify(directory):
    m=json.loads((directory/'manifest.json').read_text())
    if m['revision'] != REVISION or len(m['windows']) != len(PERIODS) or {e['mission'] for e in m['windows']} != set(PERIODS):
        raise ValueError('Unknown source revision or mission list')
    for e in m['windows']:
        label=e['mission']
        if e['file'] != f'{label}_cabin_co2.csv' or e['source_sha256'] != PERIODS[label][3]:
            raise ValueError(f'{label}: source identity mismatch')
        content=(directory/e['file']).read_bytes()
        if sha(content) != e['sha256']:
            raise ValueError(f'{label}: excerpt SHA-256 mismatch')
        rows=list(csv.DictReader(io.StringIO(content.decode())))
        if not rows or list(rows[0]) != ['timestamp_utc','cabin_co2_ppm'] or len(rows)!=e['rows']:
            raise ValueError(f'{label}: column or row count mismatch')
    return m

def main():
    p=argparse.ArgumentParser(description=__doc__)
    group=p.add_mutually_exclusive_group()
    group.add_argument('--source-dir',type=Path, help='Read the pinned upstream files from this directory')
    group.add_argument('--download',action='store_true', help='Download both pinned upstream files and restore projections')
    p.add_argument('--out',type=Path,default=PILOT)
    args=p.parse_args()
    if args.download or args.source_dir is not None:
        data=reconstruct(args.source_dir)
        args.out.mkdir(parents=True,exist_ok=True)
        for entry,content in data.values():
            (args.out/entry['file']).write_bytes(content)
        (args.out/'manifest.json').write_text(json.dumps(manifest(data),indent=2)+'\n')
    for e in verify(args.out)['windows']:
        print(f"{e['mission']}: {e['rows']} verified cabin CO2 records ({e['unit']})")
if __name__=='__main__':
    main()
