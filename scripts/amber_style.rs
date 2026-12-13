//! Process-local style for typed user messages. Never read project-local files.
use ratatui::style::{Color, Modifier, Style};
use ratatui::text::Line;
use serde::Deserialize;
use std::{fs::{self, File}, io::{self, Read, Write}, path::{Path, PathBuf}, sync::{Arc, OnceLock, RwLock}};
use unicode_segmentation::UnicodeSegmentation;
use unicode_width::UnicodeWidthStr;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Settings {
    schema_version: u8,
    foreground: String,
    // Required, but null explicitly requests the terminal background.
    background: serde_json::Value,
    bold: bool,
    italic: bool,
    marker: String,
}

#[derive(PartialEq)]
pub(crate) struct Appearance {
    pub(crate) paint: Style,
    marker: String,
    cells: u16,
}

fn rgb(text: &str) -> Option<Color> {
    let digits = text.strip_prefix('#')?;
    if digits.len() != 6 || !digits.bytes().all(|b| b.is_ascii_hexdigit()) {
        return None;
    }
    let value = u32::from_str_radix(digits, 16).ok()?;
    let [_, r, g, b] = value.to_be_bytes();
    Some(Color::Rgb(r, g, b))
}

fn parse(raw: &[u8]) -> Option<Appearance> {
    if raw.len() > 4096 {
        return None;
    }
    let s: Settings = serde_json::from_slice(raw).ok()?;
    let cells = s.marker.width();
    if s.schema_version != 1 || s.marker.len() > 64 || !(1..=2).contains(&cells)
        || s.marker.graphemes(true).count() != 1
        || s.marker.starts_with('\u{200d}') || s.marker.ends_with('\u{200d}')
        || s.marker.chars().any(|c| {
            c.is_control() || c.is_whitespace()
                || matches!(c, '\u{ad}' | '\u{600}'..='\u{605}' | '\u{61c}' | '\u{6dd}'
                    | '\u{70f}' | '\u{890}'..='\u{891}' | '\u{8e2}' | '\u{180e}'
                    | '\u{200b}' | '\u{200c}' | '\u{200e}'..='\u{200f}'
                    | '\u{202a}'..='\u{202e}' | '\u{2060}'..='\u{206f}' | '\u{feff}'
                    | '\u{fff9}'..='\u{fffb}' | '\u{110bd}' | '\u{110cd}'
                    | '\u{13430}'..='\u{1343f}' | '\u{1bca0}'..='\u{1bca3}'
                    | '\u{1d173}'..='\u{1d17a}' | '\u{e0000}'..='\u{e007f}')
        })
    {
        return None;
    }
    let fg = rgb(&s.foreground)?;
    let bg = match &s.background {
        serde_json::Value::Null => Color::Reset,
        serde_json::Value::String(hex) => rgb(hex)?,
        _ => return None,
    };
    if fg == bg {
        return None;
    }
    let mut paint = Style::default().fg(fg).bg(bg).remove_modifier(Modifier::DIM);
    for (enabled, flag) in [(s.bold, Modifier::BOLD), (s.italic, Modifier::ITALIC)] {
        paint = if enabled { paint.add_modifier(flag) } else { paint.remove_modifier(flag) };
    }
    Some(Appearance { paint, marker: s.marker, cells: cells as u16 })
}

fn settings_path() -> Option<PathBuf> {
    let base = PathBuf::from(std::env::var_os("LOCALAPPDATA")?);
    base.is_absolute().then(|| base.join("CodexAmber/settings.json"))
}

fn read_settings(path: &Path) -> io::Result<Option<Vec<u8>>> {
    let file = match File::open(path) {
        Ok(file) => file,
        Err(e) if e.kind() == io::ErrorKind::NotFound => return Ok(None),
        Err(e) => return Err(e),
    };
    let mut raw = Vec::new();
    file.take(4097).read_to_end(&mut raw)?;
    Ok(Some(raw))
}

fn active() -> &'static RwLock<Arc<Appearance>> {
    static STYLE: OnceLock<RwLock<Arc<Appearance>>> = OnceLock::new();
    STYLE.get_or_init(|| {
        let style = settings_path()
            .and_then(|path| read_settings(&path).ok().flatten())
            .and_then(|raw| parse(&raw))
            .unwrap_or_else(|| PRESETS[0].appearance());
        RwLock::new(Arc::new(style))
    })
}

pub(crate) fn current() -> Arc<Appearance> {
    Arc::clone(&active().read().unwrap_or_else(std::sync::PoisonError::into_inner))
}

