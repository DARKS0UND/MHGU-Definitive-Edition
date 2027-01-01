//! The HD Project's page: Monkbreh's packs (mhgu-de-core hdproject.rs), a separate mod for the original game, ticked per
//! place in a table. Its pictures come in the release's icons zip: nothing of the game is in this app.

use crate::*;

/// The places and packs of a job: what goes out (with its record) and what comes in.
type Out = (Place, Pack, Record);
type In = (Place, Pack, &'static hdproject::Archive);
/// A pack in a place, by index.
type At = (usize, Pack);

/// A pack as a place holds it.
#[derive(Clone)]
pub struct Here {
    pub held: Held,
    /// its files missing
    pub gone: usize,
}

/// What the player wants in a place.
#[derive(Clone)]
pub struct Want {
    on: [bool; 3],
    /// the menus' controller and language: indices into hdproject's PADS and LANGS
    menus: (usize, usize),
}

/// Each pack's pictures in the icons zip (`<name>_sd.webp`, `<name>_hd.webp`), and what of them the flat box shows.
const PICTURES: [(&str, f32); 3] = [("hd_gear", 0.09), ("hd_monsters", 0.14), ("hd_menus", 0.5)];

pub fn here(p: &Place) -> [Here; 3] {
    hdproject::PACKS.map(|pack| {
        let held = if p.found() { hdproject::held(p, pack) } else { Held::No };
        let gone = if let Held::Ours(r) = &held { hdproject::missing(p, pack, r) } else { 0 };
        Here { held, gone }
    })
}

pub fn page() -> String {
    format!("https://github.com/{}", hdproject::REPO)
}

fn title(pack: Pack) -> String {
    match pack {
        Pack::Gear => tr("Gear & Palicoes"),
        Pack::Monsters => tr("MHGU's monsters"),
        Pack::Menus => tr("Menus & icons"),
    }
}

/// The game language of the window's (GU has no Korean).
fn game_lang(app: &App) -> usize {
    let code = match i18n::LANGS[i18n::index_of(&app.settings.language)].0 {
        "fr" => "fre",
        "de" => "ger",
        "it" => "ita",
        "es" => "spa",
        "zh_CN" => "chs",
        "zh_TW" => "cht",
        _ => "eng",
    };
    hdproject::LANGS.iter().position(|l| *l == code).expect("one of LANGS")
}

/// What the player wants in place `i`: until they say, what it holds, and the gear where nothing is in HD yet and the
/// mod goes (it switches on the mod's own HD textures).
fn want(app: &App, i: usize) -> Want {
    if let Some(w) = app.wants.get(&app.places[i].id()) {
        return w.clone();
    }
    let h = &app.packs[i];
    let mut on = [0, 1, 2].map(|k| matches!(h[k].held, Held::Ours(_)));
    if ticked(app, i) && h.iter().all(|x| x.held == Held::No) {
        on[0] = true;
    }
    let held = if let Held::Ours(r) = &h[2].held { hdproject::menus_of(r) } else { None };
    let pad = if app.places[i].kind == places::Kind::SdCard { 0 } else { 1 };
    Want { on, menus: held.unwrap_or_else(|| (pad, game_lang(app))) }
}

/// Files of it are missing or damaged.
fn broken(app: &App, i: usize, pack: Pack) -> bool {
    app.packs[i][pack as usize].gone > 0 || app.packs_damaged.contains(&(app.places[i].id(), pack))
}

fn archive(w: &Want, pack: Pack) -> &'static hdproject::Archive {
    pack.archive(w.menus.0, w.menus.1)
}

/// What the button does: (out, in), by place index.
fn todo(app: &App) -> (Vec<At>, Vec<At>) {
    let (mut out, mut add) = (vec![], vec![]);
    for i in (0..app.places.len()).filter(|&i| app.places[i].found()) {
        let w = want(app, i);
        for (k, pack) in hdproject::PACKS.into_iter().enumerate() {
            match &app.packs[i][k].held {
                Held::No if w.on[k] => add.push((i, pack)),
                Held::Ours(_) if !w.on[k] => out.push((i, pack)),
                Held::Ours(r) if broken(app, i, pack) || !hdproject::is_current(r, archive(&w, pack)) => {
                    add.push((i, pack))
                }
                _ => {}
            }
        }
    }
    (out, add)
}

fn places_of(l: &[At]) -> Vec<usize> {
    l.iter().map(|x| x.0).collect::<BTreeSet<_>>().into_iter().collect()
}

