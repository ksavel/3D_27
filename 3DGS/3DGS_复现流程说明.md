# 原始 3DGS 复现流程说明

这份文档从 0 基础开始写，默认你已经有：

```text
Windows 11
RTX 4060 Laptop GPU
VSCode
Anaconda / Conda
COLMAP
3DGS 官方代码
```

当前机器上已经确认可用的路径：

```text
3DGS 代码目录：C:\3D_27\3DGS\gaussian-splatting
可用 Conda 环境：C:\Code\.conda-envs\gaussian_splatting_py310
COLMAP bat：C:\tools\COLMAP.bat
COLMAP exe：C:\Tools\bin\colmap.exe
SIBR Viewer 目录：C:\3D_27\3DGS\gaussian-splatting\viewers\bin
离线 Viewer：C:\3D_27\3DGS\gaussian-splatting\viewers\bin\SIBR_gaussianViewer_app.exe
训练实时 Viewer：C:\3D_27\3DGS\gaussian-splatting\viewers\bin\SIBR_remoteGaussian_app.exe
数据建议目录：C:\3D_27\3DGS\data
训练输出目录：C:\3D_27\3DGS\output
```

之前临时创建的 `3dgs` 环境已经删除，后面不用管它。

当前已经准备好的标准数据集：

```text
数据集：Tanks and Temples - Truck
来源：Hugging Face 数据集 whc/fastmap_sfm，文件 images/tnt_trng_Truck.tar
本地路径：C:\3D_27\3DGS\data\tnt_truck\input
图片数量：251 张
图片分辨率：1920 x 1080
```

后续如果只是先复现原始 3DGS，直接使用 `tnt_truck` 这个场景即可。

注意：当前 COLMAP 是 4.1 dev 版本。它使用新版参数名：

```text
--FeatureExtraction.use_gpu
--FeatureMatching.use_gpu
```

官方 3DGS 原始 `convert.py` 使用旧参数名：

```text
--SiftExtraction.use_gpu
--SiftMatching.use_gpu
```

本地 `C:\3D_27\3DGS\gaussian-splatting\convert.py` 已经改成新版参数，适配当前 COLMAP。

## 1. 打开 VSCode 和终端

1. 打开 VSCode。
2. 点击 `File` -> `Open Folder`。
3. 选择这个文件夹：

```text
C:\3D_27\3DGS\gaussian-splatting
```

4. 在 VSCode 里打开终端：

```text
Terminal -> New Terminal
```

如果终端不是 PowerShell，也没关系；但下面命令默认按 PowerShell 写。

## 2. 激活 3DGS 环境conda deactivate


在 VSCode 终端里输入：

```powershell
conda activate C:\Code\.conda-envs\gaussian_splatting_py310
```

如果激活成功，终端前面通常会出现类似：

```text
(gaussian_splatting_py310)
```

如果没有出现，也可以继续执行下面的检查命令确认。

## 3. 进入 3DGS 代码目录

在终端输入：

```powershell
cd C:\3D_27\3DGS\gaussian-splatting
```

确认当前位置：

```powershell
pwd
```

应该看到：

```text
C:\3D_27\3DGS\gaussian-splatting
```

## 4. 检查 GPU 是否可用

输入：

```powershell
python -c "import torch; print(torch.__version__); print(torch.cuda.is_available()); print(torch.cuda.get_device_name(0))"
```

正常情况下会看到类似：

```text
2.6.0+cu124
True
NVIDIA GeForce RTX 4060 Laptop GPU
```

关键是第二行必须是：

```text
True
```

如果是 `False`，说明 PyTorch 没有正确调用 GPU，先不要继续训练。

## 5. 检查 3DGS 训练脚本是否能运行

输入：

```powershell
python train.py -h
```

如果能输出一大段参数说明，就说明 3DGS 代码和 Python 扩展基本可用。

## 6. 输入图片应该放在哪里

所有数据建议放在：

```text
C:\3D_27\3DGS\data
```

每个场景单独建一个文件夹。

当前已经准备好的场景是 `tnt_truck`，图片已经放在：

```text
C:\3D_27\3DGS\data\tnt_truck\input
```

它的目录结构是：

```text
C:\3D_27\3DGS\data\tnt_truck
|---input
    |---000001.jpg
    |---000002.jpg
    |---000003.jpg
    |---...
```

