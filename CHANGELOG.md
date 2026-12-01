# 更新日志

本文件记录 LegalMind 项目的所有重要变更。

格式基于 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，
版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [未发布]

### 新增（2026-12-01）

- **🏢 Hermsgx 数字员工平台（前端产品形态升级）**：主页重塑为任务式工作台（[Workbench.vue](frontend/src/views/Workbench.vue)，Trae Agent 双栏交互）——每个对话=独立任务（自选大模型/MCP，首条消息创建任务并锁定配置），左侧任务列表+「员工名册」入口，工作流卡片映射 LangGraph stage 事件（mock）；新增**员工名册页 `/agents`**（[Employees.vue](frontend/src/views/Employees.vue)）——代码编排固定员工卡片：LangGraph 流程节点链可视化（pill 节点+SVG 箭头+↺回环）、技术栈徽标、整卡点击跳转专属工作台；新增 **GraphClaw 页 `/graphclaw`**（[GraphClaw.vue](frontend/src/views/GraphClaw.vue)）——通用编排 Agent 的定时任务+技能装配（mock，TODO-BE 标注接口约定）；[App.vue](frontend/src/App.vue) 四态路由上下文（workbench/roster/graphclaw/legal）驱动顶栏标签/菜单/返回入口。后端接入点：`/api/v1/graphclaw/tasks`、`/api/v1/graphclaw/skills`
- **🎨 深浅色主题系统**：[ThemeToggle.vue](frontend/src/components/ThemeToggle.vue) 太阳/月亮切换；[main.js](frontend/src/main.js) 挂载前初始化 `data-theme`（localStorage 手动选择 > 系统偏好，未手动选时实时跟随系统变化）防暗色用户首帧闪白；[style.css](frontend/src/style.css) 暗色变量收敛为 `:root[data-theme='dark']` 单份声明

### 新增（2026-10-08）

