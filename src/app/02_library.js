/* ---------- exercise library ---------- */
const GROUPS = ['Brust', 'Rücken', 'Schultern', 'Bizeps', 'Trizeps', 'Unterarme', 'Beine', 'Po & Beinbeuger', 'Waden', 'Rumpf', 'Ganzkörper'];
const EQUIP = ['Langhantel', 'Kurzhantel', 'Kabel', 'Maschine', 'Körpergewicht', 'SZ-Stange', 'Kettlebell'];
const LEG_GROUPS = ['Beine', 'Po & Beinbeuger', 'Waden'];
/* Anzeige: „Rumpf“ heißt in der App „Bauch“ (gespeichert bleibt „Rumpf“, damit alte Daten passen) */
const gLabel = g => (g === 'Rumpf' ? 'Bauch' : g || '');
const GROUPS_UI = ['Brust', 'Rücken', 'Schultern', 'Rumpf', 'Bizeps', 'Trizeps', 'Unterarme', 'Beine', 'Po & Beinbeuger', 'Waden', 'Ganzkörper'];
/* Suchbegriffe je Muskelgruppe: „Bauch“, „Arme“, „Po“ … finden alle passenden Übungen */
const GROUP_SYN = { Brust: 'brust chest', 'Rücken': 'ruecken rucken lat back', Schultern: 'schulter schultern delts', Rumpf: 'bauch bauchmuskeln abs sixpack core rumpf',
  Bizeps: 'arme arm bizeps biceps', Trizeps: 'arme arm trizeps triceps', Unterarme: 'arme arm unterarm griffkraft handgelenk forearms', Beine: 'beine bein oberschenkel quads', 'Po & Beinbeuger': 'po gesaess gesass glutes beine beinbeuger hamstrings',
  Waden: 'waden beine', 'Ganzkörper': 'ganzkoerper ganzkorper fullbody' };
/* Suchbegriffe je Gerät: „Freihantel“, „Kurzhanteln“, „KH“ … */
const EQ_SYN = { Langhantel: 'langhanteln lh barbell stange', Kurzhantel: 'kurzhanteln freihantel freihanteln hantel hanteln kh dumbbell dumbbells', Kabel: 'kabelzug seilzug cable', Maschine: 'geraet gerat machine',
  'Körpergewicht': 'koerpergewicht eigengewicht ohne geraete gerate bodyweight', 'SZ-Stange': 'sz stange curlstange', Kettlebell: 'kettlebells kugelhantel kb' };
