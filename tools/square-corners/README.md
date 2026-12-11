# 直角界面：维护包

这个目录是 `square-corners` 分支的维护工具，单独放在 `square-corners-tools` 分支上，方便换电脑时取回。

## 用法

把本目录的五个文件复制到仓库 clone 的同级目录，然后：

```powershell
.\更新到最新上游.ps1 -Run
```

Linux / macOS：

```bash
REPO=/path/to/rustyfiles ./update-from-upstream.sh --run
```

## 里面是什么

| 文件 | 作用 |
| --- | --- |
| `core-square-corners.patch` | 开关本身（7 个文件：theme / settings / settings_view / window / glass / rtl_markdown / i18n_en） |
| `normalize_corners.py` | 把界面里写死的圆角改走 `crate::theme::corner()`，并补中文文案；幂等，`--check` 只检查 |
| `更新到最新上游.ps1` | Windows：拉上游 → 打核心补丁 → 跑脚本 → 提交 |
| `update-from-upstream.sh` | 同上，Linux / macOS |
| `维护手册.md` | 完整说明与冲突处理 |

详细原理见 `维护手册.md`。
