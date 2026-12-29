"""从校正正文和同版逐字稿生成分拍单行字幕。"""

import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
TIMING = ROOT / "transcripts/沉思录1.0_时间对齐_20261207"
TEXT = ROOT / "transcripts/沉思录1.0_校正正文.txt"

# 每一行对应逐句时间表的一句。竖线在语义和口播停顿处拆分字幕。
BREAKS = """为什么你越逼自己自律|越容易崩溃？
你一定过这种体验|明明下定决心要好好生活、按原则办事|可只要有一次没忍住破了功|或者事情没做成|整个人瞬间就崩溃了
接着就是漫长的自我厌恶|“我怎么这么没用”|“算了，反正已经毁了”|“干脆摆烂吧”
我们总以为|对自己狠一点才能变好
但两千年前的罗马皇帝马可·奥勒留|却在他的笔记《沉思录》里|写下了一段完全反直觉的话
他说，要是你依据正确的原则做事|却没能做成事|不要厌恶，不要沮丧|也不要不满
失败了就重新开始|只要你做的大部分事符合人的本性|就该满足了
紧接着，他说了一句特别耐人寻味的话|要热爱你的本源|但不要把哲学当成主人来依附|而要像眼痛的人|用海绵和蛋清敷眼睛那样
第一次读到这句|很多人会觉得奇怪|哲学怎么就成“主人”了？
为什么又扯到了“海绵和蛋清”？
其实，这恰恰戳中了|我们“自律焦虑”的病根
很多时候，我们是把道理、原则|甚至自我提升|当成了一个严厉的“主人”来依附
我们之所以早起、克制、讲道理|心里潜藏的逻辑其实是|我必须做到|否则我就是个失败者
一旦你把原则当成了监工|它就变成了悬在头顶的鞭子
做得好，你不敢松懈
一旦失误，你第一反应不是调整|而是羞耻和逃避
久而久之，你甚至会本能地讨厌|那些原本很好的习惯|因为每次想起它们|都伴随着被审判的痛苦
而后面这句，在古罗马|海绵蘸蛋清就是用来给发炎的眼睛|消肿止痛的药
他在提醒自己，也在提醒我们|智慧和原则|从来不是用来惩罚你的|而是用来疗愈你的
就像眼睛疼了|你会主动去找药敷上|因为敷完之后|眼睛会觉得清凉、舒服|能重新看清东西
真正高级的认知也是这样
当你情绪失控、迷茫内耗|或者把事情搞砸的时候|重新回到正确的原则里|不是回去挨打|而是给自己敷上一层舒缓的药|让乱掉的心重新安静下来
这也是为什么他前面会说|“要热爱你的本源”
这里的“本源”|指的是你原本想成为的那种|理性、清醒、良善的状态
失败了、走偏了|一点都不丢人
重要的是，当你准备重新开始的时候|别带着“唉，拉完了”|“又得逼自己了”的怨气|而是像散步走远了想回家一样|发自内心地喜欢那个真实的自己
允许自己偶尔搞砸|然后心平气和地把自己接回来|这大概才是成年人|最温柔、也最持久的自律"""


def text_chars(text):
    return "".join(re.findall(r"\w", text))


def cues():
    text = text_chars(TEXT.read_text(encoding="utf-8-sig"))
    sentences = json.loads((TIMING / "逐句时间.json").read_text(encoding="utf-8-sig"))
    words = json.loads((TIMING / "逐字_模型原始.json").read_text(encoding="utf-8-sig"))
    if text != "".join(char["text"] for char in words):
        raise ValueError("校正正文与逐字时间稿不一致")
    result = []
    offset = 0
    for sentence, line in zip(sentences, BREAKS.splitlines(), strict=True):
        parts = line.split("|")
        expected = text_chars(sentence["原文"])
        if text_chars("".join(parts)) != expected:
            raise ValueError(f"第 {sentence['序号']} 句的分拍少字或多字")
        first = words[offset]
        last = words[offset + len(expected) - 1]
        if abs(first["start_time"] - sentence["开始秒"]) > .001 or abs(last["end_time"] - sentence["结束秒"]) > .001:
            raise ValueError(f"第 {sentence['序号']} 句的时间未对齐")
        for part in parts:
            start = words[offset]["start_time"]
            offset += len(text_chars(part))
            end = words[offset-1]["end_time"]
            result.append((start, end, part))
    if offset != len(words):
        raise ValueError("仍有逐字条目未使用")
    output = []
    for i, (start, end, part) in enumerate(result):
        limit = result[i+1][0] if i+1 < len(result) else 161.40
        stop = round(min(limit, end+.14), 3)
        if not start < stop or len(part) > 22:
            raise ValueError(f"字幕不适合单行显示：{part}")
        output.append((start, stop, part))
    return output


def write_srt(path, rows):
    def stamp(second):
        total = round(second * 1000)
        mins, remainder = divmod(total, 60000)
        secs, ms = divmod(remainder, 1000)
        return f"{mins//60:02d}:{mins%60:02d}:{secs:02d},{ms:03d}"
    rows = [f"{i}\n{stamp(start)} --> {stamp(end)}\n{text}" for i,(start,end,text) in enumerate(rows,1)]
    path.write_text("\n\n".join(rows) + "\n",encoding="utf-8")
