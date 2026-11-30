#!/usr/bin/env python3
"""Generates shared/packages/* (rebuilt stand-ins for the private @offgrid/* monorepo)."""
import json, os, re, sys
from pathlib import Path

names = json.load(open(sys.argv[1]))          # runtime symbol list
out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)

HELPER = r"""
const __warned = {};
const __warn = n => { if (!__warned[n]) { __warned[n] = 1; try { console.warn('[zero-shared] placeholder in use: ' + n); } catch (e) {} } };
const stub = (n, ret) => function () { __warn(n); return typeof ret === 'function' ? ret.apply(this, arguments) : ret; };
const stubClass = n => class { constructor() { __warn(n); return new Proxy(this, { get: (t, p) => (p in t ? t[p] : p === 'then' ? undefined : () => undefined) }); } };
"""

# ---- hand-written implementations (confident ones) ------------------------------------------
IMPL = {}
IMPL['@offgrid/design'] = r"""
let Platform = { OS: 'android' }; try { Platform = require('react-native').Platform; } catch (e) {}
const COLORS_LIGHT = {
  background: '#FFFFFF', surface: '#F5F6F8', surfaceLight: '#ECEEF2', surfaceGlass: 'rgba(255,255,255,0.8)',
  text: '#0F1115', textSecondary: '#4B5260', textMuted: '#7B8190',
  border: '#E2E5EB', borderLight: '#EEF0F4', heroBorder: '#CFE9DF', selectedFill: '#E6F6EF',
  primary: '#059669', primaryDark: '#047857', primaryLight: '#34D399', onPrimary: '#FFFFFF',
  error: '#DC2626', errorBackground: '#FDECEC', warning: '#D97706', info: '#2563EB', success: '#059669',
  trending: '#EA580C', overlay: 'rgba(0,0,0,0.45)',
};
const COLORS_DARK = {
  background: '#0B0C0F', surface: '#14161B', surfaceLight: '#1C1F26', surfaceGlass: 'rgba(20,22,27,0.8)',
  text: '#F3F4F6', textSecondary: '#B4B9C4', textMuted: '#868C99',
  border: '#272B34', borderLight: '#1E222A', heroBorder: '#14532D', selectedFill: '#0F2A22',
  primary: '#34D399', primaryDark: '#10B981', primaryLight: '#6EE7B7', onPrimary: '#04140E',
  error: '#F87171', errorBackground: '#2A1214', warning: '#FBBF24', info: '#60A5FA', success: '#34D399',
  trending: '#FB923C', overlay: 'rgba(0,0,0,0.6)',
};
const FONTS = { sans: undefined, mono: Platform.OS === 'ios' ? 'Menlo' : 'monospace' };
const t = (fontSize, lineHeight, fontWeight, extra) => Object.assign({ fontSize, lineHeight, fontWeight }, extra || {});
const TYPOGRAPHY = {
  display: t(32, 40, '600'), h1: t(24, 32, '600'), h2: t(20, 28, '600'), h3: t(17, 24, '600'),
  body: t(16, 24, '400'), bodySmall: t(14, 20, '400'), label: t(14, 20, '500'), labelSmall: t(12, 16, '500'),
  meta: t(12, 16, '400'), metaSmall: t(11, 14, '400'),
};
const SPACING = { xs: 4, sm: 8, md: 12, lg: 16, xl: 24, xxl: 32 };
const RADIUS = { sm: 6, md: 12, lg: 16, xl: 24, full: 999 };
const LIVING_FIELD = { dotAlphaLight: 0.1, dotAlphaDark: 0.16, breathMs: 4200 };
const ALIVE = { ringReach: 120, trailMs: 900, waveSpeed: 0.25, scrollDrift: 0.15, litAlphaLight: 0.35, litAlphaDark: 0.5, lightInMs: 220, holdAfterCancelMs: 600 };
module.exports = { COLORS_LIGHT, COLORS_DARK, FONTS, TYPOGRAPHY, SPACING, RADIUS, LIVING_FIELD, ALIVE };
"""
IMPL['@offgrid/i18n'] = r"""
const LOCALES = [
  { code: 'pt', name: 'Português', english: 'Portuguese' }, { code: 'es', name: 'Español', english: 'Spanish' },
  { code: 'fr', name: 'Français', english: 'French' }, { code: 'de', name: 'Deutsch', english: 'German' },
  { code: 'it', name: 'Italiano', english: 'Italian' }, { code: 'nl', name: 'Nederlands', english: 'Dutch' },
  { code: 'pl', name: 'Polski', english: 'Polish' }, { code: 'tr', name: 'Türkçe', english: 'Turkish' },
  { code: 'id', name: 'Bahasa Indonesia', english: 'Indonesian' }, { code: 'ru', name: 'Русский', english: 'Russian' },
  { code: 'ja', name: '日本語', english: 'Japanese' }, { code: 'zh', name: '中文', english: 'Chinese' },
];
const EN = { code: 'en', name: 'English', english: 'English' };
let current = EN; let catalog = null;
const find = tag => { const c = String(tag || '').toLowerCase().split(/[-_]/)[0]; return LOCALES.find(l => l.code === c) || (c === 'en' ? EN : null); };
function resolveLocale(system, picked) {
  if (picked) { const p = find(picked); if (p) { current = p; return p; } }
  for (const s of system || []) { const f = find(s); if (f) { current = f; return f; } }
  current = EN; return EN;
}
function setCatalog(code, strings) { catalog = strings && typeof strings === 'object' ? strings : null; if (code) current = find(code) || EN; }
function activeLocale() { return current; }
function t(text, ...args) {
  let s = catalog && typeof text === 'string' && catalog[text] ? catalog[text] : text;
  if (typeof s !== 'string') return s;
  return s.replace(/\{(\d+)\}/g, (m, i) => (args[Number(i)] !== undefined ? String(args[Number(i)]) : m));
}
module.exports = { LOCALES, activeLocale, resolveLocale, setCatalog, t };
"""
IMPL['@offgrid/failures'] = r"""
function taskReferenceFromResult(text) {
  if (typeof text !== 'string') return null;
  const m = text.match(/\btask[ _-]?(?:id|ref(?:erence)?)\s*[:=]\s*([\w-]+)/i);
  return m ? m[1] : null;
}
function visibleToolText(text) {
  if (typeof text !== 'string') return '';
  return text.split(/\n+/)[0].replace(/\s*(?:Do not|Don't)\s+call\b[^.]*\.?/gi, '').replace(/\s*task[ _-]?(?:id|ref(?:erence)?)\s*[:=]\s*[\w-]+/gi, '').trim();
}
module.exports = { taskReferenceFromResult, visibleToolText };
"""
IMPL['@offgrid/ui'] = r"""
const finite = v => typeof v === 'number' && Number.isFinite(v);
function projectProgress(input) {
  input = input || {};
  const total = finite(input.totalBytes) && input.totalBytes > 0 ? input.totalBytes : undefined;
  const current = finite(input.bytesDownloaded) && input.bytesDownloaded > 0 ? input.bytesDownloaded : 0;
  let pct;
  if (finite(input.progress)) pct = input.progress <= 1 ? input.progress * 100 : input.progress;
  else if (total) pct = (current / total) * 100;
  if (pct !== undefined) pct = Math.max(0, Math.min(100, pct));
  return {
    percentage: pct, currentBytes: current, totalBytes: total,
    bytesPerSecond: finite(input.bytesPerSecond) && input.bytesPerSecond >= 0 ? input.bytesPerSecond : undefined,
    status: input.status,
  };
}
function sampleProgressRate(prev, now) {
  const sample = { bytes: now.currentBytes, atMs: now.sampledAtMs };
  if (!prev || !finite(prev.bytes) || !finite(prev.atMs)) return { sample, bytesPerSecond: undefined };
  const dt = (now.sampledAtMs - prev.atMs) / 1000;
  if (dt < 0.5) return { sample: prev, bytesPerSecond: prev.bytesPerSecond };
  const raw = Math.max(0, (now.currentBytes - prev.bytes) / dt);
  const smoothed = finite(prev.bytesPerSecond) ? prev.bytesPerSecond * 0.6 + raw * 0.4 : raw;
  return { sample: { bytes: now.currentBytes, atMs: now.sampledAtMs, bytesPerSecond: smoothed }, bytesPerSecond: smoothed };
}
module.exports = { projectProgress, sampleProgressRate };
"""

