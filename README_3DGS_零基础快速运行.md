# 3DGS 零基础快速运行说明

本文档从激活环境开始，说明本仓库当前 3DGS 流程的输入位置、COLMAP 预处理、训练、渲染、指标计算和查看方式。

## 1. 激活环境

打开 PowerShell，进入项目根目录：

```powershell
cd C:\3D_27
conda activate C:\Code\.conda-envs\gaussian_splatting_py310
```

检查 GPU 是否可用：

```powershell
python -c "import torch; print(torch.__version__); print(torch.cuda.is_available()); print(torch.cuda.get_device_name(0))"
```

本机已验证环境：Windows 11、RTX 4060 Laptop、Python 3.10、PyTorch 2.6.0 CUDA 12.4。

## 2. 输入图片放在哪里

标准场景目录结构如下：

```text
C:\3D_27\dataall\<类别>\<场景名>\
  input\        # 原始输入图片，必须放这里
  images\       # 脚本自动生成，训练实际读取这里
  sparse\0\     # COLMAP 自动生成
  split_train.txt
  split_test.txt
```

示例：

```text
C:\3D_27\dataall\rgb_videos\huanghelou_scene\input
C:\3D_27\dataall\infrared\huanghelou_ir_scene\input
```

## 3. 视频抽帧

视频放入：

```text
C:\3D_27\dataall\rgb_videos\
```

抽帧并统一缩放到 1280x720：

```powershell
python C:\3D_27\automation\gs_pipeline.py extract-video `
  --video C:\3D_27\dataall\rgb_videos\huanghelou.mp4 `
  --scene C:\3D_27\dataall\rgb_videos\huanghelou_scene `
  --fps 3
```

输出图片会进入：

```text
C:\3D_27\dataall\rgb_videos\huanghelou_scene\input
```

## 4. 普通图片预处理

如果已经有多视角图片，把图片复制到某个场景的 `input` 目录后运行：

```powershell
python C:\3D_27\automation\gs_pipeline.py prepare-images `
  --src C:\你的图片目录 `
  --scene C:\3D_27\dataall\rgb_images\my_scene
```

脚本会检查坏图、转换格式，并统一缩放到 1280x720。

## 5. COLMAP 预处理

本机 COLMAP 路径：

```text
C:\tools\COLMAP.bat
```

运行 COLMAP：

```powershell
python C:\3D_27\automation\gs_pipeline.py colmap `
  --scene C:\3D_27\dataall\rgb_videos\huanghelou_scene `
  --clean
```

脚本会依次完成特征提取、特征匹配、稀疏重建、图像去畸变，并生成 85%/15% 固定划分：

```text
split_train.txt
split_test.txt
split_meta.json
```

注意：COLMAP 4.1 使用 `--FeatureExtraction.use_gpu` 和 `--FeatureMatching.use_gpu`，旧版 `--SiftExtraction.use_gpu` 会报错。

## 6. 原生 3DGS 训练

调试训练 7000 轮：

```powershell
python C:\3D_27\automation\gs_pipeline.py train-original `
  --scene C:\3D_27\dataall\rgb_videos\huanghelou_scene `
  --iterations 7000 `
  --resolution 2
```

正式实验建议至少 15000 轮：

```powershell
python C:\3D_27\automation\gs_pipeline.py train-original `
  --scene C:\3D_27\dataall\rgb_videos\huanghelou_scene `
  --iterations 15000 `
  --resolution 2
```

训练输出在：

```text
C:\3D_27\experiments\results\<模型名>_<数据集名>_<轮次>_<时间戳>\
```

日志输出在：

```text
C:\3D_27\experiments\logs\
```

## 7. 渲染和指标计算

训练完成后渲染并计算 PSNR、SSIM、LPIPS：

```powershell
python C:\3D_27\automation\gs_pipeline.py render-metrics `
  --model-dir C:\3D_27\experiments\results\你的模型输出目录 `
  --model-name original_3dgs `
  --dataset-name huanghelou `
  --iterations 7000 `
  --resolution 2
```

指标表输出在：

```text
C:\3D_27\experiments\tables\
```

## 8. 查看结果

点云文件通常在：

```text
模型输出目录\point_cloud\iteration_<轮次>\point_cloud.ply
```

可视化方式：

1. SIBR Viewer：适合交互查看 3DGS 结果。
2. SuperSplat：打开 `.ply`，适合快速演示。
3. CloudCompare：查看点云、降采样点云、粗网格。
4. MeshLab / Blender：查看导出的 `.ply` 网格。

如果要实时查看训练过程，不要加 `--disable_viewer`；但原始 viewer 在 Windows 上依赖图形 viewer 可执行文件，训练更稳定的做法是先关闭 viewer，训练完再用 viewer 打开模型。

