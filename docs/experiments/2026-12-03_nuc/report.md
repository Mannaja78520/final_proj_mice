# Speed, resources and accuracy: laptop, nuc

## Best chip for each job

| job | laptop | nuc |
|---|---|---|
| Model only: face detect 320 | GPU.0 4.8 ms | GPU 3.9 ms |
| Model only: face detect 640 | CUDA onnxruntime 9.2 ms | GPU 11.8 ms |
| Model only: face recognise 112 | NPU 5.2 ms | GPU 5.9 ms |
| Model only: detect 320 + recognise | GPU.0 + NPU 10.7 ms | GPU + GPU 11.1 ms |
| Model only: detect 640 + recognise | CUDA onnxruntime + CUDA onnxruntime 14.3 ms | GPU + GPU 20.3 ms |
| Real pictures: one picture through Reconize's engine | GPU+GPU 10.8 ms | GPU+GPU 8.6 ms |
| Thai hearing, one clip | CUDA float16 853.9 ms | GPU OpenVINO beam 1 2594.0 ms |
| Answer model, whole answer | GPU 287.1 ms | GPU 3292.3 ms |
| Cameras' share: most face steps a second | GPU+NPU 224.5 steps/s | GPU+NPU 126.6 steps/s |
| At 15 steps/s, alone: delay of one step | GPU+GPU 16.5 ms | GPU+GPU 13.7 ms |
| At 15 steps/s, while speech uses the GPU: delay of one step | GPU+NPU 17.3 ms | GPU+GPU 16.6 ms |
| At 15 steps/s: program RAM | NPU+NPU 835.0 MB | NPU+NPU 765.0 MB |
| At 15 steps/s: CPU use | NPU+NPU 0.1 % | NPU+NPU 0.1 % |

## Accuracy on the real pictures (126 people)

| PC | pair | registered photos named right | same names as the app's own way | largest score gap |
|---|---|---|---|---|
| laptop | APP+APP | 126 of 126 | 780 of 780 | 0.0 |
| laptop | APP+CPU | 126 of 126 | 780 of 780 | 0.0004 |
| laptop | APP+GPU | 126 of 126 | 780 of 780 | 0.0018 |
| laptop | APP+NPU | 126 of 126 | 780 of 780 | 0.0004 |
| laptop | CPU+APP | 126 of 126 | 780 of 780 | 0.0014 |
| laptop | CPU+CPU | 126 of 126 | 780 of 780 | 0.0014 |
| laptop | CPU+GPU | 126 of 126 | 780 of 780 | 0.0031 |
| laptop | CPU+NPU | 126 of 126 | 780 of 780 | 0.0014 |
| laptop | GPU+APP | 126 of 126 | 779 of 780 | 0.0118 |
| laptop | GPU+CPU | 126 of 126 | 779 of 780 | 0.0118 |
| laptop | GPU+GPU | 126 of 126 | 779 of 780 | 0.0118 |
| laptop | GPU+NPU | 126 of 126 | 779 of 780 | 0.0118 |
| laptop | NPU+APP | 126 of 126 | 780 of 780 | 0.0028 |
| laptop | NPU+CPU | 126 of 126 | 780 of 780 | 0.0028 |
| laptop | NPU+GPU | 126 of 126 | 780 of 780 | 0.0029 |
| laptop | NPU+NPU | 126 of 126 | 780 of 780 | 0.0029 |
| laptop | APP on CPU+APP on CPU | 126 of 126 | 780 of 780 | 0.0015 |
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
| laptop | GPU.0 | 4.8 | 4.4 | 6.3 | 2.0 |
| laptop | GPU.1 | 7.8 | 7.6 | 8.9 | 1.3 |
| laptop | CUDA onnxruntime | 13.4 | 11.0 | 25.9 | 14.9 |
| laptop | CPU | 20.1 | 15.5 | 23.5 | 7.9 |
| laptop | NPU | 29.2 | 28.6 | 31.8 | 3.2 |
| laptop | CPU onnxruntime | 33.0 | 25.1 | 54.1 | 29.0 |
| nuc | GPU | 3.9 | 3.5 | 4.8 | 1.3 |
| nuc | CPU | 18.0 | 15.9 | 24.3 | 8.4 |
| nuc | CPU onnxruntime | 18.7 | 15.3 | 22.7 | 7.4 |
| nuc | NPU | 34.7 | 32.5 | 46.5 | 14.0 |

