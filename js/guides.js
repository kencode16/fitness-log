// 器材操作說明：示意圖（illus/<動作>.svg，Claude 畫的原創線條圖）、操作要點、教學影片。
// 動作類型由 js/equipment.js 每台器材的 motion 指定，同一種動作的器材共用一張圖和一組要點。
// 操作要點是一般動作要點（Claude 撰寫），不是廠商說明；畫面上會註明以機台貼紙為準。
// anim: true 的動作有動畫（illus/anim/<動作>.svg，tools/make_anim.py 產生）和「常見錯誤」：
//   mistakes[0]＝最容易受傷的、mistakes[1]＝新手常犯、做錯效果最差的（使用者 12-21 定的）。
//   basis：'source'＝ACE／NSCA／ACSM 有寫（src 是 SOURCES 的代號；同一格有出處也有 Claude 推論的，算有出處）；
//   'general'＝這台沒有專門寫，依通用原則推論（畫面標「一般原則」；rule 是 GENERAL_RULES 的哪一條，ref 是寫了正確做法、可以參考的出處）；
//   'none'＝找不到權威來源，不畫錯誤動畫、只放一般提醒。錯誤描述是 Claude 用中文改寫，查證紀錄在專案外的研究資料夾（見 設計說明.md）。
//   12-21 先做 3 種樣張（坐姿划船、腿推機、內收機）；12-22 使用者看過說「可以照做」，30 種都做；12-31 再補 14 台的 15 種（v1.7.0）。
// muscles＝練到哪裡（v1.5.0 器材清單用；12-24 先做 4 種腿部動作的樣張，12-30 使用者說要補，30 種都有）：names 每項是 [白話位置, 肌肉名稱]，
//   只寫主要練到的；髖外展、仰臥拉舉的來源說法不同，寫法是使用者 12-30 選的，note 有註明。
//   fig 是人體小圖 illus/body/<fig>.svg（tools/make_body.py 產生），src 是出處（SOURCES 的代號），
//   note 是出處寫的版本跟這台不一樣時的說明。來源只寫部位、沒寫肌肉名稱的，肌肉名稱留空字串（畫面只顯示白話位置）。

