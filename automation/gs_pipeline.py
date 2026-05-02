import argparse
import csv
import json
import math
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import cv2
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from skimage.metrics import peak_signal_noise_ratio, structural_similarity


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ENV = r"C:\Code\.conda-envs\gaussian_splatting_py310"
ORIGINAL_3DGS = ROOT / "3DGS" / "gaussian-splatting"
COLMAP_BAT = Path(r"C:\tools\COLMAP.bat")


def timestamp():
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def run(cmd, cwd=None, log_path=None, env=None):
    cwd = Path(cwd or ROOT)
    print(f"[RUN] {cmd}")
    cwd.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen(
        cmd,
        cwd=str(cwd),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        shell=True,
        env=env,
    )
    lines = []
    with open(log_path, "a", encoding="utf-8") if log_path else open(os.devnull, "w") as log:
        for line in proc.stdout:
            print(line, end="")
            log.write(line)
            lines.append(line)
    code = proc.wait()
    if code != 0:
        raise RuntimeError(f"Command failed with code {code}: {cmd}")
    return "".join(lines)


def get_ffmpeg():
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        return ffmpeg
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as exc:
        raise RuntimeError("FFmpeg not found. Install ffmpeg or pip install imageio-ffmpeg.") from exc


def ensure_layout():
    for path in [
        ROOT / "dataall" / "public_standard",
        ROOT / "dataall" / "rgb_images",
        ROOT / "dataall" / "rgb_videos",
        ROOT / "dataall" / "infrared",
        ROOT / "experiments" / "logs",
        ROOT / "experiments" / "results",
        ROOT / "experiments" / "figures",
        ROOT / "experiments" / "tables",
        ROOT / "experiments" / "meshes",
        ROOT / "reports",
        ROOT / "projects",
    ]:
        path.mkdir(parents=True, exist_ok=True)

    config = {
        "root": str(ROOT),
        "ffmpeg": get_ffmpeg(),
        "colmap": str(COLMAP_BAT),
        "default_conda_env": DEFAULT_ENV,
        "standard_resolution": [1280, 720],
        "split": {"train": 0.85, "test": 0.15, "deterministic": True},
    }
    (ROOT / "experiments" / "pipeline_config.json").write_text(
        json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(config, indent=2, ensure_ascii=False))


def valid_image(path):
    img = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    return img is not None and img.size > 0


def resize_image(img, width=1280, height=720):
    return cv2.resize(img, (width, height), interpolation=cv2.INTER_AREA)


