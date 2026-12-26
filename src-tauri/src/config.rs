use crate::contracts::{AppError, AppErrorCode};
use serde::{Deserialize, Serialize};
use std::{
    collections::HashMap,
    fs::{self, File, OpenOptions},
    io::{Read, Write},
    path::{Path, PathBuf},
    sync::{
        Mutex,
        atomic::{AtomicBool, Ordering},
    },
};
const MAX_BYTES: u64 = 65_536;
const MAX_RECENTS: usize = 20;

#[derive(Clone, Copy, Debug, Default, Deserialize, PartialEq, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum Theme {
    #[default]
    System,
    Light,
    Dark,
}

#[derive(Clone, Copy, Debug, Default, Deserialize, PartialEq, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum DocumentLayout {
    #[default]
    Windows,
    Tabs,
}

#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct ReadingPreferences {
    pub theme: Theme,
    pub zoom: u16,
    pub toc_visible: bool,
    #[serde(default = "default_toc_width")]
    pub toc_width: u16,
    #[serde(default)]
    pub document_layout: DocumentLayout,
}
fn default_toc_width() -> u16 {
    320
}
impl Default for ReadingPreferences {
    fn default() -> Self {
        Self {
            theme: Theme::System,
            zoom: 100,
            toc_visible: true,
            toc_width: default_toc_width(),
            document_layout: DocumentLayout::default(),
        }
    }
}
impl ReadingPreferences {
    fn validate(&self) -> Result<(), AppError> {
        if !(80..=200).contains(&self.zoom) || !self.zoom.is_multiple_of(10) {
            return Err(failure("Zoom de préférence invalide."));
        }
        if !(192..=600).contains(&self.toc_width) {
            return Err(failure("Largeur de sommaire invalide."));
        }
        Ok(())
    }
}
#[derive(Default, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct ReadingUpdate {
    theme: Option<Theme>,
    zoom: Option<u16>,
    toc_visible: Option<bool>,
    toc_width: Option<u16>,
    document_layout: Option<DocumentLayout>,
}
impl ReadingUpdate {
    fn apply(self, current: &mut ReadingPreferences) -> Result<(), AppError> {
        current.theme = self.theme.unwrap_or(current.theme);
        current.zoom = self.zoom.unwrap_or(current.zoom);
        current.toc_visible = self.toc_visible.unwrap_or(current.toc_visible);
        current.toc_width = self.toc_width.unwrap_or(current.toc_width);
        current.document_layout = self.document_layout.unwrap_or(current.document_layout);
        current.validate()
    }
}

#[derive(Clone, Copy, Debug, Deserialize, PartialEq, Serialize)]
pub struct WindowSize {
    pub width: u32,
    pub height: u32,
    #[serde(default)]
    pub maximized: bool,
}
impl WindowSize {
    fn valid(self) -> bool {
        (640..=16_384).contains(&self.width) && (480..=16_384).contains(&self.height)
    }
}

#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(rename_all = "camelCase")]
struct Envelope {
    version: u32,
    reading: ReadingPreferences,
    recents: Vec<PathBuf>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    window_size: Option<WindowSize>,
}
impl Default for Envelope {
    fn default() -> Self {
        Self {
            version: 1,
            reading: ReadingPreferences::default(),
            recents: vec![],
            window_size: None,
        }
    }
}
#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Recent {
    id: String,
    label: String,
}
#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
pub struct PreferenceView {
    pub reading: ReadingPreferences,
    recents: Vec<Recent>,
    notice: Option<String>,
    writable: bool,
}
struct Profile {
    envelope: Envelope,
    notice: Option<String>,
    writable: bool,
}
pub struct PreferenceStore {
    path: PathBuf,
    ids: Mutex<HashMap<String, PathBuf>>,
    history_write_failed: AtomicBool,
}
impl PreferenceStore {
    pub fn unavailable() -> Self {
        Self::load(PathBuf::new())
    }

    pub fn load(path: PathBuf) -> Self {
        Self {
            path,
            ids: Mutex::default(),
            history_write_failed: AtomicBool::new(false),
        }
    }

