// Included by chatwidget/settings_popups.rs so this uses the same selection
// controls as /theme without changing syntax highlighting or contacting a model.
impl ChatWidget {
    pub(super) fn open_amber_theme_picker(&mut self) {
        use crate::bottom_pane::{SelectionItem, SelectionViewParams};
        use crate::bottom_pane::popup_consts::standard_popup_hint_line;
        use crate::history_cell::amber_style::{self, Picker, PRESETS};
        use ratatui::text::Span;

        let picker = match Picker::open() {
            Ok(picker) => std::sync::Arc::new(picker),
            Err(reason) => {
                self.add_error_message(reason.to_owned());
                return;
            }
        };
        let active = amber_style::current();
        let mut selected = None;
        let items = PRESETS.into_iter().enumerate().map(|(index, preset)| {
            let appearance = preset.appearance();
            let is_current = active.as_ref() == &appearance;
            if is_current {
                selected = Some(index);
            }
            let picker = picker.clone();
            SelectionItem {
                name: preset.0.to_owned(),
                name_prefix_spans: vec![Span::styled(" ❯ ", appearance.paint), Span::raw(" ")],
                description: Some(format!("{} on {}", preset.1, preset.2)),
                is_current,
                dismiss_on_select: true,
                actions: vec![Box::new(move |tx| {
                    let cell = match picker.select(preset) {
                        Ok(()) => crate::history_cell::new_info_event(
                            format!("CodexAmber · {} selected", preset.0), None),
                        Err(reason) => crate::history_cell::new_error_event(reason.to_owned()),
                    };
                    tx.send(crate::app_event::AppEvent::InsertHistoryCell(Box::new(cell)));
                })],
                ..Default::default()
            }
        }).collect();
        self.bottom_pane.show_selection_view(SelectionViewParams {
            title: Some("CodexAmber · Message theme".to_owned()),
            subtitle: Some("Enter saves the full preset. Esc keeps your current style.".to_owned()),
            footer_hint: Some(standard_popup_hint_line()),
            items,
            initial_selected_idx: selected,
            ..SelectionViewParams::picker()
        });
    }
}
