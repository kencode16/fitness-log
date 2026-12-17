// AI 辨識：把照片送給 Claude，讀出器材、部位、重量。
// 用 Anthropic 官方 SDK（打包在 vendor/anthropic-sdk.mjs），從手機直接呼叫 API；金鑰是使用者自己在設定頁輸入的。

import Anthropic from '../vendor/anthropic-sdk.mjs';
import { BODY_PARTS } from './equipment.js';

export const AI_MODEL = 'claude-opus-5-5';
// Claude Opus 5.5 官方價格（美元／每百萬 token），只拿來顯示「大約花多少」
const PRICE_IN = 4;
const PRICE_OUT = 20;

const SCHEMA = {
  type: 'object',
  properties: {
    equipment: { type: 'string' },
    equipment_in_list: { type: 'boolean' },
    body_part: { type: 'string', enum: BODY_PARTS },
    weight_found: { type: 'boolean' },
    weight: { type: 'number' },
    unit: { type: 'string', enum: ['kg', 'lb'] },
    how_read: { type: 'string' },
    confidence: { type: 'string', enum: ['高', '中', '低'] },
  },
  required: ['equipment', 'equipment_in_list', 'body_part', 'weight_found', 'weight', 'unit', 'how_read', 'confidence'],
  additionalProperties: false,
};

const SYSTEM = `你是健身紀錄 App 的助理。使用者會給你 1 到 4 張在健身房拍的照片，都是同一台器材、同一個訓練重量（例如一張拍器材上的名稱貼紙，一張拍配重片和插銷）。請綜合所有照片判斷下面幾件事，用繁體中文回答。

1. 器材 equipment：優先從使用者給的器材清單挑最接近的，名稱要一字不差照抄，equipment_in_list 設 true。清單裡沒有合適的，才自己取一個簡短的繁體中文名稱（例如「腿推機」「臀部訓練機」），equipment_in_list 設 false。機器上的貼紙常寫名稱（中文如「二頭彎舉訓練機」，或英文如 LEG PRESS、GLUTE MASTER），要參考。清單名稱括號裡是品牌和機器上的英文名稱（例如「腿推機（HOIST Leg Press）」）；使用者健身房的器材品牌主要是 HOIST、Matrix、Hammer Strength。照片看得到品牌 logo 或英文名稱時，挑品牌和名稱都對得上的那一個；看不出品牌，才挑沒有品牌的通用名稱。
2. 部位 body_part：從選項挑一個。
3. 重量 weight／unit（插銷式配重片的機器）：
   - 找插銷（通常是黃色、橘色或紅色的圓頭）插在哪一片配重片，那一片上印的數字就是重量。插銷的圓頭會蓋住它所在那片的孔和部分標籤，要用「哪一片的標籤被圓頭擋住」以及上下沒被擋住的標籤來判斷。
   - 配重片常常同時印 lbs 和 kg。使用者偏好的單位有印出來，就用那個單位印的數字，不要自己換算；只印另一種單位，就用印出來的單位回答。
   - 配重片最上面那塊（頂板）連著的加重桿上如果掛了小片（例如 2.5 lbs、1.1 kg），要把小片加進總重，並在 how_read 說明怎麼加的。固定在機架上、沒有連著配重片的收納桿上掛的小片不算。
   - 槓鈴、啞鈴、掛片式器材：把看得到的槓片加總；槓鈴桿本身的重量照常見規格估，並在 how_read 說明。
   - 看不清楚就 weight_found 設 false、weight 填 0，不要硬猜。插銷位置在兩片之間難以判斷時，填比較可能的那個，在 how_read 寫出另一個可能的數字，confidence 設「低」。
4. how_read：用一到兩句話說明你怎麼判斷的，例如「插銷插在標示 140 LBS / 64 KGS 的那片」。
5. confidence：整體把握，高／中／低。`;

function userText(equipmentNames, preferredUnit) {
  return [
    `器材清單：${equipmentNames.join('、')}`,
    `部位選項：${BODY_PARTS.join('、')}`,
    `使用者偏好的單位：${preferredUnit === 'lb' ? 'lb（磅）' : 'kg（公斤）'}`,
    '請判斷照片中的器材、部位和重量。',
  ].join('\n');
}

// 只有在本機開發測試（127.0.0.1／localhost）時，才允許網址參數 ?devapi=路徑 把請求導到假的測試伺服器
function devBaseURL() {
  if (!['127.0.0.1', 'localhost'].includes(location.hostname)) return undefined;
  const p = new URLSearchParams(location.search).get('devapi');
  return p && p.startsWith('/') ? location.origin + p : undefined;
}

function makeClient(apiKey) {
  return new Anthropic({
    apiKey,
    dangerouslyAllowBrowser: true, // 金鑰是使用者自己的、只存在自己手機，見 設計說明.md
    baseURL: devBaseURL(),
    timeout: 120_000,
    maxRetries: 2,
  });
}

/**
 * 送照片給 Claude 辨識。
 * @param {{apiKey:string, imagesBase64:string[], equipmentNames:string[], preferredUnit:'kg'|'lb', signal?:AbortSignal}} p
 * @returns {Promise<{equipment, equipmentInList, bodyPart, weightFound, weight, unit, howRead, confidence, model, usage, costUSD}>}
 */