/* weitere Namen einer Übung, nur für die Suche */
const ALIAS = {
  bankdruecken: 'flachbank bench press', bank_multi: 'smith machine', schraeg_multi: 'smith machine', schraegbank_lh: 'incline bench press', bank_kh: 'flachbank bench press', schraeg_kh: 'incline press', boden_kh: 'floor press bodenpresse', fliegende: 'flys butterfly', fliegende_schraeg: 'flys incline', ueberzuege_kh: 'pullover rücken lat',
  cable_cross: 'kabelzug fliegende flys', cable_unten: 'kabelzug fliegende flys', butterfly: 'pec deck fliegende flys', brustpresse: 'chest press', schraeg_presse: 'chest press incline', negativ_presse: 'chest press decline', liegestuetz: 'push ups pushups', liegestuetz_knie: 'push ups pushups knieliegestütze', liegestuetz_hand: 'push ups pushups incline', liegestuetz_fuss: 'push ups pushups decline', liegestuetz_klatsch: 'push ups pushups explosiv', dips: 'trizeps barren',
  klimmzuege: 'pull ups pullups obergriff', chinups: 'chin ups chinups bizeps', klimm_neutral: 'pull ups hammergriff parallelgriff', klimm_weit: 'pull ups breit', klimm_band: 'pull ups unterstützt assisted', klimm_negativ: 'pull ups exzentrisch', rudern_hang: 'inverted row australian pull ups', latziehen: 'latzug lat pulldown', latziehen_eng: 'latzug lat pulldown', latziehen_unter: 'latzug lat pulldown', latziehen_ein: 'latzug lat pulldown',
  lh_rudern: 'barbell row vorgebeugt', kh_rudern: 'dumbbell row', kh_rudern_beide: 'dumbbell row beidarmig', kh_rudern_bank: 'chest supported row brustgestützt', kabelrudern: 'seated row', rudern_maschine: 'row brustgestützt', kreuzheben: 'deadlift', kreuzheben_kh: 'deadlift', kreuzheben_trap: 'deadlift hex bar', hyperextensions: 'rückenstrecker', ruecken_maschine: 'hyperextensions back extension', shrugs: 'schulterheben nacken trapez', shrugs_lh: 'schulterheben nacken trapez',
  ohp: 'overhead press military press', ohp_sitzend: 'overhead press military press', kh_schulter: 'shoulder press sitzend', kh_schulter_steh: 'shoulder press overhead', kh_schulter_ein: 'shoulder press', schulter_multi: 'smith machine', pike: 'push ups', handstand_push: 'push ups', seitheben: 'lateral raise seitenheben', seitheben_sitz: 'lateral raise seitenheben', seitheben_ein: 'lateral raise seitenheben', seitheben_kabel: 'lateral raise seitenheben', seitheben_maschine: 'lateral raise seitenheben',
  frontheben: 'front raise vorne', frontheben_kabel: 'front raise vorne', reverse_fly: 'vorgebeugtes seitheben hintere schulter', reverse_fly_bank: 'hintere schulter seitheben', reverse_fly_kabel: 'hintere schulter', reverse_butterfly: 'hintere schulter', face_pulls: 'hintere schulter', y_raises: 'y raises hintere schulter', aufrecht_rudern: 'upright row nacken', aufrecht_kh: 'upright row nacken', aufrecht_kabel: 'upright row nacken', aussenrot_kh: 'rotatorenmanschette', aussenrot_kabel: 'rotatorenmanschette',
  kh_curls: 'bizepscurls alternierend abwechselnd sitzend stehend', lh_curls: 'bizepscurls', sz_curls: 'bizepscurls', schraeg_curls: 'incline curls sitzend', hammer_quer: 'cross body kreuz', scottcurls: 'preacher curls', scott_kh: 'preacher curls', bizeps_maschine: 'curlmaschine',
  pushdown: 'pushdown', pushdown_seil: 'pushdown', pushdown_ein: 'pushdown', ueberkopf_kabel: 'overhead extension', ueberkopf_kh: 'overhead extension', ueberkopf_kh_ein: 'overhead extension kurzhantel', french_press: 'skull crusher stirndrücken', french_kh: 'skull crusher stirndrücken', enges_bank: 'close grip', enges_bank_kh: 'close grip', liegestuetz_eng: 'push ups diamant diamond',
  handgelenk: 'wrist curls', handgelenk_ober: 'wrist curls handgelenkstrecken', handgelenk_lh: 'wrist curls', reverse_curls: 'curls obergriff', reverse_curls_kh: 'curls obergriff', farmers_walk: 'farmers walk koffertragen farmer carry', dead_hang: 'dead hang hängen',
  kniebeuge: 'squats back squat', frontkniebeuge: 'front squat', box_squat: 'squats', kniebeuge_multi: 'squats smith machine', kniebeuge_kh: 'squats', kniebeuge_bw: 'squats air', beinpresse: 'leg press', beinpresse_ein: 'leg press', hackenschmidt: 'hack squat', pendulum: 'pendulum squat', goblet: 'kniebeuge', sumo_squat: 'squats', ausfallschritte: 'lunges', ausfall_rueck: 'reverse lunges', ausfall_gehend: 'walking lunges', ausfall_seit: 'side lunges cossack', ausfall_lh: 'lunges', ausfall_bw: 'lunges', bulgarian: 'bulgarian split squat', split_squat: 'split squat', stepups: 'aufsteiger', pistol: 'einbeinige kniebeuge', jump_squat: 'jump squats', box_jumps: 'kastensprünge', wandsitzen: 'wall sit', beinstrecker: 'leg extension', beinstrecker_ein: 'leg extension', adduktoren: 'innenschenkel',
  rumaenisch: 'romanian deadlift rdl', rumaenisch_kh: 'romanian deadlift rdl', rumaenisch_ein: 'romanian deadlift rdl standwaage', kreuzheben_gestreckt: 'stiff leg deadlift', sumo: 'deadlift', sumo_kh: 'deadlift', hip_thrust: 'hüftstoßen', hip_thrust_kh: 'hüftstoßen', hip_thrust_maschine: 'hüftstoßen', glute_bridge: 'beckenheben', glute_bridge_ein: 'beckenheben', beinbeuger_liegend: 'leg curl', beinbeuger_sitzend: 'leg curl', beinbeuger_steh: 'leg curl', beinbeuger_kh: 'leg curl', nordic: 'beinbeuger', abduktoren: 'außenschenkel', abduktion_kabel: 'abduktoren',
  waden_stehend: 'calf raise', waden_sitzend: 'calf raise', waden_presse: 'calf raise', waden_kh: 'calf raise stehend', waden_kh_sitz: 'calf raise', waden_ein: 'calf raise', waden_bw: 'calf raise', waden_lh: 'calf raise', waden_multi: 'calf raise smith machine', tibialis: 'tibialis raises',
  beinheben: 'leg raises', beinheben_liegend: 'leg raises', beinheben_dip: 'leg raises', knieheben: 'knee raises', fahrrad_crunch: 'bicycle', ab_roller: 'bauchroller ab wheel', plank: 'unterarmstütz planke', plank_tippen: 'shoulder taps planke', seitstuetz: 'side plank', seitstuetz_heben: 'side plank', seitbeugen: 'side bends', v_ups: 'v ups', flutter: 'scherenschlag', dead_bug: 'toter käfer', bird_dog: 'vierfüßler', fersentippen: 'heel taps', rotation_maschine: 'torso rotation', holzhacker: 'woodchopper', bauchmaschine: 'crunch machine', situps: 'situps', situps_schraeg: 'situps negativbank',
  power_clean: 'power clean', hang_clean: 'hang clean', clean_jerk: 'clean and jerk', reissen: 'snatch', kh_reissen: 'dumbbell snatch', kh_clean_press: 'umsetzen drücken', bear_crawl: 'bear crawl', hampelmann: 'jumping jacks', seilspringen: 'jump rope springseil'
};
// id, name, group, equipment, sets, reps from, reps to, step kg, rest s, flags (b = barbell plates, k = bodyweight, s = Sekunden statt Wiederholungen)
const LIB_RAW = [
  ['bankdruecken', 'Bankdrücken', 'Brust', 'Langhantel', 4, 6, 10, 2.5, 150, 'b'],
  ['schraegbank_lh', 'Schrägbankdrücken', 'Brust', 'Langhantel', 3, 6, 10, 2.5, 150, 'b'],
  ['negativbank', 'Negativbankdrücken', 'Brust', 'Langhantel', 3, 6, 10, 2.5, 120, 'b'],
  ['bank_multi', 'Bankdrücken Multipresse', 'Brust', 'Maschine', 3, 8, 12, 2.5, 120],
  ['schraeg_multi', 'Schrägbankdrücken Multipresse', 'Brust', 'Maschine', 3, 8, 12, 2.5, 120],
  ['bank_kh', 'Bankdrücken Kurzhantel', 'Brust', 'Kurzhantel', 3, 8, 12, 2, 120],
  ['schraeg_kh', 'Schrägbankdrücken Kurzhantel', 'Brust', 'Kurzhantel', 3, 8, 12, 2, 120],
  ['negativ_presse', 'Negativbrustpresse', 'Brust', 'Maschine', 3, 8, 12, 5, 120],
  ['negativ_kh', 'Negativbankdrücken Kurzhantel', 'Brust', 'Kurzhantel', 3, 8, 12, 2, 120],
  ['boden_kh', 'Bodendrücken Kurzhantel', 'Brust', 'Kurzhantel', 3, 8, 12, 2, 120],
  ['squeeze_press', 'Squeeze Press', 'Brust', 'Kurzhantel', 3, 10, 15, 2, 120],
  ['fliegende', 'Fliegende Kurzhantel', 'Brust', 'Kurzhantel', 3, 10, 15, 1, 75],
  ['fliegende_schraeg', 'Fliegende auf der Schrägbank', 'Brust', 'Kurzhantel', 3, 10, 15, 1, 90],
  ['ueberzuege_kh', 'Überzüge Kurzhantel', 'Brust', 'Kurzhantel', 3, 10, 15, 2, 90],
  ['cable_cross', 'Cable Crossover', 'Brust', 'Kabel', 3, 12, 15, 2.5, 60],
  ['cable_unten', 'Cable Crossover von unten', 'Brust', 'Kabel', 3, 12, 15, 2.5, 90],
  ['butterfly', 'Butterfly', 'Brust', 'Maschine', 3, 10, 15, 2.5, 60],
  ['brustpresse', 'Brustpresse', 'Brust', 'Maschine', 3, 8, 12, 5, 90],
  ['schraeg_presse', 'Schrägbrustpresse', 'Brust', 'Maschine', 3, 8, 12, 5, 120],
  ['liegestuetz', 'Liegestütze', 'Brust', 'Körpergewicht', 3, 10, 20, 2.5, 60, 'k'],
  ['liegestuetz_knie', 'Liegestütze auf den Knien', 'Brust', 'Körpergewicht', 3, 10, 20, 2.5, 90, 'k'],
  ['liegestuetz_hand', 'Liegestütze Hände erhöht', 'Brust', 'Körpergewicht', 3, 10, 20, 2.5, 90, 'k'],
  ['liegestuetz_fuss', 'Liegestütze Füße erhöht', 'Brust', 'Körpergewicht', 3, 8, 15, 2.5, 120, 'k'],
  ['liegestuetz_klatsch', 'Klatsch-Liegestütze', 'Brust', 'Körpergewicht', 3, 5, 10, 2.5, 180, 'k'],
  ['dips', 'Dips', 'Brust', 'Körpergewicht', 3, 8, 12, 2.5, 90, 'k'],
  ['klimmzuege', 'Klimmzüge', 'Rücken', 'Körpergewicht', 4, 6, 10, 2.5, 150, 'k'],
  ['chinups', 'Klimmzüge im Untergriff', 'Rücken', 'Körpergewicht', 3, 6, 10, 2.5, 120, 'k'],
  ['klimm_neutral', 'Klimmzüge neutraler Griff', 'Rücken', 'Körpergewicht', 3, 6, 10, 2.5, 150, 'k'],
  ['klimm_weit', 'Klimmzüge weiter Griff', 'Rücken', 'Körpergewicht', 3, 6, 10, 2.5, 150, 'k'],
  ['klimm_band', 'Klimmzüge mit Band-Hilfe', 'Rücken', 'Körpergewicht', 3, 6, 12, 2.5, 150, 'k'],
  ['klimm_negativ', 'Negative Klimmzüge', 'Rücken', 'Körpergewicht', 3, 3, 6, 2.5, 180, 'k'],
  ['muscle_up', 'Muscle-ups', 'Rücken', 'Körpergewicht', 3, 3, 6, 2.5, 180, 'k'],
  ['rudern_hang', 'Rudern im Hang', 'Rücken', 'Körpergewicht', 3, 8, 15, 2.5, 90, 'k'],
  ['latziehen', 'Latziehen', 'Rücken', 'Kabel', 3, 8, 12, 5, 90],
  ['latziehen_eng', 'Latziehen eng', 'Rücken', 'Kabel', 3, 10, 12, 5, 90],
  ['latziehen_unter', 'Latziehen im Untergriff', 'Rücken', 'Kabel', 3, 8, 12, 5, 120],
  ['latziehen_ein', 'Latziehen einarmig', 'Rücken', 'Kabel', 3, 10, 12, 2.5, 120],
  ['lh_rudern', 'Langhantelrudern', 'Rücken', 'Langhantel', 3, 8, 12, 2.5, 120, 'b'],
  ['pendlay', 'Pendlay-Rudern', 'Rücken', 'Langhantel', 3, 5, 8, 2.5, 180, 'b'],
  ['kh_rudern', 'Kurzhantelrudern einarmig', 'Rücken', 'Kurzhantel', 3, 8, 12, 2, 90],
  ['kh_rudern_beide', 'Kurzhantelrudern vorgebeugt', 'Rücken', 'Kurzhantel', 3, 8, 12, 2, 120],
  ['kh_rudern_bank', 'Kurzhantelrudern auf der Schrägbank', 'Rücken', 'Kurzhantel', 3, 8, 12, 2, 120],
  ['renegade', 'Renegade Rows', 'Rücken', 'Kurzhantel', 3, 8, 12, 2, 120],
  ['kabelrudern', 'Kabelrudern sitzend', 'Rücken', 'Kabel', 3, 10, 14, 5, 90],
  ['kabelrudern_weit', 'Kabelrudern weiter Griff', 'Rücken', 'Kabel', 3, 10, 14, 5, 120],
  ['kabelrudern_ein', 'Kabelrudern einarmig', 'Rücken', 'Kabel', 3, 10, 12, 2.5, 120],
  ['rudern_maschine', 'Rudern an der Maschine', 'Rücken', 'Maschine', 3, 8, 12, 5, 120],
  ['tbar', 'T-Bar-Rudern', 'Rücken', 'Maschine', 3, 8, 12, 2.5, 120],
  ['kreuzheben', 'Kreuzheben', 'Rücken', 'Langhantel', 3, 5, 8, 5, 180, 'b'],
  ['kreuzheben_kh', 'Kreuzheben Kurzhantel', 'Rücken', 'Kurzhantel', 3, 8, 12, 2, 150],
  ['kreuzheben_trap', 'Kreuzheben Trap-Bar', 'Rücken', 'Langhantel', 3, 5, 8, 5, 180],
  ['rack_pulls', 'Rack Pulls', 'Rücken', 'Langhantel', 3, 5, 8, 5, 180, 'b'],
  ['ueberzuege_kabel', 'Überzüge am Kabel', 'Rücken', 'Kabel', 3, 12, 15, 2.5, 60],
  ['hyperextensions', 'Hyperextensions', 'Rücken', 'Körpergewicht', 3, 12, 15, 2.5, 60, 'k'],
  ['ruecken_maschine', 'Rückenstrecker Maschine', 'Rücken', 'Maschine', 3, 12, 15, 5, 90],
  ['superman', 'Superman', 'Rücken', 'Körpergewicht', 3, 12, 20, 2.5, 90, 'k'],
  ['shrugs', 'Shrugs Kurzhantel', 'Rücken', 'Kurzhantel', 3, 10, 15, 2, 60],
  ['shrugs_lh', 'Shrugs Langhantel', 'Rücken', 'Langhantel', 3, 8, 12, 5, 120, 'b'],
  ['ohp', 'Schulterdrücken stehend', 'Schultern', 'Langhantel', 3, 6, 10, 2.5, 150, 'b'],
  ['ohp_sitzend', 'Schulterdrücken sitzend', 'Schultern', 'Langhantel', 3, 6, 10, 2.5, 150, 'b'],
  ['push_press', 'Push Press', 'Schultern', 'Langhantel', 3, 5, 8, 2.5, 180, 'b'],
  ['kh_schulter', 'Schulterdrücken Kurzhantel', 'Schultern', 'Kurzhantel', 3, 8, 12, 2, 120],
  ['kh_schulter_steh', 'Schulterdrücken Kurzhantel stehend', 'Schultern', 'Kurzhantel', 3, 8, 12, 2, 120],
  ['kh_schulter_ein', 'Schulterdrücken Kurzhantel einarmig', 'Schultern', 'Kurzhantel', 3, 8, 12, 2, 120],
  ['kb_schulter', 'Schulterdrücken Kettlebell einarmig', 'Schultern', 'Kettlebell', 3, 6, 10, 4, 150],
  ['schulter_maschine', 'Schulterdrücken Maschine', 'Schultern', 'Maschine', 3, 8, 12, 2.5, 90],
  ['schulter_multi', 'Schulterdrücken Multipresse', 'Schultern', 'Maschine', 3, 8, 12, 2.5, 120],
  ['arnold', 'Arnold Press', 'Schultern', 'Kurzhantel', 3, 8, 12, 2, 90],
  ['landmine', 'Landmine Press', 'Schultern', 'Langhantel', 3, 8, 12, 2.5, 90],
  ['pike', 'Pike-Liegestütze', 'Schultern', 'Körpergewicht', 3, 6, 12, 2.5, 150, 'k'],
  ['handstand_push', 'Handstand-Liegestütze', 'Schultern', 'Körpergewicht', 3, 3, 8, 2.5, 180, 'k'],
  ['handstand', 'Handstand an der Wand', 'Schultern', 'Körpergewicht', 3, 20, 45, 2.5, 90, 'ks'],
  ['seitheben', 'Seitheben', 'Schultern', 'Kurzhantel', 3, 12, 20, 1, 60],
  ['seitheben_sitz', 'Seitheben sitzend', 'Schultern', 'Kurzhantel', 3, 12, 20, 1, 90],
  ['seitheben_ein', 'Seitheben einarmig', 'Schultern', 'Kurzhantel', 3, 12, 20, 1, 90],
  ['seitheben_kabel', 'Seitheben am Kabel', 'Schultern', 'Kabel', 3, 12, 20, 1, 60],
  ['seitheben_maschine', 'Seitheben Maschine', 'Schultern', 'Maschine', 3, 12, 20, 2.5, 90],
  ['frontheben', 'Frontheben', 'Schultern', 'Kurzhantel', 3, 10, 15, 1, 60],
  ['frontheben_kabel', 'Frontheben am Kabel', 'Schultern', 'Kabel', 3, 10, 15, 2.5, 90],
  ['reverse_fly', 'Reverse Flys', 'Schultern', 'Kurzhantel', 3, 12, 20, 1, 60],
  ['reverse_fly_bank', 'Reverse Flys auf der Schrägbank', 'Schultern', 'Kurzhantel', 3, 12, 20, 1, 90],
  ['reverse_fly_kabel', 'Reverse Flys am Kabel', 'Schultern', 'Kabel', 3, 12, 20, 1, 90],
  ['y_raises', 'Y-Heben auf der Schrägbank', 'Schultern', 'Kurzhantel', 3, 10, 15, 1, 90],
  ['reverse_butterfly', 'Reverse Butterfly', 'Schultern', 'Maschine', 3, 12, 15, 2.5, 60],
  ['face_pulls', 'Face Pulls', 'Schultern', 'Kabel', 3, 12, 20, 2.5, 60],
  ['aufrecht_rudern', 'Aufrechtes Rudern', 'Schultern', 'SZ-Stange', 3, 10, 12, 2.5, 75],
  ['aufrecht_kh', 'Aufrechtes Rudern Kurzhantel', 'Schultern', 'Kurzhantel', 3, 10, 15, 2, 90],
  ['aufrecht_kabel', 'Aufrechtes Rudern am Kabel', 'Schultern', 'Kabel', 3, 10, 15, 2.5, 90],
  ['aussenrot_kh', 'Außenrotation Kurzhantel', 'Schultern', 'Kurzhantel', 3, 12, 20, 1, 90],
  ['aussenrot_kabel', 'Außenrotation am Kabel', 'Schultern', 'Kabel', 3, 12, 20, 1, 90],
  ['lh_curls', 'Langhantelcurls', 'Bizeps', 'Langhantel', 3, 8, 12, 2.5, 75],
  ['sz_curls', 'SZ-Curls', 'Bizeps', 'SZ-Stange', 3, 8, 12, 2.5, 75],
  ['kh_curls', 'Kurzhantelcurls', 'Bizeps', 'Kurzhantel', 3, 8, 12, 1, 60],
  ['schraeg_curls', 'Schrägbankcurls', 'Bizeps', 'Kurzhantel', 3, 8, 12, 1, 120],
  ['hammercurls', 'Hammercurls', 'Bizeps', 'Kurzhantel', 3, 10, 14, 2, 60],
  ['hammer_quer', 'Hammercurls quer zur Brust', 'Bizeps', 'Kurzhantel', 3, 10, 14, 2, 120],
  ['hammer_seil', 'Hammercurls am Seil', 'Bizeps', 'Kabel', 3, 10, 15, 2.5, 90],
  ['konzentration', 'Konzentrationscurls', 'Bizeps', 'Kurzhantel', 3, 10, 15, 1, 60],
  ['zottman', 'Zottman-Curls', 'Bizeps', 'Kurzhantel', 3, 8, 12, 1, 120],
  ['spider_curls', 'Spider Curls', 'Bizeps', 'Kurzhantel', 3, 10, 15, 1, 90],
  ['kabelcurls', 'Kabelcurls', 'Bizeps', 'Kabel', 3, 10, 15, 2.5, 60],
  ['kabelcurls_ein', 'Kabelcurls einarmig', 'Bizeps', 'Kabel', 3, 10, 15, 1, 90],
  ['bayesian', 'Bayesian Curls', 'Bizeps', 'Kabel', 3, 10, 15, 1, 90],
  ['scottcurls', 'Scottcurls', 'Bizeps', 'SZ-Stange', 3, 8, 12, 2.5, 75],
  ['scott_kh', 'Scottcurls Kurzhantel', 'Bizeps', 'Kurzhantel', 3, 8, 12, 1, 120],
  ['bizeps_maschine', 'Bizepsmaschine', 'Bizeps', 'Maschine', 3, 10, 15, 2.5, 90],
  ['pushdown', 'Trizepsdrücken am Kabel', 'Trizeps', 'Kabel', 3, 10, 15, 2.5, 60],
  ['pushdown_seil', 'Trizepsdrücken am Seil', 'Trizeps', 'Kabel', 3, 10, 15, 2.5, 90],
  ['pushdown_ein', 'Trizepsdrücken am Kabel einarmig', 'Trizeps', 'Kabel', 3, 10, 15, 1, 90],
  ['ueberkopf_kabel', 'Trizepsdrücken über Kopf am Kabel', 'Trizeps', 'Kabel', 3, 10, 15, 2.5, 60],
  ['ueberkopf_kh', 'Trizepsdrücken über Kopf Kurzhantel', 'Trizeps', 'Kurzhantel', 3, 10, 12, 2, 60],
  ['ueberkopf_kh_ein', 'Trizepsdrücken über Kopf einarmig', 'Trizeps', 'Kurzhantel', 3, 10, 15, 1, 90],
  ['french_press', 'French Press', 'Trizeps', 'SZ-Stange', 3, 8, 12, 2.5, 75],
  ['french_kh', 'French Press Kurzhantel', 'Trizeps', 'Kurzhantel', 3, 8, 12, 1, 120],
  ['tate_press', 'Tate Press', 'Trizeps', 'Kurzhantel', 3, 10, 15, 1, 90],
  ['enges_bank', 'Enges Bankdrücken', 'Trizeps', 'Langhantel', 3, 6, 10, 2.5, 120, 'b'],
  ['enges_bank_kh', 'Enges Bankdrücken Kurzhantel', 'Trizeps', 'Kurzhantel', 3, 8, 12, 2, 120],
  ['kickbacks', 'Trizeps-Kickbacks', 'Trizeps', 'Kurzhantel', 3, 12, 15, 1, 60],
  ['kickbacks_kabel', 'Trizeps-Kickbacks am Kabel', 'Trizeps', 'Kabel', 3, 12, 15, 1, 90],
  ['trizeps_maschine', 'Trizepsmaschine', 'Trizeps', 'Maschine', 3, 10, 15, 2.5, 90],
  ['dip_maschine', 'Dip-Maschine', 'Trizeps', 'Maschine', 3, 8, 12, 5, 120],
  ['bankdips', 'Bankdips', 'Trizeps', 'Körpergewicht', 3, 10, 15, 2.5, 60, 'k'],
  ['liegestuetz_eng', 'Enge Liegestütze', 'Trizeps', 'Körpergewicht', 3, 8, 15, 2.5, 120, 'k'],
  ['handgelenk', 'Handgelenkcurls', 'Unterarme', 'Kurzhantel', 3, 12, 20, 1, 90],
  ['handgelenk_ober', 'Handgelenkcurls im Obergriff', 'Unterarme', 'Kurzhantel', 3, 12, 20, 1, 90],
  ['handgelenk_lh', 'Handgelenkcurls Langhantel', 'Unterarme', 'Langhantel', 3, 12, 20, 2.5, 90, 'b'],
  ['reverse_curls', 'Reverse Curls', 'Unterarme', 'SZ-Stange', 3, 10, 15, 2.5, 90],
  ['reverse_curls_kh', 'Reverse Curls Kurzhantel', 'Unterarme', 'Kurzhantel', 3, 10, 15, 1, 90],
  ['farmers_walk', 'Farmer’s Walk', 'Unterarme', 'Kurzhantel', 3, 30, 60, 2, 90, 's'],
  ['dead_hang', 'Aushängen an der Stange', 'Unterarme', 'Körpergewicht', 3, 20, 60, 2.5, 90, 'ks'],
  ['kniebeuge', 'Kniebeuge', 'Beine', 'Langhantel', 4, 5, 8, 2.5, 180, 'b'],
  ['frontkniebeuge', 'Frontkniebeuge', 'Beine', 'Langhantel', 3, 5, 8, 2.5, 180, 'b'],
  ['box_squat', 'Box-Kniebeuge', 'Beine', 'Langhantel', 3, 5, 8, 2.5, 180, 'b'],
  ['kniebeuge_multi', 'Kniebeuge Multipresse', 'Beine', 'Maschine', 3, 8, 12, 2.5, 120],
  ['kniebeuge_kh', 'Kniebeuge Kurzhantel', 'Beine', 'Kurzhantel', 3, 8, 12, 2, 120],
  ['kniebeuge_bw', 'Kniebeuge ohne Gewicht', 'Beine', 'Körpergewicht', 3, 15, 25, 2.5, 90, 'k'],
  ['beinpresse', 'Beinpresse', 'Beine', 'Maschine', 3, 8, 12, 5, 120],
  ['beinpresse_ein', 'Beinpresse einbeinig', 'Beine', 'Maschine', 3, 8, 12, 5, 120],
  ['hackenschmidt', 'Hackenschmidt-Kniebeuge', 'Beine', 'Maschine', 3, 8, 12, 5, 120],
  ['pendulum', 'Pendelkniebeuge', 'Beine', 'Maschine', 3, 8, 12, 5, 120],
  ['goblet', 'Goblet Squat', 'Beine', 'Kurzhantel', 3, 8, 12, 2, 90],
  ['sumo_squat', 'Sumo-Kniebeuge Kurzhantel', 'Beine', 'Kurzhantel', 3, 10, 15, 2, 120],
  ['ausfallschritte', 'Ausfallschritte', 'Beine', 'Kurzhantel', 3, 8, 12, 2, 90],
  ['ausfall_rueck', 'Ausfallschritte rückwärts', 'Beine', 'Kurzhantel', 3, 8, 12, 2, 120],
  ['ausfall_gehend', 'Ausfallschritte gehend', 'Beine', 'Kurzhantel', 3, 10, 16, 2, 120],
  ['ausfall_seit', 'Seitliche Ausfallschritte', 'Beine', 'Kurzhantel', 3, 8, 12, 2, 120],
  ['ausfall_lh', 'Ausfallschritte Langhantel', 'Beine', 'Langhantel', 3, 8, 12, 2.5, 120, 'b'],
  ['ausfall_bw', 'Ausfallschritte ohne Gewicht', 'Beine', 'Körpergewicht', 3, 12, 20, 2.5, 120, 'k'],
  ['bulgarian', 'Bulgarische Split-Kniebeuge', 'Beine', 'Kurzhantel', 3, 8, 12, 2, 90],
  ['split_squat', 'Split-Kniebeuge Kurzhantel', 'Beine', 'Kurzhantel', 3, 8, 12, 2, 120],
  ['stepups', 'Step-ups', 'Beine', 'Kurzhantel', 3, 8, 12, 2, 90],
  ['pistol', 'Pistol Squats', 'Beine', 'Körpergewicht', 3, 4, 8, 2.5, 180, 'k'],
  ['sissy', 'Sissy Squats', 'Beine', 'Körpergewicht', 3, 8, 15, 2.5, 120, 'k'],
  ['jump_squat', 'Sprungkniebeuge', 'Beine', 'Körpergewicht', 3, 8, 12, 2.5, 120, 'k'],
  ['box_jumps', 'Box Jumps', 'Beine', 'Körpergewicht', 3, 5, 8, 2.5, 180, 'k'],
  ['wandsitzen', 'Wandsitzen', 'Beine', 'Körpergewicht', 3, 30, 60, 2.5, 90, 'ks'],
  ['beinstrecker', 'Beinstrecker', 'Beine', 'Maschine', 3, 10, 15, 2.5, 60],
  ['beinstrecker_ein', 'Beinstrecker einbeinig', 'Beine', 'Maschine', 3, 10, 15, 2.5, 90],
  ['adduktoren', 'Adduktorenmaschine', 'Beine', 'Maschine', 3, 12, 20, 2.5, 90],
  ['rumaenisch', 'Rumänisches Kreuzheben', 'Po & Beinbeuger', 'Langhantel', 3, 8, 10, 2.5, 150, 'b'],
  ['rumaenisch_kh', 'Rumänisches Kreuzheben Kurzhantel', 'Po & Beinbeuger', 'Kurzhantel', 3, 10, 12, 2, 90],
  ['rumaenisch_ein', 'Rumänisches Kreuzheben einbeinig', 'Po & Beinbeuger', 'Kurzhantel', 3, 8, 12, 2, 120],
  ['kreuzheben_gestreckt', 'Kreuzheben mit gestreckten Beinen', 'Po & Beinbeuger', 'Langhantel', 3, 8, 10, 2.5, 150, 'b'],
  ['good_mornings', 'Good Mornings', 'Po & Beinbeuger', 'Langhantel', 3, 8, 12, 2.5, 120, 'b'],
  ['sumo', 'Sumo-Kreuzheben', 'Po & Beinbeuger', 'Langhantel', 3, 5, 8, 5, 180, 'b'],
  ['sumo_kh', 'Sumo-Kreuzheben Kurzhantel', 'Po & Beinbeuger', 'Kurzhantel', 3, 8, 12, 2, 120],
  ['hip_thrust', 'Hip Thrust', 'Po & Beinbeuger', 'Langhantel', 3, 8, 12, 5, 120, 'b'],
  ['hip_thrust_kh', 'Hip Thrust Kurzhantel', 'Po & Beinbeuger', 'Kurzhantel', 3, 10, 15, 2, 120],
  ['hip_thrust_maschine', 'Hip Thrust Maschine', 'Po & Beinbeuger', 'Maschine', 3, 8, 12, 5, 120],
  ['glute_bridge', 'Glute Bridge', 'Po & Beinbeuger', 'Körpergewicht', 3, 12, 20, 2.5, 60, 'k'],
  ['glute_bridge_ein', 'Glute Bridge einbeinig', 'Po & Beinbeuger', 'Körpergewicht', 3, 10, 15, 2.5, 90, 'k'],
  ['pull_through', 'Pull-Through am Kabel', 'Po & Beinbeuger', 'Kabel', 3, 12, 15, 2.5, 90],
  ['glute_kabel', 'Glute Kickbacks am Kabel', 'Po & Beinbeuger', 'Kabel', 3, 12, 15, 2.5, 90],
  ['donkey_kicks', 'Donkey Kicks', 'Po & Beinbeuger', 'Körpergewicht', 3, 12, 20, 2.5, 90, 'k'],
  ['beinbeuger_liegend', 'Beinbeuger liegend', 'Po & Beinbeuger', 'Maschine', 3, 10, 15, 2.5, 60],
  ['beinbeuger_sitzend', 'Beinbeuger sitzend', 'Po & Beinbeuger', 'Maschine', 3, 10, 15, 2.5, 60],
  ['beinbeuger_steh', 'Beinbeuger stehend', 'Po & Beinbeuger', 'Maschine', 3, 10, 15, 2.5, 90],
  ['beinbeuger_kh', 'Beinbeuger Kurzhantel liegend', 'Po & Beinbeuger', 'Kurzhantel', 3, 10, 15, 1, 90],
  ['nordic', 'Nordic Curls', 'Po & Beinbeuger', 'Körpergewicht', 3, 4, 8, 2.5, 150, 'k'],
  ['abduktoren', 'Abduktorenmaschine', 'Po & Beinbeuger', 'Maschine', 3, 12, 20, 2.5, 60],
  ['abduktion_kabel', 'Beinabspreizen am Kabel', 'Po & Beinbeuger', 'Kabel', 3, 12, 20, 2.5, 90],
  ['reverse_hyper', 'Reverse Hyperextensions', 'Po & Beinbeuger', 'Körpergewicht', 3, 12, 15, 2.5, 90, 'k'],
  ['kb_swing', 'Kettlebell Swings', 'Po & Beinbeuger', 'Kettlebell', 3, 12, 20, 4, 60],
  ['kh_swing', 'Kurzhantel-Swings', 'Po & Beinbeuger', 'Kurzhantel', 3, 12, 20, 2, 90],
  ['waden_stehend', 'Wadenheben stehend', 'Waden', 'Maschine', 4, 10, 15, 5, 60],
  ['waden_sitzend', 'Wadenheben sitzend', 'Waden', 'Maschine', 3, 12, 20, 2.5, 60],
  ['waden_presse', 'Wadenheben an der Beinpresse', 'Waden', 'Maschine', 3, 12, 20, 5, 60],
  ['waden_kh', 'Wadenheben Kurzhantel', 'Waden', 'Kurzhantel', 4, 12, 20, 2, 90],
  ['waden_kh_sitz', 'Wadenheben sitzend Kurzhantel', 'Waden', 'Kurzhantel', 3, 12, 20, 2, 90],
  ['waden_ein', 'Wadenheben einbeinig', 'Waden', 'Körpergewicht', 3, 10, 20, 2.5, 90, 'k'],
  ['waden_bw', 'Wadenheben ohne Gewicht', 'Waden', 'Körpergewicht', 3, 15, 25, 2.5, 90, 'k'],
  ['waden_lh', 'Wadenheben Langhantel', 'Waden', 'Langhantel', 3, 10, 15, 2.5, 90, 'b'],
  ['waden_multi', 'Wadenheben Multipresse', 'Waden', 'Maschine', 3, 10, 15, 5, 90],
  ['tibialis', 'Schienbeinheben', 'Waden', 'Körpergewicht', 3, 15, 25, 2.5, 90, 'k'],
  ['crunches', 'Crunches', 'Rumpf', 'Körpergewicht', 3, 12, 20, 2.5, 45, 'k'],
  ['crunch_gewicht', 'Crunches mit Gewicht', 'Rumpf', 'Kurzhantel', 3, 10, 15, 1, 60],
  ['situps', 'Sit-ups', 'Rumpf', 'Körpergewicht', 3, 12, 20, 2.5, 60, 'k'],
  ['situps_schraeg', 'Sit-ups auf der Schrägbank', 'Rumpf', 'Körpergewicht', 3, 10, 15, 2.5, 60, 'k'],
  ['kabelcrunch', 'Kabel-Crunches', 'Rumpf', 'Kabel', 3, 10, 15, 2.5, 60],
  ['beinheben', 'Beinheben hängend', 'Rumpf', 'Körpergewicht', 3, 8, 15, 2.5, 60, 'k'],
  ['knieheben', 'Knieheben hängend', 'Rumpf', 'Körpergewicht', 3, 10, 15, 2.5, 60, 'k'],
  ['toes_to_bar', 'Toes to Bar', 'Rumpf', 'Körpergewicht', 3, 5, 12, 2.5, 60, 'k'],
  ['ab_roller', 'Ab-Roller', 'Rumpf', 'Körpergewicht', 3, 8, 15, 2.5, 60, 'k'],
  ['russian_twist', 'Russian Twists', 'Rumpf', 'Körpergewicht', 3, 12, 20, 2.5, 45, 'k'],
  ['russian_kh', 'Russian Twists mit Gewicht', 'Rumpf', 'Kurzhantel', 3, 12, 20, 1, 60],
  ['seitbeugen', 'Seitbeugen Kurzhantel', 'Rumpf', 'Kurzhantel', 3, 12, 20, 2, 60],
  ['pallof', 'Pallof Press', 'Rumpf', 'Kabel', 3, 10, 15, 2.5, 45],
  ['plank', 'Unterarmstütz (Plank)', 'Rumpf', 'Körpergewicht', 3, 30, 60, 2.5, 60, 'ks'],
  ['seitstuetz', 'Seitstütz', 'Rumpf', 'Körpergewicht', 2, 20, 45, 2.5, 45, 'ks'],
  ['seitstuetz_heben', 'Seitstütz mit Hüftheben', 'Rumpf', 'Körpergewicht', 2, 10, 20, 2.5, 60, 'k'],
  ['plank_tippen', 'Plank mit Schultertippen', 'Rumpf', 'Körpergewicht', 3, 16, 30, 2.5, 60, 'k'],
  ['copenhagen', 'Copenhagen Plank', 'Rumpf', 'Körpergewicht', 2, 15, 30, 2.5, 60, 'ks'],
  ['hollow_hold', 'Hollow Hold', 'Rumpf', 'Körpergewicht', 3, 20, 40, 2.5, 45, 'ks'],
  ['l_sit', 'L-Sit', 'Rumpf', 'Körpergewicht', 3, 10, 30, 2.5, 60, 'ks'],
  ['beinheben_liegend', 'Beinheben liegend', 'Rumpf', 'Körpergewicht', 3, 10, 20, 2.5, 45, 'k'],
  ['reverse_crunch', 'Reverse Crunches', 'Rumpf', 'Körpergewicht', 3, 10, 20, 2.5, 45, 'k'],
  ['v_ups', 'Klappmesser', 'Rumpf', 'Körpergewicht', 3, 10, 15, 2.5, 60, 'k'],
  ['flutter', 'Flutter Kicks', 'Rumpf', 'Körpergewicht', 3, 20, 40, 2.5, 60, 'ks'],
  ['dead_bug', 'Dead Bug', 'Rumpf', 'Körpergewicht', 3, 10, 20, 2.5, 60, 'k'],
  ['bird_dog', 'Bird Dog', 'Rumpf', 'Körpergewicht', 3, 10, 20, 2.5, 60, 'k'],
  ['fersentippen', 'Fersentippen', 'Rumpf', 'Körpergewicht', 3, 16, 30, 2.5, 60, 'k'],
  ['fahrrad_crunch', 'Fahrrad-Crunches', 'Rumpf', 'Körpergewicht', 3, 16, 30, 2.5, 45, 'k'],
  ['knieheben_dip', 'Knieheben am Dip-Barren', 'Rumpf', 'Körpergewicht', 3, 10, 15, 2.5, 60, 'k'],
  ['beinheben_dip', 'Beinheben am Dip-Barren', 'Rumpf', 'Körpergewicht', 3, 8, 15, 2.5, 60, 'k'],
  ['mountain_climbers', 'Mountain Climbers', 'Rumpf', 'Körpergewicht', 3, 20, 40, 2.5, 45, 'k'],
  ['bauchmaschine', 'Bauchmaschine', 'Rumpf', 'Maschine', 3, 10, 15, 2.5, 60],
  ['rotation_maschine', 'Rumpfrotation Maschine', 'Rumpf', 'Maschine', 3, 12, 15, 2.5, 60],
  ['dragon_flag', 'Dragon Flags', 'Rumpf', 'Körpergewicht', 3, 4, 8, 2.5, 60, 'k'],
  ['holzhacker', 'Holzhacker am Kabel', 'Rumpf', 'Kabel', 3, 10, 15, 2.5, 45],
  ['power_clean', 'Umsetzen', 'Ganzkörper', 'Langhantel', 5, 3, 5, 2.5, 150, 'b'],
  ['hang_clean', 'Umsetzen aus dem Hang', 'Ganzkörper', 'Langhantel', 4, 3, 5, 2.5, 180, 'b'],
  ['clean_jerk', 'Umsetzen und Stoßen', 'Ganzkörper', 'Langhantel', 4, 2, 4, 2.5, 180, 'b'],
  ['reissen', 'Reißen', 'Ganzkörper', 'Langhantel', 4, 2, 4, 2.5, 180, 'b'],
  ['kh_reissen', 'Reißen Kurzhantel einarmig', 'Ganzkörper', 'Kurzhantel', 3, 6, 10, 2, 150],
  ['thruster', 'Thruster', 'Ganzkörper', 'Langhantel', 3, 6, 10, 2.5, 120, 'b'],
  ['thruster_kh', 'Thruster Kurzhantel', 'Ganzkörper', 'Kurzhantel', 3, 8, 12, 2, 120],
  ['kh_clean_press', 'Kurzhantel Clean & Press', 'Ganzkörper', 'Kurzhantel', 3, 6, 10, 2, 150],
  ['kb_clean_press', 'Kettlebell Clean & Press', 'Ganzkörper', 'Kettlebell', 3, 6, 10, 4, 90],
  ['kb_snatch', 'Kettlebell Snatch', 'Ganzkörper', 'Kettlebell', 3, 6, 10, 4, 150],
  ['turkish', 'Turkish Get-up', 'Ganzkörper', 'Kettlebell', 3, 2, 5, 4, 180],
  ['burpees', 'Burpees', 'Ganzkörper', 'Körpergewicht', 3, 8, 15, 2.5, 150, 'k'],
  ['bear_crawl', 'Bärengang', 'Ganzkörper', 'Körpergewicht', 3, 20, 40, 2.5, 90, 'ks'],
  ['hampelmann', 'Hampelmänner', 'Ganzkörper', 'Körpergewicht', 3, 30, 60, 2.5, 90, 'ks'],
  ['seilspringen', 'Seilspringen', 'Ganzkörper', 'Körpergewicht', 3, 60, 120, 2.5, 90, 'ks']
];
// Grundübungen: mehrgelenkig, viel Muskelmasse, brauchen längere Pausen
const COMPOUND = new Set(["bankdruecken", "schraegbank_lh", "negativbank", "bank_kh", "schraeg_kh", "brustpresse", "liegestuetz", "dips", "klimmzuege", "chinups", "rudern_hang", "latziehen", "latziehen_eng", "lh_rudern", "kh_rudern", "kabelrudern", "tbar", "kreuzheben", "ohp", "kh_schulter", "schulter_maschine", "arnold", "landmine", "enges_bank", "bankdips", "kniebeuge", "frontkniebeuge", "beinpresse", "hackenschmidt", "goblet", "ausfallschritte", "bulgarian", "stepups", "rumaenisch", "rumaenisch_kh", "sumo", "hip_thrust", "kb_swing", "power_clean", "thruster", "kb_clean_press", "bank_multi", "schraeg_multi", "negativ_kh", "boden_kh", "squeeze_press", "schraeg_presse", "negativ_presse", "liegestuetz_knie", "liegestuetz_hand", "liegestuetz_fuss", "liegestuetz_klatsch", "klimm_neutral", "klimm_weit", "klimm_band", "klimm_negativ", "muscle_up", "latziehen_unter", "latziehen_ein", "pendlay", "kh_rudern_beide", "kh_rudern_bank", "renegade", "kabelrudern_weit", "kabelrudern_ein", "rudern_maschine", "kreuzheben_kh", "kreuzheben_trap", "rack_pulls", "ohp_sitzend", "push_press", "kh_schulter_steh", "kh_schulter_ein", "kb_schulter", "schulter_multi", "pike", "handstand_push", "enges_bank_kh", "dip_maschine", "liegestuetz_eng", "box_squat", "kniebeuge_multi", "kniebeuge_kh", "kniebeuge_bw", "beinpresse_ein", "pendulum", "sumo_squat", "ausfall_rueck", "ausfall_gehend", "ausfall_seit", "ausfall_lh", "ausfall_bw", "split_squat", "pistol", "jump_squat", "box_jumps", "rumaenisch_ein", "kreuzheben_gestreckt", "good_mornings", "sumo_kh", "hip_thrust_kh", "hip_thrust_maschine", "pull_through", "kh_swing", "hang_clean", "clean_jerk", "reissen", "kh_reissen", "thruster_kh", "kh_clean_press", "kb_snatch", "turkish", "burpees", "bear_crawl"]);
// einarmig / einseitig: Wiederholungen je Satz für links und rechts getrennt
const UNILATERAL = new Set(["kh_rudern", "konzentration", "bulgarian", "stepups", "seitstuetz", "holzhacker", "latziehen_ein", "renegade", "kabelrudern_ein", "kh_schulter_ein", "kb_schulter", "seitheben_ein", "aussenrot_kh", "aussenrot_kabel", "hammer_quer", "kabelcurls_ein", "bayesian", "scott_kh", "pushdown_ein", "ueberkopf_kh_ein", "kickbacks_kabel", "beinpresse_ein", "split_squat", "pistol", "beinstrecker_ein", "rumaenisch_ein", "glute_bridge_ein", "glute_kabel", "donkey_kicks", "beinbeuger_steh", "abduktion_kabel", "waden_ein", "seitbeugen", "seitstuetz_heben", "copenhagen", "rotation_maschine", "kh_reissen", "kb_snatch", "turkish"]);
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
/* ---------- Geräte ----------
   Dieselbe Übung an verschiedenen Geräten. Jede Variante ist eine eigene Übung mit eigenen Gewichten und eigenem Verlauf,
   weil die Kilo-Angaben an Maschinen, Kabeln und freien Gewichten nicht vergleichbar sind. */
