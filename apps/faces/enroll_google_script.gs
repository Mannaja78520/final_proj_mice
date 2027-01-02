/**
 * Anonymous FaceReg signup and private delivery queue. Deploy separately
 * from enroll_backup_script.gs; see apps/faces/README.md for configuration.
 */

var SIGNUP_TAB = 'FaceEnrollQueue';
var SIGNUP_CONFIG_TAB = 'FaceEnrollConfig';
var SIGNUP_TAKEN_TAB = 'FaceEnrollTaken';
var DUPLICATE_ALERT_TAB = 'FaceDuplicateAlerts';
var SIGNUP_HEADER = ['Receipt', 'Received', 'Request', 'Drive file', 'State', 'Claim', 'Until', 'Result'];
var SIGNUP_MAX_BYTES = 1024 * 1024;
var SIGNUP_BACKUP_MAX_CHARS = 8 * 1024 * 1024;
var SIGNUP_LIMITS = { leaseMs: 120000, stagingMs: 600000, photoSide: 960 };
var SIGNUP_FILE_FIELDS = 'ownedByMe,driveId,shared,trashed,parents,mimeType,sha256Checksum';
var SIGNUP_RECEIPT = /^r[a-f0-9]{32}$/;
var SIGNUP_CLAIM = /^l[a-f0-9]{32}$/;
var SIGNUP_ALIAS = /^[\p{L}\p{N}_\-\u0E00-\u0E7F\u3040-\u30FF\u4E00-\u9FFF ]{1,40}$/u;
var SIGNUP_REAL_NAME = /^[\p{L}\p{N}\.\-\u0E00-\u0E7F\u3040-\u30FF\u4E00-\u9FFF ]{1,80}$/u;
var SIGNUP_SAFE_URL = /^https?:\/\/\S+$/i;

var SIGNUP_QUESTION_TAB = 'FaceEnrollQuestions';
var SIGNUP_TEXT_TAB = 'FaceEnrollTexts';
var SIGNUP_ANSWER_TAB = 'FaceEnrollAnswers';
var SIGNUP_LANGS = ['th', 'en', 'zh', 'ja'];
var SIGNUP_ANSWER_HEADER = ['Received', 'Receipt', 'Nickname', 'Real name', 'Research consent', 'Publish consent'];

var SIGNUP_FORM_DEFAULTS = {
  realNameShow: true,
  realNameRequired: false,
  aliasShow: true,
  aliasRequired: true,
  randomStyle: 'en',
  eventConsentShow: true,
  eventConsentRequired: true,
  eventConsentLabel: '',
  publishConsentShow: true,
  publishConsentRequired: true,
  publishConsentLabel: '',
  footerNote: '',
  rulesUrl: '',
  rulesLinkText: '',
  // Intake caps, 0 = no limit (user 2026-12-31). Set them in the FaceEnrollConfig tab; INTAKE_PAUSED stops intake.
  maxPending: 0,
  maxPerDay: 0
};

var COOL_ALIAS_WORDS = {
  en: [
    ['Neon', 'Cyber', 'Star', 'Luna', 'Nova', 'Pixel', 'Solar', 'Astro',
     'Hyper', 'Turbo', 'Cosmo', 'Frost', 'Blaze', 'Echo', 'Orbit', 'Prism',
     'Spark', 'Swift', 'Aero', 'Zen', 'Vibe', 'Pulse', 'Volt', 'Cloud'],
    ['Fox', 'Cat', 'Wolf', 'Panda', 'Tiger', 'Owl', 'Hawk', 'Lynx',
     'Bear', 'Otter', 'Koala', 'Falcon', 'Dragon', 'Phoenix', 'Raven', 'Shiba',
     'Mochi', 'Comet', 'Kitsune', 'Puma', 'Corgi', 'Orca', 'Viper', 'Fenix']
  ],
  th: [
    ['แมว', 'หมาป่า', 'จิ้งจอก', 'แพนด้า', 'เสือ', 'นกฮูก', 'มังกร', 'นาก',
     'คอร์กี้', 'ชิบะ', 'เหยี่ยว', 'หมี', 'ฟีนิกซ์', 'โลมา', 'กระต่าย', 'สิงโต'],
    ['อวกาศ', 'สายฟ้า', 'นีออน', 'ดารา', 'เมฆา', 'จันทรา', 'พายุ', 'แสงดาว',
     'ไซเบอร์', 'พิกเซล', 'ตะวัน', 'ลมหนาว', 'ประกาย', 'สุริยา', 'เรืองแสง', 'ทะยาน']
  ],
  zh: [
    ['霓虹', '星际', '赛博', '月光', '极光', '像素', '微风', '闪电'],
    ['狐', '猫', '狼', '熊猫', '虎', '鹰', '龙', '柴犬']
  ],
  ja: [
    ['ネオン', 'ホシ', 'サイバー', 'ルナ', 'ノヴァ', 'ピクセル', 'ソラ', 'カゼ'],
    ['キツネ', 'ネコ', 'オオカミ', 'パンダ', 'トラ', 'フクロウ', 'ドラゴン', 'シバ']
  ]
};

function doGet() {
  return HtmlService.createHtmlOutputFromFile('enroll')
    .setTitle('Face Check-in — MICE')
    .addMetaTag('viewport', 'width=device-width, initial-scale=1');
}

function cleanAlias_(value) {
  if (typeof value !== 'string') return null;
  var text = value.normalize ? value.normalize('NFC').trim() : value.trim();
  return text;
}

function cleanText_(value, maxLen) {
  if (value === null || value === undefined) return '';
  var text = String(value);
  text = text.normalize ? text.normalize('NFC').trim() : text.trim();
  return maxLen ? text.slice(0, maxLen) : text;
}

function parseBool_(value, fallback) {
  if (typeof value === 'boolean') return value;
  var s = String(value === null || value === undefined ? '' : value).trim().toLowerCase();
  if (s === 'true' || s === '1' || s === 'yes' || s === 'on') return true;
  if (s === 'false' || s === '0' || s === 'no' || s === 'off') return false;
  return fallback;
}

function safeUrl_(value) {
  var s = cleanText_(value, 500);
  return SIGNUP_SAFE_URL.test(s) ? s : '';
}

// Texts tab: Key | th | en | zh | ja. A blank cell keeps the page's own wording.
function readTexts_(book) {
  var texts = { th: {}, en: {}, zh: {}, ja: {} };
  var tab = book ? book.getSheetByName(SIGNUP_TEXT_TAB) : null;
  if (!tab || tab.getLastRow() < 2) return texts;
  tab.getDataRange().getValues().slice(1).forEach(function (row) {
    var key = cleanText_(row[0], 40);
    if (!/^[a-zA-Z]+$/.test(key)) return;
    SIGNUP_LANGS.forEach(function (lang, i) {
      var value = cleanText_(row[i + 1], 600);
      if (value) texts[lang][key] = value;
    });
  });
  return texts;
}