- **🚫 R3 ｜ 空检索显式拒答声明**：`qa_agent.build_messages` 检索结果为空（rerank 阈值滤光）时，不再渲染空数据区硬答，改注入"检索声明（本次未命中知识库）"——告知用户知识库未覆盖 + 禁止引用具体法条编号与案号（无依据即编造）+ 建议线下渠道。选声明式兜底而非硬拒答（法律咨询体验与安全的平衡）；轻单测 ×2（`test_qa_build_messages.py`，9 passed）
- **📐 R3 ｜ rerank 阈值校准脚本**：`scripts/calibrate_rerank_threshold.py`——EvalSample 正对（question × relevant_law_ids）+ 固定种子随机负对 → bge-reranker 分数分布（P05~P95）→ 正P05/负P95 几何中点建议切点；分布重叠时报告"不可分"并维持保守低阈值。待运行出分布后决定是否上调 RAG_SCORE_THRESHOLD（0.05）并跑 RAGAS 149 条回归
- **⏱️ 延迟观测三层打点（小林 21 题「Trace 定位延迟」对账落地）**：① **TTFT**——`chat.py _mark_ttft`，三个流式端点（stream/resume/continue）首个正文 token（qa_generation 节点，排除 stage/干扰项），空列表一次性哨兵，日志带 traceId；② **背压排队 queue_ms**——`model_client.py _BackpressureMixin._log_queue_wait`，令牌桶+信号量两道闸 acquire 前后 diff 拆分，逐 LLM 调用打点（复用 usage_tracker 的 trace_id_var ContextVar 关联请求）；③ 请求总耗时 elapsed_ms 已由 TraceIdMiddleware finally 日志承担（对齐确认，无需改）。分层排查故事：TTFT 发现问题（慢不慢）→ queue_ms 排除排队嫌疑（锅在哪——排队时间天然藏在模型耗时里，不打点会把"闸门拥堵"误诊为"模型慢"）→ LangSmith Span 树下钻剩余环节。刻意不做：P95/P99 聚合端点/Prometheus（无线上流量，elapsed 日志可事后算）、回放集/灰度（RAGAS 已承担质量护栏）
- **📋 小林 22/23/24 题对账（零新代码，文档层）**：Multi-Agent 容错（单进程图内并行：失联/租约结构上不存在，接管=三级降级链+superstep 原子重跑，冲突=operator.add reducer，combiner 即 Integrator）；任务幻觉（只读咨询型结构上不存在，质量门控=同构验证器，引用校验 P3 观测驱动）；LLM 连库安全（模型从不接触 DB：越权/SQL 注入/查询幻觉攻击面结构上不存在，注入边界声明+错误脱敏已有同构，读写账号分离 P3）。四题（含 21 题）速答已入 面试.md 第十六章，UPGRADE_PLAN Agent 板块盘点表 21-24 行全部翻绿
- **🚧 R2 法条时效性标记阻塞**：Law 模型无时效字段 + 4310 法条废止状态无权威批量数据源（国家法律法规数据库无公开 API）——不为空数据建 schema，方案留档待数据源
- **📚 面试.md 新增第十六章**：四道稳定性深水区速答（延迟 Trace 定位/Multi-Agent 容错/任务幻觉/数据库安全），速查表扩至 21 题
- **🔍 UPGRADE_PLAN 全文逐项审计（文档纠偏，零新代码）**：看板区之外补齐正文 9-19 章 + 附录 31 处待办标记的代码级核验——30 处准确（9.2 LLM 熔断/9.3 任务队列/13.x OTel/14.4-14.10/15.x/17.x/18.x/19.x 均与代码一致；Celery 疑点澄清：仅 18.4.1 设计骨架、无代码）；1 处修正——19.3 背景仍写"当前 PBKDF2 100k"，实际 bcrypt 已于 2026-09-29 落地（13.5 已记、19.3 漏更），Argon2id 降 P3-演进，附录 P1/P3 行拆分同步
- **🧪 全链路测试专项（单测/集成/系统 + CI 加固 + 检索指标 + RAGAS + 浏览器 E2E，详见 优化项目.md 22.14）**：① **Redis RESP2 兼容修复（真 bug）**——redis-py 8 默认 RESP3 握手被老服务端（Windows Redis 3.0.504）拒之门外，L2 缓存一直静默熔断降级 LRU，`_get_client` 显式 `protocol=2` 后"Redis 缓存已连接"实测生效；② chitchat 单测 2 失败修复（断言过时契约 + `get_store` 未 patch 不密闭），**95 passed/0 failed**（+2 用例），ruff 全绿；③ **CI 加固**——新增 frontend-build job（pnpm frozen-lockfile + vite build，前端首次进 CI）、setup-uv@v5 三合一缓存、job 级 timeout、PR 并发取消、CD 补发 frontend 镜像；④ 检索指标 **Hit@5=100%/MRR@5=0.825**（20 条）+ RAGAS 子集 faithfulness 0.847/relevancy 0.942（零 NaN）；⑤ **浏览器 E2E**（Playwright）：注册/登录/HITL 中断恢复/寒暄快速通道/会话历史/案例检索/记忆增删/文书生成/退出重登全流程 ✓ 控制台零错误；⑥ 非阻塞观察记录：借贷类案例查询 0 条系语料未覆盖非回归（阈值语义正确）、案例 id 17/18 标题抽取失败（P3 数据质量项）
- **🔐 图形验证码体系（登录/注册防爆破）**：`GET /auth/captcha` 发题（captcha 库扭曲 PNG + base64 data URL），答案存 Redis TTL 5min；注册/登录请求体新增必填 `captcha_id`/`captcha_code`，验证码前置校验（先于查库/bcrypt，挡机器流量）。安全设计：**一次性消费**（Lua 原子 getdel——GETDEL 命令 6.2 才有，Windows Redis 3.0 不认）、大小写不敏感、易混字符 O/0/I/1/L 剔除、**fail-closed**（Redis 挂 → 登录不可用而非放行爆破）、错码同题即焚（防同题枚举）。新错误码 AUTH_007（400 验证码错误或已过期）+ SYS_003（429 请求过于频繁）。**IP 频控/锁定双闸**：发题每 IP 每分钟 10 次上限（防脚本刷题烧 CPU/Redis）；校验失败窗口计数（15min 内 5 次 → 锁 15min，锁定先于验证、锁前预取的题答对也 429，成功清零不锁手滑用户）；IP 取 X-Forwarded-For 首跳（nginx 反代）fallback socket 对端。前端登录/注册页加验证码行（点击图片刷新，**任何失败自动换新题**，429 时透出后端文案）；CI 补 redis:7 service 让 auth 用例真跑；**+16 测试**（12 单测 fake Redis + 4 集成：错码/重放/缺参/领题契约/发题频控/失败锁定端到端）→ **113 passed**；浏览器 E2E 实测（渲染/错码报错+自动刷新/真答案全链路注册，控制台零意外错误）
- **🎨 认证页视觉重设计（登录/注册）**：[style.css](frontend/src/style.css) 新增主题感知 `auth-*` 类族（自动适配暗色模式）——双光晕渐变铺底（淡蓝+淡金呼应品牌）、白底浮层卡片（shadow-lg + 1.25rem 圆角）、深蓝渐变品牌徽标（serif「法」字）、Noto Serif SC 衬线标题、输入框统一 focus 态（主色描边+柔和 ring，顺带修掉旧 `@focus` 内联 hack 只改色不恢复的 bug）、渐变主按钮（hover 加深投影/active 微缩）、验证码图与输入框 42px 严丝合缝对齐、错误框描边式样。两页模板从内联 style 全部切到类族，build 通过 + 浏览器截图实测（明暗两套变量、验证码行对齐、控制台零新增错误）

### 新增（2026-09-29/30）