## Model only: face detect 640 (ms, lower is better)

| PC | chip | average | lowest | highest | spread |
|---|---|---|---|---|---|
| laptop | CUDA onnxruntime | 9.2 | 5.8 | 37.3 | 31.5 |
| laptop | GPU.0 | 13.3 | 12.7 | 15.5 | 2.7 |
| laptop | GPU.1 | 24.2 | 23.1 | 36.9 | 13.8 |
| laptop | CPU onnxruntime | 58.9 | 48.0 | 98.4 | 50.4 |
| laptop | CPU | 65.0 | 55.5 | 77.3 | 21.9 |
| laptop | NPU | 115.9 | 115.0 | 116.7 | 1.8 |
| nuc | GPU | 11.8 | 10.6 | 14.4 | 3.9 |
| nuc | CPU onnxruntime | 50.2 | 42.1 | 134.0 | 92.0 |
| nuc | CPU | 59.9 | 49.8 | 88.8 | 39.0 |
| nuc | NPU | 135.4 | 130.2 | 163.4 | 33.2 |

## Model only: face recognise 112 (ms, lower is better)

| PC | chip | average | lowest | highest | spread |
|---|---|---|---|---|---|
| laptop | NPU | 5.2 | 4.7 | 10.0 | 5.3 |
| laptop | GPU.0 | 6.5 | 6.1 | 9.1 | 3.0 |
| laptop | CUDA onnxruntime | 6.7 | 4.7 | 16.7 | 12.0 |
| laptop | GPU.1 | 26.7 | 26.3 | 27.2 | 0.9 |
| laptop | CPU | 35.6 | 30.7 | 41.2 | 10.5 |
| laptop | CPU onnxruntime | 55.8 | 44.8 | 96.0 | 51.3 |
| nuc | GPU | 5.9 | 5.2 | 8.3 | 3.1 |
| nuc | NPU | 6.8 | 5.9 | 10.6 | 4.7 |
| nuc | CPU | 25.1 | 23.7 | 31.1 | 7.3 |
| nuc | CPU onnxruntime | 76.8 | 68.6 | 94.3 | 25.7 |

## Model only: detect 320 + recognise (ms, lower is better)