export const MOTIONS = {
  // ── 胸 ──
  chest_press: {
    title: '坐姿胸推',
    alt: '坐姿胸推示意圖：坐在椅上背貼靠墊，雙手握住胸前的握把往前推。',
    muscles: { names: [['胸部', '胸大肌']], fig: 'chest', src: ['ace-chest'] },
    tips: [
      '調整座椅高度：坐好握住把手時，握把約在胸口中段。',
      '背和肩胛貼緊椅背，用胸口出力把握把往前推。',
      '推到底手肘不要打直鎖死；不要聳肩或頭往前伸。',
      '慢慢收回到胸口有伸展感就好，配重片不要撞在一起。',
    ],
    anim: true,
    mistakes: [
      {
        what: '推到最後肩膀往前頂，肩胛離開椅背',
        why: 'ACE 指出這是很常見的錯誤，會讓固定肩胛的肌肉不穩。整組都讓肩胛貼住椅背，推到手肘快伸直就好。',
        basis: 'source',
        src: ['ace-188'],
        anim: true,
      },
      {
        what: '只推一半，手肘還彎著就收回',
        why: '推到手肘伸直但不鎖死，再慢慢收回，做完整的範圍。',
        basis: 'general',
        rule: 'rom',
        ref: ['ace-188'],
        anim: true,
      },
    ],
  },
  incline_press: {
    title: '上斜胸推',
    alt: '上斜胸推示意圖：背靠在往後仰的靠墊上，雙手把握把往斜上方推。',
    muscles: { names: [['胸部', '胸大肌'], ['肩膀前側', '三角肌前束、中束']], fig: 'chest_delts', src: ['ace-25', 'ace-cat-pecs', 'ace-cat-delts-2'], note: '啞鈴版' },
    tips: [
      '調整座椅高度：坐好握住把手時，握把約在上胸位置。',
      '背和肩胛貼緊靠墊，用上胸出力把握把往斜上方推。',
      '不要聳肩或讓下背拱離靠墊；手肘不要打直鎖死。',
      '慢慢收回到上胸前方，控制速度，配重片不要相撞。',
    ],
    anim: true,
    mistakes: [
      {
        what: '肩胛往前圓、上背離開靠墊',
        why: 'ACE 的上斜推胸寫明不要讓背彎、不要讓肩胛往前圓。上背和肩胛整組都貼住靠墊。',
        basis: 'source',
        src: ['ace-167'],
        anim: true,
      },
      {
        what: '下背拱起、屁股離開椅子',
        why: 'ACE 寫明推的時候要避免下背拱起，身體貼住椅子。屁股抬起來上身會變直，比較像在做平推（這點是 Claude 推論）。',
        basis: 'source',
        src: ['ace-25', 'ace-167'],
        anim: true,
      },
    ],
  },
  decline_press: {
    title: '下斜胸推',
    alt: '下斜胸推示意圖：坐在椅上背貼靠墊，雙手把握把往前下方推。',
    muscles: { names: [['胸部', '胸大肌']], fig: 'chest', src: ['ace-166', 'ace-cat-pecs-2'], note: '纜繩版' },
    tips: [
      '調整座椅高度：坐好握住把手時，握把約在下胸位置。',
      '背貼緊椅背、肩膀放鬆，用下胸出力把握把往前下方推。',
      '不要身體前傾或聳肩借力；推到底手肘不要打直鎖死。',
      '慢慢收回到下胸前方，控制速度，配重片不要相撞。',
    ],
    anim: true,
    mistakes: [
      {
        what: '肩胛往前圓、上背彎',
        why: 'ACE 的下斜推胸寫明不要讓背彎、不要讓肩胛往前圓。背貼椅背，肩膀不往前。',
        basis: 'source',
        src: ['ace-166'],
        anim: true,
      },
      {
        what: '用衝的推，速度沒控制',
        why: 'ACE 提醒要控制速度、範圍和方向；用衝的、借力推，效果較差。用 2 秒慢慢推、3 秒照原路收回。',
        basis: 'source',
        src: ['ace-166', 'ace-mistakes'],
        anim: true,
      },
    ],
  },
  bench_press: {
    title: '躺姿臥推',
    alt: '躺姿臥推示意圖：躺在椅墊上，雙腳踩地，雙手把握把往上推。',
    muscles: { names: [['胸部', '胸大肌'], ['肩膀前側', '三角肌前束'], ['上臂後側', '肱三頭肌']], fig: 'chest_delts_triceps', src: ['ace-chest', 'ace-upper', 'acsm-bench'], note: '槓鈴版' },
    tips: [
      '調整躺的位置：躺好後，握把約在胸口正上方。',
      '雙腳踩穩地面、肩胛往後收，用胸口出力往上推。',
      '頭和臀部不要離開椅墊；推到頂手肘不要打直鎖死。',
      '慢慢放回到胸口上方有伸展感，配重片不要相撞。',
    ],
    anim: true,
    mistakes: [
      {
        what: '握把握太寬',
        why: 'NSCA 的文章提到研究發現，臥推握太寬會增加肩關節的壓迫和剪力。握距不要太寬。',
        basis: 'source',
        src: ['nsca-shoulder'],
        anim: true,
      },
      {
        what: '在胸口用反彈的力量推上來',
        why: 'ACE 的臥推寫明放到胸口時不要反彈；用反彈、借力推，效果較差。慢慢放下，停住再推。',
        basis: 'source',
        src: ['ace-19', 'ace-mistakes'],
        anim: true,
      },
    ],
  },
  pec_fly: {
    title: '蝴蝶機夾胸',
    alt: '蝴蝶機夾胸示意圖（正面）：坐在椅上上臂平舉、手肘彎曲，用前臂把兩側擋墊往中間夾。',
    muscles: { names: [['胸部', '胸大肌']], fig: 'chest', src: ['ace-chest'] },
    tips: [
      '調整座椅高度：坐好後，上臂約與肩膀同高或略低。',
      '背貼緊椅背，用胸口出力把兩側往身體中間夾。',
      '不要聳肩或身體前傾借力；手肘角度全程保持固定。',
      '慢慢打開到胸口有伸展感，手臂不要往後超過身體。',
    ],
    anim: true,
    mistakes: [
      {
        what: '重量太重，背離開靠背、身體往前傾',
        why: 'ACE 指出往前傾會增加肩關節的壓力，常發生在重量太重的時候。推不動就減重，背貼住靠背。',
        basis: 'source',
        src: ['ace-161'],
        anim: true,
      },
      {
        what: '往外打開時，手臂往後超過身體',
        why: 'ACE 寫明往外打開時，手不要超過身體（大約腋下的位置）。打開到手臂跟身體齊平、胸口有伸展感就停。',
        basis: 'source',
        src: ['ace-161'],
        anim: true,
      },
    ],
  },
  // ── 背 ──
  lat_pulldown: {
    title: '滑輪下拉',
    alt: '滑輪下拉示意圖：坐著用壓墊固定大腿，把頭上方的橫桿往下拉',
    muscles: { names: [['背部兩側', '闊背肌']], fig: 'lats', src: ['ace-back'] },
    tips: [
      '調整大腿壓墊高度：坐下後壓墊剛好壓住大腿，身體不會被拉起。',
      '雙手比肩略寬握橫桿，挺胸，手肘往下往身體兩側拉到上胸前。',
      '不要把橫桿拉到脖子後面，也不要身體大幅後仰借力。',
      '手臂慢慢往上伸回去，背部保持出力，配重片不要互撞。',
    ],
    anim: true,
    mistakes: [
      {
        what: '把橫桿拉到脖子後面',
        why: 'NSCA 建議避免頸後下拉，一般保護肩膀都適用。把橫桿拉到上胸前面。',
        basis: 'source',
        src: ['nsca-modify'],
        anim: true,
      },
      {
        what: '身體大幅往後仰，用身體甩下來',
        why: 'ACE 寫明上身只微微後傾（不超過約 30 度），拉的時候不要再往後倒；用身體甩、借力，效果較差。',
        basis: 'source',
        src: ['ace-158', 'ace-mistakes'],
        anim: true,
      },
    ],
  },
  seated_row: {
    title: '坐姿划船',
    alt: '坐姿划船示意圖：坐著胸口靠在胸墊上，把前方握把往後拉',
    muscles: { names: [['背部兩側', '闊背肌'], ['上背中間', '菱形肌、斜方肌中段']], fig: 'lats_midback', src: ['ace-cat-lats-2', 'ace-cat-rhomboids', 'ace-back'] },
    tips: [
      '調整座椅高度和胸墊前後：握把約在胸口高度，手伸直剛好握到。',
      '胸口貼緊胸墊，先夾緊肩胛骨，再用手肘往後拉。',
      '不要聳肩，也不要讓胸口離開胸墊、用身體往後甩。',
      '手臂慢慢往前伸直回到起點，肩胛骨跟著放開。',
    ],
    anim: true,
    mistakes: [
      {
        what: '拉的時候身體往後仰、下背拱起',
        why: '會讓下背承受不必要的壓力。胸口貼住胸墊、上身不動，只用手臂和背出力。',
        basis: 'source',
        src: ['ace-168'],
        anim: true,
      },
      {
        what: '手肘往兩側張開',
        why: '一般坐姿划船要讓手肘貼近身體兩側往後拉；故意把手肘張開，是練上背的「高位划船」的做法。',
        basis: 'source',
        src: ['ace-168', 'ace-169'],
        anim: true,
      },
    ],
  },
  tbar_row: {
    title: 'T 槓划船',
    alt: 'T 槓划船示意圖：站著上身前傾，雙手握住槓端把手往上拉',
    muscles: { names: [['背部兩側', '闊背肌'], ['上背中間', '菱形肌、斜方肌中段']], fig: 'lats_midback', src: ['ace-cat-lats', 'ace-cat-rhomboids', 'ace-back'], note: '槓鈴俯身划船' },
    tips: [
      '雙腳踩穩、約與肩同寬；有胸墊的機型先調到胸口貼得到。',
      '臀部往後推、上身前傾，背打直，手肘往後上方拉向腹部。',
      '背部不要拱起，也不要用起身、甩腰的力量把槓拉上來。',
      '手臂慢慢放下伸直，上身角度保持不變再做下一下。',
    ],
    anim: true,
    mistakes: [
      {
        what: '彎腰駝背，背沒打直',
        why: 'ACE 的划船寫明整個動作不要改變脊椎姿勢；ACSM 提到槓鈴划船下背受力較大，有下背痛的人應該換動作。背打直、上身角度不變。',
        basis: 'source',
        src: ['ace-126', 'acsm-row'],
        anim: true,
      },
      {
        what: '身體扭轉、用甩的把重量拉起來',
        why: 'ACE 寫明拉的時候不要轉動身體；用甩的、借力，效果較差。上身固定，只用手臂和背拉。',
        basis: 'source',
        src: ['ace-126', 'ace-mistakes'],
        anim: true,
      },
    ],
  },
  back_ext: {
    title: '背部伸展',
    alt: '背部伸展機示意圖：坐著讓上背靠住後方靠墊，上身往後推',
    muscles: { names: [['下背', '豎脊肌']], fig: 'lower_back', src: ['ace-back', 'ace-core'] },
    tips: [
      '調整靠墊和座椅：靠墊靠在上背、肩胛骨附近，腳踩穩踏板。',
      '雙手抱胸或握把手，用下背和臀部出力把上身往後推。',
      '往後推到身體打直就好，不要用力過頭、過度後仰。',
      '慢慢讓上身往前回到起點，全程控制速度、不要彈回。',
    ],
    anim: true,
    mistakes: [
      {
        what: '往後仰過頭、腰拱太多',
        why: 'ACE 的地板背部伸展（超人式）寫明要避免背部拱起；這台器材沒找到專門的說明。推到身體打直就停。',
        basis: 'source',
        src: ['ace-9'],
        anim: true,
      },
      {
        what: '用甩的、彈起來',
        why: '用 2 秒慢慢往後推、3 秒慢慢回來，不要彈。',
        basis: 'general',
        rule: 'momentum',
        anim: true,
      },
    ],
  },
  assist_pullup: {
    title: '輔助引體向上',
    alt: '輔助引體向上機示意圖：膝蓋跪在輔助墊上，握住上方握把把身體往上拉',
    muscles: { names: [['背部兩側', '闊背肌'], ['上背中間', '菱形肌'], ['肩膀後側', '三角肌後束'], ['上臂前側', '肱二頭肌']], fig: 'pullup', src: ['ace-pullup'], note: '一般的引體向上' },
    tips: [
      '先選輔助重量（重量越重越輕鬆），膝蓋跪穩在輔助墊上。',
      '雙手握上方握把，挺胸，手肘往下往身體兩側拉，把身體拉上去。',
      '不要擺盪身體、踢腿借力，也不要聳肩縮脖子。',
      '慢慢把身體放下到手臂接近伸直，再做下一下。',
    ],
    anim: true,
    mistakes: [
      {
        what: '身體擺盪、用甩的往上',
        why: 'ACE 的引體向上寫明身體保持垂直、不要擺盪，並提醒做的時候不能犧牲肩膀。',
        basis: 'source',
        src: ['ace-191'],
        anim: true,
      },
      {
        what: '為了多做幾下，動作越做越小、越亂',
        why: 'ACSM 的文章提醒不要為了多做幾下犧牲技術和控制。每一下都放到手快伸直再拉上去，做不好就停。',
        basis: 'source',
        src: ['acsm-pullup'],
        anim: true,
      },
    ],
  },
  pullover: {
    title: '仰臥拉舉',
    alt: '仰臥拉舉機示意圖：坐著手肘靠在墊上，手臂從頭上往前下方壓',
    muscles: { names: [['胸部', '胸大肌'], ['背部兩側', '闊背肌']], fig: 'chest_lats', src: ['ace-cat-pecs', 'ace-backlist', 'ace-cat-lats-3'], note: 'ACE 說法不同：啞鈴版歸在胸，背部動作文章歸在背；闊背肌出自相近的直臂下壓' },
    tips: [
      '調整座椅高度：肩膀大約對齊機器轉軸，手肘靠在手肘墊上。',
      '用手肘和上臂壓墊子，帶動手臂從頭上往前下方畫弧壓下。',
      '雙手只是輕扶握桿，不要用手掌硬推；下背不要離開椅背。',
      '手臂慢慢沿原路回到頭上，伸展到舒服的範圍就好。',
    ],
    anim: true,
    mistakes: [
      {
        what: '找不到權威來源寫這台最容易受傷的姿勢',
        why: '一般提醒：用控制得住的重量，照節奏慢慢壓、慢慢回到頭上，只伸展到舒服的範圍；會痛就停下來。',
        basis: 'none',
        anim: false,
      },
      {
        what: '只壓一小段，範圍太短',
        why: '從頭上壓到底、再慢慢回到頭上，在舒服的範圍內做完整。',
        basis: 'general',
        rule: 'rom',
        anim: true,
      },
    ],
  },
  // ── 肩 ──
  shoulder_press: {
    title: '坐姿肩推',
    alt: '坐姿肩推示意圖：坐在椅上背貼靠墊，雙手把握把從肩膀高度往上推。',
    muscles: { names: [['肩膀', '三角肌'], ['上臂後側', '肱三頭肌']], fig: 'delts_triceps', src: ['ace-cat-delts-3', 'ace-cat-rdelts-3', 'ace-shoulder'], note: '肱三頭肌出自啞鈴版' },
    tips: [
      '調整座椅高度：坐好握住把手時，握把約與肩同高。',
      '背貼緊椅背、核心收緊，用肩膀出力把握把往上推。',
      '不要拱腰或聳肩；推到頂手肘不要打直鎖死。',
      '慢慢放回到約肩膀高度，配重片不要撞在一起。',
    ],
    anim: true,
    mistakes: [
      {
        what: '放下時讓重量自己掉下來',
        why: 'ACE 指出手在頭上時肩膀比較不穩，放下要用背肌控制，不要順著重量掉下來。用 3 秒慢慢放下。',
        basis: 'source',
        src: ['ace-186'],
        anim: true,
      },
      {
        what: '只推一半，手肘還彎著',
        why: '推到手肘伸直但不鎖死，再慢慢放下，做完整的範圍。',
        basis: 'general',
        rule: 'rom',
        ref: ['ace-186'],
        anim: true,
      },
    ],
  },
  lateral_raise: {
    title: '側平舉機',
    alt: '側平舉機示意圖（正面）：坐在椅上，上臂外側頂著擋墊，雙臂往兩側抬起。',
    muscles: { names: [['肩膀外側', '三角肌中束']], fig: 'side_delts', src: ['ace-cat-delts-2', 'ace-upper'], note: '中束出自啞鈴版' },
    tips: [
      '調整座椅高度：讓肩膀和機器的轉軸對齊。',
      '上臂外側貼住擋墊，用肩膀出力把手臂往兩側抬起。',
      '抬到約與肩同高就好；不要聳肩或晃身體借力。',
      '慢慢放下，全程保持控制，配重片不要撞在一起。',
    ],
    anim: true,
    mistakes: [
      {
        what: '舉過肩膀高度、手臂往內轉（像倒水）',
        why: 'NSCA 和 ACE 都提到手臂抬起時往內轉，容易夾擠肩膀。抬到約與肩同高就好，手不要往下倒。',
        basis: 'source',
        src: ['nsca-shoulder', 'ace-26'],
        anim: true,
      },
      {
        what: '身體往後仰、用甩的舉起來',
        why: 'ACE 寫明上身保持直立、不要拱腰；用甩的、借力，效果較差。',
        basis: 'source',
        src: ['ace-26', 'ace-mistakes'],
        anim: true,
      },
    ],
  },
  rear_delt: {
    title: '反向飛鳥（後三角）',
    alt: '反向飛鳥（後三角）示意圖：面向機器坐著，胸口貼靠墊，雙臂伸直往後打開。',
    muscles: { names: [['肩膀後側', '三角肌後束']], fig: 'rear_delts', src: ['ace-cat-rdelts', 'ace-shoulder'], note: '啞鈴版' },
    tips: [
      '調整座椅高度：胸口貼墊時，握把約與肩同高。',
      '胸口貼緊靠墊，用肩膀後側出力把手臂往後打開。',
      '不要聳肩或身體後仰借力；手肘保持微彎固定。',
      '慢慢收回到身體前方，配重片不要撞在一起。',
    ],
    anim: true,
    mistakes: [
      {
        what: '背離開靠墊、下背拱起',
        why: 'ACE 寫明要把上身壓在靠墊上，避免拱背。胸口整組都貼住靠墊。',
        basis: 'source',
        src: ['ace-34'],
        anim: true,
      },
      {
        what: '手臂往頭的方向拉，不是往兩側打開',
        why: 'ACE 指出手拉到頭的方向，重點會從肩膀後側跑到背闊肌。手臂往兩側打開。',
        basis: 'source',
        src: ['ace-34'],
        anim: true,
      },
    ],
  },
  shrug: {
    title: '聳肩',
    alt: '聳肩機示意圖：站著雙手垂直握住兩側握把，肩膀往上聳（正面圖）',
    muscles: { names: [['肩頸到上背', '斜方肌']], fig: 'traps', src: ['ace-picks', 'ace-cat-traps-2'], note: '槓鈴、啞鈴版' },
    tips: [
      '調整握把或肩墊高度：站直、手臂伸直時剛好握到握把。',
      '手臂保持伸直，只用肩膀往上、往耳朵方向聳起。',
      '不要轉肩繞圈，也不要彎手肘用手臂拉。',
      '在最高點停一下，再慢慢把肩膀放下。',
    ],
    anim: true,
    mistakes: [
      {
        what: '肩膀前後繞圈',
        why: 'ACE 寫明聳肩不要繞肩，只把肩膀直直往上、往下。',
        basis: 'source',
        src: ['ace-72', 'ace-75'],
        anim: true,
      },
      {
        what: '手肘彎曲、用手臂拉',
        why: 'ACE 寫明聳肩時避免彎手肘。手臂伸直，只動肩膀。',
        basis: 'source',
        src: ['ace-75'],
        anim: true,
      },
    ],
  },
  // ── 手臂 ──
  biceps_curl: {
    title: '二頭彎舉',
    alt: '二頭彎舉示意圖：手臂靠在斜墊上，把握把往上彎',
    muscles: { names: [['上臂前側', '肱二頭肌']], fig: 'biceps', src: ['ace-184'] },
    tips: [
      '調整座椅高度：手臂平放在斜墊上時，腋下貼住墊子上緣。',
      '手肘對準機器的轉軸（通常有標示）。',
      '把握把往上彎，手肘不離開墊子，身體不後仰借力。',
      '慢慢放下到手臂接近伸直，不要甩。',
    ],
    anim: true,
    mistakes: [
      {
        what: '身體往後甩',
        why: 'ACE 指出往後甩上身會讓下背承受不必要的壓力。上身不動，只彎手肘。',
        basis: 'source',
        src: ['ace-184'],
        anim: true,
      },
      {
        what: '放下太快、沒放到底',
        why: '慢慢放下到手臂伸直但不鎖死，再彎上來，做完整的範圍。',
        basis: 'general',
        rule: 'both',
        ref: ['ace-184'],
        anim: true,
      },
    ],
  },
  triceps_ext: {
    title: '三頭伸展',
    alt: '三頭伸展機示意圖：上臂靠在斜墊上，前臂往前下方伸直',
    muscles: { names: [['上臂後側', '肱三頭肌']], fig: 'triceps', src: ['ace-185', 'ace-cat-triceps-3'] },
    tips: [
      '調整座椅高度：上臂平貼在手臂墊上，手肘對齊機器轉軸。',
      '上臂固定不動，只用前臂把握把往前下方推到手臂伸直。',
      '手肘不要離開墊子，伸直時不要用力鎖死手肘。',
      '前臂慢慢彎回起點，配重片不要互撞。',
    ],
    anim: true,
    mistakes: [
      {
        what: '手肘猛力打直鎖死',
        why: 'ACE 的三頭下壓寫明伸直時不要讓手肘鎖死。慢慢伸到快打直就好。',
        basis: 'source',
        src: ['ace-185'],
        anim: true,
      },
      {
        what: '手肘往前移、離開靠墊',
        why: 'ACE 指出手肘往前跑會用到背闊肌、三頭練得比較少。上臂固定貼住靠墊。',
        basis: 'source',
        src: ['ace-185'],
        anim: true,
      },
    ],
  },
  seated_dip: {
    title: '坐姿撐體（三頭下壓）',
    alt: '坐姿撐體（三頭下壓）示意圖：坐在椅上背貼靠墊，雙手握住身體兩側的握把往下推。',
    muscles: { names: [['上臂後側', '肱三頭肌']], fig: 'triceps', src: ['ace-dips'], note: '板凳徒手版' },
    tips: [
      '調整座椅高度：坐好握住把手時，握把約在胸口下緣。',
      '手肘往後夾近身體，用上臂後側出力把握把往下推。',
      '不要聳肩或身體前傾借力；手肘不要往外打開。',
      '慢慢回到手肘約 90 度，配重片不要撞在一起。',
    ],
    anim: true,
    mistakes: [
      {
        what: '下得太深、肩膀往前掉',
        why: 'ACE 的研究提到板凳撐體可能對肩關節施力過大；回到手肘約 90 度就好，肩膀不要往前掉（「不要下太深」是 Claude 依此推論）。',
        basis: 'source',
        src: ['ace-triceps'],
        anim: true,
      },
      {
        what: '只推一半，手肘還彎著',
        why: '推到手臂伸直但不鎖死，再慢慢回來，做完整的範圍。',
        basis: 'general',
        rule: 'rom',
        anim: true,
      },
    ],
  },
  // ── 腿 ──
  leg_press: {
    title: '腿推',
    alt: '腿推機示意圖：坐著把踏板往前推',
    muscles: { names: [['臀部', '臀肌'], ['大腿前側', '股四頭肌'], ['大腿後側', '腿後肌']], fig: 'quads_glutes_hams', src: ['ace-154'] },
    tips: [
      '調整座椅前後：腳踩上踏板時，膝蓋大約彎 90 度。',
      '腳約與肩同寬，整個腳掌踩穩，用腳跟出力往前推。',
      '推到底膝蓋不要完全打直鎖死；下背和臀部貼緊椅背。',
      '慢慢收回，不要讓配重片撞在一起。',
    ],
    anim: true,
    mistakes: [
      {
        what: '推到最後膝蓋打直鎖死',
        why: '推到快伸直就停，膝蓋保留一點彎曲。ACE 提醒腿推技術不對容易受傷。',
        basis: 'source',
        src: ['ace-154'],
        anim: true,
      },
      {
        what: '只推一小段，範圍太短',
        why: '收回到膝蓋約 90 度、推到快伸直，做完整的範圍；力量主要在有練到的角度增加。',
        basis: 'general',
        rule: 'rom',
        anim: true,
      },
    ],
  },
  squat_machine: {
    title: '機械式深蹲',
    alt: '機械式深蹲示意圖：背靠斜板、肩膀頂住肩墊，雙腳踩踏板往上站起',
    muscles: { names: [['臀部', '臀大肌'], ['大腿前側', '股四頭肌'], ['大腿後側', '腿後肌']], fig: 'quads_glutes_hams', src: ['ace-legs', 'ace-cat-hams'], note: '徒手、槓鈴深蹲' },
    tips: [
      '調整肩墊（或腰帶）高度，站上去時背部貼穩靠墊。',
      '腳約與肩同寬踩穩踏板，膝蓋對準腳尖，用整個腳掌出力站起。',
      '站起時膝蓋不要往內夾，站到頂也不要把膝蓋打直鎖死。',
      '控制速度慢慢蹲回；有安全卡榫的機台，做完先鎖回再離開。',
    ],
    anim: true,
    mistakes: [
      {
        what: '膝蓋往內夾，沒對準腳尖',
        why: 'ACE 的深蹲寫明膝蓋要對準第二根腳趾。站起來和蹲下時，膝蓋都朝腳尖方向。',
        basis: 'source',
        src: ['ace-135'],
        anim: true,
      },
      {
        what: '蹲太淺',
        why: '蹲到大腿約與地面平行（或接近）再站起來；腳跟離開踏板或背開始彎，就不要再往下。',
        basis: 'general',
        rule: 'rom',
        ref: ['ace-135'],
        anim: true,
      },
    ],
  },
  leg_ext: {
    title: '腿伸展',
    alt: '腿伸展機示意圖：坐著，小腿頂住滾筒墊往前踢直',
    muscles: { names: [['大腿前側', '股四頭肌']], fig: 'quads', src: ['ace-legs'] },
    tips: [
      '調整椅背讓膝蓋對齊機器轉軸，滾筒墊放在腳踝上方。',
      '手握兩側握把、臀部坐穩，用大腿前側把小腿往前踢直。',
      '不要甩腿借力，臀部也不要離開座墊。',
      '慢慢放回到膝蓋約 90 度，不要讓配重片撞在一起。',
    ],
    anim: true,
    mistakes: [
      {
        what: '用甩的踢上去、最高點猛力鎖死',
        why: 'ACE 提到這台的重量在腳踝那端，對膝蓋的扭力很大；用甩的、猛力鎖死會更大（這點是 Claude 推論）。用 2 秒慢慢伸直。',
        basis: 'source',
        src: ['ace-legs', 'ace-mistakes'],
        anim: true,
      },
      {
        what: '只做一半',
        why: '放回到膝蓋約 90 度、伸到快打直，做完整的範圍。',
        basis: 'general',
        rule: 'rom',
        anim: true,
      },
    ],
  },
  seated_leg_curl: {
    title: '坐姿腿彎舉',
    alt: '坐姿腿彎舉示意圖：坐著，大腿被墊壓住，小腿往下往後勾',
    // 坐姿腿彎舉沒有找到直接寫肌肉的權威來源，沿用 ACE 俯臥腿彎舉頁（同一個動作：彎膝蓋把墊子往下勾）
    muscles: { names: [['大腿後側', '腿後肌']], fig: 'hamstrings', src: ['ace-153'], note: '俯臥版，同一個動作' },
    tips: [
      '調整椅背讓膝蓋對齊轉軸；腿墊在小腿下段（避開腳跟），大腿壓墊壓穩大腿。',
      '用大腿後側出力，把小腿往下往後勾，勾到底停一下。',
      '臀部不要離開座墊，也不要用甩的借力。',
      '慢慢把腿放回伸直，膝蓋不要猛然打直鎖死。',
    ],
    anim: true,
    mistakes: [
      {
        what: '屁股離開椅子、用下背代償',
        why: 'ACE 的腿彎舉寫明技術不對會過度用到下背，控制不住下背就減重。屁股坐穩。',
        basis: 'source',
        src: ['ace-153'],
        anim: true,
      },
      {
        what: '腿墊壓在腳跟上',
        why: 'ACE 寫明腿墊要放在小腿下 1/3，避開腳跟和腳跟正上方。',
        basis: 'source',
        src: ['ace-153'],
        anim: true,
      },
    ],
  },
  prone_leg_curl: {
    title: '俯臥腿彎舉',
    alt: '俯臥腿彎舉示意圖：趴在墊上，用腳踝後側把滾筒墊往臀部勾',
    muscles: { names: [['大腿後側', '腿後肌']], fig: 'hamstrings', src: ['ace-153'] },
    tips: [
      '趴好後膝蓋稍微超出墊子邊緣、對齊轉軸，滾筒墊靠在小腿下段（避開腳跟）。',
      '手握前方握把，用大腿後側把小腿往臀部方向勾。',
      '髖部貼緊墊子，不要抬臀或拱腰借力。',
      '慢慢放回到腿接近伸直，不要讓配重片撞在一起。',
    ],
    anim: true,
    mistakes: [
      {
        what: '腰拱起、屁股翹起來代償',
        why: 'ACE 寫明技術不對會過度用到下背，要避免拱背；控制不住就減重。髖部貼住墊子。',
        basis: 'source',
        src: ['ace-153'],
        anim: true,
      },
      {
        what: '腿墊壓在腳跟上',
        why: 'ACE 寫明腿墊要放在小腿下 1/3，避開腳跟和腳跟正上方。',
        basis: 'source',
        src: ['ace-153'],
        anim: true,
      },
    ],
  },
  adductor: {
    title: '髖內收',
    alt: '髖內收機示意圖（正面）：坐著，膝蓋內側頂住墊子，雙腿往內夾',
    muscles: { names: [['大腿內側', '內收肌']], fig: 'adductors', src: ['nsca-machines'] },
    tips: [
      '墊子靠在膝蓋內側；起始開腿角度選舒服的範圍，不要開太大。',
      '背貼椅背、手握握把，用大腿內側出力把雙腿往內夾。',
      '不要用甩的或上身前傾借力，夾合時速度放慢。',
      '慢慢把腿打開回到起始位置，不要讓配重片撞在一起。',
    ],
    anim: true,
    mistakes: [
      {
        what: '找不到權威來源寫這台最容易受傷的姿勢',
        why: '一般提醒：用控制得住的重量，照節奏慢慢夾、慢慢打開；會痛就停下來。',
        basis: 'none',
        anim: false,
      },
      {
        what: '只夾一半，範圍太小',
        why: '夾到兩邊墊子快碰在一起，再慢慢打開，做完整的範圍；力量主要在有練到的角度增加。',
        basis: 'general',
        rule: 'rom',
        anim: true,
      },
    ],
  },
  abductor: {
    title: '髖外展',
    alt: '髖外展機示意圖（正面）：坐著，膝蓋外側頂住墊子，雙腿往外推開',
    muscles: { names: [['臀部外側', '臀中肌、臀小肌']], fig: 'glute_med', src: ['ace-cat-glutemed-3', 'ace-picks'], note: 'ACE 說法不同：站姿版歸在這裡，動作選擇文章說坐著做時這裡不好出力' },
    tips: [
      '調整起始角度讓雙腿併攏，墊子靠在膝蓋外側。',
      '背貼椅背、手握握把，用臀部外側出力把雙腿往外推開。',
      '不要用甩的借力，上身也不要前後晃動。',
      '慢慢把雙腿收回併攏，不要讓配重片撞在一起。',
    ],
    anim: true,
    mistakes: [
      {
        what: '找不到權威來源寫這台最容易受傷的姿勢',
        why: '一般提醒：用控制得住的重量，照節奏慢慢推開、慢慢收回；會痛就停下來。',
        basis: 'none',
        anim: false,
      },
      {
        what: '只開一半，範圍太小',
        why: '推到最開、再慢慢收回到雙腿併攏，做完整的範圍。',
        basis: 'general',
        rule: 'rom',
        anim: true,
      },
    ],
  },
  calf: {
    title: '小腿提踵',
    alt: '小腿提踵機示意圖（坐姿）：膝蓋頂住壓墊，腳尖踩在踏板邊緣，腳跟往上抬',
    muscles: { names: [['小腿後側', '腓腸肌、比目魚肌']], fig: 'calves', src: ['ace-legs-knees'] },
    tips: [
      '調整肩墊（站姿）或膝上壓墊（坐姿），腳尖踩上踏板時剛好頂住。',
      '前腳掌踩在踏板邊緣、腳跟懸空，用小腿出力把腳跟抬到最高。',
      '不要用彈的借力，也不要只做一小段幅度。',
      '慢慢放下，讓腳跟低於踏板、小腿有伸展感，再做下一下。',
    ],
    anim: true,
    mistakes: [
      {
        what: '找不到權威來源寫這台最容易受傷的姿勢',
        why: '一般提醒：用控制得住的重量，照節奏慢慢踮、慢慢放；會痛就停下來。',
        basis: 'none',
        anim: false,
      },
      {
        what: '只踮一半、腳掌轉動',
        why: 'ACE 寫明提踵時腳不要轉動；只踮一半、用彈的，效果較差。腳跟放到最低再踮到最高。',
        basis: 'source',
        src: ['ace-73', 'ace-mistakes'],
        anim: true,
      },
    ],
  },
  // ── 臀 ──
  glute_kickback: {
    title: '臀部後推',
    alt: '臀部訓練機示意圖：上身靠在靠墊，一腳往後上方推',
    muscles: { names: [['臀部', '臀大肌']], fig: 'glutes', src: ['ace-cat-glutes-3'] },
    tips: [
      '前臂靠在前方靠墊上、握住把手，支撐腳站穩。',
      '工作腿的膝蓋靠上膝墊，起始時大腿在身體下方。',
      '用臀部的力量把腿往後上方推，腰不要過度往下凹。',
      '推到頂停 1 秒感覺臀部收緊，再慢慢放回；做完換腳。',
    ],
    anim: true,
    mistakes: [
      {
        what: '腿踢太高、下背往下凹',
        why: 'ACE 的跪姿後抬腿寫明，腿只抬到下背還維持得住的高度。',
        basis: 'source',
        src: ['ace-270'],
        anim: true,
      },
      {
        what: '用甩的把腿踢上去',
        why: '用 2 秒慢慢推、3 秒慢慢放回，讓臀部出力。',
        basis: 'general',
        rule: 'momentum',
        anim: true,
      },
    ],
  },
  hip_thrust: {
    title: '臀推',
    alt: '臀推機示意圖：上背靠在墊上，臀部頂住壓墊往上推',
    muscles: { names: [['臀部', '臀大肌、臀中肌、臀小肌']], fig: 'glutes', src: ['ace-hipthrust'], note: '槓鈴版' },
    tips: [
      '調整靠墊和壓墊：上背靠在墊子邊緣，壓墊放在骨盆位置。',
      '雙腳踩穩約與肩同寬，用臀部出力把髖部往上推到身體成一直線。',
      '推到頂時不要拱腰，要用臀部夾緊，不是用下背出力。',
      '慢慢把臀部放回，不要直接掉下去撞到底。',
    ],
    anim: true,
    mistakes: [
      {
        what: '找不到權威來源寫這台最容易受傷的姿勢',
        why: '一般提醒：用控制得住的重量，推到身體成一直線就好、不要拱腰；會痛就停下來。',
        basis: 'none',
        anim: false,
      },
      {
        what: '沒推到頂，髖沒伸直',
        why: 'ACSM 的文章提到臀推的肌肉張力在髖伸直的頂點最大。推到肩、髖、膝成一直線，停一下再放。',
        basis: 'source',
        src: ['acsm-hipthrust'],
        anim: true,
      },
    ],
  },
  // ── 核心 ──
  ab_crunch: {
    title: '捲腹',
    alt: '腹部訓練機示意圖：坐著握住把手、手肘靠墊，上身往前捲',
    muscles: { names: [['腹部', '腹直肌']], fig: 'abs', src: ['ace-cat-abs-2'] },
    tips: [
      '調整座椅高度：握把或肩墊約在肩膀高度，腳勾好或踩穩。',
      '用腹部出力把上身往前往下捲，想像肋骨靠向骨盆。',
      '不要用手臂拉，也不要只是彎髖、整個人往前倒。',
      '慢慢回到起點，腹部保持出力，配重片不要撞在一起。',
    ],
    anim: true,
    mistakes: [
      {
        what: '用脖子帶動、手拉頭',
        why: 'ACE 提醒捲腹要從腹肌開始出力，不是脖子。脖子放鬆，用腹部把上身捲起來。',
        basis: 'source',
        src: ['ace-crunch'],
        anim: true,
      },
      {
        what: '用手臂拉、用甩的',
        why: '手只扶著握把，用 2 秒慢慢捲、3 秒慢慢回來。',
        basis: 'general',
        rule: 'momentum',
        anim: true,
      },
    ],
  },
  rotary_torso: {
    title: '轉體',
    alt: '轉體機示意圖（正面）：坐著抱住胸前握把，上身左右轉',
    muscles: { names: [['腰側', '腹內斜肌、腹外斜肌']], fig: 'obliques', src: ['ace-core', 'ace-cat-obliques-4'], note: '軀幹轉動的動作、藥球版' },
    tips: [
      '調整座椅高度和起始角度，坐穩後用墊子把腿或胸口固定好。',
      '用腹部兩側出力慢慢轉動，左右兩邊都要做。',
      '不要用甩的或猛力轉，轉動範圍不要超過自己舒服的角度。',
      '慢慢轉回中間，不要讓配重片撞在一起。',
    ],
    anim: true,
    mistakes: [
      {
        what: '轉太快、用甩的',
        why: '用 2 秒慢慢轉、3 秒慢慢轉回，只轉到自己舒服的角度。',
        basis: 'general',
        rule: 'momentum',
        anim: true,
      },
      {
        what: '身體往轉的方向傾斜，頭和胸沒一起轉',
        why: 'ACE 的轉體寫明頭、胸、上身要一起轉，上身不要往轉的方向倒。',
        basis: 'source',
        src: ['ace-106'],
        anim: true,
      },
    ],
  },
  // ── v1.7.0 補的 15 種（14 台；使用者 12-31 審核過草稿表，臀腿／反向挺髖兩種都畫）──
  barbell_bench: {
    title: '槓鈴臥推',
    alt: '槓鈴臥推示意圖：躺在長椅上，雙腳踩地，雙手握槓從胸口往上推。',
    muscles: { names: [['胸部', '胸大肌'], ['肩膀前側', '三角肌前束'], ['上臂後側', '肱三頭肌']], fig: 'chest_delts_triceps', src: ['ace-chest', 'ace-upper', 'acsm-bench'] },
    tips: [
      '躺平，雙腳踩穩、屁股貼住椅面，雙手握槓比肩膀略寬。',
      '肩胛夾緊，把槓拿離架子，停在胸口上方。',
      '慢慢放到胸口中段。',
      '腳踩地，把槓直直推回胸口上方。',
    ],
    anim: true,
    mistakes: [
      {
        what: '兩手握得太寬',
        why: 'ACE 引用的研究回顧說，握太寬時肩膀承受的力矩約是窄握的 1.5 倍，可能傷到旋轉肌袖、胸大肌；NSCA 也提到寬握會增加肩關節的壓力。握比肩膀略寬就好。',
        basis: 'source',
        src: ['ace-upper', 'nsca-shoulder'],
        anim: true,
      },
      {
        what: '聳肩，肩膀往上縮',
        why: 'ACE 的專家說這是臥推常見的錯誤，可能造成肩夾擠。整組都把肩胛夾緊、肩膀往下。',
        basis: 'source',
        src: ['ace-nyt'],
        anim: true,
      },
    ],
  },
  dumbbell_bench: {
    title: '啞鈴臥推',
    alt: '啞鈴臥推示意圖：躺在長椅上，雙腳踩地，雙手各拿一個啞鈴從胸口兩側往上推。',
    muscles: { names: [['胸部', '胸大肌'], ['肩膀前側', '三角肌前束、中束'], ['上臂後側', '肱三頭肌']], fig: 'chest_delts_triceps', src: ['ace-19', 'ace-cat-pecs', 'ace-cat-delts', 'ace-cat-triceps'] },
    tips: [
      '躺平，肩胛往下往後收，頭、肩、屁股、雙腳全程貼穩。',
      '手臂伸直把啞鈴舉在上方，手腕打直。',
      '慢慢放到胸口中段的兩側、靠近腋下。',
      '往上推到手肘伸直。',
    ],
    anim: true,
    mistakes: [
      {
        what: '放下時下背拱起、身體離開椅面',
        why: 'ACE 的啞鈴臥推寫明放下時不要拱背、身體不要離開椅面。頭、肩、屁股、雙腳全程貼穩。',
        basis: 'source',
        src: ['ace-19'],
        anim: true,
      },
      {
        what: '在胸口用反彈的力量推上來',
        why: 'ACE 寫明放到底輕輕碰胸、不要反彈；用反彈、借力推，效果較差。慢慢放下，停住再推。',
        basis: 'source',
        src: ['ace-19', 'ace-mistakes'],
        anim: true,
      },
    ],
  },
  barbell_squat: {
    title: '槓鈴深蹲',
    alt: '槓鈴深蹲示意圖：槓放在上背，雙腳踩穩，屁股往後坐蹲下再站起來。',
    muscles: { names: [['臀部', '臀大肌'], ['大腿前側', '股四頭肌'], ['大腿後側', '腿後肌']], fig: 'quads_glutes_hams', src: ['ace-hipthrust', 'ace-cat-glutes', 'ace-cat-quads', 'ace-cat-hams'] },
    tips: [
      '槓放在上背頂端，挺胸、肩胛夾緊。',
      '站起來把槓抬離架子，往後退一步，雙腳比肩膀略寬。',
      '屁股往後坐，慢慢蹲下，骨盆快要往下捲之前就停。',
      '整個腳掌踩地站起來，膝蓋對準腳尖。',
    ],
    anim: true,
    mistakes: [
      {
        what: '蹲太深，骨盆往下捲、腰跟著彎',
        why: 'ACE 指出骨盆往下捲時下背會跟著彎，可能讓下背嚴重受傷，特別是椎間盤突出。每個人能蹲的深度不同，骨盆快要捲之前就停。',
        basis: 'source',
        src: ['ace-squatdepth'],
        anim: true,
      },
      {
        what: '膝蓋往內夾，沒對準腳尖',
        why: 'ACE 的徒手深蹲寫膝蓋要對準第二根腳趾；NSCA 的 Zercher 深蹲（槓抱在手肘彎）也把膝蓋內夾列為常見錯誤。',
        basis: 'source',
        src: ['ace-135', 'nsca-zercher'],
        anim: true,
      },
    ],
  },
  dumbbell_curl: {
    title: '啞鈴彎舉',
    alt: '啞鈴彎舉示意圖：站直，上臂貼住身側，把啞鈴往上彎到肩膀前。',
    muscles: { names: [['上臂前側', '肱二頭肌']], fig: 'biceps', src: ['ace-biceps10', 'ace-cat-biceps-2'] },
    tips: [
      '站直、膝蓋微彎，啞鈴垂在身體兩側。',
      '手肘貼近身側，慢慢往上彎到肩膀前。',
      '手腕打直，上身不晃。',
      '慢慢放到手肘伸直。',
    ],
    anim: true,
    mistakes: [
      {
        what: '身體往後甩，把啞鈴帶上來',
        why: 'ACE 的坐姿二頭彎舉（器材）寫往後甩會讓下背承受不必要的壓力。甩了才舉得起來，就是太重了。',
        basis: 'source',
        src: ['ace-184'],
        anim: true,
      },
      {
        what: '往上彎時手肘往前移',
        why: 'ACE 的標準做法寫往上彎時手肘不要往前移；研究也說手臂往前擺會多用到肩膀前側（ACE 同一頁另外列了手肘往前的變化版）。上臂固定貼住身側。',
        basis: 'source',
        src: ['ace-44', 'ace-biceps'],
        anim: true,
      },
    ],
  },
  rope_pushdown: {
    title: '繩索三頭下壓',
    alt: '繩索三頭下壓示意圖：站在高處滑輪前，上臂貼住身側，雙手把繩索往下壓到手臂伸直。',
    muscles: { names: [['上臂後側', '肱三頭肌']], fig: 'triceps', src: ['ace-185', 'ace-dips'] },
    tips: [
      '滑輪調到最高、裝上繩索，雙腳與髖同寬、膝蓋微彎。',
      '手肘貼在身側，手腕打直。',
      '慢慢往下壓到手臂伸直，不鎖死。',
      '慢慢放回，手肘快要往前跑就停。',
    ],
    anim: true,
    mistakes: [
      {
        what: '手肘猛力打直鎖死',
        why: 'ACE 的三頭下壓寫明伸直時不要讓手肘鎖死。慢慢壓到快打直就好。',
        basis: 'source',
        src: ['ace-185'],
        anim: true,
      },
      {
        what: '手肘往前跑，離開身側',
        why: 'ACE 指出手肘往前跑會用到背闊肌、三頭練得比較少。上臂固定貼住身側。',
        basis: 'source',
        src: ['ace-185'],
        anim: true,
      },
    ],
  },
  gripper: {
    title: '握力訓練',
    alt: '握力訓練機示意圖：前臂固定，手掌把兩支握把慢慢握緊。',
    muscles: { names: [['前臂', '前臂屈肌']], fig: 'forearms', src: ['ace-grip'], note: '講握力的文章，沒有點名這台' },
    tips: [
      '坐穩或站穩，手掌握好握把。',
      '慢慢握緊到底。',
      '停一下。',
      '慢慢放開，不要突然鬆手。',
    ],
    anim: true,
    mistakes: [
      {
        what: '找不到權威來源寫這台最容易受傷的姿勢',
        why: '一般提醒：用控制得住的重量，照節奏慢慢握、慢慢放；手腕或手指會痛就停下來。',
        basis: 'none',
        anim: false,
      },
      {
        what: '只捏一半，放開時放太快',
        why: '握到底、停一下，再慢慢放開，做完整的範圍。',
        basis: 'general',
        rule: 'both',
        anim: true,
      },
    ],
  },
  nordic_curl: {
    title: '輔助北歐腿彎舉',
    alt: '輔助北歐腿彎舉示意圖：跪著、腳踝固定住，身體打直慢慢往前放低，再拉回來。',
    muscles: { names: [['大腿後側', '腿後肌']], fig: 'hamstrings', src: ['ace-functional6', 'ace-hamstrings'], note: '徒手版' },
    tips: [
      '跪穩、腳踝固定好，先把輔助調到撐得住。',
      '核心繃緊，身體打直。',
      '盡量慢慢往前放低。',
      '到底後靠輔助或用手推回起點。',
    ],
    anim: true,
    mistakes: [
      {
        what: '放低時彎腰，身體沒打直',
        why: 'ACE 寫明往下放的時候不要彎曲脊椎。從膝蓋到頭保持一直線。',
        basis: 'source',
        src: ['ace-functional6'],
        anim: true,
      },
      {
        what: '撐不住就直接掉下去，沒有慢慢放',
        why: 'ACE 寫要盡量慢慢放，這個動作主要就是練慢慢放下的力量。撐不住就把輔助調多一點（這點是 Claude 推論）。',
        basis: 'source',
        src: ['ace-functional6'],
        anim: true,
      },
    ],
  },
  tibia: {
    title: '脛前肌訓練（勾腳尖）',
    alt: '脛前肌訓練機示意圖：坐著，腳背前段頂住阻力墊，只動腳踝把腳尖往小腿方向勾。',
    muscles: { names: [['小腿前側', '脛前肌']], fig: 'tibialis', src: ['ace-legmuscles', 'ace-cat-tibialis'], note: '彈力帶、纜繩版' },
    tips: [
      '坐直，腳背前段頂住阻力墊。',
      '從腳尖往前壓的位置開始，慢慢往小腿方向勾。',
      '只動腳踝，膝蓋不動。',
      '慢慢放回。',
    ],
    anim: true,
    mistakes: [
      {
        what: '下背拱起或駝背',
        why: 'ACE 的彈力帶勾腳尖寫要坐直，下背不要過度拱起、也不要駝背。',
        basis: 'source',
        src: ['ace-23'],
        anim: true,
      },
      {
        what: '膝蓋跟著動，不是只動腳踝',
        why: 'ACE 寫動作只從腳踝來，膝蓋不要彎、也不要完全打直。',
        basis: 'source',
        src: ['ace-23'],
        anim: true,
      },
    ],
  },
  rotary_hip: {
    title: '站姿髖部訓練（往後推）',
    alt: '髖部旋轉訓練機示意圖：站直扶住把手，墊子放在膝蓋後側，單腳往後推。',
    muscles: { names: [['臀部', '臀大肌'], ['大腿後側', '腿後肌']], fig: 'glutes_hams', src: ['ace-legmuscles', 'ace-glutes'], note: '往後推時；往外推是臀部外側，往內是大腿內側，往前是髖部和大腿前側' },
    tips: [
      '以往後推為例：站直握住把手，墊子放在練的那條腿膝蓋後側。',
      '上身挺直，慢慢往後推到髖部伸直。',
      '停一下。',
      '慢慢放回，做完換腳。',
    ],
    anim: true,
    mistakes: [
      {
        what: '腿抬太高，下背跟著凹',
        why: 'ACE 的跪姿後抬腿寫，腿只抬到下背姿勢還守得住的高度，抬太高下背會跟著塌。推到髖部伸直就好。',
        basis: 'source',
        src: ['ace-270'],
        anim: true,
      },
      {
        what: '上身跟著晃，用甩的',
        why: 'ACE 的纜繩後抬腿寫上身全程挺直；用甩的、借力做，效果較差。',
        basis: 'source',
        src: ['ace-buttmoves', 'ace-mistakes'],
        anim: true,
      },
    ],
  },
  glute_ham: {
    title: '臀腿挺身',
    alt: '臀腿挺身示意圖：腳踝夾在滾輪中間、大腿靠墊子，上身從直立慢慢放到跟地面平行，再拉回來。',
    muscles: { names: [['大腿後側', '腿後肌']], fig: 'hamstrings', src: ['ace-hamstrings'] },
    tips: [
      '腳踩踏板、腳踝夾在滾輪中間，上身直立，雙手抱胸。',
      '肩、髖、膝保持一直線，慢慢放到跟地面平行。',
      '用大腿後側和核心把身體拉回直立。',
      '身體打直就停，不要往後仰。',
    ],
    anim: true,
    mistakes: [
      {
        what: '往上抬過頭，下背往後仰',
        why: 'ACE 寫往上抬到伸直就好，不要讓下背過度後仰（原文講的是同一台機器上的背部伸展）。',
        basis: 'source',
        src: ['ace-glutedrills'],
        anim: true,
      },
      {
        what: '還沒放到平行就先彎腰',
        why: 'NSCA 寫往下放時肩、髖、膝保持一直線，快到平行才彎髖。先彎腰就練不到大腿後側（後面這句是 Claude 推論）。',
        basis: 'source',
        src: ['nsca-ghr'],
        anim: true,
      },
    ],
  },
  reverse_hyper: {
    title: '反向挺髖',
    alt: '反向挺髖示意圖：上身趴在墊子上、手握把手，雙腿從下面往後抬到跟上身成一直線。',
    muscles: { names: [['下背', '豎脊肌'], ['臀部', '臀肌']], fig: 'lower_back_glutes', src: ['nsca-chains'] },
    tips: [
      '上身趴在墊子上、雙手握好把手，髖部在墊子邊緣，雙腿懸空。',
      '上身固定不動，雙腿併攏往後抬。',
      '抬到跟上身成一直線就停，不要再往上。',
      '慢慢放下，不要用甩的。',
    ],
    anim: true,
    mistakes: [
      {
        what: '腿抬得比上身還高，下背往後仰',
        why: 'ACE 的抗力球反向抬腿寫，腿抬過頭會讓下背過度後仰，要避免。抬到跟上身成一直線就停。',
        basis: 'source',
        src: ['ace-64'],
        anim: true,
      },
      {
        what: '用甩的，放下時直接掉下去',
        why: 'ACE 的長椅反向抬腿寫要慢慢放下；用甩的、借力做，效果較差。',
        basis: 'source',
        src: ['ace-hamstrings', 'ace-mistakes'],
        anim: true,
      },
    ],
  },
  combo_twist: {
    title: '站姿轉體',
    alt: '站地式轉體示意圖（從上面看）：雙腳站穩握住把手，腳、髖、胸口一起轉到另一側。',
    muscles: { names: [['腰側', '腹內斜肌、腹外斜肌']], fig: 'obliques', src: ['ace-core', 'ace-cat-obliques-4'], note: '軀幹轉動的動作、纜繩版' },
    tips: [
      '雙腳比肩膀寬，站穩握好把手。',
      '蹬地把重心移過去，髖、肚子、胸口一起轉。',
      '背打直，核心繃緊。',
      '慢慢轉回，兩邊都要做。',
    ],
    anim: true,
    mistakes: [
      {
        what: '只用手臂甩，腳和髖沒一起轉',
        why: 'ACE 說坐著轉時髖部幫不上忙，手臂甩動會讓腰椎負擔過大，建議改成站著做。站著但腳和髖沒跟著轉也一樣（這點是 Claude 推論）。',
        basis: 'source',
        src: ['ace-avoid3'],
        anim: true,
      },
      {
        what: '身體往轉的方向歪',
        why: 'ACE 的藥球轉體寫頭、胸、上身要一起轉，上身不要往轉的方向倒。',
        basis: 'source',
        src: ['ace-106'],
        anim: true,
      },
    ],
  },
  jammer: {
    title: '站姿推舉',
    alt: '站地式推舉示意圖：微蹲、握把在胸前，站起來的同時把手往前上方推直。',
    muscles: { names: [['肩膀', ''], ['臀部', ''], ['大腿', '']], fig: 'delts_glutes_quads', src: ['ace-236'], note: '槓鈴版；原文只寫部位，沒寫肌肉名稱' },
    tips: [
      '雙腳比肩膀略寬，握把在胸前、下巴下方。',
      '屁股往後坐、微蹲，背打直。',
      '腳踩地站起來，力量從髖部傳到肩膀，順勢把手推直。',
      '慢慢放回胸前。',
    ],
    anim: true,
    mistakes: [
      {
        what: '往上推時拱背',
        why: 'ACE 的槓鈴版寫明往上推時不要拱背。核心繃緊、背打直。',
        basis: 'source',
        src: ['ace-236'],
        anim: true,
      },
      {
        what: '只用手推，沒用腿和髖帶動',
        why: 'ACE 寫力量從髖部開始，經過軀幹再到肩膀和手臂。腿沒出力就變成單純的手推（這點是 Claude 推論）。',
        basis: 'source',
        src: ['ace-236'],
        anim: true,
      },
    ],
  },
  high_pull: {
    title: '深蹲高拉',
    alt: '站地式深蹲高拉示意圖：微蹲握住把手，蹬地站起來，順勢把握把拉到胸口高度。',
    muscles: { names: [['肩頸到上背', '斜方肌'], ['臀部', '臀大肌'], ['大腿前側', '股四頭肌']], fig: 'traps_glutes_quads', src: ['ace-barbell9', 'ace-hipthrust'], note: '上半身出自槓鈴高拉，臀部、大腿出自槓鈴深蹲' },
    tips: [
      '雙腳與髖同寬，屁股往後坐、背打直，握好把手。',
      '用力蹬地站起來，髖部往前頂。',
      '順勢把握把貼著身體往上拉到胸口高度，手肘往兩側打開。',
      '慢慢放回。',
    ],
    anim: true,
    mistakes: [
      {
        what: '手肘抬太高，夾到肩膀',
        why: 'ACE 說直立划船（跟這個動作的上半段很像）手肘往上抬時，肩膀會內旋、夾到肌腱。握把拉到胸口高度就好。',
        basis: 'source',
        src: ['ace-upper', 'ace-picks'],
        anim: true,
      },
      {
        what: '只用手臂拉，沒用腿出力',
        why: 'ACE 的槓鈴高拉寫力量來自下半身，手臂和肩膀只是控制路線。',
        basis: 'source',
        src: ['ace-explosive'],
        anim: true,
      },
    ],
  },
  neck4: {
    title: '頸部訓練',
    alt: '四向頸部訓練機示意圖：坐直、肩膀放鬆，頭靠著墊子慢慢往一個方向推。',
    muscles: { names: [['頸部', '']], fig: 'neck', src: ['ace-204'], note: '徒手伸展版；原文只寫部位，沒寫肌肉名稱' },
    tips: [
      '沒有人教過就先不要做。調整座椅，讓墊子貼住頭部。',
      '肩膀放鬆不動，慢慢往一個方向推。',
      '停一下。',
      '慢慢放回，四個方向輪流做。',
    ],
    anim: true,
    mistakes: [
      {
        what: '找不到權威來源寫這台最容易受傷的姿勢',
        why: '一般提醒：從最輕的重量開始，慢慢推、慢慢放；頸部會痛、手會麻就停下來。',
        basis: 'none',
        anim: false,
      },
      {
        what: '動太快、用甩的',
        why: 'ACE 的頸部伸展寫每個方向都要慢慢、有控制地移動，肩膀不動（講的是伸展，不是練力量）；用甩的、借力做，效果較差。',
        basis: 'source',
        src: ['ace-204', 'ace-mistakes'],
        anim: true,
      },
    ],
  },
};

