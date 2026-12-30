# TagIndex.cn

[tagindex.cn](https://tagindex.cn) 的**前端框架源码**：Astro 5 + Tailwind CSS，静态输出（`output: 'static'`），
中英文双语站点（`/` 中文，`/en/` 英文），包含首页、工具/分类/标签/场景/对比/替代品页、搜索、
每日热点（daily）、数据 JSON 端点、提交收录页、隐私政策等页面的模板、组件、样式与构建期脚本。
 `src/data/` 是 **示例数据（9 个 sample-* 工具 + 2 个示例场景 + 1 个空壳每日热点）**。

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


## 说明

- 代码以学习参考为目的提供，站点名称、文案与示例数据版权归 TagIndex.cn 所有。