    fn read(&self) -> Profile {
        let mut state = Profile {
            envelope: Envelope::default(),
            notice: None,
            writable: true,
        };
        if self.path.as_os_str().is_empty() {
            state.writable = false;
            state.notice = Some(
                "Dossier de configuration indisponible ; réglages de session uniquement.".into(),
            );
            return state;
        }
        match File::open(&self.path) {
            Ok(file) => {
                let mut bytes = Vec::new();
                if file.take(MAX_BYTES + 1).read_to_end(&mut bytes).is_err()
                    || bytes.len() as u64 > MAX_BYTES
                {
                    state.writable = false;
                    state.notice = Some("Configuration illisible ou trop volumineuse ; valeurs par défaut sans écrasement.".into());
                } else if let Ok(value) = serde_json::from_slice::<serde_json::Value>(&bytes) {
                    if value["version"].as_u64().is_some_and(|version| version > 1) {
                        state.writable = false;
                        state.notice = Some("Configuration d'une version plus récente ; fichier conservé sans écrasement.".into());
                    } else if let Ok(mut envelope) = serde_json::from_value::<Envelope>(value) {
                        if envelope.version == 1 && envelope.reading.validate().is_ok() {
                            envelope.recents.retain(|path| {
                                path.is_absolute() && path.to_string_lossy().len() <= 4096
                            });
                            let mut unique = Vec::new();
                            for path in envelope.recents {
                                if !unique.contains(&path) {
                                    unique.push(path);
                                }
                                if unique.len() == MAX_RECENTS {
                                    break;
                                }
                            }
                            envelope.recents = unique;
                            envelope.window_size = envelope.window_size.filter(|size| size.valid());
                            state.envelope = envelope;
                        } else {
                            state.notice =
                                Some("Configuration invalide ; valeurs par défaut.".into());
                        }
                    } else {
                        state.notice = Some("Configuration invalide ; valeurs par défaut.".into());
                    }
                } else {
                    state.notice = Some("Configuration corrompue ; valeurs par défaut.".into());
                }
            }
            Err(error) if error.kind() == std::io::ErrorKind::NotFound => {}
            Err(_) => {
                state.writable = false;
                state.notice = Some("Configuration inaccessible ; valeurs par défaut.".into());
            }
        }
        state
    }

    pub fn view(&self) -> PreferenceView {
        let mut ids = self
            .ids
            .lock()
            .expect("identifiants des récents empoisonnés");
        let profile = self.read();
        let paths = profile.envelope.recents;
        ids.retain(|_, path| paths.contains(path));
        let mut recents = Vec::new();
        for path in paths {
            let id = if let Some((id, _)) = ids.iter().find(|(_, known)| **known == path) {
                id.clone()
            } else {
                let mut bytes = [0u8; 16];
                if getrandom::fill(&mut bytes).is_err() {
                    continue;
                }
                let id = format!("{:032x}", u128::from_ne_bytes(bytes));
                ids.insert(id.clone(), path.clone());
                id
            };
            recents.push(Recent {
                id,
                label: path
                    .file_name()
                    .unwrap_or_default()
                    .to_string_lossy()
                    .into_owned(),
            });
        }
        PreferenceView {
            reading: profile.envelope.reading,
            recents,
            notice: profile.notice.or_else(|| {
                self.history_write_failed
                    .load(Ordering::Relaxed)
                    .then(|| "Historique non enregistré : configuration inaccessible.".into())
            }),
            writable: profile.writable,
        }
    }

    pub fn save_reading(&self, update: ReadingUpdate) -> Result<(), AppError> {
        self.update(|next| update.apply(&mut next.reading))
    }

    pub fn window_size(&self) -> Option<WindowSize> {
        self.read().envelope.window_size
    }

    pub fn save_window_size(&self, size: WindowSize) -> Result<(), AppError> {
        if !size.valid() {
            return Err(failure("Dimensions de fenêtre invalides."));
        }
        self.update(|next| {
            next.window_size = Some(size);
            Ok(())
        })
    }

    pub fn record(&self, path: &Path) {
        if path.to_str().is_none_or(|path| path.len() > 4096) {
            return;
        }
        let result = self.update(|next| {
            next.recents.retain(|recent| recent != path);
            next.recents.insert(0, path.to_path_buf());
            next.recents.truncate(MAX_RECENTS);
            Ok(())
        });
        self.history_write_failed
            .store(result.is_err(), Ordering::Relaxed);
    }

    pub fn recent(&self, id: &str) -> Result<PathBuf, AppError> {
        let ids = self
            .ids
            .lock()
            .expect("identifiants des récents empoisonnés");
        ids.get(id)
            .filter(|path| self.read().envelope.recents.contains(path))
            .cloned()
            .ok_or_else(|| failure("Entrée récente absente."))
    }

    pub fn forget_recent(&self, id: &str) -> Result<(), AppError> {
        let path = self.recent(id)?;
        self.update(|next| {
            next.recents.retain(|recent| recent != &path);
            Ok(())
        })?;
        self.ids
            .lock()
            .expect("identifiants des récents empoisonnés")
            .remove(id);
        Ok(())
    }

    pub fn clear_recents(&self) -> Result<(), AppError> {
        self.update(|next| {
            next.recents.clear();
            Ok(())
        })?;
        self.ids
            .lock()
            .expect("identifiants des récents empoisonnés")
            .clear();
        self.history_write_failed.store(false, Ordering::Relaxed);
        Ok(())
    }