- **🧠 长期记忆（用户主权模式）**：LangGraph PostgresStore（`app/api/memory.py` CRUD + 前端 MemoryManage.vue 面板）——用户主动增删背景信息（法律数据敏感，不做 Agent 自动抽取），按 user_id 命名空间存储，注入 QA 上下文（优先级：当前消息 > 简报 > 摘要 > 用户背景）
- **⟳ 崩溃/断线恢复「继续生成」（durable execution 接线）**：协作式中断（HITL resume）与故障中断（崩溃/断连）共用同一 checkpoint 存储——后端 `workflow.astream_continue`（input=None 续跑）+ `POST /chat/continue` + `GET /sessions/{id}/pending` 探测（`state.next` 判断有无 pending、`tasks[0].interrupts` 区分 HITL/故障，无 pending 409 `CHAT_002`）；前端 `canContinue` + 双探测时机（加载会话=进程崩溃重启、发送异常=网络波动）+ 恢复按钮；恢复粒度=节点边界，消息幂等靠 add_messages 按 id 去重
- **🗜️ 记忆压缩三件套**（八股"记忆压缩四法"全维度）：①寒暄轮不入历史（RemoveMessage 按显式消息 id 擦除）②案情简报 CaseBrief 结构化抽取（party/claim/key_facts/focus，首轮生成、免疫窗口裁剪）③检索结果写历史前主动压缩（标题+案号+80 字要点，0 次 LLM）
- **🧱 上下文工程三件套**（八股 17 章）：①检索证据隔离区（"仅供分析的数据区"+边界声明，防间接提示注入）②上下文优先级链（当前消息>简报>摘要｜当前消息>用户背景）③重试轮结构化施工单（`【自检未通过 · 第 N 轮】`+评审意见+修正要求）

### 修复（2026-09-29/30）

- **🔤 BM25 中文分词修复**：`BM25Retriever.from_documents` 未传 `preprocess_func`（默认空格切词），中文 BM25 路完全失效——接 jieba 统一建库/查询分词（`_bm25_tokenize`），删除旧失效索引并重建；'未签书面劳动合同 二倍工资' 正确命中劳动合同法第八十二条
- **🧪 CI #29 修复**：长期记忆 `get_store()` 未接入测试基建——API 夹具 stub `init_store`、图测试 stub `get_store`，CI 恢复绿色

### 测试

- **🧪 服务重启与全链路冒烟（省 token 策略）**：uvicorn 改 `--reload-dir app`（默认监听全目录会被 scripts/ 新文件触发误重启）；检索指标实测 **Hit@5 = 90%、MRR@5 = 0.875**（20 条场景问答子集，免 LLM token）；cases/search 全链路 2.1-2.6s；chat SSE 端到端走通 HITL 中断路径（interrupt 追问 + usage 事件 1,080 tokens/2 次调用，中断时消息不落库符合设计）。评测脚本发现旧 100 条样本 gold 为"整部法律"级 id，随法条粒度升级已失效——评估需分层匹配（smoke_api.py 已实现）
- 量化指标一览（UPGRADE_PLAN 三章）改为实测值与规划目标（† 标注）双轨呈现：知识库 4,310 法条 + 44 案例 / 检索 Hit@5 90% / MRR@5 0.875 / 检索全链路 2.1-2.6s

### 新增

- **📚 法律数据大规模扩充（数据源：LawRefBook/Laws 开源仓库，jsdelivr CDN + 频控 0.6s/请求）**：① **法条 20 → 4310 条**——民法典 7 编 + 劳动合同法/劳动法/社会保险法/反家暴法/公司法(2023)/保险法/产品质量法/道交法/个保法/刑法/民诉法/劳动仲裁法/行政诉讼法等按"第X条"粒度切分入库（3418 条）+ 18 部高频司法解释 770 条（民间借贷/婚姻家庭编一二/人身损害/劳动争议一二/建工/物业/道交事故/合同编通则/担保/精神损害/侵权责任编/总则编/工伤/商品房/医疗损害/物权编）+ 特种设备安全法 102 条；覆盖 24 个领域。② **案例 15 → 44 篇**——+29 篇官方案例全文（案情+裁判结果+分析），500 字切分真正生效（p50=3 chunks/篇）。③ **向量库 35 → 3344 chunk（95 倍）**。④ **检索质量实测质变**：离婚财产分割→民法典第1087条 0.967（原泛匹配摘要）；交通事故→道交法第76条 0.940 + 道交解释 0.911；民间借贷利率→借贷解释 4 条命中（原最高仅 0.006）；电梯困人→特种设备安全法第45条。⑤ **评测集 100 → 149 条**：+35 条场景化法条问答（真实用户问法，措辞独立于条文——消除同源虚高）+ 14 条案例事实型（基本案情→裁判结果）；快照导出 data/legal_eval_dataset_v3.json。⑥ **工程修复**：build_index 重建后自动清空 Redis 缓存（cache_clear_all，SCAN 渐进式）——否则 TTL 内命中旧索引结果；法条 id 续接改为数值化取最大（order_by("-id") 是字符串序，law_999 > law_4208 导致 ignore_conflicts 静默吞数据）；RAG_SCORE_THRESHOLD 在 backend/.env 中残留 0.7 覆盖 config 默认值（实测三档分布后修正为 0.05：字面强相关 0.5+/法条语义相关 0.05-0.5/噪声 ≤0.04——口语查询→抽象条文 rerank 分数天然偏低）。数据管道脚本幂等可重跑：enrich_legal_data.py / import_sifa.py / import_teshu.py / expand_eval_dataset.py / snapshot_eval.py；诊断脚本保留 diag_data.py / diag_retrieval.py