如果你以后要重建自己的校园场景，假设场景名叫 `campus01`，那么图片应该放到：

```text
C:\3D_27\3DGS\data\campus01\input
```

最终目录结构应该是：

```text
C:\3D_27\3DGS\data\campus01
|---input
    |---0001.jpg
    |---0002.jpg
    |---0003.jpg
    |---...
```

注意：

```text
原始图片必须放在 input 文件夹里。
不是 images 文件夹。
images 文件夹是后面 COLMAP 预处理自动生成的。
```

图片建议：

```text
数量：至少 30 张，建议 50-150 张
格式：jpg 或 png
内容：同一个静态场景
拍摄：围绕场景慢慢移动，相邻图片要有明显重叠
避免：模糊、强反光、行人车辆太多、纯白墙太多、曝光忽明忽暗
```

路径和文件名建议只用英文、数字、下划线。例如：

```text
campus01
0001.jpg
0002.jpg
```

不要用中文路径、空格和特殊符号。

## 7. 创建图片目录示例

当前 `tnt_truck` 已经创建好，不需要再创建。

如果以后要新建自己的场景目录，可以参考下面命令。

如果你还没有建目录，可以在 PowerShell 输入：

```powershell
mkdir C:\3D_27\3DGS\data\campus01\input
```

然后把你的图片复制到：

```text
C:\3D_27\3DGS\data\campus01\input
```

确认图片是否放对：

```powershell
dir C:\3D_27\3DGS\data\campus01\input
```

如果能看到很多 `.jpg` 或 `.png`，说明图片位置正确。

## 8. 用 COLMAP 预处理图片

3DGS 不能直接训练 `input` 里的散图。

必须先用 COLMAP 做两件事：

```text
1. 估计每张图片的相机位置和姿态
2. 生成 3DGS 需要的 COLMAP 数据结构
```

官方提供了脚本：

```text
C:\3D_27\3DGS\gaussian-splatting\convert.py
```

在 VSCode 终端中，确保你已经在代码目录：

```powershell
cd C:\3D_27\3DGS\gaussian-splatting
```

当前 `tnt_truck` 数据集的预处理命令是：

```powershell
python convert.py -s C:\3D_27\3DGS\data\cup --colmap_executable C:\tools\COLMAP.bat
```

如果 COLMAP GPU 报错，可以改用 CPU：

```powershell
python convert.py -s C:\3D_27\3DGS\data\tnt_truck --colmap_executable C:\tools\COLMAP.bat --no_gpu
```

如果之前预处理失败，重新运行前建议先删除失败留下的中间目录：

```powershell
Remove-Item -LiteralPath C:\3D_27\3DGS\data\cup\distorted -Recurse -Force
```

如果已经生成了 `images` 或 `sparse` 但结果不完整，也一起删除后重跑：

```powershell
Remove-Item -LiteralPath C:\3D_27\3DGS\data\tnt_truck\distorted -Recurse -Force
Remove-Item -LiteralPath C:\3D_27\3DGS\data\tnt_truck\images -Recurse -Force
Remove-Item -LiteralPath C:\3D_27\3DGS\data\tnt_truck\sparse -Recurse -Force
```

如果以后换成 `campus01`，再运行：

```powershell
python convert.py -s C:\3D_27\3DGS\data\campus01 --colmap_executable C:\tools\COLMAP.bat
```

这一步会比较久，取决于图片数量和分辨率。

如果 COLMAP GPU 报错，可以改用 CPU：

```powershell
python convert.py -s C:\3D_27\3DGS\data\campus01 --colmap_executable C:\tools\COLMAP.bat --no_gpu
```

## 9. COLMAP 成功后应该生成什么

预处理成功后，目录会变成：

```text
C:\3D_27\3DGS\data\campus01
|---input
|---distorted
|---images
|---sparse
    |---0
        |---cameras.bin
        |---images.bin
        |---points3D.bin
```

其中：

```text
input       你放进去的原始图片
distorted   COLMAP 中间结果
images      COLMAP 去畸变后的图片，3DGS 训练主要读取这里
sparse\0    相机参数和稀疏点云
```

检查是否成功：

```powershell
dir C:\3D_27\3DGS\data\campus01\images
dir C:\3D_27\3DGS\data\campus01\sparse\0
```