fn titles(l: &[At]) -> String {
    let t: Vec<String> = hdproject::PACKS.into_iter().filter(|p| l.iter().any(|x| x.1 == *p)).map(title).collect();
    names(&t)
}

/// `same` (packs, places): "Add Gear & Palicoes to Ryujinx"; `mixed` (places) when they do not all get the same packs.
fn line(app: &App, l: &[At], same: fn(&String, &String) -> String, mixed: fn(&String) -> String) -> String {
    let (at, packs) = (places_of(l), hdproject::PACKS.iter().filter(|p| l.iter().any(|x| x.1 == **p)).count());
    let shown = names(&full_names(app, &at));
    if at.len() * packs == l.len() { same(&titles(l), &shown) } else { mixed(&shown) }
}

/// The files `add` needs, once each.
fn archives(app: &App, add: &[At]) -> Vec<&'static hdproject::Archive> {
    let mut v: Vec<&hdproject::Archive> = vec![];
    for &(i, pack) in add {
        let a = archive(&want(app, i), pack);
        if !v.contains(&a) {
            v.push(a);
        }
    }
    v
}

pub fn footer(app: &App) -> Foot {
    if !app.places.iter().any(Place::found) {
        let sub = tr("Add a folder, or insert the SD card and look again.");
        return foot(0, tr("Nowhere to install yet"), sub, tr("Install"), true, false);
    }
    let (out, add) = todo(app);
    if out.is_empty() && add.is_empty() {
        let have: Vec<usize> =
            (0..app.places.len()).filter(|&i| app.packs[i].iter().any(|h| matches!(h.held, Held::Ours(_)))).collect();
        if have.is_empty() {
            return foot(0, tr("Tick what you want"), tr("Nothing is ticked."), tr("Install"), true, false);
        }
        let sub = trf("HD Project {} in {}.", &[&hdproject::VERSION, &names(&full_names(app, &have))]);
        return foot(1, tr("Everything you ticked is there"), sub, tr("Verify files"), false, true);
    }
    let repair = add.iter().all(|&(i, p)| broken(app, i, p));
    let verb = match (add.is_empty(), out.is_empty()) {
        (true, _) => tr("Remove"),
        (_, false) => tr("Apply"),
        _ if repair => tr("Repair"),
        _ => tr("Install"),
    };
    let all: Vec<usize> = places_of(&[out.clone(), add.clone()].concat());
    let run = running_names(app, &all);
    if !run.is_empty() {
        return close_first(&run, verb);
    }
    let mut parts = vec![];
    if !add.is_empty() {
        parts.push(if repair {
            line(app, &add, |t, p| trf("Repair {} in {}", &[t, p]), |p| trf("Repair the packs in {}", &[p]))
        } else {
            line(app, &add, |t, p| trf("Add {} to {}", &[t, p]), |p| trf("Add the ticked packs to {}", &[p]))
        });
    }
    if !out.is_empty() {
        parts.push(line(
            app,
            &out,
            |t, p| trf("Remove {} from {}", &[t, p]),
            |p| trf("Remove the unticked packs from {}", &[p]),
        ));
    }
    let cache = hdproject::cache(&settings::cache_dir());
    let size: u64 = archives(app, &add).iter().filter(|a| !hdproject::cached(a, &cache)).map(|a| a.size).sum();
    let sub = if add.is_empty() {
        tr("Nothing to download")
    } else if size == 0 {
        tr("Nothing to download (in the cache)")
    } else {
        trf("{} to download from {}'s GitHub", &[&human(size), &"Monkbreh"])
    };
    foot(0, parts.join(" · "), format!("{sub} · {}", tr("saves untouched")), verb, true, true)
}

