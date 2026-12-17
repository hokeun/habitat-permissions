"""Create a standalone SVG for the starter's modeled-policy comparison."""
from html import escape

def render(rows, target):
    colors={'session_model':'#007f78','role_expiry':'#4266a1','role_expiry_incident':'#b24b18'}
    titles={'session_model':'Session model','role_expiry':'Role and expiration',
            'role_expiry_incident':'Role, expiration, and incident'}
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="760" height="455" viewBox="0 0 760 455">',
         '<title>Illustrative tradeoff across grant lifetimes</title>',
         '<desc>Horizontal axis is the percent of obsolete requests fulfilled. Vertical axis is the percent of useful requests completed. Each point describes a simulated policy and fixed grant lifetime.</desc>',
         '<rect width="760" height="455" fill="#fff"/>','<g font-family="Arial, sans-serif" fill="#172d40">']
    def text(x,y,txt,extra=''):
        svg.append(f'<text x="{x}" y="{y}" {extra}>{escape(txt)}</text>')
    text(22,26,'Can a fixed grant lifetime serve both kinds of request?', 'font-size="21" font-weight="bold"')
    text(22,48,'Illustrative replay only. Queue delays and requests are simulated. SST was not run.', 'font-size="13"')
    left,right,top,bottom=92,511,82,370
    for k in range(0,101,25):
        x=left+(right-left)*k/100
        y=bottom-(bottom-top)*k/100
        svg.extend([f'<path d="M {x} {top} V {bottom} M {left} {y} H {right}" fill="none" stroke="#dbe2e5"/>'])
        text(x,bottom+20,str(k),'text-anchor="middle" font-size="12"')
        text(left-11,y+4,str(k),'text-anchor="end" font-size="12"')
    text((left+right)/2,bottom+48,'Obsolete requests fulfilled (%)','text-anchor="middle" font-size="14"')
    text(0,0,'Useful requests completed (%)',f'transform="translate(23,{(top+bottom)/2}) rotate(-90)" text-anchor="middle" font-size="14"')
    count=0
    for j,(p,color) in enumerate(colors.items()):
        yy=top+18+35*j
        svg.append(f'<circle cx="539" cy="{yy-4}" r="5" fill="{color}"/>')
        text(551,yy,titles[p],'font-size="13"')
        coords=[]
        for row in sorted((r for r in rows if r['policy']==p),key=lambda r:int(r['grant_ttl_s'])):
            if row['useful_completion_fraction']=='' or row['obsolete_fulfillment_fraction']=='':
                continue
            x=left+(right-left)*float(row['obsolete_fulfillment_fraction'])
            y=bottom-(bottom-top)*float(row['useful_completion_fraction'])
            desc=f"{titles[p]}, grant lifetime {row['grant_ttl_s']} s"
            coords.append((x,y,desc))
            count+=1
        if coords:
            path=' '.join(f'{x:.2f},{y:.2f}' for x,y,_ in coords)
            svg.append(f'<polyline points="{path}" fill="none" stroke="{color}" stroke-width="2"/>')
            for x,y,t in coords:
                svg.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="4" fill="white" stroke="{color}" stroke-width="2"><title>{escape(t)}</title></circle>')
    if not count:
        text(132,223,'No rate pair with two nonempty cohorts','font-size="15"')
    text(22,443,'Each point uses the same workload. Hover over a point for its grant lifetime.', 'font-size="12"')
    svg.append('</g></svg>')
    target.write_text('\n'.join(svg)+'\n',encoding='utf-8')
