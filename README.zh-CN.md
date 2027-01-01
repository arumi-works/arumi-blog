# arumi-blog

[English](README.md) | [日本語](README.ja.md) | **简体中文**

一个 Agent Skill：让 AI 智能体帮你搭建、发布和维护不依赖 WordPress 的独立静态博客。文章以 Markdown 文件的形式存放在 GitHub 上，发布后的网站是纯 HTML。任何支持 Agent Skills 格式（`SKILL.md`）的 AI 智能体都可以使用，例如 Claude Code 和 Codex。

已收录于 [awesome-cloudflare](https://github.com/zhuima/awesome-cloudflare)。

**诚邀 2～3 位朋友试用。** 请按照[快速开始](#快速开始)搭建一个博客，然后通过[“提交试用反馈”表单](https://github.com/arumi-works/arumi-blog/issues/new/choose)，告诉我们你遇到了哪些问题。即使中途放弃也没关系，也欢迎非工程师参加。issue 是公开的，请不要写入令牌、密码或邮箱地址。

**第一次使用？** [新手指南（英语）](docs/getting-started.md)按顺序说明了如何准备账号、怎样向 AI 提要求、如何发布以及添加文章。只需要浏览器。

[**查看演示博客**](https://arumi-blog-demo.arumi-contact.workers.dev/)（日语）

![用这个 skill 制作的博客：电脑上的首页和手机上的文章页](docs/screenshot-en.png)

整个外观都可以在 `theme/` 里改。下面是让 AI 改成动效丰富的主题的例子（日语；文章和作者均为虚构，skill 中不包含这个主题）。

![动效丰富的主题示例：滚动时页面逐渐被奶油苏打填满，打开文章时图片会衔接过去](docs/motion-sample.gif)

[**体验一下**](https://arumi-blog-motion.arumi-contact.workers.dev/)

这一个改成了杂志风格（日语；文章和编辑部均为虚构，skill 中同样不包含这个主题；照片来自 Unsplash）。

![杂志风格的主题示例：大标题叠在照片上的首页，以及手机上的文章页](docs/yohaku-sample.jpg)

[**看一看**](https://arumi-blog-yohaku.arumi-contact.workers.dev/)

也可以用来制作公司网站。下面的例子用分类来组织案例、服务、公司介绍和专栏（日语；公司和案例均为虚构，skill 中同样不包含这个主题）。没有内置联系表单，请使用邮件链接或外部表单。

![公司网站示例：带有大标题和立体插图的首页，以及手机上的显示效果](docs/company-sample.jpg)

[**查看公司网站示例**](https://arumi-company-demo.arumi-contact.workers.dev/)

在 Claude Code 中，一条命令即可安装：

```
git clone https://github.com/arumi-works/arumi-blog ~/.claude/skills/arumi-blog
```

**博客属于你自己。** 你得到的是一个独立的文件夹：你的文章、你的设置，以及一个小型 Python 程序。即使删掉这个 skill，博客也能继续运行。你可以随时更换 AI：用 Claude 搭建，用 Codex 写文章，再用别的 AI 调整外观。

## 功能

- 文章、分类归档和按月归档、站内搜索、RSS、站点地图、文章目录、相关文章，以及面向搜索引擎的结构化数据
- 草稿和定时发布（默认每 6 小时运行一次发布流程；到达设定时间后，文章会在下一次发布流程运行时发布）
- 发布前检查。如果有未写完的标记、站内失效链接或缺失的图片，构建就会停止，不会发布任何内容。不检查指向其他网站的链接
- 生成发布文件时，会删除照片（jpg、png、webp、gif、avif）中的拍摄地点等元数据；如有无法删除的照片（heic、tiff 或损坏的文件），则不会发布。视频、PDF 和 SVG 中的信息不会删除。仓库中的原图仍保留这些信息，请注意仓库的可见范围
- 对于含有商品框（`:::product`）的页面，或含有指向你所列联盟推广域名的链接的页面，自动加上推广声明
- 发布前可以查看哪些 URL 会新增、变更或消失。更新程序时，不会改动文章、设置和外观；更新后也可以回滚到之前的版本
- 可以交接给另一个 AI：给 AI 看的规则和指南保存在博客自己的仓库里，没有之前的对话也能继续工作
- 从 WordPress 导入文章、页面和图片，并尽可能保留原来的 URL
- 从 GitHub 自动发布：

| 发布目标 | 状态 |
| --- | --- |
| Cloudflare Workers（静态资源，不是 Cloudflare Pages） | 标准 |
| GitHub Pages | 已验证（GitHub Free 仅限公开仓库） |
| 通过加密 FTP（FTPS）上传到虚拟主机 | 实验性 |
| 不使用 GitHub，原稿也存放在 Cloudflare（Cloudflare Artifacts） | 实验性 |

使用标准设置发布到 Cloudflare 时，页面和图片都[作为静态文件提供](https://developers.cloudflare.com/workers/static-assets/billing-and-limitations/)，因此即使有大量机器人访问，也不会消耗 Workers 的免费额度（每天 10 万次请求）（截至 2027 年 1 月）。

没有评论、会员和购物车功能，也没有管理后台。

> **如果读者在中国大陆：** 我们没有在中国大陆测试过访问情况，请先用一个小博客试一试。2023 年有用户反映 [`workers.dev` 域名被屏蔽，无法直接访问](https://github.com/maple3142/GDIndex/issues/206#issuecomment-1407354208)，使用 Cloudflare 时建议绑定自己的域名。也可以把网站上传到支持 FTPS 的虚拟主机（实验性）。按照阿里云的说明，网站托管在中国内地的服务器上需要 ICP 备案，托管在中国内地以外的服务器上则不需要（[ICP 备案的说明](https://help.aliyun.com/knowledge_detail/102270.html)）。另外，已完成 ICP 备案的网站，以及托管在中国内地以外但为中国内地提供服务的网站，都需要办理公安联网备案；后者须在网站开通之日起 30 日内办理（[公安联网备案的说明](https://help.aliyun.com/zh/icp-filing/basic-icp-service/the-public-security-network-for-record-and-cancellation)）。具体要求请向服务商确认。

## 语言

博客界面、示例文章和设置、程序的提示信息，以及给 AI 看的指南，都有英语和日语两种版本。创建博客时用 `--language` 选择。程序内部的注释是日语。

简体中文（`zh-CN`）目前支持博客界面的文字、中文字体和这份 README。示例文章和设置、提示信息以及指南会使用英语。分类名称、推广声明和 `pages/` 中的页面，可以让 AI 帮你翻译。

用其他语言写博客时，复制并翻译 `theme/strings.en.yaml` 这一个文件即可。程序的提示信息将以英语显示。

## 快速开始

如果你不是工程师，请先看[新手指南（英语）](docs/getting-started.md)。

用上面的命令安装后，直接告诉 AI（如果不是 Claude Code，请把文件夹放到该 AI 读取 skill 的位置）：

> 帮我做一个介绍绿植养护的中文博客，我想发布到 Cloudflare。

不用 AI 也可以运行：

```
python scripts/new_site.py ~/my-blog --name "我的博客" --url https://blog.example.net --language zh-CN --timezone Asia/Shanghai
cd ~/my-blog
python -m pip install -r requirements.txt
python blog.py preview
```

需要 Python 3.11.5 或更高版本。

## 已验证的内容

- v0.1.0，真实环境（2026 年 12 月）：从 GitHub Actions 发布到 Cloudflare，并在发布后的网站上确认了页面、搜索数据和重定向。搜索框的操作是在发布前的试作版上确认的
- v0.2.0（支持英语）至 v0.3.2，本地环境：运行全部测试，并分别用两种语言创建博客。对于 v0.3.0，还确认了更新用 v0.1.0 和 v0.2.2 创建的博客、恢复到之前的版本，以及从备份重建
- v0.3.2，使用一个 AI 的免费方案（2026 年 12 月 29 日）：在 Chromebook 的浏览器中使用 Google Antigravity 的免费方案（模型显示为 Gemini Helium），完成了全部四项工作：新建博客、写第一篇文章并发布到 Cloudflare、添加文章、修改文章。AI 总共工作了约 12 分钟，用掉了每周免费额度的 37%
  - 这只是用一个 AI 试了一次。其他免费 AI 不一定能做到同样的效果，免费额度和条件也可能变化
  - 并非全部由 AI 完成。GitHub 和 Cloudflare 的设置以及 PR 的合并由人来做。途中有三处不清楚的地方（没有 `main` 分支、令牌的权限、Secrets 的位置），是在另一个 AI（Claude）的指引下解决的。这三处之后已补充到指南中
- 从 WordPress 导入，使用为练习而搭建的真实 WordPress 7.2（2026 年 12 月）：约 130 篇文章，包含图片、视频、表格和日语 URL。尚未在安装了许多插件、长期运行的网站上试过
- v0.4.0 的发布设置，在 GitHub Pages 上发布真实博客（2026 年 12 月 30 日）：在发布后的网站上确认了页面、图片、日语 URL、搜索数据、RSS、旧 URL 的重定向和 404 页面。尚未在自定义域名上试过
- 用 Cloudflare 控制台的“Rollback”把已发布的博客恢复到之前的版本（2026 年 12 月 30 日）
- 不创建密钥的发布方式（在 Cloudflare 控制台选择 GitHub 仓库），在真实的 Cloudflare 上确认（2026 年 12 月 31 日，v0.6.0）：从私有仓库发布了示例博客，新文章会自动出现；检查未通过而停止构建时，已发布的博客保持原样。尚未在自定义域名和定时发布的设置下试过
- 交接给另一个 AI，使用 GitHub Pages 上的一个博客（2026 年 12 月 30 日，v0.5.0）：Google Antigravity 的免费方案接手了由 Claude 制作的博客，更新了程序并添加了一篇文章。随后 GitHub Copilot 的免费方案接手，修改了那篇文章并创建了 PR。没有把之前的对话交给任何一个 AI。URL 没有变化，前一个 AI 记录下来的文风也得到了保持
  - Copilot 未填写修改时间（`updated`）。从 v0.5.1 起，发布前运行 `changes` 就会提示这一点
  - 这只是用一个博客试了一次。AI 与 GitHub 的连接设置和 PR 的合并由人来做
- 不使用 GitHub 的方式（原稿存放在 Cloudflare Artifacts），在真实的 Cloudflare 免费方案上确认（2026 年 12 月 31 日，v0.8.0）：发布了示例博客，新文章约 50 秒后出现，可以在另一份副本中继续工作，也可以恢复到之前的状态。这只是用一个博客试了一次，所以仍标为实验性。尚未在自定义域名上试过，也没有试过迁移在 GitHub 上运营的博客
- 在该方式下，只把照片存放到 Cloudflare KV 的设置，已在免费方案上确认（2026 年 12 月 31 日，v0.9.0，实验性）：用一个博客发布了 130 张照片（37 MB），在另一份副本中继续工作，并把替换过的照片恢复为原来的照片。另外，在没有登记任何付款方式的另一个账户上，也能创建 Artifacts 和 KV，并发布带照片的博客。目前还没有长期使用的例子
- 仅在本地试过（实验性）：上传到虚拟主机

使用实验性功能之前，请先备份，并在安全的地方试用。

## 运行测试

```
python -m pip install -r assets/site/requirements.txt
python -m unittest discover tests
```

## 制作者

arumi-blog 由位于日本北九州市的小公司 [arumi LLC（合同会社アルミ）](https://arumi.works/) 制作。

## 许可证

[MIT](LICENSE)，© 2026 arumi LLC（合同会社アルミ）。博客中的文章和照片属于你自己。随博客附带的 `blogkit/`、`theme/` 等部分采用 MIT 许可证，请保留 `blogkit/LICENSE`。