pub fn refresh(app: &App, ui: &AppWindow) {
    ui.set_packs_version(hdproject::VERSION.into());
    let packs: Vec<PackItem> = hdproject::PACKS
        .into_iter()
        .zip(PICTURES)
        .map(|(pack, (name, focus))| {
            let picture = |side: &str| app.pictures.get(&format!("{name}_{side}")).cloned();
            let (sd, hd) = (picture("sd"), picture("hd"));
            PackItem {
                name: title(pack).into(),
                size: human(pack.archive(1, game_lang(app)).size).into(),
                about: match pack {
                    Pack::Gear => tr("Weapons, armor, Palicoes and villagers"),
                    Pack::Monsters => tr("34 of them, such as Savage Deviljho"),
                    Pack::Menus => tr("Menus, icons and minimaps, with your buttons"),
                }
                .into(),
                tip: if pack == Pack::Monsters { monsters() } else { String::new() }.into(),
                has_picture: sd.is_some() && hd.is_some(),
                sd: sd.unwrap_or_default(),
                hd: hd.unwrap_or_default(),
                focus,
            }
        })
        .collect();
    ui.set_packs(model(packs));
    let rows = (0..app.places.len()).map(|i| {
        let w = want(app, i);
        let found = app.places[i].found();
        let cells = [0, 1, 2].map(|k| {
            let h = &app.packs[i][k];
            let hand = h.held == Held::Hand;
            let menus = k == 2 && w.on[k] && !hand && found;
            let caption = match &h.held {
                Held::Hand => tr("yours, kept"),
                Held::Ours(_) if !w.on[k] => tr("will go"),
                Held::Ours(_) if broken(app, i, hdproject::PACKS[k]) => tr("damaged"),
                _ if menus => PADS[w.menus.0].to_string(),
                Held::Ours(r) => r.release.clone(),
                Held::No => String::new(),
            };
            PackCell { on: w.on[k] && found, locked: hand, caption: caption.into(), menus }
        });
        PackRow { enabled: found, cells: model(cells.to_vec()) }
    });
    ui.set_pack_rows(model(rows.collect()));
}

/// What the monsters' pack redraws (its 35 files, by GU's file numbers), as GU names them.
fn monsters() -> String {
    tr(
        "Rathian, Gold Rathian, Blangonga, Rajang, Furious Rajang, Barioth, Deviljho, Savage Deviljho, Uragaan, Crystalbeard Uragaan, Lagiacrus, Royal Ludroth, Agnaktor, Duramboros, Zinogre, Thunderlord Zinogre, Arzuros, Redhelm Arzuros, Lagombi, Snowbaron Lagombi, Brachydios, Shagaru Magala, Ahtal-Ka, Kelbi, Hornetaur, Vespoid, Felyne, Melynx, Blango, Bnahabra, Altaroth, Zamite, Maccao, Moofah",
    )
}

/// hdproject's PADS and LANGS as they call themselves.
const PADS: [&str; 3] = ["Nintendo", "Xbox", "PlayStation"];
const LANGS: [&str; 7] = ["English", "Français", "Deutsch", "Italiano", "Español", "简体中文", "繁體中文"];

pub fn toggle(app: &mut App, ui: &AppWindow, i: usize, k: usize) {
    if app.busy.is_some() || i >= app.places.len() {
        return;
    }
    let mut w = want(app, i);
    w.on[k] = !w.on[k];
    app.wants.insert(app.places[i].id(), w);
    crate::refresh(app, ui);
}

pub fn open_menus(app: &App, ui: &AppWindow, i: usize) {
    let Some(p) = app.places.get(i) else { return };
    let w = want(app, i);
    ui.set_menus_title(trf("Menus & icons for {}", &[&p.full_name()]).into());
    ui.set_menus_pads(strings(PADS.map(String::from).to_vec()));
    ui.set_menus_langs(strings(LANGS.map(String::from).to_vec()));
    ui.set_menus_pad(w.menus.0 as i32);
    ui.set_menus_lang(w.menus.1 as i32);
    ui.set_menus_place(i as i32);
}

pub fn set_menus(app: &mut App, ui: &AppWindow, i: usize, menus: (usize, usize)) {
    if app.busy.is_some() || i >= app.places.len() {
        return;
    }
    let w = Want { menus, ..want(app, i) };
    app.wants.insert(app.places[i].id(), w);
    ui.set_menus_pad(menus.0 as i32);
    ui.set_menus_lang(menus.1 as i32);
    crate::refresh(app, ui);
}

// ------------------------------------------------------------------------------------------ jobs

