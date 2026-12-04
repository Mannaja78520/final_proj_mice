# Run every test on a PC (nothing else heavy while it runs)

    <MICE venv python> docs/experiments/2026-12-03_nuc/run_all.py <MICE folder> --label laptop --reconize <Face_Regonize>/backend --facetest <unpacked mice_nuc_all>/facetest

The python needs onnxruntime (-gpu on the laptop), openvino, openvino-genai, faster-whisper, psutil; matplotlib for pictures.
Face settings: Face_Regonize cca7b86, buffalo_l, det 320, threshold 0.45 (set by facetest.py and the app itself).
Output here: bench_<label>.json, res_<label>.json, face_<label>.json, report.md, report_*.png. Finished parts are skipped; --again redoes them.
Never commit the facetest folder or its results (real faces and names).
