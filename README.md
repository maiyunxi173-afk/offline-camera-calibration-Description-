# 棋盘格相机离线标定

从原始照片估计相机内参，并用预留照片检查去畸变。使用 OpenCV 针孔模型，适用于与标定样本具有相同分辨率、裁切和相机设置的照片。

## 1. 拍摄与整理

- 固定镜头、变焦、分辨率和输出模式。保留原图，避免缩放、裁切或二次压缩。
- 拍清晰、无遮挡的平整棋盘格，覆盖画面中心、四边和四角。每个区域改变棋盘倾角或距离。
- 记录棋盘**内部角点**的列数和行数，用尺实测相邻方格的边长。以米作为命令行单位。
- 把训练原图放入 `images/`，另选未参与标定的边缘照片放入 `verify/`，例如 `verify/edge.jpg`。

## 2. 安装与运行

依赖版本按 Python 3.8 环境记录。在脚本目录执行：

```bash
python3.8 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt

.venv/bin/python calibrate_camera.py \
  --images images --output results/calibration.yaml \
  --pattern 6 8 --square-size 0.024

.venv/bin/python undistort_image.py verify/edge.jpg \
  --calibration results/calibration.yaml \
  --output results/edge-undistorted.png
```

按实际棋盘修改 `--pattern` 和 `--square-size`。脚本读取 JPEG 和 PNG，标定输入须同尺寸。终端会列出实际参与标定的文件。YAML 包含图像尺寸、内参矩阵 `K`、畸变系数 `D` 和标定重投影 RMS（像素）。

## 3. 检查结果

- 核对参与数、跳过的文件和画面覆盖。发现明显异常时回查原图和角点，再决定是否排除。
- 用同一组独立验证图比较原图与校正图。观察靠近边缘的棋盘直线，需要量化时，分别对各行和各列拟合直线，计算角点到直线的垂距 RMS。
- 记录本批训练重投影 RMS 和独立验证结果。每次补拍后对同一组验证图复测，记录效果实际变化的区域。
- 分辨率、裁切或成像模式改变后，重新核对参数的适用性。照片标定结果应用到直播帧前，先确认两者的成像映射。

## 记录模板

| 项目 | 本批记录 |
| --- | --- |
| 相机、成像模式和分辨率 | |
| 棋盘内部角点、实测单格边长 | |
| 输入张数、参与张数、排除原因 | |
| 训练重投影 RMS | |
| 独立验证图、区域和校正前后结果 | |
| 尚未验证的区域或成像模式 | |

## A8 mini 实验数据

保留第三轮结果。数据目录约 150 MiB，可按下列结构复现本次标定。

| 路径 | 内容 |
| --- | --- |
| `dataset/images/` | 53 张参与标定的 JPG 原图 |
| `dataset/verify/` | 4 张未参与标定的 JPG 原图 |
| `dataset/results/calibration.yaml` | 第三轮内参、畸变系数与拟合误差 |
| `dataset/results/undistorted_0091.png`、`undistorted_0095.png` | 两张下方独立样片的去畸变结果 |

照片模式为 3840×2160，棋盘内部角点为 6×8，计算使用暂定单格边长 24 mm。53 张训练图的重投影 RMS 为 1.189 px。对独立样片 IMG_0091 和 IMG_0095，棋盘直线偏差分别从 0.667 降至 0.355 px、从 1.443 降至 0.759 px。底部最外侧两角和直播模式尚未验证。

数据齐备后，在仓库根目录复现：

```bash
.venv/bin/python calibrate_camera.py \
  --images dataset/images --output results/reproduced.yaml \
  --pattern 6 8 --square-size 0.024
.venv/bin/python undistort_image.py dataset/verify/IMG_0091.jpg \
  --calibration results/reproduced.yaml \
  --output results/undistorted_0091.png
```
