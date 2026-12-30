# TagIndex.cn — 站点框架（Astro）

[tagindex.cn](https://tagindex.cn) 的**前端框架源码**：Astro 5 + Tailwind CSS，静态输出（`output: 'static'`），
中英文双语站点（`/` 中文，`/en/` 英文），包含首页、工具/分类/标签/场景/对比/替代品页、搜索、
每日热点（daily）、数据 JSON 端点、提交收录页、隐私政策等页面的模板、组件、样式与构建期脚本。

> **这里不包含线上真实数据**：工具库（`tools.json`）、场景库（`scenes.json`）、每日热点内容、
> 每日数据包与工具 logo 图片、以及后台表单处理程序 `public/api/*` 都没有放进仓库。
> 仓库里的 `src/data/` 是 **示例数据（9 个 sample-* 工具 + 2 个示例场景 + 1 个空壳每日热点）**，
> 只用来演示字段结构与让 `npm run build` 能跑通。

## 快速开始

```bash
npm install
npm run dev      # 本地开发 http://localhost:4321
npm run build    # 构建到 dist/（postbuild 会生成 dist/sitemap.xml）
npm run preview  # 预览构建结果
```

Node 18+（开发时使用 Node 26）。当前示例数据下构建约 6–7 秒、生成 109 个页面。

## 目录结构

```
├── astro.config.mjs          Astro 配置（静态输出；稳定资源文件名 /css/*.css、/js/*.js）
├── tailwind.config.mjs
├── package.json              dev / build / preview / postbuild
├── public/
│   ├── favicon.svg  og-image.png  robots.txt
│   └── web.config            IIS 部署参考（HTTPS 跳转、301、缓存头、404 页、压缩）
├── scripts/
│   ├── gen_sitemap.js        构建后生成 dist/sitemap.xml（读 dist 页面目录）
│   ├── export_miniprogram.py 从 tools/scenes 导出小程序用的数据包（tools-app.js / scenes-app.js）
│   ├── fetch_logos.py        从工具官网抓官方 logo（apple-touch-icon / manifest / favicon / og:image）
│   ├── gen_og_image.py       用 PIL 生成社交分享图
│   ├── translate_en.py       批量翻译描述/标签等英文 sidecar（DeepSeek API，需环境变量）
│   ├── translate_en_inner.py 场景全文的英文翻译（同上）
│   ├── build_cn_ranges.py    从 APNIC 生成中国大陆 IPv4 段（服务端按 IP 切中英文用）
│   ├── seo_check.py / discover_tools.py   SEO 检查与工具入库辅助脚本
├── src/
│   ├── components/           Header / HeaderEn / Footer / SearchBar / HomeSearch / ToolCard / ToolLogo /
│   │                         TagCloud / DailyDay
│   ├── layouts/              BaseLayout.astro（中文）/ EnLayout.astro（英文）
│   ├── pages/                中文页面（含 /en/ 英文整套页面、/data/*.json.ts 数据端点）
│   ├── lib/                  tools.ts / content.ts / scenes.ts / en.ts / daily.ts / site.ts 数据访问层
│   ├── styles/               global.css / home.css
│   ├── scripts/              search-client.ts（首页与 /search 的客户端搜索）
│   └── data/                 示例数据（见下）
└── src/data/                 示例数据，真实数据请自行准备
    ├── categories.json       9 个分类（id / name / icon / color / description）
    ├── categories.en.json    英文分类描述
    ├── tags.json             标签词表（modality / platform / pricing / region / model / skill_level）
    ├── tools.json            工具（slug / name / nameCN / icon / url / category / description / features /
    │                         pricing / platform / region / model / skill_level / tags / added）
    ├── tools.en.json         slug → 英文描述
    ├── tags.en.json / features.en.json / models.en.json  中文 → 英文对照
    ├── logos.json            slug → { file, on_dark }，对应 public/logos/<file>
    ├── scenes.json           场景（id / type=role|task / emoji / label / tagline / title / description / h1 /
    │                         lead / quick / picks[{slug,fit,why,note}] / steps[{k,title,desc,slugs}] /
    │                         faq[{q,a}] / related / match / reviewed_at）
    ├── scenes.en.json        场景短名英文（id → label）
    ├── scenes.en.full.json   场景全文英文（与 scenes.json 同结构）
    └── daily/                每日热点：index.json（日期索引）+ topics.json（主题）+ YYYY-MM-DD.json（单日）
```

## 数据约定

- **工具**：`pricing` ∈ 免费 / 免费试用 / 付费 / 开源 / 按量计费 / 企业版；`region` ∈ 国内 / 海外 / 需科学上网；
  `skill_level` ∈ 零门槛 / 初级 / 中级 / 专业。站内**没有评分字段**，排序只看 `added`（新收录在前）与匹配度。
- **场景**：`picks` 里的 `slug` 必须在 `tools.json` 中存在；`quick.first/alt`、`steps[].slugs` 的 slug 必须在该场景 `picks` 内；
  `related` 是其它场景的 `id`。每个场景建议至少 1 个国内工具 + 1 个免费/开源工具。
- **每日热点**：没有当天数据的日子写 `sources: {ai:null,data:null,hot:null,movie:null}` 即可（页面有完整空值守卫）。
- 真实工具 logo 放 `public/logos/` 并写进 `logos.json`；抓不到就留空，页面回退为工具 emoji `icon`。
- 页面在构建期从 `src/data` 读取数据生成静态页；`/data/tools-search.json`、`/data/scenes-search.json` 等数据端点由
  `src/pages/data/*.json.ts` 在构建期生成（客户端搜索用）。

## 部署说明（参考）

站点是纯静态产物（`dist/`），可部署到任意静态主机。`public/web.config` 是给 IIS 的参考配置：
HTTPS 跳转、去掉 www、`App_Data` 屏蔽、静态资源缓存、404 页。若用 Nginx / Cloudflare Pages /
Vercel 等，按同等规则改写即可（需自行准备 404 页路由与缓存策略）。
`scripts/export_miniprogram.py` 是配套微信小程序（离线包）的数据导出脚本，依赖同级的 `tagindex-miniapp` 目录，可按需忽略。

## 说明

- 本仓库仅含站点框架与示例数据，**不含**线上工具数据库、场景正文、每日热点内容、工具 logo 图片、
  邮件/表单后端（`public/api/*` 与 `App_Data`）以及任何凭据/密钥。
- 页面里出现的 `hi@tagindex.cn` / `noreply@tagindex.cn` 是站点公开页面上的对外联系地址与系统发信地址（不是个人邮箱）。
- 代码以学习参考为目的提供，站点名称、文案与示例数据版权归 TagIndex.cn 所有。
