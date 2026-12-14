# Upload enforcement boundaries

| Path | Earliest tested boundary | Coverage |
| --- | --- | --- |
| AIRLOCK-owned chooser | Source FileList in extension origin before the destination sees a snapshot | Controlled in installed browsers |
| Lab attachment | Just before assigning a verified FileList to the checked top-level element | Controlled only |
| Immediate change-event upload | Lab page sends once upon release | Independently measured in lab |
| Direct website picker and native form | Page controls its file input and can read its FileList at input or change | Unsupported for preventive interception |
| Drop and file clipboard | Page listener can receive DataTransfer, including mixed text and files | Unsupported for preventive interception |
| Direct JS / Fetch and background sync | Website creates its own network requests | Unsupported for arbitrary interception |
| Real sites | Explicit local save followed by user-operated sharing | No production site attachment adapter |

The HTML picker requires user activation for showPicker. Opening a file chooser through page code does not isolate the selected FileList from that page. Default-action cancellation protects a browser action, such as navigation, only when it happens in time. It does not erase a File object already observed by a page listener. Content scripts at document_start have an isolated JavaScript world and share page DOM events. Listener order, framework events, directory handles and programmatic paths vary. WebRequest observation and MV3 Declarative Net Request do not supply a general asynchronous, content-aware file upload veto. [User activation and picker](https://developer.mozilla.org/en-US/docs/Web/API/HTMLInputElement/showPicker) · [FileList](https://developer.mozilla.org/en-US/docs/Web/API/FileList) · [Drag and drop](https://developer.mozilla.org/en-US/docs/Web/API/HTML_Drag_and_Drop_API/File_drag_and_drop) · [Clipboard events](https://developer.mozilla.org/en-US/docs/Web/API/ClipboardEvent/clipboardData) · [WebRequest](https://developer.chrome.com/docs/extensions/reference/api/webRequest) · [DNR](https://developer.chrome.com/docs/extensions/reference/api/declarativeNetRequest)

Unsupported operations include framework-specific attachments, hidden inputs, drops or clipboard files on real sites, cross-frame selection and background uploads. A screenshot presented as a chosen local image can enter the protected picker and use normal OCR. A screenshot pasted directly into a website may already be visible to page scripts. No proxy, TLS changes, extra host grants or interception permissions were added.
