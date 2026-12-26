use tauri::{App, Manager, WebviewWindow, WebviewWindowBuilder, WindowEvent, Wry};

use crate::config::{PreferenceStore, WindowSize};

pub fn create_main(app: &App, saved_size: Option<WindowSize>) -> tauri::Result<()> {
    let mut config = app.config().app.windows[0].clone();
    if let Some(size) = saved_size {
        config.width = f64::from(size.width);
        config.height = f64::from(size.height);
    }
    if let Ok(Some(monitor)) = app.primary_monitor() {
        let available = monitor
            .work_area()
            .size
            .to_logical::<f64>(monitor.scale_factor());
        config.width = config
            .width
            .min(available.width)
            .max(config.min_width.unwrap_or(0.0));
        config.height = config
            .height
            .min(available.height)
            .max(config.min_height.unwrap_or(0.0));
    }
    let window = WebviewWindowBuilder::from_config(app, &config)?.build()?;
    if saved_size.is_some_and(|size| size.maximized) {
        window.maximize()?;
    }
    let sender = window.clone();
    let normal_size = std::sync::Mutex::new(WindowSize {
        width: config.width.round() as u32,
        height: config.height.round() as u32,
        maximized: false,
    });
    window.on_window_event(move |event| match event {
        WindowEvent::Resized(_) => {
            if let Some(size) = current_normal_size(&sender) {
                *normal_size.lock().expect("taille de fenêtre empoisonnée") = size;
            }
        }
        WindowEvent::CloseRequested { .. } => {
            let mut size = current_normal_size(&sender)
                .unwrap_or_else(|| *normal_size.lock().expect("taille de fenêtre empoisonnée"));
            size.maximized = sender.is_maximized().unwrap_or_default();
            if let Err(error) = sender.state::<PreferenceStore>().save_window_size(size) {
                eprintln!("{}", error.message);
            }
        }
        _ => {}
    });
    Ok(())
}

fn current_normal_size(window: &WebviewWindow<Wry>) -> Option<WindowSize> {
    if window.is_maximized().ok()? || window.is_fullscreen().ok()? || window.is_minimized().ok()? {
        return None;
    }
    let size = window
        .inner_size()
        .ok()?
        .to_logical::<u32>(window.scale_factor().ok()?);
    Some(WindowSize {
        width: size.width,
        height: size.height,
        maximized: false,
    })
}
