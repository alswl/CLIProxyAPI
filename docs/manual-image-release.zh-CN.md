# 手动发布 GHCR 镜像

`.github/workflows/release.yaml` 只接受 `workflow_dispatch`，push、PR、tag、定时任务不会触发它。默认 `publish_image=false` 只上传 amd64/arm64 二进制归档；显式勾选后才推送 GHCR。此修改没有触发发布。

## 前提和步骤

1. 先让 backend/panel 基线满足 `release-policy.json` 的至少 7 天（168 小时）规则，以 GitHub 实际 published_at（UTC）为准，并完成必要安全回补审查；当前选定 v8.1.32/v1.29.2 已通过年龄检查。不要删除门槛来试发。
2. 审查并合并工作流到 fork 默认分支，仓库需要启用 Actions，允许工作流使用声明的 Packages 和 attestations 权限。以已审查合并的提交为发布来源。
3. GitHub → Actions → `local-supply-release` → Run workflow，选择已审查分支或固定 fork tag，勾选 `publish_image`，首次填写 `fork_revision=1`，以后同基线发布按 2、3 递增。核对运行记录中解析出的完整提交 SHA。
4. 等待 prepare、build、publish-image 的两个架构和 publish-index 全部成功。在运行摘要复制完整 digest，核对来源证明后用于部署。GHCR 包的可见性在 Packages 中单独管理；不要假定仓库公开就意味着首次发布的包也公开。

也可以在上述前提完成后手动调用（此处示例未执行）：

```sh
gh workflow run release.yaml --repo alswl/CLIProxyAPI \
  --ref build/astra-seven-day-20261227 -f publish_image=true -f fork_revision=1
```

## 产物与证明

- 二进制：同一 run 的 `local-supply-linux-amd64` / `local-supply-linux-arm64` artifacts，包括压缩包和 SHA256 清单。
- 架构镜像：`ghcr.io/alswl/cliproxyapi:sha-<完整提交SHA>-amd64` 和 `…-arm64`。
- 多架构镜像：`ghcr.io/alswl/cliproxyapi:8.1.32-alswl.1`（上游基线 + fork 修订）和 `sha-<完整提交SHA>` 指向同一个索引；部署应使用 `ghcr.io/alswl/cliproxyapi@sha256:<索引digest>`。没有 latest 标签；即使有可读标签，digest 仍是内容锁。版本号从 supply.lock.json 生成，同时写入二进制版本、归档名和 OCI version label；backend/panel/Go 版本另有 labels。
- `actions/attest-build-provenance` 为最终索引生成绑定仓库/工作流/提交的来源证明。可以使用 `gh attestation verify oci://ghcr.io/alswl/cliproxyapi@sha256:<索引digest> --repo alswl/CLIProxyAPI` 核验，并核对预期源码提交。证明说明构建来源，不保证源码安全。
- 中途失败时可能已经上传架构镜像或最终索引；必须要求整个工作流成功且核验通过，不能把 registry 中出现的 tag 当作合格发布。不要依靠缺少证明时自动回退。

## 构建边界

编译 job 沿用锁定 Go 1.26.12 和模块校验。发布 job 从同一 run 下载归档并检查 SHA256，使用单独的 `Dockerfile.release`，只向很小的构建上下文复制二进制、项目许可和配置模板，不复制仓库、测试 fixtures 或凭据。两种架构都不运行目标程序，不需要 QEMU。

运行基础镜像使用 Google Distroless `static-debian13:nonroot`，固定 OCI 索引 digest `sha256:8ce6dd87e9823c5b48dcfb2c8604714ccb351ce59607327bcc4957448da279b5`，包含公共 CA 和基础系统许可。源码清单记录索引和两个平台 manifest，Dockerfile 本身也进入内容锁。没有 apt/npm、镜像内编译或运行时资源下载。网络在 Dockerfile 执行阶段关闭；构建器仍需连接 GCR 拉取固定基础层，以及 GHCR 上传产物。

基础镜像来自 Google 的公开 Distroless 项目，已独立核对 registry 索引原始字节 SHA256。**本次未验证该基础镜像的上游 cosign 签名**，也没有声称对基础层逐文件审计。可按 [Distroless 官方说明](https://github.com/GoogleContainerTools/distroless#how-do-i-verify-distroless-images) 核验签名；更新 digest 需要重新审查并更新内容锁，不能只改可变 tag。

所有直接 Actions 引用固定完整 SHA；来源证明 Action 的 composite 内部两个引用也已检查为固定 SHA。没有额外的可变 BuildKit 容器镜像：打包使用 GitHub runner 已有 default builder。GitHub 托管 runner 与其 Docker/Buildx 版本仍是构建环境依赖，完整位级可复现构建尚未建立。没有新增自动触发事件，也没有更改 Git 忽略规则。

生产镜像为 UID/GID 65532，默认从 `/config/config.yaml` 读取配置，工作目录 `/state`。不会自动启用测试配置。部署时显式提供配置和可写认证目录，配置绝对路径 `oauth.auth-dir`，目录归属须匹配 UID；可按既有网关架构使用只读根文件系统、最小挂载和资源限制。镜像本身不会强制 Docker 运行时的只读/网络策略。

## 验证状态

工作流 YAML、各 run 块 bash 语法、固定 Actions SHA、静态内容锁和既有 16 项离线单测已检查。新增生产 Dockerfile 的本地 amd64/arm64 组装检查及 arm64 `--help` 检查均通过，见 [组装报告](production-image-assembly.json)；检查使用本机 Go 1.26.11，不等于正式 Go 1.26.12 发布流程已执行。此前 21 项隔离容器行为检查见 [本地验证报告](local-container-verification.md)，未将该结果冒充本次 GHCR 流程的 CI。

GitHub 端实际推送、manifest 合并和 attestation 尚未运行；它们需要通过实际手动发布验证。本次没有使用真实 OAuth、没有推送镜像、没有部署。

## 发布修订与防覆盖

`fork_revision` 必须为正整数且无前导零；例如当前基线生成 `8.1.32-alswl.1`，同基线后续修改或重新发布使用 `.2`。更换上游基线后从该基线的 `.1` 开始。

工作流对整个仓库串行执行，避免不同分支同时使用相同发布名。prepare 在构建前在线核对 GitHub published_at、稳定版标志和固定 tag commit，再检查 GHCR 标签，最终 provenance 成功后再次检查；仅明确 HTTP 404 视为标签尚不存在。已有标签、401/403/429/5xx、网络失败和重定向都阻断发布，不能把无权限或网络错误当成“未发布”。手动登录其他工具写 registry 不受该 CI 并发组约束；这不是 registry 服务端的原子创建/不可变标签保证，因此部署仍锁 digest。

正式可读别名在来源证明成功之后才创建，直接指向本次完整 SHA 索引，随后检查两个名字解析到相同 digest。已有发布号即使内容相同也不复用。半途失败可能留有 SHA/架构标签；已占用的可读发布号也需人工核对，不能覆盖来补救。
