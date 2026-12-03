# Speed, resources and accuracy: nuc

## Best chip for each job

| job | nuc |
|---|---|
| Model only: face detect 320 | GPU 3.9 ms |
| Model only: face detect 640 | GPU 11.8 ms |
| Model only: face recognise 112 | GPU 5.9 ms |
| Model only: detect 320 + recognise | GPU + GPU 11.1 ms |
| Model only: detect 640 + recognise | GPU + GPU 20.3 ms |
| Real pictures: one picture through Reconize's engine | GPU+GPU 8.6 ms |
| Thai hearing, one clip | GPU OpenVINO beam 1 2594.0 ms |
| Answer model, whole answer | GPU 3292.3 ms |
| Cameras' share: most face steps a second | GPU+NPU 126.6 steps/s |
| At 15 steps/s, alone: delay of one step | GPU+GPU 13.7 ms |
| At 15 steps/s, while speech uses the GPU: delay of one step | GPU+GPU 16.6 ms |
| At 15 steps/s: program RAM | NPU+NPU 765.0 MB |
| At 15 steps/s: CPU use | NPU+NPU 0.1 % |

## Accuracy on the real pictures (126 people)

| PC | pair | registered photos named right | same names as the app's own way | largest score gap |
|---|---|---|---|---|
| nuc | APP+APP | 126 of 126 | 780 of 780 | 0.0 |
| nuc | APP+CPU | 126 of 126 | 780 of 780 | 0.0 |
| nuc | APP+GPU | 126 of 126 | 780 of 780 | 0.0017 |
| nuc | APP+NPU | 126 of 126 | 780 of 780 | 0.0004 |
| nuc | CPU+APP | 126 of 126 | 780 of 780 | 0.0002 |
| nuc | CPU+CPU | 126 of 126 | 780 of 780 | 0.0002 |
| nuc | CPU+GPU | 126 of 126 | 780 of 780 | 0.0015 |
| nuc | CPU+NPU | 126 of 126 | 780 of 780 | 0.0005 |
| nuc | GPU+APP | 126 of 126 | 780 of 780 | 0.0149 |
| nuc | GPU+CPU | 126 of 126 | 780 of 780 | 0.0149 |
| nuc | GPU+GPU | 126 of 126 | 780 of 780 | 0.0149 |
| nuc | GPU+NPU | 126 of 126 | 780 of 780 | 0.015 |
| nuc | NPU+APP | 126 of 126 | 780 of 780 | 0.0028 |
| nuc | NPU+CPU | 126 of 126 | 780 of 780 | 0.0028 |
| nuc | NPU+GPU | 126 of 126 | 780 of 780 | 0.0026 |
| nuc | NPU+NPU | 126 of 126 | 780 of 780 | 0.0029 |

## Model only: face detect 320 (ms, lower is better)

| PC | chip | average | lowest | highest | spread |
|---|---|---|---|---|---|
| nuc | GPU | 3.9 | 3.5 | 4.8 | 1.3 |
| nuc | CPU | 18.0 | 15.9 | 24.3 | 8.4 |
| nuc | CPU onnxruntime | 18.7 | 15.3 | 22.7 | 7.4 |
| nuc | NPU | 34.7 | 32.5 | 46.5 | 14.0 |

## Model only: face detect 640 (ms, lower is better)

| PC | chip | average | lowest | highest | spread |
|---|---|---|---|---|---|
| nuc | GPU | 11.8 | 10.6 | 14.4 | 3.9 |
| nuc | CPU onnxruntime | 50.2 | 42.1 | 134.0 | 92.0 |
| nuc | CPU | 59.9 | 49.8 | 88.8 | 39.0 |
| nuc | NPU | 135.4 | 130.2 | 163.4 | 33.2 |

## Model only: face recognise 112 (ms, lower is better)

| PC | chip | average | lowest | highest | spread |
|---|---|---|---|---|---|
| nuc | GPU | 5.9 | 5.2 | 8.3 | 3.1 |
| nuc | NPU | 6.8 | 5.9 | 10.6 | 4.7 |
| nuc | CPU | 25.1 | 23.7 | 31.1 | 7.3 |
| nuc | CPU onnxruntime | 76.8 | 68.6 | 94.3 | 25.7 |

## Model only: detect 320 + recognise (ms, lower is better)

