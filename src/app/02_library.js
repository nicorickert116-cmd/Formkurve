/* ---------- exercise library ---------- */
const GROUPS = ['Brust', 'Rücken', 'Schultern', 'Bizeps', 'Trizeps', 'Beine', 'Po & Beinbeuger', 'Waden', 'Rumpf', 'Ganzkörper'];
const EQUIP = ['Langhantel', 'Kurzhantel', 'Kabel', 'Maschine', 'Körpergewicht', 'SZ-Stange', 'Kettlebell'];
const LEG_GROUPS = ['Beine', 'Po & Beinbeuger', 'Waden'];
/* Anzeige: „Rumpf“ heißt in der App „Bauch“ (gespeichert bleibt „Rumpf“, damit alte Daten passen) */
const gLabel = g => (g === 'Rumpf' ? 'Bauch' : g || '');
const GROUPS_UI = ['Brust', 'Rücken', 'Schultern', 'Rumpf', 'Bizeps', 'Trizeps', 'Beine', 'Po & Beinbeuger', 'Waden', 'Ganzkörper'];
/* Suchbegriffe je Muskelgruppe: „Bauch“, „Arme“, „Po“ … finden alle passenden Übungen */
const GROUP_SYN = { Brust: 'brust chest', 'Rücken': 'ruecken rucken lat back', Schultern: 'schulter schultern delts', Rumpf: 'bauch bauchmuskeln abs sixpack core rumpf',
  Bizeps: 'arme arm bizeps biceps', Trizeps: 'arme arm trizeps triceps', Beine: 'beine bein oberschenkel quads', 'Po & Beinbeuger': 'po gesaess gesass glutes beine beinbeuger hamstrings',
  Waden: 'waden beine', 'Ganzkörper': 'ganzkoerper ganzkorper fullbody' };