| PC | chip | average | lowest | highest | spread |
|---|---|---|---|---|---|
| laptop | GPU.0 + NPU | 10.7 | 9.7 | 15.7 | 6.0 |
| laptop | GPU.0 + GPU.0 | 11.7 | 10.7 | 14.7 | 4.0 |
| laptop | GPU.0 + CUDA onnxruntime | 13.8 | 10.2 | 35.7 | 25.5 |
| laptop | GPU.1 + CUDA onnxruntime | 15.7 | 12.6 | 38.9 | 26.3 |
| laptop | GPU.1 + NPU | 15.8 | 13.9 | 20.3 | 6.3 |
| laptop | GPU.1 + GPU.0 | 16.2 | 14.4 | 33.2 | 18.9 |
| laptop | CUDA onnxruntime + CUDA onnxruntime | 21.6 | 15.7 | 44.4 | 28.7 |
| laptop | CUDA onnxruntime + GPU.0 | 22.9 | 18.8 | 33.6 | 14.8 |
| laptop | CUDA onnxruntime + NPU | 24.9 | 20.6 | 36.8 | 16.2 |
| laptop | CPU + GPU.0 | 27.9 | 22.8 | 34.0 | 11.3 |
| laptop | CPU + CUDA onnxruntime | 31.8 | 24.9 | 107.7 | 82.8 |
| laptop | GPU.0 + GPU.1 | 32.7 | 31.5 | 34.0 | 2.5 |
| laptop | CPU + NPU | 33.7 | 27.4 | 41.4 | 13.9 |
| laptop | NPU + NPU | 34.7 | 33.6 | 36.1 | 2.5 |
| laptop | GPU.1 + GPU.1 | 34.9 | 34.4 | 36.2 | 1.9 |
| laptop | NPU + GPU.0 | 39.3 | 37.4 | 41.6 | 4.2 |
| laptop | CUDA onnxruntime + GPU.1 | 41.5 | 38.7 | 53.4 | 14.7 |
| laptop | GPU.0 + CPU | 42.0 | 38.2 | 47.9 | 9.7 |
| laptop | NPU + CUDA onnxruntime | 48.1 | 41.9 | 64.7 | 22.8 |
| laptop | CPU onnxruntime + NPU | 48.9 | 39.8 | 68.3 | 28.5 |
| laptop | CPU onnxruntime + GPU.0 | 49.0 | 37.6 | 102.1 | 64.5 |
| laptop | GPU.1 + CPU | 51.7 | 40.5 | 99.3 | 58.8 |
| laptop | CPU + CPU | 53.9 | 48.9 | 64.4 | 15.5 |
| laptop | CPU + GPU.1 | 58.1 | 51.4 | 64.8 | 13.4 |
| laptop | NPU + GPU.1 | 58.3 | 57.0 | 63.1 | 6.2 |
| laptop | CPU onnxruntime + CUDA onnxruntime | 61.6 | 43.8 | 172.4 | 128.6 |
| laptop | CPU onnxruntime + GPU.1 | 62.8 | 55.5 | 89.5 | 34.1 |
| laptop | GPU.0 + CPU onnxruntime | 62.9 | 50.3 | 90.3 | 40.0 |
| laptop | CUDA onnxruntime + CPU | 64.5 | 57.4 | 77.6 | 20.2 |
| laptop | GPU.1 + CPU onnxruntime | 84.5 | 56.2 | 125.7 | 69.5 |
| laptop | CUDA onnxruntime + CPU onnxruntime | 89.7 | 74.1 | 207.8 | 133.7 |
| laptop | NPU + CPU | 118.8 | 89.7 | 129.6 | 39.9 |
| laptop | NPU + CPU onnxruntime | 123.7 | 88.8 | 151.9 | 63.0 |
| laptop | CPU + CPU onnxruntime | 145.9 | 124.5 | 182.3 | 57.8 |
| laptop | CPU onnxruntime + CPU | 163.2 | 141.9 | 182.9 | 41.0 |
| laptop | CPU onnxruntime + CPU onnxruntime | 408.9 | 352.6 | 456.0 | 103.4 |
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
| laptop | CUDA onnxruntime + CUDA onnxruntime | 14.3 | 9.7 | 55.7 | 46.0 |
| laptop | CUDA onnxruntime + NPU | 14.3 | 11.7 | 20.0 | 8.3 |
| laptop | CUDA onnxruntime + GPU.0 | 15.6 | 13.4 | 23.8 | 10.4 |
| laptop | GPU.0 + GPU.0 | 20.4 | 19.2 | 23.5 | 4.3 |
| laptop | GPU.0 + CUDA onnxruntime | 23.3 | 19.3 | 43.9 | 24.6 |
| laptop | GPU.0 + NPU | 23.4 | 21.6 | 25.4 | 3.8 |
| laptop | GPU.1 + CUDA onnxruntime | 31.3 | 28.8 | 56.0 | 27.2 |
| laptop | GPU.1 + GPU.0 | 34.0 | 30.4 | 38.5 | 8.1 |
| laptop | CUDA onnxruntime + GPU.1 | 35.5 | 33.2 | 43.1 | 10.0 |
| laptop | GPU.1 + NPU | 37.4 | 35.4 | 44.1 | 8.7 |
| laptop | GPU.0 + GPU.1 | 42.0 | 40.7 | 44.4 | 3.7 |
| laptop | CUDA onnxruntime + CPU | 46.5 | 42.0 | 52.7 | 10.7 |
| laptop | GPU.1 + GPU.1 | 50.6 | 49.5 | 52.8 | 3.3 |
| laptop | GPU.0 + CPU | 51.2 | 46.6 | 61.2 | 14.6 |
| laptop | CPU + GPU.0 | 71.0 | 62.6 | 82.3 | 19.6 |
| laptop | GPU.1 + CPU | 71.4 | 58.5 | 111.6 | 53.1 |
| laptop | CPU + NPU | 73.4 | 63.1 | 84.6 | 21.5 |
| laptop | CPU onnxruntime + GPU.0 | 76.2 | 62.6 | 114.4 | 51.9 |
| laptop | GPU.0 + CPU onnxruntime | 77.1 | 57.3 | 114.4 | 57.2 |
| laptop | CPU onnxruntime + NPU | 83.7 | 67.8 | 117.8 | 50.0 |
| laptop | CPU + CUDA onnxruntime | 89.0 | 76.5 | 112.0 | 35.5 |
| laptop | CPU onnxruntime + CUDA onnxruntime | 91.1 | 75.0 | 230.4 | 155.4 |
| laptop | GPU.1 + CPU onnxruntime | 91.6 | 69.6 | 136.0 | 66.5 |
| laptop | CUDA onnxruntime + CPU onnxruntime | 94.9 | 73.1 | 259.6 | 186.5 |
| laptop | CPU + CPU | 97.3 | 84.8 | 110.7 | 25.9 |
| laptop | CPU onnxruntime + GPU.1 | 110.6 | 82.3 | 196.1 | 113.8 |
| laptop | NPU + NPU | 120.8 | 119.5 | 122.0 | 2.5 |
| laptop | NPU + GPU.0 | 125.2 | 123.4 | 126.5 | 3.1 |
| laptop | CPU + GPU.1 | 134.7 | 101.9 | 216.3 | 114.4 |
| laptop | NPU + CUDA onnxruntime | 138.6 | 137.3 | 141.6 | 4.2 |
| laptop | NPU + CPU | 177.9 | 167.4 | 184.0 | 16.6 |
| laptop | CPU onnxruntime + CPU | 178.9 | 162.0 | 208.7 | 46.7 |
| laptop | NPU + CPU onnxruntime | 183.6 | 169.4 | 219.6 | 50.2 |
| laptop | NPU + GPU.1 | 198.6 | 144.6 | 219.4 | 74.9 |
| laptop | CPU + CPU onnxruntime | 236.2 | 210.3 | 270.6 | 60.3 |
| laptop | CPU onnxruntime + CPU onnxruntime | 518.3 | 479.2 | 549.2 | 70.0 |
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
| laptop | GPU+GPU | 10.8 | 7.9 | 35.9 | 28.0 |
| laptop | GPU+APP | 12.1 | 7.9 | 40.2 | 32.3 |
| laptop | GPU+NPU | 12.2 | 8.1 | 39.5 | 31.4 |
| laptop | APP+APP | 14.4 | 12.4 | 43.5 | 31.1 |
| laptop | APP+GPU | 15.4 | 12.3 | 44.5 | 32.1 |
| laptop | APP+NPU | 16.4 | 12.6 | 53.0 | 40.4 |
| laptop | GPU+CPU | 22.2 | 8.0 | 132.7 | 124.8 |
| laptop | CPU+GPU | 26.7 | 23.9 | 64.6 | 40.7 |
| laptop | APP+CPU | 26.7 | 12.8 | 128.8 | 116.0 |
| laptop | CPU+NPU | 27.9 | 23.7 | 74.0 | 50.2 |
| laptop | CPU+APP | 29.6 | 24.5 | 103.0 | 78.5 |
| laptop | NPU+NPU | 35.0 | 32.9 | 55.3 | 22.4 |
| laptop | CPU+CPU | 35.2 | 23.5 | 142.7 | 119.1 |
| laptop | NPU+GPU | 36.4 | 33.0 | 64.5 | 31.5 |
| laptop | NPU+APP | 39.9 | 33.0 | 108.1 | 75.1 |
| laptop | NPU+CPU | 59.9 | 33.2 | 213.5 | 180.3 |
| laptop | APP on CPU+APP on CPU | 200.7 | 147.8 | 1051.3 | 903.5 |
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
| laptop | CUDA float16 | 853.9 | 497.3 | 1435.4 | 938.1 |
| laptop | CUDA int8_float16 | 1121.9 | 636.1 | 1906.1 | 1270.0 |
| laptop | GPU OpenVINO beam 1 | 2387.9 | 1554.2 | 4127.5 | 2573.3 |
| laptop | GPU OpenVINO beam 5 | 3395.1 | 2068.1 | 6180.7 | 4112.7 |
| laptop | CPU OpenVINO beam 1 | 5467.6 | 4334.0 | 7838.1 | 3504.1 |
| laptop | CPU OpenVINO beam 5 | 8430.9 | 5664.0 | 14139.6 | 8475.6 |
| laptop | CPU int8 (without OpenVINO) | 9064.0 | 7263.3 | 15479.7 | 8216.4 |
| nuc | GPU OpenVINO beam 1 | 2594.0 | 1562.0 | 4762.9 | 3200.9 |
| nuc | GPU OpenVINO beam 5 | 3444.2 | 2010.2 | 6549.8 | 4539.5 |
| nuc | CPU int8 (without OpenVINO) | 5971.6 | 4487.7 | 10332.9 | 5845.2 |
| nuc | CPU OpenVINO beam 1 | 6073.9 | 4834.5 | 8795.5 | 3961.0 |
| nuc | CPU OpenVINO beam 5 | 7762.3 | 5643.3 | 12379.8 | 6736.5 |

