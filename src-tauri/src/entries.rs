//! Native-only entry queue. No command accepts a filesystem path from the DOM.
use crate::{
    contracts::AppError,
    documents::{DocumentRegistry, DocumentSelection},
};
use serde::Serialize;
use std::{
    collections::VecDeque,
    ffi::OsString,
    path::{Path, PathBuf},
    sync::Mutex,
};

#[derive(Debug, PartialEq)]
pub enum Invocation {
    Open(Vec<PathBuf>),
    Help,
    Version,
}

pub fn parse(
    arguments: impl IntoIterator<Item = OsString>,
    cwd: &Path,
) -> Result<Invocation, String> {
    let mut paths = Vec::new();
    let mut literal = false;
    for argument in arguments {
        if !literal && argument == "--" {
            literal = true;
            continue;
        }
        if !literal && (argument == "--help" || argument == "-h") {
            if paths.is_empty() {
                return Ok(Invocation::Help);
            }
            return Err("Placer les options avant les chemins.".into());
        }
        if !literal && (argument == "--version" || argument == "-V") {
            if paths.is_empty() {
                return Ok(Invocation::Version);
            }
            return Err("Placer les options avant les chemins.".into());
        }
        if !literal && argument.to_string_lossy().starts_with('-') {
            return Err(
                "Option inconnue ; utiliser -- avant un nom commençant par un tiret.".into(),
            );
        }
        let path = PathBuf::from(argument);
        paths.push(if path.is_absolute() {
            path
        } else {
            cwd.join(path)
        });
    }
    Ok(Invocation::Open(paths))
}

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Entry {
    pub selection: Option<DocumentSelection>,
    pub error: Option<AppError>,
    pub ignored_paths: usize,
}
#[derive(Default)]
pub struct EntryQueue(Mutex<VecDeque<(PathBuf, usize)>>);
impl EntryQueue {
    // Last native intention wins before frontend readiness. Count superseded
    // paths explicitly instead of retaining unbounded OS input or authorizations.
    pub fn push(&self, paths: Vec<PathBuf>) {
        let count = paths.len();
        if let Some(first) = paths.into_iter().next() {
            let mut queue = self.0.lock().expect("file native empoisonnée");
            let ignored = queue
                .drain(..)
                .map(|(_, ignored)| ignored + 1)
                .sum::<usize>();
            queue.push_back((first, ignored.saturating_add(count - 1)));
        }
    }
    pub fn take(&self, documents: &DocumentRegistry) -> Option<Entry> {
        let (path, ignored_paths) = self
            .0
            .lock()
            .expect("file native empoisonnée")
            .pop_front()?;
        let (selection, error) = match documents.authorize_path(&path) {
            Ok(selection) => (Some(selection), None),
            Err(error) => (None, Some(error)),
        };
        Some(Entry {
            selection,
            error,
            ignored_paths,
        })
    }
}

// AppRun keeps a package-relative cwd needed by the bundled WebKit helpers.
// Resolve CLI paths against OWD without changing that process cwd.
pub fn appimage_cwd(appimage: bool, original: Option<OsString>) -> Option<PathBuf> {
    if !appimage {
        return None;
    }
    let path = PathBuf::from(original?);
    path.is_absolute().then_some(path)
}

pub fn preflight() -> bool {
    let process_cwd = std::env::current_dir().unwrap_or_else(|_| PathBuf::from("."));
    #[cfg(target_os = "linux")]
    let cwd = appimage_cwd(
        std::env::var_os("APPIMAGE").is_some(),
        std::env::var_os("OWD"),
    )
    .unwrap_or_else(|| process_cwd.clone());
    #[cfg(not(target_os = "linux"))]
    let cwd = process_cwd.clone();
    match parse(std::env::args_os().skip(1), &cwd) {
        Ok(Invocation::Help) => {
            println!(
                "GNU-MD Viewer — lecteur Markdown hors ligne\nUsage: gnu-mdv [--help | --version] [--] [FICHIER…]\nPremier fichier traité ; les autres sont signalés. Une fenêtre, un document."
            );
            false
        }
        Ok(Invocation::Version) => {
            println!("gnu-mdv {}", env!("CARGO_PKG_VERSION"));
            false
        }
        Err(error) => {
            eprintln!("{error}");
            std::process::exit(2);
        }
        Ok(Invocation::Open(paths)) => {
            // Single-instance reads argv/current_dir itself. Re-exec with absolute
            // paths so cold and forwarded invocations share the caller's basis,
            // while WebKit retains AppRun's working directory. Absolute argv makes
            // this branch a no-op on the second pass.
            #[cfg(target_os = "linux")]
            if cwd != process_cwd
                && parse(std::env::args_os().skip(1), &process_cwd)
                    .is_ok_and(|invocation| invocation != Invocation::Open(paths.clone()))
            {
                use std::os::unix::process::CommandExt;
                let executable = std::env::current_exe().expect("exécutable courant");
                let error = std::process::Command::new(executable)
                    .arg("--")
                    .args(&paths)
                    .exec();
                eprintln!("Relancement AppImage impossible : {error}");
                std::process::exit(1);
            }
            if let Some(first) = paths.first() {
                // Failure is synchronous for shell callers; success still opens
                // and validates independently through the document registry.
                if let Err(error) = DocumentRegistry::default().authorize_path(first) {
                    eprintln!("{}", error.message);
                    std::process::exit(1);
                }
            }
            true
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn appimage_uses_only_an_absolute_original_cwd_when_runtime_is_present() {
        let original = std::env::current_dir().unwrap();
        assert_eq!(
            appimage_cwd(true, Some(original.clone().into_os_string())),
            Some(original.clone())
        );
        assert_eq!(appimage_cwd(false, Some(original.into_os_string())), None);
        assert_eq!(appimage_cwd(true, Some("relative".into())), None);
        assert_eq!(appimage_cwd(true, None), None);
    }
    #[test]
    fn cli_preserves_unicode_spaces_cwd_and_literal_dash() {
        let cwd = Path::new("/tmp/ailleurs");
        assert_eq!(
            parse(["--", "-é space.md", "b.mkd"].map(OsString::from), cwd).unwrap(),
            Invocation::Open(vec![cwd.join("-é space.md"), cwd.join("b.mkd")])
        );
        assert_eq!(
            parse(["--version"].map(OsString::from), cwd).unwrap(),
            Invocation::Version
        );
        assert_eq!(
            parse(["--help"].map(OsString::from), cwd).unwrap(),
            Invocation::Help
        );
        assert!(parse(["--bad"].map(OsString::from), cwd).is_err());
        assert_eq!(
            parse(Vec::<OsString>::new(), cwd).unwrap(),
            Invocation::Open(vec![])
        );
    }
    #[test]
    fn queue_keeps_latest_and_reports_every_discarded_path() {
        let directory = tempfile::tempdir().unwrap();
        let path = directory.path().join("é space.md");
        std::fs::write(&path, "# latest").unwrap();
        let queue = EntryQueue::default();
        queue.push(vec![
            directory.path().join("old.md"),
            directory.path().join("ignored.md"),
        ]);
        queue.push(vec![path]);
        let registry = DocumentRegistry::default();
        let entry = queue.take(&registry).unwrap();
        assert_eq!(entry.ignored_paths, 2);
        let selection = entry.selection.unwrap();
        assert_eq!(
            registry.open_first(&selection).unwrap().snapshot.text,
            "# latest"
        );
        assert!(registry.open_first(&selection).is_err());
        assert!(queue.take(&registry).is_none());
        queue.push(vec![directory.path().join("missing.md")]);
        assert!(queue.take(&registry).unwrap().error.is_some());
    }
}
