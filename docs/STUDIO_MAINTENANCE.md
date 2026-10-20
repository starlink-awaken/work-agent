# Studio维护入口与配置值

本页描述源码合同，不代表这份checkout已部署或服务已切换。实际运行依据固定release、已安装plist与现场回执；更新源码不会自动替换backend或health。

## 端口与覆盖

`config/studio.json`是默认声明，loopback端口为8000。`studio_config.py`只读该声明，不创建注册表或探测服务。缺失/非法声明明确失败，不退回历史18080。

| 入口 | 已有配置 | 显式覆盖 / fresh |
|---|---|---|
|configure-omlx.py|保留已有有效server.port、原CORS；其它原管理字段仍按原脚本职责配置|`--port N`才改已有端口；fresh缺端口取声明，fresh CORS用所选端口|
|install-backend.py|保留能明确解析的现有`--port`和整个Env；默认GUI域不变|`--port N`覆盖端口；fresh取声明；未知argv端口拒绝，不能猜测|
|install-monitor.py|health保留固定release argv、所有Env/session键及实际加载域|`--health-url`覆盖唯一URL Env键；缺值才由声明生成|
|health.py|运行时`WORK_AGENT_BACKEND_HEALTH_URL`优先|缺Env时读自身release中的声明；仅规范loopback/v1/models URL|
|verify-node.py|不读取认证配置猜端口|默认声明；`--base-url http://127.0.0.1:N`显式覆盖。仍是物理合成推理检查，不能当网关准入|

已有自定义端口与声明不一致不会自动级联修改其它组件；需操作者确认显式参数和维护窗口。修改配置声明不是backend替换指令。`configure-omlx.py`依然管理原有模型/内存等字段，不能为了改端口无审查重跑；已有CORS不因端口参数扩展。

## 已安装monitor维护

```sh
python3 -B ops/studio/install-monitor.py --only health
```

只处理health，不读取/写入snapshot或backend作业。已有合法health的argv仍指向原固定release，不跟随当前`__file__`。语义无差异且已加载时，零应用文件写入、零bootout/bootstrap、无新备份；读文件/launchctl本身可能有系统元数据/日志，不称系统绝对零写入。

真正有数据差异必须先审查并显式`--replace`。`--replace`不授权换release或迁域。当前在user域的Background health保持user；已有GUI配置保持GUI。跨域同label已加载或两域同时加载会在pending/备份写入前拒绝；不自动迁域或清除reservation。`print`仅明确113且精确label缺席才算不存在，其它错误拒绝。

已有plist但未加载时要求单独恢复，不把“配置没变”偷换为自动重启。回退只在已观察文件identity/SHA未变时重新调度；源漂移、未知状态或失败bootstrap后job已出现，报告`ROLLBACK_NOT_COMPLETE`，保留诊断，不报告已恢复。重复读取不是跨进程CAS；观察的直接文件也不等于整个Python导入图或全部执行环境。

## fresh monitor来源

fresh没有原plist时必须显式指定：

```sh
python3 -B ops/studio/install-monitor.py --only health \
  --script-root "$HOME/.local/share/work-agent/releases/<reviewed-sha>/ops/studio" \
  --reviewed-source-manifest /path/to/reviewed-health-source.json
```

路径须位于固定release下，不能是checkout或任意`releases/foo`。manifest是caller已审核的release相对路径到SHA256的JSON对象，health至少包含：

- `ops/studio/health.py`
- `ops/studio/studio_config.py`
- `config/studio.json`

工具核对这些字节并输出实际source digests，不能从目录名、manifest文件名或摘要推导治理批准。manifest获取/审阅、release分发及部署另行完成；不会自动创建release。fresh health用user/当前UID、Background与900秒；fresh snapshot仍GUI，必须被选择且有snapshot源码pin。health的fresh声明必须来自同一受审release。已有维护不会借`--script-root`换release。

## 仅维护工作台入口

```sh
python3 -B ops/studio/configure-workstation.py --apply --mode model-entry
```

仅处理原位置`Desktop/Studio工作台/本地模型管理.webloc`，默认URL由声明生成8000/admin；可显式`--port`。不执行uv安装、git/defaults、Docker或其它工作站配置。已有模式600/644原样保留；fresh仍600；现有已知URL无差异不写文件/备份。未知URL/额外键/类型/owner/权限/符号链接异常前置拒改，不覆盖用户自定义入口。变更保留私有备份并在替换前重复identity/SHA检查。

根Desktop的`Studio模型管理.webloc`是另一个有意的入口；不由此脚本另建、改名、迁移或统一模式。其已独立修复为8000/mode644，工作台入口历史为18080/mode600；两者的现场事实各按原回执保留。

## 验证边界

标准库测试使用真实临时文件、受控launchctl边界；不调用真实macOS任务、HTTP、模型或生产配置。运行：

```sh
python3 -B -m unittest discover -s tests -p test_studio_maintenance.py -v
python3 -B scripts/project_check.py
```

源码与fixture通过不继承既有安装的自然900秒周期证据。root部署新pin后，须新鲜读回argv/Env/域/plist摘要、无双加载、backend不变与新的health时间，再观察无人为触发的900秒窗口。HTTP200不证明推理、AF/omlxc链或业务成功；跨登录/重启恢复仍需单独真实验收。
