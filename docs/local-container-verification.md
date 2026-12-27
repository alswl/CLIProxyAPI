# 本地容器验证

此工具验证当前工作树，只使用合成客户端 Key、管理 Key 和模拟上游；不会登录 OAuth、执行面板 JavaScript 或发布镜像。镜像用于验证，不代表通过至少 7 天（168 小时）的 tag 发布门槛。`--revision` 记录被测应用源码版本，调用者必须先核对工作树；Go 和公共 CA 由本机提供，报告记录版本和哈希，不是可复现发布证明。

## 运行

先提供独立 Docker context。macOS 示例：

```sh
colima start --profile cliproxy-verify --activate=false --mount none --ssh-config=false --ssh-agent=false --cpus 2 --memory 4 --disk 20 --vm-type vz
PYTHONDONTWRITEBYTECODE=1 python3 tools/verify_container.py \
  --context colima-cliproxy-verify \
  --go /absolute/path/to/go \
  --revision APPLICATION_COMMIT_SHA \
  --ca-bundle /etc/ssl/cert.pem \
  --report /tmp/cliproxy-container-report.json
colima stop --profile cliproxy-verify
```

工具会执行本机 Go 编译器，模块缺失时可能访问已配置的 Go 模块源。请使用已认可工具链和依赖缓存；不要添加真实配置、凭据或源码安装脚本。Go 交叉编译为 Docker 服务端架构，CGO=0、GOTOOLCHAIN=local、模块只读。两个镜像均从 scratch 构建，Docker build 网络关闭，没有基础镜像或 apt 下载。

容器使用内部网络、非 root、只读根文件系统、内存/PID 限制、移除 capabilities，不挂载宿主目录。Docker 29 不发布内部网络端口，因此测试通过 docker exec 的字节转发访问服务；本地监听仅绑定 127.0.0.1，应用没有外部路由。模拟上游拒绝并计数非预期请求。该计数仅证明测试窗口中的观测，不能证明未来不会尝试外联。

验证启动/健康、客户端和管理鉴权、默认关闭面板、显式启用后面板字节与 supply.lock 匹配、四条动态供应路由返回 410、Responses 普通和真实增量流式转发、8 MiB 请求限制、容器隔离及远程模型目录拒绝启动。流式测试必须在模拟上游收到完成许可之前读到首个增量，避免把缓冲后的完整响应误判为流式。

工具最后清理容器、网络和转发监听，保留两个本地镜像与 JSON 报告。中途强制终止时应手动检查清理。不要推送镜像或用于真实网关部署。

## 2026-12-27 本地结果

被测应用提交 `0de2e58b76ad9c520a82d6e99ee9f47a42558a0c`；本机 Go 1.26.11，Linux arm64，Docker 29.5.2。21 项检查全部通过，模拟上游收到 2 个预期请求、0 个非预期请求。检查明细见 [JSON 报告](local-container-verification.json)；不把测试支持代码的后续提交冒充被测版本。

远程模型目录配置被拒绝、服务不启动，实际退出码为 1；诊断写入 stderr。测试脚本同时读取 stdout/stderr，避免将日志捕获遗漏误判为应用错误。

尚未验证真实 OAuth 获取/刷新、浏览器面板行为、生产 TLS/反向代理、amd64 或完整发布工作流。此处为旧提交的历史验证记录；当前选定版本、168 小时门槛及验证结果以 aged-baseline.md 和 supply.lock.json 为准。
