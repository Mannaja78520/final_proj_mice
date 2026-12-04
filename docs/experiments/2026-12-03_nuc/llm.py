import json,urllib.request,time
sysp="You are a short, polite museum robot. "+"ข้อมูลพิพิธภัณฑ์: ห้องน้ำอยู่ทางซ้าย ที่จอดรถอยู่ด้านหลัง เปิดจันทร์ถึงศุกร์ 8 ถึง 17 นาฬิกา. "*8
def run(label,gpu):
    o={"num_predict":60,"num_ctx":2048}
    if not gpu: o["num_gpu"]=0
    for q in ["ห้องน้ำอยู่ที่ไหน","ที่จอดรถอยู่ไหน","เปิดกี่โมง"]:
        body={"model":"typhoon25-4b","system":sysp,"prompt":q,"stream":False,"options":o}
        t=time.perf_counter()
        d=json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:11435/api/generate",json.dumps(body).encode()),timeout=300))
        print(label,"total %.2f load %.2f prompt %d tok %.2fs write %d tok %.1f tok/s"%(time.perf_counter()-t,d.get("load_duration",0)/1e9,d.get("prompt_eval_count",0),d.get("prompt_eval_duration",0)/1e9,d["eval_count"],d["eval_count"]/d["eval_duration"]*1e9),flush=True)
run("iGPU",True); run("CPU ",False); run("iGPU-again",True)