// id, name, group, equipment, sets, reps from, reps to, step kg, rest s, flags (b = barbell plates, k = bodyweight, s = Sekunden statt Wiederholungen)
const LIB_RAW = [
  ['bankdruecken', 'Bankdrücken', 'Brust', 'Langhantel', 4, 6, 10, 2.5, 150, 'b'],
  ['schraegbank_lh', 'Schrägbankdrücken', 'Brust', 'Langhantel', 3, 6, 10, 2.5, 150, 'b'],
  ['negativbank', 'Negativbankdrücken', 'Brust', 'Langhantel', 3, 6, 10, 2.5, 120, 'b'],
  ['bank_kh', 'Bankdrücken Kurzhantel', 'Brust', 'Kurzhantel', 3, 8, 12, 2, 120],
  ['schraeg_kh', 'Schrägbankdrücken Kurzhantel', 'Brust', 'Kurzhantel', 3, 8, 12, 2, 120],
  ['fliegende', 'Fliegende Kurzhantel', 'Brust', 'Kurzhantel', 3, 10, 15, 1, 75],
  ['cable_cross', 'Cable Crossover', 'Brust', 'Kabel', 3, 12, 15, 2.5, 60],
  ['butterfly', 'Butterfly', 'Brust', 'Maschine', 3, 10, 15, 2.5, 60],
  ['brustpresse', 'Brustpresse', 'Brust', 'Maschine', 3, 8, 12, 5, 90],
  ['liegestuetz', 'Liegestütze', 'Brust', 'Körpergewicht', 3, 10, 20, 2.5, 60, 'k'],
  ['dips', 'Dips', 'Brust', 'Körpergewicht', 3, 8, 12, 2.5, 90, 'k'],
  ['klimmzuege', 'Klimmzüge', 'Rücken', 'Körpergewicht', 4, 6, 10, 2.5, 150, 'k'],
  ['chinups', 'Klimmzüge im Untergriff', 'Rücken', 'Körpergewicht', 3, 6, 10, 2.5, 120, 'k'],
  ['rudern_hang', 'Rudern im Hang', 'Rücken', 'Körpergewicht', 3, 8, 15, 2.5, 90, 'k'],
  ['latziehen', 'Latziehen', 'Rücken', 'Kabel', 3, 8, 12, 5, 90],
  ['latziehen_eng', 'Latziehen eng', 'Rücken', 'Kabel', 3, 10, 12, 5, 90],
  ['lh_rudern', 'Langhantelrudern', 'Rücken', 'Langhantel', 3, 8, 12, 2.5, 120, 'b'],
  ['kh_rudern', 'Kurzhantelrudern einarmig', 'Rücken', 'Kurzhantel', 3, 8, 12, 2, 90],
  ['kabelrudern', 'Kabelrudern sitzend', 'Rücken', 'Kabel', 3, 10, 14, 5, 90],
  ['tbar', 'T-Bar-Rudern', 'Rücken', 'Maschine', 3, 8, 12, 2.5, 120],
  ['kreuzheben', 'Kreuzheben', 'Rücken', 'Langhantel', 3, 5, 8, 5, 180, 'b'],
  ['ueberzuege_kabel', 'Überzüge am Kabel', 'Rücken', 'Kabel', 3, 12, 15, 2.5, 60],
  ['hyperextensions', 'Hyperextensions', 'Rücken', 'Körpergewicht', 3, 12, 15, 2.5, 60, 'k'],
  ['shrugs', 'Shrugs Kurzhantel', 'Rücken', 'Kurzhantel', 3, 10, 15, 2, 60],
  ['ohp', 'Schulterdrücken stehend', 'Schultern', 'Langhantel', 3, 6, 10, 2.5, 150, 'b'],
  ['kh_schulter', 'Schulterdrücken Kurzhantel', 'Schultern', 'Kurzhantel', 3, 8, 12, 2, 120],
  ['schulter_maschine', 'Schulterdrücken Maschine', 'Schultern', 'Maschine', 3, 8, 12, 2.5, 90],
  ['arnold', 'Arnold Press', 'Schultern', 'Kurzhantel', 3, 8, 12, 2, 90],
  ['landmine', 'Landmine Press', 'Schultern', 'Langhantel', 3, 8, 12, 2.5, 90],
  ['seitheben', 'Seitheben', 'Schultern', 'Kurzhantel', 3, 12, 20, 1, 60],
  ['seitheben_kabel', 'Seitheben am Kabel', 'Schultern', 'Kabel', 3, 12, 20, 1, 60],
  ['frontheben', 'Frontheben', 'Schultern', 'Kurzhantel', 3, 10, 15, 1, 60],
  ['reverse_fly', 'Reverse Flys', 'Schultern', 'Kurzhantel', 3, 12, 20, 1, 60],
  ['reverse_butterfly', 'Reverse Butterfly', 'Schultern', 'Maschine', 3, 12, 15, 2.5, 60],
  ['face_pulls', 'Face Pulls', 'Schultern', 'Kabel', 3, 12, 20, 2.5, 60],
  ['aufrecht_rudern', 'Aufrechtes Rudern', 'Schultern', 'SZ-Stange', 3, 10, 12, 2.5, 75],
  ['lh_curls', 'Langhantelcurls', 'Bizeps', 'Langhantel', 3, 8, 12, 2.5, 75],
  ['sz_curls', 'SZ-Curls', 'Bizeps', 'SZ-Stange', 3, 8, 12, 2.5, 75],
  ['kh_curls', 'Kurzhantelcurls', 'Bizeps', 'Kurzhantel', 3, 8, 12, 1, 60],
  ['hammercurls', 'Hammercurls', 'Bizeps', 'Kurzhantel', 3, 10, 14, 2, 60],
  ['konzentration', 'Konzentrationscurls', 'Bizeps', 'Kurzhantel', 3, 10, 15, 1, 60],
  ['kabelcurls', 'Kabelcurls', 'Bizeps', 'Kabel', 3, 10, 15, 2.5, 60],
  ['scottcurls', 'Scottcurls', 'Bizeps', 'SZ-Stange', 3, 8, 12, 2.5, 75],
  ['pushdown', 'Trizepsdrücken am Kabel', 'Trizeps', 'Kabel', 3, 10, 15, 2.5, 60],
  ['ueberkopf_kabel', 'Trizepsdrücken über Kopf am Kabel', 'Trizeps', 'Kabel', 3, 10, 15, 2.5, 60],
  ['ueberkopf_kh', 'Trizepsdrücken über Kopf Kurzhantel', 'Trizeps', 'Kurzhantel', 3, 10, 12, 2, 60],
  ['french_press', 'French Press', 'Trizeps', 'SZ-Stange', 3, 8, 12, 2.5, 75],
  ['enges_bank', 'Enges Bankdrücken', 'Trizeps', 'Langhantel', 3, 6, 10, 2.5, 120, 'b'],
  ['kickbacks', 'Trizeps-Kickbacks', 'Trizeps', 'Kurzhantel', 3, 12, 15, 1, 60],
  ['bankdips', 'Bankdips', 'Trizeps', 'Körpergewicht', 3, 10, 15, 2.5, 60, 'k'],
  ['kniebeuge', 'Kniebeuge', 'Beine', 'Langhantel', 4, 5, 8, 2.5, 180, 'b'],
  ['frontkniebeuge', 'Frontkniebeuge', 'Beine', 'Langhantel', 3, 5, 8, 2.5, 180, 'b'],
  ['beinpresse', 'Beinpresse', 'Beine', 'Maschine', 3, 8, 12, 5, 120],
  ['hackenschmidt', 'Hackenschmidt-Kniebeuge', 'Beine', 'Maschine', 3, 8, 12, 5, 120],
  ['goblet', 'Goblet Squat', 'Beine', 'Kurzhantel', 3, 8, 12, 2, 90],
  ['ausfallschritte', 'Ausfallschritte', 'Beine', 'Kurzhantel', 3, 8, 12, 2, 90],
  ['bulgarian', 'Bulgarische Split-Kniebeuge', 'Beine', 'Kurzhantel', 3, 8, 12, 2, 90],
  ['stepups', 'Step-ups', 'Beine', 'Kurzhantel', 3, 8, 12, 2, 90],
  ['beinstrecker', 'Beinstrecker', 'Beine', 'Maschine', 3, 10, 15, 2.5, 60],
  ['rumaenisch', 'Rumänisches Kreuzheben', 'Po & Beinbeuger', 'Langhantel', 3, 8, 10, 2.5, 150, 'b'],
  ['rumaenisch_kh', 'Rumänisches Kreuzheben Kurzhantel', 'Po & Beinbeuger', 'Kurzhantel', 3, 10, 12, 2, 90],
  ['sumo', 'Sumo-Kreuzheben', 'Po & Beinbeuger', 'Langhantel', 3, 5, 8, 5, 180, 'b'],
  ['hip_thrust', 'Hip Thrust', 'Po & Beinbeuger', 'Langhantel', 3, 8, 12, 5, 120, 'b'],
  ['glute_bridge', 'Glute Bridge', 'Po & Beinbeuger', 'Körpergewicht', 3, 12, 20, 2.5, 60, 'k'],
  ['beinbeuger_liegend', 'Beinbeuger liegend', 'Po & Beinbeuger', 'Maschine', 3, 10, 15, 2.5, 60],
  ['beinbeuger_sitzend', 'Beinbeuger sitzend', 'Po & Beinbeuger', 'Maschine', 3, 10, 15, 2.5, 60],
  ['abduktoren', 'Abduktorenmaschine', 'Po & Beinbeuger', 'Maschine', 3, 12, 20, 2.5, 60],
  ['kb_swing', 'Kettlebell Swings', 'Po & Beinbeuger', 'Kettlebell', 3, 12, 20, 4, 60],
  ['waden_stehend', 'Wadenheben stehend', 'Waden', 'Maschine', 4, 10, 15, 5, 60],
  ['waden_sitzend', 'Wadenheben sitzend', 'Waden', 'Maschine', 3, 12, 20, 2.5, 60],
  ['waden_presse', 'Wadenheben an der Beinpresse', 'Waden', 'Maschine', 3, 12, 20, 5, 60],
  ['crunches', 'Crunches', 'Rumpf', 'Körpergewicht', 3, 12, 20, 2.5, 45, 'k'],
  ['kabelcrunch', 'Kabel-Crunches', 'Rumpf', 'Kabel', 3, 10, 15, 2.5, 60],
  ['beinheben', 'Beinheben hängend', 'Rumpf', 'Körpergewicht', 3, 8, 15, 2.5, 60, 'k'],
  ['ab_roller', 'Ab-Roller', 'Rumpf', 'Körpergewicht', 3, 8, 15, 2.5, 60, 'k'],
  ['russian_twist', 'Russian Twists', 'Rumpf', 'Körpergewicht', 3, 12, 20, 2.5, 45, 'k'],
  ['pallof', 'Pallof Press', 'Rumpf', 'Kabel', 3, 10, 15, 2.5, 45],
  ['plank', 'Unterarmstütz (Plank)', 'Rumpf', 'Körpergewicht', 3, 30, 60, 2.5, 60, 'ks'],
  ['seitstuetz', 'Seitstütz', 'Rumpf', 'Körpergewicht', 2, 20, 45, 2.5, 45, 'ks'],
  ['hollow_hold', 'Hollow Hold', 'Rumpf', 'Körpergewicht', 3, 20, 40, 2.5, 45, 'ks'],
  ['beinheben_liegend', 'Beinheben liegend', 'Rumpf', 'Körpergewicht', 3, 10, 20, 2.5, 45, 'k'],
  ['reverse_crunch', 'Reverse Crunches', 'Rumpf', 'Körpergewicht', 3, 10, 20, 2.5, 45, 'k'],
  ['fahrrad_crunch', 'Fahrrad-Crunches', 'Rumpf', 'Körpergewicht', 3, 16, 30, 2.5, 45, 'k'],
  ['knieheben_dip', 'Knieheben am Dip-Barren', 'Rumpf', 'Körpergewicht', 3, 10, 15, 2.5, 60, 'k'],
  ['mountain_climbers', 'Mountain Climbers', 'Rumpf', 'Körpergewicht', 3, 20, 40, 2.5, 45, 'k'],
  ['bauchmaschine', 'Bauchmaschine', 'Rumpf', 'Maschine', 3, 10, 15, 2.5, 60],
  ['holzhacker', 'Holzhacker am Kabel', 'Rumpf', 'Kabel', 3, 10, 15, 2.5, 45],
  ['power_clean', 'Umsetzen', 'Ganzkörper', 'Langhantel', 5, 3, 5, 2.5, 150, 'b'],
  ['thruster', 'Thruster', 'Ganzkörper', 'Langhantel', 3, 6, 10, 2.5, 120, 'b'],
  ['kb_clean_press', 'Kettlebell Clean & Press', 'Ganzkörper', 'Kettlebell', 3, 6, 10, 4, 90]
];
// Grundübungen: mehrgelenkig, viel Muskelmasse, brauchen längere Pausen
const COMPOUND = new Set(["bankdruecken", "schraegbank_lh", "negativbank", "bank_kh", "schraeg_kh", "brustpresse", "liegestuetz", "dips", "klimmzuege", "chinups", "rudern_hang", "latziehen", "latziehen_eng", "lh_rudern", "kh_rudern", "kabelrudern", "tbar", "kreuzheben", "ohp", "kh_schulter", "schulter_maschine", "arnold", "landmine", "enges_bank", "bankdips", "kniebeuge", "frontkniebeuge", "beinpresse", "hackenschmidt", "goblet", "ausfallschritte", "bulgarian", "stepups", "rumaenisch", "rumaenisch_kh", "sumo", "hip_thrust", "kb_swing", "power_clean", "thruster", "kb_clean_press"]);
// einarmig / einseitig: Wiederholungen je Satz für links und rechts getrennt
const UNILATERAL = new Set(["kh_rudern", "konzentration", "bulgarian", "stepups", "seitstuetz", "holzhacker"]);
/* Pausen nach Studienlage: Grundübungen brauchen länger als Isolationsübungen, schwere Sätze länger als leichte.
   Zeile: Anzeige, bis Wdh. (untere Grenze des Bereichs), Grundübung, Isolation. Rumpf: immer 1:00. */