- **🔍 RAG 数据侧诊断与检索质量修复**（scripts/diag_data.py + diag_retrieval.py 实测驱动）：① **数据侧实锤**——知识库仅 35 chunk（15 案例+20 法条，真实法律 RAG 差 2-3 个数量级）；案例 content **100% 为空**（只有 title+summary，500 字切分从未生效）；**40% 超短碎片 chunk**（<100 字，纯标题/尾部关键词退化产物）；judgment_date 100% 缺失（$year 过滤无数据可用）；case_type 失衡（民事 11/交通 0——但评测集测了交通，RAGAS context_precision 低的根因）；评测集与知识库同源（QA 从同批文档生成，分数虚高）。② **RAG_SCORE_THRESHOLD 接入**——config 定义了 0.7 但全链路从未使用：无论查询多离谱都硬凑 top_k=5 噪声返回 → LLM 拿噪声硬答（幻觉温床，RAGAS 忠实度 0.35 的机制性根因）。实测分布（强相关 0.55-0.99 / 垃圾填充 ≤0.15）后设默认 0.5（0.7 会误杀 0.699 的真相关案例），低于阈值返回空列表；配套 QA_SYSTEM_PROMPT 增补"无参考案例时"的行为约束（明示一般常识、不编案号）。③ **build_index 退化 chunk 过滤**——内容 <50 字的文档跳过不入库（实测滤掉 1 条纯标题案例），chunk 平均信息密度提升。④ **修复后实测**：垃圾填充全滤净（0.006→无结果），强相关 0.75-0.99 保留，库外问题正确返回空走兜底。遗留（数据侧，需人工/后续）：补充真实案例正文（裁判文书网/北大法宝）、法条按"条"粒度全量入库、补齐 judgment_date、扩充评测集至独立同源（消除评估虚高）

- **🔍 最后一轮收口审查（部署配置 / 前端核心层 / 配置面）**：① **前端 401 跳转 bug 修复**——router 用 `createWebHistory()`（history 模式），client.js 却写 `window.location.hash = '#/login'`（hash 赋值不触发 vue-router 导航，只把 URL 变成 `/chat#/login` 停在原页），改为 `window.location.href = '/login'` 整页跳转；② **SECRET_KEY 默认值安全哨兵**——默认 `'secret-key'` 意味着 JWT 可被任意伪造，lifespan 启动即告警提示配置强随机密钥（不动默认值，测试/CI 不破）；③ **死配置清理**——`ALLOWED_ORIGINS` 从未被读取（实际用 `CORS_ORIGINS`），删除避免双轨误解；④ **.env.example 补齐 6 项真实生效的新配置**——`DB_POOL_MAX_SIZE`/`LLM_MAX_CONCURRENCY`/`LLM_RATE_LIMIT_RPM`/`CACHE_ENABLED`/`INTENT_CACHE_TTL`/`RETRIEVAL_CACHE_TTL`（.env.example 是配置文档，缺项=能力不可发现）。审查确认无需改动：Dockerfile（单进程契约注释）、docker-compose.yml（prod profile/健康检查/start_period 齐全）、ci.yml（PG service + ruff/pytest 双闸门）、nginx.conf（`/api/` 前缀匹配兼容 `/api/v1`，SSE `proxy_buffering off` + 3600s 读超时齐全）、前端 api/stores/router 层。验证：后端 ruff 全绿 + 88 tests passed、前端 vite build 通过

