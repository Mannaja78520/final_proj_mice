import sys,json,collections,time
from playwright.sync_api import sync_playwright
def look(b,url,font=None,css=None):
    E=b.new_browser_cdp_session(); ev=[]; fin=[0]
    E.on('Tracing.dataCollected',lambda m:ev.extend(m['value'])); E.on('Tracing.tracingComplete',lambda m:fin.__setitem__(0,1))
    E.send('Tracing.start',{'traceConfig':{'includedCategories':['devtools.timeline','toplevel','blink','fonts','ui']}})
    g=b.new_context().new_page()
    if font:
        g.route('**/emoji.woff2*',lambda r: r.fulfill(body=open(font,'rb').read(),content_type='font/woff2'))
        def m(r):
            x=r.fetch(); r.fulfill(response=x,body=css+x.text().replace('--sans:','--sans:"MICE Emoji",'))
        g.route('**/mice.css',m)
    t=time.time(); g.goto(url); g.wait_for_timeout(2000); E.send('Tracing.end')
    while not fin[0]: g.wait_for_timeout(50)
    C=collections.Counter(); D=collections.Counter()
    for e in ev:
        if e.get('name')=='FontDataManager::onMatchFamilyStyle': f=e['args'].get('family_name'); C[f]+=1; D[f]+=e.get('dur',0)/1000
    g.context.close(); return {k:(C[k],round(D[k],1)) for k in C}
if __name__=='__main__':
    with sync_playwright() as p:
        b=p.chromium.launch(channel='msedge',headless=True)
        for u in ('/','/guest/','/studio/','/app/voice/','/help'): print(u,look(b,'http://127.0.0.1:8642'+u))