pub fn go(app: &mut App, ui: &AppWindow) {
    if app.busy.is_some() {
        return;
    }
    // the files may have changed since the window last looked
    app.packs = app.places.iter().map(here).collect();
    let (out, add) = todo(app);
    if out.is_empty() && add.is_empty() {
        return verify(app, ui);
    }
    let list = places_of(&[out.clone(), add.clone()].concat());
    if list.iter().any(|&i| running(app, i)) {
        return;
    }
    let outs: Vec<Out> = out
        .iter()
        .filter_map(|&(i, pack)| match &app.packs[i][pack as usize].held {
            Held::Ours(r) => Some((app.places[i].clone(), pack, r.clone())),
            _ => None,
        })
        .collect();
    let ins: Vec<In> =
        add.iter().map(|&(i, pack)| (app.places[i].clone(), pack, archive(&want(app, i), pack))).collect();
    let files = archives(app, &add);
    let total = files.iter().map(|a| a.size).sum();
    let skip = files.iter().all(|a| hdproject::cached(a, &hdproject::cache(&settings::cache_dir())));
    app.busy = Some(new_busy(Job::Packs, list, if skip { Stage::Install } else { Stage::Download }, total, false));
    app.info = None;
    app.cancel.store(false, Ordering::Relaxed);
    crate::refresh(app, ui);
    let cancel = app.cancel.clone();
    let done = if add.is_empty() {
        (trf("Removed from {}.", &[&names(&full_names(app, &places_of(&out)))]), titles(&out))
    } else {
        (trf("The original game is in HD in {}.", &[&names(&full_names(app, &places_of(&add)))]), titles(&add))
    };
    let touched: Vec<(String, Pack)> = [out, add].concat().iter().map(|&(i, p)| (app.places[i].id(), p)).collect();
    std::thread::spawn(move || {
        let res = run(&outs, &ins, &files, skip, &cancel);
        let _ = std::fs::remove_dir_all(unpacked());
        later(move |app, ui| {
            if matches!(res, Ok(End::Done)) {
                app.packs_damaged.retain(|k| !touched.contains(k));
            }
            finished(app, ui, res, done)
        });
    });
}

/// Where an archive is unpacked before its files go into the places.
fn unpacked() -> PathBuf {
    hdproject::cache(&settings::cache_dir()).join("unpacked")
}

enum End {
    Done,
    /// this pack's file is not the one the installer knows: nothing was touched
    Changed(Pack),
}