// Questions tab: Key | Show | Required | Type | question x4 languages | choices x4 languages (split by ;).
function readQuestions_(book) {
  var tab = book ? book.getSheetByName(SIGNUP_QUESTION_TAB) : null;
  if (!tab || tab.getLastRow() < 2) return [];
  var seen = Object.create(null);
  var list = [];
  tab.getDataRange().getValues().slice(1).forEach(function (row) {
    var key = cleanText_(row[0], 31);
    if (!/^[A-Za-z][A-Za-z0-9_]{0,30}$/.test(key) || seen[key] || list.length >= 20
        || !parseBool_(row[1], false)) return;
    var q = { key: key, required: parseBool_(row[2], false), type: cleanText_(row[3], 12).toLowerCase(),
      label: {}, choices: {} };
    SIGNUP_LANGS.forEach(function (lang, i) {
      q.label[lang] = cleanText_(row[4 + i], 200);
      q.choices[lang] = cleanText_(row[8 + i], 600).split(';')
        .map(function (c) { return c.trim(); }).filter(String).slice(0, 30);
    });
    var base = SIGNUP_LANGS.map(function (l) { return q.choices[l]; }).filter(function (c) { return c.length; })[0];
    if (['choice', 'multi', 'multi+text'].indexOf(q.type) < 0) q.type = 'text';
    if (!base) q.type = 'text';
    if (!SIGNUP_LANGS.some(function (l) { return q.label[l]; })) return;
    seen[key] = true;
    list.push(q);
  });
  return list;
}

// A guest answers in their own language; the Sheet keeps one wording (Thai when there is one).
function canonicalChoice_(q, text) {
  for (var l = 0; l < SIGNUP_LANGS.length; l++) {
    var at = q.choices[SIGNUP_LANGS[l]].indexOf(text);
    if (at >= 0) return q.choices.th[at] || text;
  }
  return '';
}

function readAnswers_(questions, given) {
  var answers = {};
  for (var i = 0; i < questions.length; i++) {
    var q = questions[i];
    var raw = given && Object.prototype.hasOwnProperty.call(given, q.key) ? given[q.key] : '';
    var picked = (Array.isArray(raw) ? raw.slice(0, 30) : [raw])
      .map(function (v) { return cleanText_(v, 200); }).filter(String);
    if (q.type !== 'text') picked = picked.map(function (v) { return canonicalChoice_(q, v); });
    if (picked.indexOf('') >= 0 || (q.type.indexOf('multi') !== 0 && picked.length > 1)) return null;
    // multi+text: anyone may also type, and typing alone answers a required question.
    var typed = q.type === 'multi+text' && given ? cleanText_(given[q.key + '__other'], 200) : '';
    if (typed) picked.push(typed);
    if (q.required && !picked.length) return null;
    if (picked.length) answers[q.key] = picked.join('; ');
  }
  return answers;
}

// One readable row per registration for the organizer. Written as plain text, never as formulas.
function saveAnswers_(store, row) {
  var request = JSON.parse(row[2]);
  var answers = request.answers || {};
  var tab = store.book.getSheetByName(SIGNUP_ANSWER_TAB) || store.book.insertSheet(SIGNUP_ANSWER_TAB);
  var values = tab.getLastRow() ? tab.getDataRange().getValues() : [];
  var header = values.length ? values[0].filter(String) : SIGNUP_ANSWER_HEADER.slice();
  Object.keys(answers).forEach(function (key) { if (header.indexOf(key) < 0) header.push(key); });
  var index = values.findIndex(function (old) { return old[1] === row[0]; });
  var fixed = [new Date(Number(row[1])).toISOString(), row[0], request.alias, request.real_name,
    request.event_consent === undefined ? '' : request.event_consent ? 'yes' : 'no', request.publish_consent];
  var line = header.map(function (name, i) { return String((i < fixed.length ? fixed[i] : answers[name]) || ''); });
  tab.getRange(1, 1, 1, header.length).setNumberFormat('@').setValues([header]);
  tab.getRange(index > 0 ? index + 1 : Math.max(tab.getLastRow(), 1) + 1, 1, 1, header.length)
    .setNumberFormat('@').setValues([line]);
}

