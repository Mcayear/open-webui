# 本地修复与功能维护详情

本文件保存 [AGENTS.md](../AGENTS.md) 中各项本地修复和功能的实现位置、上游核对依据、验证场景及清理条件。合并上游前须逐项核对；日常修改涉及对应功能或文件时，阅读相关条目。新增或调整实现时，同时更新本文件和 AGENTS.md 的简要索引。

以下历史验证结果仅适用于所注明的版本、日期和场景，不代表后续上游版本的状态。

## 构建约定：保留生产错误日志

前端生产构建保留 `console.error`，以便排查浏览器中的初始化和模块加载错误；继续移除 `console.log`、`console.debug`。实现位于 `vite.config.ts` 的 Terser `compress.drop_console`，仅移除 `log`、`debug`，`ENV=dev` 时保留日志。2026-11-04 实际检查 v0.13.0 合并产物，发现原 `esbuild.pure` 会留下返回值被使用、作为回调返回值等位置的 7 处 `console.log`，因此替换为选择性删除，新增直接开发依赖 `terser`。`scripts/verify-production-logs.mjs` 用 TypeScript AST 检查 `build/_app/immutable` 的全部 JS（包括 worker），要求保留错误调用且没有普通和调试调用；前端 CI 在生产构建后执行此检查。调整构建配置或合并上游时须验证实际产物，不能仅检查配置字符串。此项属于仓库构建约定。

2026-11-09 合并 `v0.13.3` 后重新执行生产构建与产物检查：保留 676 处 `console.error`，`console.log`、`console.debug` 均为 0；上游新增的 PDF.js WASM 复制配置已保留。

2026-11-18 合并 `v0.13.4` 后以 Node.js 22.23.5 重新构建并检查实际产物：`console.error` 为 684 处，`console.log`、`console.debug` 均为 0。保留上游 Chart.js / DOMPurify 静态资源及许可证复制，并采用上游带哈希的后端 Docker 依赖锁文件。

2026-11-26 合并 `v0.13.5` 后以 Node.js 22 重新构建并检查实际产物：`console.error` 为 689 处，`console.log`、`console.debug` 均为 0。

2026-12-08 合并 `v0.14.0` 后，以 Node.js 22.23.5 构建并检查实际产物：`console.error` 为 702 处，`console.log`、`console.debug` 均为 0。采用上游第三方许可证产物，并改用上游 Dockerfile 的 `NODE_OPTIONS` 构建参数，删除旧临时 Dockerfile 注入。

2026-12-30 合并 v0.14.3 并检查生产构建，保留 715 处 console.error，console.log 与 console.debug 均为 0。

当前基准为上游 `v0.14.3`（`dd63cdd5e`），以下条目全部于 2026-12-30 重新核对。详见 [v0.14.3 合并记录](upstream-v0.14.3-merge.md)。此前取舍见 [v0.14.0 合并记录](upstream-v0.14.0-merge.md)、[v0.13.5 合并记录](upstream-v0.13.5-merge.md)、 [v0.13.4 合并记录](upstream-v0.13.4-merge.md)、 [v0.13.3 合并记录](upstream-v0.13.3-merge.md)、[v0.13.0 合并记录](upstream-v0.13.0-merge.md)、[v0.12.5 合并记录](upstream-v0.12.5-merge.md) 和 [v0.12.4 合并记录](upstream-v0.12.4-merge.md)。不能据此认定之后的上游版本仍有问题，下次合并必须重新验证。

<a id="mineru-images"></a>

## 1. MinerU 图片保留、内部文件存储与检索视觉输入