- **🔍 第二轮全模块深查（检索链 / API 层 / 安全工具）**：① **search_tool `year` 参数修复**——工具 docstring 与 ReAct 提示词都宣称支持按年份过滤、LLM 也确实会提取 year，但 filters 只装了 court/category，year 仅在 `filters_applied` 里回显（模型"调整年份重试"实际毫无效果）；接通为 `judgment_date` 前缀匹配，retriever 新增 `$year` 后置过滤操作符（dict 值不满足 `_is_simple_filter` 自动不下推 Chroma，统一走后置兜底）；② **鉴权依赖返回 ORM 对象**——`get_current_user` 原本查完用户只留 `{user_id, username}`，chat.py 再用 id 查一次完整对象（每请求 2 次 PK 查询）；改为直接返回 User，聊天全路由省一次查询，`_get_owned_session` 越权比较同步简化；③ **密码校验加固**——`verify_password` 改 `secrets.compare_digest` 恒时比较（防逐字节侧信道）、非法哈希格式（盐/哈希缺一半）按验证失败处理而非 500、PBKDF2 迭代次数提为模块常量消除魔法数；④ **文书 references 混入法条修复**——documents API 两处 retrieve 补 `doc_type="case"`（对齐 cases.py 的既有修正，"参考案例"语义下混入法条稀释参考质量）；⑤ 非流式 `/send` 补 usage 持久化（与流式路径对齐，刷新页面 token 消耗不丢）；⑥ 清理 retriever.py 注释死代码（`_merge_results` 块）。审查过无需改动的模块：handlers.py / redis_cache.py / database.py / checkpoint.py / context_manager.py / usage_tracker.py / vector_store.py / human_loop.py / workflow.py

- **🔍 全仓代码审查收尾（规范 + 健壮性）**：① **API 版本化 `/api` → `/api/v1`**——main.py 统一 `API_V1_PREFIX` 常量挂载 4 组路由，前端 axios baseURL 与 3 处 fetch 同步迁移（不兼容变更未来可并存 v2，旧客户端不受影响）；② **注册竞态兜底**——exists 检查与 create 之间并发窗口由唯一约束兜底，捕获 `IntegrityError` 转 409 友好错误（不再 500）；③ **CaseService 等值查询修复**——`filter(content=query)` 永不命中改为标题/摘要/全文 `icontains` 三字段 OR 模糊匹配；④ **Prompt 单一维护点**——DocumentAgent/RetrievalAgent/IntentAgent 三处内联 prompt 文案迁入 `prompts.py`（约定：Agent 只做参数组装），顺带清理已死模板（`INTENT_RECOGNITION_PROMPT`/`QA_USER_PROMPT`/`QAAgent._format_history`/`LLMClient` 死类/reranker 注释块）；⑤ 残留 `print` 换 `logger`（embeddings/reranker）、`RegisterReqeust` 拼写、README LLM 默认值纠偏（`gpt-4` → `deepseek-chat`）；⑥ **pytest-cov 覆盖率**——`--cov=app --cov-report=term-missing` 进本地与 CI（当前 69%），mypy 评估后有意不引入（LangChain 方法代理动态类型误报噪音大于收益）
- **🚨 企业级审计修复（高严重度三项）**：① Dockerfile 移除 `--workers 2` 改单进程——信号量/令牌桶/熔断器均为进程级单例，多 worker 会静默翻倍所有限额并复制模型内存；瓶颈在 LLM 上游单进程远未饱和，扩容走容器副本数（设计契约已写入注释）。② Ruff 质量门禁进 CI：`[tool.ruff.lint]`（E4/E7/E9/F+B）+ pytest 前置 lint 步骤；`Depends()` 误报（B008）用 extend-immutable-calls 豁免、两处有意导入顺序（E402）用 per-file-ignores 留痕；随 lint 修复 7 处真问题（重复导入、`raise...from None`×3、`zip(strict=True)`×3）。③ documents API 鉴权语义澄清（无状态生成，user 仅闸门）+ 整体重写（IDE 回退致物理损坏）。全仓审计达标面与剩余待做见 优化项目.md 十八章 / UPGRADE_PLAN 十六章
- **🚦 LLM 速率限流（Token Bucket）**：新增 `app/llm/rate_limit.py`——异步令牌桶（容量=1 秒补充量，允许突发；惰性补充 + 锁外排队，排队优先于报错），`LLM_RATE_LIMIT_RPM` 配置（默认 300，0=禁用）；`model_client._BackpressureMixin` 接线，主备实例共享同一只桶，流式整段只扣 1 个令牌。关键设计：**令牌桶先于信号量**（准入控制→并发控制），桶等待不占用并发许可——顺序放错会被背压测试的峰值断言当场抓住。与既有信号量（背压/并发数）、缓存层熔断（快速失败）构成三层防护。9 个单元测试（确定性时间注入验证 refill 数学），全套 88 用例
- **🧊 Embedding L1 进程内缓存**：`app/rag/embeddings.py` 新增 `_QueryCacheMixin` + `CachedHuggingFaceEmbeddings`——OrderedDict LRU（512 条 ≈ 8MB，线程锁保护），仅缓存 `embed_query` 热路径（Chroma 查询唯一挂点），索引构建 `embed_documents` 不缓存；键归一化与 Redis 键一致（小写+空白折叠）。多级缓存体系 L1 层补齐（L2 = Redis 意图/检索缓存）；语义缓存有意不做（法律场景正确性优先）。7 个单元测试（伪 embedder + MRO 组合，覆盖 LRU 淘汰/命中刷新序），全套 79 用例
- **⚡ Redis 缓存层（意图识别 + 检索结果）**：新增 `app/cache/redis_cache.py`——cache-aside 旁路缓存，`CACHE_ENABLED` 总开关 + 连续 2 次失败熔断 60s + 降级直连三段式可用性设计，缓存是加速器不是依赖；意图识别缓存（归一化 sha256 键，24h TTL，同问题免 1 次 LLM 调用，失败降级默认值绝不入缓存防错误分类固化）；检索结果缓存（召回+过滤+重排全链路整体缓存，键含 query/top_k/filters/doc_type，10min TTL，CPU 重排 2-9s 同查询短窗复用）；lifespan 启动探测打观测日志、关闭释放连接池；compose 中 Redis 服务从"配置存在但零使用"变为真实生效。15 个单元测试覆盖归一化/往返/降级/熔断恢复/业务接入（LLM 与检索器调用计数验证），全套 72 用例
- **⚙️ CI/CD 流水线（GitHub Actions）**：`.github/workflows/ci.yml` 声明式合同——push/PR 触发 CI（起 PostgreSQL service 容器，46 个 pytest 用例全量真跑，含 API 集成测试）；`v*` tag 触发 CD 交付半环（测试通过后构建 backend 镜像推送 GHCR，部署终点站为 compose `--profile prod`）。README 挂 CI badge
- **🚦 k6 性能压测（双模式）**：`loadtest/chat_stream.js`——`infra` 基础设施基线（458 req/s、p95 2.24ms、100 VU 8.2 万请求零错误）+ `chat` 真实 SSE 流式链路（206 条流 0 失败，首事件 p90 57.6ms，整流 p90 13.8s，单条均耗 1,758 tokens）。实测瓶颈在 DeepSeek 上游生成而非应用栈，为路线图"多级缓存 + 限流排队"提供实证。完整报告见 `loadtest/README.md`。踩坑：k6 v2 移除内置 SSE 模块，最终用 `http.post` 完整消费流（`timings.waiting`=首字节，事后解析 SSE 响应体），零扩展依赖