// Makes the three settings tabs with tick boxes. Existing rows are never changed; the questions tab
// only gets the ready-made questions whose key it does not have yet, unticked.
function setupFormTabs() {
  var book = SpreadsheetApp.openById(PropertiesService.getScriptProperties().getProperty('SHEET_ID'));
  var research = [
    'ยินยอมให้นำข้อมูลของข้าพเจ้าไปใช้เพื่อการวิจัย',
    'I consent to my data being used for research.',
    '本人同意将我的数据用于研究。',
    'データを研究目的で利用することに同意します。'];
  function make(name, rows, boxes) {
    if (book.getSheetByName(name)) return;
    var tab = book.insertSheet(name);
    tab.getRange(1, 1, rows.length, rows[0].length).setValues(rows);
    boxes.forEach(function (a) { tab.getRange(a[0], a[1], a[2], a[3]).insertCheckboxes(); });
    tab.setFrozenRows(1);
    tab.autoResizeColumns(1, rows[0].length);
  }
  make(SIGNUP_CONFIG_TAB, [
    ['Key', 'Value', 'คำอธิบาย'],
    ['realNameShow', true, 'ถามชื่อจริง'],
    ['realNameRequired', false, 'บังคับกรอกชื่อจริง'],
    ['aliasShow', true, 'ถามชื่อเล่น'],
    ['aliasRequired', true, 'บังคับกรอกชื่อเล่น'],
    ['eventConsentShow', true, 'ถามความยินยอมเพื่องานวิจัย'],
    ['eventConsentRequired', false, 'บังคับยินยอมเพื่องานวิจัย'],
    ['publishConsentShow', true, 'ถามความยินยอมในการเผยแพร่'],
    ['publishConsentRequired', true, 'บังคับให้เลือกยินยอมหรือไม่ยินยอมเผยแพร่'],
    ['rulesUrl', '', 'ลิงก์ Google Drive ของฉบับเต็ม (ตั้งแชร์เป็น ทุกคนที่มีลิงก์ดูได้)']
  ], [[2, 2, 8, 1]]);
  var questions = [
    ['Key', 'แสดง', 'บังคับ', 'ชนิด (text, choice, multi)', 'คำถาม ไทย', 'Question EN', '问题 ZH', '質問 JA',
      'ตัวเลือก ไทย (คั่นด้วย ;)', 'Choices EN', '选项 ZH', '選択肢 JA'],
    ['food', true, true, 'multi+text', 'อาหาร (ติ๊กได้หลายข้อ และพิมพ์อาหารที่แพ้ได้)', 'Food (tick any, and type any allergy)',
      '饮食（可多选，可填写过敏食物）', '食事（複数選択可、アレルギーは入力）',
      'ไม่แพ้อาหาร;มังสวิรัติ;อิสลาม (ฮาลาล)', 'No food allergy;Vegetarian;Muslim (halal)',
      '无食物过敏;素食;清真', '食物アレルギーなし;ベジタリアン;ハラール'],
    ['gender', false, false, 'choice', 'เพศ', 'Gender', '性别', '性別',
      'ชาย;หญิง;อื่น ๆ;ไม่ระบุ', 'Male;Female;Other;Prefer not to say', '男;女;其他;不愿透露', '男性;女性;その他;回答しない'],
    ['age', false, false, 'choice', 'ช่วงอายุ', 'Age range', '年龄段', '年齢層',
      'ต่ำกว่า 18;18-25;26-40;41-60;มากกว่า 60', 'Under 18;18-25;26-40;41-60;Over 60', '18岁以下;18-25;26-40;41-60;60岁以上', '18歳未満;18-25;26-40;41-60;60歳以上'],
    ['organization', false, false, 'text', 'หน่วยงาน / สถาบัน', 'Organization', '单位', '所属', '', '', '', ''],
    ['phone', false, false, 'text', 'เบอร์โทร', 'Phone number', '电话号码', '電話番号', '', '', '', ''],
    ['religion', false, false, 'choice', 'ศาสนา (ข้อมูลอ่อนไหว ตอบหรือไม่ก็ได้)', 'Religion (sensitive, optional)', '宗教（敏感信息，可不填）', '宗教（要配慮情報・任意）',
      'พุทธ;คริสต์;อิสลาม;อื่น ๆ;ไม่ระบุ', 'Buddhism;Christianity;Islam;Other;Prefer not to say', '佛教;基督教;伊斯兰教;其他;不愿透露', '仏教;キリスト教;イスラム教;その他;回答しない'],
    ['email', false, false, 'text',
      'อีเมล', 'Email', '电子邮箱', 'メールアドレス', '', '', '', ''],
    ['lineId', false, false, 'text',
      'LINE ID', 'LINE ID', 'LINE ID', 'LINE ID', '', '', '', ''],
    ['studentId', false, false, 'text',
      'รหัสนักศึกษา / รหัสพนักงาน', 'Student or staff ID', '学号/工号', '学籍番号・社員番号', '', '', '', ''],
    ['faculty', false, false, 'text',
      'คณะ / สาขา', 'Faculty / major', '学院/专业', '学部・専攻', '', '', '', ''],
    ['year', false, false, 'choice',
      'ชั้นปี', 'Year of study', '年级', '学年', 'ปี 1;ปี 2;ปี 3;ปี 4;ปี 5 ขึ้นไป;บัณฑิตศึกษา', 'Year 1;Year 2;Year 3;Year 4;Year 5 or above;Graduate', '一年级;二年级;三年级;四年级;五年级及以上;研究生', '1年;2年;3年;4年;5年以上;大学院'],
    ['position', false, false, 'text',
      'ตำแหน่ง / อาชีพ', 'Job or position', '职位/职业', '職業・役職', '', '', '', ''],
    ['shirtSize', false, false, 'choice',
      'ไซซ์เสื้อ', 'Shirt size', '衣服尺码', 'Tシャツサイズ', 'XS;S;M;L;XL;2XL;3XL', 'XS;S;M;L;XL;2XL;3XL', 'XS;S;M;L;XL;2XL;3XL', 'XS;S;M;L;XL;2XL;3XL'],
    ['medical', false, false, 'text',
      'โรคประจำตัว (ข้อมูลสุขภาพ ตอบหรือไม่ก็ได้)', 'Medical condition (health data, optional)', '疾病史（健康信息，可不填）', '持病（健康情報・任意）', '', '', '', ''],
    ['emergency', false, false, 'text',
      'ผู้ติดต่อฉุกเฉิน (ชื่อและเบอร์)', 'Emergency contact (name and phone)', '紧急联系人（姓名和电话）', '緊急連絡先（名前と電話番号）', '', '', '', ''],
    ['access', false, false, 'text',
      'ต้องการความช่วยเหลือด้านใดไหม (ตอบหรือไม่ก็ได้)', 'Accessibility needs (optional)', '无障碍需求（可不填）', '必要な配慮（任意）', '', '', '', ''],
    ['transport', false, false, 'choice',
      'เดินทางมาอย่างไร', 'How are you getting here', '交通方式', '来場方法', 'รถส่วนตัว (ต้องการที่จอด);รถจักรยานยนต์;ขนส่งสาธารณะ;เดิน;อื่น ๆ', 'Car (need parking);Motorcycle;Public transport;Walking;Other', '自驾（需停车位）;摩托车;公共交通;步行;其他', '車（駐車場が必要）;バイク;公共交通機関;徒歩;その他'],
    ['heardFrom', false, false, 'choice',
      'รู้จักงานนี้จากไหน', 'How did you hear about this event', '从何处得知本活动', 'このイベントをどこで知りましたか', 'เพื่อน;อาจารย์/หัวหน้า;โซเชียลมีเดีย;เว็บไซต์;โปสเตอร์;อื่น ๆ', 'Friend;Teacher or manager;Social media;Website;Poster;Other', '朋友;老师/主管;社交媒体;网站;海报;其他', '友人;先生・上司;SNS;ウェブサイト;ポスター;その他'],
    ['nationality', false, false, 'text',
      'สัญชาติ', 'Nationality', '国籍', '国籍', '', '', '', '']
  ];
  var asked = book.getSheetByName(SIGNUP_QUESTION_TAB);
  if (!asked) make(SIGNUP_QUESTION_TAB, questions, [[2, 2, questions.length - 1, 2]]);
  else {
    var have = asked.getDataRange().getValues().map(function (row) { return String(row[0]).trim(); });
    var more = questions.slice(1).filter(function (row) { return have.indexOf(row[0]) < 0; })
      .map(function (row) { return [row[0], false, false].concat(row.slice(3)); });
    if (more.length) {
      var at = asked.getLastRow() + 1;
      asked.getRange(at, 1, more.length, more[0].length).setValues(more);
      asked.getRange(at, 2, more.length, 2).insertCheckboxes();
    }
  }
  var blank = function (key) { return [key, '', '', '', '']; };
  make(SIGNUP_TEXT_TAB, [
    ['Key', 'th', 'en', 'zh', 'ja'],
    blank('title'), blank('sub'), blank('consent'), ['eventConsent'].concat(research), blank('pubConsent'),
    blank('pubAllow'), blank('pubDecline'), blank('rulesLink'), blank('footerNote'), blank('submit'),
    blank('queued'), blank('closed')
  ], []);
}

function readEnrollConfig_(store) {
  var cfg = {};
  var keys = Object.keys(SIGNUP_FORM_DEFAULTS);
  for (var i = 0; i < keys.length; i++) cfg[keys[i]] = SIGNUP_FORM_DEFAULTS[keys[i]];
  var tab = store && store.book ? store.book.getSheetByName(SIGNUP_CONFIG_TAB) : null;
  cfg.texts = readTexts_(store && store.book);
  cfg.questions = readQuestions_(store && store.book);
  if (!tab || tab.getLastRow() < 1) return cfg;
  var rows = tab.getDataRange().getValues();
  var boolKeys = {
    realNameShow: 1, realNameRequired: 1, aliasShow: 1, aliasRequired: 1,
    eventConsentShow: 1, eventConsentRequired: 1, publishConsentShow: 1, publishConsentRequired: 1
  };
  var strKeys = { eventConsentLabel: 1, publishConsentLabel: 1, footerNote: 1, rulesLinkText: 1 };
  for (var r = 0; r < rows.length; r++) {
    var k = cleanText_(rows[r][0], 64);
    var v = rows[r][1];
    if (!k) continue;
    if (boolKeys[k]) cfg[k] = parseBool_(v, cfg[k]);
    else if (k === 'maxPending' || k === 'maxPerDay') cfg[k] = Math.max(0, Math.floor(Number(v)) || 0);
    else if (k === 'randomStyle') {
      var st = cleanText_(v, 16).toLowerCase();
      if (st === 'en' || st === 'lang') cfg.randomStyle = st;
    } else if (k === 'rulesUrl') cfg.rulesUrl = safeUrl_(v);
    else if (strKeys[k]) cfg[k] = cleanText_(v, 400);
  }
  return cfg;
}

