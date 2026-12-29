from verify import check,root,a
from html import escape
ladder,runs,times,sums=check()
def chart(name,title,labels,values,unit,note,maximum=None,fmt=',.2f'):
 cap=maximum or max(values)
 h=129+len(labels)*42
 items=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 {h}" role="img"><title>{escape(title)}</title><rect width="800" height="{h}" rx="16" fill="#f5f8fc"/><g font-family="Arial,sans-serif" fill="#142c43">']
 def label(x,y,t,size=16,weight=400,color='#142c43'):
  items.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}">{escape(str(t))}</text>')
 label(26,36,title,22,700)
 label(26,61,unit+'   /   zero baseline',14,400,'#44637e')
 for i,(k,v) in enumerate(zip(labels,values)):
  y=82+i*42;w=452*v/cap
  label(26,y+17,k)
  items.append(f'<rect x="192" y="{y}" width="{w:.2f}" height="22" rx="4" fill="{("#00776c" if i==len(labels)-1 else "#3168a1")}"/>')
  label(202+w,y+17,format(v,fmt),16,700)
 label(26,h-19,note,15,400,'#864418')
 (root/'assets'/(name+'.svg')).write_text('\n'.join(items+['</g></svg>\n']))
for k,title,unit in [('tps','Decode across populated prompts','Generated tokens/s'),('ttft','Time until the first token','Seconds')]:
 chart(k,title,[format(r['usage']['prompt_tokens'],',')+' tokens' for r in ladder],[r[k] for r in ladder],unit,'64K · both attempts stopped at pressure level 2. No qualified value.')
chart('transfer','Matched Metal transfer batches',['Generic','Reusable','Batches of 16','Direct shared'],times,'Median ms per 512 pieces','Four rotating trials per mode · real bytes, synthetic routing · excludes model compute.')
threads=[next(r['tps'] for r in runs if r['id'].startswith('speed-0-'+str(t)+'-512-4-'+('warm' if t==4 else 'a'))) for t in [4,6,8,10]]
chart('threads','CPU thread sweep',['4 threads','6 threads','8 threads','10 threads'],threads,'Generated tokens/s','183 input tokens · 512 MiB cache · batch threads fixed at four · single runs.')
chart('cache','Expert lookups at 32K',['Hits','Misses'],sums[9:11],'Lookups during 256 intervals',f'{100*sums[9]/sum(sums[9:11]):.1f}% hit rate · measured lookups, distinct from simulated replacement policies.',sum(sums[9:11]),',d')
mem=[l.split('|') for l in (a/'05-MEMORY-BUDGET.md').read_text().splitlines() if l.startswith(('|16K','|32K','|64K'))]
chart('memory','Partial memory budget by slot capacity',[r[1]+' capacity' for r in mem],[float(r[-2]) for r in mem],'MiB, allocation model','Excludes OS, mappings, draft, driver and transients. 64K is an estimate only.')