def normalize_images(src_dir, dst_scene, infrared=False):
    src_dir = Path(src_dir)
    input_dir = Path(dst_scene) / "input"
    input_dir.mkdir(parents=True, exist_ok=True)
    exts = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}
    files = [p for p in sorted(src_dir.iterdir()) if p.suffix.lower() in exts]
    if not files:
        raise RuntimeError(f"No images found in {src_dir}")

    bad = []
    written = []
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    for idx, src in enumerate(files, 1):
        img = cv2.imread(str(src), cv2.IMREAD_UNCHANGED)
        if img is None or img.size == 0:
            bad.append(str(src))
            continue
        if infrared:
            if img.ndim == 3:
                img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            img = cv2.normalize(img, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
            img = clahe.apply(img)
            img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
        elif img.ndim == 2:
            img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
        img = resize_image(img)
        name = f"{idx:06d}.jpg"
        out = input_dir / name
        cv2.imwrite(str(out), img, [cv2.IMWRITE_JPEG_QUALITY, 95])
        written.append(name)

    meta = {"source": str(src_dir), "count": len(written), "bad_files": bad, "infrared": infrared}
    (Path(dst_scene) / "input_manifest.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"Prepared {len(written)} images in {input_dir}; bad={len(bad)}")


def extract_video(video_path, dst_scene, fps=3):
    video_path = Path(video_path)
    input_dir = Path(dst_scene) / "input"
    input_dir.mkdir(parents=True, exist_ok=True)
    ffmpeg = get_ffmpeg()
    pattern = str(input_dir / "%06d.jpg")
    cmd = (
        f'"{ffmpeg}" -y -i "{video_path}" '
        f'-vf "fps={fps},scale=1280:720" -q:v 2 "{pattern}"'
    )
    run(cmd, cwd=ROOT)
    files = sorted(input_dir.glob("*.jpg"))
    if len(files) < 10:
        raise RuntimeError("Too few frames extracted. Check video duration or fps setting.")
    print(f"Extracted {len(files)} frames to {input_dir}")


def create_fixed_split(scene_dir, ratio=0.15):
    scene_dir = Path(scene_dir)
    image_dir = scene_dir / "images"
    if not image_dir.exists():
        image_dir = scene_dir / "input"
    names = sorted([p.name for p in image_dir.iterdir() if p.suffix.lower() in {".jpg", ".png", ".jpeg"}])
    if len(names) < 2:
        raise RuntimeError(f"Not enough images for split in {image_dir}")
    test_count = max(1, math.ceil(len(names) * ratio))
    if test_count == 1:
        test_idx = {len(names) - 1}
    else:
        test_idx = {round(i * (len(names) - 1) / (test_count - 1)) for i in range(test_count)}
    test = [name for i, name in enumerate(names) if i in test_idx]
    train = [name for i, name in enumerate(names) if i not in test_idx]
    (scene_dir / "split_train.txt").write_text("\n".join(train) + "\n", encoding="utf-8")
    (scene_dir / "split_test.txt").write_text("\n".join(test) + "\n", encoding="utf-8")
    meta = {"total": len(names), "train": len(train), "test": len(test), "ratio": ratio}
    (scene_dir / "split_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(meta)


def clean_colmap(scene_dir):
    for name in ["distorted", "images", "sparse", "stereo"]:
        path = Path(scene_dir) / name
        if path.exists():
            shutil.rmtree(path)


def run_colmap(scene_dir, clean=False):
    scene_dir = Path(scene_dir)
    if clean:
        clean_colmap(scene_dir)
    log = ROOT / "experiments" / "logs" / f"colmap_{scene_dir.name}_{timestamp()}.log"
    cmd = f'python convert.py -s "{scene_dir}" --colmap_executable "{COLMAP_BAT}"'
    try:
        run(cmd, cwd=ORIGINAL_3DGS, log_path=log)
    except Exception:
        print("COLMAP GPU path failed. Retrying with --no_gpu.")
        cmd = f'python convert.py -s "{scene_dir}" --colmap_executable "{COLMAP_BAT}" --no_gpu'
        run(cmd, cwd=ORIGINAL_3DGS, log_path=log)
    create_fixed_split(scene_dir)


def monitor_gpu(stop_file, out_csv, interval=5):
    out_csv = Path(out_csv)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["time", "memory_used_mib", "gpu_util_percent", "temperature_c"])
        while not Path(stop_file).exists():
            try:
                out = subprocess.check_output(
                    "nvidia-smi --query-gpu=memory.used,utilization.gpu,temperature.gpu --format=csv,noheader,nounits",
                    shell=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                ).strip()
                vals = [v.strip() for v in out.split(",")]
                writer.writerow([datetime.now().isoformat()] + vals)
                f.flush()
            except Exception:
                pass
            time.sleep(interval)


def run_training(scene_dir, model_name="original_3dgs", iterations=15000, resolution=2):
    scene_dir = Path(scene_dir)
    stamp = timestamp()
    out_dir = ROOT / "experiments" / "results" / f"{model_name}_{scene_dir.name}_{iterations}_{stamp}"
    log = ROOT / "experiments" / "logs" / f"{model_name}_{scene_dir.name}_{iterations}_{stamp}.log"
    gpu_csv = ROOT / "experiments" / "logs" / f"{model_name}_{scene_dir.name}_{iterations}_{stamp}_gpu.csv"
    stop = ROOT / "experiments" / "logs" / f"{model_name}_{scene_dir.name}_{iterations}_{stamp}.stop"

    mon = subprocess.Popen(
        f'conda run -p "{DEFAULT_ENV}" python "{Path(__file__)}" monitor-gpu --stop-file "{stop}" --out "{gpu_csv}"',
        shell=True,
        cwd=str(ROOT),
    )
    try:
        cmd = (
            f'conda run -p "{DEFAULT_ENV}" python train.py '
            f'-s "{scene_dir}" -m "{out_dir}" --eval -r {resolution} '
            f'--iterations {iterations} --test_iterations 7000 {iterations} '
            f'--save_iterations 7000 {iterations} --checkpoint_iterations 7000 {iterations}'
        )
        run(cmd, cwd=ORIGINAL_3DGS, log_path=log)
    finally:
        stop.write_text("stop", encoding="utf-8")
        try:
            mon.wait(timeout=20)
        except Exception:
            mon.kill()
    render_and_metrics(out_dir, model_name, scene_dir.name, iterations, resolution)
    return out_dir


def render_and_metrics(model_dir, model_name, dataset_name, iterations, resolution=2):
    model_dir = Path(model_dir)
    log = ROOT / "experiments" / "logs" / f"render_metrics_{model_dir.name}.log"
    run(f'conda run -p "{DEFAULT_ENV}" python render.py -m "{model_dir}" -r {resolution}', cwd=ORIGINAL_3DGS, log_path=log)
    run(f'conda run -p "{DEFAULT_ENV}" python metrics.py -m "{model_dir}"', cwd=ORIGINAL_3DGS, log_path=log)
    test_dirs = sorted((model_dir / "test").glob("ours_*")) if (model_dir / "test").exists() else []
    if test_dirs:
        latest = test_dirs[-1]
        evaluate_images(latest / "gt", latest / "renders", model_name, dataset_name, iterations)
    ply = model_dir / "point_cloud" / f"iteration_{iterations}" / "point_cloud.ply"
    if ply.exists():
        export_mesh(ply, model_name, dataset_name, iterations)


def evaluate_images(gt_dir, render_dir, model_name, dataset_name, iterations):
    import torch
    import lpips

    lpips_model = lpips.LPIPS(net="alex").cuda() if torch.cuda.is_available() else lpips.LPIPS(net="alex")
    gt_dir = Path(gt_dir)
    render_dir = Path(render_dir)
    stamp = timestamp()
    out_dir = ROOT / "experiments" / "figures" / f"{model_name}_{dataset_name}_{iterations}_{stamp}"
    out_dir.mkdir(parents=True, exist_ok=True)
    records = []
    for gt_path in sorted(gt_dir.glob("*")):
        pred_path = render_dir / gt_path.name
        if not pred_path.exists():
            continue
        gt = cv2.imread(str(gt_path))
        pred = cv2.imread(str(pred_path))
        if gt is None or pred is None:
            continue
        if gt.shape != pred.shape:
            pred = cv2.resize(pred, (gt.shape[1], gt.shape[0]), interpolation=cv2.INTER_AREA)
        gt_rgb = cv2.cvtColor(gt, cv2.COLOR_BGR2RGB)
        pred_rgb = cv2.cvtColor(pred, cv2.COLOR_BGR2RGB)
        psnr = peak_signal_noise_ratio(gt_rgb, pred_rgb, data_range=255)
        ssim = structural_similarity(gt_rgb, pred_rgb, channel_axis=2, data_range=255)
        with torch.no_grad():
            gt_t = torch.from_numpy(gt_rgb).float().permute(2, 0, 1).unsqueeze(0) / 127.5 - 1.0
            pred_t = torch.from_numpy(pred_rgb).float().permute(2, 0, 1).unsqueeze(0) / 127.5 - 1.0
            if torch.cuda.is_available():
                gt_t = gt_t.cuda()
                pred_t = pred_t.cuda()
            lpips_val = float(lpips_model(gt_t, pred_t).item())
        diff = cv2.absdiff(gt, pred)
        records.append({"image": gt_path.name, "psnr": psnr, "ssim": ssim, "lpips": lpips_val})
        if len(records) <= 6:
            fig, axes = plt.subplots(1, 3, figsize=(12, 4))
            axes[0].imshow(gt_rgb); axes[0].set_title("GT"); axes[0].axis("off")
            axes[1].imshow(pred_rgb); axes[1].set_title("Render"); axes[1].axis("off")
            axes[2].imshow(cv2.cvtColor(diff, cv2.COLOR_BGR2RGB)); axes[2].set_title("Abs Error"); axes[2].axis("off")
            fig.suptitle(f"{gt_path.name} PSNR={psnr:.2f} SSIM={ssim:.4f} LPIPS={lpips_val:.4f}")
            fig.tight_layout()
            fig.savefig(out_dir / f"{gt_path.stem}_compare.png", dpi=150)
            plt.close(fig)
    df = pd.DataFrame(records)
    table_dir = ROOT / "experiments" / "tables"
    table_dir.mkdir(parents=True, exist_ok=True)
    csv_path = table_dir / f"{model_name}_{dataset_name}_{iterations}_{stamp}_metrics.csv"
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    if not df.empty:
        fig, axes = plt.subplots(1, 3, figsize=(15, 4))
        axes[0].plot(df["psnr"].values); axes[0].set_title("PSNR per test view"); axes[0].grid(True, alpha=.3)
        axes[1].plot(df["ssim"].values); axes[1].set_title("SSIM per test view"); axes[1].grid(True, alpha=.3)
        axes[2].plot(df["lpips"].values); axes[2].set_title("LPIPS per test view"); axes[2].grid(True, alpha=.3)
        fig.tight_layout()
        fig.savefig(out_dir / f"{model_name}_{dataset_name}_{iterations}_metrics_curve.png", dpi=150)
        plt.close(fig)
    print(f"Saved metrics table: {csv_path}")


def export_mesh(ply_path, model_name, dataset_name, iterations, max_points=30000):
    import open3d as o3d

    stamp = timestamp()
    mesh_dir = ROOT / "experiments" / "meshes"
    mesh_dir.mkdir(parents=True, exist_ok=True)
    pcd = o3d.io.read_point_cloud(str(ply_path))
    if len(pcd.points) == 0:
        raise RuntimeError(f"No points in {ply_path}")
    raw_count = len(pcd.points)
    if len(pcd.points) > max_points:
        pcd = pcd.random_down_sample(max_points / len(pcd.points))
    bbox = pcd.get_axis_aligned_bounding_box()
    diag = float(np.linalg.norm(bbox.get_extent()))
    voxel = max(diag / 500.0, 1e-4)
    pcd = pcd.voxel_down_sample(voxel_size=voxel)
    pcd, _ = pcd.remove_statistical_outlier(nb_neighbors=20, std_ratio=2.0)

    cloud_out = mesh_dir / f"{model_name}_{dataset_name}_{iterations}_{stamp}_downsampled_pointcloud.ply"
    o3d.io.write_point_cloud(str(cloud_out), pcd)

    # 3DGS stores anisotropic Gaussians rather than a watertight surface. A convex-hull
    # mesh is fast, robust on large PLY files, and sufficient for course-display geometry.
    mesh, _ = pcd.compute_convex_hull()
    mesh.compute_vertex_normals()
    out = mesh_dir / f"{model_name}_{dataset_name}_{iterations}_{stamp}_coarse_mesh.ply"
    o3d.io.write_triangle_mesh(str(out), mesh)
    meta = {
        "source": str(ply_path),
        "raw_points": raw_count,
        "export_points": len(pcd.points),
        "mesh": str(out),
        "downsampled_pointcloud": str(cloud_out),
        "note": "Convex-hull coarse mesh exported from Gaussian point cloud for visualization.",
    }
    (mesh_dir / f"{model_name}_{dataset_name}_{iterations}_{stamp}_mesh_meta.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"Saved downsampled point cloud: {cloud_out}")
    print(f"Saved coarse mesh: {out}")


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init")
    p = sub.add_parser("prepare-images")
    p.add_argument("--src", required=True)
    p.add_argument("--scene", required=True)
    p.add_argument("--infrared", action="store_true")
    p = sub.add_parser("extract-video")
    p.add_argument("--video", required=True)
    p.add_argument("--scene", required=True)
    p.add_argument("--fps", type=float, default=3)
    p = sub.add_parser("colmap")
    p.add_argument("--scene", required=True)
    p.add_argument("--clean", action="store_true")
    p = sub.add_parser("split")
    p.add_argument("--scene", required=True)
    p = sub.add_parser("train-original")
    p.add_argument("--scene", required=True)
    p.add_argument("--iterations", type=int, default=15000)
    p.add_argument("--resolution", type=int, default=2)
    p = sub.add_parser("render-metrics")
    p.add_argument("--model-dir", required=True)
    p.add_argument("--model-name", default="original_3dgs")
    p.add_argument("--dataset-name", required=True)
    p.add_argument("--iterations", type=int, required=True)
    p.add_argument("--resolution", type=int, default=2)
    p = sub.add_parser("evaluate-existing")
    p.add_argument("--gt-dir", required=True)
    p.add_argument("--render-dir", required=True)
    p.add_argument("--model-name", required=True)
    p.add_argument("--dataset-name", required=True)
    p.add_argument("--iterations", type=int, required=True)
    p = sub.add_parser("export-mesh")
    p.add_argument("--ply", required=True)
    p.add_argument("--model-name", required=True)
    p.add_argument("--dataset-name", required=True)
    p.add_argument("--iterations", type=int, required=True)
    p.add_argument("--max-points", type=int, default=200000)
    p = sub.add_parser("monitor-gpu")
    p.add_argument("--stop-file", required=True)
    p.add_argument("--out", required=True)
    args = parser.parse_args()

    ensure_layout()
    if args.cmd == "prepare-images":
        normalize_images(args.src, args.scene, args.infrared)
    elif args.cmd == "extract-video":
        extract_video(args.video, args.scene, args.fps)
    elif args.cmd == "colmap":
        run_colmap(args.scene, args.clean)
    elif args.cmd == "split":
        create_fixed_split(args.scene)
    elif args.cmd == "train-original":
        run_training(args.scene, iterations=args.iterations, resolution=args.resolution)
    elif args.cmd == "render-metrics":
        render_and_metrics(args.model_dir, args.model_name, args.dataset_name, args.iterations, args.resolution)
    elif args.cmd == "evaluate-existing":
        evaluate_images(args.gt_dir, args.render_dir, args.model_name, args.dataset_name, args.iterations)
    elif args.cmd == "export-mesh":
        export_mesh(args.ply, args.model_name, args.dataset_name, args.iterations, args.max_points)
    elif args.cmd == "monitor-gpu":
        monitor_gpu(args.stop_file, args.out)


if __name__ == "__main__":
    main()