function enrollConfig() {
  try {
    var store = signupStore_();
    return { ok: true, form: readEnrollConfig_(store) };
  } catch (_) {
    return { ok: true, form: readEnrollConfig_(null) };
  }
}

function takenAliases_(store, queueRows, skipReceipt) {
  var taken = Object.create(null);
  var rows = queueRows || (store.sheet && store.sheet.getLastRow() >= 2
    ? store.sheet.getDataRange().getValues().slice(1) : []);
  for (var i = 0; i < rows.length; i++) {
    var row = rows[i];
    if (skipReceipt && row[0] === skipReceipt) continue;
    if (row[4] !== 'staging' && row[4] !== 'queued' && row[4] !== 'synced') continue;
    try {
      var req = JSON.parse(row[2] || '{}');
      var a = cleanText_(req.alias, 40).toLowerCase();
      if (a) taken[a] = true;
    } catch (_) {}
    if (row[4] === 'synced' && row[7]) {
      try {
        var res = cleanText_(JSON.parse(row[7]), 40).toLowerCase();
        if (res) taken[res] = true;
      } catch (_) {}
    }
  }
  var takenTab = store && store.book ? store.book.getSheetByName(SIGNUP_TAKEN_TAB) : null;
  if (takenTab && takenTab.getLastRow() >= 1) {
    var vals = takenTab.getRange(1, 1, takenTab.getLastRow(), 1).getValues();
    for (var j = 0; j < vals.length; j++) {
      var hashed = String(vals[j][0] || '');
      if (/^[a-f0-9]{64}$/.test(hashed)) {
        taken['#' + hashed] = true;
        if (taken['#secret'] === undefined) taken['#secret'] = PropertiesService.getScriptProperties().getProperty('SYNC_SECRET') || '';
      }
    }
  }
  return taken;
}

// FaceReg names arrive as HMACs; names from this queue are stored as text. '#' is not a nickname character.
function isTaken_(taken, name) {
  var lower = name.toLowerCase();
  if (taken[lower]) return true;
  if (!taken['#secret']) return false;
  var mac = Utilities.computeHmacSha256Signature(lower, taken['#secret'], Utilities.Charset.UTF_8);
  return !!taken['#' + mac.map(function (b) { return ((b & 255) + 256).toString(16).slice(1); }).join('')];
}

function suggestAlias_(base, taken) {
  var clean = cleanText_(base, 40) || 'NeonFox';
  if (!isTaken_(taken, clean)) return clean;
  for (var n = 2; n < 999; n++) {
    var suffix = '-' + n;
    var cand = clean.slice(0, 40 - suffix.length).trim() + suffix;
    if (!isTaken_(taken, cand)) return cand;
  }
  return coolRandomAlias_(taken, 'en', 'en');
}

function coolRandomAlias_(taken, style, lang) {
  var bucket = (style === 'lang' && COOL_ALIAS_WORDS[lang]) ? lang : 'en';
  var pair = COOL_ALIAS_WORDS[bucket];
  var a = pair[0], b = pair[1];
  for (var i = 0; i < 40; i++) {
    var cand = a[Math.floor(Math.random() * a.length)] + b[Math.floor(Math.random() * b.length)];
    if (!isTaken_(taken, cand)) return cand;
  }
  for (var j = 0; j < 40; j++) {
    var num = 10 + Math.floor(Math.random() * 90);
    var cand2 = a[Math.floor(Math.random() * a.length)] + b[Math.floor(Math.random() * b.length)] + num;
    if (!isTaken_(taken, cand2)) return cand2;
  }
  return a[0] + (Date.now() % 10000);
}

function checkAlias(alias) {
  var clean = cleanAlias_(alias);
  if (clean === null) return { ok: false, available: false, error: 'invalid' };
  try {
    var store = signupStore_();
    var taken = takenAliases_(store);
    if (!clean) {
      var cfg = readEnrollConfig_(store);
      return { ok: true, available: true, alias: '', suggested: coolRandomAlias_(taken, cfg.randomStyle, 'en') };
    }
    if (!SIGNUP_ALIAS.test(clean)) return { ok: false, available: false, error: 'alias has unsupported characters' };
    var avail = !isTaken_(taken, clean);
    return { ok: true, available: avail, alias: clean, suggested: avail ? clean : suggestAlias_(clean, taken) };
  } catch (_) {
    return { ok: false, available: false, error: 'busy' };
  }
}

function suggestRandomAlias(style, lang) {
  try {
    var store = signupStore_();
    var cfg = readEnrollConfig_(store);
    var useStyle = (style === 'en' || style === 'lang') ? style : cfg.randomStyle;
    var useLang = COOL_ALIAS_WORDS[lang] ? lang : 'th';
    var taken = takenAliases_(store);
    return { ok: true, alias: coolRandomAlias_(taken, useStyle, useLang), style: useStyle, lang: useLang };
  } catch (_) {
    return { ok: true, alias: coolRandomAlias_({}, style === 'lang' ? 'lang' : 'en', lang || 'th'),
      style: style === 'lang' ? 'lang' : 'en', lang: lang || 'th' };
  }
}

function syncAliases_(payload) {
  var list = payload && Array.isArray(payload.aliases) ? payload.aliases : null;
  if (!list || typeof payload.snapshot !== 'string' || !/^[a-f0-9]{32}$/.test(payload.snapshot)
      || !Number.isSafeInteger(payload.offset) || !Number.isSafeInteger(payload.total)
      || payload.offset < 0 || payload.offset + list.length > payload.total
      || (!list.length && payload.total !== 0)) return { status: 'invalid' };
  var lock = LockService.getScriptLock();
  if (!lock.tryLock(8000)) return { status: 'busy' };
  try {
    var store = signupStore_();
    requirePrivateStore_(store);
    var tab = store.book.getSheetByName(SIGNUP_TAKEN_TAB) || store.book.insertSheet(SIGNUP_TAKEN_TAB);
    var props = PropertiesService.getScriptProperties();
    var key = 'ALIAS_SNAPSHOT';
    var next = payload.offset + list.length;
    if (payload.offset === 0) {
      props.deleteProperty(key);
      var prior = tab.getLastRow();
      if (prior) tab.getRange(1, 2, prior, 1).clearContent();
    } else {
      var stage = JSON.parse(props.getProperty(key) || '{}');
      if (stage.id !== payload.snapshot || stage.total !== payload.total || stage.next !== payload.offset) {
        return { status: 'invalid' };
      }
    }
    if (next > tab.getMaxRows()) tab.insertRowsAfter(tab.getMaxRows(), next - tab.getMaxRows());
    // Plain text, or Sheets turns "007", dates and TRUE into other types and the alias looks free again.
    tab.getRange(1, 1, tab.getMaxRows(), 2).setNumberFormat('@');
    if (list.length) tab.getRange(payload.offset + 1, 2, list.length, 1).setValues(list.map(function (item) {
      return [/^[a-f0-9]{64}$/.test(String(item)) ? String(item) : ''];
    }));
    SpreadsheetApp.flush();
    if (next < payload.total) {
      props.setProperty(key, JSON.stringify({ id: payload.snapshot, total: payload.total, next: next }));
      return { status: 'staged' };
    }
    var span = tab.getLastRow();
    if (span) tab.getRange(1, 2, span, 1).copyTo(tab.getRange(1, 1, span, 1),
      SpreadsheetApp.CopyPasteType.PASTE_VALUES, false);
    SpreadsheetApp.flush();
    props.deleteProperty(key);
    if (span) tab.getRange(1, 2, span, 1).clearContent();
    SpreadsheetApp.flush();
    return { status: 'synced', count: next };
  } finally {
    lock.releaseLock();
  }
}

