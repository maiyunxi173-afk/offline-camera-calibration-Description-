import argparse
import json
from pathlib import Path

import cv2
import numpy as np

from calibrate_camera import find_corners


def straightness(corners, cols, rows):
    grid = corners.reshape(rows, cols, 2)
    residuals = []
    for line in list(grid) + list(grid.transpose(1, 0, 2)):
        centered = line - line.mean(axis=0)
        _, _, vt = np.linalg.svd(centered, full_matrices=False)
        residuals.extend(centered @ vt[-1])
    return float(np.sqrt(np.mean(np.square(residuals))))


def main():
    parser = argparse.ArgumentParser(description="去畸变并定量验证独立棋盘格图片；支持目录。")
    parser.add_argument("image", type=Path)
    parser.add_argument("--calibration", type=Path, default=Path("calibration.yaml"))
    parser.add_argument("--output", type=Path, default=Path("undistorted.png"),
                        help="输入单图时为输出文件，输入目录时为输出目录")
    args = parser.parse_args()
    calibration = cv2.FileStorage(str(args.calibration), cv2.FILE_STORAGE_READ)
    if not calibration.isOpened():
        raise SystemExit(f"无法读取标定文件：{args.calibration}")
    k = calibration.getNode("K").mat()
    d = calibration.getNode("D").mat()
    width = int(calibration.getNode("image_width").real())
    height = int(calibration.getNode("image_height").real())
    cols = int(calibration.getNode("checkerboard_cols").real())
    rows = int(calibration.getNode("checkerboard_rows").real())
    square = calibration.getNode("square_size_m").real()
    calibration.release()
    if k is None or d is None or not np.isfinite(k).all() or not np.isfinite(d).all():
        raise SystemExit("标定文件缺少有效的 K、D")
    if min(width, height, cols, rows) <= 0 or not np.isfinite(square) or square <= 0:
        raise SystemExit("标定文件缺少有效的尺寸或棋盘参数")
    paths = sorted(p for p in args.image.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png"}) if args.image.is_dir() else [args.image]
    if not paths:
        raise SystemExit("没有找到验证图像")
    obj = np.zeros((cols * rows, 3), np.float32)
    obj[:, :2] = np.mgrid[:cols, :rows].T.reshape(-1, 2) * square
    report = []
    for path in paths:
        image = cv2.imread(str(path))
        if image is None:
            raise SystemExit(f"无法读取图像：{path}")
        if image.shape[:2] != (height, width):
            raise SystemExit(f"{path.name} 分辨率应为 {width}×{height}")
        target = args.output / (path.stem + "_undistorted.png") if args.image.is_dir() else args.output
        target.parent.mkdir(parents=True, exist_ok=True)
        if not cv2.imwrite(str(target), cv2.undistort(image, k, d)):
            raise SystemExit(f"保存失败：{target}")
        corners = find_corners(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY), (cols, rows))
        item = {"file": path.name, "output": str(target), "corners_found": corners is not None}
        if corners is not None:
            ok, r, t = cv2.solvePnP(obj, corners, k, d)
            if not ok:
                raise SystemExit(f"无法估计棋盘姿态：{path}")
            predicted, _ = cv2.projectPoints(obj, r, t, k, d)
            corrected = cv2.undistortPoints(corners, k, d, P=k)
            item.update(reprojection_rms_px=float(np.sqrt(np.mean(np.sum((predicted - corners) ** 2, axis=2)))),
                        straightness_before_px=straightness(corners, cols, rows),
                        straightness_after_px=straightness(corrected, cols, rows))
        print(json.dumps(item, ensure_ascii=False))
        report.append(item)
    report_path = args.output / "validation.json" if args.image.is_dir() else args.output.with_suffix(".json")
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