## [0.3.0] - 2026-08-27

### 新增

- **🧪 分层测试体系（pytest）**：46 个用例秒级回归——单元层（视图裁剪轮次边界/Token 聚合双来源/错误码注册表完整性/RFC 9457 构造）+ 图逻辑层（MemorySaver + Fake 组件替换全部 LLM 依赖，覆盖质量门控三路径、草稿不入对话历史、意图路由、HITL interrupt/resume）+ API 集成层（httpx 黑盒打真实路由：认证链路/RFC 9457 错误契约/SSE 事件序列/traceId 中间件，独立 legal_db_test 测试库每用例重建，PG 不可达自动 skip）；`backend/tests/` 分层组织，`uv run pytest tests` 一键运行
- **🐳 全栈容器化部署**：`backend/Dockerfile`（uv 多阶段构建，仅携带虚拟环境+源码）+ `frontend/Dockerfile`（Node 构建 → nginx 托管 SPA）+ `nginx.conf`（SPA 路由回退 + `/api` 反代，SSE 关闭缓冲）；`docker-compose.yml` 通过 profiles 区分环境——开发 `up -d` 只起数据库，部署 `--profile prod up -d --build` 全栈拉起（postgres healthcheck → backend → frontend 依赖编排），Chroma/BM25 索引与 Embedding 模型走宿主机 volume 持久化
- **🧹 Context 管理 — 视图裁剪 + 自动摘要压缩（防 Context 爆炸）**：checkpoint 全量保留 messages（HITL resume 依赖），LLM 输入走视图裁剪（字符预算 6000，轮次边界对齐，当前问题永不丢）；落入裁剪区的内容超 2000 字触发一次 LLM 增量摘要压缩（结构化事实提取：金额/期限/法条/时效），摘要存 `state.context_summary` + `summarized_count` 游标持久化，下轮只压新增量；`_qa_node` 与 `info_gathering` 两个接入点。E2E：32 条消息 16041 字 → 摘要覆盖前 26 条且关键事实零丢失，3 轮对话无回归
- **🔗 LCEL 统一管道重构（QA Agent）**：`qa_agent.py` 收敛为三条 LCEL 链——`qa_chain`（RunnableLambda 组装消息 | llm，ainvoke/astream 统一走管道）、`summarize_chain`（PromptTemplate | llm | StrOutputParser）、`meta_chain`（预处理 | meta_llm）；消息组装/模板渲染自动进 LangSmith trace，输出保持 AIMessageChunk 流式语义不变
- **🪞 Self-Reflection 质量门控（生成-评估-修正循环）**：qa_generation 后新增 `quality_gate` 节点，评审 LLM 按清单自评（忠实性一票否决/针对性/可操作性），不通过带反馈重试（`REFLECTION_MAX_ROUNDS` 封顶）；草稿不入对话历史，`revision` 复位事件贯穿 API/前端清空第一版草稿；评审失败与重试额度用尽均降级放行，`REFLECTION_ENABLED` 开关可关
- **💰 Token 成本追踪（Custom Callbacks）**：`BaseCallbackHandler.on_llm_end` 采集每次 LLM 调用的用量 → 带 traceId 结构化日志（模型名/in/out/total/成本估算/延迟）；ContextVar 桥接纯 ASGI 中间件的 traceId；挂载在模型构造参数，方法代理零影响
- **📊 Token 用量全链路呈现**：请求级累计器（`RequestUsage` + ContextVar，一次请求所有 LLM 调用自动归集）→ SSE `usage` 事件（interrupt 打断的对话同样照发）→ `chat_messages.usage JSONB` 落库（迁移 `0003_add_message_usage`）→ 前端消息下方展示"消耗 N tokens（输入/输出/调用次数）"。E2E 验证 SSE/DB/API 三处数据一致
- **📡 分阶段事件推送（Stream Mode 多路复用）**：`stream_mode=["messages", "updates"]` 同时订阅 token 流与节点完成增量，workflow 层归一化 `token`/`stage` 两类事件——SSE 实时推送"正在理解您的问题 → 识别为：法律咨询 → 正在检索相关案例 → 找到 N 条相关案例 → 正在生成回答"进度（running/done 状态），前端渲染进度行、正文输出后自动隐藏；interrupt 检测逻辑零改动
- **🛡️ LLM Fallback 容灾链（with_fallbacks）**：主/备 DeepSeek 双实例容灾，6 类网络/限流异常显式配全；对 `bind_tools` / `with_structured_output` 透明；流式 astream 在首个 chunk 前失败自动切换。规则兜底由应用层降级体系承担（intent 降级 HITL / SSE error 事件）
- **⚡ 混合检索并行化（asyncio.gather）**：BM25（扔线程池）与向量检索并行执行，延迟 sum→max（实测单次检索 ~15ms）；Chroma 过滤下推改用 `asimilarity_search`，同步调用不再阻塞事件循环
- **🔥 修复检索链路 3 个既有性能 bug**（API 层验证时暴露）：① `RetrievalAgent()` 在 5 处调用点请求级实例化 → 每次重新加载 568M cross-encoder 模型，新增 `get_retrieval_agent()` 进程级单例；② `CrossEncoder.predict()` 同步阻塞事件循环 → 扔 `asyncio.to_thread`；③ rerank 全长推理（默认 8192 上下文）→ `max_length=256` + 前缀截断。`GET /api/cases/search` 稳态延迟 20s+ → 9.3s
- **🚨 统一异常处理 + 错误码（RFC 9457 Problem Details）**：新增 `backend/app/exceptions/` 包，错误码注册表（`SYS_/AUTH_/CHAT_/CASE_/RAG_` 前缀）+ 业务异常基类（`AppException` 及领域子类）+ 全局异常处理器，所有错误响应统一为 `application/problem+json` 格式（`type/title/status/detail/instance` 标准字段 + `code/traceId` 扩展字段）
- **🔍 TraceId 全链路排查**：纯 ASGI 中间件为每个请求生成/透传 traceId（请求日志 + 响应头 `X-Request-ID` + 错误体三处携带），未捕获异常堆栈只进日志、对外只回 traceId
- **📡 SSE 错误通道**：流式端点（chat/stream、chat/resume、documents/generate/stream）错误以约定 `error` 事件传递（code + detail + traceId）
- **📐 Structured Output 元数据抽取（LegalAnswerMeta）**：QA 主链路落地"流式 + 结构化"混合方案——正文保持逐 token 流式（打字机效果），流结束后一次轻量结构化调用抽取结论/风险等级/引用法条，经 `meta` SSE 事件送达前端渲染答案卡片（风险配色 + 法条标签 + 一句话结论）。规避 `with_structured_output` 与流式输出的本质互斥（JSON 完整性 vs token 流）
- **💾 元数据持久化**：`chat_messages` 表新增 `meta JSONB` 列，回答元数据随消息一起落库，`GET /sessions/{id}/messages` 带出——刷新页面/加载历史会话时答案卡片不再丢失
- **🗄️ 数据库迁移体系**：启用 tortoise-orm ≥ 1.0 内置迁移 CLI（官方对 1.0+ 的推荐路径，替代 Aerich）。`database.py` 重构为标准 `TORTOISE_ORM` config dict（运行时与 CLI 单一配置来源）；存量库以 `migrate --fake` 登记基线 `0001_initial_baseline`（含 meta 列）；新增 `0002_add_message_list_index` 迁移（`chat_messages(chat_session_id, created_at)` 复合索引，优化历史消息查询）并走真实流程执行验证
- **🛡️ 结构化输出生产加固**：意图识别/信息充分性判断两处补齐容错——`.with_retry` 瞬时失败重试；意图识别失败降级为低置信度 qa 自动触发 HITL 澄清（失败走进人机协作而非报错）；防御 function_calling 模式拒答返回 `None` 的坑

