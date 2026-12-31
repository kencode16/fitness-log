// 內建器材清單與部位。使用者自己新增的器材存在設定（customEquipment），不改這個檔。
//
// v1.2.0（2026-12-17）加入使用者健身房用的三個品牌：HOIST、Matrix、Hammer Strength。
// 名稱寫成「中文（品牌 機台英文名）」，方便對照機台上的標示；英文名取自官方或經銷商型錄，中文說明見各段。
// 名稱就是存進紀錄的字串：改名時把舊名稱放進 oldNames，舊紀錄的「上次重量」才接得上。

export const BODY_PARTS = ['胸', '背', '肩', '手臂', '腿', '臀', '核心', '其他'];

/** 品牌（下拉選單的分組順序）。沒有 brand 的是通用名稱。 */
export const BRANDS = ['HOIST', 'Matrix', 'Hammer Strength'];

// 每筆：[中文, 英文, 部位, 動作類型（對應 illus/<動作>.svg 示意圖和 js/guides.js 的操作要點；null＝沒有示意圖）, 舊名稱（可省略）]
// 一台機器能做兩種動作的（臀腿／反向挺髖、胸推／划船兩用、輔助引體向上／撐體…），動作類型寫成陣列：第一種是 motion（清單縮圖、練哪裡用這種），全部在 motions（「怎麼操作」可以切換）。
function brandItems(brand, token, rows) {
  return rows.map(([zh, en, bodyPart, motion, oldNames]) => ({
    name: `${zh}（${token} ${en}）`,
    bodyPart,
    brand,
    en,
    ...(Array.isArray(motion) ? { motion: motion[0], motions: motion } : motion ? { motion } : {}),
    ...(oldNames ? { oldNames } : {}),
  }));
}

// HOIST ROC-IT。英文名取自經銷商型錄（fitnesszone.com、sport.co.th，三家經銷商品項一致；HOIST 官網查詢時被限流沒讀到）。
// 中文是 Claude 依英文翻的（查不到官方中文）。
const HOIST = [
  // 插銷式（ROC-IT Selectorized，RS-1xxx／RS-2xxx）
  ['胸推機', 'Chest Press', '胸', 'chest_press'],
  ['蝴蝶機', 'Pec Fly', '胸', 'pec_fly'],
  ['滑輪下拉', 'Lat Pulldown', '背', 'lat_pulldown'],
  ['坐姿划船', 'Seated Mid Row', '背', 'seated_row'],
  ['下背伸展', 'Low Back', '背', 'back_ext'],
  ['輔助引體向上／撐體', 'Chin/Dip Assist', '背', ['assist_pullup', 'assist_dip']],
  ['肩推機', 'Shoulder Press', '肩', 'shoulder_press'],
  ['側平舉', 'Lateral Raise', '肩', 'lateral_raise'],
  ['二頭彎舉', 'Biceps Curl', '手臂', 'biceps_curl'],
  ['三頭伸展', 'Triceps Extension', '手臂', 'triceps_ext'],
  ['坐姿撐體', 'Seated Dip', '手臂', 'seated_dip'],
  ['腿推機', 'Leg Press', '腿', 'leg_press', ['腿推機']], // 12-12 照片上的機台
  ['腿伸展', 'Leg Extension', '腿', 'leg_ext'],
  ['腿彎舉', 'Leg Curl', '腿', 'seated_leg_curl'],
  ['俯臥腿彎舉', 'Prone Leg Curl', '腿', 'prone_leg_curl'],
  ['大腿內側（內收）', 'Inner Thigh', '腿', 'adductor'],
  ['大腿外側（外展）', 'Outer Thigh', '腿', 'abductor'],
  ['旋轉提踵', 'Rotary Calf', '腿', 'calf'],
  ['臀部訓練機', 'Glute Master', '臀', 'glute_kickback', ['臀部訓練機（後踢臀）']], // 12-12 照片上的機台
  ['腹部訓練機', 'Abdominals', '核心', 'ab_crunch'],
  ['轉體機', 'Rotary Torso', '核心', 'rotary_torso'],
  // 掛片式（ROC-IT Plate Loaded，RPL-xxxx；HOIST 2013 型錄＋經銷商目前品項一致）
  ['掛片式胸推', 'Chest Press', '胸', 'chest_press'],
  ['掛片式上斜胸推', 'Incline Press', '胸', 'incline_press'],
  ['掛片式下斜胸推', 'Decline Press', '胸', 'decline_press'],
  ['掛片式滑輪下拉', 'Lat Pulldown', '背', 'lat_pulldown'],
  ['掛片式坐姿划船', 'Seated Mid Row', '背', 'seated_row'],
  ['掛片式肩推', 'Shoulder Press', '肩', 'shoulder_press'],
  ['掛片式二頭彎舉', 'Biceps Curl', '手臂', 'biceps_curl'],
  ['掛片式坐姿撐體', 'Seated Dip', '手臂', 'seated_dip'],
  ['掛片式雙動作腿推', 'Dual Action Leg Press', '腿', 'leg_press'],
  ['掛片式哈克深蹲／硬舉', 'Hack Squat/Dead Lift', '腿', 'squat_machine'],
  ['掛片式坐姿提踵', 'Seated Calf Raise', '腿', 'calf'],
  ['掛片式站姿提踵', 'Standing Calf Raise', '腿', 'calf'],
  ['掛片式腹部訓練機', 'Abdominals', '核心', 'ab_crunch'],
];

