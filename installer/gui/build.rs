//! The window (ui/app.slint, Fluent style: it follows the system's light / dark) with its translations bundled from
//! the repository's lang/installer_<code>.toml (installer/tools/i18n.py keeps them in step; src/i18n.rs reads the same
//! files for the Rust strings), and on Windows the icon and the DPI-aware manifest.

use std::collections::BTreeMap;
use std::fs;
use std::path::{Path, PathBuf};

/// Slint bundles only gettext catalogs, <folder>/<code>/LC_MESSAGES/<crate>.po: the .toml files as such a folder.
fn catalogs() -> PathBuf {
    let out = Path::new(&std::env::var("OUT_DIR").unwrap()).join("lang");
    let quote = |s: &str| s.replace('\\', r"\\").replace('"', "\\\"").replace('\n', r"\n").replace('\t', r"\t");
    for file in fs::read_dir("../../lang").unwrap() {
        let path = file.unwrap().path();
        let name = path.file_name().unwrap().to_str().unwrap();
        let Some(code) = name.strip_prefix("installer_").and_then(|n| n.strip_suffix(".toml")) else { continue };
        let texts: BTreeMap<String, String> =
            toml::from_str(&fs::read_to_string(&path).unwrap()).unwrap_or_else(|e| panic!("lang/{name}: {e}"));
        let po: String =
            texts.iter().map(|(en, t)| format!("msgid \"{}\"\nmsgstr \"{}\"\n\n", quote(en), quote(t))).collect();
        let to = out.join(code).join("LC_MESSAGES/mhgu-de-installer.po");
        // cargo watches this folder too (slint_build): a file written at each build would make each build a full one
        if fs::read_to_string(&to).ok().as_ref() != Some(&po) {
            fs::create_dir_all(to.parent().unwrap()).unwrap();
            fs::write(&to, po).unwrap();
        }
    }
    out
}

fn main() {
    let config = slint_build::CompilerConfiguration::new()
        .with_bundled_translations(catalogs())
        .with_default_translation_context(slint_build::DefaultTranslationContext::None)
        .with_style("fluent".into());
    slint_build::compile_with_config("ui/app.slint", config).unwrap();
    println!("cargo:rerun-if-changed=../../lang");
    if std::env::var("CARGO_CFG_TARGET_OS").as_deref() == Ok("windows") {
        let mut res = winresource::WindowsResource::new();
        res.set_manifest(include_str!("windows/app.manifest"));
        res.set_icon("assets/icon.ico");
        res.compile().unwrap();
    }
}