# models: only formatting/limits implemented for certain
IMPL['@offgrid/models'] = r"""
const DEFAULT_MAX_TOOL_CALLS = 5, MIN_MAX_TOOL_CALLS = 1, MAX_MAX_TOOL_CALLS = 20, MAX_TOOL_RESULT_CHARS = 8000;
function formatFileSize(bytes) {
  if (!Number.isFinite(bytes) || bytes <= 0) return '0 B';
  const u = ['B', 'KB', 'MB', 'GB', 'TB']; let i = Math.min(u.length - 1, Math.floor(Math.log(bytes) / Math.log(1024)));
  const v = bytes / Math.pow(1024, i); return (v >= 100 || i === 0 ? v.toFixed(0) : v.toFixed(1)) + ' ' + u[i];
}
function normalizeMaxToolCalls(n) { const v = Math.round(Number(n)); return Number.isFinite(v) ? Math.max(MIN_MAX_TOOL_CALLS, Math.min(MAX_MAX_TOOL_CALLS, v)) : DEFAULT_MAX_TOOL_CALLS; }
function extractQuantization(name) { const m = String(name || '').match(/\b(I?Q\d(?:_[A-Z0-9]+)*|BF16|F16|F32)\b/i); return m ? m[1].toUpperCase() : 'Unknown'; }
function estimateTextTokens(text) { return Math.ceil(String(text || '').length / 4); }
function boundToolResult(text, max) { const cap = max || MAX_TOOL_RESULT_CHARS; const s = String(text == null ? '' : text); return s.length > cap ? s.slice(0, cap) + '\n[truncated]' : s; }
function parseLenientJson(text) { try { return JSON.parse(text); } catch (e) { try { return JSON.parse(String(text).replace(/[“”]/g, '"').replace(/([{,]\s*)([A-Za-z_][\w]*)\s*:/g, '$1"$2":')); } catch (e2) { return undefined; } } }
function parseToolArguments(raw) { if (raw && typeof raw === 'object') return raw; const v = parseLenientJson(raw); return v && typeof v === 'object' ? v : {}; }
function toolCallKey(call) { const f = (call && (call.function || call)) || {}; return (f.name || '') + ':' + JSON.stringify(f.arguments || {}); }
module.exports = { DEFAULT_MAX_TOOL_CALLS, MIN_MAX_TOOL_CALLS, MAX_MAX_TOOL_CALLS, MAX_TOOL_RESULT_CHARS, formatFileSize, normalizeMaxToolCalls, extractQuantization, estimateTextTokens, boundToolResult, parseLenientJson, parseToolArguments, toolCallKey };
"""
IMPL['@offgrid/rag/documents'] = r"""
const estimateTokens = t => Math.ceil(String(t || '').length / 4);
function textParts(text, size) { size = size || 3000; const s = String(text || ''); const out = []; for (let i = 0; i < s.length; i += size) out.push(s.slice(i, i + size)); return out.length ? out : ['']; }
const contentTerms = t => Array.from(new Set(String(t || '').toLowerCase().match(/[a-z0-9à-ÿ]{3,}/g) || []));
const indexedText = c => (c && (c.text || c.content)) || '';
module.exports = { estimateTokens, textParts, contentTerms, indexedText };
"""
IMPL['@offgrid/speech'] = r"""
const DEFAULT_SILENCE_AFTER_SPEECH_MS = 1200, DEFAULT_SPEAKER_DRAIN_MS = 400, SPEECH_ONSET_LOOKBACK_MS = 300, WAV_HEADER_BYTES = 44, WAV_HEADER_SCAN_BYTES = 4096;
const SILENCE_AFTER_SPEECH_CHOICES_MS = [800, 1200, 1800, 2500], SPEAKER_DRAIN_CHOICES_MS = [200, 400, 800];
const secondsLabel = ms => (ms / 1000).toFixed(1).replace(/\.0$/, '') + 's';
module.exports = { DEFAULT_SILENCE_AFTER_SPEECH_MS, DEFAULT_SPEAKER_DRAIN_MS, SPEECH_ONSET_LOOKBACK_MS, WAV_HEADER_BYTES, WAV_HEADER_SCAN_BYTES, SILENCE_AFTER_SPEECH_CHOICES_MS, SPEAKER_DRAIN_CHOICES_MS, secondsLabel };
"""