    fn update(
        &self,
        change: impl FnOnce(&mut Envelope) -> Result<(), AppError>,
    ) -> Result<(), AppError> {
        let parent = self
            .path
            .parent()
            .ok_or_else(|| failure("Dossier de configuration absent."))?;
        fs::create_dir_all(parent)
            .map_err(|_| failure("Dossier de configuration inaccessible."))?;
        // Keep the lock inode stable across atomic replacements of preferences.json.
        let lock = private_file_options()
            .create(true)
            .truncate(false)
            .open(parent.join("preferences.lock"))
            .map_err(|_| failure("Verrou de configuration inaccessible."))?;
        lock.lock()
            .map_err(|_| failure("Verrou de configuration indisponible."))?;

        let mut profile = self.read();
        if !profile.writable {
            return Err(failure("Configuration conservée en lecture seule."));
        }
        change(&mut profile.envelope)?;
        while json_size(&profile.envelope) > MAX_BYTES && !profile.envelope.recents.is_empty() {
            profile.envelope.recents.pop();
        }
        self.persist(parent, &profile.envelope)
    }

    fn persist(&self, parent: &Path, next: &Envelope) -> Result<(), AppError> {
        let mut random = [0u8; 16];
        getrandom::fill(&mut random)
            .map_err(|_| failure("Écriture de configuration indisponible."))?;
        let temporary = parent.join(format!(
            ".preferences-{:x}.tmp",
            u128::from_ne_bytes(random)
        ));
        let result = (|| {
            let bytes = serde_json::to_vec(next).map_err(|_| failure("Préférences invalides."))?;
            if bytes.len() as u64 > MAX_BYTES {
                return Err(failure("Configuration trop volumineuse."));
            }
            let mut file = private_file_options()
                .create_new(true)
                .open(&temporary)
                .map_err(|_| failure("Configuration inaccessible."))?;
            file.write_all(&bytes)
                .and_then(|()| file.sync_all())
                .map_err(|_| failure("Écriture de configuration impossible."))?;
            drop(file);
            fs::rename(&temporary, &self.path)
                .map_err(|_| failure("Remplacement de configuration impossible."))?;
            #[cfg(unix)]
            File::open(parent)
                .and_then(|file| file.sync_all())
                .map_err(|_| failure("Synchronisation de configuration impossible."))?;
            Ok(())
        })();
        if result.is_err() {
            let _ = fs::remove_file(temporary);
        }
        result
    }
}
fn json_size(envelope: &Envelope) -> u64 {
    serde_json::to_vec(envelope).map_or(u64::MAX, |bytes| bytes.len() as u64)
}

fn private_file_options() -> OpenOptions {
    let mut options = OpenOptions::new();
    options.write(true);
    #[cfg(unix)]
    {
        use std::os::unix::fs::OpenOptionsExt;
        options.mode(0o600);
    }
    options
}

fn failure(message: &str) -> AppError {
    AppError::new(AppErrorCode::AccessDenied, message)
}

#[cfg(test)]
mod tests {
    use super::*;
    use tempfile::tempdir;
    #[test]
    fn empty_corrupt_future_and_oversized_configs_are_safe() {
        let dir = tempdir().unwrap();
        let path = dir.path().join("preferences.json");
        assert_eq!(PreferenceStore::load(path.clone()).view().reading.zoom, 100);
        fs::write(&path, b"{").unwrap();
        assert!(PreferenceStore::load(path.clone()).view().notice.is_some());
        let future = b"{\"version\":99,\"private\":\"keep\"}";
        fs::write(&path, future).unwrap();
        let store = PreferenceStore::load(path.clone());
        assert!(!store.view().writable);
        assert!(store.clear_recents().is_err());
        assert!(store.save_reading(ReadingUpdate::default()).is_err());
        assert_eq!(fs::read(&path).unwrap(), future);
        fs::write(&path, vec![b'x'; MAX_BYTES as usize + 1]).unwrap();
        assert!(!PreferenceStore::load(path).view().writable);
    }
    #[test]
    fn atomic_roundtrip_bounded_deduplicated_history_and_clear_preserve_documents() {
        let dir = tempdir().unwrap();
        let path = dir.path().join("preferences.json");
        let store = PreferenceStore::load(path.clone());
        let source = dir.path().join("été عربي.md");
        fs::write(&source, "# original").unwrap();
        for index in 0..25 {
            store.record(&dir.path().join(format!("{index}.md")));
        }
        store.record(&source);
        store.record(&source);
        assert_eq!(store.view().recents.len(), MAX_RECENTS);
        assert_eq!(store.recent(&store.view().recents[0].id).unwrap(), source);
        store
            .save_reading(ReadingUpdate {
                theme: Some(Theme::Dark),
                zoom: Some(150),
                toc_visible: Some(false),
                toc_width: Some(420),
                document_layout: Some(DocumentLayout::Tabs),
            })
            .unwrap();
        let restored = PreferenceStore::load(path.clone());
        assert_eq!(restored.view().reading.zoom, 150);
        assert!(!restored.view().reading.toc_visible);
        assert_eq!(restored.view().reading.toc_width, 420);
        assert_eq!(
            restored.view().reading.document_layout,
            DocumentLayout::Tabs
        );
        // An interrupted unrelated temporary file must never replace the last complete JSON.
        fs::write(dir.path().join(".preferences-abandoned.tmp"), "partial").unwrap();
        assert_eq!(PreferenceStore::load(path.clone()).view().reading.zoom, 150);
        restored.clear_recents().unwrap();
        assert!(PreferenceStore::load(path).view().recents.is_empty());
        assert_eq!(fs::read_to_string(source).unwrap(), "# original");
    }