- **v0.14.3 复核（2026-12-30）**：原始加载器 11 项中 5 项通过，云端 ZIP（含分页和 Tasks）、4.x Markdown、HTML 和纯图片场景共 6 项失败。原始入库与检索缺少图片转换和附加，五类读取权限已满足。沿用上游 Document、权限和文件大小检查，保留图片补丁。合并版 11 项及小图存储、视觉开关、去重、权限、系统上下文与段落引用检查通过。
- **v0.14.0 复核（2026-12-08）**：原始加载器 11 项回归中 5 项通过、6 项失败，云端 ZIP、Tasks ZIP 和 4.x 内嵌图片仍未覆盖；原始入库和检索路径仍缺少图片接入。保留图片补丁，采用上游降低日志级别、段落引用与检索环境变量重命名；合并版 11 项及实际小图片入库、视觉开关、去重和五类权限检查均通过。检索上下文使用新的 `RETRIEVAL_SYSTEM_CONTEXT`，系统和用户上下文分支均保留最终图片附加。
- **v0.13.5 复核（2026-11-26）**：原始加载器 11 项回归中 5 项通过、6 项失败，仍丢失云端 ZIP、4.1 Tasks ZIP、4.x 内嵌图片。采用上游新增分页及页码元数据，保留图片补丁，并新增真实 ZIP 分页图片回归；合并版 11 项通过。原始入库/检索视觉接入仍缺失，五类图片权限边界通过；适配上游稳定引用编号参数后，合并版实际图片链路全部通过。
- **v0.13.4 复核**：2026-11-18 在原始加载器上运行全部 10 项回归，5 项通过，云端 ZIP、4.1 Tasks ZIP、4.x Markdown/HTML 和纯图片文档的 5 项失败。实际入库与检索接入仍缺失；原始图片读取函数的五类权限边界通过。保留图片补丁及专属接入，采用上游其余检索和消息处理改动。合并版 10 项加载器测试、实际入库/检索块的小图片内部存储、视觉开关、重复来源和已有附件去重及五类权限检查均通过。
- **问题与上游状态**：2026-11-09 对原始 `v0.13.3` 重新运行原有 9 项加载器测试，云端 ZIP、4.x Markdown/HTML 内嵌图片及纯图片文档的 4 项仍失败（2 个断言失败、2 个错误）；实际 `index_file` 仍无入库图片转换，检索消息也无图片接入。上游新增 MinerU 4.1 Tasks API，本地 ZIP 图片内联会被该路径复用。隔离执行原始权限读取函数时，所有者、管理员、显式授权、未授权和匿名边界均通过。保留图片补丁，沿用上游 API、认证和文件权限实现。
- **本地行为**：云端 ZIP 图片在清理前转成 data URI；4.x Markdown 内嵌图片保留，HTML 内嵌图片转换成 Markdown；入库时把图片保存为内部文件并替换引用，小图片同样保存；检索命中图片时按用户权限读取，去重后附加到支持视觉的模型输入。
- **实现位置**：`backend/open_webui/retrieval/loaders/mineru.py` 的 `_inline_zip_images`、`_MinerUImageParser`、`_preserve_v1_image`；`backend/open_webui/routers/retrieval.py` 的图片入库接入；`backend/open_webui/utils/files.py` 的 `min_replacement_url_length` 参数；`backend/open_webui/utils/middleware.py` 的 `extract_source_images`、`add_images_to_last_user_message` 及 `apply_source_context_to_messages`、`process_chat_payload` 中的图片接入。
- **验证**：`python -m unittest discover -s tests -p test_mineru_images.py -v`，依赖 `requests`、`fastapi`、`pydantic`。覆盖云端 ZIP 相对路径及 URL 编码、4.x Markdown/HTML 内嵌图片、纯图片文档、4.1 Tasks API 的 ZIP 图片及外部存储密钥边界，以及 3.x 兼容、超时和 Markdown 大小限制。2026-11-09 合并版 10 项加载器测试通过；新增用例执行实际 4.1 路由、ZIP 下载与图片内联，确认外部上传/下载不带 MinerU API 密钥。另在隔离存储边界执行实际 `index_file` 图片转换块、检索消息接入块及图片读取函数：小图片成为 `/api/v1/files/.../content` 引用，有权限的视觉模型收到去重图片，关闭视觉能力时不读取图片，五类权限检查生效；其他调用者的默认转换长度阈值不变。此前 2026-10-17 和 2026-10-26 的同类隔离验证也通过。
- **清理条件**：上游分别覆盖云端图片、4.x 内嵌图片、内部文件存储、检索视觉传递后，按实际覆盖范围移除对应补丁及专属接入。保留目标上游的 MinerU API 实现、错误处理和大小限制。移除自定义文件转换参数前检查所有调用点，清理专属测试及 `.github/workflows/backend.yaml` 中不再适用的测试接入，并保留其余回归验证。

<a id="markdown-strong"></a>

## 2. Markdown 加粗闭合兼容

- **v0.14.3 复核（2026-12-30）**：在 Marked 18.4.1 与实际消息扩展（含 emptyTaskExtension）下，原始 35 项有 17 项失败，直接沿用旧扩展仍有 7 项失败。保留上游空任务框处理。通过 emStrongMask 仅调整最后一个候选闭合符前的空白掩码，使分词器能处理尾随空格，源文和偏移保持不变。合并版 35 项通过，含嵌套加粗和流式补齐。
- **v0.14.0 复核（2026-12-08）**：以原始消息组件完整注册（含本版 ruby 扩展）、`breaks: true` 和锁定 Marked 9.1.6 验证 35 个场景，17 项失败、18 项通过；合并版完整配置 35 项通过。继续保留 relaxedStrong，采用上游 ruby、远程内容过滤和流式渲染改动。
- **v0.13.5 复核（2026-11-26）**：原始消息组件完整 Marked 配置的 35 个场景仍有 17 项失败，合并版全部通过。采用上游 machineSkills 提及扩展调整，保留 relaxedStrong 及注册；Marked 锁定版本仍为 9.1.6。
- **v0.13.4 复核**：使用原始消息组件的全部实际扩展（含本次更新的脚注和 KaTeX 扩展）、`breaks: true` 和锁定的 Marked 9.1.6 运行 35 项场景，17 项失败、18 项通过；合并版完整配置下 35 项均通过。继续保留扩展和注册。
- **v0.13.3 复核**：目标消息组件仍使用 Marked 9.1.6 与 `breaks: true`，原始实现对 `**中文。**测试` 和 `**English. **Test` 仍输出原始星号；合并版 35 项扩展测试通过。保留扩展和注册。
- **问题与上游状态**：2026-11-04 使用原始 `v0.13.0` 消息组件的全部 Marked 扩展、`breaks: true` 配置和锁定的 Marked 9.1.6 验证 35 个场景，17 个仍未通过。中文标点或尾随空格后的 `**`（例如 `**中文。**测试`、`**English. **Test`）仍不能按预期加粗；保留本地扩展及注册。合并版相同实际渲染配置的 35 项均通过。
- **本地行为**：通过 `relaxedStrong` 扩展补充上述加粗场景，并优先保留 Marked 的标准解析；代码、链接、HTML 属性和转义中的星号不应错误地闭合加粗。
- **实现位置**：`src/lib/utils/marked/strong-extension.ts`；`src/lib/components/chat/Messages/Markdown.svelte` 中的导入和 `marked.use(relaxedStrong)` 注册。
- **验证**：`npm run test:frontend -- --run src/lib/utils/marked/strong-extension.test.ts`。核对中英文标点、尾随空格、紧邻后续文字、多段加粗、内部斜体/代码，以及代码块、链接、HTML、转义、三重星号、未闭合片段和流式补齐后的渲染。验证上游时应移除本地扩展注册，使用目标上游实际的 Markdown 渲染路径和依赖版本。
- **清理条件**：上游原始消息渲染覆盖上述行为后，移除 `strong-extension.ts`、组件中的专属导入和注册；清理依赖旧扩展的测试，必要的行为回归测试改为验证上游渲染实现。