#[derive(Clone, Copy)]
pub(crate) struct Preset(pub(crate) &'static str, pub(crate) &'static str, pub(crate) &'static str);

pub(crate) const PRESETS: [Preset; 5] = [
    Preset("Amber", "#FFB347", "#302518"),
    Preset("Ocean", "#78D9FF", "#102934"),
    Preset("Matrix", "#76F7A2", "#10291D"),
    Preset("Sakura", "#FFB4D2", "#351F2D"),
    Preset("Dracula", "#BD93F9", "#282A36"),
];

impl Preset {
    fn data(self) -> String {
        serde_json::json!({
            "schema_version": 1, "foreground": self.1, "background": self.2,
            "bold": true, "italic": false, "marker": "❯"
        }).to_string()
    }

    pub(crate) fn appearance(self) -> Appearance {
        parse(self.data().as_bytes()).expect("invalid built-in Amber palette")
    }
}

// Share the Python editor's exclusive lock and compare the original bytes on save.
pub(crate) struct Picker {
    path: PathBuf,
    original: Option<Vec<u8>>,
}

impl Picker {
    pub(crate) fn open() -> Result<Self, &'static str> {
        let path = settings_path().ok_or("Cannot locate CodexAmber settings.")?;
        let original = read_settings(&path).map_err(|_| "Cannot read CodexAmber settings.")?;
        if original.as_deref().is_some_and(|raw| parse(raw).is_none()) {
            return Err("Back up or repair CodexAmber settings.json before switching themes.");
        }
        Ok(Self { path, original })
    }

    pub(crate) fn select(&self, preset: Preset) -> Result<(), &'static str> {
        let style = Arc::new(preset.appearance());
        let parent = self.path.parent().ok_or("Invalid settings path.")?;
        fs::create_dir_all(parent).map_err(|_| "Cannot create CodexAmber settings directory.")?;
        let lock = self.path.with_extension("lock");
        let mut file = File::create_new(&lock)
            .map_err(|_| "Cannot lock CodexAmber settings. Close other editors and retry.")?;
        let result = (|| {
            let write = file.write_all(preset.data().as_bytes()).and_then(|_| file.sync_all());
            drop(file);
            write.map_err(|_| "Cannot write CodexAmber settings.")?;
            if read_settings(&self.path).map_err(|_| "Cannot recheck settings.")? != self.original {
                return Err("Settings changed. Open /ambertheme again.");
            }
            fs::rename(&lock, &self.path).map_err(|_| "Cannot replace CodexAmber settings.")
        })();
        if result.is_err() {
            let _ = fs::remove_file(lock);
        }
        result?;
        *active().write().unwrap_or_else(std::sync::PoisonError::into_inner) = style;
        Ok(())
    }
}

impl Appearance {
    pub(crate) fn apply(&self, line: &mut Line<'_>) {
        line.style = line.style.patch(self.paint);
        for span in &mut line.spans {
            span.style = span.style.patch(self.paint);
        }
    }

    pub(crate) fn prefix(&self, width: u16) -> (String, u16) {
        if width > self.cells + 1 {
            (format!("{} ", self.marker), self.cells + 1)
        } else {
            (String::new(), 0)
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn shared_examples() {
        let examples: Vec<serde_json::Value> =
            serde_json::from_str(include_str!("amber-examples.json")).unwrap();
        for case in examples {
            let result = parse(case["raw"].as_str().unwrap().as_bytes());
            assert_eq!(result.as_ref().map(|v| u64::from(v.cells)), case["width"].as_u64(),
                       "{}", case["name"]);
            if let Some(value) = result {
                assert_eq!(value.prefix(2), (String::new(), 0));
                assert_eq!(value.prefix(30).0.width(), usize::from(value.cells) + 1);
            }
        }
        assert!(parse(&vec![b' '; 4097]).is_none());
    }

    #[test]
    fn explicit_reset_overrides_line_and_span_styles() {
        let appearance = parse(br##"{"schema_version":1,"foreground":"#78D9FF","background":null,"bold":false,"italic":true,"marker":">"}"##).unwrap();
        let inherited = Style::default().bg(Color::Gray)
            .add_modifier(Modifier::BOLD | Modifier::DIM | Modifier::UNDERLINED);
        let mut line = Line::from(ratatui::text::Span::styled("Türkçe", inherited)).style(inherited);
        appearance.apply(&mut line);
        assert_eq!(line.spans[0].content, "Türkçe");
        for style in [line.style, line.spans[0].style] {
            assert_eq!(style.bg, Some(Color::Reset));
            assert_eq!(style.fg, Some(Color::Rgb(120, 217, 255)));
            assert!(style.add_modifier.contains(Modifier::ITALIC | Modifier::UNDERLINED));
            assert!(style.sub_modifier.contains(Modifier::BOLD | Modifier::DIM));
        }
    }
}
