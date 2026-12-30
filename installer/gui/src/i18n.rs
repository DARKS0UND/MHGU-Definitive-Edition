//! Interface languages, MHGU_Editor's set. The .slint files' @tr() strings and the Rust side's tr() (core and gui)
//! share one file per language, the repository's lang/installer_<code>.toml (installer/tools/i18n.py keeps them in
//! step): Slint bundles them at build time (build.rs), the Rust side parses them here. English is the source text; a
//! string left untranslated shows in English.

use std::collections::HashMap;
use std::sync::RwLock;

/// The code in lang/installer_<code>.toml and the language's own name, English first.
pub const LANGS: [(&str, &str); 8] = [
    ("en", "English"),
    ("fr", "Français"),
    ("de", "Deutsch"),
    ("es", "Español"),
    ("it", "Italiano"),
    ("zh_TW", "繁體中文"),
    ("zh_CN", "简体中文"),
    ("ko", "한국어"),
];

macro_rules! texts {
    ($c:literal) => {
        include_str!(concat!("../../../lang/installer_", $c, ".toml"))
    };
}

/// The translations in LANGS order (English has none).
const TEXTS: [&str; 8] =
    ["", texts!("fr"), texts!("de"), texts!("es"), texts!("it"), texts!("zh_TW"), texts!("zh_CN"), texts!("ko")];

static CATALOG: RwLock<Option<HashMap<String, String>>> = RwLock::new(None);

/// English -> translation of a file, translated strings only (build.rs has parsed the same files).
fn parse(texts: &str) -> HashMap<String, String> {
    let mut map: HashMap<String, String> = toml::from_str(texts).unwrap();
    map.retain(|_, t| !t.is_empty());
    map
}

fn lookup(s: &str) -> Option<String> {
    CATALOG.read().ok()?.as_ref()?.get(s).cloned()
}

/// The system's language among LANGS (Chinese by script: Traditional for Hant, Taiwan, Hong Kong, Macao).
pub fn system() -> usize {
    let Some(loc) = sys_locale::get_locale() else { return 0 };
    let mut code = loc.replace('-', "_");
    if code.starts_with("zh") {
        let hant = ["Hant", "TW", "HK", "MO"].iter().any(|t| code.split(['_', '.', '@']).any(|p| p == *t));
        code = if hant { "zh_TW" } else { "zh_CN" }.into();
    }
    let short = code.split(['_', '.', '@']).next().unwrap_or_default().to_string();
    LANGS.iter().position(|(c, _)| *c == code || *c == short).unwrap_or(0)
}

/// Use language `i` of LANGS for both the window and the Rust strings.
pub fn set(i: usize) {
    mhgu_de_core::i18n::set_lookup(lookup);
    let i = i.min(LANGS.len() - 1);
    mhgu_de_core::i18n::set_lang(LANGS[i].0);
    if let Ok(mut c) = CATALOG.write() {
        *c = Some(parse(TEXTS[i]));
    }
    let _ = slint::select_bundled_translation(LANGS[i].0);
}

/// The index of a settings language code ("" = the system's).
pub fn index_of(code: &str) -> usize {
    if code.is_empty() { system() } else { LANGS.iter().position(|(c, _)| *c == code).unwrap_or(0) }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn translations_parse() {
        let m = parse("# note\n\"Install\" = \"Installer\"\n\"a \\\"b\\\"\" = \"« b »\"\n\"Untranslated\" = \"\"\n");
        assert_eq!(m.get("Install").map(String::as_str), Some("Installer"));
        assert_eq!(m.get("a \"b\"").map(String::as_str), Some("« b »"));
        assert!(!m.contains_key("Untranslated"));
        for ((code, _), t) in LANGS.iter().zip(TEXTS).skip(1) {
            assert!(!parse(t).is_empty(), "{code} has its translations");
        }
    }
}