<a id="responses-reasoning"></a>

## 3. Responses API 推理努力参数转换

- **v0.14.3 复核（2026-12-30）**：原始转换函数 8 项中 7 项未通过。通过实际 get_model_info 调用点注入模型参数，原始路由 6 个 Responses 场景均错误保留顶层字段，6 个 Chat Completions 对照通过。保留转换与原生配置优先级，采用上游模型查找路径。合并版 8 项函数和 12 项路由场景均通过。
- **v0.14.0 复核（2026-12-08）**：原始函数 8 项中仍有 7 项不通过；实际普通提供商路由的 12 个场景中，6 个 Responses 场景仍错误发送顶层努力值。保留映射及原生优先级，合并版 8 项函数与 12 项实际路由场景全部通过；采用上游连接复用等路由改动。
- **v0.13.5 复核（2026-11-26）**：原始转换函数 8 项中 7 项不通过，实际普通提供商路由的 12 个场景仍有 6 个 Responses 场景发送顶层努力值；合并版全部通过。保留映射与原生优先级，采用上游 developer 系统消息、推理条目回放、AWS 签名和审计改动。
- **v0.13.4 复核**：原始转换函数的 8 项回归中仍有 7 项不通过（包含子场景缺少 `reasoning` 的错误）；实际路由到隔离提供商的 12 个场景中，6 个 Responses 场景仍发送顶层努力值，6 个 Chat Completions 对照通过。合并版 8 项函数测试与 12 个路由场景全部通过。保留映射及原生优先级，采用上游 Tether 路由与响应清理改动；本次验证普通提供商路径，未调用真实模型或 Tether。
- **v0.13.3 复核**：在原始目标的实际转换函数上运行 8 项回归，7 项失败；从模型高级配置经实际路由至隔离提供商边界的 12 项场景中，原始上游 6 个 Responses 场景仍发送顶层 `reasoning_effort`，6 个 Chat Completions 对照通过。合并版转换函数 8 项和路由 12 项均通过，保留映射及原生选项优先级。
- **问题与上游状态**：2026-11-04 对原始 `v0.13.0` 实际路由进行提供商边界隔离验证，从模型高级配置传入推理努力后，流式/非流式与原生 reasoning 选项组合的 6 个 Responses 场景仍发送顶层 `reasoning_effort`；6 个 Chat Completions 对照场景正常。保留本地映射，合并版全部 12 个路由场景通过。上游新增的 Responses 用量、拒绝及结束原因处理完整保留。兼容服务会拒绝该顶层字段；2026-10-16 对 `v0.12.2` 的真实请求曾返回 HTTP 400。
- **本地行为**：仅在 Chat Completions 转 Responses 时移除顶层 `reasoning_effort`，把非空值映射到 `reasoning.effort`；保留 `reasoning.summary` 等原生选项，已显式配置的原生 `reasoning.effort` 优先；未设置时不添加推理配置。Chat Completions 接口继续使用顶层字段，不限制模型名或努力值。
- **实现位置**：`backend/open_webui/routers/openai.py` 的 `convert_to_responses_payload` 中推理努力转换代码。
- **验证**：`python -m unittest discover -s tests -p test_openai_responses.py -v`，仅需 Python 标准库。8 项测试覆盖流式/非流式请求、自定义努力值、原生选项保留与优先级、空值和 Chat Completions 兼容。2026-10-16 实测修复后两种请求均返回 HTTP 200 并完成，返回的 `reasoning.effort` 均为 `xhigh`。2026-10-17 合并后，8 项测试在 Python 3.11/3.12 均通过；从模型高级配置经实际路由到最终提供商请求的 12 个隔离场景均通过，覆盖 Responses/Chat Completions、流式/非流式、原生 summary 保留和原生 effort 优先。本次未重复调用真实模型服务。升级时仍须验证从模型高级配置到最终 Responses 请求的实际路径；不要将 API 密钥写入文档或测试。 2026-10-26 在合并后的实际路由上重验上述 12 个隔离场景，全部通过，未调用真实模型服务。
- **清理条件**：目标上游已把高级配置中的推理努力正确传递为 Responses 原生参数，且上述场景通过后，移除本地映射代码，保留上游转换实现；同步调整只依赖旧函数或旧路径的测试，避免重复转换或覆盖原生配置。

<a id="shared-chat-scroll"></a>

## 4. 分享聊天页面延迟补滚中断（上游已覆盖初始化）

