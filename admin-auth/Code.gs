const SHEET_ID = '1JGIBmQpX9rauJZipAf81g2AkwxhWP2wpQBzkUtwLQck';
const USERS_SHEET_NAME = 'Dashboard_Users';
const USER_HEADERS = ['Username', 'Salt', 'Hash', 'Role', 'Active', 'SessionVersion', 'CreatedAt', 'LastLogin', 'Notes'];
const DASH_ROLES = ['admin', 'coordinator'];
const SESSION_TTL_SEC = 6 * 60 * 60;
const MAX_FAILED_LOGINS = 5;
const LOCKOUT_SEC = 15 * 60;
const HASH_ROUNDS = 1000;
const SESS_PREFIX = 'osagie_sess_';
const FAIL_PREFIX = 'osagie_fail_';
const SCHOLAR_USER_ID = 'ia0zhwMAAAAJ';
const SCHOLAR_PROP_KEY = 'SCHOLAR_METRICS';
const SCHOLAR_FALLBACK = {
  citations: 126,
  hIndex: 6,
  i10Index: 4,
  byYear: [
    { year: 2013, count: 1 }, { year: 2014, count: 1 }, { year: 2015, count: 2 },
    { year: 2016, count: 2 }, { year: 2017, count: 2 }, { year: 2018, count: 4 },
    { year: 2019, count: 3 }, { year: 2020, count: 5 }, { year: 2021, count: 6 },
    { year: 2022, count: 15 }, { year: 2023, count: 11 }, { year: 2024, count: 14 },
    { year: 2025, count: 27 }, { year: 2026, count: 30 },
  ],
};
const ERR_SESSION = { success: false, error: 'SESSION_INVALID', message: 'Your session has expired. Please sign in again.' };
const ERR_FORBIDDEN = { success: false, error: 'FORBIDDEN', message: 'You do not have access to this resource.' };

const CMS_TABS = [
  'Announcements', 'Software_Tools', 'Courses', 'Tutorial_Videos', 'Publications', 'Gallery', 'Training', 'Admin_Apps',
  'Site_Content', 'About_Qualifications', 'About_Interests', 'About_Associations', 'Services',
];
const CMS_HEADERS = {
  Announcements: ['Id', 'Date', 'Title', 'Content', 'Category', 'Notes', 'Active'],
  Software_Tools: ['Id', 'Title', 'Content', 'Image', 'Notes', 'URL', 'Active'],
  Courses: ['Id', 'Code', 'Title', 'URL', 'Active'],
  Tutorial_Videos: ['Id', 'Title', 'URL', 'Active'],
  Publications: ['Id', 'Year', 'Authors', 'Title', 'Journal', 'Category', 'Abstract', 'URL', 'DOI', 'Active'],
  Gallery: ['Id', 'Title', 'Content', 'Category', 'Notes', 'URL', 'Active'],
  Training: ['Id', 'Title', 'Content', 'Notes', 'Active'],
  Admin_Apps: ['Id', 'Title', 'Content', 'Notes', 'URL', 'Active'],
  Site_Content: ['Id', 'Page', 'Section', 'Label', 'Value', 'Active', 'Order'],
  About_Qualifications: ['Id', 'Degree', 'Field', 'Institution', 'Year', 'Active'],
  About_Interests: ['Id', 'Title', 'Description', 'Active'],
  About_Associations: ['Id', 'Title', 'Active'],
  Services: ['Id', 'Icon', 'Title', 'Content', 'Notes', 'Active'],
};
const ERR_INVALID_TAB = { success: false, message: 'Invalid CMS tab.' };
const ERR_ITEM_NOT_FOUND = { success: false, message: 'Item not found.' };
const VISITS_SHEET_NAME = 'Site_Visits';
const VISITS_HEADERS = ['Date', 'Visits'];
const REQUESTS_SHEET_NAME = 'Service_Requests';
const REQUEST_HEADERS = ['Id', 'Date', 'Type', 'Name', 'Email', 'Phone', 'Service', 'Details', 'Status'];
const REQUEST_TYPES = ['Service', 'Training', 'Interest', 'General'];
const REQUEST_STATUSES = ['New', 'In progress', 'Done'];
const REQUEST_ALERT_FALLBACK_EMAIL = 'abel.osagie@uniabuja.edu.ng';

function doGet() {
  return output_({ success: true, service: 'osagie-admin-auth' });
}

