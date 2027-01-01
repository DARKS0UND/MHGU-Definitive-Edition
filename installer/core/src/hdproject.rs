//! Monkbreh's MHGU HD Project (github.com/Monkbreh/MHGU-HD-Project): a separate mod that redraws GU's own textures, and
//! what switches on this mod's HD textures (module/hd.c). Its packs are downloaded straight from its GitHub release,
//! never re-hosted, each file against the checksum it had when this installer was made: one that changed installs
//! nothing, as its layout may have changed too.
//!
//! Each pack goes into a mod folder of its own beside the mod's, on an SD card into the `romfs` every mod shares, with
//! an install record (record.rs) like the mod's. A pack the player added by hand is left alone, and so is a file of
//! another mod on an SD card.

use crate::apply::{beside, cancelled, delete_pruning, remove_folder, remove_tree, swap_in};
use crate::i18n::trf;
use crate::manifest::{FileEntry, Kind};
use crate::places::{Layout, Place, TITLE_ID};
use crate::record::{self, Installed, Record};
use crate::source::{Asset, Source, hex, sha256_file};
use sevenz_rust2::{ArchiveReader, Password};
use sha2::{Digest, Sha256};
use std::collections::HashSet;
use std::io::{Read, Write};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, Ordering};

pub const REPO: &str = "Monkbreh/MHGU-HD-Project";
pub const VERSION: &str = "2.4.5";
const TAG: &str = "v.2.4.5";

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum Pack {
    /// weapons, armor, Palicoes, villagers: the one that switches on this mod's HD textures
    Gear,
    Monsters,
    /// menus, icons and minimaps, for one controller and one game language
    Menus,
}

pub const PACKS: [Pack; 3] = [Pack::Gear, Pack::Monsters, Pack::Menus];
/// The controllers and game languages the menus come in, as their files name them.
pub const PADS: [&str; 3] = ["Nintendo", "Xbox", "PS"];
pub const LANGS: [&str; 7] = ["eng", "fre", "ger", "ita", "spa", "chs", "cht"];

/// A file of the release: what it is called without ".7z", its size and sha256.
#[derive(Debug, PartialEq, Eq)]
pub struct Archive {
    pub name: &'static str,
    pub size: u64,
    pub sha256: &'static str,
}

const fn pin(name: &'static str, size: u64, sha256: &'static str) -> Archive {
    Archive { name, size, sha256 }
}

