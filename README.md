# A8 mini 视频帧离线标定

本仓库当前版本为 2026-12-14 的 **1280×720 视频帧标定**，使用 OpenCV 针孔相机模型和5项畸变系数。相机变焦、裁切、分辨率与成像模式须与采样一致。

## 当前数据与结果

| 路径 | 内容 |
| --- | --- |
| `calibrate_camera.py` | 内参标定，输出 YAML、JSON、逐图误差及内参标准差 |
| `undistort_image.py` | 单张或批量去畸变、独立棋盘验证 |
| `dataset/images/` | 42张训练帧 |
| `dataset/verify/` | 10张独立验证帧，均未参与训练 |
| `dataset/results/calibration.yaml` | 当前内参K、畸变D与图像尺寸 |
| `dataset/results/calibration.json` | 同一组参数及逐图诊断 |
| `dataset/results/verify/` | 10张去畸变图及validation.json |
| `dataset/results/标定与验证报告.md` | 验证结果与适用限制 |
| `dataset/results/comparison.png` | 一张原图与校正图对比 |

棋盘内部角点为 **6×8**，单格暂按 **24mm**，需实测确认。训练RMS为 **0.3414px**。新增7张独立验证图的重投影误差为 **0.241～0.400px**；平均直线偏差从 **0.365降至0.167px**。旧验证图仍有一张约1.337px的误差，原因未确定，不能据此保证未覆盖区域或实际测量任务的精度。

## 安装与复现

依赖按Python 3.8环境记录。在仓库根目录运行：

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python calibrate_camera.py --images dataset/images --output reproduced/calibration.yaml --pattern 6 8 --square-size 0.024
.venv/bin/python undistort_image.py dataset/verify --calibration reproduced/calibration.yaml --output reproduced/verify
```

标定程序支持 `--exclude 文件名` 明确排除样本，原图保留。曾对最高误差训练图进行排除试算，训练误差下降但独立验证未改善，因此当前版本仍使用42张完整训练集。

验证报告同时记录重投影RMS和棋盘行列直线偏差。直线偏差对原始检测角点及其 `undistortPoints` 校正坐标分别拟合直线计算，不重新检测校正图。两项指标需结合判断；内参标准差是拟合模型下的估计，也不能代替独立验证。

拍摄时保持棋盘平整、停稳，覆盖中心、四边与四角。新增验证帧应独立于训练集。原始文件名时间为UTC。当前目录只保留最新数据；Git历史中的早期版本仍可追溯。
