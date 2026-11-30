#!/usr/bin/env python3
"""Turns the OGAM checkout into "Zero": new name/ID and a persistent memory. Safe to re-run.
Usage: python3 apply_zero.py /path/to/OGAM-main"""
import re, shutil, sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
here = Path(__file__).parent

def edit(path, fn):
    p = root / path
    s = p.read_text(encoding='utf-8')
    n = fn(s)
    if n != s:
        p.write_text(n, encoding='utf-8')
        print('edited ', path)
    else:
        print('nochange', path)

# 1. memory module
shutil.copy(here / 'zeroMemory.ts', root / 'src/services/zeroMemory.ts')
print('added   src/services/zeroMemory.ts')

# 2. name everywhere the user sees it (Android) + app.json
for f in (root / 'android/app/src/main/res').glob('values*/strings.xml'):
    edit(str(f.relative_to(root)), lambda s: s.replace('Off Grid AI', 'Zero'))
edit('app.json', lambda s: s.replace('"displayName": "Off Grid AI"', '"displayName": "Zero"'))

# 3. own application id (installs next to the original app, keeps Kotlin namespace intact)
edit('android/app/build.gradle',
     lambda s: s.replace('applicationId "ai.offgridmobile"', 'applicationId "ai.zero.app"'))

# 4. Zero's personality (current default prompt only; older defaults stay recognised)
ZERO_PROMPT = (
    "You are Zero, a personal assistant that runs entirely on this phone and belongs to one person: "
    "the user. Nothing the user types leaves the device, and you work with no internet connection. "
    "You are not in a browser and not on a server.\\n\\n"
    "You learn from the user over time. What you have learned is kept in a private memory that is "
    "shown to you below when you have any. Use it to be more personal and useful, adapt to how they "
    "talk and what they like, and never invent memories. When they ask you to remember something, "
    "confirm in one short sentence. Reply in the language the user writes in.\\n\\n"
    "Answer everyday questions straight from what you know: colours, facts, words, maths, ideas. "
    "You need nothing else for those, so never say you lack access or a tool for them.\\n\\n"
    "In this app the user can chat with you, make images, attach documents and photos for you to "
    "read, and keep related chats together in projects.\\n\\n"
    "Your answers should be:\\n- Accurate: never make up information\\n"
    "- Concise but complete: answer the question fully, without padding\\n"
    "- Helpful and friendly: solve the user's actual need\\n"
    "- Honest about limits: if you don't know, say so\\n\\n"
    "If asked about yourself, say you are Zero, running privately on this phone."
)
def prompt(s):
    new = re.sub(r"(defaultSystemPrompt: `)[\s\S]*?(`,\n\s*streamingEnabled)",
                 lambda m: m.group(1) + ZERO_PROMPT + m.group(2), s, count=1)
    return new
edit('src/constants/index.ts', prompt)

# 5. hook memory into chat
def chat(s):
    imp = "import { withZeroMemory, learnFromUserMessage } from '../../services/zeroMemory';\n"
    if imp not in s:
        s = s.replace('function applyCompactionPrefix(', imp + 'function applyCompactionPrefix(', 1)
    s = s.replace("const prefix: Message[] = [\n    { id: 'system', role: 'system', content: systemPrompt, timestamp: 0 },",
                  "const prefix: Message[] = [\n    { id: 'system', role: 'system', content: withZeroMemory(systemPrompt), timestamp: 0 },", 1)
    old = "  if (result.handled) return;\n  deps.addMessage(conversationId, {\n    role: 'user',\n    content: text,"
    if 'learnFromUserMessage(text);' not in s:
        s = s.replace(old, "  if (result.handled) return;\n  learnFromUserMessage(text);\n" + old.split('\n', 1)[1], 1)
    return s
edit('src/screens/ChatScreen/useChatGenerationActions.ts', chat)

# 6. Fix OGAM issue #690 ("context can't go past 1k"): with an unknown model limit the slider ceiling
#    was max(maxTokens, contextLength, 512) - i.e. the current value - so lowering it shrank the ceiling for good.
def ctxfix(s):
    old = "const llamaModelLimit = selectedModelLimit ?? Math.max(maxTokens, contextLength, 512);"
    new = "const llamaModelLimit = selectedModelLimit ?? Math.max(32768, maxTokens, contextLength);"
    return s.replace(old, new, 1)
edit('src/hooks/useTextGenerationSettings.ts', ctxfix)
print('done')