/**
 * 常用器材挑好的教學影片（使用者 12-17 指定：照片裡那 5 台）。key 是器材名稱（js/equipment.js 的 name）。
 * 影片放在 YouTube，點了才載入（用 youtube-nocookie.com），沒點就不會連到 Google。
 */
// 12-17 用 YouTube oEmbed 確認過存在、允許嵌入（標題、頻道照 oEmbed 原文）。影片內容 Claude 沒有看過。
// HOIST 兩台：使用者選用個人教練 Darryl Mayo 的「How To Use It」教學影片（非官方；官方的是產品影片 Utd1AwuAT8s、0qEfszqNjCI）。
// Matrix 三台：廠商官方「Setup & Movements」；健身房是哪個系列不確定（二頭、腹部用 Ultra，髖內收官方英文只有 Aura）。
export const VIDEOS = {
  '腿推機（HOIST Leg Press）': { id: '7IdK1aTEHLA', title: 'Hoist Roc It Leg Press (How To Use It)', channel: 'Darryl Mayo，非官方' },
  '臀部訓練機（HOIST Glute Master）': { id: '4nLXDogESf0', title: 'Hoist Roc It Glute Master (How To Use It)', channel: 'Darryl Mayo，非官方' },
  '二頭彎舉訓練機（Matrix Biceps Curl）': { id: 'h4I1-rrnBDs', title: 'Ultra Series | Biceps Curl | Setup & Movements', channel: 'Matrix Fitness 官方' },
  '髖內收訓練機（Matrix Hip Adductor）': { id: 'xUA4tNze-B0', title: 'Aura Series | Hip Adductor | Setup & Movements', channel: 'Matrix Fitness 官方' },
  '腹部訓練機（Matrix Abdominal Crunch）': { id: 'zhi_dzfDLl4', title: 'Ultra Series | Abdominal Crunch | Setup & Movements', channel: 'Matrix Fitness 官方' },
};