- **v0.14.3 复核（2026-12-30）**：执行原始动画帧回调，首帧后上滚到 100 又被拉回 1000，容器未同步 autoScroll。保留事件同步和两帧检查，沿用上游初始化。合并版停在 100。
- **v0.14.0 复核（2026-12-08）**：执行实际动画帧函数，首帧后上滚到 100，原始实现仍拉回 1000，合并版保持 100；原始分享容器仍不同步 autoScroll。保留滚动事件和两帧检查，采用上游其余分享页和消息渲染变更。
- **v0.13.5 复核（2026-11-26）**：实际动画帧对照仍为原始上滚到 100 后被拉回 1000、合并版保持 100；原始分享容器仍不更新 autoScroll。保留两帧检查和滚动事件，采用目标上游初始化与其余分享页调整。
- **v0.13.4 复核**：直接执行原始/合并版实际 `scrollToBottom`，首帧后用户上滚到 100，原始版剩余帧拉回 1000，合并版保持 100；原始分享容器仍无滚动状态同步。保留事件绑定和两帧检查；采用上游 `loadAndScroll`、新的写权限及加载早期消息时的滚动定位实现。
- **v0.13.3 复核**：直接执行原始/合并版消息组件的实际 `scrollToBottom`，首帧后上滚到 100 并运行剩余动画帧，原始版回到底部 1000，合并版保持 100；原始分享容器仍无滚动事件同步。继续保留事件绑定和两帧中断检查，初始化继续采用上游。
- **问题与上游状态**：上游 `v0.12.4` 已将分享聊天初始化提取为 `loadAndScroll`，此前原始路由与消息组件的隔离浏览器验证确认初始化只请求 1 次，加载早期消息、切换页面和消息链接定位可用；已采用上游初始化并删除本地 `initializeSharedChat`。2026-11-04 验证原始 `v0.13.0` 的实际滚动函数：首帧后将用户位置设为 100，上游后续帧置底到 1000，分享容器仍未同步 `autoScroll`；合并版执行实际滚动处理并绑定状态后保持 100。因此继续保留滚动事件与两帧中断检查。
- **本地行为**：滚动容器同步更新 `autoScroll`，用户向上滚动后停止延迟补滚和自动置底；分享聊天初始化沿用上游。
- **实现位置**：`src/routes/s/[id]/+page.svelte` 的滚动处理；`src/lib/components/chat/Messages.svelte` 的延迟补滚检查。
- **验证**：2026-10-26 用原始/合并后的实际分享路由和消息组件编译隔离浏览器用例，两者初始化均只请求 1 次；向上滚动稳定，加载早期消息、页面切换和消息链接定位均通过，无运行时异常。直接执行实际 `scrollToBottom` 函数并控制动画帧，首帧后向上滚动，原始实现再次置底，合并版保持用户位置。`npm run build`、39 项前端单元测试及相关 Prettier 检查通过；完整 `npm run check` 的基线对比见合并记录。
- **清理条件**：上游在原始分享页和消息组件覆盖用户滚动中断延迟补滚后，移除剩余本地滚动事件和补滚检查，保留必要行为回归验证。初始化已采用 `v0.12.4` 上游实现，不再维护本地初始化函数。

<a id="subagent-images"></a>

## 5. Sub-agent 转发当前请求中尚未持久化的图片附件

- **v0.14.3 复核（2026-12-30）**：原始 delegate 9 项中仅当前请求未持久化的图片失败。保留两行候选补充，沿用归属、历史查找、去重与转发。按上游新增音视频能力和媒体元数据适配回放测试，合并版 9 项均通过。
- **v0.14.0 复核（2026-12-08）**：上游将任务接口改为 `create_run` / `run_id`，历史图片仅允许来自请求用户本人。按真实接口和消息用户归属适配测试，并增加跨用户拒绝用例；原始 9 项中 8 项通过，仅当前请求未持久化图片失败，合并版 9 项和实际视觉回放全部通过。仅保留两行当前附件候选补充，上游用户归属检查完整保留。
- **v0.13.5 复核（2026-11-26）**：上游取消 background 位置参数、改为按聊天与自动化状态决定模式，并新增 machine 上下文、Socket 通知和结果中的子聊天 ID。适配这些实际接口后的 8 项原始回归仅当前请求未持久化图片失败；合并版 8 项及视觉回放通过。保留两行附件候选补充，测试通过上游自动化前台路径隔离持久化、Socket 和模型 IO。
- **v0.13.4 复核**：原始 `delegate` 的 8 项实际函数测试中 7 项通过，仅当前请求未持久化图片失败；合并版 8 项及图片回放通过。上游本次的 agent 图片修复没有覆盖该候选查找路径，仍只保留两行补充；采用上游排队消息、Tether 和浏览器问题转发改动。
- **v0.13.3 复核**：在原始 `delegate` 上运行 8 项实际函数回归，只有当前请求未持久化图片失败；合并版 8 项通过。上游新增的工具批准提示清理和客户端地址调整已保留，本地仍仅补充当前消息附件候选。
- **问题与上游状态**：2026-11-04 验证原始 `v0.13.0` 的实际 `delegate`：8 项回归中 7 项通过，仅存在于 `metadata.user_message.files`、尚未持久化的图片仍返回 `file_ids not attached or unavailable: image-1`。保留当前请求附件的两行补充；当前/历史持久化附件查找、去重和转发沿用上游，同时保留 v0.13.0 新增的子代理模型选择和限额语义。合并版 8 项通过，包含子聊天持久化后通过实际消息回放块进入视觉输入。
- **本地行为与实现位置**：`backend/open_webui/utils/subagents.py` 的 `delegate` 仅比目标上游增加两行：读取当前 `user_message`，将其中附件加入上游候选列表。匹配、去重、历史图片查找和转发完全沿用上游；已删除本地 `_file_reference_values`、`_get_attached_files`、`_select_requested_files`。图片保存在子聊天及 `user_message.files`，内部完成请求顶层 `files` 仅含非图片附件；既有消息加载流程将用户消息中的图片转成视觉输入。
- **验证**：`python -m unittest discover -s tests -p test_subagents_files.py -v`、Python 编译和 `git diff --check`。8 项测试执行实际 `delegate`，覆盖请求中未持久化图片、已持久化当前图片、通过 MIME 识别的历史图片、顶层文档嵌套 ID、跨来源去重、按 URL 只选择所请求附件、准确且排序的缺失 ID，以及省略 `file_ids` 不转发。首项继续执行实际 `process_chat_payload` 图片回放块，确认子聊天保存后图片进入视觉消息。合并版在 Python 3.11/3.12 各 8 项通过；原始上游只失败于请求中未持久化图片。数据库与模型调用使用隔离边界，未调用真实模型服务。
- **清理条件**：目标上游原始 `delegate` 同时支持请求中的当前附件，且上述持久化至视觉输入场景通过时，移除这两行补充；保留必要的行为回归测试。

<a id="module-load-recovery"></a>

## 6. 首次访问时前端模块下载失败的受限恢复

