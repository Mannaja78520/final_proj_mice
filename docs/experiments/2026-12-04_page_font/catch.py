import time,json,sys
from playwright.sync_api import sync_playwright
end=time.time()+float(sys.argv[1]); n=0; hits=0; T=[]
with sync_playwright() as p:
  while time.time()<end and hits<3:
    n+=1; b=p.chromium.launch(channel='msedge',headless=True); E=b.new_browser_cdp_session(); ev=[]; fin=[0]
    E.on('Tracing.dataCollected',lambda m:ev.extend(m['value'])); E.on('Tracing.tracingComplete',lambda m:fin.__setitem__(0,1))
    E.send('Tracing.start',{'traceConfig':{'includedCategories':['toplevel','blink','fonts','ui','devtools.timeline','browser','mojom','base','loading']}})
    g=b.new_page(); t=time.time(); g.goto('http://127.0.0.1:8742/',wait_until='commit')
    try: g.locator('#homeTools a').first.wait_for(timeout=20000)
    except Exception: pass
    d=time.time()-t; T.append(round(d,2))
    if d>3:
        hits+=1; E.send('Tracing.end')
        while not fin[0]: g.wait_for_timeout(50)
        pr={e['pid']:e['args'].get('name') for e in ev if e.get('name')=='process_name'}; th={(e['pid'],e['tid']):e['args'].get('name') for e in ev if e.get('name')=='thread_name'}
        print('STALL',n,round(d,2)); 
        for x in sorted((e for e in ev if e.get('dur',0)>2e6),key=lambda e:-e['dur'])[:60]:
            a=json.dumps(x.get('args',{})); 
            if x['name'] not in('Edge_RunTask',): print('  ',round(x['dur']/1e6,2),x['name'],'|',pr.get(x['pid']),th.get((x['pid'],x['tid'])),a[:150])
        sys.stdout.flush()
    b.close()
print(n,'starts',hits,'stalls',sorted(T)[-5:])
