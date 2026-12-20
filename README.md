# CritterQuest V7.1

**中文实体桌游，2–4 人。**

下载玩家 ZIP 后完整解压，双击 `index.html`。若使用源码包，请打开 [player/index.html](player/index.html)。网页供离线教学与查阅，实际出牌在桌上进行。

- 有牌时，跟着[规则与速查](player/guide.pdf)第 1 页走完 Q01。演示后重新洗牌。
- 没有牌时，把[文字打印稿](player/tabletop.pdf)的 6 页各印一次。用 A4 不透光纸，单面、实际大小 100%。前三页相同也都要印。右下留空格不入牌堆，订单背面统一标“单”。

## 分项授权

**MIT 只适用于 JessToX 有权授权的自有界面实现、样式、版式、工具及技术维护说明。** 参见 [LICENSE](LICENSE) 和[逐文件范围](LICENSE-SCOPE.md)。

规则和卡牌设计、卡牌及订单表达、配方、示例与组件清单单列，网页、PDF 和代码中的副本同样排除在 MIT 外。[游戏内容许可](GAME-CONTENT.md)沿用既有非商业条款。对抽象玩法本身不主张排他权利。

角色美术和合作方素材不随包提供。PDF 嵌入的字体适用各自许可。[离线声明](player/NOTICE.txt)含游戏内容条款、字体署名及限定范围的 MIT 正文。

## 授权联系

- 作者首选 jesstox09@outlook.com
- 抄送或备用 jessdot@dotmail.com

所有额外授权均由作者本人审批。向任一邮箱发信或收到自动回复均不代表获批。

## 维护

在项目根目录使用 Python 3.12、pypdf 6.21.4 和 pdfplumber 0.11.9。玩家无需安装这些工具。

```sh
python3 -B qa/check.py player
python3 -B qa/test_pack.py -v
python3 -B qa/pack.py ../critterquest-output
```

只打包 player 下五个普通文件。保留旧版，改用新的空输出目录。规则正文在网页四块 .source 中，订单表位于第 14 节。牌面生成逻辑见 qa/tabletop.py，裁切版式见 qa/tabletop.css。重印另需 fonttools 4.69.1、Node 24、playwright-core 1.62.1、Chrome 与通过脚本指纹核验的 [Noto Sans SC 可变字体](https://github.com/google/fonts/tree/main/ofl/notosanssc)。运行 `python3 -B qa/print.py NotoSansSC.ttf ../proof` 输出两份校样。先核对正文、牌面和授权，再逐页验收。不要把工具或字体文件放入 player。
