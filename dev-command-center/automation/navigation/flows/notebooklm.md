# Navigation Flow: NotebookLM

Base URL: https://notebooklm.google.com

## Prerequisites

1. Run `dcc nav-agent learn notebooklm-auth https://notebooklm.google.com --save-storage` once
2. Sign into Google manually in the browser that opens
3. Press Enter — this saves your auth cookies to `automation/navigation/storage/notebooklm-auth_storage_state.json`
4. All future runs can load this storage state to skip login

## Available Flows

### 1. Create Notebook
Creates a new notebook and renames it.

```
Steps:
1. goto → https://notebooklm.google.com
2. wait_for_selector → Create new button
3. click → Create new
4. wait → dialog loads
5. click → Close (dismiss add-sources dialog)
6. click → notebook title
7. select all → Ctrl+A
8. fill → new title
9. press → Enter
```

### 2. Upload Sources
Uploads PDF files to the current notebook.

```
Steps:
1. click → Add sources button
2. wait
3. click → Upload files (triggers file chooser)
4. file_upload → [list of absolute file paths]
5. wait → processing
```

### 3. Generate Audio Overview
Creates an Audio Overview with a custom prompt.

```
Steps:
1. click → Audio Overview in Studio panel
2. wait
3. click → Long radio button
4. click → focus/prompt textbox
5. fill → paste audio prompt
6. click → Generate
7. wait → async generation starts
```

### 4. Run Chat Prompt
Runs any prompt in the Chat panel (for reports, infographics, etc.).

```
Steps:
1. click → chat input
2. fill → paste prompt
3. click → Submit
4. wait → response generation
```

## Key Selectors

| Element | Selector |
|---|---|
| Create new button | `button:has-text('Create new')` |
| Notebook title | `editable-project-title input` |
| Add source | `button:has-text('Add source')` |
| Upload files | `button:has-text('Upload files')` |
| Close dialog | `button:has-text('Close')` |
| Audio Overview | `button:has-text('Audio Overview')` |
| Slide Deck | `button:has-text('Slide Deck')` |
| Reports | `button:has-text('Reports')` |
| Infographic | `button:has-text('Infographic')` |
| Generate | `button:has-text('Generate')` |
| Chat input | `[placeholder*='Start typing']` |
| Submit | `button:has-text('Submit')` |

## Notes

- Audio generation is async — takes 2-5 minutes per overview
- Max 50 sources per notebook
- Selectors may change when NotebookLM updates its UI
- Update this file and `notebooklm.json` when selectors break
- The JSON file is machine-readable; this Markdown is human-readable
