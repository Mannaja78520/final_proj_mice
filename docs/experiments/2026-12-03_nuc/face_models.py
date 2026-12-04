# per-model p50/p95 ms, same table as the laptop record: det_10g 320/640, w600k_r50 112
import json, os, time, numpy as np, onnxruntime as ort, openvino as ov
base = os.path.expanduser("~/.insightface/models/buffalo_l")
M = {"det320": ("det_10g.onnx", (1,3,320,320)), "det640": ("det_10g.onnx", (1,3,640,640)), "emb112": ("w600k_r50.onnx", (1,3,112,112))}
core = ov.Core(); out = {}
for name,(f,shape) in M.items():
    x = np.random.default_rng(1).standard_normal(shape).astype(np.float32)
    for dev in ("ORT_CPU","CPU","GPU","NPU"):
        try:
            t0=time.perf_counter()
            if dev=="ORT_CPU":
                s=ort.InferenceSession(os.path.join(base,f),providers=["CPUExecutionProvider"]); n=s.get_inputs()[0].name; run=lambda: s.run(None,{n:x})
            else:
                m=core.read_model(os.path.join(base,f)); m.reshape({m.inputs[0]:list(shape)}); c=core.compile_model(m,dev,{"PERFORMANCE_HINT":"LATENCY"}); r=c.create_infer_request(); run=lambda: r.infer({0:x})
            load=time.perf_counter()-t0
            for _ in range(3): run()
            ts=[]; end=time.perf_counter()+12
            while len(ts)<100 and (len(ts)<8 or time.perf_counter()<end):
                t=time.perf_counter(); run(); ts.append((time.perf_counter()-t)*1000)
            out[name+" "+dev]=[round(float(np.percentile(ts,50)),1),round(float(np.percentile(ts,95)),1),len(ts),round(load,1)]
        except Exception as e:
            out[name+" "+dev]=str(e)[:100]
        print(name,dev,out[name+" "+dev],flush=True)
json.dump(out,open(os.path.join(os.path.dirname(__file__),"face_models.json"),"w"))