const DEVICES = [
  { Langhantel: 'bankdruecken', Kurzhantel: 'bank_kh', Maschine: 'brustpresse', Multipresse: 'bank_multi' },
  { Langhantel: 'schraegbank_lh', Kurzhantel: 'schraeg_kh', Maschine: 'schraeg_presse', Multipresse: 'schraeg_multi' },
  { Langhantel: 'negativbank', Kurzhantel: 'negativ_kh', Maschine: 'negativ_presse' },
  { Kurzhantel: 'fliegende', Maschine: 'butterfly', Kabel: 'cable_cross' },
  { Langhantel: 'ohp', 'Langhantel sitzend': 'ohp_sitzend', Kurzhantel: 'kh_schulter', 'Kurzhantel stehend': 'kh_schulter_steh', Maschine: 'schulter_maschine', Multipresse: 'schulter_multi' },
  { Kurzhantel: 'kh_schulter_ein', Kettlebell: 'kb_schulter' },
  { Kurzhantel: 'seitheben', Maschine: 'seitheben_maschine', Kabel: 'seitheben_kabel' },
  { Kurzhantel: 'frontheben', Kabel: 'frontheben_kabel' },
  { Kurzhantel: 'reverse_fly', Maschine: 'reverse_butterfly', Kabel: 'reverse_fly_kabel' },
  { 'SZ-Stange': 'aufrecht_rudern', Kurzhantel: 'aufrecht_kh', Kabel: 'aufrecht_kabel' },
  { Kurzhantel: 'aussenrot_kh', Kabel: 'aussenrot_kabel' },
  { Langhantel: 'shrugs_lh', Kurzhantel: 'shrugs' },
  { Langhantel: 'lh_rudern', Kurzhantel: 'kh_rudern_beide', 'Kurzhantel einarmig': 'kh_rudern', Maschine: 'rudern_maschine', Kabel: 'kabelrudern' },
  { Kurzhantel: 'ueberzuege_kh', Kabel: 'ueberzuege_kabel' },
  { Langhantel: 'kreuzheben', Kurzhantel: 'kreuzheben_kh', 'Trap-Bar': 'kreuzheben_trap' },
  { Langhantel: 'lh_curls', 'SZ-Stange': 'sz_curls', Kurzhantel: 'kh_curls', Maschine: 'bizeps_maschine', Kabel: 'kabelcurls' },
  { 'SZ-Stange': 'scottcurls', Kurzhantel: 'scott_kh' },
  { Kurzhantel: 'hammercurls', 'Kabel (Seil)': 'hammer_seil' },
  { Kabel: 'pushdown', 'Kabel (Seil)': 'pushdown_seil', Maschine: 'trizeps_maschine' },
  { Kabel: 'ueberkopf_kabel', Kurzhantel: 'ueberkopf_kh' },
  { 'SZ-Stange': 'french_press', Kurzhantel: 'french_kh' },
  { Langhantel: 'enges_bank', Kurzhantel: 'enges_bank_kh' },
  { Kurzhantel: 'kickbacks', Kabel: 'kickbacks_kabel' },
  { 'SZ-Stange': 'reverse_curls', Kurzhantel: 'reverse_curls_kh' },
  { Langhantel: 'handgelenk_lh', Kurzhantel: 'handgelenk' },
  { Langhantel: 'kniebeuge', Kurzhantel: 'kniebeuge_kh', Multipresse: 'kniebeuge_multi', 'Ohne Gewicht': 'kniebeuge_bw' },
  { Langhantel: 'ausfall_lh', Kurzhantel: 'ausfallschritte', 'Ohne Gewicht': 'ausfall_bw' },
  { Langhantel: 'rumaenisch', Kurzhantel: 'rumaenisch_kh' },
  { Langhantel: 'sumo', Kurzhantel: 'sumo_kh' },
  { Langhantel: 'hip_thrust', Kurzhantel: 'hip_thrust_kh', Maschine: 'hip_thrust_maschine' },
  { Kurzhantel: 'beinbeuger_kh', Maschine: 'beinbeuger_liegend' },
  { Maschine: 'abduktoren', Kabel: 'abduktion_kabel' },
  { Langhantel: 'waden_lh', Kurzhantel: 'waden_kh', Maschine: 'waden_stehend', Multipresse: 'waden_multi', 'Ohne Gewicht': 'waden_bw' },
  { Kurzhantel: 'waden_kh_sitz', Maschine: 'waden_sitzend' },
  { 'Ohne Gewicht': 'crunches', 'Mit Gewicht': 'crunch_gewicht', Maschine: 'bauchmaschine', Kabel: 'kabelcrunch' },
  { 'Ohne Gewicht': 'russian_twist', 'Mit Gewicht': 'russian_kh' },
  { Kettlebell: 'kb_swing', Kurzhantel: 'kh_swing' },
  { Langhantel: 'thruster', Kurzhantel: 'thruster_kh' },
  { Kettlebell: 'kb_clean_press', Kurzhantel: 'kh_clean_press' }
].map(o => Object.entries(o).map(([label, id]) => ({ label, id })));
const DEV_BY = {}; DEVICES.forEach(f => f.forEach(v => { DEV_BY[v.id] = f; }));
const devicesOf = id => DEV_BY[id] || null;
const devLabel = id => { const f = DEV_BY[id], v = f && f.find(x => x.id === id); return v ? v.label : ''; };
/* Übung aus Plan oder Training auf ein anderes Gerät umstellen: eigene Einstellungen bleiben, reine Standardwerte kommen vom neuen Gerät */
function toDevice(c, id) {
  const a = libEx(c.id), b = libEx(id); if (!a || !b) return c;
  const std = k => c[k] == null || c[k] === a[k], n = { ...c, id: b.id, bar: b.bar, bw: b.bw, group: b.group };
  if (std('name')) n.name = b.name;
  if (std('lo') && std('hi')) { n.lo = b.lo; n.hi = b.hi; }
  if (std('inc')) n.inc = b.inc;
  if (exTyp(c) === a.typ) n.typ = b.typ;
  if (!!c.uni === a.uni) n.uni = b.uni;
  if (!isManual(c)) { n.rest = stdRest(n); n.restManual = false; }
  return n;
}