- **v0.14.3 复核（2026-12-30）**：原始 SvelteKit 2.70.3 默认 hook 记录错误后返回 Internal Error。Edge 阻断生产 /auth 模块时，原始页面只请求一次文档并显示 500。保留本地 hook 和 60 秒限制。合并版瞬断后重载一次恢复登录，持续失败只重载一次，保留 URL 查询、片段与错误日志。18 项回归通过。
- **v0.14.0 复核（2026-12-08）**：目标原始源码仍无客户端 hook；锁定 SvelteKit 2.70.3 的实际默认错误路径仅记录一次错误并返回 Internal Error，无重载。保留受限恢复补丁，18 项相关回归通过。本次使用实际运行时函数隔离验证，未重复完整浏览器阻断实验。
- **v0.13.5 复核（2026-11-26）**：原始目标仍没有客户端 hook；执行目标锁定 SvelteKit 2.70.3 的实际默认错误处理，动态模块 TypeError 仍只记录错误并返回 Internal Error，没有重载。保留恢复补丁，18 项相关回归通过。未重跑完整浏览器阻断，最近完整浏览器对照仍为 v0.13.0。
- **v0.13.4 复核**：原始目标仍无客户端 hook。锁定的 SvelteKit 2.70.3 未变；执行其实际 `handle_error`、状态/消息助手及清单生成器的默认 hook，动态模块 TypeError 仅记录一次错误，返回 `Internal Error`，没有重载。保留恢复补丁，合并版 18 项 hook/恢复回归通过。本次是运行时函数隔离验证，未重跑生产浏览器模块阻断；最近完整浏览器对照仍为 v0.13.0。
- **v0.13.3 复核**：原始目标仍没有 `src/hooks.client.ts`，客户端模块下载失败没有专属恢复入口；SvelteKit 版本未变。合并版 18 项 hook/恢复测试通过，生产构建和错误日志产物检查通过。本次未重跑浏览器受控模块阻断场景。
- **问题与上游状态**：2026-11-04 原始上游 `v0.13.0`（`c38885a1a`）仍没有客户端错误恢复 hook。以目标锁定依赖构建原始生产站点，在 Edge 无缓存上下文中阻断 `/auth` 路由模块，原始实现显示 `500: Internal Error`，仅请求文档 1 次，没有自动恢复。合并版短暂失败后重载一次并恢复中文登录页；持续失败时共请求文档 2 次后停止，并保留模块错误日志、查询和片段。保留受限恢复补丁。此前 2026-10-29 首次访问曾复现 `net::ERR_CONNECTION_ABORTED`，Nginx 对应请求为 200，未发现后端 500；底层连接中断原因仍未确定。
- **本地行为**：客户端错误 hook 保留原始 `console.error`。仅针对浏览器动态模块下载的 TypeError，重新导航到原目标 URL（包括查询和片段）；使用 sessionStorage 在导航前记录时间，同一标签页 60 秒内最多自动恢复一次，连续失败显示原始错误。存储不可用时不自动恢复。普通 API 请求失败、语法错误及其他运行时异常不触发重新加载。
- **实现位置**：`src/hooks.client.ts`；`src/lib/utils/module-load-recovery.ts`；`src/lib/utils/module-load-recovery.test.ts`、`src/hooks.client.test.ts`。
- **验证**：`npm run test:frontend -- --run` 的 63 项测试通过，其中 18 项恢复测试覆盖 Chromium/Firefox/Safari 错误信息、跨页面重试限制及到期、无关异常、存储读取/写入失败、损坏标记、导航失败、当前 URL 含锚点时的真实刷新、跨路由目标保留和原始错误日志。另须通过生产构建和浏览器受控模块阻断验证：单次阻断解除后自动恢复；持续阻断只重新加载一次后停在错误页；保留目标 URL 与原始日志。上游核对时应移除本地 hook，在目标上游原始加载路径上执行同样场景，不能仅凭存在自动更新逻辑认定已覆盖。
- **清理条件**：上游原始加载流程能够从同版本瞬时模块下载失败恢复，同时限制持续失败重试并保留诊断信息后，移除本地 hook、恢复工具及专属测试，保留必要的行为回归验证。

<a id="document-language"></a>

## 7. 页面语言初始化与浏览器自动翻译提示

- **v0.14.3 复核（2026-12-30）**：中文偏好下执行原始首个脚本仍为 en，缺少两项翻译声明。保留早期脚本和声明，沿用上游后续语言同步。合并版最早脚本与浏览器恢复后的登录页均为 zh-CN，6 项回归通过。未评估各浏览器的翻译弹窗策略。
- **v0.14.0 复核（2026-12-08）**：执行原始 HTML 最早脚本，中文偏好下仍为 en，且无两项无需翻译声明；合并版早期语言为 zh-CN，6 项初始化回归通过。保留脚本与声明，并采用上游新增布局方向脚本；浏览器翻译策略仍由浏览器决定。
- **v0.13.5 复核（2026-11-26）**：原始 HTML 最早脚本在中文偏好下仍为 en，且没有翻译声明；合并版为 zh-CN，6 项初始化测试及两项声明检查通过。采用上游主题颜色与 OLED 迁移脚本，保留早期语言设置和翻译声明。
- **v0.13.4 复核**：中文偏好下执行原始 HTML 最早脚本后仍为 `en`，无无需翻译声明；合并版为 `zh-CN` 且两项声明存在，6 项实际初始化脚本测试通过。继续保留早期脚本、声明及已有 i18n 语言切换同步。
- **v0.13.3 复核**：执行原始和合并版 HTML 的最早内联脚本，在中文浏览器偏好下原始 `html.lang=en` 且无翻译声明，合并版为 `zh-CN` 并包含两项声明；6 项初始化测试通过。保留早期脚本与声明。
- **问题与上游状态**：2026-11-04 执行原始上游 `v0.13.0`（`c38885a1a`）HTML 的最早内联脚本，在中文浏览器偏好下初始语言仍为 `en`，没有无需翻译声明；异步 `languageChanged` 继续负责最终标签。保留早期语言初始化和翻译声明，同时采用上游新增的移动端原生滚动条脚本。合并版早期语言为 `zh-CN`，生产页面恢复加载后也为 `zh-CN`。`lang` 是语言提示，不能保证浏览器不弹出翻译提示。
- **本地行为**：在 head 最早的内联脚本中，按 URL `lang`、已保存的 `locale`、浏览器语言顺序设置有效的标准语言标签，最终界面语言继续由现有 i18n 初始化与切换流程同步（包括服务端默认语言）。存储不可用或偏好格式损坏时继续回退。通过 HTML `translate="no"` 和 `google/notranslate` 元信息声明该应用无需浏览器翻译，避免自动翻译已本地化的界面及改写聊天内容；此声明也会影响遵循它的浏览器手动整页翻译。
- **实现位置**：`src/app.html` 的 HTML 属性、翻译元信息和语言初始化脚本；`src/lib/i18n/document-language.test.ts`。
- **验证**：`npm run test:frontend -- --run src/lib/i18n/document-language.test.ts` 执行实际 HTML 内联脚本，覆盖首次访问、已保存语言、URL 优先级、存储拒绝、无效偏好、语言标签标准化和无偏好回退。另须检查生产 HTML 在模块下载之前包含语言初始化和无需翻译声明，浏览器加载后 `html.lang` 与实际界面语言一致，切换语言仍可更新标签。翻译弹窗还受浏览器自身设置与实现影响，不能只根据 DOM 标签认定所有浏览器均不会提示。
- **清理条件**：目标上游已覆盖早期语言标记和应用翻译策略，经原始实现的首次访问、语言切换及浏览器验证后，按实际覆盖范围移除对应本地代码和专属测试。

