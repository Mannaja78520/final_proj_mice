# NUC speed summary

### Face detect 320 (ms)

| chip | average | lowest | highest | spread | vs fastest |
|---|---|---|---|---|---|
| CPU onnxruntime | 18.6 | 15.8 | 33.7 | 17.9 | +368 % |
| CPU | 19.8 | 16.1 | 37.0 | 20.9 | +398 % |
| GPU | 4.0 | 3.5 | 5.9 | 2.4 | fastest |
| NPU | 33.7 | 32.5 | 42.9 | 10.5 | +750 % |

### Face detect 640 (ms)

| chip | average | lowest | highest | spread | vs fastest |
|---|---|---|---|---|---|
| CPU onnxruntime | 48.9 | 44.0 | 88.3 | 44.3 | +303 % |
| CPU | 42.2 | 40.0 | 46.5 | 6.4 | +248 % |
| GPU | 12.1 | 10.9 | 15.3 | 4.4 | fastest |
| NPU | 135.1 | 129.8 | 161.9 | 32.1 | +1014 % |

### Face recognise 112 (ms)

| chip | average | lowest | highest | spread | vs fastest |
|---|---|---|---|---|---|
| CPU onnxruntime | 76.5 | 64.1 | 159.4 | 95.3 | +1090 % |
| CPU | 25.9 | 23.9 | 31.2 | 7.4 | +303 % |
| GPU | 7.1 | 5.4 | 9.5 | 4.1 | +10 % |
| NPU | 6.4 | 5.9 | 11.5 | 5.6 | fastest |

### Face one step: detect + recognise (ms)

| chip | average | lowest | highest | spread | vs fastest |
|---|---|---|---|---|---|
| GPU + GPU | 11.6 | 9.2 | 14.8 | 5.6 | fastest |
| GPU + NPU | 13.7 | 12.2 | 21.6 | 9.3 | +18 % |
| CPU onnxruntime + GPU | 32.4 | 28.8 | 36.8 | 8.0 | +179 % |
| CPU onnxruntime + NPU | 32.5 | 29.1 | 43.9 | 14.8 | +179 % |
| CPU + GPU | 35.1 | 29.6 | 65.5 | 35.9 | +201 % |
| GPU + CPU | 38.0 | 31.4 | 60.6 | 29.2 | +226 % |
| CPU + NPU | 39.0 | 32.7 | 58.9 | 26.2 | +235 % |
| NPU + NPU | 39.6 | 38.5 | 52.1 | 13.6 | +240 % |
| NPU + GPU | 45.5 | 42.8 | 58.4 | 15.5 | +291 % |
| CPU + CPU | 53.2 | 47.6 | 107.0 | 59.4 | +357 % |
| NPU + CPU | 65.8 | 61.4 | 98.8 | 37.4 | +466 % |
| CPU onnxruntime + CPU | 71.3 | 52.4 | 96.5 | 44.0 | +512 % |
| GPU + CPU onnxruntime | 87.3 | 75.8 | 132.9 | 57.1 | +650 % |
| CPU + CPU onnxruntime | 110.0 | 101.2 | 123.9 | 22.7 | +845 % |
| NPU + CPU onnxruntime | 157.1 | 147.5 | 166.1 | 18.6 | +1250 % |
| CPU onnxruntime + CPU onnxruntime | 392.2 | 276.1 | 605.8 | 329.8 | +3269 % |

### Thai hearing, one clip (ms)

| chip | average | lowest | highest | spread | vs fastest |
|---|---|---|---|---|---|
| CPU int8 (without OpenVINO) | 6017.8 | 4433.2 | 10632.1 | 6198.9 | +115 % |
| CPU OpenVINO beam 5 | 7891.0 | 5665.6 | 12423.0 | 6757.4 | +182 % |
| GPU OpenVINO beam 5 | 3439.5 | 2063.6 | 6448.6 | 4385.0 | +23 % |
| GPU OpenVINO beam 1 | 2795.3 | 1695.7 | 5098.5 | 3402.8 | fastest |
| NPU OpenVINO beam 1 | 3080.9 | 1858.7 | 5583.5 | 3724.8 | +10 % |

### Answer model, whole answer (ms)

| chip | average | lowest | highest |
|---|---|---|---|
| iGPU | 3493.2 | 1214.7 | 6266.6 |
| CPU | 3464.9 | 1157.2 | 5934.7 |

### Answer model, reading the question (ms)

| chip | average | lowest | highest |
|---|---|---|---|
| iGPU | 309.3 | 106.6 | 354.9 |
| CPU | 286.1 | 110.3 | 411.4 |

### Answer model, writing (tokens per second, higher is better)

| chip | average | lowest | highest |
|---|---|---|---|
| iGPU | 10.6 | 10.2 | 11.1 |
| CPU | 11.3 | 10.6 | 12.3 |
