# 外部 3DGS 项目本机适配补丁

本目录保存外部开源项目在 Win11 + RTX4060 Laptop 上跑通时需要的补丁。

## Mip-Splatting

源码仓库：

```text
https://github.com/autonomousvision/mip-splatting
```

补丁：

```text
C:\3D_27\patches\mip_splatting_win4060.patch
```

用途：

1. 修正 COLMAP 4.1 参数名。
2. 支持读取根目录 `split_test.txt` 固定划分。
3. 为 Windows + CUDA 12.4 + VS2026 编译加入 `-allow-unsupported-compiler`。

## Scaffold-GS

源码仓库：

```text
https://github.com/city-super/Scaffold-GS
```

补丁：

```text
C:\3D_27\patches\scaffold_gs_win4060.patch
```

用途：

1. 修正 COLMAP 4.1 参数名。
2. 支持读取根目录 `split_test.txt` 固定划分。
3. 修正 Windows 下 GPU 查询和路径命名问题。
4. 修正当前环境下 checkpoint 保存字段不匹配问题。
5. 为 Windows + CUDA 12.4 + VS2026 编译加入 `-allow-unsupported-compiler`。