const REST_TABLE = [['bis 5', 5, 180, 150], ['6–8', 8, 150, 120], ['9–12', 12, 120, 120], ['ab 13', 999, 90, 90]];
const REST_TABLE_V2 = [['bis 5', 5, 180, 120], ['6–8', 8, 150, 90], ['9–12', 12, 120, 90], ['ab 13', 999, 90, 60]]; // Version 1.3, für die Umstellung
const SWITCH_MIN = 120, MUSCLE_BONUS = 30;
const REST_STYLES = { kurz: ['Kurz', 0.75], normal: ['Normal', 1], lang: ['Lang', 1.25] };
function autoRest(lo, typ, group, table) { if (group === 'Rumpf') return 60; const T = table || REST_TABLE; const row = T.find(r => (lo || 8) <= r[1]) || T[T.length - 1]; return typ === 'iso' ? row[3] : row[2]; }
const OLD_REST = Object.fromEntries(LIB_RAW.map(r => [r[0], r[8]])); // Standardpausen bis Version 1.2, für die Umstellung
const LIB = LIB_RAW.map(([id, name, group, eq, sets, lo, hi, inc, rest, f = '']) => { const typ = COMPOUND.has(id) ? 'grund' : 'iso'; return { id, name, group, eq, sets, lo, hi, inc, rest: autoRest(lo, typ, group), bar: f.includes('b'), bw: f.includes('k'), sec: f.includes('s'), typ, uni: UNILATERAL.has(id) }; });
const libEx = id => LIB.find(x => x.id === id);
function exd(id, name, sets, lo, hi, inc, rest, o = {}) { return { id, name, sets, lo, hi, inc, rest, bar: !!o.bar, bw: !!o.bw, start: null, group: o.group || '', typ: o.typ || ((o.bar || o.bw) ? 'grund' : 'iso'), uni: !!o.uni, ...(o.sec ? { sec: true } : {}), restManual: false }; }
function exFromLib(id) { const x = libEx(id); return x ? exd(x.id, x.name, x.sets, x.lo, x.hi, x.inc, x.rest, { bar: x.bar, bw: x.bw, group: x.group, typ: x.typ, uni: x.uni, sec: x.sec }) : null; }
/* Satz-Anzeige: 20×10, bei einarmig 20×10/9 (links/rechts), KG = nur Körpergewicht */
/* Halteübungen (Plank & Co.) zählen Sekunden statt Wiederholungen */
const isSec = e => !!(e && (e.sec || (e.sec == null && libEx(e.id) && libEx(e.id).sec)));
const RU = e => (isSec(e) ? 'Sek.' : 'Wdh.');
function fmtSet(bw, x, mark = true, sec = false) {
  if (!x) return '–'; const r = x.rl != null && x.rr != null ? x.rl + '/' + x.rr : x.r;
  if (sec) return (bw && !x.w ? '' : (bw ? '+' : '') + fmtKg(x.w) + ' kg · ') + r + ' s' + (mark && x.f ? ' (max)' : '');
  const w = bw && !x.w ? 'KG' : fmtKg(x.w); return w + '×' + r + (mark && x.f ? ' (max)' : '');
}
function exGroup(e) { if (!e) return ''; if (e.group) return e.group; const x = libEx(e.id); return x ? x.group : ''; }
const stdRest = e => autoRest(e.lo, exTyp(e), exGroup(e));
/* Pause, die ich von Hand eingestellt habe? Ältere Pläne ohne Angabe: abweichend von der Empfehlung = von Hand */
const isManual = e => e.restManual === true || (e.restManual == null && e.rest != null && e.rest !== stdRest(e));
function setReps(x) { return x.rl != null && x.rr != null ? x.rl + x.rr : x.r || 0; }
/* Grund- oder Isolationsübung: eigene Angabe, sonst Bibliothek, sonst Langhantel/Körpergewicht = Grundübung */
function exTyp(e) { if (e && (e.typ === 'grund' || e.typ === 'iso')) return e.typ; const x = e && libEx(e.id); if (x) return x.typ; return e && (e.bar || e.bw) ? 'grund' : 'iso'; }

