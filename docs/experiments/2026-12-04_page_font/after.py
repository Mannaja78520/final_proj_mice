import sys,collections; sys.path.insert(0,sys.argv[1])
from playwright.sync_api import sync_playwright
S=sys.argv[1]; U=['/','/guest/','/studio/','/app/voice/','/app/gacha/','/app/tv/','/app/camera/','/app/faces/','/app/all-jao/','/app/photobooth/','/app/apoe/','/app/lab-test/','/app/ai-status/','/help']
def look(b,base,u,lang='th'):
    E=b.new_browser_cdp_session(); ev=[]; fin=[0]; E.on('Tracing.dataCollected',lambda m:ev.extend(m['value'])); E.on('Tracing.tracingComplete',lambda m:fin.__setitem__(0,1))
    c=b.new_context(viewport={'width':1280,'height':1400}); c.add_init_script("localStorage.setItem('mice.lang','%s')"%lang); g=c.new_page(); err=[]; g.on('pageerror',lambda e:err.append(str(e)[:80]))
    E.send('Tracing.start',{'traceConfig':{'includedCategories':['blink','fonts','ui','toplevel']}}); g.goto(base+u); g.wait_for_timeout(1500); E.send('Tracing.end')
    while not fin[0]: g.wait_for_timeout(50)
    C=collections.Counter(e['args'].get('family_name') for e in ev if e.get('name')=='FontDataManager::onMatchFamilyStyle'); g.screenshot(path=S+'/shots/af%s_%s_%s.png'%(base[-4:],u.strip('/').replace('/','_') or 'hub',lang)); c.close()
    return dict(C),err
with sync_playwright() as p:
    b=p.chromium.launch(channel='msedge',headless=True)
    for base in('http://127.0.0.1:8642','http://127.0.0.1:8742'):
        print(base)
        for u in U: print('  ',u,*look(b,base,u))