function sameSecret_(provided, expected) {
  if (typeof provided !== 'string' || typeof expected !== 'string' || expected.length < 32) return false;
  var diff = provided.length ^ expected.length;
  var len = Math.max(provided.length, expected.length);
  for (var i = 0; i < len; i++) {
    diff |= (provided.charCodeAt(i) || 0) ^ (expected.charCodeAt(i) || 0);
  }
  return diff === 0;
}

function driveInfo_(id, allowMissing) {
  if (!allowMissing) return Drive.Files.get(id, { fields: SIGNUP_FILE_FIELDS });
  // The HTTP response distinguishes a confirmed 404 from a retryable failure.
  var url = 'https://www.googleapis.com/drive/v3/files/' + encodeURIComponent(id);
  var reply = UrlFetchApp.fetch(url + '?fields=' + SIGNUP_FILE_FIELDS, {
    headers: { Authorization: 'Bearer ' + ScriptApp.getOAuthToken() }, muteHttpExceptions: true
  });
  var code = reply.getResponseCode();
  if (code === 404) return null;
  if (code !== 200) throw new Error('FaceReg Drive lookup failed (' + code + ')');
  return JSON.parse(reply.getContentText());
}

function requirePrivateDrive_(id, info) {
  if (!info.ownedByMe || info.driveId || info.shared !== false) throw new Error('FaceReg storage needs one owner');
  var acl = Drive.Permissions.list(id, { fields: 'nextPageToken,permissions(type,role)' });
  var list = acl.permissions;
  if (acl.nextPageToken || !list || list.length !== 1 || list[0].type !== 'user' || list[0].role !== 'owner') {
    throw new Error('FaceReg storage needs one owner');
  }
}

function signupStore_() {
  var props = PropertiesService.getScriptProperties();
  var sheetId = props.getProperty('SHEET_ID');
  var folderId = props.getProperty('FOLDER_ID');
  if (!sheetId || !folderId || (props.getProperty('SYNC_SECRET') || '').length < 32) {
    throw new Error('FaceReg queue is not configured');
  }
  var ss = SpreadsheetApp.openById(sheetId);
  return { sheet: ss.getSheetByName(SIGNUP_TAB), folderId: folderId, sheetId: sheetId, book: ss };
}

// Run once from the editor of the sheet's own script (with enroll_backup_script.gs beside it).
// Secrets are made here, so nobody types or copies them into the project. Safe to run again.
function setupOneScript() {
  var props = PropertiesService.getScriptProperties();
  var old = props.getProperty('SHARED_SECRET');
  if (old && !props.getProperty('BACKUP_SECRET')) props.setProperty('BACKUP_SECRET', old);
  setupSheetAndFolder();
  var next = { SHEET_ID: SpreadsheetApp.getActiveSpreadsheet().getId() };
  if (!props.getProperty('FOLDER_ID')) next.FOLDER_ID = DriveApp.createFolder('MICE_Face_Enroll_Queue').getId();
  if (!props.getProperty('SYNC_SECRET')) next.SYNC_SECRET = (Utilities.getUuid() + Utilities.getUuid()).replace(/-/g, '');
  if (!props.getProperty('BACKUP_SECRET')) next.BACKUP_SECRET = (Utilities.getUuid() + Utilities.getUuid()).replace(/-/g, '');
  if (!props.getProperty('INTAKE_PAUSED')) next.INTAKE_PAUSED = 'true';
  props.setProperties(next);
  setupFormTabs();
}

function requirePrivateStore_(store) {
  var folder = driveInfo_(store.folderId);
  var book = driveInfo_(store.sheetId);
  if (folder.trashed || folder.mimeType !== 'application/vnd.google-apps.folder'
      || book.trashed || book.mimeType !== 'application/vnd.google-apps.spreadsheet') throw new Error('Invalid FaceReg storage');
  requirePrivateDrive_(store.folderId, folder);
  requirePrivateDrive_(store.sheetId, book);
}

function signupLocked_(work, queueOnly) {
  var lock = LockService.getScriptLock();
  // Only the caller knows whether a busy lock is safe to retry from the form.
  if (!lock.tryLock(8000)) return { status: 'busy', locked: true };
  try {
    var store = signupStore_();
    var rows = store.sheet ? store.sheet.getDataRange().getValues().slice(1) : [];
    if (queueOnly) {
      var now = Date.now();
      // A no-op poll reads the Sheet only and makes no Drive or UrlFetch calls.
      if (!rows.some(function (row) {
        return (row[4] === 'queued' || row[4] === 'staging' || row[3]) && (Number(row[6]) || 0) <= now;
      })) return { status: 'empty' };
    }
    requirePrivateStore_(store);
    if (!store.sheet) store.sheet = store.book.insertSheet(SIGNUP_TAB);
    if (store.sheet.getLastRow() === 0) {
      store.sheet.appendRow(SIGNUP_HEADER);
      store.sheet.setFrozenRows(1);
    }
    var result = work(store, rows);
    SpreadsheetApp.flush();
    return result;
  } finally {
    lock.releaseLock();
  }
}

function signupPublicResult_(row) {
  if (row[4] === 'synced') return { status: 'synced', alias: JSON.parse(row[7]) };
  if (row[4] === 'staging') return { status: 'pendingCheck' };
  return { status: row[4] };
}