/// The release's files on 2027-01-01. They were replaced in place once (2024-03), hence the checksums.
const ARCHIVES: [Archive; 23] = [
    pin("Main", 648332666, "15501f1648ead1da0e5fc77e5f45c952b8dc6cda8a8a547a8238b3e1610d0bf3"),
    pin("Monsters", 252567318, "48d33fd72dd58e4e4b753d5c2e66b8700b38317c6949a54c05758f3610e6ec73"),
    pin("Nintendo.Layout_chs", 46485990, "dc73a08f0ee0d554a2f048a1484ad9c1eae3310654ddf9c81271b0d9ff44a8b4"),
    pin("Nintendo.Layout_cht", 45776324, "dfce52d09a65c1deb530716284955886cdff300dc88bac2d23d9e708753cdae6"),
    pin("Nintendo.Layout_eng", 48596308, "25cd25f9d7302ba1b9f1d4ffd1dea959eaeb6e280b5884b4ee8df166bb0b8636"),
    pin("Nintendo.Layout_fre", 46648860, "7379d87e958aa2d39ff7dee841f37c9cb34edc88a6264ea46dae74bad614a693"),
    pin("Nintendo.Layout_ger", 46775760, "a4a3734b2cbc29bec6053f09678d02a2cfa30ce6c344e7c8466bc6f7b2e7e96e"),
    pin("Nintendo.Layout_ita", 46765461, "d7f01558ff37e1d43fdee0aef01d98ce8debe98cd8926f282954b39bbba47978"),
    pin("Nintendo.Layout_spa", 45552180, "9dd63ef4d0dcb11caebad52b47fac728610cef9898020d11a02af15356f4633e"),
    pin("PS.Layout_chs", 46394956, "3107bf7f18ab32d41dabd91027b1c20a9ea91e827a4ef1e96d391f85f33c4654"),
    pin("PS.Layout_cht", 47958476, "64a732dd44e90c39bda28fce297564b3698a1404ec4ab4b0597ffc594541a4fd"),
    pin("PS.Layout_eng", 47729621, "76e82cd9b406694dd8cb71f20ce2f67e451eebd47b5062ef40230b462970f2e8"),
    pin("PS.Layout_fre", 46590136, "04307308fe6e0071940753752cdc8ea8641809606f94c9ec4f01807ccadf2298"),
    pin("PS.Layout_ger", 46710337, "420afd2bd13e231fd14e877377c773fc0e5aea2dec028befaf34c80c788ecba6"),
    pin("PS.Layout_ita", 46663095, "9ef14fb0d395a8324ed45f618b4b325f1dd9b16ea2cee6ed7827e055618d696b"),
    pin("PS.Layout_spa", 46183139, "efaf233b34b82067f810bfdbf7b3f9a0be35e8e00cf1c98d7c824c8573a0c12b"),
    pin("Xbox.Layout_chs", 46405761, "48b71e894b99c0262f73ecb8c5ee1ddf11dc64925611f47fc26b524901f31b66"),
    pin("Xbox.Layout_cht", 46443389, "c29df37a2a4c02b7b0209ad1a9d2b7175a876c9fb3da5ac0eec5bdf88f396655"),
    pin("Xbox.Layout_eng", 47749342, "f2fd7bae44b35f49469c3c56b81c875c0fe1a1279301287d0b95a1f5c82b0a3e"),
    pin("Xbox.Layout_fre", 46658466, "a3afcb3ced5fad482c1b57bceadcdfccbfb1303cdce318e045a915efa6becfb0"),
    pin("Xbox.Layout_ger", 46732455, "9139d641fa4fb0487c14efd637f5ae218f50e061ce8777a6dc7b1e8653ab6296"),
    pin("Xbox.Layout_ita", 46727980, "0f8a9e866023fbe7fd02ccd8179f311b9e419a0bca8cadf49048b72b3b6492e9"),
    pin("Xbox.Layout_spa", 46347698, "53cba4eef6deddfb285872fd571b4826860504f6b4c6ce74070e8164d3b74e2e"),
];

/// What a place holds of a pack.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Held {
    No,
    /// Installed by this app.
    Ours(Record),
    /// Added by hand, this pack or another mod of the same files: left alone.
    Hand,
}

impl Pack {
    /// Its name in the install record.
    fn key(self) -> &'static str {
        match self {
            Pack::Gear => "main",
            Pack::Monsters => "monsters",
            Pack::Menus => "layout",
        }
    }

    /// Its mod folder, as the emulators list it.
    pub fn folder(self) -> &'static str {
        match self {
            Pack::Gear => "MHGU HD Project Main",
            Pack::Monsters => "MHGU HD Project Monsters",
            Pack::Menus => "MHGU HD Project Layout",
        }
    }

    /// Its file, the menus' for controller `pad` and language `lang` (indices into PADS and LANGS).
    pub fn archive(self, pad: usize, lang: usize) -> &'static Archive {
        let name = match self {
            Pack::Gear => "Main".to_string(),
            Pack::Monsters => "Monsters".to_string(),
            Pack::Menus => format!("{}.Layout_{}", PADS[pad], LANGS[lang]),
        };
        ARCHIVES.iter().find(|a| a.name == name).expect("every pack, controller and language has its file")
    }

    fn record_path(self, place: &Place) -> PathBuf {
        match place.layout(self.folder()) {
            Layout::ModFolder(d) => d.join(record::FILE),
            Layout::Atmosphere(r) => {
                r.join("atmosphere/contents").join(TITLE_ID).join(format!("mhgu-hd-project-{}.json", self.key()))
            }
        }
    }

    /// Whether the mod folder `d` holds this pack or another mod of the same files.
    fn in_folder(self, d: &Path) -> bool {
        let d = d.join("romfs/nativeNX");
        match self {
            Pack::Gear => upscaled(&d),
            // one monster's own retexture is not the pack
            Pack::Monsters => {
                ["em001_00", "em023_00", "em043_00"].iter().all(|m| d.join(format!("arc/enemy/{m}.arc")).is_file())
            }
            Pack::Menus => d.join("loc/arc/resident.arc").is_file(),
        }
    }
}