function doPost(e) {
  try {
    const body = JSON.parse((e && e.postData && e.postData.contents) || '{}');
    const action = String(body.action || '');
    switch (action) {
      case 'authenticate': return output_(authenticateUser(body.username, body.password));
      case 'validateSession': return output_(validateSession(body.token));
      case 'logout': return output_(logoutSession(body.token));
      case 'changePassword': return output_(changeOwnPassword(body.token, body.currentPassword, body.newPassword));
      case 'listUsers': return output_(listUsers(body.token));
      case 'addUser': return output_(addUser(body.token, body));
      case 'setUserActive': return output_(setUserActive(body.token, body.username, body.active));
      case 'resetUserPassword': return output_(resetUserPassword(body.token, body.username, body.newPassword));
      case 'revokeUserSessions': return output_(revokeUserSessions(body.token, body.username));
      case 'cmsList': return output_(cmsList(body.tab));
      case 'scholarMetrics': return output_(scholarMetrics());
      case 'scholarRefresh': return output_(scholarRefresh());
      case 'cmsAdd': return output_(cmsAdd(body.token, body.tab, body.item));
      case 'cmsUpdate': return output_(cmsUpdate(body.token, body.tab, body.id, body.updates));
      case 'cmsDelete': return output_(cmsDelete(body.token, body.tab, body.id));
      case 'cmsReorder': return output_(cmsReorder(body.token, body.tab, body.orderedIds));
      case 'trackVisit': return output_(trackVisit(body.token));
      case 'getVisitStats': return output_(getVisitStats(body.token));
      case 'submitRequest': return output_(submitRequest(body));
      case 'listRequests': return output_(listRequests(body.token));
      case 'updateRequestStatus': return output_(updateRequestStatus(body.token, body.id, body.status));
      default: return output_({ success: false, message: 'Unknown action.' });
    }
  } catch (err) {
    return output_({ success: false, message: 'Request could not be processed.' });
  }
}

function output_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

function spreadsheet_() {
  return SpreadsheetApp.openById(SHEET_ID);
}

function usersSheet_() {
  const ss = spreadsheet_();
  let sh = ss.getSheetByName(USERS_SHEET_NAME);
  if (!sh) {
    sh = ss.insertSheet(USERS_SHEET_NAME);
    sh.appendRow(USER_HEADERS);
    sh.getRange(1, 1, 1, USER_HEADERS.length).setFontWeight('bold').setBackground('#e3dfaf');
    sh.setFrozenRows(1);
    sh.getRange(2, 1, sh.getMaxRows() - 1, 3).setNumberFormat('@');
  }
  return sh;
}

function normUsername_(u) {
  return String(u || '').trim().toLowerCase();
}

function dashReadUsers_() {
  const sh = usersSheet_();
  const last = sh.getLastRow();
  if (last < 2) return [];
  const vals = sh.getRange(2, 1, last - 1, USER_HEADERS.length).getValues();
  return vals.map(function (r, i) {
    return {
      row: i + 2,
      username: normUsername_(r[0]),
      salt: String(r[1]),
      hash: String(r[2]),
      role: String(r[3]).trim().toLowerCase(),
      active: r[4] === true || String(r[4]).trim().toLowerCase() === 'yes',
      ver: parseInt(r[5], 10) || 1,
      createdAt: String(r[6] || ''),
      lastLogin: String(r[7] || ''),
      notes: String(r[8] || '')
    };
  }).filter(function (u) { return u.username; });
}

function dashFindUser_(username) {
  const needle = normUsername_(username);
  const users = dashReadUsers_();
  for (let i = 0; i < users.length; i++) if (users[i].username === needle) return users[i];
  return null;
}

function dashHash_(password, salt) {
  const saltBytes = Utilities.newBlob(String(salt)).getBytes();
  let cur = Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, Utilities.newBlob(String(password) + salt).getBytes());
  for (let i = 0; i < HASH_ROUNDS; i++) {
    cur = Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, cur.concat(saltBytes));
  }
  return Utilities.base64Encode(cur);
}

