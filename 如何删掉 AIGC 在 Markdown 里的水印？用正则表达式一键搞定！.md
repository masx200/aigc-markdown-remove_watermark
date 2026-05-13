如何删掉 AIGC 在 Markdown 里的水印？用正则表达式一键搞定！

如果你经常使用 AI 生成内容（AIGC），比如 Minimax Agent、ChatGPT 等工具，你可能会发现生成的 Markdown 文档末尾总会带上一大串“元数据水印”，就像下面这样：
---
AIGC:
    ContentProducer: Minimax Agent AI
    ContentPropagator: Minimax Agent AI
    Label: AIGC
    ProduceID: "00000000000000000000000000000000"
    PropagateID: "00000000000000000000000000000000"
    ReservedCode1: 3044022008c838e9fefc8d2a61e5330777b0718e56f148f2a21ddae74e7d1eb57fadda4302204e7102052b346212b6397d4abe0321f4d831fdec6085d87b29fd797f4b384335
    ReservedCode2: 3044022060ec0e4235543a17995a7a567c870f66543690668504581dc29669e8365acaef02203d9d88b203c6af1521bfc1139981fd08b4bf2fd4f00f6f86bdf2f31f527503c5
---


虽然这是平台用于溯源的标识，但在发布博客、文档或 README 时，这些乱码一样的代码确实很影响美观。

今天教你一招：使用正则表达式（Regex）精准匹配并删除这些 AIGC 水印。

为什么要用正则？

因为这类水印通常有固定的格式：
1.  以 --- 开头和结尾。
2.  包含特定的 Key（如 AIGC、ProduceID）。
3.  位于文档的底部。

普通的查找替换很难应对多行文本，而正则表达式可以完美解决这个问题。

核心正则表达式

这里直接给你写好，复制到你的编辑器即可使用。

方案一：精准打击（推荐）

这个正则专门针对你提供的这种 Minimax 格式的 AIGC 水印，不会误伤其他内容。
^---\s*\nAIGC:\s*\n(?:\s+.*\n)*?---$


解释一下：
• ^---：匹配以 --- 开头的行。

• \s*\n：匹配换行。

• (?:\s+.*\n)*?：非贪婪地匹配中间所有的 YAML 属性行。

• ^---$：匹配结尾的 ---。

方案二：清理所有 YAML Front Matter（慎用）

如果你的 Markdown 头部本来就没有需要保留的 YAML 配置（如 Hexo/VuePress 的标题配置），可以直接干掉文档最顶部或最底部的所有 --- 包裹块：
^---\n([\s\S]*?)\n---\n?


实战操作指南

场景 1：在 VS Code / Cursor 中删除

1.  打开你的 Markdown 文件。
2.  按下 Ctrl + H (Windows) 或 Cmd + H (Mac)。
3.  点击输入框左侧的 .* 图标（启用正则表达式模式）。
4.  在“查找”框中输入：

    ^---\s*\nAIGC:\s*\n(?:\s+.*\n)*?---$
    
5.  “替换”框留空。
6.  点击“全部替换”。

✅ 瞬间清爽！

场景 2：使用 Python 脚本批量清洗

如果你有成百上千个 .md 文件需要处理，用代码最高效。
import re
import os

def remove_aigc_watermark(text):
    # 定义正则模式
    pattern = r'^---\s*\nAIGC:\s*\n(?:\s+.*\n)*?---$'
    # 替换为空字符串
    cleaned_text = re.sub(pattern, '', text, flags=re.MULTILINE)
    return cleaned_text.strip()

# 示例：读取单个文件
with open('your_file.md', 'r', encoding='utf-8') as f:
    content = f.read()

new_content = remove_aigc_watermark(content)

with open('cleaned_file.md', 'w', encoding='utf-8') as f:
    f.write(new_content)

print("AIGC 水印已删除！")


注意事项

⚠️ 备份文件：在使用正则替换前，务必备份原文件，防止误删内容。  
⚠️ 多行模式：确保你的正则引擎开启了 Multiline（多行）模式，否则 ^ 和 $ 可能无法正确匹配行首行尾。  
⚠️ 区分内容：有些 Markdown 文件头部自带合法的 YAML 配置（如 title: xxx），使用方案一时请确认它不包含 AIGC: 字样。

总结

方法 适用场景 优点

精准正则 仅删除 AIGC 水印 安全，不误伤

全局正则 清空所有 YAML 简单粗暴

Python 脚本 批量处理大量文件 自动化，效率高

只要一行正则表达式，就能让你的 Markdown 文档告别杂乱的 AI 生成痕迹，恢复干净整洁。快去试试吧！🚀

如果有其他特殊的 AIGC 水印格式，欢迎在评论区留言，我可以帮你定制正则！


要匹配您提供的这个 YAML 格式的 AIGC 元数据块，可以根据需求选择精确匹配或模式匹配。以下是两种常见的正则表达式写法：

1. 精确匹配（推荐用于固定文本）

如果您需要完全匹配给出的这段文本，直接使用字符串比较更高效。但如果必须用正则，可以这样写（注意转义特殊字符）：
^---\nAIGC:\n    ContentProducer: Minimax Agent AI\n    ContentPropagator: Minimax Agent AI\n    Label: AIGC\n    ProduceID: "00000000000000000000000000000000"\n    PropagateID: "00000000000000000000000000000000"\n    ReservedCode1: 3044022008c838e9fefc8d2a61e5330777b0718e56f148f2a21ddae74e7d1eb57fadda4302204e7102052b346212b6397d4abe0321f4d831fdec6085d87b29fd797f4b384335\n    ReservedCode2: 3044022060ec0e4235543a17995a7a567c870f66543690668504581dc29669e8365acaef02203d9d88b203c6af1521bfc1139981fd08b4bf2fd4f00f6f86bdf2f31f527503c5\n---$


2. 模式匹配（允许字段值变化）

如果您想匹配相同结构但值可能不同的 AIGC 块（例如 ID 是其他十六进制字符串），可以使用更通用的正则：
^---\s*\nAIGC:\s*\n(?:\s+ContentProducer:[^\n]*\n)?(?:\s+ContentPropagator:[^\n]*\n)?(?:\s+Label:[^\n]*\n)?(?:\s+ProduceID:\s*"[^"]*"\n)?(?:\s+PropagateID:\s*"[^"]*"\n)?(?:\s+ReservedCode1:\s*[0-9a-f]+\n)?(?:\s+ReservedCode2:\s*[0-9a-f]+\n)?---$


简化版（更宽松）：

^---\s*\nAIGC:\s*\n(?:\s+.*\n)+---$


3. 提取具体字段的值

如果您需要提取其中的某个字段（例如 ProduceID），可以用捕获组：
ProduceID:\s*"([0-9a-f]{32})"


匹配后，第一个捕获组就是 ID 值。

注意事项

• 多行匹配时，请确保启用多行模式（如 Python 的 re.MULTILINE，JavaScript 的 m 标志）。

• 如果文本可能包含多余空格，可以将 \s+ 替换为 \s* 或 \s{4}（针对固定缩进）。

• 如果是在代码中解析，建议直接使用 YAML 解析器（如 PyYAML）而非正则，更准确可靠。

您可以根据实际场景调整正则的严格程度。如果需要进一步定制，请告诉我具体用途！ 😊