## Answer model, whole answer (ms, lower is better)

| PC | chip | average | lowest | highest | spread |
|---|---|---|---|---|---|
| laptop | GPU | 287.1 | 108.3 | 472.4 | 364.1 |
| laptop | CPU | 1778.0 | 608.2 | 3155.1 | 2546.9 |
| nuc | GPU | 3292.3 | 1191.3 | 5519.4 | 4328.0 |
| nuc | CPU | 3410.9 | 1053.5 | 5860.2 | 4806.7 |

## Cameras' share: most face steps a second (steps/s, higher is better)

| PC | chip | average | lowest | highest | spread |
|---|---|---|---|---|---|
| laptop | GPU+NPU | 224.5 | 98.4 | 224.5 | 126.1 |
| laptop | GPU+CUDA | 158.9 | 85.4 | 158.9 | 73.5 |
| laptop | CUDA+NPU | 158.2 | 49.4 | 158.2 | 108.8 |
| laptop | CUDA+GPU | 136.1 | 48.1 | 136.1 | 88.0 |
| laptop | GPU+GPU | 97.8 | 84.5 | 97.8 | 13.3 |
| laptop | CUDA+CUDA | 83.5 | 60.4 | 83.5 | 23.1 |
| laptop | CPU+GPU | 65.4 | 36.1 | 65.4 | 29.3 |
| laptop | CPU+CUDA | 63.0 | 35.5 | 63.0 | 27.5 |
| laptop | CPU+NPU | 56.4 | 32.5 | 56.4 | 23.9 |
| laptop | GPU+CPU | 37.8 | 24.6 | 37.8 | 13.2 |
| laptop | CUDA+CPU | 34.8 | 19.0 | 34.8 | 15.8 |
| laptop | NPU+GPU | 34.2 | 25.4 | 34.2 | 8.8 |
| laptop | NPU+CUDA | 34.1 | 26.2 | 34.1 | 7.9 |
| laptop | NPU+NPU | 29.9 | 29.0 | 29.9 | 0.9 |
| laptop | NPU+CPU | 26.8 | 9.5 | 26.8 | 17.3 |
| laptop | CPU+CPU | 23.0 | 15.6 | 23.0 | 7.4 |
| laptop | ORT+GPU | 22.6 | 8.1 | 22.6 | 14.5 |
| laptop | ORT+CUDA | 22.5 | 7.5 | 22.5 | 15.0 |
| laptop | ORT+NPU | 19.9 | 7.5 | 19.9 | 12.4 |
| laptop | GPU+ORT | 15.2 | 5.0 | 15.2 | 10.2 |
| laptop | CUDA+ORT | 12.2 | 5.1 | 12.2 | 7.1 |
| laptop | NPU+ORT | 7.8 | 5.1 | 7.8 | 2.7 |
| laptop | CPU+ORT | 7.1 | 3.5 | 7.1 | 3.6 |
| laptop | ORT+CPU | 5.9 | 2.8 | 5.9 | 3.1 |
| laptop | ORT+ORT | 2.2 | 2.0 | 2.2 | 0.2 |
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
| laptop | GPU+GPU | 16.5 | 14.5 | 18.5 | 3.9 |
| laptop | GPU+NPU | 17.4 | 15.9 | 19.8 | 3.8 |
| laptop | CUDA+CUDA | 21.7 | 13.4 | 36.4 | 23.0 |
| laptop | GPU+CUDA | 23.1 | 10.5 | 30.8 | 20.3 |
| laptop | CUDA+GPU | 24.9 | 18.6 | 31.6 | 13.0 |
| laptop | CUDA+NPU | 25.0 | 19.8 | 30.7 | 10.9 |
| laptop | NPU+NPU | 36.1 | 34.3 | 76.0 | 41.6 |
| laptop | ORT+GPU | 42.1 | 31.1 | 66.4 | 35.2 |
| laptop | CPU+NPU | 42.6 | 31.5 | 52.2 | 20.6 |
| laptop | ORT+NPU | 42.8 | 31.1 | 88.5 | 57.4 |
| laptop | CPU+GPU | 43.0 | 32.9 | 51.3 | 18.4 |
| laptop | NPU+GPU | 44.5 | 41.2 | 75.3 | 34.1 |
| laptop | GPU+CPU | 46.9 | 39.2 | 67.6 | 28.4 |
| laptop | ORT+CUDA | 47.5 | 28.1 | 70.2 | 42.1 |
| laptop | NPU+CUDA | 49.1 | 35.9 | 71.2 | 35.2 |
| laptop | CPU+CUDA | 49.3 | 32.6 | 59.4 | 26.8 |
| laptop | CUDA+CPU | 54.9 | 45.1 | 73.4 | 28.3 |
| laptop | CPU+CPU | 56.4 | 47.8 | 86.7 | 38.9 |
| laptop | GPU+ORT | 65.0 | 52.3 | 97.1 | 44.8 |
| laptop | CUDA+ORT | 73.3 | 53.2 | 103.9 | 50.7 |
| laptop | NPU+CPU | 113.9 | 84.4 | 128.3 | 43.9 |
| laptop | NPU+ORT | 126.0 | 107.4 | 164.7 | 57.3 |
| laptop | CPU+ORT | 139.8 | 91.4 | 181.8 | 90.4 |
| laptop | ORT+CPU | 153.1 | 127.3 | 201.0 | 73.7 |
| laptop | ORT+ORT | 410.2 | 266.0 | 463.8 | 197.8 |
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
| laptop | GPU+NPU | 17.3 | 16.0 | 34.3 | 18.2 |
| laptop | GPU+GPU | 17.6 | 12.6 | 36.4 | 23.7 |
| laptop | CUDA+CUDA | 19.8 | 12.3 | 37.8 | 25.5 |
| laptop | GPU+CUDA | 22.8 | 10.8 | 49.5 | 38.7 |
| laptop | CUDA+GPU | 23.1 | 17.4 | 47.7 | 30.2 |
| laptop | CUDA+NPU | 23.8 | 18.6 | 30.5 | 11.9 |
| laptop | NPU+NPU | 35.6 | 34.6 | 74.0 | 39.4 |
| laptop | NPU+GPU | 39.5 | 37.3 | 71.6 | 34.3 |
| laptop | CPU+GPU | 41.6 | 33.1 | 63.4 | 30.4 |
| laptop | CPU+NPU | 42.7 | 34.8 | 49.4 | 14.6 |
| laptop | ORT+GPU | 43.0 | 32.2 | 74.3 | 42.1 |
| laptop | ORT+NPU | 44.9 | 34.8 | 74.8 | 40.0 |
| laptop | GPU+CPU | 47.1 | 40.3 | 63.8 | 23.5 |
| laptop | NPU+CUDA | 47.8 | 35.8 | 73.0 | 37.2 |
| laptop | CPU+CUDA | 48.7 | 33.2 | 60.4 | 27.2 |
| laptop | ORT+CUDA | 49.1 | 29.3 | 76.2 | 46.9 |
| laptop | CUDA+CPU | 54.3 | 45.5 | 68.1 | 22.6 |
| laptop | CPU+CPU | 56.8 | 47.2 | 89.7 | 42.6 |
| laptop | GPU+ORT | 67.9 | 51.0 | 116.2 | 65.3 |
| laptop | CUDA+ORT | 76.3 | 57.2 | 119.2 | 62.0 |
| laptop | NPU+CPU | 114.5 | 99.1 | 124.8 | 25.7 |
| laptop | NPU+ORT | 127.3 | 106.9 | 155.7 | 48.8 |
| laptop | CPU+ORT | 144.4 | 96.8 | 213.7 | 116.9 |
| laptop | ORT+CPU | 161.5 | 133.0 | 198.1 | 65.0 |
| laptop | ORT+ORT | 409.9 | 306.6 | 490.3 | 183.8 |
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
| laptop | NPU+NPU | 835.0 | 835.0 | 835.0 | 0.0 |
| laptop | CPU+NPU | 932.0 | 932.0 | 932.0 | 0.0 |
| laptop | GPU+NPU | 1060.0 | 1060.0 | 1060.0 | 0.0 |
| laptop | NPU+CPU | 1294.0 | 1294.0 | 1294.0 | 0.0 |
| laptop | NPU+GPU | 1382.0 | 1382.0 | 1382.0 | 0.0 |
| laptop | CPU+CPU | 1385.0 | 1385.0 | 1385.0 | 0.0 |
| laptop | ORT+NPU | 1456.0 | 1456.0 | 1456.0 | 0.0 |
| laptop | GPU+GPU | 1461.0 | 1461.0 | 1461.0 | 0.0 |
| laptop | CPU+GPU | 1485.0 | 1485.0 | 1485.0 | 0.0 |
| laptop | GPU+CPU | 1513.0 | 1513.0 | 1513.0 | 0.0 |
| laptop | NPU+ORT | 1614.0 | 1614.0 | 1614.0 | 0.0 |
| laptop | ORT+ORT | 1623.0 | 1623.0 | 1623.0 | 0.0 |
| laptop | CPU+ORT | 1708.0 | 1708.0 | 1708.0 | 0.0 |
| laptop | GPU+ORT | 1828.0 | 1828.0 | 1828.0 | 0.0 |
| laptop | ORT+CPU | 1911.0 | 1911.0 | 1911.0 | 0.0 |
| laptop | ORT+GPU | 2011.0 | 2011.0 | 2011.0 | 0.0 |
| laptop | CUDA+NPU | 2549.0 | 2549.0 | 2549.0 | 0.0 |
| laptop | NPU+CUDA | 2606.0 | 2606.0 | 2606.0 | 0.0 |
| laptop | ORT+CUDA | 2610.0 | 2610.0 | 2610.0 | 0.0 |
| laptop | CPU+CUDA | 2708.0 | 2708.0 | 2708.0 | 0.0 |
| laptop | CUDA+ORT | 2717.0 | 2717.0 | 2717.0 | 0.0 |
| laptop | GPU+CUDA | 2818.0 | 2818.0 | 2818.0 | 0.0 |
| laptop | CUDA+CUDA | 2982.0 | 2982.0 | 2982.0 | 0.0 |
| laptop | CUDA+CPU | 2999.0 | 2999.0 | 2999.0 | 0.0 |
| laptop | CUDA+GPU | 3102.0 | 3102.0 | 3102.0 | 0.0 |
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
| laptop | NPU+NPU | 0.1 | 0.1 | 0.1 | 0.0 |
| laptop | GPU+NPU | 0.4 | 0.4 | 0.4 | 0.0 |
| laptop | NPU+GPU | 0.7 | 0.7 | 0.7 | 0.0 |
| laptop | CUDA+NPU | 0.8 | 0.8 | 0.8 | 0.0 |
| laptop | GPU+GPU | 1.0 | 1.0 | 1.0 | 0.0 |
| laptop | NPU+CUDA | 1.1 | 1.1 | 1.1 | 0.0 |
| laptop | CUDA+CUDA | 1.2 | 1.2 | 1.2 | 0.0 |
| laptop | GPU+CUDA | 1.3 | 1.3 | 1.3 | 0.0 |
| laptop | CUDA+GPU | 1.6 | 1.6 | 1.6 | 0.0 |
| laptop | CPU+CUDA | 21.0 | 21.0 | 21.0 | 0.0 |
| laptop | CPU+GPU | 21.5 | 21.5 | 21.5 | 0.0 |
| laptop | CPU+NPU | 22.1 | 22.1 | 22.1 | 0.0 |
| laptop | NPU+CPU | 22.4 | 22.4 | 22.4 | 0.0 |
| laptop | CUDA+CPU | 35.6 | 35.6 | 35.6 | 0.0 |
| laptop | GPU+CPU | 37.1 | 37.1 | 37.1 | 0.0 |
| laptop | CPU+CPU | 53.9 | 53.9 | 53.9 | 0.0 |
| laptop | ORT+NPU | 87.6 | 87.6 | 87.6 | 0.0 |
| laptop | NPU+ORT | 88.7 | 88.7 | 88.7 | 0.0 |
| laptop | ORT+GPU | 89.4 | 89.4 | 89.4 | 0.0 |
| laptop | GPU+ORT | 89.4 | 89.4 | 89.4 | 0.0 |
| laptop | ORT+CPU | 90.2 | 90.2 | 90.2 | 0.0 |
| laptop | ORT+CUDA | 90.3 | 90.3 | 90.3 | 0.0 |
| laptop | CUDA+ORT | 90.4 | 90.4 | 90.4 | 0.0 |
| laptop | CPU+ORT | 90.5 | 90.5 | 90.5 | 0.0 |
| laptop | ORT+ORT | 91.7 | 91.7 | 91.7 | 0.0 |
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
