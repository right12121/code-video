# 风格参考库

用法：让用户点名一个风格或给一条参考视频，比让他描述风格有效得多。先在下面找到对应家族，把「视觉特征」「运动」两段改写成这次的具体要求写进分镜；有参考视频就抽帧对照（`node scripts/contact.mjs ref.mp4 -n 16`）。代表作链接都是推特原帖，需要细看时可下载后抽帧（下载前说明来源和大小）。

汇报适配度是按「企业汇报 / 答辩」场景评的：高 = 能承载信息又不像 PPT；中 = 适合做开场、过场或某一段；低 = 只适合片头片尾或娱乐内容。

## 风格家族

### 速查

| 家族 | 一眼识别 | 代表作 | 答辩适配 |
|---|---|---|---|
| 1. 纸本涂鸦讲解 · Sketchnote Explainer | 米白方格纸、抖动墨线、彩铅排线、吉祥物、站点标签 | @akokoi1 @addyosmani @Alex_ybuild | 高 |
| 2. 博物馆展签扁平科普 · Museum-Label Flat Vector | 扁平矢量 + 细描边、每章换底色、左下比例尺、衬线展签卡 | @devteamdrew | 高 |
| 3. 蜡笔纸艺绘本 · Crayon & Paper Storybook | 蜡笔/彩铅笔触、纸纤维、撕纸或水彩剪纸、角色故事 | @claudeai @kevin_t_ngo @ring_hyacinth | 中 |
| 4. 传统媒材生成 · Generative Traditional Media | 水墨、水彩、铅笔、Riso 逐笔生成，固定机位，几乎无字 | @AxtonLiu @thebuggeddev @akiy_8 | 低（片头片尾除外） |
| 5. 编年史画卷 · Chronicle Documentary | 每个阶段一种画风、时代标签、双语逐字字幕、长叠化、家谱收尾 | @ZhuiDao760 | 高 |
| 6. 瑞士 HUD 动效 · Swiss HUD Showreel | 朱红/黑/奶油、四角等宽小字、超粗大写字、卡拍硬切 | @stephanlivera @leodavincs3 @himanshutwtxs | 中 |
| 7. 大数字战报 · Big-Number Stat Reel | 一屏一个巨型数字、等宽口径小字、滚动计数、数字总览网格 | @superalesha @lennysan @HiTw93 | 高 |
| 8. 浅色产品 UI 编排 · Light Product UI Choreography | 暖浅灰画布、真实界面、光标驱动、单形状形变 | @xingbugengming @op7418 @lennysan | 高 |
| 9. 暗场科技发布 · Dark Tech Keynote | 近黑底、品牌色辉光、曲速星空、地平线弧光、粒子 logo | @HiTw93 @dshukertjr @op7418 | 中 |
| 10. 暗场知识可视化 · Dark Knowledge Visualization | 纯黑底发光数据（粒子、矩阵、弧线），或深藏青讲解页 | @wolfie_ @dotey | 中 |
| 11. 3D 实物与微缩场景 · 3D Objects & Dioramas | 暗场聚光 3D 模型 + 编号引线；逐级缩放；微缩底座；搭建日志 | @akokoi1 @lucian__03 @NFT_Chen | 中 |
| 12. 动漫与复古游戏 MV · Anime & Retro-Game MV | 动漫角色、网点或像素、放射光芒、卡拍快切 | @donaldjewkes @pleometric @sankakuten91256 | 低 |
| 13. 风格画廊 · Style Gallery | 同一主体和构图，逐段换画风，画框和字体一起换 | @leo114119 @Y_Jehoash @chetaslua | 中 |
| 14. 生成素材 + 代码包装 | 生图或生视频当底片，代码做取景框、小票、终端窗等设计层 | @dingyi @xingbugengming @garrytan | 中 |
| 15. 终端与字符画 · Terminal & ASCII | ASCII 点阵、琥珀单色、CRT 扫描线、打字机字幕 | @PTrubey @dingyi | 低 |
| 16. 交互实验台录屏 · Interactive Lab | 剖面外壳、参数滑块、实时读数，脚本操作后录屏 | @RyanSael @konstantinsaifo @claudeai | 高 |
| 17. 纸拼贴解说 · Vox-Style Paper Collage | 撕纸边、胶带、档案照片、红线连接、物件翻页揭示 | @OriSilver | 高 |
| 18. 产品解剖图 · Product Anatomy Reveal | 纸底图纸框、等轴线框、爆炸拆解带运动模糊、推到接口微距 | @0xMovez @dingyi | 高 |

### 1. 纸本涂鸦讲解 · Sketchnote Explainer

