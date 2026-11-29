// No console window behind the app in release builds.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use serde::Serialize;
use std::path::Path;

// The page refuses anything larger as not a database; stop here before reading it.
const MAX_BYTES: u64 = 8 * 1024 * 1024;

#[derive(Serialize)]
struct OpenedFile {
    name: String,
    text: String,
}

/// The database the app was opened with (double-click or "Open with"), if any.
/// Errors go back as text so the page can show them where it shows a failed upload.
#[tauri::command]
fn startup_file() -> Result<Option<OpenedFile>, String> {
    let Some(arg) = std::env::args_os().nth(1) else { return Ok(None) };
    let path = Path::new(&arg);
    let size = std::fs::metadata(path).map_err(|e| format!("{}: {e}", path.display()))?.len();
    if size > MAX_BYTES {
        return Err(format!("{} is {:.1} MB, too large to be a thermodynamic database",
                           path.display(), size as f64 / 1048576.0));
    }
    let text = std::fs::read_to_string(path).map_err(|e| format!("{}: {e}", path.display()))?;
    let name = path.file_name().map(|n| n.to_string_lossy().into_owned()).unwrap_or_default();
    Ok(Some(OpenedFile { name, text }))
}

fn main() {
    tauri::Builder::default()
        .invoke_handler(tauri::generate_handler![startup_file])
        .run(tauri::generate_context!())
        .expect("failed to start Hephaestus");
}