/* ---------- Beste Reihenfolge ----------
   Nur feste Regeln aus der Trainingslehre, sonst bleibt deine Reihenfolge:
   Schnellkraft (Ganzkörper) zuerst, Bauch zum Schluss, Grundübungen vor Isolation,
   Hilfsmuskeln nach dem Hauptmuskel (Bizeps nach Rücken, Trizeps und Schulterdrücken nach Brust, Trizeps nach Schulterdrücken),
   gleicher Muskel: schwerere Übung (weniger Wiederholungen) zuerst, beim Bauch Halteübungen ans Ende. */
const ORDER_HELP = { 'Rücken': ['Bizeps'], Brust: ['Trizeps', 'Schultern'], Schultern: ['Trizeps'] };
function orderLoad(e) { if (exGroup(e) === 'Rumpf') return isSec(e) ? 1 : 0; return isSec(e) ? 999 : Number(e.lo) || 0; }
/* gehört x vor y? */
function mustBefore(x, y) {
  const gx = exGroup(x), gy = exGroup(y), tx = exTyp(x), ty = exTyp(y);
  if ((gx === 'Ganzkörper') !== (gy === 'Ganzkörper')) return gx === 'Ganzkörper';
  if ((gx === 'Rumpf') !== (gy === 'Rumpf')) return gy === 'Rumpf';
  if (gx !== 'Ganzkörper' && gx !== 'Rumpf' && tx === 'grund' && ty === 'iso') return true;
  if (tx === 'grund' && (ORDER_HELP[gx] || []).includes(gy)) return true;
  return !!gx && gx === gy && (tx === ty || gx === 'Rumpf') && orderLoad(x) < orderLoad(y);
}
/* jeweils die früheste Übung nehmen, vor die nichts mehr gehört: so wenig umstellen wie nötig */
function bestOrder(list) {
  const rest = list.slice(), out = [];
  while (rest.length) {
    const i = rest.findIndex(y => !rest.some(x => x !== y && mustBefore(x, y)));
    out.push(rest.splice(i < 0 ? 0 : i, 1)[0]);
  }
  return out;
}
const ORDER_WHY = 'Grundübungen zuerst, Arme nach Rücken, Brust und Schultern, Bauch zum Schluss.';
const ORDER_SUBJ = { Bizeps: ['Der Bizeps hilft', 'wäre'], Trizeps: ['Der Trizeps hilft', 'wäre'], Schultern: ['Die Schultern helfen', 'wären'] };
const ORDER_AT = { 'Rücken': 'beim Rückentraining', Brust: 'beim Brusttraining', Schultern: 'beim Schulterdrücken' };
/* der wichtigste Grund, warum eine Übung weiter nach hinten gehört */
function orderWhy(list) {
  let best = null;
  for (let i = 0; i < list.length; i++) for (let j = i + 1; j < list.length; j++) {
    const y = list[i], x = list[j]; if (!mustBefore(x, y)) continue;
    const gx = exGroup(x), gy = exGroup(y), tx = exTyp(x), ty = exTyp(y);
    let p, txt;
    if (tx === 'grund' && (ORDER_HELP[gx] || []).includes(gy) && (gy !== 'Schultern' || ty === 'grund')) { p = 5; txt = `${ORDER_SUBJ[gy][0]} ${ORDER_AT[gx]} mit und ${ORDER_SUBJ[gy][1]} sonst schon müde.`; }
    else if (gy === 'Rumpf' && gx !== 'Rumpf') { p = 4; txt = 'Der Bauch hält dich bei den anderen Übungen stabil und kommt deshalb zum Schluss.'; }
    else if (gx === 'Ganzkörper' && gy !== 'Ganzkörper') { p = 3; txt = 'Schnellkraft-Übungen brauchen frische Muskeln und kommen zuerst.'; }
    else if (tx === 'grund' && ty === 'iso') { p = 3; txt = 'Grundübungen brauchen die meiste Kraft und kommen zuerst.'; }
    else { p = 1; txt = isSec(y) ? 'Halteübungen kommen ans Ende.' : 'Die schwerere Übung kommt zuerst.'; }
    if (!best || p > best.p) best = { p, txt: `Erst ${x.name || 'die andere Übung'}, dann ${y.name || 'diese Übung'}. ${txt}` };
  }
  return best ? best.txt : ORDER_WHY;
}
function orderAdvice(list, fixed) {
  const keep = fixed ? list.filter(fixed) : [], free = fixed ? list.filter(e => !fixed(e)) : list.slice();
  const best = [...keep, ...bestOrder(free)];
  return { best, ok: best.every((e, i) => e === list[i]), why: orderWhy(free) };
}