/* ---------- Übungssuche ----------
   Findet auch Umschreibungen, englische Namen, Mehrzahl und kleine Tippfehler („Seitenheben mit Freihanteln“). */
const sNorm = x => String(x).toLowerCase().replace(/ß/g, 'ss').replace(/[’'´`]/g, '');
const sPlain = x => sNorm(x).normalize('NFD').replace(/[\u0300-\u036f]/g, '');
const sText = x => { const a = sPlain(x), b = sNorm(x).replace(/ä/g, 'ae').replace(/ö/g, 'oe').replace(/ü/g, 'ue'); return [a, a.replace(/-/g, ''), a.replace(/-/g, ' '), b].join(' '); };
const S_STOP = new Set(['mit', 'am', 'an', 'der', 'die', 'das', 'den', 'dem', 'auf', 'im', 'in', 'und', 'fur', 'fuer', 'zum', 'zur', 'bei', 'mein', 'meine']);
const _sHay = new Map();
function searchHay(x) {
  const k = [x.id, x.name, x.group, x.eq].join('|'); let h = _sHay.get(k);
  if (!h) { const n = sText(x.name); h = { name: n, all: [n, sText([gLabel(x.group), x.group, x.eq, GROUP_SYN[x.group] || '', EQ_SYN[x.eq] || '', ALIAS[x.id] || ''].join(' '))].join(' ') }; h.words = [...new Set(h.all.split(/[^a-z0-9]+/).filter(w => w.length > 2))]; _sHay.set(k, h); }
  return h;
}
function searchWords(q) { const w = sPlain(q).split(/[^a-z0-9]+/).filter(Boolean), k = w.filter(x => !S_STOP.has(x)); return k.length ? k : w; }
/* Anzahl der Tippfehler zwischen zwei Wörtern, bricht ab max ab */
function typos(a, b, max) {
  if (Math.abs(a.length - b.length) > max) return max + 1;
  let p = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) { const c = [i]; for (let j = 1; j <= b.length; j++) c[j] = Math.min(p[j] + 1, c[j - 1] + 1, p[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1)); p = c; }
  return p[b.length];
}
/* Übungen aus list, beste Treffer zuerst: erst Name, dann Muskel, Gerät und andere Namen */
function searchEx(list, q, fuzzy) {
  const ws = searchWords(q); if (!ws.length) return list;
  const hit = (h, w) => h.all.includes(w) || (fuzzy && w.length > 3 && h.words.some(t => typos(w, t, w.length > 7 ? 2 : 1) <= (w.length > 7 ? 2 : 1)));
  const rank = h => (h.name.startsWith(ws.join(' ')) ? 0 : ws.every(w => h.name.includes(w)) ? 1 : ws.some(w => h.name.includes(w)) ? 2 : 3);
  return list.map(x => [x, searchHay(x)]).filter(([, h]) => ws.every(w => hit(h, w))).map(([x, h], i) => [x, rank(h), i]).sort((a, b) => a[1] - b[1] || a[2] - b[2]).map(a => a[0]);
}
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
/* Anzeige für einseitige Übungen, passend zum Muskel */
const uniLabel = e => { const g = exGroup(e); return LEG_GROUPS.includes(g) ? 'einbeinig' : g === 'Rumpf' || g === 'Ganzkörper' ? 'je Seite' : 'einarmig'; };
function setReps(x) { return x.rl != null && x.rr != null ? x.rl + x.rr : x.r || 0; }
/* Grund- oder Isolationsübung: eigene Angabe, sonst Bibliothek, sonst Langhantel/Körpergewicht = Grundübung */
function exTyp(e) { if (e && (e.typ === 'grund' || e.typ === 'iso')) return e.typ; const x = e && libEx(e.id); if (x) return x.typ; return e && (e.bar || e.bw) ? 'grund' : 'iso'; }

/* ---------- Beste Reihenfolge ----------
   Nur feste Regeln aus der Trainingslehre, sonst bleibt deine Reihenfolge:
   Schnellkraft (Ganzkörper) zuerst, Bauch zum Schluss, Grundübungen vor Isolation,
   Hilfsmuskeln nach dem Hauptmuskel (Bizeps nach Rücken, Trizeps und Schulterdrücken nach Brust, Trizeps nach Schulterdrücken),
   gleicher Muskel: schwerere Übung (weniger Wiederholungen) zuerst, beim Bauch Halteübungen ans Ende. */
const ORDER_HELP = { 'Rücken': ['Bizeps', 'Unterarme'], Brust: ['Trizeps', 'Schultern'], Schultern: ['Trizeps'] };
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
const ORDER_SUBJ = { Bizeps: ['Der Bizeps hilft', 'wäre'], Trizeps: ['Der Trizeps hilft', 'wäre'], Unterarme: ['Die Unterarme helfen', 'wären'], Schultern: ['Die Schultern helfen', 'wären'] };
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
  { key: 'push_m', name: 'Push Maschinen', cat: 2, focus: 'Drücken an Maschinen, Trizeps am Kabel', ex: ['brustpresse', 'schraeg_presse', 'schulter_maschine', 'butterfly', 'seitheben_maschine', 'pushdown'] },
  { key: 'push_kh', name: 'Push Kurzhanteln', cat: 2, focus: 'Drücken nur mit Kurzhanteln, gut fürs Hotel', ex: ['bank_kh', 'schraeg_kh', 'kh_schulter', 'fliegende', 'seitheben', 'ueberkopf_kh'] },
  { key: 'pull_m', name: 'Pull Maschinen', cat: 2, focus: 'Ziehen an Maschinen und Kabeln', ex: ['latziehen', 'rudern_maschine', 'kabelrudern', 'reverse_butterfly', 'bizeps_maschine', 'hammer_seil'] },
  { key: 'pull_kh', name: 'Pull Kurzhanteln', cat: 2, focus: 'Ziehen nur mit Kurzhanteln, gut fürs Hotel', ex: ['kh_rudern', 'kh_rudern_bank', 'reverse_fly', 'kh_curls', 'hammercurls', 'shrugs'] },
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