| PC | chip | average | lowest | highest | spread |
|---|---|---|---|---|---|
| nuc | GPU + GPU | 11.1 | 8.9 | 15.0 | 6.0 |
| nuc | GPU + NPU | 13.7 | 12.3 | 19.8 | 7.5 |
| nuc | CPU + GPU | 32.1 | 27.4 | 64.0 | 36.7 |
| nuc | CPU onnxruntime + GPU | 32.1 | 27.7 | 78.2 | 50.5 |
| nuc | CPU onnxruntime + NPU | 33.0 | 29.1 | 39.2 | 10.1 |
| nuc | CPU + NPU | 35.7 | 30.5 | 41.6 | 11.2 |
| nuc | GPU + CPU | 37.6 | 31.3 | 58.6 | 27.3 |
| nuc | NPU + NPU | 40.1 | 38.5 | 57.8 | 19.2 |
| nuc | NPU + GPU | 46.1 | 43.4 | 66.7 | 23.3 |
| nuc | CPU + CPU | 53.5 | 48.3 | 114.9 | 66.6 |
| nuc | CPU onnxruntime + CPU | 67.9 | 53.6 | 88.7 | 35.1 |
| nuc | NPU + CPU | 69.0 | 61.9 | 86.9 | 25.0 |
| nuc | GPU + CPU onnxruntime | 88.5 | 79.1 | 143.6 | 64.4 |
| nuc | CPU + CPU onnxruntime | 119.2 | 109.2 | 145.6 | 36.4 |
| nuc | NPU + CPU onnxruntime | 158.3 | 149.0 | 169.5 | 20.5 |
| nuc | CPU onnxruntime + CPU onnxruntime | 391.5 | 231.1 | 583.8 | 352.8 |

## Model only: detect 640 + recognise (ms, lower is better)

| PC | chip | average | lowest | highest | spread |
|---|---|---|---|---|---|
| nuc | GPU + GPU | 20.3 | 16.8 | 26.2 | 9.5 |
| nuc | GPU + NPU | 22.7 | 19.9 | 29.9 | 10.0 |
| nuc | GPU + CPU | 45.0 | 41.5 | 69.2 | 27.7 |
| nuc | CPU + NPU | 62.8 | 53.8 | 75.0 | 21.3 |
| nuc | CPU onnxruntime + GPU | 62.9 | 57.0 | 89.0 | 32.1 |
| nuc | CPU + GPU | 71.3 | 60.7 | 168.8 | 108.2 |
| nuc | CPU onnxruntime + NPU | 72.0 | 62.1 | 117.1 | 55.0 |
| nuc | CPU + CPU | 91.2 | 83.8 | 112.2 | 28.4 |
| nuc | CPU onnxruntime + CPU | 94.9 | 78.7 | 155.7 | 77.0 |
| nuc | GPU + CPU onnxruntime | 105.0 | 88.8 | 182.2 | 93.4 |
| nuc | NPU + NPU | 141.3 | 136.4 | 173.4 | 37.1 |
| nuc | NPU + GPU | 150.9 | 141.9 | 185.1 | 43.1 |
| nuc | CPU + CPU onnxruntime | 171.1 | 150.1 | 199.9 | 49.9 |
| nuc | NPU + CPU | 174.3 | 160.5 | 225.0 | 64.5 |
| nuc | NPU + CPU onnxruntime | 348.7 | 337.8 | 366.2 | 28.4 |
| nuc | CPU onnxruntime + CPU onnxruntime | 512.2 | 408.2 | 613.4 | 205.2 |

## Real pictures: one picture through Reconize's engine (ms, lower is better)

| PC | chip | average | lowest | highest | spread |
|---|---|---|---|---|---|
| nuc | GPU+GPU | 8.6 | 5.8 | 33.4 | 27.6 |
| nuc | GPU+NPU | 10.1 | 6.0 | 33.0 | 27.0 |
| nuc | GPU+CPU | 17.4 | 6.3 | 106.8 | 100.5 |
| nuc | APP+GPU | 22.9 | 19.6 | 58.3 | 38.7 |
| nuc | APP+NPU | 23.8 | 19.3 | 63.0 | 43.7 |
| nuc | CPU+NPU | 29.2 | 23.4 | 75.8 | 52.4 |
| nuc | CPU+GPU | 29.3 | 25.5 | 79.5 | 54.0 |
| nuc | CPU+CPU | 34.1 | 24.5 | 123.6 | 99.1 |
| nuc | NPU+NPU | 39.2 | 36.8 | 61.8 | 25.1 |
| nuc | GPU+APP | 39.5 | 8.8 | 260.2 | 251.4 |
| nuc | APP+CPU | 40.5 | 19.1 | 251.2 | 232.1 |
| nuc | NPU+GPU | 41.1 | 37.4 | 72.0 | 34.5 |
| nuc | NPU+CPU | 49.1 | 37.6 | 138.5 | 100.9 |
| nuc | CPU+APP | 65.6 | 39.7 | 315.1 | 275.5 |
| nuc | NPU+APP | 86.7 | 63.0 | 351.3 | 288.4 |
| nuc | APP+APP | 147.0 | 57.3 | 794.5 | 737.3 |

## Thai hearing, one clip (ms, lower is better)