    #[test]
    fn legacy_reading_settings_gain_width_without_losing_other_preferences() {
        let dir = tempdir().unwrap();
        let path = dir.path().join("preferences.json");
        fs::write(&path, r#"{"version":1,"reading":{"theme":"dark","zoom":130,"tocVisible":false},"recents":[]}"#).unwrap();
        let store = PreferenceStore::load(path.clone());
        let reading = store.view().reading;
        assert_eq!(reading.toc_width, 320);
        assert_eq!(reading.document_layout, DocumentLayout::Windows);
        assert_eq!(reading.zoom, 130);
        assert!(!reading.toc_visible);
        for width in [0, 191, 601, u16::MAX] {
            assert!(
                store
                    .save_reading(ReadingUpdate {
                        toc_width: Some(width),
                        ..ReadingUpdate::default()
                    })
                    .is_err()
            );
        }
        assert_eq!(PreferenceStore::load(path).view().reading.zoom, 130);
    }

    #[test]
    fn opaque_recent_ids_survive_reordering_and_are_revoked_on_removal() {
        let dir = tempdir().unwrap();
        let store = PreferenceStore::load(dir.path().join("prefs.json"));
        let first = dir.path().join("first.md");
        let other = dir.path().join("other.md");
        store.record(&first);
        let id = store.view().recents[0].id.clone();
        store.record(&other);
        store.view();
        assert_eq!(store.recent(&id).unwrap(), first);
        assert!(store.recent("forged").is_err());
        store.forget_recent(&id).unwrap();
        assert!(store.recent(&id).is_err());
        assert_eq!(store.view().recents.len(), 1);
    }

    #[test]
    fn independent_stores_merge_history_reading_and_window_updates() {
        let dir = tempdir().unwrap();
        let path = dir.path().join("preferences.json");
        let first = PreferenceStore::load(path.clone());
        let second = PreferenceStore::load(path.clone());
        assert_eq!(first.window_size(), None);
        let barrier = std::sync::Barrier::new(2);
        let size = WindowSize {
            width: 1200,
            height: 820,
            maximized: true,
        };
        std::thread::scope(|scope| {
            scope.spawn(|| {
                barrier.wait();
                first.record(&dir.path().join("one.md"));
                first
                    .save_reading(ReadingUpdate {
                        theme: Some(Theme::Dark),
                        ..ReadingUpdate::default()
                    })
                    .unwrap();
            });
            scope.spawn(|| {
                barrier.wait();
                second.record(&dir.path().join("two.md"));
                second
                    .save_reading(ReadingUpdate {
                        toc_visible: Some(false),
                        ..ReadingUpdate::default()
                    })
                    .unwrap();
                second.save_window_size(size).unwrap();
            });
        });
        let view = first.view();
        assert_eq!(view.recents.len(), 2);
        assert_eq!(view.reading.theme, Theme::Dark);
        assert!(!view.reading.toc_visible);
        assert_eq!(first.window_size(), Some(size));

        let id = &view.recents[0].id;
        second.clear_recents().unwrap();
        assert!(first.recent(id).is_err());
        first
            .save_window_size(WindowSize {
                width: 900,
                height: 700,
                maximized: false,
            })
            .unwrap();
        assert!(PreferenceStore::load(path).view().recents.is_empty());
        assert_eq!(second.window_size().unwrap().width, 900);
    }

    #[test]
    fn failed_atomic_replacement_keeps_last_good_state_and_no_temp_files() {
        let dir = tempdir().unwrap();
        let path = dir.path().join("preferences.json");
        let store = PreferenceStore::load(path.clone());
        fs::create_dir(&path).unwrap();
        assert!(
            store
                .save_reading(ReadingUpdate {
                    zoom: Some(120),
                    ..ReadingUpdate::default()
                })
                .is_err()
        );
        assert_eq!(store.view().reading.zoom, 100);
        assert!(fs::read_dir(dir.path()).unwrap().all(|entry| {
            !entry
                .unwrap()
                .file_name()
                .to_string_lossy()
                .ends_with(".tmp")
        }));
    }
}