/** 常見錯誤的出處（12-21 用瀏覽器讀原文、逐字核對過；這裡只放標題和網址）。 */
export const ORGS = {
  ACE: '美國運動委員會',
  NSCA: '美國肌力與體能協會',
  ACSM: '美國運動醫學會',
};
export const SOURCES = {
  'ace-168': { org: 'ACE', title: '坐姿划船（器材）', url: 'https://www.acefitness.org/resources/everyone/exercise-library/168/seated-row/' },
  'ace-169': { org: 'ACE', title: '高位划船（器材）', url: 'https://www.acefitness.org/resources/everyone/exercise-library/169/seated-high-back-rows/' },
  'ace-154': { org: 'ACE', title: '坐姿腿推（器材）', url: 'https://www.acefitness.org/resources/everyone/exercise-library/154/seated-leg-press/' },
  'ace-mistakes': { org: 'ACE', title: '健身房常見錯誤', url: 'https://www.acefitness.org/about-ace/press-room/press-releases/347/ace-lists-top-mistakes-people-make-in-the-gym/' },
  'nsca-machines': { org: 'NSCA', title: '伸膝、腿彎舉、內收機的文章', url: 'https://www.nsca.com/education/articles/ptq/are-the-seated-leg-extension-leg-curl-and-adduction-machine-exercises-non-functional-or-risky/' },
  'acsm-2026': { org: 'ACSM', title: '2026 阻力訓練立場聲明', url: 'https://doi.org/10.1249/MSS.0000000000003897' },
  // 12-22 其餘 27 種用到的（器材版沒寫的，用同一動作的自由重量、纜繩、徒手版；使用者 12-21 同意）
  'ace-188': { org: 'ACE', title: '坐姿胸推（器材）', url: 'https://www.acefitness.org/resources/everyone/exercise-library/188/seated-chest-press/' },
  'ace-167': { org: 'ACE', title: '坐姿上斜纜繩推胸', url: 'https://www.acefitness.org/resources/everyone/exercise-library/167/seated-incline-cable-press/' },
  'ace-25': { org: 'ACE', title: '上斜啞鈴推胸', url: 'https://www.acefitness.org/resources/everyone/exercise-library/25/incline-chest-press/' },
  'ace-166': { org: 'ACE', title: '坐姿下斜纜繩推胸', url: 'https://www.acefitness.org/resources/everyone/exercise-library/166/seated-decline-cable-press/' },
  'ace-19': { org: 'ACE', title: '啞鈴臥推', url: 'https://www.acefitness.org/resources/everyone/exercise-library/19/chest-press/' },
  'ace-161': { org: 'ACE', title: '站姿纜繩飛鳥', url: 'https://www.acefitness.org/resources/everyone/exercise-library/161/standing-decline-cable-flyes/' },
  'ace-158': { org: 'ACE', title: '坐姿滑輪下拉（器材）', url: 'https://www.acefitness.org/resources/everyone/exercise-library/158/seated-lat-pulldown/' },
  'ace-126': { org: 'ACE', title: '啞鈴單臂划船', url: 'https://www.acefitness.org/resources/everyone/exercise-library/126/single-arm-row/' },
  'ace-9': { org: 'ACE', title: '超人式（地板背部伸展）', url: 'https://www.acefitness.org/resources/everyone/exercise-library/9/supermans/' },
  'ace-191': { org: 'ACE', title: '引體向上', url: 'https://www.acefitness.org/resources/everyone/exercise-library/191/pull-ups/' },
  'ace-186': { org: 'ACE', title: '坐姿肩推（器材）', url: 'https://www.acefitness.org/resources/everyone/exercise-library/186/seated-shoulder-press/' },
  'ace-26': { org: 'ACE', title: '啞鈴側平舉', url: 'https://www.acefitness.org/resources/everyone/exercise-library/26/lateral-raise/' },
  'ace-34': { org: 'ACE', title: '上斜啞鈴反向飛鳥', url: 'https://www.acefitness.org/resources/everyone/exercise-library/34/incline-reverse-fly/' },
  'ace-72': { org: 'ACE', title: '槓鈴聳肩', url: 'https://www.acefitness.org/resources/everyone/exercise-library/72/shrug/' },
  'ace-75': { org: 'ACE', title: '啞鈴聳肩', url: 'https://www.acefitness.org/resources/everyone/exercise-library/75/standing-shrug/' },
  'ace-184': { org: 'ACE', title: '坐姿二頭彎舉（器材）', url: 'https://www.acefitness.org/resources/everyone/exercise-library/184/seated-biceps-curl/' },
  'ace-185': { org: 'ACE', title: '纜繩三頭下壓', url: 'https://www.acefitness.org/resources/everyone/exercise-library/185/triceps-pushdowns/' },
  'ace-triceps': { org: 'ACE', title: '三頭肌動作研究（新聞稿）', url: 'https://www.acefitness.org/about-ace/press-room/press-releases/2718/american-council-on-exercise-study-highlights-most-effective-triceps-exercises/' },
  'ace-135': { org: 'ACE', title: '徒手深蹲', url: 'https://www.acefitness.org/resources/everyone/exercise-library/135/bodyweight-squat/' },
  'ace-legs': { org: 'ACE', title: '腿部訓練專家文章', url: 'https://www.acefitness.org/resources/pros/expert-articles/5351/train-this-not-that-the-leg-edition/' },
  'ace-153': { org: 'ACE', title: '俯臥腿彎舉（器材）', url: 'https://www.acefitness.org/resources/everyone/exercise-library/153/lying-hamstrings-curl/' },
  'ace-73': { org: 'ACE', title: '扶牆提踵', url: 'https://www.acefitness.org/resources/everyone/exercise-library/73/standing-calf-raises-wall/' },
  'ace-270': { org: 'ACE', title: '跪姿後抬腿', url: 'https://www.acefitness.org/resources/everyone/exercise-library/270/quadruped-bent-knee-hip-extensions/' },
  'ace-crunch': { org: 'ACE', title: '捲腹文章', url: 'https://www.acefitness.org/resources/everyone/blog/3675/supercharge-the-ab-crunch/' },
  'ace-106': { org: 'ACE', title: '站姿藥球轉體', url: 'https://www.acefitness.org/resources/everyone/exercise-library/106/standing-trunk-rotation/' },
  'nsca-shoulder': { org: 'NSCA', title: '肩膀復健到訓練的文章', url: 'https://www.nsca.com/education/articles/tsac-report/rehabilitation-to-performance-of-the-shoulder-for-the-tactical-athlete/' },
  'nsca-modify': { org: 'NSCA', title: '受傷者調整動作的教科書節錄', url: 'https://www.nsca.com/certification/tsac-f/essentials-of-tactical-strength-training-and-conditioning-2nd-edition/excerpts/modification-of-exercises-to-allow-injured-individuals-to-continue-training/' },
  'acsm-pullup': { org: 'ACSM', title: '期刊專欄：引體向上（摘要）', url: 'https://digitalcommons.sacredheart.edu/pthms_fac/230' },
  'acsm-row': { org: 'ACSM', title: '期刊專欄：槓鈴划船（摘要）', url: 'https://digitalcommons.sacredheart.edu/pthms_fac/261' },
  'acsm-hipthrust': { org: 'ACSM', title: '期刊專欄：槓鈴臀推（摘要）', url: 'https://digitalcommons.sacredheart.edu/pthms_exscifac/57' },
  // 12-30 「練哪裡」用到的：文章和 ACE 動作庫「依肌肉瀏覽」的清單（動作單頁只寫胸、背這種部位，肌肉名稱要看清單）
  'ace-chest': { org: 'ACE', title: '胸部動作研究', url: 'https://www.acefitness.org/certifiednewsarticle/2884/ace-sponsored-research-top-3-most-effective-chest-exercises/' },
  'ace-back': { org: 'ACE', title: '背部訓練文章', url: 'https://www.acefitness.org/resources/pros/expert-articles/8944/a-back-to-school-program-an-evidence-based-approach-to-training-the-back/' },
  'ace-shoulder': { org: 'ACE', title: '肩部訓練文章', url: 'https://www.acefitness.org/resources/pros/expert-articles/9074/smart-shoulder-solutions-an-evidence-based-approach-to-training-the-deltoids/' },
  'ace-upper': { org: 'ACE', title: '上半身訓練專家文章', url: 'https://www.acefitness.org/resources/pros/expert-articles/5277/train-this-not-that-the-upper-body-edition/' },
  'ace-pullup': { org: 'ACE', title: '引體向上練習文章', url: 'https://www.acefitness.org/resources/pros/expert-articles/5565/4-moves-to-help-you-master-the-pull-up/' },
  'ace-core': { org: 'ACE', title: '核心肌群功能表', url: 'https://www.acefitness.org/fitness-certifications/ace-answers/exam-preparation-blog/3562/core-anatomy-muscles-of-the-core/' },
  'ace-picks': { org: 'ACE', title: '動作選擇文章', url: 'https://www.acefitness.org/continuing-education/prosource/september-2013/3459/is-your-exercise-selection-helping-or-hurting-your-clients/' },
  'ace-dips': { org: 'ACE', title: '三頭肌動作研究', url: 'https://www.acefitness.org/certifiednewsarticle/3008/ace-study-identifies-best-triceps-exercises/' },
  'ace-legs-knees': { org: 'ACE', title: '腿部與膝蓋訓練文章', url: 'https://www.acefitness.org/continuing-education/prosource/september-2014/4975/best-exercises-for-great-legs-and-pain-free-knees/' },
  'ace-hipthrust': { org: 'ACE', title: '槓鈴臀推文章', url: 'https://www.acefitness.org/continuing-education/certified/november-2019/7403/understanding-the-barbell-hip-thrust/' },
  'ace-backlist': { org: 'ACE', title: '背部動作文章', url: 'https://www.acefitness.org/resources/everyone/blog/8080/back-exercises-that-build-muscle/' },
  'ace-cat-lats-3': { org: 'ACE', title: '動作庫「闊背肌」清單第 3 頁', url: 'https://www.acefitness.org/resources/everyone/exercise-library/body-part/back/latissimus-dorsi(lats)/?page=3' },
  'ace-cat-glutemed-3': { org: 'ACE', title: '動作庫「臀中肌、臀小肌」清單第 3 頁', url: 'https://www.acefitness.org/resources/everyone/exercise-library/body-part/butt-hips/gluteus-medius-minimus(abductors)/?page=3' },
  'acsm-bench': { org: 'ACSM', title: '期刊專欄：槓鈴臥推（摘要）', url: 'https://digitalcommons.sacredheart.edu/pthms_exscifac/25' },
  'ace-cat-pecs': { org: 'ACE', title: '動作庫「胸大肌」清單', url: 'https://www.acefitness.org/resources/everyone/exercise-library/body-part/chest/pectorals(pecs)/' },
  'ace-cat-pecs-2': { org: 'ACE', title: '動作庫「胸大肌」清單第 2 頁', url: 'https://www.acefitness.org/resources/everyone/exercise-library/body-part/chest/pectorals(pecs)/?page=2' },
  'ace-cat-delts-2': { org: 'ACE', title: '動作庫「三角肌前束、中束」清單第 2 頁', url: 'https://www.acefitness.org/resources/everyone/exercise-library/body-part/shoulders/anterior-and-medial-deltoids(delts)/?page=2' },
  'ace-cat-delts-3': { org: 'ACE', title: '動作庫「三角肌前束、中束」清單第 3 頁', url: 'https://www.acefitness.org/resources/everyone/exercise-library/body-part/shoulders/anterior-and-medial-deltoids(delts)/?page=3' },
  'ace-cat-rdelts': { org: 'ACE', title: '動作庫「三角肌後束」清單', url: 'https://www.acefitness.org/resources/everyone/exercise-library/body-part/shoulders/posterior-deltoids(delts)/' },
  'ace-cat-rdelts-3': { org: 'ACE', title: '動作庫「三角肌後束」清單第 3 頁', url: 'https://www.acefitness.org/resources/everyone/exercise-library/body-part/shoulders/posterior-deltoids(delts)/?page=3' },
  'ace-cat-triceps-3': { org: 'ACE', title: '動作庫「肱三頭肌」清單第 3 頁', url: 'https://www.acefitness.org/resources/everyone/exercise-library/body-part/arms/triceps/?page=3' },
  'ace-cat-lats': { org: 'ACE', title: '動作庫「闊背肌」清單', url: 'https://www.acefitness.org/resources/everyone/exercise-library/body-part/back/latissimus-dorsi(lats)/' },
  'ace-cat-lats-2': { org: 'ACE', title: '動作庫「闊背肌」清單第 2 頁', url: 'https://www.acefitness.org/resources/everyone/exercise-library/body-part/back/latissimus-dorsi(lats)/?page=2' },
  'ace-cat-rhomboids': { org: 'ACE', title: '動作庫「菱形肌」清單', url: 'https://www.acefitness.org/resources/everyone/exercise-library/body-part/back/rhomboids/' },
  'ace-cat-traps-2': { org: 'ACE', title: '動作庫「斜方肌」清單第 2 頁', url: 'https://www.acefitness.org/resources/everyone/exercise-library/body-part/back/trapezius(traps)/?page=2' },
  'ace-cat-hams': { org: 'ACE', title: '動作庫「腿後肌」清單', url: 'https://www.acefitness.org/resources/everyone/exercise-library/body-part/legs-thighs/hamstrings/' },
  'ace-cat-glutes-3': { org: 'ACE', title: '動作庫「臀大肌」清單第 3 頁', url: 'https://www.acefitness.org/resources/everyone/exercise-library/body-part/butt-hips/gluteus-maximus(glutes)/?page=3' },
  'ace-cat-abs-2': { org: 'ACE', title: '動作庫「腹直肌」清單第 2 頁', url: 'https://www.acefitness.org/resources/everyone/exercise-library/body-part/abs/rectus-abdominus(abs)/?page=2' },
  'ace-cat-obliques-4': { org: 'ACE', title: '動作庫「腹斜肌」清單第 4 頁', url: 'https://www.acefitness.org/resources/everyone/exercise-library/body-part/abs/obliques/?page=4' },
  // 12-31 補 14 台用到的（v1.7.0）
  'ace-nyt': { org: 'ACE', title: '避免在健身房受傷（紐約時報報導）', url: 'https://www.acefitness.org/about-ace/press-room/in-the-news/8155/how-to-avoid-hurting-yourself-at-the-gym-the-new-york-times/' },
  'ace-cat-delts': { org: 'ACE', title: '動作庫「三角肌前束、中束」清單', url: 'https://www.acefitness.org/resources/everyone/exercise-library/body-part/shoulders/anterior-and-medial-deltoids(delts)/' },
  'ace-cat-triceps': { org: 'ACE', title: '動作庫「肱三頭肌」清單', url: 'https://www.acefitness.org/resources/everyone/exercise-library/body-part/arms/triceps/' },
  'ace-cat-glutes': { org: 'ACE', title: '動作庫「臀大肌」清單', url: 'https://www.acefitness.org/resources/everyone/exercise-library/body-part/butt-hips/gluteus-maximus(glutes)/' },
  'ace-cat-quads': { org: 'ACE', title: '動作庫「股四頭肌」清單', url: 'https://www.acefitness.org/resources/everyone/exercise-library/body-part/legs-thighs/quadriceps(quads)/' },
  'ace-squatdepth': { org: 'ACE', title: '深蹲該蹲多深的文章', url: 'https://www.acefitness.org/resources/pros/expert-articles/7406/how-low-to-go-examining-squat-depth-from-a-safety-and-biomechanical-perspective/' },
  'nsca-zercher': { org: 'NSCA', title: 'Zercher 深蹲的教科書節錄', url: 'https://www.nsca.com/education/articles/kinetic-select/zercher-squat-field-alternative-for-front-squat/' },
  'ace-biceps10': { org: 'ACE', title: '二頭肌訓練文章', url: 'https://www.acefitness.org/resources/everyone/blog/5605/10-minute-biceps-workout/' },
  'ace-cat-biceps-2': { org: 'ACE', title: '動作庫「肱二頭肌」清單第 2 頁', url: 'https://www.acefitness.org/resources/everyone/exercise-library/body-part/arms/biceps/?page=2' },
  'ace-44': { org: 'ACE', title: '坐姿啞鈴彎舉', url: 'https://www.acefitness.org/resources/everyone/exercise-library/44/seated-biceps-curl/' },
  'ace-biceps': { org: 'ACE', title: '二頭肌動作研究', url: 'https://www.acefitness.org/continuing-education/prosource/august-2014/4933/ace-study-reveals-best-biceps-exercises/' },
  'ace-grip': { org: 'ACE', title: '增加握力的文章', url: 'https://www.acefitness.org/resources/pros/expert-articles/5765/how-to-improve-grip-strength/' },
  'ace-functional6': { org: 'ACE', title: '6 種功能性訓練動作（含北歐腿彎舉）', url: 'https://www.acefitness.org/resources/pros/expert-articles/5616/6-functional-strength-and-conditioning-exercises-you-re-not-using-with-your-clients/' },
  'ace-hamstrings': { org: 'ACE', title: '腿後肌動作研究', url: 'https://www.acefitness.org/continuing-education/certified/special-research-issue/7228/what-is-the-best-exercise-for-the-hamstrings/' },
  'ace-23': { org: 'ACE', title: '勾腳尖（彈力帶）', url: 'https://www.acefitness.org/resources/everyone/exercise-library/23/ankle-flexion/' },
  'ace-legmuscles': { org: 'ACE', title: '腿部肌肉功能表', url: 'https://www.acefitness.org/fitness-certifications/ace-answers/exam-preparation-blog/3594/muscles-that-move-the-leg/' },
  'ace-cat-tibialis': { org: 'ACE', title: '動作庫「脛前肌」清單', url: 'https://www.acefitness.org/resources/everyone/exercise-library/body-part/legs-calves-and-shins/tibialis-anterior/' },
  'ace-glutes': { org: 'ACE', title: '臀部訓練文章', url: 'https://www.acefitness.org/resources/pros/expert-articles/8807/strength-training-the-glutes-an-evidence-based-approach/' },
  'ace-buttmoves': { org: 'ACE', title: '8 個臀部動作的文章', url: 'https://www.acefitness.org/resources/pros/expert-articles/6355/8-butt-toning-moves/' },
  'ace-glutedrills': { org: 'ACE', title: '6 個臀部訓練的文章', url: 'https://www.acefitness.org/resources/pros/expert-articles/5419/6-creative-drills-for-building-strong-glutes/' },
  'nsca-ghr': { org: 'NSCA', title: '臀腿挺身的教科書節錄', url: 'https://www.nsca.com/education/articles/kinetic-select/glute-ham-raise/' },
  'nsca-chains': { org: 'NSCA', title: '核心訓練的教科書節錄', url: 'https://www.nsca.com/education/articles/kinetic-select/closed-chain-open-chained-core-exercises/' },
  'ace-64': { org: 'ACE', title: '抗力球反向抬腿', url: 'https://www.acefitness.org/resources/everyone/exercise-library/64/stability-ball-reverse-extensions/' },
  'ace-avoid3': { org: 'ACE', title: '3 個教練會避開的動作', url: 'https://www.acefitness.org/resources/pros/expert-articles/6488/3-exercises-good-trainers-always-avoid/' },
  'ace-236': { org: 'ACE', title: '槓鈴推舉（槓的一端頂在地上）', url: 'https://www.acefitness.org/resources/everyone/exercise-library/236/barbell-jammers/' },
  'ace-barbell9': { org: 'ACE', title: '9 種槓鈴動作的文章', url: 'https://www.acefitness.org/resources/everyone/blog/5366/9-exercises-you-didn-t-know-you-could-do-with-a-barbell/' },
  'ace-explosive': { org: 'ACE', title: '上半身爆發力訓練文章', url: 'https://www.acefitness.org/resources/pros/expert-articles/5610/explosive-upper-body-exercises/' },
  'ace-204': { org: 'ACE', title: '頸部前後伸展', url: 'https://www.acefitness.org/resources/everyone/exercise-library/204/neck-flexion-and-extension/' },
};
/** 「一般原則」的依據：ACE 說借力、沒做完整範圍效果較差；NSCA 說力量只在有練到的範圍增加；ACSM 說完整範圍力量增加較多。 */
export const GENERAL_SOURCES = ['ace-mistakes', 'nsca-machines', 'acsm-2026'];
/** 「一般原則」是依哪一條推論的（mistakes 的 rule）：rom＝範圍不完整、momentum＝用甩的借力、both＝兩個都有。 */
export const GENERAL_RULES = {
  rom: { text: 'ACE、NSCA、ACSM 都提到動作做完整範圍效果較好', src: GENERAL_SOURCES },
  momentum: { text: 'ACE 提到用甩的、借力把重量舉起來，效果較差', src: ['ace-mistakes'] },
  both: { text: 'ACE 提到借力、沒做完整範圍效果較差，NSCA、ACSM 也提到完整範圍效果較好', src: GENERAL_SOURCES },
};

/** 這台器材的操作說明（沒有示意圖的器材回傳 null）。 */
export function motionGuide(motion) {
  return motion && MOTIONS[motion] ? { id: motion, ...MOTIONS[motion] } : null;
}

/** YouTube 影片 ID 只能是 11 個英數字、底線或減號。 */
export function isVideoId(id) {
  return typeof id === 'string' && /^[\w-]{11}$/.test(id);
}