// Matrix 插銷式。台灣官網（tw.matrixfitness.com）分 Ultra、Aura、Versa、Go 系列，各系列名稱不同；
// 使用者健身房是哪個系列查不到，所以用官方中文名最齊全的 Ultra 系列（去掉系列名），再補 Aura 才有的 2 種。
// 中文：Ultra 是官方台灣中文名；照片上看過的 3 台用機台貼紙上的中文；臀推、Aura 的 2 種是 Claude 翻的。
const MATRIX = [
  ['合式胸推訓練機', 'Converging Chest Press', '胸', 'chest_press'],
  ['蝴蝶機及後三角訓練機', 'Pec Fly Rear Delt', '胸', ['pec_fly', 'rear_delt']],
  ['高拉划船機', 'Diverging Lat Pulldown', '背', 'lat_pulldown'],
  ['低拉划船機', 'Diverging Seated Row', '背', 'seated_row'],
  ['背部訓練機', 'Back Extension', '背', 'back_ext'],
  ['輔助引體向上機', 'Dip Chin Assist', '背', ['assist_pullup', 'assist_dip']], // Aura
  ['合式肩推訓練機', 'Converging Shoulder Press', '肩', 'shoulder_press'],
  ['肩側平舉訓練機', 'Lateral Raise', '肩', 'lateral_raise'],
  ['二頭彎舉訓練機', 'Biceps Curl', '手臂', 'biceps_curl', ['二頭彎舉訓練機']], // 12-12 照片上的機台
  ['臂部彎舉訓練器', 'Dependent Arm Curl', '手臂', 'biceps_curl'],
  ['三頭肌訓練機', 'Triceps Press', '手臂', 'seated_dip'],
  ['三頭肌伸展訓練機', 'Triceps Extension', '手臂', 'triceps_ext'],
  ['腿推蹬訓練機', 'Leg Press', '腿', 'leg_press'],
  ['大腿伸展訓練機', 'Leg Extension', '腿', 'leg_ext'],
  ['坐式大腿屈曲訓練機', 'Seated Leg Curl', '腿', 'seated_leg_curl'],
  ['臥式大腿屈曲訓練機', 'Prone Leg Curl', '腿', 'prone_leg_curl'],
  ['髖內收訓練機', 'Hip Adductor', '腿', 'adductor', ['髖內收訓練機']], // 12-12 照片上的機台
  ['腿外展訓練機', 'Hip Abductor', '腿', 'abductor'],
  ['小腿伸展訓練機', 'Calf Extension', '腿', 'calf'],
  ['臀部訓練機', 'Glute', '臀', 'glute_kickback'],
  ['臀推訓練機', 'Hip Thrust', '臀', 'hip_thrust'],
  ['髖部旋轉訓練機', 'Rotary Hip', '臀', 'rotary_hip'], // Aura
  ['腹部訓練機', 'Abdominal Crunch', '核心', 'ab_crunch', ['腹部訓練機']], // 12-12 照片上的機台
  ['腰部轉轉機', 'Rotary Torso', '核心', 'rotary_torso'],
];