| PC | chip | average | lowest | highest | spread |
|---|---|---|---|---|---|
| nuc | GPU OpenVINO beam 1 | 2594.0 | 1562.0 | 4762.9 | 3200.9 |
| nuc | GPU OpenVINO beam 5 | 3444.2 | 2010.2 | 6549.8 | 4539.5 |
| nuc | CPU int8 (without OpenVINO) | 5971.6 | 4487.7 | 10332.9 | 5845.2 |
| nuc | CPU OpenVINO beam 1 | 6073.9 | 4834.5 | 8795.5 | 3961.0 |
| nuc | CPU OpenVINO beam 5 | 7762.3 | 5643.3 | 12379.8 | 6736.5 |

## Answer model, whole answer (ms, lower is better)

| PC | chip | average | lowest | highest | spread |
|---|---|---|---|---|---|
| nuc | GPU | 3292.3 | 1191.3 | 5519.4 | 4328.0 |
| nuc | CPU | 3410.9 | 1053.5 | 5860.2 | 4806.7 |

## Cameras' share: most face steps a second (steps/s, higher is better)

| PC | chip | average | lowest | highest | spread |
|---|---|---|---|---|---|
| nuc | GPU+NPU | 126.6 | 75.1 | 126.6 | 51.5 |
| nuc | GPU+GPU | 104.5 | 81.4 | 104.5 | 23.1 |
| nuc | CPU+GPU | 53.8 | 27.8 | 53.8 | 26.0 |
| nuc | CPU+NPU | 52.1 | 28.0 | 52.1 | 24.1 |
| nuc | GPU+CPU | 36.6 | 30.5 | 36.6 | 6.1 |
| nuc | ORT+NPU | 33.0 | 7.5 | 33.0 | 25.5 |
| nuc | ORT+GPU | 32.1 | 5.8 | 32.1 | 26.3 |
| nuc | NPU+GPU | 26.4 | 22.6 | 26.4 | 3.8 |
| nuc | CPU+CPU | 25.9 | 20.2 | 25.9 | 5.7 |
| nuc | NPU+NPU | 25.5 | 22.4 | 25.5 | 3.1 |
| nuc | NPU+CPU | 21.5 | 15.5 | 21.5 | 6.0 |
| nuc | ORT+CPU | 14.6 | 2.8 | 14.6 | 11.8 |
| nuc | GPU+ORT | 11.4 | 2.6 | 11.4 | 8.8 |
| nuc | CPU+ORT | 8.9 | 3.2 | 8.9 | 5.7 |
| nuc | NPU+ORT | 6.2 | 4.1 | 6.2 | 2.1 |
| nuc | ORT+ORT | 2.4 | 1.6 | 2.4 | 0.8 |

## At 15 steps/s, alone: delay of one step (ms, lower is better)

| PC | chip | average | lowest | highest | spread |
|---|---|---|---|---|---|
| nuc | GPU+GPU | 13.7 | 12.1 | 21.1 | 9.0 |
| nuc | GPU+NPU | 18.9 | 17.2 | 26.7 | 9.5 |
| nuc | ORT+GPU | 27.4 | 24.6 | 42.7 | 18.0 |
| nuc | ORT+NPU | 31.5 | 29.4 | 50.8 | 21.4 |
| nuc | GPU+CPU | 35.5 | 31.2 | 44.9 | 13.7 |
| nuc | NPU+NPU | 42.6 | 39.4 | 77.8 | 38.4 |
| nuc | CPU+GPU | 44.2 | 34.4 | 62.2 | 27.8 |
| nuc | CPU+NPU | 45.3 | 37.4 | 56.1 | 18.7 |
| nuc | NPU+GPU | 46.1 | 41.7 | 84.9 | 43.2 |
| nuc | CPU+CPU | 47.8 | 41.3 | 88.9 | 47.6 |
| nuc | ORT+CPU | 57.8 | 44.7 | 124.1 | 79.4 |
| nuc | NPU+CPU | 66.8 | 60.7 | 97.7 | 37.0 |
| nuc | GPU+ORT | 89.5 | 79.0 | 106.1 | 27.1 |
| nuc | CPU+ORT | 108.8 | 95.6 | 150.8 | 55.1 |
| nuc | NPU+ORT | 165.4 | 148.6 | 176.9 | 28.2 |
| nuc | ORT+ORT | 361.1 | 198.6 | 740.1 | 541.5 |

## At 15 steps/s, while speech uses the GPU: delay of one step (ms, lower is better)

