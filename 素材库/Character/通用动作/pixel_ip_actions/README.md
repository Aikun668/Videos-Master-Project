# 像素 IP 基础动作库 A 版

[已确认总览](../../preview.html) · [B 版动作来源](四向动作/说明.md)

## 文件
- [已确认总览](../../preview.html) 可离线预览动作和拖动时间轴。
- `behaviors.js`：可直接复用的行为模块，支持浏览器和 Node.js（CommonJS），不依赖 DOM 或第三方库。
- `character.svg`：已确认的 A 版静态角色（24×24，透明背景），保留独立篮球层。
- `source-data.json`：从 A 版定稿 SVG 提取的逻辑像素数据；已内嵌于 JS，运行时无需另行读取。
- [视角与动作数据](../视角与动作.json) 是从已确认总览提取的通用条目。正面表演可以通过行为模块按时间采样。

## 动作 ID 与默认循环周期（秒）

| ID | 动作 | 周期 |
| --- | --- | --- |
| idle | 待机（轻微起伏与偶发眨眼） | 3.2 |
| talk | 说话 | 1.2 |
| blink | 眨眼 | 2.4 |
| nod | 点头 | 1.4 |
| shake | 摇头 | 1.6 |
| gesture | 单手解释 | 2.0 |
| point | 向画面右侧指向 | 2.0 |
| walk | 正面交替踏步 | 0.8 |
| think | 思考 | 2.8 |
| surprise | 惊讶 | 1.8 |

## 行为 API

- `PixelIP.frame(action, seconds, options)` 返回 `{ width, height, ground, action, time, cells }`；每个 cell 包含 `{x,y,color}`。摇头的三种姿态直接体现在整数网格的 `cells` 中。
- `PixelIP.toSVG(action, seconds, options)` 返回透明 SVG 字符串。
- `PixelIP.draw(ctx, action, seconds, options)` 将逻辑像素画到 Canvas 2D 上；不自动清理画布，便于在视频场景里与其他物体合成。
- `PixelIP.ACTIONS` 提供动作名及默认循环周期。
- `options.talking: true` 叠加简单口型循环；`options.blink: true` 强制闭眼；`options.neutral: true` 回到标准静态姿态（优先于其他状态）。
- `options.scale` 为整数放大倍数（默认 1）；`draw` 还支持 `options.x`、`options.y` 作为目标画布像素偏移。
- 时间单位统一为秒，动作超出周期自动循环。相同输入得到相同输出，适合视频逐帧渲染。

## Node.js / Coding Agent 示例

```js
const fs = require('node:fs');
const PixelIP = require('./behaviors.js');
// 取指向动作在 0.8 秒时的 SVG 帧，并同时说话。
fs.writeFileSync('point.svg', PixelIP.toSVG('point', 0.8, {
  scale: 8, talking: true
}));
// 在 30 fps 视频中按帧号确定动作时间。
for (let i = 0; i < 60; i++) {
  const svg = PixelIP.toSVG('gesture', i / 30, {scale: 8, talking: true});
  fs.writeFileSync(`frame-${String(i).padStart(3, '0')}.svg`, svg);
}
```

浏览器使用：`<script src="behaviors.js"></script>` 后调用全局 `PixelIP`。例如 `PixelIP.draw(ctx,'walk',0.25,{scale:8,x:100,y:50})`。

## 坐标与资产规范

动态画布 36×32 逻辑像素（为手势与位移留空）；原始 24×24 SVG 的原点映射至动态画布 (6,4)，人物局部原点 (10,4)。标准脚底边界 y=27；移动或抬脚是姿态变化。不要对静态角色重新采样。篮球先于身体绘制，位置锁定于躯干。手臂使用整数像素姿态。摇头使用正脸、微左、微右三张整格像素图。眼睛、腮红和喙同步横移一格，刘海和侧边轮廓按朝向单独绘制。

## 已验证与边界

已验证：静态初始帧与 A 版定稿 SVG 每个有色逻辑像素完全一致（只平移画布原点）；全动作采样不越界；浏览器无脚本错误；10 个动作可切换；SVG/PNG/JS 导出成功。

正面踏步动作中，黑灰袖子沿用平常配色，黄色手掌紧贴袖口一起摆动。每个摇头循环先显示正脸，在第 14、22、26、34 个节拍切到微左、正脸、微右、正脸（每秒 60 拍），随后正脸停住直到下一轮。说话使用循环口型。需要更复杂的表演时应新增姿态，而不是改变已确认的静态角色。