// Hammer Strength 掛片式（Plate-Loaded）。英文名取自 Life Fitness 官方目錄（43 台，省略「Plate Loaded」字首和 ®）；
// 官方只有香港用語的中文名，這裡的中文是 Claude 參考它改成台灣常用說法。
const HAMMER = [
  ['臥推機', 'Iso-Lateral Bench Press', '胸', 'bench_press'],
  ['平推胸推', 'Iso-Lateral Horizontal Bench Press', '胸', 'chest_press'],
  ['上斜胸推', 'Iso-Lateral Incline Press', '胸', 'incline_press'],
  ['超級上斜胸推', 'Iso-Lateral Super Incline Press', '胸', 'incline_press'],
  ['下斜胸推', 'Iso-Lateral Decline Chest Press', '胸', 'decline_press'],
  ['寬胸推', 'Iso-Lateral Wide Chest', '胸', 'chest_press'],
  ['胸推／划船兩用', 'Iso-Lateral Chest / Back', '胸', ['chest_press', 'seated_row']],
  ['超級夾胸', 'Super Fly', '胸', 'pec_fly'],
  ['前下拉', 'Iso-Lateral Front Lat Pulldown', '背', 'lat_pulldown'],
  ['寬握下拉', 'Iso-Lateral Wide Pulldown', '背', 'lat_pulldown'],
  ['高位划船', 'Iso-Lateral High Row', '背', 'seated_row'],
  ['低位划船', 'Iso-Lateral Low Row', '背', 'seated_row'],
  ['划船機', 'Iso-Lateral Row', '背', 'seated_row'],
  ['D.Y. 划船', 'Iso-Lateral D.Y. Row', '背', 'seated_row'],
  ['T 槓划船', 'T-Bar Row', '背', 'tbar_row'],
  ['獨立式 T 槓划船', 'Iso-Lateral T-Bar Row', '背', 'tbar_row'],
  ['仰臥拉舉機', 'Pullover', '背', 'pullover'],
  ['肩推', 'Iso-Lateral Shoulder Press', '肩', 'shoulder_press'],
  ['側平舉', 'Lateral Raise', '肩', 'lateral_raise'],
  ['聳肩機', 'Seated / Standing Shrug', '肩', 'shrug'],
  ['坐姿二頭彎舉', 'Seated Biceps', '手臂', 'biceps_curl'],
  ['坐姿撐體', 'Seated Dip', '手臂', 'seated_dip'],
  ['握力訓練機', 'Gripper', '手臂', 'gripper'],
  ['腿推機', 'Linear Leg Press', '腿', 'leg_press'],
  ['哈克深蹲', 'Hack Squat', '腿', 'squat_machine'],
  ['反向 V 深蹲', 'Reverse V-Squat', '腿', 'squat_machine'],
  ['超級深蹲', 'Super Squat Press', '腿', 'squat_machine'],
  ['鐘擺深蹲', 'Pendulum-X Squat', '腿', 'squat_machine'],
  ['腰帶深蹲', 'Belt Squat', '腿', 'squat_machine'],
  ['站地式多功能深蹲', 'Ground Base Multi-Squat', '腿', 'squat_machine'],
  ['腿伸展', 'Iso-Lateral Leg Extension', '腿', 'leg_ext'],
  ['腿彎舉', 'Iso-Lateral Leg Curl', '腿', 'seated_leg_curl'],
  ['跪姿腿彎舉', 'Iso-Lateral Kneeling Leg Curl', '腿', 'prone_leg_curl'],
  ['輔助北歐腿彎舉', 'Assisted Nordic Ham', '腿', 'nordic_curl'],
  ['坐姿提踵', 'Seated Calf Raise', '腿', 'calf'],
  ['脛前肌訓練機', 'Tibia Dorsi-Flexion', '腿', 'tibia'],
  ['臀推機', 'Glute Drive', '臀', 'hip_thrust'],
  ['臀腿／反向挺髖', 'Glute Ham / Reverse Hyper', '臀', ['glute_ham', 'reverse_hyper']],
  ['腹斜肌訓練機', 'Abdominal / Oblique Crunch', '核心', ['ab_crunch', 'oblique_crunch']],
  ['站地式轉體', 'Ground Base Combo Twist', '核心', 'combo_twist'],
  ['站地式推舉', 'Ground Base Jammer', '其他', 'jammer'],
  ['站地式深蹲高拉', 'Ground Base Squat / High Pull', '其他', 'high_pull'],
  ['四向頸部訓練機', '4-Way Neck', '其他', 'neck4'],
];