- **视觉特征**：米白纸底（约 #F5F0E7），叠一层极淡的方格纸线；或换成 45° 宽斜条纹（奶油 #EDE4CC 与浅蓝灰 #C6D0CD 或浅黄 #E9DBA2 交替）。所有图形用略抖、端点不闭合的深灰手绘墨线（2–3px）；填色用彩铅斜线排线，不用平涂；色板为薄荷绿、奶油黄、樱粉、雾蓝，红色只做强调。一个贯穿全片的简笔吉祥物（方头小机器人）。标题是手写感斜体加粉红手绘下划线，中文也用手写感字体；左上角彩色小标签写「STOP 01 · 日期」，右上角编号圆点显示进度。数据放进手绘描边卡片（大数字 + 一行说明 + 排线底色），流程用图标节点、箭头和绿色对勾，关键结论用绿色橡皮章"盖"上去。底部固定一个圆角描边字幕框：一行中文 + 一行小号英文。
- **运动**：几乎不硬切（@akokoi1 四分钟零硬切），元素按阅读顺序依次画出或弹入，印章先放大再回弹；路线图段镜头沿弯曲道路跟随吉祥物前进。讲机制时切到深藏青（约 #1F1C3B）蓝图网格页，用细亮蓝线画节点树，再用白闪切回纸面（@addyosmani，约 25 次切换/分钟）。
- **变体（手绘 UI 演示）**：同样的粗描边 + 粉彩平涂画一个软件界面，吉祥物在界面里拖拽、点按，中间的手机预览放漫画贴纸大字（「WAIT FOR IT」「NAILED IT!」），见 @Alex_ybuild。
- **代表作**：[@akokoi1](https://x.com/akokoi1/status/2102950749240181000)、[@addyosmani](https://x.com/addyosmani/status/2103009037164110327)、[@Alex_ybuild](https://x.com/Alex_ybuild/status/2102575484311830613)
- **适合**：公司或产品路线图、战略拆解、流程讲解、技术科普、年度复盘
- **答辩适配：高**。站点、编号、进度三套结构正好对应"这一年做了哪几件事"，信息密度高仍然好读；手绘质感没有 PPT 味，也不失正式。吉祥物要克制，不能抢内容。
- **英文关键词**：sketchnote explainer, hand-drawn wobbly ink lines, colored-pencil hatching, graph paper, mascot, roadmap stops, rubber stamp

### 2. 博物馆展签扁平科普 · Museum-Label Flat Vector

- **视觉特征**：扁平矢量插画，近黑细描边（1.5–2px）+ 轻微纸张颗粒。每章换一个饱和底色：深青约 #25424A、暗紫约 #201437、钴蓝约 #0B1E62、明黄墙面、电路板绿；开场和结尾回到奶油纸底（约 #ECE5D0）。左上角小方框章节标签（「03 · PURIFY」：编号 + 衬线大写词）；左下角比例尺（「SCALE 1 m」「SCALE 10 nm」）随镜头缩放实时变化；说明文字放在奶油色小卡片里，衬线字体，像博物馆展签，一张卡只写一句话或一组对比数据（「Intel 4004: 2,300 transistors / one AI processor: 208 billion」）。主角吉祥物很小地出现在场景里，提供尺度感。
- **运动**：以"穿越尺度"的连续缩放为主（从矿石一路推进到原子），约 5 次硬切/分钟，平均镜头 11 秒；换章时整屏换底色。
- **代表作**：[@devteamdrew](https://x.com/devteamdrew/status/2103523994440012086)
- **适合**：技术原理、产业链、"从 A 到 B"的演化过程、工程背后的故事
- **答辩适配：高**。能把一项业务讲成逐章推进的工程故事，展签卡片承载数据又不像 PPT；插画工作量大，章节数要控制。
- **英文关键词**：flat vector editorial illustration, museum caption cards, chapter tags, live scale bar, powers-of-ten zoom, paper grain

### 3. 蜡笔纸艺绘本 · Crayon & Paper Storybook

- **视觉特征**：暖米白纸底（约 #F3EFE0）带纸纤维颗粒；角色和物件用彩铅/蜡笔笔触填色，笔触方向可见、边缘留白，轮廓是略粗的深褐或深灰手绘线；低饱和暖色（砖橙、雾蓝约 #B2C3CC、草绿、西瓜红），夜景换靛蓝（约 #31307A）；构图简单，一个主体、大留白；可叠一层蓝色细线"设计笔记"（黄金螺旋、虚线轨迹、计数划痕），见 @claudeai。
- **变体 A 撕纸拼贴**（@ring_hyacinth）：多层撕纸毛边叠出藏青夜空（约 #16203E）和城市天际线，角色是带白色描边的贴纸，文字只有竖排书法。
- **变体 B 水彩剪纸 MV**（@other__reality）：角色像剪纸木偶，背景水彩晕染 + 暗角 + 颗粒，歌词放在底部深色圆角胶囊里，右上角放一个随剧情上升的仪表。
- **变体 C 长卷成长史**（@hylarucoder）：细线手绘 + 网点/水彩填色，角色沿一条"时间线树枝"成长，日期和版本号当标签，右上章节名，左上第一人称旁白。
- **运动**：角色有挤压拉伸、卡通速度线和弧线轨迹；节奏跨度大，@kevin_t_ngo 约 3 次切换/分钟，@claudeai 约 47 次/分钟。
- **代表作**：[@claudeai](https://x.com/claudeai/status/2102471866635919731)、[@kevin_t_ngo](https://x.com/kevin_t_ngo/status/2103482164193165711)、[@ring_hyacinth](https://x.com/ring_hyacinth/status/2102986085328716066)
- **适合**：品牌情感片、节日祝福、吉祥物故事、产品成长史
- **答辩适配：中**。适合开场、结尾的情感段，或用 @hylarucoder 的"成长长卷"讲个人与业务的成长；整片都用会显得童趣，信息承载不够。
- **英文关键词**：crayon texture, colored-pencil storybook, torn paper collage, watercolor cutout animation, paper grain, children's book illustration

### 4. 传统媒材生成 · Generative Traditional Media

- **视觉特征**：画面就是作画过程：固定机位、一张画布，笔触逐笔累积，几乎没有文字。常见媒材：
  - 水墨（@AxtonLiu）：宣纸底约 #E2DED2，淡墨远山→主峰勾线→皴擦、点苔→松树、渔舟、飞鸟→朱砂红日→竖排题诗→红印，大量留白
  - 水彩（@thebuggeddev）：米白水彩纸约 #EEE6D8，湿画法晕染的树冠随季节换色，夜晚靛蓝天空配暖黄窗光，右下角手写小写标签
  - 铅笔起稿（@ALSK_ai）：笔尖带橙色光点，先画构图辅助线，再线稿，再上色成插画
  - Riso 孔版印刷（@akiy_8）：只用朱红约 #C9261D、近黑约 #291714、奶油三色，网点 + 套色错位 + 纸面噪点
  - 生成纹理（@Tz_2022）：同一个剪影轮换十几种纹理（排线、迷宫线、马赛克、地铁线路图、伊斯兰几何）
  - 复古照片拼贴（@koldo2k）：棕褐胶片颗粒 + 暗角，漂浮的怀表、礼帽、鲸，物件带白色纸边，穿过圆形画框无限推进
- **运动**：多数零硬切，靠笔触生长、晕染扩散、慢叠化或一镜到底推进；@Tz_2022 例外，约每秒一切。
- **代表作**：[@AxtonLiu](https://x.com/AxtonLiu/status/2103288413969621231)、[@thebuggeddev](https://x.com/thebuggeddev/status/2103192913140469762)、[@akiy_8](https://x.com/akiy_8/status/2103434383218872503)
- **适合**：片头片尾、标题或 logo 被"画出来"、章节过场、艺术短片
- **答辩适配：低（片头片尾除外）**。做 5–10 秒开场或结尾很出彩（例如水墨写出名字、水彩画出一年四季），但承载不了信息。
- **英文关键词**：generative ink wash painting, watercolor bloom, pencil sketch to color, risograph halftone with misregistration, vintage surreal collage, infinite zoom

### 5. 编年史画卷 · Chronicle Documentary

- **视觉特征**：每个阶段一张电影剧照感的画面，画风随时代切换（洞穴壁画、金色齿轮机、波斯细密画、水墨卦象、织布机、包豪斯几何、台灯下的打字机、雪中建筑、围棋落樱、黄昏椋鸟群），整体暖琥珀到深褐（约 #0F0703–#B25A1C）；左上角时代标签（衬线大写「C. 40,000 BCE」+ 下方中文小字）；底部居中中英双语字幕（中文宋体 + 英文小号斜体），逐字打出；片名用高反差衬线（Didone 类，如 Didot、Bodoni），「OPUS」的 O 里一颗橙色星芒；结尾把各阶段串成一张"家谱"：奶油底（约 #F6F3E1）+ 墨线分叉 + 红梅节点标注每一代，最后回到开场画面落版。
- **运动**：全片零硬切，一秒以上的长叠化，镜头缓推，平均一个画面十几秒。
- **代表作**：[@ZhuiDao760](https://x.com/ZhuiDao760/status/2103021627613315183)
- **适合**：品牌史、个人或团队成长史、里程碑叙事、发布会开场
- **答辩适配：高（叙事段）**。"我的几个阶段"每段一个时代画面加一句旁白，结尾用成长树收束；该片的写实绘画画面纯代码很难画出，只用代码时改用可程序化的画风（参照该片的包豪斯几何、水墨卦象、家谱三段）。
- **英文关键词**：chronicle documentary, era-specific art styles, serif era labels, bilingual typewriter subtitles, slow cross-dissolve, family-tree finale

### 6. 瑞士 HUD 动效 · Swiss HUD Showreel

- **视觉特征**：四角 L 形取景框，四角是极小的等宽字 HUD（仪表式信息层）：左上「品牌 / MOTION REEL · 2026」，右上「120 BPM」，左下时间码或帧计数「KARE 038 / 900」，右下节拍方块和章节「02 · KINETIC TYPE」。2–3 色：朱红（约 #EE4938 或 #EF4C21）、近黑（约 #0D0D10）、暖奶油（约 #F0EEE5 或 #ECE7DB），可加群青（约 #2E2EF4）做第二强调。字体为超粗或超宽无衬线全大写，配意大利体衬线点缀（「is a」「motion designer」），结尾是「名字 + 朱红句点」。常用模块：弹跳球挤压拉伸（带洋葱皮残影）、缓动曲线对比表、纯色底上的整屏单词、重复单词墙中高亮一个、Truchet 拼贴（四分之一圆弧方块随机旋转拼成的连续曲线）、点阵或粒子星系、虹彩液态球、条纹欧普图形。
- **运动**：卡节拍硬切 24–60 次/分钟（平均镜头 1–2.5 秒）；横向运动模糊扫入，删除线划掉旧词后砸入新词（「KAMERA」→「YOK.」），整屏翻色。
- **变体（批注版，@himanshutwtxs）**：浅灰白底 + 黑 + 蓝，蓝色和红色手写批注边演示边讲动画原理（「slow in, slow out」「squash!」），底部时间轴标出当前讲到的原理。
- **代表作**：[@stephanlivera](https://x.com/stephanlivera/status/2103315922098470926)、[@leodavincs3](https://x.com/leodavincs3/status/2103425994610643203)、[@himanshutwtxs](https://x.com/himanshutwtxs/status/2103495232637882858)
- **适合**：15–30 秒开场、个人或团队 showreel、章节之间的节奏过场
- **答辩适配：中**。设计感和能量强，适合开场或成绩快闪；整片都这样太吵。本批里同一提示词做出的这类作品最多（6 条以上），照搬骨架容易撞款（见反面清单第 7 条）。
- **英文关键词**：Swiss grid motion reel, HUD corner labels, kinetic typography, vermilion black cream palette, squash and stretch, motion-blur whip, Truchet tiles

### 7. 大数字战报 · Big-Number Stat Reel

- **视觉特征**：一屏只放一个数字：超粗无衬线数字占画面高度 40–60%（「96 GB」「67 h」「1.27M」），底色在朱橙（约 #EE4318）、近黑（约 #0B080B）、暖白之间轮换；数字下一条朱橙细线 + 一行等宽小字写口径（「of model time on one quant study」）；对比用「11:21 → 3:45」加橙色箭头；也可做滚动计数（0.0k → 68.1k）配一张引用卡片滑入（@HiTw93），或数字落定时背后爆出放射光芒和彩屑（@lennysan 的「11」）；结尾把全部数字收进一张大小不一的卡片总览网格（bento 网格）；轻微胶片颗粒和色差。
- **运动**：卡点硬切约 40 次/分钟（@superalesha）；或慢节奏计数、零硬切（@lennysan）。
- **代表作**：[@superalesha](https://x.com/superalesha/status/2103578446056321426)、[@lennysan](https://x.com/lennysan/status/2082502439597678688)、[@HiTw93](https://x.com/HiTw93/status/2103408753525887169)（计数段）
- **适合**：年度成绩、业务里程碑、增长数据、"by the numbers"段落
- **答辩适配：高**。答辩最需要"成绩一眼可见"；它只给结果不讲因果，要和讲解段配合。
- **英文关键词**：big-number stat reel, oversized numerals, count-up animation, monospace metric caption, bento recap grid

### 8. 浅色产品 UI 编排 · Light Product UI Choreography

- **视觉特征**：暖浅灰或骨白画布（约 #EBECE7 / #F9F5EF），黑白组件 + 一个品牌强调色，柔和投影。真实产品界面是主角，两种拍法：一是镜头在软件里工作，平移、推近到正在输入的代码或文档，面板滑入，左下用代码注释语法写说明（「// 调试器 · 断点与单步」），见 @op7418；二是"一个形状永不切断"，同一个黑色胶囊依次变形成按钮、播放器、滑块、分段控件、数据卡、命令面板、提示条，切换时内容短暂模糊，见 @xingbugengming。光标驱动每一次变化（真实点击、拖拽），弹簧缓动轻微回弹。标题为黑色粗体无衬线或细高衬线（@op7418「Ship it. Show it.」），上方一行橙色小号大写眉题（标题上方的小引导词，如「WHAT'S NEW TODAY」）；数据放白色卡片：大数字 + 灰色说明 + 橙色价值行（@lennysan）；中文场景可用"粗黑标题 + 橙红色块高亮关键词"（@aiwarts）。
- **运动**：零或极少硬切，靠连续平移、滑入、形变。
- **代表作**：[@xingbugengming](https://x.com/xingbugengming/status/2103495844414837126)、[@op7418](https://x.com/op7418/status/2103300490184564849)、[@lennysan](https://x.com/lennysan/status/2082502439597678688)
- **适合**：产品功能演示、版本更新、SaaS 发布、功能教程
- **答辩适配：高**。展示自己负责的产品最直接、最正式；前提是用真实界面和组件，自己画的假界面一眼穿帮。
- **英文关键词**：product UI choreography, single morphing shape, cursor-driven interactions, spring easing, soft shadows, camera inside the app, editorial serif headline

### 9. 暗场科技发布 · Dark Tech Keynote

- **视觉特征**：近黑底（约 #020204），一个品牌色发光（Supabase 绿约 #3DA677、金、橙）。常见元素：曲速星线、底部行星地平线弧光、粒子聚合成 logo、光环脉冲、带透视悬浮的深色界面窗口、ASCII 代码雨；字体为超大细体单词（「Ask」「Extend」）或两行粗体标题；HUD 细线和等宽小标签（@dshukertjr）。
- **宇宙隐喻变体**（@HiTw93）：每颗行星对应一个功能，竖排宋体五言短句，太阳系轨道图做功能总览，3D 倾斜 App 图标阵列配大数字，最后切到米白纸面讲数据和口碑。
- **竖屏黑金变体**（@seekjourney）：两行中文粗黑体，第二行金色渐变，白色卡片悬浮在昏暗的 3D 建筑道具前。
- **运动**：慢，约 1–10 次硬切/分钟；缓推、光效闪白、圆形遮罩推进。
- **代表作**：[@HiTw93](https://x.com/HiTw93/status/2103408753525887169)、[@dshukertjr](https://x.com/dshukertjr/status/2103511027308781677)、[@op7418](https://x.com/op7418/status/2103148288400924827)
- **适合**：产品发布、开发者工具、技术品牌片
- **答辩适配：中**。显得"高级"，但地平线弧光、曲速星空都是熟套路，暗底投到会议室屏幕上也不好读；@HiTw93"每个功能对应一个隐喻对象"的思路值得借用。
- **英文关键词**：dark keynote, brand-color glow, warp-speed stars, planet horizon rim light, particle logo assembly, floating UI in perspective

### 10. 暗场知识可视化 · Dark Knowledge Visualization

- **视觉特征**（两种）：
  - 数据光效（@wolfie_）：纯黑底，信息全是发光的数据：等宽打字机文本、彩色粒子星云、细蓝弧线、蓝色发光三角矩阵墙、紫色半透明平面叠层 + 光束、概率柱里绿色胜出、紫色线框地形；每个场景只有一句底部居中字幕，关键词染蓝、绿或紫。
  - 暗色讲解页（@dotey）：深藏青渐变（约 #0E172C）+ 淡网格，左上章节号，顶部居中标题（关键词橙、黄或粉），发光描边卡片（青、橙、粉），公式、向量坐标、热力图、柱状对比，底部居中字幕 + 底边橙色进度条。
- **运动**：数据光效的镜头在 3D 空间里连续穿行，两分半只有约 2 次硬切；暗色讲解页靠页面淡入淡出、元素飘入，12 分钟零硬切。
- **代表作**：[@wolfie_](https://x.com/wolfie_/status/2103472862757896486)、[@dotey](https://x.com/dotey/status/2103683057689522564)
- **适合**：算法和技术原理、长课程、数据机制讲解
- **答辩适配：中**。数据光效适合讲一个数据或机制的高光段；暗色讲解页信息承载最强，但观感是"会动的深色 PPT"，在答辩里缺少记忆点。
- **英文关键词**：scientific visualization, glowing data on black, particle embeddings, attention arcs, heatmap matrices, dark slide explainer with LaTeX

### 11. 3D 实物与微缩场景 · 3D Objects & Dioramas

- **视觉特征**（四种做法）：
  - 聚光实物讲解（@akokoi1）：暖炭褐渐变暗场（约 #33291E → #0E0A06），顶光聚光圈 + 地面软阴影；3D 实物（金黄木构约 #D18D27、朱漆红约 #780503、米白石础）逐个部件高亮、拆解、爆炸；标注用数字编号小徽章 + 细引线 + 中英部件名；左上橙色圆角章节标签；粗黑体大标题，数字金橙；底部中英字幕，中文关键词橙色；受力箭头、单位换算网格、人形比例尺讲原理，插入原始文献扫描图当证据；竖屏 9:16。
  - 逐级缩放（@lucian__03）：灰色黏土质感 3D + 淡粉橙芯片版图，从机架一路推到原子，右侧刻度尺实时显示视野尺寸，左下字距加宽的大写标题。
  - 微缩底座（@NFT_Chen）：深藏青虚空里一块方形底座上的完整小场景，低多边形方块造型 + 平涂材质，暖色室内灯对冷色雨夜，左下一行小字说明。
  - 搭建日志（@emmanuel_2m、@dashiAIxz）：固定机位，画面从纯色白模一步步加材质、招牌、灯光，左上等宽小字写「步骤号 / 类别: 做了什么」。
- **运动**：几乎都是零硬切，相机连续环绕、推进、缩放（微缩底座先 360° 环绕再一镜到底飞进细节）；形变转场（3D 模型 → 线框 → 原图）。
- **代表作**：[@akokoi1](https://x.com/akokoi1/status/2103650399773475318)、[@lucian__03](https://x.com/lucian__03/status/2103494418477260830)、[@NFT_Chen](https://x.com/NFT_Chen/status/2102672063668670725)
- **适合**：产品或硬件拆解、结构原理、场景展示、"一个东西是怎么搭起来的"
- **答辩适配：中**。"拆结构 + 编号标注"和"搭建日志"都能借来讲方法论或项目搭建过程；运营类业务没有实物可拆，3D 成本也高。
- **英文关键词**：spotlit 3D exploded view, numbered callouts with leader lines, museum lighting, powers-of-ten zoom, isometric diorama orbit, build-log timelapse

### 12. 动漫与复古游戏 MV · Anime & Retro-Game MV

- **视觉特征**：日系动漫角色为核心，三种画法：
  - 波普漫画网点（@donaldjewkes）：藏青约 #394775 + 橙约 #F2663E + 粉 + 奶油 + 芥末黄，网点和纸张颗粒，放射光芒背景，超粗压缩体大字与意大利体手写混排，右上 LIVE 日期戳、左上百分比仪表
  - PC-98 像素（@pleometric，90 年代日本电脑游戏画风）：抖动像素、视觉小说对话框、复古系统窗口（CHAT.EXE）、80 年代铬字 logo、舞台聚光
  - 卡点抠像（@sankakuten91256）：抠像的舞蹈角色放在亮粉、亮黄、钴蓝大色块上，斜向重复文字带（「MOVE / BEAT / FLOW」），RGB 错位描边，勾边大字
  - 三渲二变体（3D 渲染成平涂阴影的动画效果）：@sekiun_creation 电车站台、@kettukaa 狐狸喝茶
- **运动**：卡拍快切 40–60 次/分钟，歌词逐句出现。
- **代表作**：[@donaldjewkes](https://x.com/donaldjewkes/status/2102801274173587569)、[@pleometric](https://x.com/pleometric/status/2103082510607610023)、[@sankakuten91256](https://x.com/sankakuten91256/status/2103483923783373039)
- **适合**：MV、社区梗视频、二次元活动
- **答辩适配：低**。风格强、梗密，和答辩场合不搭；"右上时间戳 + 进度仪表"这类信息角标可以借用。
- **英文关键词**：pop-art manga halftone, PC-98 pixel art, visual-novel dialog box, sunburst background, kinetic lyrics, cel-shaded 3D anime

### 13. 风格画廊 · Style Gallery（2026-10 新增）

- **视觉特征**：同一个主体、同一个构图贯穿全片，只换画风（年代画风、材质、工艺：版画排线、刺绣绷圈、孔版网点、蓝图、马赛克、水彩）。画框、底色、字体跟着当前画风一起换，不只换主体。开场或收尾常用「联络表」：整面缩略图，镜头横移进入其中一块，最后缩回。
- **运动**：转场跟着画风走（卷轴翻页、笔触溶解、像素马赛克、砖块重组）；一条贯穿的小副线（一只猫在每个画风里重画，最后跳上人的腿）给纯风格展示一个叙事钩子。
- **代表作**：[@leo114119](https://x.com/leo114119/status/2106215159324656111)、[@Y_Jehoash](https://x.com/Y_Jehoash/status/2105825905486729710)、[@chetaslua](https://x.com/chetaslua/status/2105995450700738966)、[@dotey](https://x.com/dotey/status/2105780532571496671)
- **适合**：品牌史、风格总览、「同一件事在不同时代」、展示能力范围。可以用 Codex 生图按画风批量出底，代码做转场。

### 14. 生成素材 + 代码包装 · Generated Plate + Code Overlay（2026-10 新增）

- **视觉特征**：底片是生图或生视频（角色、实拍感场景），代码只做设计层：取景框、识别框、小票、终端窗、航显牌、贴纸描边、错位影子、排版墙、大字分屏。每段歌词或每个概念配一个和语义对应的小界面，而不是统一的字幕条。
- **运动**：生成素材里的人只做自然动作（绿幕生成后抠像），代码层的元素卡拍点出现，镜头运动由代码做（视差、推拉）。
- **代表作**：[@dingyi](https://x.com/dingyi/status/2104248862420648369)、[@xingbugengming](https://x.com/xingbugengming/status/2105982128668409865)、[@garrytan](https://x.com/garrytan/status/2104231083701420282)、[@2020_hira](https://x.com/2020_hira/status/2103765908351295791)
- **适合**：MV、带角色的宣传片、需要真人感但又要大量文字信息的片子。素材分工见 `assets.md`。

### 15. 终端与字符画 · Terminal & ASCII（2026-10 新增）

- **视觉特征**：影像转成 ASCII 字符点阵，暖琥珀或荧光绿单色，CRT 扫描线和轻微弯曲；打字机逐字字幕加闪烁光标；章节用等宽小字编号，每章换一个主色（白、琥珀、青、绿）。
- **运动**：字符逐行刷新、光标驱动；转场是清屏或滚屏。
- **代表作**：[@PTrubey](https://x.com/PTrubey/status/2104062055712260161)、[@dingyi](https://x.com/dingyi/status/2103880309247017445)
- **适合**：开发者工具、AI 工作原理、技术发布、复古感的内部片。

### 16. 交互实验台录屏 · Interactive Lab Capture（2026-10 新增）

- **视觉特征**：先做一个可交互的讲解页（透明剖面外壳、参数滑块、实时读数、左 3D 剖面右数据面板），再用脚本控制鼠标轨迹「操作」它，录成视频。鼠标高亮圈引导视线；前后对比用分割线同屏。
- **运动**：滑块一动画面实时响应；镜头基本固定，变化来自参数。
- **代表作**：[@RyanSael](https://x.com/RyanSael/status/2104371800243405161)、[@konstantinsaifo](https://x.com/konstantinsaifo/status/2104094723887501736)、[@claudeai](https://x.com/claudeai/status/2106125468365918268)、[@yz_chow](https://x.com/yz_chow/status/2104723082174935305)
- **适合**：硬件原理、算法、参数对结果的影响（比如麦克风阵列、降噪、续航）。数据要真实，内容准确性请懂行的人看一眼。

### 17. 纸拼贴解说 · Vox-Style Paper Collage（2026-10-20 新增）

- **视觉特征**：米黄或牛皮纸底，档案照片、报纸剪报、手写便签按撕纸边拼贴，胶带固定；红线或图钉把线索连起来；关键字用剪报字母或马克笔圈出。颜色克制，一个强调色（常是红）。
- **运动**：纸片一张张拍上去带一点弹性和阴影，镜头在大拼贴墙上平移推近；用「翻开文件夹」「揭下便签」「沿红线走」做转场，不用淡入淡出。
- **代表作**：[@OriSilver](https://x.com/OriSilver/status/2110390355812295018)（附完整教程长文，已存进 X 收藏离线阅读）
- **适合**：调查式讲解、竞品与市场分析、复盘「一件事是怎么发生的」。素材要真实（截图、公开资料），用 Codex 生图补纸张和道具质感。

### 18. 产品解剖图 · Product Anatomy Reveal（2026-10-20 新增）

- **视觉特征**：浅色纸底，外圈是工程图纸的边框和标题栏（页眉页脚小字、图号、比例），产品用实体渲染和细线框两种画法交替；部件带编号引线和名称。
- **运动**：整机缓慢环绕 → 爆炸拆解（部件沿装配方向分开，带运动模糊）→ 推近到某个接口或芯片微距 → 合拢复位；实体、线框、拆解三态可以用一个切换贯穿。
- **代表作**：[@0xMovez](https://x.com/0xMovez/status/2110735931401457935)（anatomy-reveal skill，附长文教程）、[@dingyi](https://x.com/dingyi/status/2109163115627913394)（anatomy skill：用实物机器比喻抽象概念）、[@thebuggeddev](https://x.com/thebuggeddev/status/2107449104926482912)（实体与正交线稿同屏）
- **适合**：智能硬件的结构讲解、「它是怎么工作的」、发布会硬件段落。尺寸和部件名以真实规格为准，不编。

### 已有家族的新变体

- 传统媒材：Risograph 套印配 3D 折纸运动（[@devteamdrew](https://x.com/devteamdrew/status/2103939898151518681)）；水墨用 GPU 流体做墨晕和飞白，每笔配一个古琴音（[@AxtonLiu](https://x.com/AxtonLiu/status/2103288413969621231)）；线稿先行、按湿边晕圈逐块上水彩（[@ishuagra02](https://x.com/ishuagra02/status/2106000055706784118)）。
- 暗场知识可视化：LED 点阵当贯穿母题，球、墙、地球都由同一套点阵变形，推近即转场（[@TheSpacerr](https://x.com/TheSpacerr/status/2105744712330354723)）。
- 动漫与复古游戏：3D 体素加漫画半调的吉祥物一日 vlog，时间戳标签串场，拟声词气泡当笑点（[@ishuagra02](https://x.com/ishuagra02/status/2106045364868419727)）；2D 角色当 billboard 放进 3D 白模场景做环绕（[@sekiun_creation](https://x.com/sekiun_creation/status/2103534587565789333)）。
- 浅色产品 UI：单一强调色贯穿时间线、按钮、标点；界面平铺转 3D 倾斜的玻璃卡片（[@LexnLin](https://x.com/LexnLin/status/2104148233106723099)、[@huangyun_122](https://x.com/huangyun_122/status/2105324436220219610)）；吉祥物用长手臂在界面里真抓素材、拖时间线（[@dashiAIxz](https://x.com/dashiAIxz/status/2103344448696648058)）。
- 暗场知识可视化（2026-10 抖音「Vibe 知识大赏」类竖屏知识短片）：近黑底加金色或暖白强调、竖屏 HUD 数据栏、数字跳变滚动、中英双语字幕，数据图和情绪镜头（路灯剪影、人群）交替，只配一首固定 BGM（[@guanmo_ai](https://x.com/guanmo_ai/status/2110654103974232446)、[@0xlangeai](https://x.com/0xlangeai/status/2110350920953532708)）；低成本版是火柴人加抽象隐喻（[@daodao166888](https://x.com/daodao166888/status/2111661220897927450)），东方版是水墨加火柴人（[@CrazyKaomei](https://x.com/CrazyKaomei/status/2110554196953170106)）。
- 讲解员角色口播：一个固定的讲解员角色，口播每句换一个动作，失败、转折和数字都画成图形（红叉、资金条）而不是字（[@AlchainHust](https://x.com/AlchainHust/status/2107383860023771507)，小Lin说式）。
- 编年史画卷：地图俯视叙事和等轴测 3D 小场景特写交替，真实地形数据做地图，进军路线用红线、人物名单阵亡打叉（[@Cryptoxorz](https://x.com/Cryptoxorz/status/2110274762060837004)、[@YFeng2022](https://x.com/YFeng2022/status/2109533982312272038)、[@dashiAIxz](https://x.com/dashiAIxz/status/2107986110043611514)）；皮影剪影加物理示意适合长篇科普（[@LLMJunky](https://x.com/LLMJunky/status/2106411941497389342)）。
- 暗场科技发布的克制版（Linear 式）：深黑底、界面截图斜 3D 倾斜加浅景深，每屏只突出一块数据（[@yihui_indie](https://x.com/yihui_indie/status/2108849383538311460)）。
- 一句话风格清单可以对照补缺：报纸剪贴拼贴、极光玻璃拟态、液态 SDF 字、软球渲染、单图形连续形变、等轴 2.5D 城市（[@VincentWei93](https://x.com/VincentWei93/status/2104957548797604116)）。

## 整片结构：比风格更决定「像不像 PPT」

风格管每一帧长什么样，结构管整片怎么串。下面这些结构都能让内容由画面里的东西演出来：

| 结构 | 做法 | 代表作 |
| --- | --- | --- |
| 一个样本走到底 | 用同一个具体例子（一张照片、一句话、一个用户）贯穿所有概念，每个概念配一个物理隐喻 | [@afrog692245](https://x.com/afrog692245/status/2105355591095108035) |
| 全片计量器 | 一个随内容推进的计数器、血条或百分比（P(DOOM)、进度），当剧情进度条 | [@garrytan](https://x.com/garrytan/status/2104231083701420282)、[@teortaxesTex](https://x.com/teortaxesTex/status/2104331543816602097) |
| 角色不变、画风逐段切 | 同一个吉祥物穿过几十段，每段换匹配内容的画风，靠统一的底栏和进度线保持连贯 | [@yifanxu_ephai](https://x.com/yifanxu_ephai/status/2104541469277409465) |
| 时钟当镜头骨架 | 一个持续走动的时钟（小时到毫秒）串起全片，精度越来越细表现加速 | [@Tz_2022](https://x.com/Tz_2022/status/2106129476513878112) |
| 一个物体穿过所有界面 | 一个小球或圆点依次撞开、点亮每个 UI 控件，所有读数由公式实时算出 | [@uxmiles](https://x.com/uxmiles/status/2104962333936353601)、[@Sukiea1008](https://x.com/Sukiea1008/status/2104953507413397779) |
| 建造过程即视频 | 同一场景分一百多步从体块升级到灯光道具，角上标步骤号 | [@dashiAIxz](https://x.com/dashiAIxz/status/2103109666519781388) |
| 风格即内容 | 每个概念换一种影视类型，结构自指（播放器套播放器） | [@emollick](https://x.com/emollick/status/2103688362960019567) |
| 无字隐喻 | 只给一句抽象命题加「不许出现文字」，模型自选贯穿意象并在结尾反转；同题并行出几版再挑 | [@twoclipping](https://x.com/twoclipping/status/2106004647651737829) |
| 同题对比分屏 | 左右两栏同一提示的两个结果，标注模型和花费 | [@vib3coded](https://x.com/vib3coded/status/2104103495020458415) |
| 一根线变身 | 一根线从头走到尾，在每个阶段变成那个阶段的图标（心电线 → 单车 → 学位帽 → 爱心），图标都挂在线的转折处 | [@shengtang135754](https://x.com/shengtang135754/status/2109598324609409331)、[@yyyole](https://x.com/yyyole/status/2109652515667259505)、[@xiaohu](https://x.com/xiaohu/status/2110287968783179922) |
| 圆圈取景窗 | 每个圆里是一个小世界，圆放大把镜头带进下一个世界，一镜到底 | [@kevin_t_ngo](https://x.com/kevin_t_ngo/status/2110010240825737683) |
| 物件里藏世界 | 推近穿过一个物件（键帽、窗、屏幕）进入里面的微缩场景，层层套娃 | [@YxzRainy](https://x.com/YxzRainy/status/2110785136744923403) |
| 崩碎重组 | 场景不切，崩成方块或沙粒再重组成下一个场景，镜头不停 | [@aicreataro](https://x.com/aicreataro/status/2109598040889942476)、[@hungryturbo](https://x.com/hungryturbo/status/2107332258822779219) |
| 压缩成一天 | 把很长的历史压缩成 24 小时的时钟，逐时代换底色，比时间线节奏更紧 | [@FinanceYF5](https://x.com/FinanceYF5/status/2111604517049614422) |
| 尺度跨越加读数 | 连续放大或缩小，屏上实时显示放大倍数和视野宽度的对数标尺，尺度变成可读的数据 | [@0xkerazcity](https://x.com/0xkerazcity/status/2111819623582552459) |
| 信件框架 | 一封信开头、一封回信结尾，中间一个物件（纸船）穿过所有场景 | [@Mr_Salio](https://x.com/Mr_Salio/status/2109464662035022044) |
| 过程即内容 | 按制作的层逐层打开（地形 → 材质 → 大气 → 云），旁边叠出每层的代码，结尾一张「0 素材」统计卡 | [@Mr_Salio](https://x.com/Mr_Salio/status/2109647125789151373)、[@cheerselflin](https://x.com/cheerselflin/status/2109687811851079687) |
| 主线物件收长卷 | 一辆电车串起每一站，每站一幅画，结尾缩小拼成整幅长卷 | [@yifanxu_ephai](https://x.com/yifanxu_ephai/status/2107473691760267701)、[@lemomo_ai](https://x.com/lemomo_ai/status/2107431927045066810) |
| 图版编号当节拍 | 「FIG. 1 点」「FIG. 2 线」……一图一概念，打字机收尾句 | [@HBCoop_](https://x.com/HBCoop_/status/2107139305324122491) |

## 反面清单：一看就是模板的画面

1. **居中一句话 + 渐变雾底 + 全部淡入淡出**：@chddaniel（薄荷绿渐变雾、「Meet your ……」词轮播、「Your brilliant AI team」关键词变色）、@motion_so 里生成的 SideShift 片（浅蓝渐变 + 居中大字「5B+」「Run UGC at scale.」）、@motion_so（大面积留白 + 居中句子）。@rexan_wong 作者 rexan_wong 的推文把没有参考片时 Opus 的默认观感概括为同一件事：居中文字、渐变背景、全部淡入。
2. **和内容无关的装饰物件**：@chddaniel 的漂浮金币配「millions for this advantage」；@shneural 后半（GPT 6 Astra）每屏都是"两行口号 + 一个旋转的铬合金结或星形"，物件和文字没有关系。
3. **太空当万能背景**：曲速星线、行星地平线弧光、蓝色线框波浪加粒子。@op7418（「Ask」「Extend」细体大字压在地平线弧光上）、@op7418（中秋题材配蓝色线框海浪和粒子）、@dshukertjr 开场的曲速线。@HiTw93 也用宇宙，但每颗行星对应一个功能，属于隐喻，不在此列。
4. **每页同一个版式的"深色 PPT"**：@dotey 每页都是"顶部居中标题 + 发光描边卡片 + 底部字幕"，内容好但画面没有变化；@seekjourney 八屏都是"两行标题 + 悬浮白卡"。
5. **看不清的界面**：@chddaniel 拿模糊的界面截图当背景；@seekjourney 白卡片里的字在竖屏上读不出；@op7418 界面缩得太小。界面一旦出现就要能读，读不了不如不放。
6. **三段式口号 + 扇形卡片轮播 + 黑底橙色按钮**：@berryxia「Every top model. / Every style. / One studio.」，标准 SaaS 发布套路。
7. **同一提示词的新套路**：弹跳球挤压拉伸开场 → 单词墙或文字带 → 粒子星系或点阵球 → 虹彩液态球 → 结尾「名字 + 彩色句点」和「available for work」。@_pulkitxm @himanshutwtxs @kenn @leodavincs3 @shneural（前半）@stephanlivera 的骨架几乎一样，单看都好，放在一起就是模板。参照它们时只借配色、字体和节奏，换掉这套骨架。
8. **装饰性 HUD 小字**：BPM、帧计数、分辨率、时间码和内容无关，只为"看起来专业"（第 7 条全部，另有 @dshukertjr @sankakuten91256）。汇报类视频里应换成有信息的角标（章节、年份、指标名）。
9. **靠素材撑场**：@sankakuten91256 的抠像舞者、@aiwarts 和 @berryxia 大段嵌入的 AI 视频片段，动效本身只剩标签和标题条。
10. **录屏外壳没裁**：@lucian__03 浏览器地址栏和标签栏留在画面里，@AxtonLiu 底部露出网页菜单，@akokoi1 露出网页工具栏；成片前要裁掉外壳、统一画幅。
11. **3D 产品的默认四件套**：深藏青太空底 + 发光光环 + 泛光和粒子 + 产品原地转盘旋转，结尾白闪砸 logo。只给「酷炫高级的 3D 产品动画」这类形容词时几乎必出（2026-10 两篇动效手册用同一副耳机做的对照实验）。改法：材质、灯光、镜头全部写成数字，并把这几样点名禁掉。
12. **每个元素都淡入上移**：Anthropic 的 frontend-design skill 点名这是读起来像 AI 生成的通用默认。一组元素要有先后、有主次，入场方式跟着内容走。