function dashSafeEq_(a, b) {
  a = String(a); b = String(b);
  if (a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

function dashNewSalt_() {
  return Utilities.getUuid().replace(/-/g, '');
}

function dashStamp_() {
  return Utilities.formatDate(new Date(), Session.getScriptTimeZone(), 'yyyy-MM-dd HH:mm:ss');
}

function dashCreateUser_(username, password, role, notes) {
  username = normUsername_(username);
  if (!/^[a-z0-9._-]{3,40}$/.test(username)) throw new Error('Username must be 3-40 characters (letters, numbers, dot, underscore, hyphen).');
  if (String(password || '').length < 8) throw new Error('Password must be at least 8 characters.');
  if (DASH_ROLES.indexOf(role) < 0) throw new Error('Invalid role.');
  if (dashFindUser_(username)) throw new Error('A user with this username already exists.');
  const salt = dashNewSalt_();
  const sh = usersSheet_();
  const r = sh.getLastRow() + 1;
  sh.getRange(r, 1, 1, 3).setNumberFormat('@');
  sh.getRange(r, 1, 1, USER_HEADERS.length).setValues([[
    username, salt, dashHash_(password, salt), role, 'yes', 1, dashStamp_(), '', String(notes || '').slice(0, 200)
  ]]);
}

function setupFirstAdmin() {
  const ss = spreadsheet_();
  const sh = ss.getSheets()[0];
  const rows = sh.getRange(1, 1, Math.max(sh.getLastRow(), 1), Math.max(sh.getLastColumn(), 2)).getValues();
  let legacyUser = '';
  let legacyPass = '';
  let legacyUserRow = -1;
  let legacyPassRow = -1;
  for (let i = 0; i < rows.length; i++) {
    const key = String(rows[i][0] || '').trim().toLowerCase();
    const val = String(rows[i][1] || '').trim();
    if (/^u?ername$|^user$/.test(key) && val) { legacyUser = val; legacyUserRow = i + 1; }
    if (key === 'password' && val) { legacyPass = val; legacyPassRow = i + 1; }
  }
  if (!legacyUser || !legacyPass) throw new Error('Could not find the existing Uername/Password cells on the first sheet.');
  if (dashFindUser_(legacyUser)) throw new Error('Admin already exists in ' + USERS_SHEET_NAME + '.');
  dashCreateUser_(legacyUser, legacyPass, 'admin', 'Initial administrator (migrated from legacy credentials)');
  if (legacyUserRow > 0) sh.getRange(legacyUserRow, 2).clearContent();
  if (legacyPassRow > 0) sh.getRange(legacyPassRow, 2).clearContent();
  Logger.log('Admin created: ' + normUsername_(legacyUser) + '. Legacy plaintext cells cleared. Restrict Sheet sharing to yourself only.');
}

function authenticateUser(username, password) {
  try {
    username = normUsername_(username);
    password = String(password || '');
    if (!username || !password) return { success: false, message: 'Username and password are required.' };

    const cache = CacheService.getScriptCache();
    const failKey = FAIL_PREFIX + username;
    const fails = parseInt(cache.get(failKey) || '0', 10);
    if (fails >= MAX_FAILED_LOGINS) {
      return { success: false, message: 'Too many failed attempts. Please try again in 15 minutes.' };
    }

    const user = dashFindUser_(username);
    let ok = false;
    if (user) {
      ok = user.active && dashSafeEq_(dashHash_(password, user.salt), user.hash);
    } else {
      dashHash_(password, 'dummy-salt');
    }
    if (!ok) {
      cache.put(failKey, String(fails + 1), LOCKOUT_SEC);
      return { success: false, message: 'Invalid username or password.' };
    }
    cache.remove(failKey);

    const token = (Utilities.getUuid() + Utilities.getUuid()).replace(/-/g, '');
    cache.put(SESS_PREFIX + token, JSON.stringify({ username: user.username, role: user.role, ver: user.ver }), SESSION_TTL_SEC);
    usersSheet_().getRange(user.row, 8).setValue(dashStamp_());
    return { success: true, token: token, username: user.username, role: user.role };
  } catch (err) {
    Logger.log('authenticateUser error: ' + err);
    return { success: false, message: 'Sign-in is temporarily unavailable.' };
  }
}

function dashSession_(token) {
  if (!token) return null;
  const raw = CacheService.getScriptCache().get(SESS_PREFIX + token);
  if (!raw) return null;
  let s;
  try { s = JSON.parse(raw); } catch (err) { return null; }
  if (!s || !s.username) return null;
  const u = dashFindUser_(s.username);
  if (!u || !u.active || u.ver !== s.ver || u.role !== s.role) return null;
  return s;
}

function dashAuth_(token, roles) {
  const s = dashSession_(token);
  if (!s) return { error: ERR_SESSION };
  if (roles && roles.indexOf(s.role) < 0) return { error: ERR_FORBIDDEN };
  return { session: s };
}

function validateSession(token) {
  const a = dashAuth_(token);
  if (a.error) return a.error;
  return { success: true, username: a.session.username, role: a.session.role };
}

function logoutSession(token) {
  if (token) CacheService.getScriptCache().remove(SESS_PREFIX + token);
  return { success: true };
}

function changeOwnPassword(token, currentPw, newPw) {
  const a = dashAuth_(token);
  if (a.error) return a.error;
  const u = dashFindUser_(a.session.username);
  if (!dashSafeEq_(dashHash_(currentPw || '', u.salt), u.hash)) return { success: false, message: 'Current password is incorrect.' };
  if (String(newPw || '').length < 8) return { success: false, message: 'New password must be at least 8 characters.' };
  const salt = dashNewSalt_();
  const sh = usersSheet_();
  sh.getRange(u.row, 2, 1, 2).setNumberFormat('@').setValues([[salt, dashHash_(newPw, salt)]]);
  sh.getRange(u.row, 6).setValue(u.ver + 1);
  CacheService.getScriptCache().remove(FAIL_PREFIX + u.username);
  return { success: true, message: 'Password updated. Please sign in again.' };
}

function listUsers(token) {
  const a = dashAuth_(token, ['admin']);
  if (a.error) return a.error;
  return {
    success: true,
    users: dashReadUsers_().map(function (u) {
      return {
        username: u.username,
        role: u.role,
        active: u.active ? 'yes' : 'no',
        createdAt: u.createdAt,
        lastLogin: u.lastLogin,
        notes: u.notes
      };
    })
  };
}

function addUser(token, p) {
  const a = dashAuth_(token, ['admin']);
  if (a.error) return a.error;
  try {
    p = p || {};
    dashCreateUser_(p.username, p.password, String(p.role || '').toLowerCase(), String(p.notes || '').slice(0, 200));
    return { success: true, message: 'User created.' };
  } catch (e) {
    return { success: false, message: e.message };
  }
}

function dashAdminCount_() {
  return dashReadUsers_().filter(function (u) { return u.role === 'admin' && u.active; }).length;
}

function setUserActive(token, username, active) {
  const a = dashAuth_(token, ['admin']);
  if (a.error) return a.error;
  const u = dashFindUser_(username);
  if (!u) return { success: false, message: 'User not found.' };
  if (!active && u.role === 'admin' && dashAdminCount_() <= 1) return { success: false, message: 'You cannot deactivate the last administrator.' };
  const sh = usersSheet_();
  sh.getRange(u.row, 5).setValue(active ? 'yes' : 'no');
  sh.getRange(u.row, 6).setValue(u.ver + 1);
  return { success: true, message: active ? 'User activated.' : 'User deactivated.' };
}

function resetUserPassword(token, username, newPw) {
  const a = dashAuth_(token, ['admin']);
  if (a.error) return a.error;
  const u = dashFindUser_(username);
  if (!u) return { success: false, message: 'User not found.' };
  if (String(newPw || '').length < 8) return { success: false, message: 'Password must be at least 8 characters.' };
  const salt = dashNewSalt_();
  const sh = usersSheet_();
  sh.getRange(u.row, 2, 1, 2).setNumberFormat('@').setValues([[salt, dashHash_(newPw, salt)]]);
  sh.getRange(u.row, 6).setValue(u.ver + 1);
  CacheService.getScriptCache().remove(FAIL_PREFIX + u.username);
  return { success: true, message: 'Password reset; sessions revoked.' };
}

function revokeUserSessions(token, username) {
  const a = dashAuth_(token, ['admin']);
  if (a.error) return a.error;
  const u = dashFindUser_(username);
  if (!u) return { success: false, message: 'User not found.' };
  usersSheet_().getRange(u.row, 6).setValue(u.ver + 1);
  return { success: true, message: 'All sessions revoked.' };
}

function cmsSheet_(tab) {
  if (CMS_TABS.indexOf(tab) < 0) return null;
  const ss = spreadsheet_();
  let sh = ss.getSheetByName(tab);
  if (!sh) {
    sh = ss.insertSheet(tab);
    sh.appendRow(CMS_HEADERS[tab]);
    sh.getRange(1, 1, 1, CMS_HEADERS[tab].length).setFontWeight('bold').setBackground('#e3dfaf');
    sh.setFrozenRows(1);
    sh.getRange(2, 1, sh.getMaxRows() - 1, 1).setNumberFormat('@');
  } else {
    cmsEnsureHeaders_(sh, tab);
  }
  return sh;
}

function cmsEnsureHeaders_(sh, tab) {
  var expected = CMS_HEADERS[tab];
  var lastCol = sh.getMaxColumns();
  if (lastCol < 1) lastCol = 1;
  var existing = sh.getRange(1, 1, 1, lastCol).getValues()[0].map(String).map(function (s) { return s.trim(); });
  var match = true;
  if (existing.length !== expected.length) match = false;
  else {
    for (var i = 0; i < expected.length; i++) {
      if (existing[i] !== expected[i]) { match = false; break; }
    }
  }
  if (!match) {
    sh.getRange(1, 1, 1, expected.length).setValues([expected]);
    sh.getRange(1, 1, 1, expected.length).setFontWeight('bold').setBackground('#e3dfaf');
    var extra = lastCol - expected.length;
    if (extra > 0) {
      sh.getRange(1, expected.length + 1, 1, extra).clearContent();
    }
  }
}

function cmsReadRows_(tab) {
  const sh = cmsSheet_(tab);
  if (!sh) return { headers: [], rows: [] };
  const last = sh.getLastRow();
  if (last < 2) return { headers: CMS_HEADERS[tab], rows: [] };
  const colCount = sh.getMaxColumns();
  const headers = sh.getRange(1, 1, 1, colCount).getValues()[0].map(String).map(function (s) { return s.trim(); }).filter(function (h) { return h; });
  if (headers.length === 0) {
    sh.getRange(1, 1, 1, CMS_HEADERS[tab].length).setValues([CMS_HEADERS[tab]]);
    headers = CMS_HEADERS[tab];
    colCount = CMS_HEADERS[tab].length;
  }
  const vals = sh.getRange(2, 1, last - 1, colCount).getValues();
  const rows = vals.map(function (r, i) {
    var obj = { row: i + 2 };
    for (var j = 0; j < headers.length; j++) obj[headers[j]] = r[j];
    return obj;
  }).filter(function (r) { 
    for (var k in r) {
      if (k !== 'row' && String(r[k] || '').trim() !== '') return true;
    }
    return false;
  });
  return { headers: headers, rows: rows };
}

function cmsNewId_() {
  return (Utilities.getUuid() + Utilities.getUuid()).replace(/-/g, '');
}

function cmsStamp_() {
  return Utilities.formatDate(new Date(), Session.getScriptTimeZone(), 'yyyy-MM-dd HH:mm:ss');
}

function scholarMetric_(html, label) {
  const re = new RegExp(label + '<\\/a>[\\s\\S]*?<td class="gsc_rsb_std">(\\d+)', 'i');
  const m = html.match(re);
  return m ? parseInt(m[1], 10) : null;
}

function scholarParse_(html) {
  const citations = scholarMetric_(html, 'Citations');
  const hIndex = scholarMetric_(html, 'h-index');
  const i10Index = scholarMetric_(html, 'i10-index');
  const yearMap = {};
  const yearRe = /class="gsc_g_t" style="right:(\d+)px">(\d{4})<\/span>/g;
  let m;
  while ((m = yearRe.exec(html)) !== null) yearMap[String(parseInt(m[1], 10) - 5)] = parseInt(m[2], 10);
  const byYear = [];
  const barRe = /class="gsc_g_a" style="right:(\d+)px;[^"]*"><span class="gsc_g_al">(\d+)<\/span>/g;
  while ((m = barRe.exec(html)) !== null) {
    const year = yearMap[String(parseInt(m[1], 10))];
    if (year) byYear.push({ year: year, count: parseInt(m[2], 10) });
  }
  byYear.sort(function (a, b) { return a.year - b.year; });
  if (citations === null || hIndex === null || byYear.length === 0) return null;
  return { citations: citations, hIndex: hIndex, i10Index: i10Index, byYear: byYear };
}

function scholarRefresh() {
  try {
    const url = 'https://scholar.google.com/citations?user=' + SCHOLAR_USER_ID + '&hl=en&authuser=1';
    const res = UrlFetchApp.fetch(url, {
      muteHttpExceptions: true,
      followRedirects: true,
      headers: { 'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36' },
    });
    const code = res.getResponseCode();
    const html = res.getContentText();
    if (code !== 200) return { success: false, message: 'Google Scholar returned HTTP ' + code, snippet: html.slice(0, 300) };
    const parsed = scholarParse_(html);
    if (!parsed) {
      return {
        success: false,
        message: 'Could not parse Google Scholar profile.',
        metrics: { citations: scholarMetric_(html, 'Citations'), hIndex: scholarMetric_(html, 'h-index') },
        years: (html.match(/gsc_g_t/g) || []).length,
        bars: (html.match(/gsc_g_a/g) || []).length,
        snippet: html.slice(0, 300),
      };
    }
    PropertiesService.getScriptProperties().setProperty(SCHOLAR_PROP_KEY, JSON.stringify(parsed));
    return { success: true, data: parsed };
  } catch (e) {
    return { success: false, message: e.message };
  }
}

function scholarMetrics() {
  try {
    const raw = PropertiesService.getScriptProperties().getProperty(SCHOLAR_PROP_KEY);
    if (raw) {
      const data = JSON.parse(raw);
      if (data && Array.isArray(data.byYear) && data.byYear.length > 0) {
        return { success: true, data: data, source: 'scholar' };
      }
    }
  } catch (e) {}
  return { success: true, data: SCHOLAR_FALLBACK, source: 'fallback' };
}

function setupScholarTrigger() {
  const triggers = ScriptApp.getProjectTriggers();
  for (let i = 0; i < triggers.length; i++) {
    if (triggers[i].getHandlerFunction() === 'scholarRefresh') ScriptApp.deleteTrigger(triggers[i]);
  }
  ScriptApp.newTrigger('scholarRefresh').timeBased().everyDays(1).create();
  return scholarRefresh();
}

function cmsList(tab) {
  if (CMS_TABS.indexOf(tab) < 0) return ERR_INVALID_TAB;
  var data = cmsReadRows_(tab);
  var items = data.rows.map(function (r) {
    var item = {};
    for (var k in r) {
      if (k !== 'row') item[k] = r[k];
    }
    return item;
  });
  items.sort(function (a, b) {
    if (tab === 'Publications') {
      var ay = parseInt(a.Year, 10) || 0;
      var by = parseInt(b.Year, 10) || 0;
      return by - ay;
    }
    return (parseInt(a.Id, 10) || 0) - (parseInt(b.Id, 10) || 0);
  });
  return { success: true, tab: tab, items: items };
}

function cmsAdd(token, tab, item) {
  const a = dashAuth_(token, ['admin']);
  if (a.error) return a.error;
  if (CMS_TABS.indexOf(tab) < 0) return ERR_INVALID_TAB;
  try {
    item = item || {};
    var sh = cmsSheet_(tab);
    var data = cmsReadRows_(tab);
    var headers = data.headers;
    var maxId = 0;
    for (var m = 0; m < data.rows.length; m++) {
      var n = parseInt(data.rows[m].Id, 10) || 0;
      if (n > maxId) maxId = n;
    }
    var nextId = maxId + 1;
    var active = 'yes';
    if (item.active !== undefined && item.active !== null) active = item.active ? 'yes' : 'no';
    else if (item.Active !== undefined && item.Active !== null) {
      active = (item.Active === true || item.Active === 'yes' || item.Active === 'true' || item.Active === 1) ? 'yes' : 'no';
    }
    var values = {};
    for (var i = 0; i < headers.length; i++) {
      var h = headers[i];
      if (h === 'Id') values[h] = nextId;
      else if (h === 'Active') values[h] = active;
      else values[h] = String(item[h] !== undefined ? item[h] : '');
    }
    var row = sh.getLastRow() + 1;
    var rowValues = headers.map(function (h) { return values[h]; });
    sh.getRange(row, 1, 1, headers.length).setValues([rowValues]);
    return { success: true, message: 'Item added.', id: nextId };
  } catch (e) {
    return { success: false, message: e.message };
  }
}

function cmsUpdate(token, tab, id, updates) {
  const a = dashAuth_(token, ['admin']);
  if (a.error) return a.error;
  if (CMS_TABS.indexOf(tab) < 0) return ERR_INVALID_TAB;
  if (!id) return { success: false, message: 'Item id is required.' };
  try {
    var sh = cmsSheet_(tab);
    var data = cmsReadRows_(tab);
    var headers = data.headers;
    var idCol = headers.indexOf('Id');
    var activeCol = headers.indexOf('Active');
    var target = null;
    for (var i = 0; i < data.rows.length; i++) {
      if (String(data.rows[i].Id) === String(id)) { target = data.rows[i]; break; }
    }
    if (!target) return ERR_ITEM_NOT_FOUND;
    var row = target.row;
    var updatesObj = updates || {};
    for (var h in updatesObj) {
      var colIdx = headers.indexOf(h);
      if (colIdx < 0) continue;
      var val = updatesObj[h];
      if (h === 'Active') val = (val === true || val === 'yes' || val === 'true' || val === 1) ? 'yes' : 'no';
      else val = String(val);
      sh.getRange(row, colIdx + 1).setValue(val);
    }
    return { success: true, message: 'Item updated.' };
  } catch (e) {
    return { success: false, message: e.message };
  }
}

function cmsDelete(token, tab, id) {
  const a = dashAuth_(token, ['admin']);
  if (a.error) return a.error;
  if (CMS_TABS.indexOf(tab) < 0) return ERR_INVALID_TAB;
  if (!id) return { success: false, message: 'Item id is required.' };
  try {
    var sh = cmsSheet_(tab);
    var data = cmsReadRows_(tab);
    var target = null;
    for (var i = 0; i < data.rows.length; i++) {
      if (String(data.rows[i].Id) === String(id)) { target = data.rows[i]; break; }
    }
    if (!target) return ERR_ITEM_NOT_FOUND;
    sh.deleteRow(target.row);
    return { success: true, message: 'Item deleted.' };
  } catch (e) {
    return { success: false, message: e.message };
  }
}

function visitsSheet_() {
  const ss = spreadsheet_();
  let sh = ss.getSheetByName(VISITS_SHEET_NAME);
  if (!sh) {
    sh = ss.insertSheet(VISITS_SHEET_NAME);
    sh.appendRow(VISITS_HEADERS);
    sh.getRange(1, 1, 1, VISITS_HEADERS.length).setFontWeight('bold').setBackground('#e3dfaf');
    sh.setFrozenRows(1);
    sh.getRange(2, 1, sh.getMaxRows() - 1, 1).setNumberFormat('@');
  }
  return sh;
}

function visitDate_(value) {
  if (value instanceof Date) return Utilities.formatDate(value, Session.getScriptTimeZone(), 'yyyy-MM-dd');
  return String(value || '').trim().slice(0, 10);
}

function trackVisit(token) {
  try {
    if (token && dashSession_(token)) return { success: true, skipped: true };
    const lock = LockService.getScriptLock();
    lock.waitLock(10000);
    try {
      const sh = visitsSheet_();
      const today = Utilities.formatDate(new Date(), Session.getScriptTimeZone(), 'yyyy-MM-dd');
      const last = sh.getLastRow();
      if (last >= 2) {
        const dates = sh.getRange(2, 1, last - 1, 1).getValues();
        for (let i = 0; i < dates.length; i++) {
          if (visitDate_(dates[i][0]) === today) {
            const cell = sh.getRange(i + 2, 2);
            cell.setValue((parseInt(cell.getValue(), 10) || 0) + 1);
            return { success: true };
          }
        }
      }
      sh.appendRow([today, 1]);
      return { success: true };
    } finally {
      lock.releaseLock();
    }
  } catch (e) {
    return { success: false, message: 'Visit was not counted.' };
  }
}

function getVisitStats(token) {
  const a = dashAuth_(token, ['admin']);
  if (a.error) return a.error;
  try {
    const sh = visitsSheet_();
    const last = sh.getLastRow();
    const tz = Session.getScriptTimeZone();
    const now = new Date();
    const todayStr = Utilities.formatDate(now, tz, 'yyyy-MM-dd');
    const weekStart = new Date(now.getTime() - 6 * 24 * 60 * 60 * 1000);
    const weekStr = Utilities.formatDate(weekStart, tz, 'yyyy-MM-dd');
    let total = 0;
    let today = 0;
    let week = 0;
    const days = [];
    if (last >= 2) {
      const vals = sh.getRange(2, 1, last - 1, 2).getValues();
      for (let i = 0; i < vals.length; i++) {
        const date = visitDate_(vals[i][0]);
        const visits = parseInt(vals[i][1], 10) || 0;
        if (!date || !visits) continue;
        total += visits;
        if (date === todayStr) today += visits;
        if (date >= weekStr && date <= todayStr) {
          week += visits;
          days.push({ date: date, visits: visits });
        }
      }
    }
    days.sort(function (x, y) { return x.date < y.date ? 1 : -1; });
    return { success: true, total: total, today: today, week: week, days: days };
  } catch (e) {
    return { success: false, message: 'Could not load visit stats.' };
  }
}

function cmsReorder(token, tab, orderedIds) {
  const a = dashAuth_(token, ['admin']);
  if (a.error) return a.error;
  if (CMS_TABS.indexOf(tab) < 0) return ERR_INVALID_TAB;
  if (!Array.isArray(orderedIds) || orderedIds.length === 0) return { success: false, message: 'orderedIds must be a non-empty array.' };
  try {
    var sh = cmsSheet_(tab);
    var data = cmsReadRows_(tab);
    var headers = data.headers;
    var idCol = headers.indexOf('Id');
    if (idCol < 0) return { success: false, message: 'Id column not found.' };
    var idToRow = {};
    for (var i = 0; i < data.rows.length; i++) {
      idToRow[String(data.rows[i].Id)] = data.rows[i].row;
    }
    var updates = [];
    for (var i = 0; i < orderedIds.length; i++) {
      var row = idToRow[String(orderedIds[i])];
      if (row) updates.push({ row: row, col: idCol + 1, value: i + 1 });
    }
    if (updates.length > 0) {
      updates.sort(function (x, y) { return x.row - y.row; });
      sh.getRange(updates[0].row, updates[0].col, updates.length, 1).setValues(updates.map(function (u) { return [u.value]; }));
    }
    return { success: true, message: 'Order updated.' };
  } catch (e) {
    return { success: false, message: e.message };
  }
}

function requestsSheet_() {
  const ss = spreadsheet_();
  let sh = ss.getSheetByName(REQUESTS_SHEET_NAME);
  if (!sh) {
    sh = ss.insertSheet(REQUESTS_SHEET_NAME);
    sh.appendRow(REQUEST_HEADERS);
    sh.getRange(1, 1, 1, REQUEST_HEADERS.length).setFontWeight('bold').setBackground('#e3dfaf');
    sh.setFrozenRows(1);
  } else {
    if (sh.getLastRow() === 0) {
      sh.appendRow(REQUEST_HEADERS);
      sh.getRange(1, 1, 1, REQUEST_HEADERS.length).setFontWeight('bold').setBackground('#e3dfaf');
    }
    sh.setFrozenRows(1);
  }
  return sh;
}

function cleanText_(value, maxLen) {
  return String(value === undefined || value === null ? '' : value).trim().slice(0, maxLen);
}

function submitRequest(p) {
  try {
    p = p || {};
    if (cleanText_(p.website, 200)) return { success: true, message: 'Request sent.' };
    const name = cleanText_(p.name, 120);
    const email = cleanText_(p.email, 160);
    const phone = cleanText_(p.phone, 40);
    const service = cleanText_(p.service, 160);
    const details = cleanText_(p.details, 2000);
    let type = cleanText_(p.type, 30);
    if (REQUEST_TYPES.indexOf(type) < 0) type = 'General';
    if (!name) return { success: false, message: 'Please enter your name.' };
    if (!email && !phone) return { success: false, message: 'Please enter your email or phone number.' };
    if (email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return { success: false, message: 'Please enter a valid email address.' };
    if (!details) return { success: false, message: 'Please enter details for your request.' };
    const lock = LockService.getScriptLock();
    lock.waitLock(10000);
    try {
      const sh = requestsSheet_();
      const last = sh.getLastRow();
      let nextId = 1;
      if (last >= 2) {
        const ids = sh.getRange(2, 1, last - 1, 1).getValues();
        let maxId = 0;
        for (let i = 0; i < ids.length; i++) {
          const n = parseInt(ids[i][0], 10) || 0;
          if (n > maxId) maxId = n;
        }
        nextId = maxId + 1;
      }
      const stamp = cmsStamp_();
      sh.appendRow([nextId, stamp, type, name, email, phone, service, details, 'New']);
      sendRequestEmails_({ id: nextId, date: stamp, type: type, name: name, email: email, phone: phone, service: service, details: details });
      return { success: true, message: 'Request sent.' };
    } finally {
      lock.releaseLock();
    }
  } catch (e) {
    return { success: false, message: 'Could not send your request. Please try again.' };
  }
}

function readRequests_() {
  const sh = requestsSheet_();
  const last = sh.getLastRow();
  if (last < 2) return [];
  const vals = sh.getRange(2, 1, last - 1, REQUEST_HEADERS.length).getValues();
  const requests = [];
  for (let i = 0; i < vals.length; i++) {
    const r = vals[i];
    if (!String(r[3] || '').trim() && !String(r[7] || '').trim()) continue;
    requests.push({
      row: i + 2,
      id: r[0],
      date: String(r[1] || ''),
      type: String(r[2] || 'General'),
      name: String(r[3] || ''),
      email: String(r[4] || ''),
      phone: String(r[5] || ''),
      service: String(r[6] || ''),
      details: String(r[7] || ''),
      status: String(r[8] || 'New'),
    });
  }
  return requests;
}

function listRequests(token) {
  const a = dashAuth_(token, ['admin']);
  if (a.error) return a.error;
  try {
    const requests = readRequests_().map(function (r) {
      return {
        id: r.id, date: r.date, type: r.type, name: r.name, email: r.email,
        phone: r.phone, service: r.service, details: r.details, status: r.status,
      };
    });
    requests.sort(function (x, y) { return (parseInt(y.id, 10) || 0) - (parseInt(x.id, 10) || 0); });
    return { success: true, requests: requests };
  } catch (e) {
    return { success: false, message: 'Could not load requests.' };
  }
}

function updateRequestStatus(token, id, status) {
  const a = dashAuth_(token, ['admin']);
  if (a.error) return a.error;
  if (!id) return { success: false, message: 'Request id is required.' };
  if (REQUEST_STATUSES.indexOf(status) < 0) return { success: false, message: 'Invalid status.' };
  try {
    const sh = requestsSheet_();
    const requests = readRequests_();
    for (let i = 0; i < requests.length; i++) {
      if (String(requests[i].id) === String(id)) {
        sh.getRange(requests[i].row, REQUEST_HEADERS.indexOf('Status') + 1).setValue(status);
        return { success: true, message: 'Status updated.' };
      }
    }
    return ERR_ITEM_NOT_FOUND;
  } catch (e) {
    return { success: false, message: e.message };
  }
}

function requestAlertEmail_() {
  try {
    const data = cmsReadRows_('Site_Content');
    for (let i = 0; i < data.rows.length; i++) {
      const r = data.rows[i];
      if (String(r.Page || '').trim().toLowerCase() === 'contact' &&
          String(r.Label || '').trim().toLowerCase() === 'email') {
        const val = String(r.Value || '').trim();
        if (val && /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(val)) return val;
      }
    }
  } catch (e) {}
  return REQUEST_ALERT_FALLBACK_EMAIL;
}

function sendRequestEmails_(req) {
  const alertEmail = requestAlertEmail_();
  try {
    const lines = [
      'You received a new website request.',
      '',
      'Type: ' + req.type,
      'Name: ' + req.name,
      'Email: ' + (req.email || '-'),
      'Phone: ' + (req.phone || '-'),
      'Service or topic: ' + (req.service || '-'),
      'Details:',
      req.details,
      '',
      'Date: ' + req.date,
      '',
      'See it in the Admin dashboard under Requests.',
    ];
    const options = {};
    if (req.email) options.replyTo = req.email;
    MailApp.sendEmail(alertEmail, 'New website request from ' + req.name, lines.join('\n'), options);
  } catch (e) {}
  if (req.email) {
    try {
      const reply = [
        'Hello ' + req.name + ',',
        '',
        'Thank you for your message. I received your request and will reply soon.',
        '',
        'Summary:',
        'Type: ' + req.type,
        req.service ? 'Service or topic: ' + req.service : '',
        '',
        'Dr. Abel U. Osagie',
        alertEmail,
      ].filter(function (line, idx, arr) { return !(line === '' && arr[idx - 1] === ''); }).join('\n');
      MailApp.sendEmail(req.email, 'Your request was received', reply, { name: 'Dr. Abel U. Osagie', replyTo: alertEmail });
    } catch (e) {}
  }
}
