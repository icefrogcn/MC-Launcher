# MC-Launcher

用 AI 编写的 PC 端 Minecraft 启动器，界面参考 PCL2。

## 功能

- 启动游戏：选择版本、分配内存、指定 Java、查看运行日志
- 版本管理：安装原版及 Fabric / Forge / NeoForge / Quilt
- 账户管理：离线登录、外置登录（authlib-injector）、微软登录，支持多账户切换
- 资源管理：从 Modrinth 搜索下载 Mod、光影包和资源包，支持启用/禁用与删除
- 界面：浅色/深色主题，后台任务不卡顿

## 运行

需要 Python 3.12+，并安装依赖：

```bash
pip install PySide6 requests minecraft_launcher_lib
python pcl_launcher.py
```

## 打包

```bash
pip install pyinstaller
python build_portable.py
```

生成的便携版在 `release/`，解压后把 `.minecraft` 放到 exe 同级目录即可。

## 说明

- 配置文件、账户信息和打包产物不会随仓库提交
- 微软登录需在设置中填写已获 Mojang 批准的 Client ID 与回调地址
- 外置登录需将 `authlib-injector.jar` 放在程序目录