/// Download every file first, so that one that fails or changed leaves the places as they were; then take packs out,
/// and unpack each file once for all its places.
fn run(
    outs: &[Out],
    ins: &[In],
    files: &[&'static hdproject::Archive],
    skip: bool,
    cancel: &AtomicBool,
) -> Result<End, (String, String)> {
    let say = |stage: Stage, what: String, frac: f32, bytes: u64| {
        later(move |app, ui| {
            if let Some(b) = &mut app.busy {
                (b.stage, b.what, b.frac, b.bytes) = (stage, what, frac, bytes);
            }
            crate::footer(app, ui);
        })
    };
    let title_of = |a: &hdproject::Archive| ins.iter().find(|x| x.2 == a).map_or_else(String::new, |x| title(x.1));
    let (src, cache) = (Source::hd_project(), hdproject::cache(&settings::cache_dir()));
    let total: u64 = files.iter().map(|a| a.size).sum();
    let (mut before, mut got) = (0, vec![]);
    for a in files {
        let what = trf("Downloading {}", &[&title_of(a)]);
        let start = before;
        let step = throttled(|f| {
            let all = start + (f as f64 * a.size as f64) as u64;
            say(Stage::Download, what.clone(), all as f32 / total as f32 * 0.85, all);
        });
        match hdproject::fetch(&src, a, &cache, &step, cancel).map_err(|e| (what.clone(), e))? {
            Some(z) => got.push(z),
            None => {
                let pack = ins.iter().find(|x| x.2 == *a).map_or(Pack::Gear, |x| x.1);
                return Ok(End::Changed(pack));
            }
        }
        before += a.size;
    }
    for (place, pack, r) in outs {
        let what = trf("Removing {} from {}", &[&title(*pack), &place.full_name()]);
        say(Stage::Install, what.clone(), 0.0, 0);
        hdproject::remove(place, *pack, r).map_err(|e| (what, e))?;
    }
    // each file's share of the bar: half unpacking, half its places
    let (from, span) = if skip { (0.0, 1.0) } else { (0.85, 0.15) };
    let mut before = 0;
    for (a, z) in files.iter().zip(got) {
        let start = before;
        let bar = |f: f32| from + span * (start as f32 + f * a.size as f32) / total as f32;
        let what = trf("Unpacking {}", &[&title_of(a)]);
        let step = throttled(|f| say(Stage::Install, what.clone(), bar(f / 2.0), 0));
        let list = hdproject::unpack(&z, &unpacked(), &step, cancel).map_err(|e| (what.clone(), e))?;
        let to: Vec<&In> = ins.iter().filter(|x| x.2 == *a).collect();
        for (k, (place, pack, _)) in to.iter().enumerate() {
            let what = trf("Installing into {}", &[&place.full_name()]);
            let step =
                throttled(|f| say(Stage::Install, what.clone(), bar(0.5 + (k as f32 + f) / to.len() as f32 / 2.0), 0));
            hdproject::install(place, *pack, a, &unpacked(), &list, &step, cancel).map_err(|e| (what.clone(), e))?;
        }
        before += a.size;
    }
    Ok(End::Done)
}

fn finished(app: &mut App, ui: &AppWindow, res: Result<End, (String, String)>, done: (String, String)) {
    app.busy = None;
    if app.quit_when_done {
        let _ = slint::quit_event_loop();
        return;
    }
    reread_places(app);
    match res {
        Ok(End::Done) => {
            app.info = Some(Info { tone: 1, title: done.0, text: format!("{}.", done.1), action: None });
        }
        Ok(End::Changed(pack)) => {
            app.info = Some(Info {
                tone: 2,
                title: trf("{}: not the file this installer knows.", &[&title(pack)]),
                text: trf("It changed on {}'s GitHub. Nothing was installed.", &[&"Monkbreh"]),
                action: Some((tr("Open GitHub"), Do::Page(format!("{}/releases", page())))),
            });
        }
        Err((_, e)) if e == tr("Cancelled") => {
            let text = tr("A pack is whole or not there; what was done before stays.");
            app.info = Some(Info { tone: 0, title: tr("Cancelled."), text, action: None });
        }
        Err((what, e)) => {
            app.last_error = format!("{what}: {e}");
            app.info = Some(Info { tone: 3, title: format!("{what}."), text: e, action: None });
        }
    }
    refresh_all(app, ui);
}

fn verify(app: &mut App, ui: &AppWindow) {
    let jobs: Vec<(usize, Place, usize, Record)> = (0..app.places.len())
        .flat_map(|i| (0..3).map(move |k| (i, k)))
        .filter_map(|(i, k)| match &app.packs[i][k].held {
            Held::Ours(r) => Some((i, app.places[i].clone(), k, r.clone())),
            _ => None,
        })
        .collect();
    if jobs.is_empty() {
        return;
    }
    let list = jobs.iter().map(|j| j.0).collect();
    app.busy = Some(new_busy(Job::VerifyPacks, list, Stage::Install, 0, false));
    app.info = None;
    app.cancel.store(false, Ordering::Relaxed);
    crate::refresh(app, ui);
    let cancel = app.cancel.clone();
    std::thread::spawn(move || {
        let mut out = vec![];
        for (n, (i, place, k, r)) in jobs.into_iter().enumerate() {
            let step = throttled(|f| {
                later(move |app, ui| {
                    if let Some(b) = &mut app.busy {
                        (b.k, b.frac) = (n, f);
                    }
                    crate::footer(app, ui);
                })
            });
            match apply::verify(&place, hdproject::PACKS[k].folder(), &r, &step, &cancel) {
                Ok(bad) => out.push((i, k, bad.values().sum::<usize>())),
                Err(e) => return later(move |app, ui| verified(app, ui, Err(e))),
            }
        }
        later(move |app, ui| verified(app, ui, Ok(out)));
    });
}

/// `res`: the damaged files per (place, pack).
fn verified(app: &mut App, ui: &AppWindow, res: Result<Vec<(usize, usize, usize)>, String>) {
    app.busy = None;
    if app.quit_when_done {
        let _ = slint::quit_event_loop();
        return;
    }
    app.info = Some(match res {
        Ok(list) => {
            let n: usize = list.iter().map(|x| x.2).sum();
            let all: BTreeSet<usize> = list.iter().filter(|x| n == 0 || x.2 > 0).map(|x| x.0).collect();
            let shown = names(&full_names(app, &all.into_iter().collect::<Vec<_>>()));
            for (i, k, bad) in list {
                let at = (app.places[i].id(), hdproject::PACKS[k]);
                if bad > 0 {
                    app.packs_damaged.insert(at)
                } else {
                    app.packs_damaged.remove(&at)
                };
            }
            if n == 0 {
                let text = trf("{}: checked against the install record.", &[&shown]);
                Info { tone: 1, title: tr("All files are intact."), text, action: None }
            } else {
                let what = trn("{} file damaged or missing.", "{} files damaged or missing.", n);
                let text = tr("Repair puts them back");
                Info { tone: 2, title: trf("{}: {}", &[&shown, &what]), text: format!("{text}."), action: None }
            }
        }
        // the only error: the check was stopped
        Err(e) => Info { tone: 0, title: format!("{e}."), text: tr("Nothing was changed."), action: None },
    });
    crate::refresh(app, ui);
}