/// The controller and language (indices into PADS and LANGS) of the menus that record `r` holds.
pub fn menus_of(r: &Record) -> Option<(usize, usize)> {
    let (pad, lang) = r.packages.get(Pack::Menus.key())?.version.split_once(".Layout_")?;
    Some((PADS.iter().position(|p| *p == pad)?, LANGS.iter().position(|l| *l == lang)?))
}

/// Whether `r` is `a`, of this version.
pub fn is_current(r: &Record, a: &Archive) -> bool {
    r.release == VERSION && r.packages.values().all(|p| p.version == a.name)
}

/// module/hd.c s_ref: an HD texture mod is one that makes any of these textures bigger than GU's (file, its entry, GU's
/// unpacked size).
const REFS: [(&str, &str, u32); 4] = [
    ("arc/player/com/m/001/body.arc", "player\\mod\\m\\pl001\\m_body001_BM", 0x5e34),
    ("arc/player/com/f/001/body.arc", "player\\mod\\f\\pl001\\f_body001_BM", 0x5e34),
    ("arc/weapon/w00/001.arc", "weapon\\w00\\two001\\two001_BM", 0xb438),
    ("arc/weapon/w03/001.arc", "weapon\\w03\\lan001\\lan001_BM", 0xb438),
];

fn upscaled(native: &Path) -> bool {
    REFS.iter().any(|(file, entry, gu)| {
        let mut toc = vec![];
        let read = std::fs::File::open(native.join(file)).and_then(|f| f.take(0xc + 0x50 * 32).read_to_end(&mut toc));
        if read.is_err() || !toc.starts_with(b"ARC\0") {
            return false;
        }
        let size = |e: &[u8; 0x50]| u32::from_le_bytes(e[0x48..0x4c].try_into().unwrap()) & 0x1fff_ffff;
        toc[0xc..]
            .as_chunks::<0x50>()
            .0
            .iter()
            .any(|e| e[..64].split(|b| *b == 0).next() == Some(entry.as_bytes()) && size(e) > *gu)
    })
}

pub fn held(place: &Place, pack: Pack) -> Held {
    if let Ok(b) = std::fs::read(pack.record_path(place)) {
        // one this app cannot read is not its to change
        return serde_json::from_slice::<Record>(&b)
            .ok()
            .filter(|r| r.schema <= record::SCHEMA)
            .map_or(Held::Hand, Held::Ours);
    }
    let by_hand = match place.layout(pack.folder()) {
        Layout::ModFolder(d) => {
            let mods = d.parent().map(Path::to_path_buf).unwrap_or_default();
            let beside = std::fs::read_dir(&mods).into_iter().flatten().flatten().map(|e| e.path());
            // Ryujinx also loads a romfs right in the title's folder
            beside.chain([mods.clone()]).any(|d| pack.in_folder(&d))
        }
        Layout::Atmosphere(r) => pack.in_folder(&r.join("atmosphere/contents").join(TITLE_ID)),
    };
    if by_hand { Held::Hand } else { Held::No }
}

/// The files of record `r` missing from a place, or of another size.
pub fn missing(place: &Place, pack: Pack, r: &Record) -> usize {
    let there = |f: &&FileEntry| {
        std::fs::metadata(place.target(pack.folder(), &f.path)).is_ok_and(|m| m.is_file() && m.len() == f.size)
    };
    r.packages.values().flat_map(|p| &p.files).filter(|f| !there(f)).count()
}

/// The download cache's folder for the HD Project.
pub fn cache(cache: &Path) -> PathBuf {
    cache.join("hd-project")
}

fn file(a: &Archive, dir: &Path) -> PathBuf {
    dir.join(format!("{}.7z", a.name))
}

/// Whether `a` is in `dir`, cache() (its size: fetch() checks its sha256).
pub fn cached(a: &Archive, dir: &Path) -> bool {
    std::fs::metadata(file(a, dir)).is_ok_and(|m| m.len() == a.size)
}