如果 `images` 和 `sparse\0` 都存在，并且 `sparse\0` 里有 `cameras.bin`、`images.bin`、`points3D.bin`，说明可以训练。

## 10. 开始训练 3DGS

训练命令格式是：

```powershell
python train.py -s 数据集路径 -m 输出路径
```

对 `campus01`，推荐先用这个命令：

```powershell
python train.py -s C:\3D_27\3DGS\data\cup -m C:\3D_27\3DGS\output\cup --eval -r 2 --disable_viewer
```
python train.py -s C:\3D_27\3DGS\data\cup -m C:\3D_27\3DGS\output\cup --eval -r 2 --iterations 20000
对当前已经准备好的 `tnt_truck`，推荐先用这个命令：

```powershell
python train.py -s C:\3D_27\3DGS\data\tnt_truck -m C:\3D_27\3DGS\output\tnt_truck --eval -r 2 --disable_viewer
```

参数解释：

```text
-s
输入数据路径。这里必须是 C:\3D_27\3DGS\data\campus01，而不是 input 文件夹。

-m
训练输出路径。训练结果会保存到 C:\3D_27\3DGS\output\campus01。

--eval
划分训练视角和测试视角，后面才能计算 PSNR、SSIM、LPIPS。

-r 2
使用 1/2 分辨率训练，适合 8GB 显存的 4060 笔记本。

--disable_viewer
不启动实时 viewer，先专注把训练跑通。
```

如果显存不够，改成：

```powershell
python train.py -s C:\3D_27\3DGS\data\campus01 -m C:\3D_27\3DGS\output\campus01 --eval -r 4 --disable_viewer
```

如果只是想快速测试流程，先跑 3000 次迭代：

```powershell
python train.py -s C:\3D_27\3DGS\data\campus01 -m C:\3D_27\3DGS\output\campus01_test --eval -r 4 --iterations 3000 --disable_viewer
```

正式实验建议跑默认 30000 次迭代。

## 11. 训练输出在哪里

如果训练命令里写的是：

```powershell
-m C:\3D_27\3DGS\output\campus01
```

那么训练输出就在：

```text
C:\3D_27\3DGS\output\campus01
```

训练完成后，重点看：

```text
C:\3D_27\3DGS\output\campus01\point_cloud\iteration_30000\point_cloud.ply
```

这是训练得到的 3D Gaussian 场景表示。

如果你只跑了 `--iterations 3000`，那结果通常在：

```text
C:\3D_27\3DGS\output\campus01_test\point_cloud\iteration_3000\point_cloud.ply
```

## 12. 渲染新视角图片

训练完成后运行：

```powershell
python render.py -m C:\3D_27\3DGS\output\campus01 -r 2
```

如果训练时用的是 `-r 4`，渲染时也用：

```powershell
python render.py -m C:\3D_27\3DGS\output\campus01 -r 4
```

渲染完成后，结果通常在：

```text
C:\3D_27\3DGS\output\campus01\test\ours_30000\renders
```

真实对照图通常在：

```text
C:\3D_27\3DGS\output\campus01\test\ours_30000\gt
```

你可以直接打开这两个文件夹，对比同名图片。

## 13. 计算 PSNR、SSIM、LPIPS

先确保已经运行过 `render.py`，然后输入：

```powershell
python metrics.py -m C:\3D_27\3DGS\output\campus01
```

它会输出：

```text
PSNR
SSIM
LPIPS
```

这些就是课程任务要求里的定量指标。

## 14. 怎么查看结果

### 方法 1：直接看渲染图片

打开：

```text
C:\3D_27\3DGS\output\campus01\test\ours_30000\renders
```

这里的图片就是 3DGS 生成的新视角渲染结果。

打开：

```text
C:\3D_27\3DGS\output\campus01\test\ours_30000\gt
```

这里是真实图片。

报告里可以放：

```text
GT 原图
3DGS 渲染图
局部放大图
误差图
PSNR / SSIM / LPIPS 表格
```

### 方法 2：用 CloudCompare 看 PLY

可以用 CloudCompare 打开：

```text
C:\3D_27\3DGS\output\campus01\point_cloud\iteration_30000\point_cloud.ply
```

注意：这个 `.ply` 不是传统 mesh，而是 Gaussian 场景表示。最终展示效果还是以 `render.py` 输出图片为准。

### 方法 3：用 SIBR Viewer 实时查看