### 修复

- **SSE 流信息泄漏**：原来把原始异常字符串 `{e}` 直接吐给用户（可能含 DB 连接串、模型路径），改为固定文案 + traceId
- **错误响应格式不一致**：裸 `HTTPException`（`{detail}`）、FastAPI 默认 422、框架 404 三种结构并存，前端无法统一处理
- **检索子图路由 KeyError**：`tools_condition` 映射键 `"end"` 应为 `"__end__"`，LLM 不调工具直接回答时崩溃 500（正常流程从不触发，多轮 interrupt/resume 后才暴露）

### 变更

- **参数校验错误状态码 422 → 400**：`SYS_002` 错误码 + `errors` 数组（field/message/type），422 语义留给业务规则校验
- **前端错误处理**：`client.js` 响应拦截器解析 problem 体（`app_code/app_message/trace_id`）；`chat.js`/`documents.js` 流式错误展示后端统一文案
- **API 错误响应结构变更**：`{"detail": "..."}` → `{"type", "title", "status", "detail", "instance", "code", "traceId"}`

---

## [0.2.0] - 2026-08-12

### 新增

- **🤝 Human-in-the-Loop 人机交互**：两个 HITL 检查点（意图确认 + 检索质量评估），基于 LangGraph `interrupt` API；前端新增 `InterruptCard.vue` 交互卡片；新增 `POST /api/chat/resume` 端点恢复中断会话
- **🛠️ Tool Calling + 参数校验**：`search_cases` Tool（Pydantic Schema + `field_validator` + 4 层错误处理），集成到 ReAct 检索子图
- **🧩 ReAct 检索子图**：4 节点子图（agent → tools → evaluate → finish），支持自动重试（3 轮）和 HITL 介入，替代原 `case_retrieval` + `check_retrieval` 两节点
- **📊 混合检索管线升级**：BM25 + 向量检索 + RRF（Reciprocal Rank Fusion，k=60）融合 + BGE-Reranker-v2-m3 精排
- **📐 Structured Output**：意图识别改用 `with_structured_output(IntentResult, method="function_calling")`，返回结构化意图 + 置信度 + 推理
- **📡 LangSmith 全链路追踪**：覆盖意图→检索→重排→生成全链路，配置统一为 `LANGSMITH_*` 前缀
- **📋 RAGAS 评估体系**：100 条标注数据集 + RAGAS 4 指标 + 自定义 LLM Judge（4 维度评估）
- **⚖️ 法条增量补充**：`supplement_laws.py` 增量补充 17+ 条文，`check` 字段防重复
- **🔄 filters 过滤**：`retrieve()` 支持简单等值 / `$contains` / `$in` / `$neq` 四种过滤操作符

