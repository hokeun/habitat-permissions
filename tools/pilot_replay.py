"""Offline replay of illustrative requests against cabin CO2 observations. No SST timings."""
import argparse
import csv
from collections import deque
from datetime import datetime
import json
from pathlib import Path
from reference_model import decide
from plot_tradeoff import render
from prepare_traces import PILOT, ROOT, verify

def split_segments(samples, max_gap):
    segments = []
    for t,v in samples:
        if not segments or t-segments[-1][-1][0] > max_gap:
            segments.append([])
        segments[-1].append((t,v))
    return segments

def deviations(samples, window_s, min_samples):
    prior = deque()
    total = 0.0
    points = []
    for t,v in samples:
        while prior and prior[0][0] < t-window_s:
            total -= prior.popleft()[1]
        if len(prior) >= min_samples:
            points.append((t,v-total/len(prior)))
        prior.append((t,v))
        total += v
    return points

def find_episodes(samples, high, low):
    # A complete episode must open after the first observed low value in a segment.
    armed, opened = False, None
    episodes=[]
    for t,v in samples:
        if v <= low:
            armed=True
            if opened is not None:
                episodes.append((opened,t))
                opened=None
        elif v >= high and armed and opened is None:
            opened=t
    return episodes  # right-censored episodes produce no workload

def write_rows(path, fields, rows):
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def replay(mission, output, config):
    m=verify(PILOT)
    item=next(x for x in m['windows'] if x['mission']==mission)
    with (PILOT/item['file']).open() as stream:
        samples=[(int(datetime.fromisoformat(r['timestamp_utc'].replace('Z','+00:00')).timestamp()),
                  float(r['cabin_co2_ppm'])) for r in csv.DictReader(stream)]
    if (config['signal'] not in ('level','deviation') or config['history_s']<=0 or config['min_history_samples']<=0 or
        config['open_ppm']<=config['close_ppm'] or config['issue_every_s']<=0 or
        config['max_gap_s']<=0 or config['session_lifetime_s']<=0 or
        not config['queue_s'] or any(x < 0 for x in config['queue_s']) or
        not config['grant_lifetimes_s'] or any(x <= 0 for x in config['grant_lifetimes_s'])):
        raise ValueError('Invalid scenario parameters')
    epoch=samples[0][0]
    samples=[(t-epoch,v) for t,v in samples]
    requests=[]
    n_episodes=0
    dropped=0
    for si,segment in enumerate(split_segments(samples,config['max_gap_s'])):
        points = (deviations(segment,config['history_s'],config['min_history_samples'])
                  if config['signal']=='deviation' else segment)
        for ei,(start,end) in enumerate(find_episodes(points,config['open_ppm'],config['close_ppm'])):
            n_episodes+=1
            episode=f'{mission}/{si}/{ei}'
            for s in range(start,end,config['issue_every_s']):
                for delay in config['queue_s']:
                    at=s+delay
                    if at>segment[-1][0]:
                        dropped+=1  # no inference through a gap or past the last sample
                        continue
                    requests.append(dict(request_id=f'{episode}/{s}/{delay}',episode=episode,
                        grant_s=start,issue_s=s,queue_s=delay,execute_s=at,closed_s=end,
                        useful_at_execution=int(at<end)))
    output.mkdir(parents=True, exist_ok=True)
    write_rows(output/'requests.csv',['request_id','episode','grant_s','issue_s','queue_s','execute_s','closed_s','useful_at_execution'],requests)
    counts={(ttl,p):[0,0,0,0] for ttl in config['grant_lifetimes_s']
            for p in ('session_model','role_expiry','role_expiry_incident')}
    decisions=[]
    for r in requests:
        for ttl in config['grant_lifetimes_s']:
            # Local closure is delivered immediately in this pilot. Ground-only cases
            # and delayed local delivery are separate experiments in the study protocol.
            outcomes=decide(at=r['execute_s'],issued_grant=r['grant_s'],ttl=ttl,
                 session_until=r['grant_s']+config['session_lifetime_s'],
                 same_incident=r['execute_s'] < r['closed_s'])
            for pol,ok in outcomes.items():
                group=counts[(ttl,pol)]
                if r['useful_at_execution']:
                    group[0]+=1
                    group[1]+=int(ok)
                else:
                    group[2]+=1
                    group[3]+=int(ok)
                decisions.append(dict(request_id=r['request_id'],grant_ttl_s=ttl,policy=pol,fulfilled=int(ok)))
    write_rows(output/'decisions.csv',['request_id','grant_ttl_s','policy','fulfilled'],decisions)
    fractions=lambda x,n: f'{x/n:.6f}' if n else ''
    summary=[dict(grant_ttl_s=t,policy=p,useful_requests=u,useful_fulfilled=uf,
                  obsolete_requests=o,obsolete_fulfilled=of,
                  useful_completion_fraction=fractions(uf,u),obsolete_fulfillment_fraction=fractions(of,o))
             for (t,p),(u,uf,o,of) in sorted(counts.items())]
    write_rows(output/'summary.csv',list(summary[0]),summary)
    render(summary,output/'tradeoff.svg')
    meta=dict(evidence='Illustrative application-policy model, with archived ISS cabin measurements. No real SST was executed.',
              time_origin_utc=item['first_sample_utc'],trace_sha256=item['sha256'],
              mission=mission,complete_episodes=n_episodes,requests=len(requests),
              omitted_beyond_observed_segment=dropped,config=config)
    (output/'run.json').write_text(json.dumps(meta,indent=2)+'\n')
    return meta

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--mission',choices=['RR-1','RR-3'],default='RR-1')
    ap.add_argument('--config',type=Path,default=ROOT/'examples'/'pilot.json')
    ap.add_argument('--out',type=Path)
    a=ap.parse_args()
    out=a.out or ROOT/'outputs'/'pilot-model'/a.mission
    meta=replay(a.mission,out,json.loads(a.config.read_text()))
    print(f"{meta['requests']} modeled requests on {meta['mission']} -> {out}")
    print(meta['evidence'])
if __name__=='__main__':
    main()
