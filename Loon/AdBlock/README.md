# 基础广告拦截器 · scccroom

2026-12-14 合并版 V1 正式版（2026.12.14.3）。[合并版订阅](https://raw.githubusercontent.com/scccroom/Stash/main/Loon/AdBlock/AdBlock.plugin) 保持原地址。两份独立测试版保持原版本。

本次发布沿用上一个合并版的 293 条规则和图标，仅更新版本标识及说明。需要排查时可对照[发布前的固定版本](https://github.com/scccroom/Stash/blob/a0b8624b85a3d832f6ad060ba1385b64d62daaef/Loon/AdBlock/AdBlock.plugin)。

独立整理的 Loon 纯规则插件，未读取可莉原版正文，无法保证与其等效。仅处理广告平台和 HTTPDNS。无脚本、重写、证书、DNS 配置或外部运行依赖。

## 选择安装方式

- 日常使用仅启用 AdBlock.plugin，含 200 条广告平台规则和 93 条 HTTPDNS 规则。
- 分步测试可用 BlockAdvertisers.plugin 与 BlockHTTPDNS.plugin。两份加起来与合并版完全相同，不与合并版同时启用。
- 先保留原订阅。只停用原广告平台拦截器并启用新的广告平台版，保留原 HTTPDNS。测试淘宝商品链接、视频播放、开屏和微信消息。再等量替换 HTTPDNS，重新打开 App，测试微信、淘宝、银行登录页及 Wi-Fi 与蜂窝切换。其他插件保持不变。
- 如果加载变慢或连接报错，先恢复对应原插件。没有实机验证前不要删除原订阅。部分 App 无法在 HTTPDNS 失败时正常回退。共享 IP 或域名可能出现误拦，规则不保证消除同域信息流广告。
- 合并版与银行金融直连的 221 条 DIRECT 域名规则未发现静态交集。与游民星空 V8 有 39 条同向拦截重合，后者仍有专属重写，建议保留。未测试完整配置的规则优先级。

## 维护

需要 Python 3.10 或更高版本，无第三方包。以下命令均在本目录运行。

1. python check.py 对比三处 GitHub 数据与 upstream.txt。联网失败不会改动已审核规则。只比较 sources.json 中选定文件的相关行，不递归展开新 include。发现变化将输出差异并另存 candidate.txt，未变时忽略旧的候选文件。
2. 逐条核对增删，维护 ads.list 和 httpdns.list。格式为类型、英文逗号、目标。额外排除的域名或单地址 CIDR 放入 exclude.list。排除项会删除覆盖它的整条后缀规则，不会强制流量直连。阿里云和腾讯云官方文档需要人工复核。
3. 审核完成后用本次 candidate.txt 更新 upstream.txt，更新 sources.json 中的提交号及日期版本。合并版更新 version 和 release，独立版更新 split_version。运行 python build.py 重新生成三份插件，再运行 python test.py 检查。测试会核对合并版 [Rule] 段的 SHA-256。若摘要变化，先核对规则差异，确认后再更新 rules_sha256 并重测。在完整仓库中还会检查银行直连域名和 IP 的交集。测试覆盖命中、放行、格式、唯一性及合并一致性。若主动调整了对应目标，需同步复核测试预期。
4. 确认差异并实机验证后再发布。没有自动推送或定时任务。上游原始候选记录包含未启用的规则，不可把 upstream.txt 或列表直接导入 Loon。

## 来源与许可

- https://github.com/v2fly/domain-list-community 选取广告和中国 HTTPDNS 域名，MIT 许可见 MIT.txt。筛除推送、部分统计、宽泛跳转及共享接口，部分匹配收窄。
- https://github.com/VirgilClyne/GetSomeFries 的 ruleset/HTTPDNS.Block.list，VirgilClyne，GPL-3.0。去除整段 IP 和部分加密 DNS 项，仅保留单地址 IP，添加 no-resolve。
- https://github.com/scccroom/Stash 中 Gamersky_AdBlock_Loon.plugin 的通用平台条目。另有手动精选广告 SDK 域名。
- https://help.aliyun.com/zh/document_detail/2868011.html 中国内地启动接入点和 https://cloud.tencent.com/document/product/379/111009 服务地址。未封锁整个 203.107.1.0/24。
- 版本锁定见 sources.json。修改日期为 2026-12-14。合并及修改后的项目按 GPL-3.0-only 提供，见 GPL-3.0.txt。保留各来源许可声明。无担保。