### 修复

- **workflow.py 键名修复**：`message` → `messages`，修复 HumanMessage 丢失
- **model_client.py**：读取 `LLM_API_BASE` 配置，不再硬编码 DeepSeek API 地址
- **DeepSeek Structured Output 兼容**：改用 `method="function_calling"` 解决 400 错误
- **前端流式输出自动滚动**：同时监听消息条数 + 最后一条消息 content 长度
- **Windows 事件循环修复**：uvicorn 0.49.0 + psycopg async 兼容
- **条件边优化**：使用内置 `tools_condition` 替代手写路由函数，清理死代码

### 变更

- **分块策略优化**：法律文本 1000 字 chunk（overlap=100），案例文本 500 字（overlap=50）；法条 keywords 拼入 page_content 提升 BM25 命中率
- **ChromaDB 自动清空**：`build_index.py` 写入前自动清空旧索引
- **前端状态管理**：`chat.js` 新增 `pendingInterrupt` 状态和 `resumeInterrupt()` 方法

---

## [0.1.0] - 2026-07-10

### 新增

- ✨ **智能法律问答**：基于 LangGraph Agent 工作流的法律咨询对话，支持流式 SSE 输出
- 🔍 **案例检索**：通过 RAG（检索增强生成）技术检索相关法律案例，支持向量 + BM25 混合检索
- 📝 **法律文书生成**：支持生成民事起诉状、答辩状、律师函等法律文书
- 💬 **会话管理**：多轮对话历史持久化，基于 LangGraph Checkpointer（PostgreSQL）
- 🔐 **用户认证**：JWT 注册/登录认证系统
- 🎨 **前端界面**：基于 Vue 3 + Tailwind CSS 的现代化 Web 界面
- 🐳 **Docker 支持**：Docker Compose 一键启动 PostgreSQL + Redis 基础设施
