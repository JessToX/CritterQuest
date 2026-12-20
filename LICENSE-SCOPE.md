# CritterQuest V7.1 分项授权范围

[MIT](LICENSE) 只覆盖下表中可由 JessToX 授权的原创技术部分。混合文件按内容区分，文件位置或后缀不会改变[游戏内容许可](GAME-CONTENT.md)。

| 位置 | MIT 范围 | 继续单列的内容 |
| --- | --- | --- |
| README.md、player/README.txt | 安装、操作文件、打印和维护说明 | 规则复述、摆牌示例、成套配比和制作清单 |
| player/index.html | HTML 结构、导航、响应式与印刷 CSS | #first 的教学和 Q01、四个 .source 的规则及表格、牌面效果和订单表达 |
| player/guide.pdf | 可分离的原创排版 | 第 1 页教学和示例、第 2–5 页规则 01–16 节及清单。整份 PDF 不按 MIT 授权 |
| player/tabletop.pdf | 可分离的通用裁切网格和排版 | 第 1–3 页食物、第 4–5 页事件、第 6 页订单与筹码的游戏表达、卡牌设计与成套配置。整份 PDF 不按 MIT 授权 |
| qa/tabletop.py、qa/tabletop.css | 解析与生成流程、样式 | EFFECTS、各类牌面文字、组合与成套游戏数据 |
| qa/check.py、qa/test_pack.py | 校验与测试实现 | 规则引句、示例、牌面效果、订单与卡组表达 |
| qa/pack.py、qa/print.py、qa/render.cjs | 原创打包和渲染逻辑 | 输入和生成物依其内容分别适用原许可 |
| LICENSE、LICENSE-SCOPE.md、GAME-CONTENT.md、player/NOTICE.txt | 自有技术性说明 | 各许可正文与版权声明各自保留，未被重新授权 |

例如，可以在 MIT 条件下复用自有网页布局。若同时使用其中的订单配方与游戏文字，须另按游戏内容许可处理。这里不主张对抽象玩法、方法、单个数字或纯功能规则的排他权利。

## 独立权利与第三方

- 角色设计及美术保留原有独立授权，不随包提供，不将既有游戏展示许可扩大到独立印刷、改绘或再分发。
- 合作方插画、食物和硬币图等归各自权利人管理，未取得相应许可的素材不收录。无音频。
- 网页调用系统字体。两份 PDF 仅嵌入 Noto Sans SC 子集，保留 Adobe 版权行及保留名称 Source，见 [NOTICE](player/NOTICE.txt)、[上游 SIL OFL 1.1](https://github.com/google/fonts/blob/main/ofl/notosanssc/OFL.txt) 和 [SIL 文档嵌入说明](https://openfontlicense.org/ofl-faq/)。字体与构建依赖不转授为 MIT，未附独立字体或依赖包。