// Bound the work handed to the decoder and reject malformed table definitions.
function jpegStructure_(bytes) {
  var size = bytes.length;
  var at = 2;
  var components = 0;
  var quant = false, huffman = false, scans = 0;
  function byte(i) { return bytes[i] & 255; }
  function word(i) { return byte(i) * 256 + byte(i + 1); }
  if (word(0) !== 0xffd8) return false;
  while (at < size) {
    if (byte(at++) !== 255) return false;
    while (at < size && byte(at) === 255) at++;
    var marker = byte(at++);
    if (marker === 0xd9) return scans > 0 && at === size;
    if (at + 2 > size) return false;
    var length = word(at);
    var end = at + length;
    if (length < 2 || end > size) return false;
    if (marker === 0xc0 || marker === 0xc2) {
      if (components || length < 8 || byte(at + 2) !== 8) return false;
      var h = word(at + 3), w = word(at + 5);
      components = byte(at + 7);
      if (w < 1 || h < 1 || Math.max(w, h) > SIGNUP_LIMITS.photoSide
          || (components !== 1 && components !== 3) || length !== 8 + 3 * components) return false;
      var blocks = 0;
      for (var component = at + 8; component < end; component += 3) {
        var sampling = byte(component + 1);
        var horizontal = sampling >> 4, vertical = sampling & 15;
        if (horizontal < 1 || horizontal > 4 || vertical < 1 || vertical > 4
            || byte(component + 2) > 3) return false;
        blocks += horizontal * vertical;
      }
      if (blocks > 10) return false;
    } else if (marker === 0xdb && length >= 67) {
      // The browser sends 8-bit tables. Zero quantization values are invalid.
      for (var table = at + 2; table < end; table += 65) {
        if (table + 65 > end || byte(table) > 3) return false;
        for (var entry = table + 1; entry < table + 65; entry++) {
          if (!byte(entry)) return false;
        }
      }
      quant = true;
    } else if (marker === 0xc4 && length >= 20) {
      for (var codeTable = at + 2; codeTable < end;) {
        if (codeTable + 17 > end || (byte(codeTable) >> 4) > 1 || (byte(codeTable) & 15) > 3) return false;
        var countCodes = 0, remaining = 1;
        for (var bits = 1; bits <= 16; bits++) {
          var countAtLength = byte(codeTable + bits);
          remaining = remaining * 2 - countAtLength;
          if (remaining < 1) return false;
          countCodes += countAtLength;
        }
        codeTable += 17 + countCodes;
        if (countCodes < 1 || countCodes > 256 || codeTable > end) return false;
      }
      huffman = true;
    } else if (marker === 0xda) {
      var count = byte(at + 2);
      if (++scans > 32 || !quant || !huffman || count < 1 || count > components
          || length !== 6 + 2 * count || byte(end - 3) > byte(end - 2) || byte(end - 2) > 63
          || (byte(end - 1) >> 4) > 13 || (byte(end - 1) & 15) > 13) return false;
      var dataStart = end;
      // Skip byte stuffing and restart markers until the next real marker.
      while (end < size) {
        if (byte(end) !== 255) { end++; continue; }
        var next = byte(end + 1);
        if (end + 1 >= size || (next !== 0 && (next < 0xd0 || next > 0xd7))) break;
        end += 2;
      }
      if (end === dataStart) return false;
    } else if (!((marker >= 0xe0 && marker <= 0xef) || marker === 0xfe || (marker === 0xdd && length === 4))) {
      return false;
    }
    at = end;
  }
  return false;
}

function signupPhoto_(photo) {
  var prefix = 'data:image/jpeg;base64,';
  if (typeof photo !== 'string' || photo.indexOf(prefix) !== 0
      || photo.length > prefix.length + 4 * Math.ceil(SIGNUP_MAX_BYTES / 3)) return null;
  var raw = photo.slice(prefix.length);
  if (raw.length % 4 !== 0 || !/^[A-Za-z0-9+/]+={0,2}$/.test(raw)) return null;
  var bytes = Utilities.base64Decode(raw);
  if (bytes.length < 256 || bytes.length > SIGNUP_MAX_BYTES || !jpegStructure_(bytes)) return null;
  if (typeof decodeSignupJpeg_ !== 'function') throw new Error('FaceReg JPEG decoder is missing');
  try {
    decodeSignupJpeg_(bytes, { useTArray: true, formatAsRGBA: false, tolerantDecoding: false,
      maxResolutionInMP: 1, maxMemoryUsageInMB: 24 });
    return bytes;
  } catch (_) {
    return null;
  }
}

function photoDigest_(bytes) {
  return Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, bytes).map(function (b) {
    return (b & 255).toString(16).padStart(2, '0');
  }).join('');
}

function stagedInfo_(store, id) {
  if (!id) return null;
  var info = driveInfo_(id, true);
  // This ID was allocated by this owner for this private My Drive folder.
  // Other Drive failures throw, leaving the receipt intact for a retry.
  if (!info || info.trashed) return null;
  if (!info.ownedByMe || info.driveId || !info.parents || info.parents.length !== 1
      || info.parents[0] !== store.folderId || info.mimeType !== 'image/jpeg') throw new Error('Unexpected FaceReg file');
  return info;
}

function stagedPhoto_(store, id, digest) {
  var info = stagedInfo_(store, id);
  if (!info) return null;
  requirePrivateDrive_(id, info);
  if (digest && info.sha256Checksum !== digest) throw new Error('FaceReg photo has changed');
  return info;
}

function queueStaged_(store, index) {
  store.sheet.getRange(index + 2, 5, 1, 3).setValues([['queued', '', 0]]);
  // The answers also stay in the queue row, so a failure here must not fail the registration.
  try { saveAnswers_(store, store.sheet.getRange(index + 2, 1, 1, 3).getValues()[0]); } catch (e) { console.error('FaceEnrollAnswers row not written: ' + e); }
  return { status: 'queued' };
}

function reconcileStaged_(store, row, index, now) {
  if (stagedPhoto_(store, row[3], JSON.parse(row[2]).photoDigest)) return queueStaged_(store, index);
  if (Number(row[6]) > now) return { status: 'pendingCheck' };
  // Only reuse the receipt after Drive confirms that the old upload is gone.
  store.sheet.getRange(index + 2, 4, 1, 5).setValues([['', 'retryUpload', '', 0, '']]);
  return { status: 'retryUpload' };
}