你已经把 Windows 预编译 Viewer 复制到了当前项目下，已找到这两个程序：

```text
C:\3D_27\3DGS\gaussian-splatting\viewers\bin\SIBR_gaussianViewer_app.exe
C:\3D_27\3DGS\gaussian-splatting\viewers\bin\SIBR_remoteGaussian_app.exe
```

它们的区别：

```text
SIBR_gaussianViewer_app.exe
用于查看已经训练完成的模型。最常用。

SIBR_remoteGaussian_app.exe
用于训练过程中连接 train.py 的实时预览。先跑通训练时可以不用。
```

#### 查看已经训练完成的模型

训练完成后，运行：

```powershell
cd C:\3D_27\3DGS\gaussian-splatting\viewers\bin
.\SIBR_gaussianViewer_app.exe -m C:\3D_27\3DGS\output\campus01
```

如果模型路径正确，会打开一个 3DGS 实时查看窗口。

常用操作：

```text
W / A / S / D：前后左右移动
Q / E：上下移动
I / K / J / L / U / O：旋转视角
鼠标滚轮或界面菜单：调节导航速度
Snap to：跳到数据集里的某个原始相机视角
Snap to closest：跳到离当前视角最近的原始相机
```

#### 训练时实时预览

如果想一边训练一边看效果，不要加 `--disable_viewer`：

```powershell
python train.py -s C:\3D_27\3DGS\data\campus01 -m C:\3D_27\3DGS\output\campus01 --eval -r 2
```

然后另开一个 PowerShell 终端，运行：

```powershell
cd C:\3D_27\3DGS\gaussian-splatting\viewers\bin
.\SIBR_remoteGaussian_app.exe
```

默认情况下，训练脚本和 remote viewer 会通过本机 `localhost:6009` 通信。

如果你只是第一次复现，建议仍然先使用 `--disable_viewer` 把训练跑通。训练完成后，再用 `SIBR_gaussianViewer_app.exe -m ...` 查看模型，更稳定。

## 15. 一套完整命令汇总

下面是当前已准备好的 `tnt_truck` 场景的一套完整命令。

先打开 VSCode 终端，然后执行：

```powershell
conda activate C:\Code\.conda-envs\gaussian_splatting_py310
cd C:\3D_27\3DGS\gaussian-splatting
```

图片已经放在：

```text
C:\3D_27\3DGS\data\tnt_truck\input
```

COLMAP 预处理：

```powershell
python convert.py -s C:\3D_27\3DGS\data\tnt_truck --colmap_executable C:\tools\COLMAP.bat
```

训练：

```powershell
python train.py -s C:\3D_27\3DGS\data\tnt_truck -m C:\3D_27\3DGS\output\tnt_truck --eval -r 2 --disable_viewer
```

渲染：

```powershell
python render.py -m C:\3D_27\3DGS\output\tnt_truck -r 2
```

计算指标：

```powershell
python metrics.py -m C:\3D_27\3DGS\output\tnt_truck
```

用 SIBR Viewer 查看训练完成的模型：

```powershell
cd C:\3D_27\3DGS\gaussian-splatting\viewers\bin
.\SIBR_gaussianViewer_app.exe -m C:\3D_27\3DGS\output\tnt_truck
```

查看渲染结果：

```text
C:\3D_27\3DGS\output\tnt_truck\test\ours_30000\renders
```

## 16. 常见问题

### 问题 1：conda activate 失败

先试：

```powershell
conda env list
```

确认里面有：

```text
C:\Code\.conda-envs\gaussian_splatting_py310
```

然后重新激活：

```powershell
conda activate C:\Code\.conda-envs\gaussian_splatting_py310
```

### 问题 2：COLMAP 失败

常见原因：

```text
图片太少
相邻图片重叠太低
图片模糊
场景纹理太少
动态物体太多
路径或文件名有中文、空格、特殊符号
```

建议先用 50 张左右清晰图片测试。

### 问题 3：显存不够

把训练命令里的：

```powershell
-r 2
```

改成：

```powershell
-r 4
```

### 问题 4：只是想先确认能跑通

不要直接跑满 30000 次。先用：

```powershell
python train.py -s C:\3D_27\3DGS\data\campus01 -m C:\3D_27\3DGS\output\campus01_test --eval -r 4 --iterations 3000 --disable_viewer
```

能跑通后，再跑正式训练。
