import argparse
import json
from pathlib import Path

import cv2
import numpy as np


CHECKERBOARD = (6, 8)
SQUARE_SIZE = 0.024


def find_corners(gray, checkerboard):
    found, corners = cv2.findChessboardCornersSB(gray, checkerboard)
    if found:
        return corners

    # A reduced image can locate 4K boards that the full-frame search misses.
    small = cv2.resize(gray, None, fx=0.25, fy=0.25)
    found, corners = cv2.findChessboardCornersSB(small, checkerboard)
    if not found:
        return None
    corners = (corners + 0.5) * 4 - 0.5
    criteria = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)
    return cv2.cornerSubPix(gray, corners, (11, 11), (-1, -1), criteria)


def main():
    parser = argparse.ArgumentParser(description="用棋盘格图像标定相机内参。")
    parser.add_argument("--images", type=Path, default=Path("images"))
    parser.add_argument("--output", type=Path, default=Path("calibration.yaml"))
    parser.add_argument("--pattern", nargs=2, type=int, default=CHECKERBOARD,
                        metavar=("COLS", "ROWS"), help="内部角点列数和行数")
    parser.add_argument("--square-size", type=float, default=SQUARE_SIZE,
                        help="方格边长，单位为米")
    parser.add_argument("--exclude", nargs="*", default=[], help="明确排除的图片文件名，原图保留")
    args = parser.parse_args()

    if any(value < 2 for value in args.pattern):
        parser.error("内部角点的列数和行数都必须至少为 2")
    if not np.isfinite(args.square_size) or args.square_size <= 0:
        parser.error("方格边长必须是正数")

    cols, rows = checkerboard = tuple(args.pattern)
    board = np.zeros((cols * rows, 3), dtype=np.float32)
    board[:, :2] = np.mgrid[0:cols, 0:rows].T.reshape(-1, 2) * args.square_size

    image_size = None
    image_points = []
    used_paths = []
    paths = sorted(path for path in args.images.glob("*")
                   if path.suffix.lower() in {".png", ".jpg", ".jpeg"})
    if not paths:
        raise SystemExit(f"没有找到标定图像：{args.images}")
    unknown = set(args.exclude) - {p.name for p in paths}
    if unknown:
        parser.error(f"排除文件不存在：{sorted(unknown)}")
    for path in paths:
        if path.name in args.exclude:
            print(f"明确排除：{path.name}")
            continue
        gray = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
        if gray is None:
            raise SystemExit(f"无法读取图像：{path}")
        size = gray.shape[::-1]
        if image_size is None:
            image_size = size
        if size != image_size:
            raise SystemExit(f"图像尺寸不一致：{path} 为 {size}，预期 {image_size}")
        corners = find_corners(gray, checkerboard)
        if corners is None:
            print(f"跳过未识别完整棋盘格的图像：{path.name}")
            continue
        image_points.append(corners)
        used_paths.append(path)

    if len(image_points) < 3:
        raise SystemExit(f"只检测到 {len(image_points)} 张有效图像，至少需要 3 张才能运行标定。")

    rms, camera_matrix, distortion, _, _, intrinsic_std, _, per_view = cv2.calibrateCameraExtended(
        [board] * len(image_points), image_points, image_size, None, None
    )
    if not np.isfinite(rms) or not np.isfinite(camera_matrix).all() or not np.isfinite(distortion).all():
        raise SystemExit("标定得到非有限数值，请检查输入图像")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    output = cv2.FileStorage(str(args.output), cv2.FILE_STORAGE_WRITE | cv2.FILE_STORAGE_FORMAT_YAML)
    output.write("image_width", image_size[0])
    output.write("image_height", image_size[1])
    output.write("checkerboard_cols", cols)
    output.write("checkerboard_rows", rows)
    output.write("square_size_m", args.square_size)
    output.write("images_used", len(image_points))
    output.write("K", camera_matrix)
    output.write("D", distortion)
    output.write("rms_reprojection_error_px", rms)
    output.release()
    report = {
        "image_width": image_size[0], "image_height": image_size[1],
        "checkerboard_cols": cols, "checkerboard_rows": rows,
        "square_size_m": args.square_size, "images_used": len(image_points),
        "K": camera_matrix.tolist(), "D": distortion.ravel().tolist(),
        "rms_reprojection_error_px": rms,
        "intrinsic_standard_deviations": intrinsic_std.ravel().tolist(),
        "excluded": args.exclude,
        "per_image": [{"file": p.name, "rms_px": float(e),
                       "board_center_normalized": (c.reshape(-1, 2).mean(0) / image_size).tolist()}
                      for p, e, c in zip(used_paths, per_view.ravel(), image_points)]
    }
    args.output.with_suffix(".json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    for item in sorted(report["per_image"], key=lambda x: -x["rms_px"])[:5]:
        print(f"逐图误差：{item['rms_px']:.4f} px {item['file']}")

    print(f"有效图像：{len(image_points)}/{len(paths)}，分辨率：{image_size[0]}×{image_size[1]}")
    print("参与标定：" + ", ".join(path.name for path in used_paths))
    print(f"K =\n{camera_matrix}\nD = {distortion.ravel()}")
    print(f"RMS 重投影误差：{rms:.4f} px\nYAML：{args.output}")


if __name__ == "__main__":
    main()