PKG = {  # package -> (dir, main file)
 '@offgrid/design': ('design', 'dist/index.js'), '@offgrid/failures': ('failures', 'dist/index.js'),
 '@offgrid/features': ('features', 'dist/index.js'), '@offgrid/i18n': ('i18n', 'dist/index.cjs'),
 '@offgrid/models': ('models', 'dist/index.js'), '@offgrid/rag': ('rag', 'dist/index.js'),
 '@offgrid/speech': ('speech', 'dist/index.cjs'), '@offgrid/sync': ('sync', 'dist/index.js'),
 '@offgrid/ui': ('ui', 'dist/index.js'),
}
EMPTY = [('notes', 'dist/index.cjs'), ('notes-editor', 'dist/webview-html.js'), ('writing', 'dist/index.cjs'), ('automation', 'dist/index.js')]

def default_for(n):
    if re.search(r'(ROWS|GROUPS|STARTERS|CHOICES_MS|OPTIONS|KEYS|CLOSERS|OPENERS|DELIMITERS|STYLES)$', n): return '[]'
    if re.search(r'(_MS|_BYTES|_TOKENS|_SIZE|_PORT|_THREADS|_CALLS|_CHARS|_AUTO)$', n): return '0'
    if n.endswith('_ENTITY') or n.endswith('_LABEL') or n.endswith('_STATUS') or n.endswith('_MARKER') or n.endswith('_URL'): return "'" + n.lower() + "'"
    if n == 'FEATURE_NAMES': return 'new Proxy({}, { get: (t, k) => String(k) })'
    if n == 'LICENCE_ACTION_LABEL': return 'new Proxy({}, { get: (t, k) => String(k) })'
    if n == 'EMPTY_LIVE_TRANSCRIPT': return '{ committed: "", partial: "" }'
    if n == 'CATALOG': return '[]'
    if re.fullmatch(r'[A-Z][A-Z0-9_]+', n): return '{}'
    return None