/* ---------- plan presets ---------- */
const BOX_DEF = { rounds: 6, round: 180, rest: 60, warn: 10, prep: 10, art: 'Sandsack' };
const RUN_DEF = { act: 'Laufen', art: 'Locker', km: 5 };
const ACTS = { Laufen: { unit: '/km', per: 1, kmh: true }, Gehen: { unit: '/km', per: 1, kmh: true }, Radfahren: { speed: true }, Schwimmen: { unit: '/100 m', per: 0.1 }, Rudern: { unit: '/500 m', per: 0.5 }, Sonstiges: { speed: true } };
const PRESETS = {
  gk: { name: 'Ganzkörper', desc: '3 Tage pro Woche, zwei Varianten im Wechsel. Gut für den Einstieg.', legsToggle: true,
    tpls: [{ name: 'Ganzkörper A', focus: 'Kniebeuge · Bankdrücken · Rudern', ex: ['kniebeuge', 'bankdruecken', 'lh_rudern', 'seitheben', 'pushdown', 'kabelcrunch'] },
      { name: 'Ganzkörper B', focus: 'Kreuzheben · Schulter · Latzug', ex: ['rumaenisch', 'ohp', 'latziehen', 'ausfallschritte', 'sz_curls', 'beinheben'] }],
    week: [[0], [], [1], [], [0], [], []] },
  ou: { name: 'Ober-/Unterkörper', desc: '4 Tage pro Woche, je zwei Ober- und Unterkörpertage.',
    tpls: [{ name: 'Oberkörper', focus: 'Brust · Rücken · Schultern · Arme', ex: ['bankdruecken', 'lh_rudern', 'kh_schulter', 'latziehen', 'sz_curls', 'pushdown'] },
      { name: 'Unterkörper', focus: 'Beine · Po · Bauch', ex: ['kniebeuge', 'rumaenisch', 'beinpresse', 'beinbeuger_liegend', 'waden_stehend', 'kabelcrunch'] }],
    week: [[0], [1], [], [0], [1], [], []] },
  pp: { name: 'Push/Pull', desc: '4 Tage pro Woche: Drücken und Ziehen im Wechsel.', legsToggle: true,
    tpls: [{ name: 'Push', focus: 'Brust · Schultern · Trizeps', ex: ['bankdruecken', 'kniebeuge', 'schraeg_kh', 'ohp', 'seitheben', 'pushdown'] },
      { name: 'Pull', focus: 'Rücken · Bizeps · hintere Schulter', ex: ['kreuzheben', 'klimmzuege', 'lh_rudern', 'face_pulls', 'sz_curls', 'hammercurls'] }],
    week: [[0], [], [1], [], [0], [1], []] },
  ppl: { name: 'Push/Pull/Beine', desc: '3 Tage pro Woche, später auf 6 erweiterbar.',
    tpls: [{ name: 'Push', focus: 'Brust · Schultern · Trizeps', ex: ['bankdruecken', 'schraeg_kh', 'ohp', 'seitheben', 'pushdown', 'ueberkopf_kabel'] },
      { name: 'Pull', focus: 'Rücken · Bizeps · hintere Schulter', ex: ['klimmzuege', 'lh_rudern', 'kabelrudern', 'face_pulls', 'sz_curls', 'hammercurls'] },
      { name: 'Beine', focus: 'Beine · Po · Waden · Bauch', ex: ['kniebeuge', 'rumaenisch', 'beinpresse', 'beinbeuger_sitzend', 'waden_stehend', 'kabelcrunch'] }],
    week: [[0], [], [1], [], [2], [], []] },
  own: { name: 'Eigener Plan', desc: 'Leer starten und die Übungen selbst aus der Bibliothek wählen.',
    tpls: [{ name: 'Training A', focus: '', ex: [] }], week: [[0], [], [], [0], [], [], []] }
};
/* fertige Einheiten zum Hinzufügen (Plan → Einheiten, Heute) */
const READY = [
  { key: 'bauch', name: 'Bauch', cat: 1, focus: 'Gerade und seitliche Bauchmuskeln, im Studio', ex: ['beinheben', 'kabelcrunch', 'ab_roller', 'russian_twist', 'plank'] },
  { key: 'bauch_home', name: 'Bauch zu Hause', cat: 1, focus: 'Ohne Geräte, nur eine Matte', ex: ['crunches', 'beinheben_liegend', 'fahrrad_crunch', 'seitstuetz', 'plank'] },
  { key: 'arme', name: 'Arme', cat: 1, focus: 'Bizeps · Trizeps · Unterarme', ex: ['sz_curls', 'french_press', 'hammercurls', 'pushdown', 'kabelcurls', 'ueberkopf_kabel'] },
  { key: 'brust', name: 'Brust', cat: 1, focus: 'Brust · vordere Schulter · Trizeps', ex: ['bankdruecken', 'schraeg_kh', 'dips', 'butterfly', 'cable_cross'] },
  { key: 'ruecken', name: 'Rücken', cat: 1, focus: 'Breite und dicke Rückenmuskeln', ex: ['klimmzuege', 'lh_rudern', 'latziehen', 'kabelrudern', 'face_pulls', 'hyperextensions'] },
  { key: 'schultern', name: 'Schultern', cat: 1, focus: 'Vordere, seitliche und hintere Schulter', ex: ['kh_schulter', 'seitheben', 'seitheben_kabel', 'reverse_butterfly', 'face_pulls', 'shrugs'] },
  { key: 'beine', name: 'Beine', cat: 1, focus: 'Oberschenkel · Po · Waden', ex: ['kniebeuge', 'rumaenisch', 'beinpresse', 'beinbeuger_sitzend', 'beinstrecker', 'waden_stehend'] },
  { key: 'oberkoerper', name: 'Oberkörper', cat: 2, focus: 'Brust · Rücken · Schultern · Arme', ex: ['bankdruecken', 'lh_rudern', 'kh_schulter', 'latziehen', 'sz_curls', 'pushdown'] },
  { key: 'unterkoerper', name: 'Unterkörper', cat: 2, focus: 'Beine · Po · Bauch', ex: ['kniebeuge', 'rumaenisch', 'beinpresse', 'beinbeuger_liegend', 'waden_stehend', 'kabelcrunch'] },
  { key: 'push', name: 'Push', cat: 2, focus: 'Drücken: Brust · Schultern · Trizeps', ex: ['bankdruecken', 'schraeg_kh', 'ohp', 'seitheben', 'pushdown', 'ueberkopf_kabel'] },
  { key: 'pull', name: 'Pull', cat: 2, focus: 'Ziehen: Rücken · Bizeps · hintere Schulter', ex: ['klimmzuege', 'lh_rudern', 'kabelrudern', 'face_pulls', 'sz_curls', 'hammercurls'] },
  { key: 'gk_a', name: 'Ganzkörper A', cat: 2, focus: 'Kniebeuge · Bankdrücken · Rudern', ex: ['kniebeuge', 'bankdruecken', 'lh_rudern', 'seitheben', 'pushdown', 'kabelcrunch'] },
  { key: 'gk_b', name: 'Ganzkörper B', cat: 2, focus: 'Kreuzheben · Schulter · Latzug', ex: ['rumaenisch', 'ohp', 'latziehen', 'ausfallschritte', 'sz_curls', 'beinheben'] },
  { key: 'gk_kh', name: 'Ganzkörper Kurzhanteln', cat: 2, focus: 'Nur Kurzhanteln, gut für zu Hause', ex: ['goblet', 'bank_kh', 'kh_rudern', 'kh_schulter', 'rumaenisch_kh', 'kh_curls'] }
];
/* geschätzte Dauer: Sätze × (Arbeit + Pause), dazwischen Übungswechsel */
function estMin(exs) {
  let s = 0; exs.forEach((e, i) => { s += e.sets * ((e.sec ? (e.lo + e.hi) / 2 : 40) + e.rest) - e.rest + (i ? 75 : 0); });
  return Math.max(10, Math.round(s / 60 / 5) * 5);
}
const COLORS = ['push', 'pull', 'box', 'run'];
/* opts: {preset|null, legs, kampf, cardio, act, bw} → settings */
function buildPlan(o) {
  const templates = [], used = [], week = [[], [], [], [], [], [], []];
  const pick = pref => { const c = !used.includes(pref) ? pref : COLORS.find(x => !used.includes(x)) || pref; used.push(c); return c; };
  const P = o.preset ? PRESETS[o.preset] : null;
  if (P) {
    P.tpls.forEach((t, i) => {
      let ex = t.ex.map(exFromLib).filter(Boolean);
      if (P.legsToggle && !o.legs) ex = ex.filter(e => !LEG_GROUPS.includes(e.group));
      templates.push({ id: uid('t_'), name: t.name, kind: 'kraft', color: pick(COLORS[i] || 'push'), focus: t.focus, exercises: ex });
    });
    P.week.forEach((d, i) => d.forEach(j => week[i].push(templates[j].id)));
  }
  const free = () => [1, 3, 5, 6, 0, 2, 4].filter(i => !week[i].length);
  if (o.kampf) {
    const t = { id: uid('t_'), name: 'Kampfsport', kind: 'boxen', color: pick('box'), focus: 'Runden an Sack, Pratzen oder im Sparring', box: { ...BOX_DEF } };
    templates.push(t); const f = free(); (f.length >= 2 ? f.slice(0, 2) : [1, 3]).forEach(i => week[i].push(t.id));
  }
  if (o.cardio) {
    const act = o.act || 'Laufen';
    const t = { id: uid('t_'), name: act, kind: 'lauf', color: pick('run'), focus: 'Ausdauer', run: { ...RUN_DEF, act } };
    templates.push(t); const f = [6, 5, 0, 2, 4].filter(i => !week[i].length); week[f.length ? f[0] : 6].push(t.id);
  }
  return { v: 2, onboarded: true, templates, week, restV: 3, prefs: { sound: true, vibrate: true, bw: o.bw || 75, bar: 20, theme: 'system', restAuto: true, restByReps: false, restSwitch: true, restMuscle: true, restStyle: 'normal', countdown: true, voice: false, carryW: true, remind: 30 }, times: {}, cal: { skip: {}, add: {} } };
}
function demoPlan() { return buildPlan({ preset: 'pp', legs: true, kampf: true, cardio: true, act: 'Laufen' }); }
function normalizeSettings(s) {
  if (!s || !Array.isArray(s.templates)) return null;
  const o = clone(s);
  o.onboarded = true;
  o.prefs = Object.assign({ sound: true, vibrate: true, bw: 75, bar: 20, theme: 'system', restAuto: true, restByReps: false, restSwitch: true, restMuscle: true, restStyle: 'normal', countdown: true, voice: false, carryW: true, remind: 30 }, o.prefs || {});
  if (!Array.isArray(o.week) || o.week.length !== 7) o.week = [[], [], [], [], [], [], []];
  o.week = o.week.map(a => (Array.isArray(a) ? a.filter(id => o.templates.some(t => t.id === id)) : []));
  // Uhrzeiten im Wochenplan ("Tag|Einheit" → "HH:MM") und einzelne Termine (abgesagt / zusätzlich bzw. verschoben)
  const ok = id => o.templates.some(t => t.id === id), isTime = v => /^\d{2}:\d{2}$/.test(v || ''), old = dkey(addDays(new Date(), -62));
  o.times = o.times && typeof o.times === 'object' && !Array.isArray(o.times) ? o.times : {};
  for (const k of Object.keys(o.times)) { const [d, id] = k.split('|'); if (!ok(id) || !isTime(o.times[k]) || !(o.week[+d] || []).includes(id)) delete o.times[k]; }
  const cal = o.cal && typeof o.cal === 'object' ? o.cal : {};
  o.cal = { skip: cal.skip && typeof cal.skip === 'object' ? cal.skip : {}, add: cal.add && typeof cal.add === 'object' ? cal.add : {} };
  for (const k of Object.keys(o.cal.skip)) { o.cal.skip[k] = (Array.isArray(o.cal.skip[k]) ? o.cal.skip[k] : []).filter(ok); if (k < old || !o.cal.skip[k].length) delete o.cal.skip[k]; }
  for (const k of Object.keys(o.cal.add)) { o.cal.add[k] = (Array.isArray(o.cal.add[k]) ? o.cal.add[k] : []).filter(x => x && ok(x.tpl)).map(x => ({ tpl: x.tpl, time: isTime(x.time) ? x.time : null })); if (k < old || !o.cal.add[k].length) delete o.cal.add[k]; }
  o.templates.forEach(t => {
    if (!COLORS.includes(t.color)) t.color = 'push';
    if (t.kind === 'kraft' && !Array.isArray(t.exercises)) t.exercises = [];
    if (t.kind === 'kraft' && (o.restV || 0) < 3) t.exercises.forEach(e => {
      // Umstellung auf das aktuelle Pausenschema: Pausen, die die App selbst gesetzt hatte, folgen der neuen Empfehlung;
      // selbst eingestellte Pausen bleiben unverändert.
      const appDefaults = [autoRest(e.lo, exTyp(e), exGroup(e), REST_TABLE_V2)];
      if (libEx(e.id)) appDefaults.push(OLD_REST[e.id]);
      if (e.restManual === true) return;
      if (e.restManual === false || e.rest == null || appDefaults.includes(e.rest)) { e.rest = stdRest(e); e.restManual = false; } else e.restManual = true;
    });
    if (t.kind === 'boxen') t.box = Object.assign({}, BOX_DEF, t.box || {});
    if (t.kind === 'lauf') t.run = Object.assign({}, RUN_DEF, t.run || {});
  });
  o.restV = 3;
  return o;
}
/* Laufen/Gehen: Standard km/h, in den Einstellungen auf min/km umstellbar */
function actSpeed(act) { const a = ACTS[act] || ACTS.Laufen; return !!(a.speed || (a.kmh && pref('paceMode') !== 'pace')); }
function cardioRate(run, asPace) {
  const act = (run && run.act) || 'Laufen', a = ACTS[act] || ACTS.Laufen, sp = a.speed || (!asPace && actSpeed(act));
  if (!run || !(run.km > 0 && run.sec > 0)) return { main: '–', unit: sp ? 'km/h' : a.unit };
  if (sp) return { main: fmt1(run.km / (run.sec / 3600)), unit: 'km/h' };
  return { main: fmtPace((run.sec / run.km) * a.per), unit: a.unit };
}


