# 长生天 · 草原诸族时序图 / Tengri — A Steppe Atlas

前 700 年至 1925 年，北亚—图兰草原上政权兴替的可交互时序地图。单页、无后端、无外部依赖（除地形底图一张 JPEG）。

在线演示：<https://ecn24vnnjjss.doubao.link/app/app_17m0c7603d6>

## 是什么

一张会随时间走的草原地图。底部时间轴从「前 700」拉到「1925」，疆域、都城、关隘、路线、底图季节一起变：

- **政权时序**：90 个政权、108 段疆域形状、19 个历史阶段，按族属着色（匈奴 / 突厥 / 蒙古 / 通古斯 / 乌拉尔 / 伊朗 / 日耳曼 / 定居）。
- **季节底图**：底图颜色随中亚诸族的盛衰换季 —— 蒙古帝国时是盛夏的浓绿，走到 20 世纪初是雪野。切换用 smoothstep 缓动 + 逐帧补间，不是硬切。
- **旁白与纪事**：19 段时序旁白，103 条纪事按世纪折叠。
- **城池沿革**：点城看它历代守城者与年份分段。
- **名关 / 路线 / 人物 / 战役**：10 处关隘、3 条古道漫游（丝路北道、漠北台站、伊犁粮道）、28 位人物轨迹、20 场战役。
- **识图挑战**：5 题，按年份认政权。
- **四语**：中文 / Русский / Oʻzbek / Қазақ，UI、地名、山川、纪事、旁白全量切换。
- **导出**：年表 CSV、当前视图 PNG、带年份的 hash 链接。

## 目录

```
index.html          可直接打开的成品页（地形图外链到 assets/terrain.jpg）
assets/terrain.jpg  2400×1262 地形底图（DEM 渲染，LAEA 投影）
src/template.html   页面模板（UI + 全部前端逻辑，__GEO__/__DATA__/__TERRAIN__ 占位）
src/data.js         政权 / 纪事 / 人物 / 战役 / 旁白数据
src/geo.js          疆域形状与经纬度投影数据
src/build.py        打包：模板 + 数据 + 底图 → 单文件 HTML
src/terrain5.py     DEM 拼接 + 分层设色 + 晕渲，渲染地形底图
src/check_overlap.py 校验：同级政权疆域不得重叠
```

## 重新构建

需要 Python 3 + numpy + pillow。

```bash
python src/check_overlap.py          # 先校验疆域无重叠
python src/build.py                  # 产出单文件 HTML（底图以 base64 内嵌）
```

`src/build.py` 读取同目录的 `template.html`、`geo.js`、`data.js`、`assets/terrain.jpg`，替换三个占位符。重绘底图需先准备 DEM（本仓库未附带，见 `terrain5.py` 顶部注释的瓦片源）。

## 数据与史观

疆域取大势，不作边界主张；割据期按势力分色，统一王朝单色，不用彩色块相互叠压。年代取通行纪年，异说并列在「异文」面板里。

## 许可

代码 MIT。史实与文字内容 CC BY 4.0。底图由 SRTM/Mapzen terrarium DEM 渲染，原始高程数据为公有领域。