RET = {  # returns for placeholder functions (safe neutral values)
 'onboardingGroups': '[]', 'partsFor': '[]', 'tierOf': "'free'", 'modelKindsFor': '[]', 'guideTopicsFor': '[]',
 'extensionStores': '[]', 'licenceLine': 'null', 'toggleGroupPick': '(a)=>a', 'togglePartPick': '(a)=>a', 'togglePartAnywhere': '(a)=>a',
 'hasProAccess': 'false', 'safeChatExternalUrl': '(u)=>/^https?:/i.test(u)?u:null',
 'stripChatControlTokens': '(s)=>String(s==null?"":s).replace(/<\\|[^|>]*\\|>/g,"")', 'preprocessChatMarkdown': '(s)=>s',
 'isSupportingChatContext': 'false', 'isRuntimeOnlyMessage': 'false', 'splitCitations': '(s)=>[{ kind: "text", text: String(s||"") }]',
 'parseSearchBlock': '[]', 'describeTurnStatus': '(s)=>String((s&&s.kind)||"")', 'withoutChatsOnDevice': '(r)=>r',
 'searchRemoteComputer': 'Promise.resolve({ status: "ok", results: [] })', 'fitTier': '"unknown"', 'fitLabel': '""',
 'splitInlineReasoning': '(s)=>({ reasoning: "", content: String(s||"") })',
 'parseChatModelOutput': '(s)=>({ content: String(s||""), reasoning: "", toolCalls: [] })',
 'parseChatThinkingContent': '(s)=>({ thinking: "", content: String(s||"") })',
 'cleanModelName': '(s)=>String(s||"")', 'modelDisplayName': '(s)=>String(s||"")',
 'isLoadableOnDevice': 'true', 'isRawModelName': 'false', 'isCompanionFile': 'false', 'isDraftModelFile': 'false', 'isMtpHeadFile': 'false', 'isImatrixFile': 'false',
 'boostPromoVisible': 'false', 'mobileUseMmap': 'true', 'prefersQ4_0': 'false', 'micShouldBeOpen': 'false', 'speechMayPlay': 'true',
}
def ret_for(n):
    r = RET.get(n)
    if r is None: return 'undefined'
    return r

