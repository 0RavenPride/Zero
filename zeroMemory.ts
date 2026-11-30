// Zero: persistent on-device memory. The model itself is not retrained; Zero "evolves" by
// remembering facts about the user and receiving them in its system prompt on every turn.
import { create } from 'zustand';
import { persist, createJSONStorage } from 'zustand/middleware';
import AsyncStorage from '@react-native-async-storage/async-storage';

export type ZeroFact = {
  id: string;
  text: string;
  createdAt: number;
  lastSeenAt: number;
  seen: number;
};

type ZeroMemoryState = {
  facts: ZeroFact[];
  addFact: (text: string) => void;
  forget: (id: string) => void;
  clear: () => void;
};

const MAX_FACTS = 200;
const MAX_BLOCK_CHARS = 900; // keeps the prompt small for 4k-context models

const norm = (s: string): string =>
  s.toLowerCase().replace(/[^a-z0-9à-ÿ\s]/g, '').replace(/\s+/g, ' ').trim();

export const useZeroMemory = create<ZeroMemoryState>()(
  persist(
    (set, get) => ({
      facts: [],
      addFact: text => {
        const clean = text.trim().replace(/\s+/g, ' ').slice(0, 200);
        if (clean.length < 3) return;
        const key = norm(clean);
        const now = Date.now();
        const facts = get().facts;
        const existing = facts.find(f => norm(f.text) === key);
        if (existing) {
          set({
            facts: facts.map(f =>
              f === existing ? { ...f, seen: f.seen + 1, lastSeenAt: now } : f,
            ),
          });
          return;
        }
        const fact: ZeroFact = {
          id: `${now}-${Math.random().toString(36).slice(2, 8)}`,
          text: clean,
          createdAt: now,
          lastSeenAt: now,
          seen: 1,
        };
        set({ facts: [fact, ...facts].slice(0, MAX_FACTS) });
      },
      forget: id => set({ facts: get().facts.filter(f => f.id !== id) }),
      clear: () => set({ facts: [] }),
    }),
    { name: 'zero-memory-v1', storage: createJSONStorage(() => AsyncStorage) },
  ),
);

const W = "([A-Za-zÀ-ÿ0-9][^.,!?;\\n]{1,60})";
const NAME = "([A-Za-zÀ-ÿ'-]{2,}(?: [A-Za-zÀ-ÿ'-]{2,})?)";

const RULES: Array<[RegExp, (m: RegExpMatchArray) => string]> = [
  [new RegExp(`\\b(?:meu nome é|me chamo|pode me chamar de)\\s+${NAME}`, 'i'), m => `O usuário se chama ${m[1]}`],
  [new RegExp(`\\bmoro (em|no|na)\\s+${W}`, 'i'), m => `O usuário mora ${m[1]} ${m[2]}`],
  [new RegExp(`\\btrabalho (com|como|na|no|em|para)\\s+${W}`, 'i'), m => `O usuário trabalha ${m[1]} ${m[2]}`],
  [new RegExp(`\\b(?:gosto|adoro|amo) (?:muito )?(?:de )?${W}`, 'i'), m => `O usuário gosta de ${m[1]}`],
  [new RegExp(`\\b(?:odeio|detesto|não gosto de)\\s+${W}`, 'i'), m => `O usuário não gosta de ${m[1]}`],
  [new RegExp(`\\bprefiro\\s+${W}`, 'i'), m => `O usuário prefere ${m[1]}`],
  [new RegExp(`\\bmy name is\\s+${NAME}`, 'i'), m => `The user's name is ${m[1]}`],
  [new RegExp(`\\bi live (in|at)\\s+${W}`, 'i'), m => `The user lives ${m[1]} ${m[2]}`],
  [new RegExp(`\\bi work (as|at|in|with|for)\\s+${W}`, 'i'), m => `The user works ${m[1]} ${m[2]}`],
  [new RegExp(`\\bi (?:really )?(?:like|love|enjoy)\\s+${W}`, 'i'), m => `The user likes ${m[1]}`],
  [new RegExp(`\\bi (?:hate|dislike)\\s+${W}`, 'i'), m => `The user dislikes ${m[1]}`],
  [new RegExp(`\\bi prefer\\s+${W}`, 'i'), m => `The user prefers ${m[1]}`],
];

const EXPLICIT = /^\s*(?:zero[,:]?\s*)?(?:lembre(?:-se)?|guarde|anote|memorize|remember)(?:\s+(?:disso|isso|que|this|that))?\s*[:,-]?\s+([\s\S]{3,})$/i;
const FORGET_ALL = /^\s*(?:zero[,:]?\s*)?(?:esque[cç]a tudo|apague (?:sua )?mem[oó]ria|forget everything)\b/i;

/** Call with each message the user sends. Learns facts; "esqueça tudo" wipes the memory. */
export function learnFromUserMessage(text: string): void {
  try {
    const store = useZeroMemory.getState();
    if (FORGET_ALL.test(text)) {
      store.clear();
      return;
    }
    const explicit = text.match(EXPLICIT);
    if (explicit) {
      store.addFact(explicit[1]);
      return;
    }
    if (text.trim().endsWith('?')) return; // questions are not statements about the user
    for (const [re, build] of RULES) {
      const m = text.match(re);
      if (m) store.addFact(build(m));
    }
  } catch {
    // memory must never break chat
  }
}

/** The system prompt plus what Zero has learned so far. */
export function withZeroMemory(systemPrompt: string): string {
  const facts = [...useZeroMemory.getState().facts].sort(
    (a, b) => b.seen - a.seen || b.lastSeenAt - a.lastSeenAt,
  );
  if (facts.length === 0) return systemPrompt;
  const lines: string[] = [];
  let used = 0;
  for (const f of facts) {
    if (used + f.text.length > MAX_BLOCK_CHARS) break;
    lines.push(`- ${f.text}`);
    used += f.text.length;
  }
  return (
    `${systemPrompt}\n\nWhat you have learned about the user so far (private memory). ` +
    `Use it naturally to be more personal and useful, never recite it as a list, never invent ` +
    `memories, and trust the user's latest message over it:\n${lines.join('\n')}`
  );
}