function submitSignup(payload) {
  if (!payload || typeof payload.receipt !== 'string' || !SIGNUP_RECEIPT.test(payload.receipt)) return { status: 'invalid' };
  var alias = cleanAlias_(payload.alias === undefined ? '' : payload.alias);
  if (alias === null || (alias && !SIGNUP_ALIAS.test(alias))) return { status: 'alias', input: true };
  var realName = cleanText_(payload.real_name, 80);
  if (realName && !SIGNUP_REAL_NAME.test(realName)) return { status: 'realName', input: true };
  var pubConsent = cleanText_(payload.publish_consent, 16).toLowerCase();
  if (pubConsent && pubConsent !== 'consented' && pubConsent !== 'declined') return { status: 'invalid' };
  try {
    var bytes = signupPhoto_(payload.photo_b64);
    if (!bytes) return { status: 'photo', input: true };
    var result = signupLocked_(function (store, rows) {
      var cfg = readEnrollConfig_(store);
      if (!cfg.realNameShow) realName = '';
      var consent = payload.consent === true;
      if (!consent) return { status: 'consent', input: true };
      var labels = [cfg.eventConsentLabel].concat(SIGNUP_LANGS.map(function (l) {
        return cfg.texts[l].eventConsent;
      })).filter(Boolean);
      var eventVisible = cfg.eventConsentShow && labels.length > 0;
      if (eventVisible && (labels.indexOf(payload.event_consent_label) < 0
          || typeof payload.event_consent !== 'boolean'
          || (cfg.eventConsentRequired && !payload.event_consent))) return { status: 'eventConsent', input: true };
      if (cfg.publishConsentShow && cfg.publishConsentRequired && !pubConsent) return { status: 'publishConsent', input: true };
      if (cfg.realNameShow && cfg.realNameRequired && !realName) return { status: 'realName', input: true };
      if (cfg.aliasShow && cfg.aliasRequired && !alias) return { status: 'alias', input: true };
      var answers = readAnswers_(cfg.questions, payload.answers);
      if (!answers) return { status: 'question', input: true };
      var index = rows.findIndex(function (row) { return row[0] === payload.receipt; });
      var existing = index >= 0 ? rows[index] : null;
      var paused = PropertiesService.getScriptProperties().getProperty('INTAKE_PAUSED') === 'true';
      if ((!existing || existing[4] === 'retryUpload') && paused) return { status: 'closed', input: true };
      var taken = takenAliases_(store, rows, payload.receipt);
      if ((!existing || existing[4] === 'retryUpload') && alias && isTaken_(taken, alias)) {
        return { status: 'aliasDup', input: true, suggested: suggestAlias_(alias, taken) };
      }
      var finalAlias = alias;
      if (!finalAlias && existing && existing[4] === 'staging') {
        try { finalAlias = JSON.parse(existing[2] || '{}').alias || ''; } catch (_) {}
      }
      if (!finalAlias) finalAlias = coolRandomAlias_(taken, cfg.randomStyle, 'en');
      var request = {
        alias: finalAlias,
        real_name: realName,
        consent: consent,
        publish_consent: pubConsent || 'declined',
        photoDigest: photoDigest_(bytes)
      };
      if (eventVisible) {
        request.event_consent = payload.event_consent;
        request.event_consent_label = payload.event_consent_label;
      }
      if (Object.keys(answers).length) request.answers = answers;
      var encoded = JSON.stringify(request);
      var old = rows[index];
      var now = Date.now();
      var id;
      if (old && old[4] !== 'retryUpload') {
        if (['staging', 'queued'].indexOf(old[4]) !== -1 && JSON.parse(old[2]).photoDigest && old[2] !== encoded) {
          return { status: 'pendingCheck' };
        }
        if (old[4] !== 'staging') return signupPublicResult_(old);
        id = old[3];
        if (stagedPhoto_(store, id, request.photoDigest)) return queueStaged_(store, index);
        if (paused) return signupPublicResult_(old);
      } else {
        if (paused) return { status: 'closed', input: true };
        if (old && old[3]) return signupPublicResult_(old);
        var pending = rows.filter(function (row) { return row[4] === 'queued' || row[4] === 'staging'; }).length;
        var today = rows.filter(function (row) { return now - (Number(row[1]) || 0) < 86400000; }).length;
        if ((cfg.maxPending && pending >= cfg.maxPending) || (cfg.maxPerDay && (!old || now - Number(old[1]) >= 86400000) &&
            today >= cfg.maxPerDay)) return { status: 'closed', input: true };
        id = Drive.Files.generateIds({ count: 1, space: 'drive' }).ids[0];
        if (!id) throw new Error('No FaceReg staging ID');
        var reservation = [payload.receipt, now, encoded, id, 'staging', '', now + SIGNUP_LIMITS.stagingMs, ''];
        if (old) {
          store.sheet.getRange(index + 2, 1, 1, SIGNUP_HEADER.length).setValues([reservation]);
        } else {
          index = rows.length;
          store.sheet.appendRow(reservation);
        }
      }
      // Make the reservation and the recovery deadline durable before upload.
      store.sheet.getRange(index + 2, 7, 1, 1).setValues([[now + SIGNUP_LIMITS.stagingMs]]);
      SpreadsheetApp.flush();
      return { status: 'upload', id: id, folderId: store.folderId, digest: request.photoDigest };
    });
    // Nothing was read or written, so the guest may simply send again.
    if (result.locked) return { status: 'busy', input: true };
    if (result.status !== 'upload') return result;
    // Upload without the script lock, so one slow phone does not hold up every other guest.
    var name = payload.receipt + '.jpg';
    Drive.Files.create({ id: result.id, name: name, parents: [result.folderId], mimeType: 'image/jpeg' },
      Utilities.newBlob(bytes, 'image/jpeg', name), { fields: 'id' });
    if (!stagedPhoto_(result, result.id, result.digest)) return { status: 'busy' };
    var promoted = signupLocked_(function (store, rows) {
      var index = rows.findIndex(function (row) { return row[0] === payload.receipt; });
      if (index < 0) return { status: 'busy' };
      if (rows[index][4] !== 'staging' || rows[index][3] !== result.id) return signupPublicResult_(rows[index]);
      return queueStaged_(store, index);
    });
    // The photo is up, so a busy lock here is not a free retry.
    return promoted.status === 'busy' ? { status: 'busy' } : promoted;
  } catch (_) {
    return { status: 'busy' };
  }
}

function signupStatus(receipt) {
  if (typeof receipt !== 'string' || !SIGNUP_RECEIPT.test(receipt)) return { status: 'missing' };
  try {
    var store = signupStore_();
    var sheet = store.sheet;
    if (!sheet || sheet.getLastRow() < 2) return { status: 'missing' };
    var match = sheet.getRange(2, 1, sheet.getLastRow() - 1, 1)
      .createTextFinder(receipt).matchEntireCell(true).findNext();
    if (!match) return { status: 'missing' };
    var row = sheet.getRange(match.getRow(), 1, 1, SIGNUP_HEADER.length).getValues()[0];
    if (row[4] !== 'staging') {
      requirePrivateStore_(store);
      return signupPublicResult_(row);
    }
    return signupLocked_(function (lockedStore, rows) {
      var index = rows.findIndex(function (item) { return item[0] === receipt; });
      if (index < 0) return { status: 'missing' };
      var current = rows[index];
      return current[4] === 'staging' ? reconcileStaged_(lockedStore, current, index, Date.now())
        : signupPublicResult_(current);
    });
  } catch (_) {
    return { status: 'busy' };
  }
}

function purgeSignupPhoto_(store, row, index) {
  try {
    if (stagedInfo_(store, row[3])) DriveApp.getFileById(row[3]).setTrashed(true);
    store.sheet.getRange(index + 2, 4, 1, 1).setValues([['']]);
  } catch (_) {
    // Keep the reference and give other terminal photos a chance on the next poll.
    store.sheet.getRange(index + 2, 7, 1, 1).setValues([[Date.now() + SIGNUP_LIMITS.leaseMs]]);
  }
}