| PC | chip | average | lowest | highest | spread |
|---|---|---|---|---|---|
| nuc | GPU+GPU | 16.6 | 12.1 | 48.3 | 36.2 |
| nuc | GPU+NPU | 23.0 | 19.4 | 45.1 | 25.7 |
| nuc | ORT+GPU | 33.1 | 27.4 | 70.8 | 43.5 |
| nuc | ORT+NPU | 36.0 | 32.4 | 43.8 | 11.4 |
| nuc | GPU+CPU | 41.6 | 35.2 | 69.8 | 34.6 |
| nuc | CPU+GPU | 46.8 | 35.6 | 70.4 | 34.8 |
| nuc | CPU+NPU | 50.8 | 38.0 | 65.8 | 27.7 |
| nuc | CPU+CPU | 60.6 | 48.4 | 84.7 | 36.3 |
| nuc | NPU+NPU | 64.0 | 47.9 | 103.2 | 55.3 |
| nuc | NPU+GPU | 70.4 | 51.6 | 98.8 | 47.1 |
| nuc | ORT+CPU | 79.5 | 52.9 | 134.3 | 81.4 |
| nuc | NPU+CPU | 95.4 | 76.8 | 122.7 | 45.9 |
| nuc | GPU+ORT | 100.6 | 89.4 | 125.7 | 36.3 |
| nuc | CPU+ORT | 139.2 | 122.0 | 172.8 | 50.9 |
| nuc | NPU+ORT | 177.2 | 159.1 | 210.6 | 51.5 |
| nuc | ORT+ORT | 397.3 | 276.0 | 592.4 | 316.3 |

## At 15 steps/s: program RAM (MB, lower is better)

| PC | chip | average | lowest | highest | spread |
|---|---|---|---|---|---|
| nuc | NPU+NPU | 765.0 | 765.0 | 765.0 | 0.0 |
| nuc | ORT+NPU | 818.0 | 818.0 | 818.0 | 0.0 |
| nuc | CPU+NPU | 863.0 | 863.0 | 863.0 | 0.0 |
| nuc | GPU+NPU | 941.0 | 941.0 | 941.0 | 0.0 |
| nuc | NPU+ORT | 978.0 | 978.0 | 978.0 | 0.0 |
| nuc | ORT+ORT | 983.0 | 983.0 | 983.0 | 0.0 |
| nuc | CPU+ORT | 1070.0 | 1070.0 | 1070.0 | 0.0 |
| nuc | GPU+ORT | 1157.0 | 1157.0 | 1157.0 | 0.0 |
| nuc | NPU+CPU | 1218.0 | 1218.0 | 1218.0 | 0.0 |
| nuc | ORT+CPU | 1266.0 | 1266.0 | 1266.0 | 0.0 |
| nuc | NPU+GPU | 1285.0 | 1285.0 | 1285.0 | 0.0 |
| nuc | CPU+CPU | 1305.0 | 1305.0 | 1305.0 | 0.0 |
| nuc | ORT+GPU | 1333.0 | 1333.0 | 1333.0 | 0.0 |
| nuc | GPU+GPU | 1333.0 | 1333.0 | 1333.0 | 0.0 |
| nuc | CPU+GPU | 1370.0 | 1370.0 | 1370.0 | 0.0 |
| nuc | GPU+CPU | 1392.0 | 1392.0 | 1392.0 | 0.0 |

## At 15 steps/s: CPU use (%, lower is better)

| PC | chip | average | lowest | highest | spread |
|---|---|---|---|---|---|
| nuc | NPU+NPU | 0.1 | 0.1 | 0.1 | 0.0 |
| nuc | GPU+NPU | 0.4 | 0.4 | 0.4 | 0.0 |
| nuc | NPU+GPU | 0.7 | 0.7 | 0.7 | 0.0 |
| nuc | GPU+GPU | 1.0 | 1.0 | 1.0 | 0.0 |
| nuc | CPU+NPU | 14.8 | 14.8 | 14.8 | 0.0 |
| nuc | CPU+GPU | 15.4 | 15.4 | 15.4 | 0.0 |
| nuc | NPU+CPU | 22.2 | 22.2 | 22.2 | 0.0 |
| nuc | GPU+CPU | 23.7 | 23.7 | 23.7 | 0.0 |
| nuc | CPU+CPU | 34.9 | 34.9 | 34.9 | 0.0 |
| nuc | ORT+NPU | 59.2 | 59.2 | 59.2 | 0.0 |
| nuc | ORT+GPU | 60.5 | 60.5 | 60.5 | 0.0 |
| nuc | NPU+ORT | 60.9 | 60.9 | 60.9 | 0.0 |
| nuc | GPU+ORT | 63.0 | 63.0 | 63.0 | 0.0 |
| nuc | CPU+ORT | 67.7 | 67.7 | 67.7 | 0.0 |
| nuc | ORT+CPU | 77.5 | 77.5 | 77.5 | 0.0 |
| nuc | ORT+ORT | 86.3 | 86.3 | 86.3 | 0.0 |
