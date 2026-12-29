# 风格一 · 代码渲染

1080×1920 纯 SVG 关键帧，用本机 Chrome / Playwright 渲成 PNG，不要用 cairosvg 当成品。

## 目录
- common.js：画布、随机数、颗粒、浮雕（不要改）
- s1kit.js：工具库与人物部件
- S1_XX_*.html：17 张镜头（含 16a / 16b）；S1_A、S1_C 为冷/暖标杆
- png/：官方输出；png/_prev/ 为 B7 动手前备份；png/验收/ 为验收图
- 项目根目录 成品帧/：17 张最终图 + 对应旁白.md

## 如何重新渲染
在项目根目录：python scripts/render_frames.py 或带上镜号前缀（如 S1_12 S1_16b）。
总览：python scripts/contact_sheet.py ALL_1 S1_01 S1_02 S1_03 S1_04 S1_05 S1_06（ALL_2 为 07–12，ALL_3 为 13、14、15、16）。
前后对比：python scripts/compare_sheet.py。需 Python 3、Pillow、Playwright 与本地 Chrome。

## s1kit.js 函数
- s1uid
- s1Defs
- lightCone
- glow
- radialFalloff
- dustInLight
- fogBand
- rimSilhouette
- rimUnion
- rimHalo
- finish
- renderSlumpDesk
- contactShadow
- renderPhone
- renderCouchCurl
- renderFrontWhip
- renderBackShoulders
- warmDust
- gooFilter
- renderCandle
- renderEmperorProfile
- renderHourglass
- renderHand
- renderSponge
- renderStandProfile
- renderSmallSponge
- renderRunProfile
- renderBackStand
- renderShoes
- renderBookStack
- renderYogaMat
- renderWhipSilhouette
- renderStatueHeadShadow
- sharpBeam
- renderHealerUpper
- renderHealerHand
- renderPatientProfile
- renderBeigeSponge
- morningBeam
- renderSitHug
- renderCrouchReach