function claimSignup_() {
  var got = signupLocked_(function (store, rows) {
    var now = Date.now();
    var staged = rows.findIndex(function (row) { return row[4] === 'staging' && Number(row[6]) <= now; });
    if (staged >= 0) {
      var reservation = rows[staged];
      try {
        reservation[4] = reconcileStaged_(store, reservation, staged, now).status;
        reservation[6] = 0;
        if (reservation[4] === 'retryUpload') reservation[3] = '';
      } catch (_) {
        // A temporary Drive failure must not block other receipts from draining.
        store.sheet.getRange(staged + 2, 7, 1, 1).setValues([[now + SIGNUP_LIMITS.leaseMs]]);
      }
    }
    var cleanup = rows.findIndex(function (row) {
      return row[3] && row[4] !== 'queued' && row[4] !== 'staging' && (Number(row[6]) || 0) <= now;
    });
    if (cleanup >= 0) purgeSignupPhoto_(store, rows[cleanup], cleanup);
    var index = rows.findIndex(function (row) { return row[4] === 'queued' && (Number(row[6]) || 0) <= now; });
    if (index < 0) return { status: 'empty' };
    var row = rows[index];
    var claim = 'l' + Utilities.getUuid().replace(/-/g, '');
    store.sheet.getRange(index + 2, 6, 1, 2).setValues([[claim, now + SIGNUP_LIMITS.leaseMs]]);
    return { status: 'claimed', receipt: row[0], request: JSON.parse(row[2]), fileId: row[3],
      folderId: store.folderId, claim: claim };
  }, true);
  if (got.status !== 'claimed') return got;
  var digest = got.request.photoDigest;
  if (stagedPhoto_(got, got.fileId, digest)) {
    var bytes = DriveApp.getFileById(got.fileId).getBlob().getBytes();
    if (digest && photoDigest_(bytes) !== digest) return { status: 'busy' };
    got.request.photo_b64 = 'data:image/jpeg;base64,' + Utilities.base64Encode(bytes);
  } else {
    // FaceReg may already have created the person before this file disappeared.
    got.request.photo_missing = true;
  }
  delete got.request.photoDigest;
  delete got.request.answers; // FaceReg needs only the face and name.
  delete got.fileId;
  delete got.folderId;
  return got;
}

function finishSignup_(payload) {
  var finalState = payload.state;
  var clean = finalState === 'synced' ? cleanAlias_(payload.alias) : '';
  if (['synced', 'photo', 'retryUpload', 'alias', 'consent'].indexOf(finalState) === -1
      || !SIGNUP_RECEIPT.test(payload.receipt || '') || !SIGNUP_CLAIM.test(payload.claim || '')
      || (finalState === 'synced' && (!clean || !SIGNUP_ALIAS.test(clean)))) return { status: 'invalid' };
  return signupLocked_(function (store, rows) {
    var index = rows.findIndex(function (row) { return row[0] === payload.receipt; });
    if (index < 0 || rows[index][5] !== payload.claim) return { status: 'stale' };
    var row = rows[index];
    if (row[4] === 'queued') {
      var result = finalState === 'synced' ? JSON.stringify(clean) : '';
      store.sheet.getRange(index + 2, 5, 1, 4).setValues([[finalState, payload.claim, '', result]]);
      // A retry must see the terminal result even if cleanup is interrupted.
      SpreadsheetApp.flush();
    }
    if (row[3]) purgeSignupPhoto_(store, row, index);
    return { status: 'acknowledged' };
  });
}

var DUPLICATE_ALERT_LEASE = 'FACE_DUPLICATE_ALERT_LEASE';
// Outlast the Apps Script execution limit, including Workspace accounts with 30 minutes.
var DUPLICATE_ALERT_LEASE_MS = 31 * 60 * 1000;

function takeDuplicateAlertLease_(props) {
  var lock = LockService.getScriptLock();
  if (!lock.tryLock(0)) return '';
  try {
    var now = Date.now();
    var current = props.getProperty(DUPLICATE_ALERT_LEASE);
    if (current && Number(current.split(':', 1)[0]) > now) return '';
    var lease = (now + DUPLICATE_ALERT_LEASE_MS) + ':' + Utilities.getUuid();
    props.setProperty(DUPLICATE_ALERT_LEASE, lease);
    return lease;
  } finally {
    lock.releaseLock();
  }
}

function releaseDuplicateAlertLease_(props, lease) {
  var lock = LockService.getScriptLock();
  if (!lock.tryLock(8000)) return; // Recover by expiry if the signup lock is busy.
  try {
    if (props.getProperty(DUPLICATE_ALERT_LEASE) === lease) props.deleteProperty(DUPLICATE_ALERT_LEASE);
  } finally {
    lock.releaseLock();
  }
}

function appendDuplicateAlerts_(payload) {
  var alerts = payload.alerts;
  if (!Array.isArray(alerts) || !alerts.length || alerts.length > 20 || !alerts.every(function (alert) {
    return alert && typeof alert.id === 'string' && /^[a-f0-9]{32}$/.test(alert.id) &&
      typeof alert.created_at === 'string' &&
      /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{6})?\+00:00$/.test(alert.created_at);
  })) return { status: 'invalid' };

  var store = signupStore_();
  requirePrivateStore_(store);
  var props = PropertiesService.getScriptProperties();
  var lease = takeDuplicateAlertLease_(props);
  if (!lease) return { status: 'busy' };
  try {
    var tab = store.book.getSheetByName(DUPLICATE_ALERT_TAB) || store.book.insertSheet(DUPLICATE_ALERT_TAB);
    if (tab.getLastRow() === 0) {
      tab.appendRow(['Alert ID', 'Enrolled at (UTC)', 'Event']);
      tab.setFrozenRows(1);
    }
    var count = tab.getLastRow() - 1;
    var existing = new Set(count ? tab.getRange(2, 1, count, 1).getValues().map(function (row) {
      return String(row[0]);
    }) : []);
    var rows = [];
    alerts.forEach(function (alert) {
      if (!existing.has(alert.id)) {
        rows.push([alert.id, alert.created_at, 'Possible duplicate enrollment']);
        existing.add(alert.id);
      }
    });
    if (rows.length) {
      var last = tab.getLastRow();
      if (last + rows.length > tab.getMaxRows()) {
        tab.insertRowsAfter(tab.getMaxRows(), last + rows.length - tab.getMaxRows());
      }
      tab.getRange(last + 1, 1, rows.length, 3).setNumberFormat('@').setValues(rows);
    }
  } finally {
    // Keep the lease on an uncertain flush; a retry will dedupe after expiry.
    SpreadsheetApp.flush();
    releaseDuplicateAlertLease_(props, lease);
  }
  return { status: 'saved', ids: alerts.map(function (alert) { return alert.id; }) };
}

function doPost(e) {
  try {
    var raw = e && e.postData && e.postData.contents;
    if (typeof raw !== 'string' || raw.length > SIGNUP_BACKUP_MAX_CHARS) return signupJson_({ status: 'invalid' });
    var payload = JSON.parse(raw);
    // The MICE PC's backup copy has no action and its own secret (enroll_backup_script.gs).
    if (payload && !payload.action && typeof backupPost_ === 'function') return backupPost_(payload);
    if (raw.length > 262144) return signupJson_({ status: 'invalid' });
    var secret = PropertiesService.getScriptProperties().getProperty('SYNC_SECRET') || '';
    if (!sameSecret_(payload && payload.secret, secret)) return signupJson_({ status: 'denied' });
    if (payload.action === 'syncAliases') return signupJson_(syncAliases_(payload));
    if (payload.action === 'duplicateAlerts' && raw.length <= 4096) return signupJson_(appendDuplicateAlerts_(payload));
    if (raw.length > 1024) return signupJson_({ status: 'invalid' });
    if (payload.action === 'claim') return signupJson_(claimSignup_());
    if (payload.action === 'finish') return signupJson_(finishSignup_(payload));
    return signupJson_({ status: 'invalid' });
  } catch (_) {
    return signupJson_({ status: 'busy' });
  }
}

function signupJson_(body) {
  return ContentService.createTextOutput(JSON.stringify(body)).setMimeType(ContentService.MimeType.JSON);
}