/// `a` downloaded into `dir` unless already there; None when the release's file is not the one this installer knows.
pub fn fetch(
    src: &Source,
    a: &Archive,
    dir: &Path,
    progress: &dyn Fn(u64, u64),
    cancel: &AtomicBool,
) -> Result<Option<PathBuf>, String> {
    let to = file(a, dir);
    if cached(a, dir) && sha256_file(&to).is_ok_and(|h| h == a.sha256) {
        return Ok(Some(to));
    }
    let name = format!("{}.7z", a.name);
    let url = match src {
        Source::GitHub(repo) => format!("https://github.com/{repo}/releases/download/{TAG}/{name}"),
        Source::Local(_) => name.clone(),
    };
    if src.download(&Asset { name, url, size: a.size }, &to, progress, cancel)? != a.sha256 {
        let _ = std::fs::remove_file(&to);
        return Ok(None);
    }
    Ok(Some(to))
}

/// Unpack the archive `from` into `to`, emptied first: its `romfs`, which each archive holds at another depth. Returns
/// its files for the record.
pub fn unpack(
    from: &Path,
    to: &Path,
    progress: &dyn Fn(u64, u64),
    cancel: &AtomicBool,
) -> Result<Vec<FileEntry>, String> {
    remove_tree(to)?;
    let err = |e: &dyn std::fmt::Display| trf("Could not unpack {} ({})", &[&from.display(), e]);
    let mut z = ArchiveReader::open(from, Password::empty()).map_err(|e| err(&e))?;
    let total = z.archive().files.iter().map(|f| f.size()).sum();
    let (mut files, mut done, mut buf) = (vec![], 0, vec![0; 256 * 1024]);
    z.for_each_entries(|e, data| {
        let Some(at) = e.name().find("romfs/").filter(|_| !e.is_directory()) else { return Ok(true) };
        let path = e.name()[at..].to_string();
        let dest = to.join(&path);
        std::fs::create_dir_all(dest.parent().expect("below romfs"))?;
        let (mut out, mut hash, mut size) = (std::fs::File::create(&dest)?, Sha256::new(), 0);
        loop {
            if cancel.load(Ordering::Relaxed) {
                return Ok(false);
            }
            let n = data.read(&mut buf)?;
            if n == 0 {
                break;
            }
            hash.update(&buf[..n]);
            out.write_all(&buf[..n])?;
            size += n as u64;
            progress(done + size, total);
        }
        done += size;
        files.push(FileEntry { path, size, sha256: hex(&hash.finalize()) });
        Ok(true)
    })
    .map_err(|e| err(&e))?;
    cancelled(cancel)?;
    Ok(files)
}

/// Put `a`, unpacked in `from` as `files`, into a place as its `pack`, in place of what it held of it.
pub fn install(
    place: &Place,
    pack: Pack,
    a: &Archive,
    from: &Path,
    files: &[FileEntry],
    progress: &dyn Fn(u64, u64),
    cancel: &AtomicBool,
) -> Result<(), String> {
    let record = |files: Vec<FileEntry>| {
        let mut r = Record::new(VERSION);
        r.packages.insert(pack.key().into(), Installed { version: a.name.into(), kind: Kind::Hd, files });
        r
    };
    let copy = |files: &[FileEntry], to: &dyn Fn(&str) -> PathBuf| {
        let (mut done, total) = (0, files.iter().map(|f| f.size).sum());
        for f in files {
            cancelled(cancel)?;
            let dest = to(&f.path);
            std::fs::create_dir_all(dest.parent().expect("below the place"))
                .and_then(|_| std::fs::copy(from.join(&f.path), &dest))
                .map_err(|e| trf("Could not write {} ({})", &[&dest.display(), &e]))?;
            done += f.size;
            progress(done, total);
        }
        Ok::<_, String>(())
    };
    match place.layout(pack.folder()) {
        Layout::ModFolder(dir) => {
            let staging = beside(&dir, "new")?;
            remove_tree(&staging)?;
            let res = copy(files, &|f| staging.join(f))
                .and_then(|_| record::write(&staging.join(record::FILE), &record(files.to_vec())))
                .and_then(|_| swap_in(&staging, &dir));
            if res.is_err() {
                let _ = std::fs::remove_dir_all(&staging);
            }
            res
        }
        Layout::Atmosphere(_) => {
            if let Held::Ours(r) = held(place, pack) {
                remove(place, pack, &r)?;
            }
            // what is still there is another mod's
            let target = |f: &str| place.target(pack.folder(), f);
            let files: Vec<FileEntry> = files.iter().filter(|f| !target(&f.path).exists()).cloned().collect();
            // the record first: a stopped install is known as ours, and goes or is finished later
            record::write(&pack.record_path(place), &record(files.clone()))?;
            copy(&files, &target)
        }
    }
}

