// 內建器材清單與部位。使用者自己新增的器材存在設定（customEquipment），不改這個檔。

export const BODY_PARTS = ['胸', '背', '肩', '手臂', '腿', '臀', '核心', '其他'];

export const PRESET_EQUIPMENT = [
  { name: '胸推機', bodyPart: '胸' },
  { name: '上斜胸推機', bodyPart: '胸' },
  { name: '蝴蝶機（夾胸機）', bodyPart: '胸' },
  { name: '槓鈴臥推', bodyPart: '胸' },
  { name: '啞鈴臥推', bodyPart: '胸' },

  { name: '滑輪下拉（高位下拉）', bodyPart: '背' },
  { name: '坐姿划船機', bodyPart: '背' },
  { name: 'T 槓划船', bodyPart: '背' },
  { name: '輔助引體向上機', bodyPart: '背' },
  { name: '背部伸展機', bodyPart: '背' },

  { name: '肩推機', bodyPart: '肩' },
  { name: '側平舉機', bodyPart: '肩' },
  { name: '反向飛鳥機', bodyPart: '肩' },

  { name: '二頭彎舉訓練機', bodyPart: '手臂' },
  { name: '三頭伸展機', bodyPart: '手臂' },
  { name: '繩索三頭下壓', bodyPart: '手臂' },
  { name: '啞鈴彎舉', bodyPart: '手臂' },

  { name: '腿推機', bodyPart: '腿' },
  { name: '腿伸展機', bodyPart: '腿' },
  { name: '腿彎舉機', bodyPart: '腿' },
  { name: '髖內收訓練機', bodyPart: '腿' },
  { name: '髖外展訓練機', bodyPart: '腿' },
  { name: '小腿提踵機', bodyPart: '腿' },
  { name: '深蹲（槓鈴）', bodyPart: '腿' },
  { name: '史密斯機', bodyPart: '腿' },

  { name: '臀部訓練機（後踢臀）', bodyPart: '臀' },
  { name: '臀推機', bodyPart: '臀' },

  { name: '腹部訓練機', bodyPart: '核心' },
  { name: '轉體機', bodyPart: '核心' },

  { name: '繩索滑輪機', bodyPart: '其他' },
  { name: '壺鈴', bodyPart: '其他' },
];

/** 內建＋自訂合併；自訂的名稱如果跟內建重複，以內建為準。 */
export function allEquipment(custom) {
  const seen = new Set(PRESET_EQUIPMENT.map((e) => e.name));
  const extra = (custom || []).filter((e) => e && typeof e.name === 'string' && !seen.has(e.name));
  return [...PRESET_EQUIPMENT, ...extra];
}

export function findEquipment(list, name) {
  return list.find((e) => e.name === name) || null;
}

export function normalizeBodyPart(part) {
  return BODY_PARTS.includes(part) ? part : '其他';
}
