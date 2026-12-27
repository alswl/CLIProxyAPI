> 当前面板已改为 v1.29.2，核对范围与限制见 [当前基线记录](aged-baseline.md)。以下是 v1.29.9 的历史检查，不可直接套用为当前版本审计结论。

# 面板重点静态检查与锁定方案

对象是面板 v1.29.9、源码 commit `98adea3111c90721ad458d7c9b547376e2829b9e`，
不是全面安全认证，也不覆盖新的候选 v1.29.2。v1.29.9 当时未满足旧等待期策略；当前统一要求 GitHub 实际 published_at（UTC）后至少 7 天（168 小时）。本次保留 v1.29.2，以下发现用于指导审查，不能直接作为其他版本的验收结果。

## 结论

所查凭据、存储、网络入口和构建插件中，未找到可确认的自动窃密逻辑。
React、Axios 等公开库无需因为面板维护者规模而被整体禁用。主要信任边界是
项目自写 JavaScript、构建链，以及它持有的高权限管理 Key。

检查没有执行上游 JS、安装生命周期脚本或真实凭据，没有复现攻击或扫描服务。
源码与分发 HTML 分别检查，未自构建，因此尚未证明分发产物等同于所查源码。

## 已确认的行为

1. **管理 Key 的目的地可配置。** 登录允许 API 地址，未带 scheme 时补 http；
   API 客户端将 Key 加到请求 Authorization。当前地址默认来自页面 origin，
   但代码不强制同源或 HTTPS。这是远程管理能力，不是自动外传的证据。
   出处：[connection.ts](https://github.com/router-for-me/Cli-Proxy-API-Management-Center/blob/98adea3111c90721ad458d7c9b547376e2829b9e/src/utils/connection.ts)、
   [client.ts](https://github.com/router-for-me/Cli-Proxy-API-Management-Center/blob/98adea3111c90721ad458d7c9b547376e2829b9e/src/services/api/client.ts#L132)。
2. **记住密码不等于秘密加密存储。** 默认 rememberPassword=false；启用时
   管理 Key 持久化到 localStorage，存储服务明确声明只是可逆混淆，不是安全边界。
   未尝试解码任何真实存储或破解密码机制。
   出处：[useAuthStore.ts](https://github.com/router-for-me/Cli-Proxy-API-Management-Center/blob/98adea3111c90721ad458d7c9b547376e2829b9e/src/stores/useAuthStore.ts#L262)、
   [secureStorage.ts](https://github.com/router-for-me/Cli-Proxy-API-Management-Center/blob/98adea3111c90721ad458d7c9b547376e2829b9e/src/services/storage/secureStorage.ts#L1)。
3. **Key 本身具备很高权限。** 页面可读取配置、导出认证文件、调用后端 API-call
   代理和修改上游配置；不应把管理 Key 视为“只看状态”的凭据。即使 CSP 限制
   connect-src 为同源，恶意脚本仍可能利用允许的后端代理或配置写入外传 token。
   出处：[authFiles.ts](https://github.com/router-for-me/Cli-Proxy-API-Management-Center/blob/98adea3111c90721ad458d7c9b547376e2829b9e/src/services/api/authFiles.ts#L667)、
   [apiCall.ts](https://github.com/router-for-me/Cli-Proxy-API-Management-Center/blob/98adea3111c90721ad458d7c9b547376e2829b9e/src/services/api/apiCall.ts)。
4. **陌生商业上游与公共库不是同一类别。** 面板包含第三方上游预设、推广链接和
   模型发现功能。所查模型发现经用户操作打开，不能把 URL 字符串出现直接认定为
   自动传输 OAuth。家庭 Codex 用途无需这些上游，不应仅因其在 UI 中出现而信任。
5. **前端锁仍有缺口。** 固定源快照的 bun.lock 有 279 条 package 记录，其中
   72 条 integrity 为空；codemirror@6.0.2、crelt@1.0.6 等属于示例。13 个直接运行
   依赖的 integrity 均与其固定版本 npm 元数据匹配，未将其当作逐行审计结果。
   没有发现 Git/HTTP/本地路径形式的非 registry 解析，但未来重建应补齐完整性值。
   出处：[bun.lock](https://github.com/router-for-me/Cli-Proxy-API-Management-Center/blob/98adea3111c90721ad458d7c9b547376e2829b9e/bun.lock#L260)。
6. **较小构建供应商需要具体检查，而非直接否定。** 已核对 vite-plugin-singlefile
   2.3.4 tarball 的 SHA512 与 bun.lock/npm 一致，并静态查看 ESM/CJS 分发代码。
   所查代码负责拼装已有 JS/CSS，未见联网请求或子进程执行；没有执行插件。
   这不能证明整个 Vite/Bun 构建链或发布产物安全。

## 可采用的 lock 组合

| 锁定层 | 做法 | 当前状态与边界 |
| --- | --- | --- |
| 发布基线 | GitHub 实际 published_at（UTC）后至少 7 天（168 小时）的稳定 tag，加固定 commit；紧急安全修复单独 cherry-pick | 年龄与固定提交门槛已加入；当前版本见 supply.lock.json |
| 供应商身份 | 维护 package 名、源码 repo、发布者与用途的审查清单；新增/变更需审查 | 公共 registry 不等于所有包都被认可，规模不等于恶意 |
| 源码与依赖 | 固定源码快照、package.json、完整 bun.lock 与所有传递依赖 integrity | 当前快照的 72 条空值要在未来自构建前处理；本次未补造数据 |
| 构建与产物 | 固定 Bun/Node/Vite/插件、无秘密隔离构建，记录产物与源码关系 | 当前 HTML 仅固定内容并静态入库，尚无可复现构建证明 |
| 浏览器执行与外联 | 按内嵌 script 精确字节设置 CSP SHA256，禁用 eval/远程脚本，connect-src 同源 | 可保留已打包的公共库；尚未实施或验证兼容性，不能照搬旧 tag 的 hash |
| 管理权限 | 不记住 Key；只读/最小权限管理入口，禁止认证导出、任意 relay 和配置改写 | 是约束不可信面板代码的关键，尚未实现；不能仅靠 CSP 替代 |

推荐顺序是先迁移合格 tag 并重新做对应版本检查，再完善供应商与依赖清单、建立
受控构建来源，最后按家庭功能需要设计同源和最小权限管理模式。不要在未验证 UI
兼容性时静默启用严格 CSP，也不要把内容 hash 或可信公共库当作高权限自写 JS 的保证。

## 尚未核实

279 个依赖未逐一审计或核验所有 tarball；尚未验证 npm 签名、浏览器动态行为、
完整源码到产物的一致性或运行时 CSP。静态标签未发现外部资源引用，分发脚本的
词法检索未命中 eval/new Function/sendBeacon/serviceWorker，但不构成全路径无外联证明。