/// Take a pack this app installed (`r`, its record) out of a place.
pub fn remove(place: &Place, pack: Pack, r: &Record) -> Result<(), String> {
    match place.layout(pack.folder()) {
        Layout::ModFolder(dir) => remove_folder(&dir),
        Layout::Atmosphere(root) => {
            let stop = root.join("atmosphere");
            let files: HashSet<&str> = r.packages.values().flat_map(|p| &p.files).map(|f| f.path.as_str()).collect();
            for f in files {
                delete_pruning(&place.target(pack.folder(), f), &stop)?;
            }
            delete_pruning(&pack.record_path(place), &stop)
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::places::Kind as PlaceKind;

    /// 7-Zip's archive (LZMA2, solid, as the release's) of HD/readme.txt, HD/romfs/nativeNX/eng/quest.arc ("quest") and
    /// HD/romfs/nativeNX/loc/arc/resident.arc ("resident").
    const TINY: &str = "377abcaf271c0004c0dd84d3bb00000000000000220000000000000026c5a0eb01000e6e6f71756573747265736964656e74\
         000000813307ae0fcf27f08c07c8437f41b1fafde12db53be2609e6829681fcd2c192b308b1152bdfb830cb8638f6102cb54\
         43a56b5c488d622934d13f8c3a62c65e4e034110891350e8e3ccada1c1082a55586245db9dff90b0eca32aaca2f6c2b87f7f\
         0639543a4bab9d8d5a405163a78060402461195fda53599de840cfd35c359931ce08cc4312cb7b85e43d288662294c1a7853\
         fb5a45d214da7c723e9e69fc83c29000000000170613010980a800070b01000123030101055d001000000c81de0a016e9039\
         8b0000";
    const MENUS: Archive = Archive {
        name: "Xbox.Layout_fre",
        size: 253,
        sha256: "93532d73370a2f6c62bcc7e5bf35656c251e6e69e3cc47807f16c0fbe0f5bc91",
    };
    const RESIDENT: &str = "romfs/nativeNX/loc/arc/resident.arc";

    fn tmp(tag: &str) -> PathBuf {
        let d = std::env::temp_dir().join(format!("mhgu-de-hdproject-{tag}-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&d);
        let bytes: Vec<u8> =
            (0..TINY.len() / 2).map(|i| u8::from_str_radix(&TINY[2 * i..2 * i + 2], 16).unwrap()).collect();
        std::fs::create_dir_all(d.join("release")).unwrap();
        std::fs::write(d.join("release/Xbox.Layout_fre.7z"), bytes).unwrap();
        d
    }

    fn place(kind: PlaceKind, root: PathBuf) -> Place {
        std::fs::create_dir_all(&root).unwrap();
        Place { kind, name: "x".into(), chip: String::new(), root, custom: false }
    }

    fn write(p: PathBuf, data: &[u8]) {
        std::fs::create_dir_all(p.parent().unwrap()).unwrap();
        std::fs::write(p, data).unwrap();
    }

    /// Downloaded and unpacked: (where, its files).
    fn unpacked(d: &Path) -> (PathBuf, Vec<FileEntry>) {
        let (src, no) = (Source::Local(d.join("release")), AtomicBool::new(false));
        let z = fetch(&src, &MENUS, &d.join("cache"), &|_, _| {}, &no).unwrap().unwrap();
        let files = unpack(&z, &d.join("new"), &|_, _| {}, &no).unwrap();
        (d.join("new"), files)
    }

    #[test]
    fn a_pack_goes_in_and_out_of_a_mod_folder() {
        let d = tmp("folder");
        let (from, files) = unpacked(&d);
        assert_eq!(files.len(), 2, "the readme is not the game's");
        let p = place(PlaceKind::Folder, d.join("mods"));
        assert_eq!(held(&p, Pack::Menus), Held::No);
        install(&p, Pack::Menus, &MENUS, &from, &files, &|_, _| {}, &AtomicBool::new(false)).unwrap();
        let Held::Ours(r) = held(&p, Pack::Menus) else { panic!("recorded") };
        assert_eq!((menus_of(&r), is_current(&r, &MENUS)), (Some((1, 1)), true));
        assert!(!is_current(&r, Pack::Menus.archive(0, 1)), "another controller's");
        let file = p.root.join(Pack::Menus.folder()).join(RESIDENT);
        assert_eq!(std::fs::read(&file).unwrap(), b"resident");
        assert_eq!(missing(&p, Pack::Menus, &r), 0);
        std::fs::remove_file(&file).unwrap();
        assert_eq!(missing(&p, Pack::Menus, &r), 1);
        remove(&p, Pack::Menus, &r).unwrap();
        assert_eq!(std::fs::read_dir(&p.root).unwrap().count(), 0, "nothing left beside it");
        std::fs::remove_dir_all(&d).unwrap();
    }

    #[test]
    fn an_sd_card_keeps_the_files_of_other_mods() {
        let d = tmp("sd");
        let (from, files) = unpacked(&d);
        let p = place(PlaceKind::SdCard, d.join("card"));
        let other = p.target("", "romfs/nativeNX/eng/quest.arc");
        write(other.clone(), b"theirs");
        install(&p, Pack::Menus, &MENUS, &from, &files, &|_, _| {}, &AtomicBool::new(false)).unwrap();
        let Held::Ours(r) = held(&p, Pack::Menus) else { panic!("recorded") };
        assert!(p.target("", RESIDENT).is_file());
        remove(&p, Pack::Menus, &r).unwrap();
        assert_eq!(std::fs::read(&other).unwrap(), b"theirs");
        assert!(!p.target("", RESIDENT).exists() && held(&p, Pack::Menus) == Held::No);
        std::fs::remove_dir_all(&d).unwrap();
    }

    #[test]
    fn a_pack_added_by_hand_is_seen() {
        let d = tmp("hand");
        let p = place(PlaceKind::Folder, d.join("mods"));
        write(p.root.join("HD UI").join(RESIDENT), b"x");
        assert_eq!((held(&p, Pack::Menus), held(&p, Pack::Gear)), (Held::Hand, Held::No));
        // the sword's arc: GU's own texture size in a mod that is not HD, then twice as wide
        for (size, want) in [(0xb438u32, Held::No), (0x2b238, Held::Hand)] {
            let mut arc = b"ARC\0\x07\0\x01\0\0\0\0\0".to_vec();
            let mut e = [0; 0x50];
            e[..REFS[2].1.len()].copy_from_slice(REFS[2].1.as_bytes());
            e[0x48..0x4c].copy_from_slice(&(size | 2 << 29).to_le_bytes());
            arc.extend(e);
            write(p.root.join("HD").join("romfs/nativeNX").join(REFS[2].0), &arc);
            assert_eq!(held(&p, Pack::Gear), want);
        }
        std::fs::remove_dir_all(&d).unwrap();
    }

    #[test]
    fn a_file_changed_on_github_is_refused() {
        let d = tmp("changed");
        std::fs::write(d.join("release/Xbox.Layout_fre.7z"), b"another").unwrap();
        let src = Source::Local(d.join("release"));
        let got = fetch(&src, &MENUS, &d.join("cache"), &|_, _| {}, &AtomicBool::new(false)).unwrap();
        assert!(got.is_none() && !cached(&MENUS, &d.join("cache")));
        std::fs::remove_dir_all(&d).unwrap();
    }

    #[test]
    fn every_pack_has_its_file() {
        for pad in 0..PADS.len() {
            for lang in 0..LANGS.len() {
                assert!(PACKS.iter().all(|p| p.archive(pad, lang).sha256.len() == 64));
            }
        }
    }
}
