import argparse
from pathlib import Path

import cv2


def main():
    parser = argparse.ArgumentParser(description="使用标定 YAML 对一张图像去畸变。")
    parser.add_argument("image", type=Path, help="待验证的原始图像")
    parser.add_argument("--calibration", type=Path, default=Path("calibration.yaml"))
    parser.add_argument("--output", type=Path, default=Path("undistorted.png"))
    args = parser.parse_args()

    image = cv2.imread(str(args.image), cv2.IMREAD_COLOR)
    if image is None:
        raise SystemExit(f"无法读取图像：{args.image}")
    calibration = cv2.FileStorage(str(args.calibration), cv2.FILE_STORAGE_READ)
    if not calibration.isOpened():
        raise SystemExit(f"无法读取标定文件：{args.calibration}")
    camera_matrix = calibration.getNode("K").mat()
    distortion = calibration.getNode("D").mat()
    width = int(calibration.getNode("image_width").real())
    height = int(calibration.getNode("image_height").real())
    calibration.release()

    if image.shape[:2] != (height, width):
        raise SystemExit(f"请使用与标定一致的原始分辨率：{width}×{height}")
    corrected = cv2.undistort(image, camera_matrix, distortion)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if not cv2.imwrite(str(args.output), corrected):
        raise SystemExit(f"无法保存图像：{args.output}")
    print(f"去畸变图像：{args.output.resolve()}")


if __name__ == "__main__":
    main()