files = {}
stubs_report = {}
for mod, (d, main) in PKG.items():
    needed = {k for k in names.get(mod, {})}
    if mod == '@offgrid/rag':
        needed |= set(names.get('@offgrid/rag/documents', {}))
    impl = IMPL.get(mod, 'module.exports = {};\n')
    # rag/documents implementation lives in rag/dist/documents/index.js
    code = HELPER + impl + '\n'
    placeholders = []
    for n in sorted(needed):
        if re.search(r'module\.exports\s*=\s*\{[^}]*\b' + re.escape(n) + r'\b', impl): continue
        placeholders.append(n)
    lines = ''
    for n in placeholders:
        dv = default_for(n)
        if dv is not None: lines += f'module.exports.{n} = {dv};\n'
        elif n[0].isupper(): lines += f'module.exports.{n} = stubClass({json.dumps(n)});\n'
        else:
            r = ret_for(n)
            if r.startswith('(') : lines += f'module.exports.{n} = {r};\n'
            else: lines += f'module.exports.{n} = stub({json.dumps(n)}, {r});\n'
    code += lines
    files[f'{d}/{main}'] = code
    stubs_report[mod] = placeholders
    pj = {'name': mod, 'version': '0.0.0-zero', 'main': main, 'private': True}
    files[f'{d}/package.json'] = json.dumps(pj, indent=2)
# rag/documents separate file (own implementation)
docs_impl = IMPL['@offgrid/rag/documents']
docs_needed = sorted(names['@offgrid/rag/documents'])
dcode = HELPER + docs_impl + '\n'
for n in docs_needed:
    if re.search(r'module\.exports\s*=\s*\{[^}]*\b' + re.escape(n) + r'\b', docs_impl): continue
    dcode += (f'module.exports.{n} = stubClass({json.dumps(n)});\n' if n[0].isupper() else
              (f'module.exports.{n} = {RET[n]};\n' if n in RET and RET[n].startswith('(') else f'module.exports.{n} = stub({json.dumps(n)}, {ret_for(n)});\n'))
files['rag/dist/documents/index.js'] = dcode
# rag main: re-export only its own symbols
rcode = HELPER
for n in sorted(names['@offgrid/rag']):
    r = ret_for(n)
    rcode += f'module.exports.{n} = ' + (r if r.startswith('(') else f'stub({json.dumps(n)}, {r})') + ';\n'
files['rag/dist/index.js'] = rcode
# sync subpaths
files['sync/dist/adapters/rn-tcp.js'] = HELPER + "module.exports.RnTcpTransport = stubClass('RnTcpTransport');\n"
files['sync/dist/adapters/rn-discovery.js'] = HELPER + "module.exports.RnDiscovery = stubClass('RnDiscovery');\n"
files['sync/dist/portable/index.js'] = 'module.exports = {};\n'
# i18n extras
files['i18n/dist/jsx-runtime.cjs'] = "module.exports = require('react/jsx-runtime');\n"
files['i18n/dist/jsx-dev-runtime.cjs'] = "module.exports = require('react/jsx-dev-runtime');\n"
for loc in ['de','es','fr','it','nl','pl','pt','tr','id','ru','ja','zh']:
    files[f'i18n/catalogs/{loc}/mobile.json'] = '{}'
# empty packages
for d, main in EMPTY:
    files[f'{d}/{main}'] = 'module.exports = {};\n'
    files[f'{d}/package.json'] = json.dumps({'name': '@offgrid/' + d, 'version': '0.0.0-zero', 'main': main, 'private': True}, indent=2)

for rel, content in files.items():
    p = out / 'packages' / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding='utf-8')
(out / 'PLACEHOLDERS.json').write_text(json.dumps(stubs_report, indent=2, ensure_ascii=False))
print('written', len(files), 'files')
for m, v in stubs_report.items(): print(m, 'placeholders:', len(v))