export async function recognize({ apiKey, imagesBase64, equipmentNames, preferredUnit, signal }) {
  if (!apiKey) throw new UserFacingError('還沒設定 Claude API 金鑰，請先到「設定」輸入。');
  if (!imagesBase64.length) throw new UserFacingError('請先加入至少一張照片。');

  const client = makeClient(apiKey);
  const content = [
    ...imagesBase64.map((data) => ({ type: 'image', source: { type: 'base64', media_type: 'image/jpeg', data } })),
    { type: 'text', text: userText(equipmentNames, preferredUnit) },
  ];

  const response = await client.beta.messages.create(
    {
      model: AI_MODEL,
      max_tokens: 8000,
      betas: ['server-side-fallback-2026-07-01'],
      fallbacks: 'default', // 萬一被安全機制誤擋，由伺服器自動改用備援模型再試一次
      system: SYSTEM,
      output_config: {
        effort: 'medium',
        format: { type: 'json_schema', schema: SCHEMA },
      },
      messages: [{ role: 'user', content }],
    },
    { signal },
  );

  if (response.stop_reason === 'refusal') {
    throw new UserFacingError('AI 這次沒有回答（被安全機制擋下），請手動填寫。');
  }
  if (response.stop_reason === 'max_tokens') {
    throw new UserFacingError('AI 的回答被截斷了，請再按一次辨識，或手動填寫。');
  }
  const textBlock = (response.content || []).find((b) => b.type === 'text');
  if (!textBlock) throw new UserFacingError('AI 沒有回傳內容，請再試一次或手動填寫。');

  let raw;
  try {
    raw = JSON.parse(textBlock.text);
  } catch {
    throw new UserFacingError('AI 回傳的格式看不懂，請再試一次或手動填寫。');
  }
  const out = validate(raw);
  const usage = response.usage || {};
  const inTok = (usage.input_tokens || 0) + (usage.cache_creation_input_tokens || 0) + (usage.cache_read_input_tokens || 0);
  const outTok = usage.output_tokens || 0;
  return {
    ...out,
    model: response.model || AI_MODEL,
    usage: { input: inTok, output: outTok },
    costUSD: (inTok * PRICE_IN + outTok * PRICE_OUT) / 1e6,
  };
}

/** 結構化輸出理論上一定符合格式，這裡再檢查一次，不合就當作沒辨識到。 */
function validate(r) {
  if (!r || typeof r !== 'object') throw new UserFacingError('AI 回傳的格式看不懂，請手動填寫。');
  const str = (v, max) => (typeof v === 'string' ? v.trim().slice(0, max) : '');
  const weight = Number(r.weight);
  const weightFound = r.weight_found === true && Number.isFinite(weight) && weight > 0 && weight < 1000;
  return {
    equipment: str(r.equipment, 30),
    equipmentInList: r.equipment_in_list === true,
    bodyPart: BODY_PARTS.includes(r.body_part) ? r.body_part : '其他',
    weightFound,
    weight: weightFound ? Math.round(weight * 100) / 100 : null,
    unit: r.unit === 'lb' ? 'lb' : 'kg',
    howRead: str(r.how_read, 300),
    confidence: ['高', '中', '低'].includes(r.confidence) ? r.confidence : '低',
  };
}

/** 檢查金鑰能不能用（列出模型清單，不收費）。 */
export async function checkKey(apiKey) {
  const client = makeClient(apiKey);
  const page = await client.models.list({ limit: 1 });
  return Array.isArray(page.data);
}

export class UserFacingError extends Error {}

/** 這個錯誤是不是要去設定頁修金鑰 */
export function needsKeyFix(e) {
  return e instanceof Anthropic.AuthenticationError || e instanceof Anthropic.PermissionDeniedError;
}

/** 把各種錯誤轉成給使用者看的一句話（不顯示金鑰或系統細節）。 */
export function describeError(e) {
  if (e instanceof UserFacingError) return e.message;
  if (e instanceof Anthropic.APIUserAbortError || e?.name === 'AbortError') return '已取消辨識。';
  if (e instanceof Anthropic.AuthenticationError) return 'API 金鑰不對或已失效，請到「設定」重新輸入。';
  if (e instanceof Anthropic.PermissionDeniedError) return '這把金鑰沒有權限使用這個模型，請到 Claude Console 確認。';
  if (e instanceof Anthropic.RateLimitError) return '短時間用太多次了，請過一分鐘再試。';
  if (e instanceof Anthropic.APIConnectionTimeoutError) return 'AI 回應太久，請再試一次。';
  if (e instanceof Anthropic.APIConnectionError) return '連不上網路，請確認有網路後再試，或先手動填寫。';
  if (e instanceof Anthropic.BadRequestError) {
    // 例如帳戶額度不足，API 會在訊息裡說明原因
    return `AI 服務拒絕這次請求：${shortMessage(e)}`;
  }
  if (e instanceof Anthropic.InternalServerError) return 'AI 服務暫時忙碌或故障，請稍後再試。';
  if (e instanceof Anthropic.APIError) return `AI 服務回傳錯誤（${e.status ?? '未知'}），請稍後再試。`;
  return '辨識失敗，請再試一次或手動填寫。';
}

function shortMessage(e) {
  const m = e?.error?.error?.message || e?.message || '';
  return String(m).slice(0, 160) || '未提供原因';
}