// 通用名稱（沒有品牌：自由重量、看不出品牌的機台）。原本的「腿推機」「臀部訓練機（後踢臀）」「二頭彎舉訓練機」
// 「髖內收訓練機」「腹部訓練機」在 v1.2.0 改成上面有品牌的名稱（使用者 12-17 決定）。
const GENERIC = [
  { name: '胸推機', bodyPart: '胸', motion: 'chest_press' },
  { name: '上斜胸推機', bodyPart: '胸', motion: 'incline_press' },
  { name: '蝴蝶機（夾胸機）', bodyPart: '胸', motion: 'pec_fly' },
  { name: '槓鈴臥推', bodyPart: '胸', motion: 'barbell_bench' },
  { name: '啞鈴臥推', bodyPart: '胸', motion: 'dumbbell_bench' },

  { name: '滑輪下拉（高位下拉）', bodyPart: '背', motion: 'lat_pulldown' },
  { name: '坐姿划船機', bodyPart: '背', motion: 'seated_row' },
  { name: 'T 槓划船', bodyPart: '背', motion: 'tbar_row' },
  { name: '輔助引體向上機', bodyPart: '背', motion: 'assist_pullup' },
  { name: '背部伸展機', bodyPart: '背', motion: 'back_ext' },

  { name: '肩推機', bodyPart: '肩', motion: 'shoulder_press' },
  { name: '側平舉機', bodyPart: '肩', motion: 'lateral_raise' },
  { name: '反向飛鳥機', bodyPart: '肩', motion: 'rear_delt' },

  { name: '三頭伸展機', bodyPart: '手臂', motion: 'triceps_ext' },
  { name: '繩索三頭下壓', bodyPart: '手臂', motion: 'rope_pushdown' },
  { name: '啞鈴彎舉', bodyPart: '手臂', motion: 'dumbbell_curl' },

  { name: '腿伸展機', bodyPart: '腿', motion: 'leg_ext' },
  { name: '腿彎舉機', bodyPart: '腿', motion: 'seated_leg_curl' },
  { name: '髖外展訓練機', bodyPart: '腿', motion: 'abductor' },
  { name: '小腿提踵機', bodyPart: '腿', motion: 'calf' },
  { name: '深蹲（槓鈴）', bodyPart: '腿', motion: 'barbell_squat' },
  { name: '史密斯機', bodyPart: '腿', motion: 'smith_squat' },

  { name: '臀推機', bodyPart: '臀', motion: 'hip_thrust' },

  { name: '轉體機', bodyPart: '核心', motion: 'rotary_torso' },

  { name: '繩索滑輪機', bodyPart: '其他', motion: 'cable_fly' },
  { name: '壺鈴', bodyPart: '其他', motion: 'kettlebell_swing' },
];

export const PRESET_EQUIPMENT = [
  ...brandItems('HOIST', 'HOIST', HOIST),
  ...brandItems('Matrix', 'Matrix', MATRIX),
  ...brandItems('Hammer Strength', 'Hammer', HAMMER),
  ...GENERIC,
];

/** 內建＋自訂合併；自訂的名稱如果跟內建重複，以內建為準。自訂的標 custom: true（只在記憶體裡，不存檔）。 */
export function allEquipment(custom) {
  const seen = new Set(PRESET_EQUIPMENT.map((e) => e.name));
  const extra = (custom || [])
    .filter((e) => e && typeof e.name === 'string' && !seen.has(e.name))
    .map((e) => ({ ...e, custom: true }));
  return [...PRESET_EQUIPMENT, ...extra];
}

export function findEquipment(list, name) {
  return list.find((e) => e.name === name) || null;
}

/** 這個名稱如果是某台內建器材改名前的舊名稱，回傳那台器材。 */
export function findByOldName(name) {
  return PRESET_EQUIPMENT.find((e) => e.oldNames?.includes(name)) || null;
}

/** 同一台器材的所有名稱（現在的名稱＋改名前的舊名稱），用來找「上次同器材」的紀錄。 */
export function sameMachineNames(name) {
  const e = PRESET_EQUIPMENT.find((x) => x.name === name) || findByOldName(name);
  return e ? [e.name, ...(e.oldNames || [])] : [name];
}

/** YouTube 搜尋教學影片用的關鍵字：有品牌的用「品牌 英文名」，其他用中文名稱。 */
export function searchQuery(e, name) {
  if (e?.brand && e.en) return `${e.brand} ${e.en} how to use`;
  return `${e?.name || name} 器材 教學`;
}

export function normalizeBodyPart(part) {
  return BODY_PARTS.includes(part) ? part : '其他';
}
