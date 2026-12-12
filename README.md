# NG Job

> **User story:** A new grad can only apply to roles that require 0–1 years of experience. But job boards don't filter by required years — 3+ year listings are mixed in, so they waste time applying to jobs they can't get. NG Job filters by required experience, so they only see roles they can actually apply to.
>
> **User Story：** 应届生只能投 0–1 年经验的岗位，但招聘网站不按年限筛选——3+ 年岗位混在一起，投了才发现不合适，时间全浪费在无效申请上。NG Job 按所需年限筛选，只让你看到能投的岗位。

[English](#english) · [中文](#中文)

---

## English

### Why NG Job

**The story:** This started as a favor for a friend. He was applying to a lot of roles, but kept getting filtered out by "3+ years required" before he even had a chance — and it was wearing down his confidence. We wanted a tool that would surface the roles he could actually apply to, so instead of a wall of jobs he couldn't get, he'd see a short list of links worth his time. For him, it was less about saving time and more about keeping his confidence up.

**One-liner:** NG Job discovers and structures public job postings, with required years of experience as the core filter: Google search finds new Greenhouse postings, OpenAI extracts country, degree, experience, and skills, and GraphQL + Next.js make them searchable. Collection used to run on AWS Lambda + EventBridge, with the frontend/API on Vercel/EC2; retired in Dec 2026.

### Project status

- The hosted service was shut down on **2026-12-12**; this repo keeps the code for open-source / reproduction reference.
- Last collected record: **2026-04-30**; historical snapshot: **6,010 jobs** (2025-04-18 → 2026-04-30).
- The snapshot and deployment notes are not in this repo. For demo data, re-run the collector below or prepare your own `jobs.json`.

### What it does

Most job boards don't sort or filter by required years of experience. New grads and 0–1 year candidates waste time on 3+ year roles they can't get. NG Job extracts each posting's `min_years_required`, then filters by your experience ceiling so you only see links you can actually apply to.

The pipeline:

1. **Discover** — search Greenhouse job pages with Google Custom Search using a fixed list of job titles.
2. **Extract** — fetch each posting and use OpenAI with a fixed schema to extract structured fields.
3. **Normalize / dedupe** — derive a `{company}_{jobId}` key from the Greenhouse URL; skip existing jobs.
4. **Store** — write to DynamoDB.
5. **Display** — GraphQL returns all jobs; the Next.js frontend filters by search, country, job family, experience, degree, and skills.

Short version:

```text
Google Custom Search → OpenAI extraction → DynamoDB → GraphQL → Next.js
```

> The point is not "collect more" — it's "collect accurately by experience." `min_years_required` is the most important field in the pipeline.

### How it finds jobs

#### 1. Search

One Google Custom Search query per job title:

```text
site:https://job-boards.greenhouse.io "{job_title}"
-intext:"senior" -intext:"staff" -intext:"principal" -intext:"lead"
"inurl:/jobs/" -after:{recent_days}
```

- Up to **100 results per title** (10 per page × up to 10 pages).
- Runs once a day by default with `recent_days=1`, so it only looks at postings from the last day.
- 15 job families: software / fullstack / backend / frontend / ML / AI / application engineer; data scientist / data engineer; data / business / finance analyst; program coordinator; customer experience associate; product manager.

#### 2. Extraction

- Fetch the Greenhouse posting with `requests`, strip scripts/styles with `BeautifulSoup`, and cut the application form.
- Call OpenAI `gpt-4.1-nano` with `response_format` for a fixed schema.
- Prioritize `min_years_required` — this is the basis for experience filtering.
- Retry up to 2 times when `min_years_required` is empty; keep `null` if it is still missing.
- If the posting redirects to `?error=true` (expired / missing), mark it `not_found` and do not write it.

#### 3. Dedupe and write

- Parse `company` and `job_id` from the Greenhouse URL; primary key `{company}_{job_id}`.
- Run `BatchGetItem` on existing jobs first; skip anything already `extracted=true`.
- Write successful extractions to DynamoDB with `extracted=true` and `info_extract_date=today`.

#### 4. Display

- GraphQL: `listJobs` returns everything; `getJob(id)` returns one posting.
- The frontend filters in the browser:
  - **Search**: `job_title` / `company` / `job_location` / `job_family`
  - **Country**: the dropdown currently only offers **US** (the data has more countries, but the UI does not expose them)
  - **Job family**: multi-select, substring match
  - **Experience**: filter by `min_years_required` (falls back to `min_years_preferred`) for "≤ N years"
  - **Degree**: Bachelor / Master / PhD hierarchy
  - **Skills**: at least one of required / preferred must match
- Sort by `info_extract_date` descending.

### What each job contains

| Field | Description |
|---|---|
| `id` | `{company}_{jobId}`, Greenhouse primary key |
| `company` / `job_title` / `url` | Company, role title, original posting page |
| `job_family` | One of 15 fixed categories |
| `job_country` / `job_location` | Country / city (LLM-extracted) |
| `degree_required` / `degree_preferred` / `degree_fields` | Degree required / preferred / fields |
| `min_years_required` / `max_years_required` | **Core field**: required years; the frontend filters by 0 / 1 / 2 / 3 / 5 / 7 / 10 years |
| `min_years_preferred` / `max_years_preferred` | Preferred years |
| `skills_required` / `skills_preferred` | Skill lists |
| `info_extract_date` | Extraction date (also the discovery date) |
| `extracted` | Whether extraction succeeded |

### What it can find

- Jobs on **Greenhouse job boards only** (`job-boards.greenhouse.io`) that are indexed by Google.
- URLs containing `/jobs/`, publicly accessible.
- Titles in the 15 job families above.
- Posted within `recent_days`.
- Titles / descriptions must not contain senior, staff, principal, lead, sr. (see the false-positive note below).
- Up to 100 results per title.

### What it can't find / won't do

- **Non-Greenhouse sources**: Lever, Ashby, Workday, SmartRecruiters, company career pages, LinkedIn, Indeed, etc.
- **Pages not indexed by Google / behind login / anti-bot / expired**.
- **Titles outside the 15 job families**, even if the content matches.
- **Senior / staff / principal / lead roles are intentionally excluded** — a product choice, not a technical limit.
- **`-intext:` false positives**: Google also excludes postings whose body mentions "senior", "staff", etc., even if the title is junior.
- **Google Custom Search quota**: 100 free queries/day; 15 titles × up to 10 pages = 150 queries/day, so rate limits are possible. Failed requests are skipped, not retried.
- **LLM extraction is not guaranteed**: experience, degree, and skills can be missing or wrong; `null` is preserved rather than guessed.
- **The frontend fetches everything at once**: 6,010 jobs ≈ 5.6 MB filtered in the browser; no pagination / server-side filtering, so it will get slow as the dataset grows.
- **No resume matching or ranking** — there is no login/user account or resume data.

### Tech stack

- **Collector**: Python 3, requests, BeautifulSoup, OpenAI SDK, boto3, DynamoDB.
- **API**: Node.js, GraphQL Yoga, AWS SDK (DynamoDB).
- **Frontend**: Next.js 15, React 18, TypeScript, Tailwind CSS 4, shadcn/ui.
- **Historical infrastructure**: AWS Lambda + EventBridge Scheduler + DynamoDB + EC2 (GraphQL) + Vercel/EC2 (Next.js); later migrated to Tencent Cloud (local JSON snapshot) and shut down.

### Running locally

#### 1. Collector (`collector/`)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

export OPENAI_API_KEY=...
export GOOGLE_CSE_API_KEY=...     # Google Custom Search API key
export GOOGLE_CSE_ENGINE_ID=...   # Google Custom Search engine ID
export AWS_REGION=us-west-2

# Single title
python collector.py --job_title "software engineer" --num_results 10 --recent_days 1

# All titles
python run_all.py
```

Requirements:

- A DynamoDB table `job_postings` with partition key `id` (String).
- AWS credentials with `PutItem` / `BatchWriteItem` / `GetItem` / `BatchGetItem` permissions.

#### 2. GraphQL API

The API lives in `api/` and supports a JSON snapshot or DynamoDB:

```bash
cd api
npm install
JOBS_DATA_FILE=./data/jobs.json PORT=8100 node server.js
```

#### 3. Frontend

```bash
cd web
npm install
cp .env.example .env.local
# Default: http://localhost:8100/graphql
npm run dev
```

### Historical deployment

- **Collection**: a Python Lambda ran one job title per invocation; an EventBridge Scheduler triggered a scheduler Lambda that created one-time rules for each title.
- **Storage**: a DynamoDB table (On-Demand).
- **API**: GraphQL Yoga on an EC2 instance, reading DynamoDB.
- **Frontend**: Next.js on Vercel / EC2.
- **Later**: migrated to a Tencent Cloud server with a JSON snapshot + local GraphQL API; shut down on 2026-12-12.

> Known issue in the historical deployment: the EventBridge rules were missing the `lambda:InvokeFunction` permission for the collector Lambda, so the Lambda path never actually fired. The data at the time was produced by a cron on an EC2 instance running `run_all.py` directly. To reproduce, use the local setup above, or add the invoke permission.

### Repository layout

- `collector/`: Google CSE + OpenAI + DynamoDB collector.
- `api/`: GraphQL Yoga API (JSON snapshot or DynamoDB).
- `web/`: Next.js frontend.

### License

[MIT](./LICENSE) © 2026 NG Job contributors

---

## 中文

### 为什么做 NG Job

**这个故事：** 最开始是为了帮一个朋友找工作。他投了很多岗位，却总在「3 年以上经验」这一关被挡下来，慢慢开始怀疑自己。我们想做一个工具，先把真正适合他的岗位筛出来——让他每天看到的不是一堆够不着的职位，而是一小串「你可以投」的链接。对他来说，省时间是一方面，更重要的是多一点信心。

**100 字简介：** NG Job 自动发现并结构化公开招聘，核心是按「所需年限」收集和筛选职位链接：Google 搜索抓取 Greenhouse 新职位，OpenAI 抽取国家、学历、年限、技能，存库后用 GraphQL + Next.js 筛选展示。采集曾跑在 AWS Lambda + EventBridge，前端/API 在 Vercel/EC2；2026-12 已下线。

### 项目状态

- 线上服务已于 **2026-12-12** 关闭；本仓库保留代码，供开源 / 复现参考。
- 最后一条采集数据：**2026-04-30**；历史快照 **6010 条**（2025-04-18 → 2026-04-30）。
- 数据快照与部署记录不在本仓库内；需要 demo 数据时，可用下面的采集器重新生成，或自行准备一份 `jobs.json`。

### 它做什么

市面上的招聘页大多不按「所需年限」排序或筛选。应届生、0–1 年经验的求职者，会在大量 3+ 年岗位里浪费投递时间——投了才发现自己根本不合适。NG Job 先抽取每条职位的 `min_years_required`，再按你的年限上限过滤，只留下你能投的职位链接。

实现上是一条流水线：

1. **发现**：按固定 job title 列表，用 Google Custom Search 搜索 Greenhouse 职位页。
2. **抽取**：抓取职位页正文，用 OpenAI 按固定 schema 抽取结构化字段。
3. **归一化 / 去重**：Greenhouse URL → `company_jobId` 主键；已存在的跳过。
4. **存储**：写入 DynamoDB。
5. **展示**：GraphQL 返回全部职位；Next.js 前端做搜索、国家、job family、经验、学历、技能筛选。

最短版：

```text
Google Custom Search → OpenAI 抽取 → DynamoDB → GraphQL → Next.js
```

> 核心不是「多收集」，而是「按年限收得准」：`min_years_required` 是整条链路最重要的字段。

### 它怎么找到工作

#### 1. 搜索

每个 job title 一条 Google Custom Search 查询，核心形式：

```text
site:https://job-boards.greenhouse.io "{job_title}"
-intext:"senior" -intext:"staff" -intext:"principal" -intext:"lead"
"inurl:/jobs/" -after:{recent_days}
```

- 每个 title 最多取 **100 条**（Google 每页 10 条 × 最多 10 页）。
- 默认每天跑一次，`recent_days=1`，只看最近一天新出现的职位。
- 15 个 job family：software / fullstack / backend / frontend / ML / AI / application engineer；data scientist / data engineer；data / business / finance analyst；program coordinator；customer experience associate；product manager。

#### 2. 抽取

- 用 `requests` 抓取 Greenhouse 职位页，`BeautifulSoup` 去脚本 / 样式，并切掉申请表单部分。
- 调 OpenAI `gpt-4.1-nano`，用 `response_format` 固定 schema 输出。
- 重点抽取 `min_years_required`——这是后续按年限筛选的基础。
- `min_years_required` 为空时最多重试 2 次；仍为空则保留 `null`。
- 职位页重定向到 `?error=true`（已过期 / 不存在）时，记为 `not_found`，不写库。

#### 3. 去重与入库

- Greenhouse URL 解析出 `company` 和 `job_id`，主键 `{company}_{job_id}`。
- 先 `BatchGetItem` 查已存在的职位；已 `extracted=true` 的跳过。
- 抽取成功的职位写入 DynamoDB，带 `extracted=true` 和 `info_extract_date=今天`。

#### 4. 展示

- GraphQL：`listJobs` 一次返回全部职位；`getJob(id)` 取单条。
- 前端在浏览器里筛选：
  - **搜索**：`job_title` / `company` / `job_location` / `job_family`
  - **国家**：目前下拉只提供 **US**（数据里有更多国家，但 UI 未展开）
  - **job family**：多选，子串匹配
  - **经验**：按 `min_years_required`（缺失时用 `min_years_preferred`）过滤「≤ N 年」
  - **学历**：按 Bachelor / Master / PhD 层级过滤
  - **技能**：required / preferred 里至少命中一个
- 按 `info_extract_date` 倒序。

### 每条职位包含什么

| 字段 | 说明 |
|---|---|
| `id` | `{company}_{jobId}`，Greenhouse 主键 |
| `company` / `job_title` / `url` | 公司、职位名、原始职位页 |
| `job_family` | 15 个固定类别之一 |
| `job_country` / `job_location` | 国家 / 城市（LLM 抽取） |
| `degree_required` / `degree_preferred` / `degree_fields` | 学历要求 / 偏好 / 专业 |
| `min_years_required` / `max_years_required` | **核心字段**：必需经验年限；前端按它过滤 0 / 1 / 2 / 3 / 5 / 7 / 10 年 |
| `min_years_preferred` / `max_years_preferred` | 偏好经验年限 |
| `skills_required` / `skills_preferred` | 技能列表 |
| `info_extract_date` | 抽取日期（也是「发现日期」） |
| `extracted` | 是否已成功抽取 |

### 哪些工作能找到

- **只在 Greenhouse job boards**（`job-boards.greenhouse.io`）上、且被 Google 索引的职位。
- URL 含 `/jobs/`，页面公开可访问。
- 标题属于上面 15 个 job family。
- 发布时间在 `recent_days` 内。
- 标题 / 正文不含 senior、staff、principal、lead、sr. 等词（见下面的误伤说明）。
- 每个 title 最多 100 条。

### 哪些找不到 / 系统做不到

- **非 Greenhouse 的招聘源**：Lever、Ashby、Workday、SmartRecruiters、公司自建 career page、LinkedIn、Indeed 等。
- **未被 Google 收录 / 需要登录 / 反爬 / 已过期**的职位页。
- **标题不在 15 个 job family 内**的职位（即使内容匹配）。
- **senior / staff / principal / lead 被主动排除**——这是产品选择，不是技术限制。
- **`-intext:` 会误伤**：正文里出现 “senior”“staff” 等词的职位也会被 Google 排除，哪怕标题是 junior。
- **Google Custom Search 配额**：免费 100 次 / 天；15 个 title × 最多 10 页 = 150 次 / 天，可能被限流。代码会跳过失败请求，不会自动补跑。
- **LLM 抽取不保证准确**：年限、学历、技能可能缺失或误判；`null` 会保留，不会瞎填。
- **前端一次性拉全量**：6010 条约 5.6 MB，在浏览器里筛选；没有分页 / 服务端筛选，数据量再大就会慢。
- **不做简历匹配、不排序推荐**——没有登录 / 用户体系，也没有简历数据。

### 技术栈

- **采集器**：Python 3、requests、BeautifulSoup、OpenAI SDK、boto3、DynamoDB。
- **API**：Node.js、GraphQL Yoga、AWS SDK（DynamoDB）。
- **前端**：Next.js 15、React 18、TypeScript、Tailwind CSS 4、shadcn/ui。
- **历史基础设施**：AWS Lambda + EventBridge Scheduler + DynamoDB + EC2（GraphQL）+ Vercel/EC2（Next.js）；后期迁到腾讯云（本地 JSON 快照）后下线。

### 本地运行

#### 1. 采集器（`collector/`）

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

export OPENAI_API_KEY=...
export GOOGLE_CSE_API_KEY=...     # Google Custom Search API key
export GOOGLE_CSE_ENGINE_ID=...   # Google Custom Search engine ID
export AWS_REGION=us-west-2

# 单个 title
python collector.py --job_title "software engineer" --num_results 10 --recent_days 1

# 全部 title
python run_all.py
```

需要：

- DynamoDB 表 `job_postings`，分区键 `id`（String）。
- AWS 凭证具备 `PutItem` / `BatchWriteItem` / `GetItem` / `BatchGetItem` 权限。

#### 2. GraphQL API

API 在 `api/`，支持本地 JSON 或 DynamoDB：

```bash
cd api
npm install
JOBS_DATA_FILE=./data/jobs.json PORT=8100 node server.js
```

#### 3. 前端

```bash
cd web
npm install
cp .env.example .env.local
# 默认 http://localhost:8100/graphql
npm run dev
```

### 历史部署（我们当时怎么跑的）

- **采集**：Python Lambda 每次跑一个 job title；EventBridge Scheduler 每天触发一个调度 Lambda，由它创建各 title 的一次性规则。
- **存储**：DynamoDB 表（On-Demand）。
- **API**：EC2 上的 GraphQL Yoga，读 DynamoDB。
- **前端**：Next.js，部署在 Vercel / EC2。
- **后期**：迁到腾讯云服务器，用 JSON 快照 + 本地 GraphQL API；2026-12-12 下线。

> 历史部署有一个已知问题：EventBridge 规则调用采集 Lambda 的 `lambda:InvokeFunction` 权限漏配，Lambda 路径实际没有成功触发；当时的数据由一台 EC2 上的 cron 直接跑 `run_all.py` 产生。复现时请用上面的本地运行方式，或补上 invoke 权限。

### 目录结构

- `collector/`：Google CSE + OpenAI + DynamoDB 采集器。
- `api/`：GraphQL Yoga API（本地 JSON 或 DynamoDB）。
- `web/`：Next.js 前端。

### License

[MIT](./LICENSE) © 2026 NG Job contributors