<a id="deepseek-search-fetch"></a>

## 本地功能：DeepSeek 搜索与网页加载

### 图片搜索

根据 [DeepSeek Search 图片搜索指南](https://api-docs.deepseek.com/zh-cn/guides/search/)，在同一个 Search 接口上按次选择搜索类型。保留 `search_web` 和旧版自动联网检索的文本行为。选择 DeepSeek 作为搜索引擎并开启聊天联网搜索后，支持原生工具调用的模型可使用 `search_images`。该工具沿用联网搜索的总开关、模型能力、用户权限、结果数上限和来源页域名过滤。单独启用 DeepSeek 网页加载不会注册此工具。

- 只传 `query` 时以文搜图（`text_to_image`）。随消息上传图片不会自动触发以图搜图。
- 以图搜图（`image_to_image`）时，工具选择一个公网 `image_url` 或当前用户消息中的 `image_index`。序号从 1 开始，只计算图片。可附加 `query` 和 `region`。相对坐标 `x_min`、`y_min`、`x_max`、`y_max` 在 0 到 1 之间，默认范围为整图。**区域由 DeepSeek 处理，服务端仍收到整张图片或其地址。**
- 外部地址通过 `validate_url` 检查后交由 DeepSeek 获取。当前消息中的内部文件 ID 和内容路径通过 `get_image_base64_from_file_id` 校验访问权限，读取上限为 32 MiB，若站点文件限制更低则取更低值。临时聊天支持图片 Data URL。工具把选中图片的纯 Base64 放入给 DeepSeek 的请求体，无需模型生成或回传图片字节。支持 JPEG、PNG、GIF、WebP，实际文件格式和像素尺寸由 DeepSeek 校验。
- 直接调用 `POST /api/v1/retrieval/process/web/search` 时，使用 `{"type":"text_to_image","queries":["雪山日出"]}`，或 `{"type":"image_to_image","image":{"url":"https://example.com/photo.jpg","region":{"x_max":0.5}}}`。反向搜索允许在 `queries` 中提供一条辅助词，也可以省略该字段。`image.url` 与 `image.base64` 二选一，后者只接受无 Data URL 前缀的标准 Base64。图片匹配直接通过 `items` 返回，跳过来源页抓取与向量入库。
- `link` 始终指向来源页。`image` 保留提供方返回的 `originurl`、`image_alt`、`url` 和 `thumbnail_url`。后两项为七天有效的临时链接，按原值使用，可为空。摘要缺失时按顺序提取图文正文中的文本和图片说明。展开原生工具详情可查看缩略图、打开大图和访问来源页，缺少临时链接时保留来源页。预览不会自动加载第三方站点的 `originurl`。

相关实现位于 `backend/open_webui/retrieval/web/{deepseek,main}.py`、`routers/retrieval.py`、`tools/builtin.py` 和 `utils/{tools,files}.py`。前端由 `StructuredOutputRenderer.svelte` 识别内置工具，在 `ToolCallDisplay.svelte` 中用 `ImageSearchResults.svelte` 展示结果，缺省状态标签见 `builtinToolLabels.ts`。

使用与 CI 一致的 `backend/requirements-slim.lock` 安装后端依赖，执行 `python -m unittest discover -s tests -p 'test_deepseek_*.py' -v` 和 `npm run test:frontend -- --run`。`tests/test_deepseek_search.py` 覆盖请求、参数约束和结果转换，`tests/test_deepseek_image_search.py` 使用隔离的实际工具注册与 HTTP 路由验证权限、附件、域名过滤、加载器跳过和文本兼容性。`ImageSearchResults.test.ts` 验证链接保留与预览回退。合并上游时应分别验证两种搜图模式、附件权限与结果展示，按覆盖范围清理本地接入。

### 搜索与网页加载维护记录

- **v0.14.3 复核（2026-12-30）**：目标标签和 dev 均无 DeepSeek Search、两种搜图、Fetch 提供商及管理接入，实际 get_web_loader 均拒绝 deepseek。保留本地接入和可读文本转换。沿用上游 BaseLoader、Document、文件元数据与磁盘大小检查，合并站点限制与调用方上限，取较小值并保留有界读取。31 项后端测试和 3 项预览测试通过，含双向大小限制、附件授权和域名过滤。
- **v0.14.0 复核（2026-12-08）**：目标标签和当日 `dev`（`d740c114fb1c7866f9735841152e5fc8acd84b25`）均没有 Search/Fetch API、配置和管理接入，执行两者实际 get_web_loader 均拒绝 deepseek。保留共享密钥、独立加载与 Markdown 可读文本转换，合并版 23 项通过，含实际 fetch_url 返回值。采用上游第三方许可证生成和依赖变更，用 CI 同版 uv 0.12.10 重生成两份 Docker 锁。
- **v0.13.5 复核（2026-11-26）**：目标标签及当日 dev（d331f062e6740fd188d856a77117576c300f4908）没有 Search/Fetch API、配置或管理选项；执行两者实际 get_web_loader 均拒绝 deepseek。保留全部接入，23 项回归通过，含实际 fetch_url 返回值；采用上游新增 asyncssh 和 Redis 8.2.0，并用 CI 同版 uv 0.12.10 重新生成完整/slim 锁。
- **v0.13.4 复核**：目标标签及 2026-11-18 上游 `dev`（`4c62f4f6d1538f9453c6beafc7ce744b55e6b857`）均无 Search/Fetch API、密钥、提供商/加载器或管理选项覆盖；保留全部接入。合并版 23 项回归通过，含实际 `fetch_url` 返回值。采用上游带哈希的 Docker 依赖锁文件，并用 CI 同版 uv 0.12.10 重新生成两份锁，显式记录 `markdown-it-py==4.2.0` 的直接依赖来源；已有版本和哈希保持一致。
- **v0.13.3 复核**：目标标签及 2026-11-09 的上游 `dev`（`77d3d1c3141303ba0aaed436c08f24208345ac09`）仍没有 Search/Fetch API 路径、配置、提供商/加载器注册或管理界面选项；保留全部本地接入。合并版 23 项 Search/Fetch 测试通过，上游对聊天网页抓取路径的改动已由实际 `fetch_url` 用例覆盖。
- **功能与参考**：工具“联网搜索”支持将 DeepSeek 作为搜索引擎，调用 DeepSeek Search API（`POST https://api.deepseek.com/v1/tools/search`），参考 [DeepSeek 搜索文档](https://api-docs.deepseek.com/zh-cn/guides/search)。请求携带 Bearer API 密钥、用户查询、`count`（限制为 1 至 50）和 `need_content: true`；结果优先使用 `summary`，其次使用 `snippet` 或 `content`，并沿用现有域名过滤逻辑。
- **网页加载**：独立选择 `WEB_LOADER_ENGINE=deepseek` 后，调用 `POST https://api.deepseek.com/v1/tools/fetch`，发送单个 `url`，将返回的 Markdown `content` 转为文档并保留原始 URL 和标题。沿用现有 URL 安全检查、超时（默认 60 秒）、代理和 SSL 设置；每个加载器的请求速率不超过 5 次/秒，并接受更低的配置值。单页加载失败可继续处理其他页面，全部失败或认证、余额、安全策略错误应明确报错；同步与异步加载均支持。
- **Fetch Markdown 解析修复**：2026-10-20 使用真实 Fetch 接口抓取 `https://ip.cn/tianqi/hunan/yueyang/miluo/202610.html`，确认提供商返回的正文包含 304 个 Markdown 标点转义；原样传递源码会使 LLM 上下文包含多余反斜杠。本地加载器通过 `SafeDeepSeekLoader._normalize_content` 使用 `markdown-it-py` 按 CommonMark 和表格语法解析，再通过 BeautifulSoup 提取可读文本，替换旧的正则清理实现。转义标题 `\#\#\#` 在文本中成为 `###`；保留代码内容中的反斜杠、段落与换行、表格单元格分隔，以及链接文字、图片说明和 URL；普通文本中的双反斜杠按 Markdown 语义解析为单个反斜杠，不做 Unicode 或 JSON 的二次解码。创建的文档、同步/异步抓取及聊天 `fetch_url` 工具均使用解析后的文本。实测正文由 4283 字符变为 3977 字符，反斜杠由 304 个变为 0 个；可见正文、860 个换行、原标题和来源 URL 保持一致，另去除两个行尾空格。新增直接依赖 `markdown-it-py==4.2.0`，完整和 slim 安装清单、锁文件及测试依赖安装同步更新。该问题来自本地 Fetch 接入原样传递 Markdown 源码；后续若上游新增对应加载器，需在上游原始实现上验证此场景和最终工具返回值，再决定是否移除此处理。
- **配置**：搜索与网页加载共用 `DEEPSEEK_SEARCH_API_KEY`，未设置时兼容读取 `DEEPSEEK_API_KEY`。管理界面在联网搜索引擎和网页加载引擎列表中提供 DeepSeek；只选择 DeepSeek 网页加载时仍可单独填写同一敏感 API 密钥，不要求搜索引擎也使用 DeepSeek。
- **实现位置**：`backend/open_webui/retrieval/web/deepseek.py` 的 Search 客户端与结果转换；`backend/open_webui/retrieval/web/utils.py` 的 `SafeDeepSeekLoader` 和 `get_web_loader` 注册；`backend/open_webui/retrieval/utils.py` 的聊天 URL 抓取配置读取；`backend/open_webui/config.py` 的配置项；`backend/open_webui/routers/retrieval.py` 的搜索提供商注册；`src/lib/components/admin/Settings/WebSearch.svelte` 及 `src/lib/i18n/locales/{en-US,zh-CN}/translation.json` 的管理界面和翻译；`tests/test_deepseek_search.py`、`tests/test_deepseek_fetch.py` 的回归测试；`README.md` 的配置说明。
- **验证**：运行 `python -m unittest discover -s tests -p 'test_deepseek_*.py' -v`、相关 Python 编译检查、`uvx ruff format --check`（修改的 Python 文件）、`uvx ruff check tests/test_deepseek_fetch.py`、`npx prettier --check`（修改的前端和文档）、`uv lock --check --offline --python 3.12` 以及 `git diff --check`。Fetch 测试依赖 `requests`、`fastapi`、`pydantic`、`markdown-it-py` 和 `beautifulsoup4`。测试覆盖搜索请求和结果字段回退，以及 Fetch 认证、Markdown 解析与引用来源、转义标题/强调/链接/HTML 字面量、实体解码、表格与链接图片 URL、段落列表和换行、行内/多行/引用内代码、不同长度和未闭合围栏、缩进代码、字面量反斜杠、同步/异步路径、超时与请求速率、URL 过滤、部分失败、解析后为空的正文、认证/余额/策略错误、日志脱敏和聊天 URL 配置传递到实际 `fetch_url` 工具返回值；使用隔离的 HTTP 边界，不替代真实服务验证，不得写入真实 API 密钥。
- **上游核对**：2026-11-04 检查目标 `v0.13.0`（`c38885a1a`）及当日 `dev`（`7cd0f14110520144c2ecfe807037329b41509f78`）原始实现的 API 路径、密钥与回退配置、提供商/加载器注册和管理界面，仍无 DeepSeek Search/Fetch 支持，因此保留全部本地接入及 Markdown 解析。合并后 Python 3.11/3.12 各 23 项 Search/Fetch 测试通过，包含实际 `fetch_url` 工具返回值。只选择 DeepSeek 网页加载时，搜索关闭或搜索引擎不为 DeepSeek 仍可填写共享敏感密钥。后续升级须针对新的目标 `dev` 重新逐项核对；部分覆盖时只移除已被覆盖的本地接入，保留必要行为回归。

<a id="email-password-reset"></a>

## 本地功能：邮件重置密码

- **v0.14.3 复核（2026-12-30）**：目标标签和 dev 均无本地 SMTP 重置码流程。上游移除 auth.active，改为 user.archived_at。申请和确认均排除已归档账号，沿用上游改密和会话删除。隔离 SQLite 与模拟 SMTP 验证了 TLS、限流、外部身份、申请后归档、过期、并发单次消费、旧会话删除、会话戳更新与 MFA 保留。
- **v0.14.0 复核（2026-12-08）**：目标标签和当日 dev 仍没有本地账号 SMTP 重置码路由、凭据状态或登录入口。保留本地功能，将入口接入上游重设计的登录布局，保留其邮箱输入属性和所有认证分支。实际申请/确认、模拟 SMTP TLS 参数、外部身份隔离、限流、错误/过期码、并发单次消费、改密、会话撤销和 MFA 保留测试通过；未发送真实邮件。
- **v0.13.5 复核（2026-11-26）**：目标标签和当日 dev 未提供本地账号 SMTP 重置码接口、登录入口或凭据状态，继续保留本地功能。合并版隔离 SQLite/模拟 SMTP 的实际申请与确认测试通过，包含 TLS 投递参数、禁用配置、未登记/OAuth/无本地哈希账号隔离、邮箱大小写、限流、错误及过期码、并发单次消费、密码更新、会话撤销及已有 MFA 保留。本次不发送真实邮件。修复上一笔功能提交的 CI 依赖不足：行为测试安装带哈希 slim 依赖；同步提取所有语言的邮件重置字符串，避免前端 CI 生成未提交差异。
- 部署：在私有环境变量或仓库根目录 `.env` 设置 `PASSWORD_RESET_SMTP_PASSWORD`。空值和 `re_xxxxxx` 均禁用入口和接口。其他 SMTP 变量见 `.env.example`；默认使用 `Chat <no-replay@9991565.xyz>`、`smtp.resend.com:465`、用户名 `resend`，并校验 TLS 证书。默认 Compose 需要重建并重新创建 `open-webui` 服务，其他部署方式需显式注入变量。
- 边界：启用前确认本地账号登记的是用户控制的真实邮箱，尤其是管理员账号。仅允许已启用密码登录和登录表单的实例；排除已归档账号、受信头、OAuth/SCIM 关联和没有本地密码哈希的账号。请求接口对未登记和不符合条件的地址返回同一结果；按来源 IP 和收件地址限流，有 Redis 时跨进程共享。
- 实现：`backend/open_webui/routers/password_reset.py`、`backend/open_webui/models/auths.py`、登录页及 `PasswordReset.svelte`。96 位随机重置码有效期 15 分钟，仅存摘要及绑定邮箱；新码替代旧码。凭据行的条件更新保证单次消费，沿用密码策略、会话撤销与断开连接，不移除已注册的 MFA。
- 回归：在已安装后端依赖的环境运行 `python tests/test_password_reset.py`（隔离 SQLite，模拟投递）。上线后用测试账号验收真实邮件。合并上游时分别验证申请/确认、邮件投递、外部身份隔离、重复提交和会话失效，按实际覆盖范围清理。

## v0.12.5 本次验证补充

2026-10-29 合并版在 Python 3.11/3.12 各通过 48 项后端回归，前端 63 项回归通过。重新执行实际 `index_file` 图片转换块、检索消息接入和权限检查，小图片内部存储、视觉开关及去重均通过；实际 OpenAI 路由至提供商边界的 12 个场景通过。原始上游缺少入库图片转换，6 个 Responses 场景仍发送顶层推理努力。受控动画帧验证原始上游上滚后置底至 1000，合并版保持 100；原始 HTML 早期语言为 `en`，合并版为 `zh-CN` 且声明无需翻译。原始上游生产构建中阻断路由模块后显示 500，只有一次文档请求，没有自动恢复。生产构建与发布、类型检查基线及服务验证范围见本次合并记录。
