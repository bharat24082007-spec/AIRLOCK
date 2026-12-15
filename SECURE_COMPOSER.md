# Secure Composer

Open the extension popup and select **Secure Composer**. The multiline editor lives in its own extension page. Standard editor shortcuts support typing, paste, selection and browser Undo or Redo. Begin with a synthetic draft.

1. Choose **Scan draft** for local automatic findings. Review categories, severity, confidence bands and contributing detector rules. Choose a finding to select its range, or select a range directly in the editor. Remove a range from the list and reselect it to correct the boundaries.
2. Select text and require removal of that value, or enter it in the masked confidential-value field. Find exact occurrences and select individual rows or all rows. Review overlap refusals and select a combined range manually only when you intend to replace the entire range.
3. Preview the exact result. The draft stays visible and editable. Discard the review to undo the pending transformation, or change selected ranges and preview again. Code and configuration may no longer function after masking.
4. Verify selected removals. Mandatory checks include an independent replay, known-value checks and a complete local rescan. If additional automatic findings are shown, review them and explicitly acknowledge them before approval.
5. Approve the preview and choose **Copy reviewed text**, **Save reviewed text** or **Save verification receipt**. Each authorization is single-use. Repeat the review and approval for another handoff. A save request opens the browser-managed download path. Check completion and location in the browser. Copy replaces the operating-system clipboard.
6. Clear the draft when done. Activity and settings opens the real local event history and its existing retention and deletion controls.

The native channel reports scanner and database failures. Cancel during a scan by clearing the draft or closing the page. Scanning runs on request. Browser spellcheck, automatic capitalization and autocomplete are disabled at the field level. [Data lifecycle](LOCAL_DRAFT_PRIVACY.md) · [Reproduction](TESTING.md)
